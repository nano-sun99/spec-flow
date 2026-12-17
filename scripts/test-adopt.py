#!/usr/bin/env python3
"""scripts/adopt.py 的确定性离线单测（临时假仓 + mock gh，零联网/零实仓修改）。"""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
ADOPT_SCRIPT = REPO_ROOT / "scripts" / "adopt.py"
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import specflow_meta  # noqa: E402

MOCK_GH_SOURCE = r'''#!/usr/bin/env python3
import json
import os
import sys
from pathlib import Path

state_path = Path(os.environ["MOCK_GH_STATE"])
log_path = Path(os.environ["MOCK_GH_LOG"])
fail_on = os.environ.get("MOCK_GH_FAIL_ON", "")

args = sys.argv[1:]
with open(log_path, "a", encoding="utf-8") as lf:
    lf.write(json.dumps(args, ensure_ascii=False) + "\n")

cmd_key = " ".join(args[:3])
if fail_on and fail_on in " ".join(args):
    sys.stderr.write(f"mock failure triggered: {fail_on}\n")
    sys.exit(1)

state = json.loads(state_path.read_text(encoding="utf-8"))
labels = state["labels"]  # list of {"name", "color", "description"}
issues = state["issues"]  # list of {"number", "state", "labels": [...]}
prs = state.get("prs", [])  # list of {"number", "state", "labels": [...]}

def save():
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

def flag_val(flag: str, default=None):
    if flag in args:
        idx = args.index(flag)
        if idx + 1 < len(args):
            return args[idx + 1]
    return default

if args[:2] == ["label", "list"]:
    print(json.dumps(labels, ensure_ascii=False))
    sys.exit(0)

if args[:2] == ["label", "create"]:
    name = args[2]
    if "--force" in args:
        sys.stderr.write("forbidden --force passed to gh label create\n")
        sys.exit(1)
    if any(x["name"].lower() == name.lower() for x in labels):
        sys.stderr.write(f"label already exists: {name}\n")
        sys.exit(1)
    labels.append({
        "name": name,
        "color": (flag_val("--color", "EDEDED") or "").lstrip("#"),
        "description": flag_val("--description", ""),
    })
    save()
    sys.exit(0)

if args[:2] == ["label", "edit"]:
    old_name = args[2]
    new_name = flag_val("--name", old_name)
    color = flag_val("--color")
    desc = flag_val("--description")
    found = None
    for item in labels:
        if item["name"] == old_name:
            found = item
            break
    if found is None:
        sys.stderr.write(f"label not found: {old_name}\n")
        sys.exit(1)
    if new_name.lower() != old_name.lower() and any(x["name"].lower() == new_name.lower() for x in labels):
        sys.stderr.write(f"target label already exists: {new_name}\n")
        sys.exit(1)
    found["name"] = new_name
    if color is not None:
        found["color"] = color.lstrip("#")
    if desc is not None:
        found["description"] = desc
    for container in (issues, prs):
        for obj in container:
            if old_name in obj["labels"]:
                obj["labels"] = [new_name if x == old_name else x for x in obj["labels"]]
    save()
    sys.exit(0)

if args[:2] == ["label", "delete"]:
    target = args[2]
    before = len(labels)
    state["labels"] = [x for x in labels if x["name"] != target]
    if len(state["labels"]) == before:
        sys.stderr.write(f"label not found: {target}\n")
        sys.exit(1)
    for container in (issues, prs):
        for obj in container:
            obj["labels"] = [x for x in obj["labels"] if x != target]
    save()
    sys.exit(0)

if args[:2] in (["issue", "list"], ["pr", "list"]):
    pool = issues if args[0] == "issue" else prs
    lbl = flag_val("--label")
    st_filter = flag_val("--state", "open")
    limit = int(flag_val("--limit", "100"))
    out = []
    for obj in pool:
        if lbl and lbl not in obj["labels"]:
            continue
        if st_filter != "all" and obj["state"] != st_filter:
            continue
        out.append({"number": obj["number"]})
        if len(out) >= limit:
            break
    print(json.dumps(out, ensure_ascii=False))
    sys.exit(0)

if args[:2] in (["issue", "edit"], ["pr", "edit"]):
    pool = issues if args[0] == "issue" else prs
    num = int(args[2])
    add_lbl = flag_val("--add-label")
    rem_lbl = flag_val("--remove-label")
    found = next((x for x in pool if x["number"] == num), None)
    if found is None:
        sys.stderr.write(f"{args[0]} not found: {num}\n")
        sys.exit(1)
    if add_lbl and add_lbl not in found["labels"]:
        found["labels"].append(add_lbl)
    if rem_lbl and rem_lbl in found["labels"]:
        found["labels"].remove(rem_lbl)
    save()
    sys.exit(0)

sys.stderr.write(f"unsupported mock gh command: {args}\n")
sys.exit(1)
'''


class AdoptTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="test-adopt-"))
        self.outside_dir = self.tmp / "outside"
        self.outside_dir.mkdir(parents=True, exist_ok=True)
        self.no_gh_bin = self.tmp / "no_gh_bin"
        self.no_gh_bin.mkdir(parents=True, exist_ok=True)
        git_bin = shutil.which("git")
        assert git_bin
        (self.no_gh_bin / "git").symlink_to(git_bin)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _sh(self, cwd: Path, *cmd: str) -> str:
        p = subprocess.run(cmd, cwd=str(cwd), text=True, capture_output=True, check=False)
        if p.returncode != 0:
            raise RuntimeError(f"cmd failed {cmd}: {p.stdout}\n{p.stderr}")
        return p.stdout.strip()

    def _init_repo(self, name: str, *, github_remote: str | None = "https://github.com/example/demo.git") -> Path:
        repo = self.tmp / name
        repo.mkdir(parents=True, exist_ok=True)
        self._sh(repo, "git", "init", "-b", "main")
        self._sh(repo, "git", "config", "user.name", "Test User")
        self._sh(repo, "git", "config", "user.email", "test@example.com")
        (repo / "README.md").write_text("# Demo\n", encoding="utf-8")
        self._sh(repo, "git", "add", "README.md")
        self._sh(repo, "git", "commit", "-m", "init")
        if github_remote:
            self._sh(repo, "git", "remote", "add", "origin", github_remote)
        return repo

    def _setup_mock_gh(
        self,
        name: str,
        labels: list[dict[str, str]] | None = None,
        issues: list[dict[str, object]] | None = None,
        prs: list[dict[str, object]] | None = None,
        *,
        fail_on: str = "",
    ) -> tuple[dict[str, str], Path, Path]:
        gh_dir = self.tmp / f"gh_{name}"
        gh_dir.mkdir(parents=True, exist_ok=True)
        gh_bin = gh_dir / "gh"
        gh_bin.write_text(MOCK_GH_SOURCE, encoding="utf-8")
        gh_bin.chmod(0o755)
        state_path = gh_dir / "state.json"
        log_path = gh_dir / "log.jsonl"
        state_path.write_text(
            json.dumps(
                {"labels": labels or [], "issues": issues or [], "prs": prs or []},
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        log_path.write_text("", encoding="utf-8")
        env = os.environ.copy()
        env["PATH"] = f"{gh_dir}:{self.no_gh_bin}:{env.get('PATH', '')}"
        env["MOCK_GH_STATE"] = str(state_path)
        env["MOCK_GH_LOG"] = str(log_path)
        if fail_on:
            env["MOCK_GH_FAIL_ON"] = fail_on
        else:
            env.pop("MOCK_GH_FAIL_ON", None)
        return env, state_path, log_path

    def _offline_env(self) -> dict[str, str]:
        env = os.environ.copy()
        env["PATH"] = str(self.no_gh_bin)
        return env

    def _run_adopt(
        self,
        *args: str,
        cwd: Path | None = None,
        env: dict[str, str] | None = None,
        script: Path = ADOPT_SCRIPT,
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(script), *args],
            cwd=str(cwd or self.tmp),
            env=env or self._offline_env(),
            text=True,
            capture_output=True,
            check=False,
        )

    def _read_gh_log(self, log_path: Path) -> list[list[str]]:
        lines = [ln.strip() for ln in log_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        return [json.loads(ln) for ln in lines]

    def _read_gh_labels(self, state_path: Path) -> dict[str, dict[str, str]]:
        data = json.loads(state_path.read_text(encoding="utf-8"))
        return {item["name"]: item for item in data["labels"]}

    # 1. 元数据单一事实源与跨 cwd --help / --check 严格只读 0 修改
    def test_cross_cwd_and_strict_readonly_check(self) -> None:
        p_help = self._run_adopt("--help", cwd=Path("/tmp"))
        self.assertEqual(p_help.returncode, 0, msg=p_help.stderr)
        self.assertIn("--migrate-labels", p_help.stdout)
        self.assertIn("--candidate-branch", p_help.stdout)

        adopt_src = ADOPT_SCRIPT.read_text(encoding="utf-8")
        self.assertIn("import specflow_meta", adopt_src)
        self.assertNotIn("类型：新功能或能力变更", adopt_src)
        self.assertNotIn("待验收", adopt_src)

        repo = self._init_repo("readonly_repo")
        readme_mtime = (repo / "README.md").stat().st_mtime_ns
        env, _, log_path = self._setup_mock_gh("ro", labels=[], issues=[])

        p = self._run_adopt("--root", str(repo), "--check", "--json", cwd=Path("/tmp"), env=env)
        self.assertEqual(p.returncode, 1, msg=p.stdout + p.stderr)
        data = json.loads(p.stdout)
        self.assertEqual(data["mode"], "check")
        self.assertFalse(data["same_repo"])
        self.assertTrue(data["files"]["skill_entry_needs_confirm"])
        self.assertFalse((repo / "AGENTS.md").exists())
        self.assertFalse((repo / "docs/decisions/README.md").exists())
        self.assertEqual((repo / "README.md").stat().st_mtime_ns, readme_mtime)
        self.assertEqual(self._sh(repo, "git", "status", "--porcelain"), "")
        cmds = self._read_gh_log(log_path)
        self.assertTrue(cmds and all(c[:2] == ["label", "list"] for c in cmds), msg=cmds)

    # 2. 四档交付拓扑精准建标（8+5 / 8+7 / 8+8 / 8+8）、分支推断与 --candidate-branch 约束
    def test_all_four_topologies_and_candidate_branch_rules(self) -> None:
        # none: 8+5=13，传入 --candidate-branch 须忽略并留「无」
        r_none = self._init_repo("topo_none")
        env_n, st_n, _ = self._setup_mock_gh("none")
        p_n = self._run_adopt(
            "--root", str(r_none), "--apply", "--delivery", "none",
            "--candidate-branch", "ignored-rc", "--json", env=env_n,
        )
        self.assertEqual(p_n.returncode, 0, msg=p_n.stdout + p_n.stderr)
        lbls_n = self._read_gh_labels(st_n)
        self.assertEqual(len(lbls_n), 13)
        self.assertEqual(
            set(lbls_n),
            {x[0] for x in specflow_meta.TYPE_LABELS} | set(specflow_meta.STATUS_LABELS_BY_TOPOLOGY["none"]),
        )
        agents_n = (r_none / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("- 交付拓扑：none\n", agents_n)
        self.assertIn("- 分支映射：基线 origin/main · 候选 无 · 生产 无\n", agents_n)
        self.assertEqual(len(agents_n.splitlines()), 9)

        # mainline: 8+7=15，tag 触发推断 mainline
        r_ml = self._init_repo("topo_mainline")
        self._sh(r_ml, "git", "tag", "v0.1.0")
        env_m, st_m, _ = self._setup_mock_gh("mainline")
        p_chk_m = self._run_adopt("--root", str(r_ml), "--check", "--json", env=env_m)
        self.assertEqual(json.loads(p_chk_m.stdout)["delivery"]["inferred"], "mainline")
        p_m = self._run_adopt("--root", str(r_ml), "--apply", "--delivery", "mainline", "--json", env=env_m)
        self.assertEqual(p_m.returncode, 0, msg=p_m.stdout + p_m.stderr)
        lbls_m = self._read_gh_labels(st_m)
        self.assertEqual(len(lbls_m), 15)
        self.assertEqual(
            set(lbls_m),
            {x[0] for x in specflow_meta.TYPE_LABELS} | set(specflow_meta.STATUS_LABELS_BY_TOPOLOGY["mainline"]),
        )
        self.assertIn("- 分支映射：基线 origin/main · 候选 无 · 生产 main\n", (r_ml / "AGENTS.md").read_text(encoding="utf-8"))

        # three-tier: 8+8=16，显式 --candidate-branch / --integration-branch / --main-branch
        r_3 = self._init_repo("topo_3tier")
        self._sh(r_3, "git", "branch", "develop")
        self._sh(r_3, "git", "branch", "rc-next")
        env_3, st_3, _ = self._setup_mock_gh("3tier")
        p_chk_3 = self._run_adopt("--root", str(r_3), "--check", "--json", env=env_3)
        self.assertEqual(json.loads(p_chk_3.stdout)["delivery"]["inferred"], "three-tier")
        p_3 = self._run_adopt(
            "--root", str(r_3), "--apply", "--delivery", "three-tier",
            "--integration-branch", "develop", "--candidate-branch", "rc-next", "--main-branch", "prod",
            "--json", env=env_3,
        )
        self.assertEqual(p_3.returncode, 0, msg=p_3.stdout + p_3.stderr)
        lbls_3 = self._read_gh_labels(st_3)
        self.assertEqual(len(lbls_3), 16)
        self.assertIn(
            "- 分支映射：基线 origin/develop · 候选 rc-next · 生产 prod\n",
            (r_3 / "AGENTS.md").read_text(encoding="utf-8"),
        )

        # staging: 8+8=16，staging 分支触发推断 staging，候选仍留「无」
        r_s = self._init_repo("topo_staging")
        self._sh(r_s, "git", "branch", "staging")
        env_s, st_s, _ = self._setup_mock_gh("staging")
        p_chk_s = self._run_adopt("--root", str(r_s), "--check", "--json", env=env_s)
        self.assertEqual(json.loads(p_chk_s.stdout)["delivery"]["inferred"], "staging")
        p_s = self._run_adopt(
            "--root", str(r_s), "--apply", "--delivery", "staging",
            "--staging-branch", "staging", "--candidate-branch", "should-ignore", "--json", env=env_s,
        )
        self.assertEqual(p_s.returncode, 0, msg=p_s.stdout + p_s.stderr)
        lbls_s = self._read_gh_labels(st_s)
        self.assertEqual(len(lbls_s), 16)
        self.assertIn(
            "- 分支映射：基线 origin/staging · 候选 无 · 生产 main\n",
            (r_s / "AGENTS.md").read_text(encoding="utf-8"),
        )

    # 3. 同仓 vs 外部仓 --skill-entry 判定（含独立 worktree git-common-dir 识别）与真实仓只读检查
    def test_same_repo_worktree_skill_entry_and_real_repo_check(self) -> None:
        # 构造模拟中央仓 + linked worktree，验证即使从 worktree 执行也填相对 SKILL.md，外部仓填主仓 SKILL.md
        central = self._init_repo("fake_central", github_remote=None)
        (central / "SKILL.md").write_text("# Central SKILL\n", encoding="utf-8")
        (central / "scripts").mkdir(parents=True, exist_ok=True)
        shutil.copy2(ADOPT_SCRIPT, central / "scripts" / "adopt.py")
        shutil.copy2(SCRIPTS_DIR / "specflow_meta.py", central / "scripts" / "specflow_meta.py")
        self._sh(central, "git", "add", "-A")
        self._sh(central, "git", "commit", "-m", "add central scripts")

        wt_dir = self.tmp / "fake_central_wt"
        self._sh(central, "git", "worktree", "add", str(wt_dir), "-b", "wt/test")
        wt_adopt = wt_dir / "scripts" / "adopt.py"

        # 同仓（从 worktree 指向 worktree 或主仓）均默认相对路径 SKILL.md
        p_same = self._run_adopt("--root", str(wt_dir), "--check", "--json", script=wt_adopt)
        self.assertEqual(p_same.returncode, 1)
        d_same = json.loads(p_same.stdout)
        self.assertTrue(d_same["same_repo"])
        self.assertEqual(d_same["files"]["skill_entry"], "SKILL.md")
        self.assertFalse(d_same["files"]["skill_entry_needs_confirm"])
        self.assertNotIn("fake_central_wt", d_same["files"]["proposed_block"])

        # 同仓误填 worktree 绝对路径时，--check 拦停，--apply 修复为相对 SKILL.md
        (central / "docs/decisions").mkdir(parents=True, exist_ok=True)
        (central / "docs/decisions/README.md").write_text("# Keep Custom ADR\n", encoding="utf-8")
        bad_entry_agents = (
            "## 流程规矩：来自 spec-flow\n"
            "本项目全量遵循 `spec-flow` 规范；唯一真相源在中央，**不复述正文、不放副本、不做同步机制**。\n"
            f"- 入口：{wt_dir}/SKILL.md（改规矩改真身；认领既有 issue 从交付段进）\n"
            "- 交付拓扑：none\n"
            "- 分支映射：基线 origin/main · 候选 无 · 生产 无\n"
            "- 现状文档：README.md\n"
            "- ADR 目录：docs/decisions/\n"
            "- 测试与发布：测试环境 无 · 发布记录 无\n"
            "- 文档检查：无\n"
        )
        (central / "AGENTS.md").write_text(bad_entry_agents, encoding="utf-8")
        p_bad_chk = self._run_adopt("--root", str(central), "--check", "--json", script=wt_adopt)
        self.assertEqual(p_bad_chk.returncode, 1)
        self.assertTrue(any("同仓入口须用相对路径 SKILL.md" in g for g in json.loads(p_bad_chk.stdout)["findings"]["gaps"]))
        p_fix = self._run_adopt("--root", str(central), "--apply", "--delivery", "none", script=wt_adopt)
        self.assertEqual(p_fix.returncode, 0, msg=p_fix.stdout + p_fix.stderr)
        self.assertIn("- 入口：SKILL.md（", (central / "AGENTS.md").read_text(encoding="utf-8"))
        # 已有 ADR 索引内容不被覆盖
        self.assertEqual((central / "docs/decisions/README.md").read_text(encoding="utf-8"), "# Keep Custom ADR\n")

        # 外部仓默认中央主仓 SKILL.md（而非临时 worktree 路径）并提示确认
        ext = self._init_repo("ext_repo", github_remote=None)
        p_ext = self._run_adopt("--root", str(ext), "--check", "--json", script=wt_adopt)
        self.assertEqual(p_ext.returncode, 1)
        d_ext = json.loads(p_ext.stdout)
        self.assertFalse(d_ext["same_repo"])
        self.assertTrue(d_ext["files"]["skill_entry_needs_confirm"])
        self.assertEqual(d_ext["files"]["skill_entry"], str((central / "SKILL.md").resolve()))

        # 对当前真实工作区跑 --check --json：兼容 Wave 3 落档前（exit=1）与落档后（exit=0），严保工作区 0 修改
        status_before = self._sh(REPO_ROOT, "git", "status", "--porcelain")
        p_real = self._run_adopt("--root", str(REPO_ROOT), "--check", "--json", cwd=Path("/tmp"))
        self.assertIn(p_real.returncode, (0, 1), msg=p_real.stdout + p_real.stderr)
        d_real = json.loads(p_real.stdout)
        self.assertTrue(d_real["same_repo"])
        self.assertEqual(d_real["files"]["skill_entry"], "SKILL.md")
        self.assertEqual(d_real["delivery"]["selected"], "none")
        real_agents = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
        if "## 流程规矩：来自 spec-flow" not in real_agents:
            self.assertEqual(p_real.returncode, 1, msg=p_real.stdout)
            self.assertIn("AGENTS.md 缺少「## 流程规矩：来自 spec-flow」单块 9 行档案", d_real["findings"]["gaps"])
        self.assertEqual(self._sh(REPO_ROOT, "git", "status", "--porcelain"), status_before)

    # 4. 安全闸退出码 2（非 Git、--migrate-labels 误用、仓外软链拦截）与仓内软链解析写入
    def test_security_gates_and_symlinks(self) -> None:
        # 非 Git 目录 -> 退出码 2
        non_git = self.tmp / "plain_dir"
        non_git.mkdir()
        p_nongit = self._run_adopt("--root", str(non_git), "--check")
        self.assertEqual(p_nongit.returncode, 2)

        # --migrate-labels 单独传或配 --check -> 退出码 2
        repo_ok = self._init_repo("gate_repo", github_remote=None)
        self.assertEqual(self._run_adopt("--root", str(repo_ok), "--migrate-labels").returncode, 2)
        self.assertEqual(self._run_adopt("--root", str(repo_ok), "--check", "--migrate-labels").returncode, 2)
        self.assertEqual(self._run_adopt("--root", str(repo_ok), "--check", "--apply").returncode, 2)

        # 仓外软链 AGENTS.md -> 退出码 2（--check 与 --apply 均拦截，绝不写入仓外文件）
        outside_file = self.outside_dir / "shared_agents.md"
        outside_file.write_text("# Outside\n", encoding="utf-8")
        r_out_a = self._init_repo("sym_out_a", github_remote=None)
        (r_out_a / "AGENTS.md").symlink_to(outside_file)
        self.assertEqual(self._run_adopt("--root", str(r_out_a), "--check").returncode, 2)
        self.assertEqual(self._run_adopt("--root", str(r_out_a), "--apply", "--delivery", "none").returncode, 2)
        self.assertEqual(outside_file.read_text(encoding="utf-8"), "# Outside\n")

        # 仓外软链 CLAUDE.md -> 退出码 2
        r_out_c = self._init_repo("sym_out_c", github_remote=None)
        (r_out_c / "CLAUDE.md").symlink_to(outside_file)
        self.assertEqual(self._run_adopt("--root", str(r_out_c), "--check").returncode, 2)

        # 仓外软链 docs/decisions -> 退出码 2
        r_out_adr = self._init_repo("sym_out_adr", github_remote=None)
        (r_out_adr / "docs").mkdir()
        (r_out_adr / "docs/decisions").symlink_to(self.outside_dir)
        self.assertEqual(self._run_adopt("--root", str(r_out_adr), "--apply", "--delivery", "none").returncode, 2)

        # 仓内软链 AGENTS.md -> docs/AGENTS.md：解析写入目标文件并保留软链
        r_in = self._init_repo("sym_in", github_remote=None)
        (r_in / "docs").mkdir()
        (r_in / "docs/AGENTS.md").write_text("# Real In-Repo Agents\n", encoding="utf-8")
        (r_in / "AGENTS.md").symlink_to("docs/AGENTS.md")
        p_in = self._run_adopt("--root", str(r_in), "--apply", "--delivery", "none", "--json")
        self.assertEqual(p_in.returncode, 0, msg=p_in.stdout + p_in.stderr)
        self.assertTrue((r_in / "AGENTS.md").is_symlink())
        real_txt = (r_in / "docs/AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("# Real In-Repo Agents", real_txt)
        self.assertIn("## 流程规矩：来自 spec-flow", real_txt)
        self.assertEqual(self._run_adopt("--root", str(r_in), "--check").returncode, 0)

    # 5. CLAUDE.md 单独存在、末尾缺换行、二次 --apply 幂等零 diff 与 ADR 索引无旧链
    def test_claude_solo_trailing_newline_idempotency_and_adr_index(self) -> None:
        # 5a: 仅 CLAUDE.md 含普通指令且无尾换行
        r_claude = self._init_repo("claude_solo", github_remote=None)
        (r_claude / "CLAUDE.md").write_text("# Claude Notes\nUse uv.", encoding="utf-8")
        p1 = self._run_adopt("--root", str(r_claude), "--apply", "--delivery", "none", "--json")
        self.assertEqual(p1.returncode, 0, msg=p1.stdout + p1.stderr)
        self.assertTrue((r_claude / "AGENTS.md").is_file())
        claude_after = (r_claude / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertTrue(claude_after.startswith("@AGENTS.md\n\n"))
        self.assertIn("# Claude Notes\nUse uv.\n", claude_after)
        adr_idx = (r_claude / "docs/decisions/README.md").read_text(encoding="utf-8")
        self.assertNotIn("references/30-playbooks/adr.md", adr_idx)
        self.assertEqual(self._run_adopt("--root", str(r_claude), "--check").returncode, 0)

        # 5b: AGENTS.md 末尾缺换行 -> 自动补单空行且二次 --apply 零 diff
        r_nl = self._init_repo("no_newline", github_remote=None)
        (r_nl / "AGENTS.md").write_text("# Existing\nNo newline at end.", encoding="utf-8")
        p_chk_nl = self._run_adopt("--root", str(r_nl), "--check", "--json")
        self.assertFalse(json.loads(p_chk_nl.stdout)["files"]["trailing_newline_ok"])
        p_nl_1 = self._run_adopt("--root", str(r_nl), "--apply", "--delivery", "none", "--json")
        self.assertEqual(p_nl_1.returncode, 0)
        txt_1 = (r_nl / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("No newline at end.\n\n## 流程规矩：来自 spec-flow\n", txt_1)
        self.assertNotIn("\n\n\n", txt_1)
        self.assertTrue(txt_1.endswith("\n"))

        p_nl_2 = self._run_adopt("--root", str(r_nl), "--apply", "--delivery", "none", "--json")
        self.assertEqual(p_nl_2.returncode, 0)
        self.assertFalse(json.loads(p_nl_2.stdout)["files"]["changed"])
        self.assertEqual((r_nl / "AGENTS.md").read_text(encoding="utf-8"), txt_1)

        # 5c: CLAUDE.md 仅在代码块内出现 @AGENTS.md 仍需识别并补顶格 @AGENTS.md
        r_fence = self._init_repo("claude_fence", github_remote=None)
        (r_fence / "CLAUDE.md").write_text("```md\n@AGENTS.md\n```\n", encoding="utf-8")
        p_f_chk = self._run_adopt("--root", str(r_fence), "--check", "--json")
        self.assertFalse(json.loads(p_f_chk.stdout)["files"]["claude_has_at_agents"])
        self.assertEqual(self._run_adopt("--root", str(r_fence), "--apply", "--delivery", "none").returncode, 0)
        self.assertEqual(self._run_adopt("--root", str(r_fence), "--check").returncode, 0)

        # 5d: --no-init-adr 不创建 ADR 索引且 --no-init-adr 下 --check 退出 0
        r_noadr = self._init_repo("no_adr", github_remote=None)
        self.assertEqual(
            self._run_adopt("--root", str(r_noadr), "--apply", "--delivery", "none", "--no-init-adr").returncode, 0
        )
        self.assertFalse((r_noadr / "docs/decisions/README.md").exists())
        self.assertEqual(
            self._run_adopt("--root", str(r_noadr), "--check", "--no-init-adr").returncode, 0
        )

    # 6. 旧 5 选修折叠 vs 含自定义扩展正文 / 旧副本拦截中止
    def test_legacy_optin_folding_and_custom_extension_abort(self) -> None:
        r_fold = self._init_repo("fold_repo", github_remote=None)
        old_agents = (
            "# Project Rules\n\n"
            "## 流程规矩：来自 spec-flow\n"
            "复杂任务按 spec-flow 执行；唯一真相源在中央，**不复述正文、不放副本、不做同步机制**。\n"
            "- 入口：/old/spec-flow/SKILL.md；认领既有 issue 从交付段进；改规矩改真身。\n"
            "- 入口与已采选修不随中央自改；补齐须明示更新接入。\n\n"
            "## 代码风格\n"
            "Use ruff and mypy.\n\n"
            "## 已启用：决策记录（ADR）\n"
            "本仓已采用 adr（2026-10-15 拍板），唯一正文见中央 `references/30-playbooks/adr.md`（不复述、不建第二真相源）。\n"
            "- 落点：docs/decisions/；动作差异：无；验收：无。\n\n"
            "## 已采用：文档生命周期备忘录\n"
            "本仓已采用 doc-lifecycle（2026-10-15 拍板），唯一正文见中央 `references/15-records.md`（不复述、不建第二真相源）。\n"
            "- 落点：README.md；动作差异：无；验收：无。\n\n"
            "## 已采用：issue 状态标签\n"
            "本仓已采用 issue-status（2026-10-15 拍板），唯一正文见中央 `references/30-playbooks/labels.md`（不复述、不建第二真相源）。\n"
            "- 落点：8 个阶段/卡点标签；动作差异：无；验收：无。\n\n"
            "## 已采用：issue 类型标签\n"
            "本仓已采用 issue-type（2026-10-15 拍板），唯一正文见中央 `references/30-playbooks/labels.md`（不复述、不建第二真相源）。\n"
            "- 落点：8 个类型标签；动作差异：无；验收：无。\n\n"
            "## 已采用：发布纪律\n"
            "本仓已采用 release（2026-10-15 拍板），唯一正文见中央 `references/30-playbooks/release.md`（不复述、不建第二真相源）。\n"
            "- 落点：CHANGELOG.md；动作差异：无；验收：无。\n"
        )
        (r_fold / "AGENTS.md").write_text(old_agents, encoding="utf-8")

        p_chk = self._run_adopt("--root", str(r_fold), "--check", "--json")
        self.assertEqual(p_chk.returncode, 1)
        d_chk = json.loads(p_chk.stdout)
        self.assertEqual(len(d_chk["findings"]["legacy_optins"]), 5)
        self.assertEqual(d_chk["findings"]["custom_extensions"], [])

        p_app = self._run_adopt("--root", str(r_fold), "--apply", "--delivery", "none", "--json")
        self.assertEqual(p_app.returncode, 0, msg=p_app.stdout + p_app.stderr)
        folded = (r_fold / "AGENTS.md").read_text(encoding="utf-8")
        self.assertEqual(folded.count("## 流程规矩：来自 spec-flow"), 1)
        self.assertIn("## 代码风格\nUse ruff and mypy.", folded)
        for prefix in ("## 已启用：", "## 已采用：", "references/30-playbooks/"):
            self.assertNotIn(prefix, folded)
        self.assertEqual(self._run_adopt("--root", str(r_fold), "--check").returncode, 0)

        # 含自定义扩展正文：中止自动覆盖并报差异
        r_ext = self._init_repo("custom_ext_repo", github_remote=None)
        ext_agents = (
            "# Project Rules\n\n"
            "## 已采用：发布纪律\n"
            "本仓已采用 release（2026-10-15 拍板），唯一正文见中央 `references/30-playbooks/release.md`（不复述、不建第二真相源）。\n"
            "- 落点：CHANGELOG.md；动作差异：无；验收：无。\n"
            "- 项目自定义规定：每周四 16:00 冻结发布并触发 ./scripts/gray.sh。\n"
        )
        (r_ext / "AGENTS.md").write_text(ext_agents, encoding="utf-8")
        p_ext_app = self._run_adopt("--root", str(r_ext), "--apply", "--delivery", "mainline", "--json")
        self.assertEqual(p_ext_app.returncode, 1)
        d_ext_app = json.loads(p_ext_app.stdout)
        self.assertTrue(d_ext_app["findings"]["custom_extensions"])
        self.assertEqual((r_ext / "AGENTS.md").read_text(encoding="utf-8"), ext_agents)

        # 含旧副本特征：中止自动覆盖
        r_copy = self._init_repo("legacy_copy_repo", github_remote=None)
        copy_agents = "# Rules\nname: spec-flow\n## 流程步骤表\n1. 先写 spec\n"
        (r_copy / "AGENTS.md").write_text(copy_agents, encoding="utf-8")
        p_copy_app = self._run_adopt("--root", str(r_copy), "--apply", "--delivery", "none", "--json")
        self.assertEqual(p_copy_app.returncode, 1)
        self.assertTrue(json.loads(p_copy_app.stdout)["findings"]["legacy_copies"])
        self.assertEqual((r_copy / "AGENTS.md").read_text(encoding="utf-8"), copy_agents)

        # ## 流程规矩内含项目自定义条款（即便含 spec-flow 字样）仍中止覆盖
        r_ptr_ext = self._init_repo("ptr_custom_repo", github_remote=None)
        ptr_agents = (
            "## 流程规矩：来自 spec-flow\n"
            "复杂任务按 spec-flow 执行；唯一真相源在中央，**不复述正文、不放副本、不做同步机制**。\n"
            "- 入口：SKILL.md\n"
            "- 自定义补充：所有 spec-flow PR 必须抄送架构组。\n"
        )
        (r_ptr_ext / "AGENTS.md").write_text(ptr_agents, encoding="utf-8")
        p_ptr = self._run_adopt("--root", str(r_ptr_ext), "--apply", "--delivery", "none", "--json")
        self.assertEqual(p_ptr.returncode, 1)
        self.assertTrue(json.loads(p_ptr.stdout)["findings"]["custom_extensions"])
        self.assertEqual((r_ptr_ext / "AGENTS.md").read_text(encoding="utf-8"), ptr_agents)

        # CLAUDE.md 含旧副本特征冲突：中止覆盖
        r_c_conf = self._init_repo("claude_conflict_repo", github_remote=None)
        (r_c_conf / "CLAUDE.md").write_text("name: spec-flow\n## 流程步骤表\n", encoding="utf-8")
        p_cc = self._run_adopt("--root", str(r_c_conf), "--apply", "--delivery", "none", "--json")
        self.assertEqual(p_cc.returncode, 1)
        self.assertFalse((r_c_conf / "AGENTS.md").exists())

        # 断链与 --check 参数不匹配检测
        r_brk = self._init_repo("broken_link_repo", github_remote=None)
        self._run_adopt("--root", str(r_brk), "--apply", "--delivery", "none")
        (r_brk / "AGENTS.md").write_text(
            (r_brk / "AGENTS.md").read_text(encoding="utf-8") + "\n详见 [缺失文档](docs/missing.md)\n",
            encoding="utf-8",
        )
        p_brk = self._run_adopt("--root", str(r_brk), "--check", "--json")
        self.assertEqual(p_brk.returncode, 1)
        self.assertTrue(json.loads(p_brk.stdout)["findings"]["broken_links"])

    # 7. 拓扑升级幂等补标（none -> mainline -> staging）
    def test_topology_upgrade_idempotency(self) -> None:
        repo = self._init_repo("upgrade_repo")
        (repo / "docs").mkdir()
        (repo / "docs/ARCH.md").write_text("# Arch\n", encoding="utf-8")
        env, st_path, _ = self._setup_mock_gh("upgrade")

        # none (8+5 = 13)
        p1 = self._run_adopt(
            "--root", str(repo), "--apply", "--delivery", "none",
            "--docs", "README.md,docs/ARCH.md", "--test-env", "local", "--json", env=env,
        )
        self.assertEqual(p1.returncode, 0, msg=p1.stdout + p1.stderr)
        self.assertEqual(len(self._read_gh_labels(st_path)), 13)

        # 升级到 mainline (+2: 待上线, 待验证 = 15)，保留 --docs 与 --test-env
        p2 = self._run_adopt("--root", str(repo), "--apply", "--delivery", "mainline", "--json", env=env)
        self.assertEqual(p2.returncode, 0, msg=p2.stdout + p2.stderr)
        d2 = json.loads(p2.stdout)
        self.assertEqual(set(d2["labels"]["created"]), {"待上线", "待验证"})
        self.assertEqual(len(self._read_gh_labels(st_path)), 15)
        agents2 = (repo / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("- 现状文档：README.md,docs/ARCH.md\n", agents2)
        self.assertIn("- 测试与发布：测试环境 local ·", agents2)

        # 再升级到 staging (+1: 测试完成 = 16)
        p3 = self._run_adopt("--root", str(repo), "--apply", "--delivery", "staging", "--json", env=env)
        self.assertEqual(p3.returncode, 0, msg=p3.stdout + p3.stderr)
        self.assertEqual(json.loads(p3.stdout)["labels"]["created"], ["测试完成"])
        self.assertEqual(len(self._read_gh_labels(st_path)), 16)

    # 8. 同名已有标零覆盖、--migrate-labels L0-1 隔离、中文自定义标只报不映与 gh 失败即停
    def test_zero_overwrite_and_migrate_labels_l0_1_isolation(self) -> None:
        initial_labels = [
            {"name": "bug", "color": "112233", "description": "Custom Bug Desc"},
            {"name": "待验收", "color": "AABBCC", "description": "旧验收"},
            {"name": "enhancement", "color": "A2EEEF", "description": "New feature"},
            {"name": "type:feat", "color": "000000", "description": "legacy feat"},
            {"name": "type:fix", "color": "FF0000", "description": "legacy fix"},
            {"name": "documentation", "color": "0075CA", "description": "docs"},
            {"name": "缺陷", "color": "999999", "description": "中文自定义类型"},
        ]
        initial_issues = [
            {"number": 1, "state": "open", "labels": ["enhancement"]},
            {"number": 2, "state": "open", "labels": ["type:fix"]},
            {"number": 3, "state": "closed", "labels": ["type:fix"]},
            {"number": 4, "state": "open", "labels": ["type:feat"]},
            {"number": 5, "state": "open", "labels": ["待验收"]},
        ]
        repo = self._init_repo("mig_repo")
        env, st_path, log_path = self._setup_mock_gh("mig", labels=initial_labels, issues=initial_issues)

        # 未传 --migrate-labels 运行 --apply：L0-1 拦截迁标退 2，绝不改旧标/不覆 bug、跳过待验证/feat/docs
        p_no_mig = self._run_adopt("--root", str(repo), "--apply", "--delivery", "staging", "--json", env=env)
        self.assertEqual(p_no_mig.returncode, 2, msg=p_no_mig.stdout + p_no_mig.stderr)
        d_no_mig = json.loads(p_no_mig.stdout)
        self.assertEqual(d_no_mig["gate_blocks"][0]["code"], "MIGRATION_GATE_BLOCKED")
        self.assertEqual(d_no_mig["labels"]["manual_cjk_labels"], ["缺陷"])

        lbls_mid = self._read_gh_labels(st_path)
        self.assertEqual(lbls_mid["bug"]["color"], "112233")
        self.assertEqual(lbls_mid["bug"]["description"], "Custom Bug Desc")
        for old_name in ("待验收", "enhancement", "type:feat", "type:fix", "documentation", "缺陷"):
            self.assertIn(old_name, lbls_mid)
        for skipped_target in ("待验证", "feat", "docs"):
            self.assertNotIn(skipped_target, lbls_mid)
        cmds_mid = self._read_gh_log(log_path)
        self.assertFalse(any(c[:2] in (["label", "edit"], ["label", "delete"], ["issue", "edit"]) for c in cmds_mid))

        # 显式 --apply --migrate-labels：执行全部安全迁标并补齐剩余，且仍不覆盖 bug 自定义色值与中文自定义标
        p_mig = self._run_adopt(
            "--root", str(repo), "--apply", "--delivery", "staging", "--migrate-labels", "--json", env=env
        )
        self.assertEqual(p_mig.returncode, 0, msg=p_mig.stdout + p_mig.stderr)
        d_mig = json.loads(p_mig.stdout)
        self.assertEqual(d_mig["labels"]["manual_cjk_labels"], ["缺陷"])

        state_final = json.loads(st_path.read_text(encoding="utf-8"))
        lbls_final = {x["name"]: x for x in state_final["labels"]}
        self.assertEqual(lbls_final["bug"]["color"], "112233")
        self.assertEqual(lbls_final["bug"]["description"], "Custom Bug Desc")
        self.assertIn("待验证", lbls_final)
        self.assertIn("feat", lbls_final)
        self.assertIn("docs", lbls_final)
        self.assertIn("缺陷", lbls_final)
        for old_name in ("待验收", "enhancement", "type:feat", "type:fix", "documentation"):
            self.assertNotIn(old_name, lbls_final)

        issues_by_num = {x["number"]: x["labels"] for x in state_final["issues"]}
        self.assertIn("feat", issues_by_num[1])
        self.assertIn("bug", issues_by_num[2])
        self.assertIn("bug", issues_by_num[3])  # closed 单同样完成迁标
        self.assertIn("feat", issues_by_num[4])
        self.assertIn("待验证", issues_by_num[5])

        # 迁标完成后，即使 bug 保留了自定义色值与描述，--check 仍应退出 0
        p_chk_after = self._run_adopt("--root", str(repo), "--check", "--delivery", "staging", "--json", env=env)
        self.assertEqual(p_chk_after.returncode, 0, msg=p_chk_after.stdout + p_chk_after.stderr)
        self.assertEqual(json.loads(p_chk_after.stdout)["labels"]["existing_diffs"][0]["name"], "bug")

        # gh 中途失败即停：issue edit 失败时不得删旧标
        r_fail = self._init_repo("mig_fail_repo")
        env_f, st_f, _ = self._setup_mock_gh(
            "mig_fail",
            labels=[
                {"name": "bug", "color": "112233", "description": "Custom"},
                {"name": "type:fix", "color": "FF0000", "description": "old"},
            ],
            issues=[{"number": 7, "state": "open", "labels": ["type:fix"]}],
            fail_on="issue edit 7",
        )
        p_fail = self._run_adopt(
            "--root", str(r_fail), "--apply", "--delivery", "none", "--migrate-labels", "--json", env=env_f
        )
        self.assertEqual(p_fail.returncode, 1)
        self.assertIn("type:fix", self._read_gh_labels(st_f))

    # 9. gh 不可用或无 GitHub 远端离线降级
    def test_offline_degradation_when_no_remote_or_no_gh(self) -> None:
        # 无远端
        r_no_rem = self._init_repo("no_remote", github_remote=None)
        p1 = self._run_adopt("--root", str(r_no_rem), "--apply", "--delivery", "none", "--json")
        self.assertEqual(p1.returncode, 0, msg=p1.stdout + p1.stderr)
        d1 = json.loads(p1.stdout)
        self.assertEqual(d1["labels"]["status"], "skipped_offline")
        self.assertIn("未配置 GitHub 远端", d1["labels"]["offline_reason"])
        p1_chk = self._run_adopt("--root", str(r_no_rem), "--check")
        self.assertEqual(p1_chk.returncode, 0)
        self.assertIn("离线跳过远端标签检查/创建", p1_chk.stdout)

        # 有 GitHub 远端但 PATH 无 gh
        r_no_gh = self._init_repo("no_gh_cmd")
        p2 = self._run_adopt("--root", str(r_no_gh), "--apply", "--delivery", "none", "--json", env=self._offline_env())
        self.assertEqual(p2.returncode, 0, msg=p2.stdout + p2.stderr)
        d2 = json.loads(p2.stdout)
        self.assertEqual(d2["labels"]["status"], "skipped_offline")
        self.assertIn("未检测到 gh 命令", d2["labels"]["offline_reason"])

        # gh 未登录 / list 失败时降级为离线跳过，不伪造完成
        r_auth_fail = self._init_repo("gh_auth_fail")
        env_af, _, _ = self._setup_mock_gh("auth_fail", fail_on="label list")
        p3 = self._run_adopt("--root", str(r_auth_fail), "--apply", "--delivery", "none", "--json", env=env_af)
        self.assertEqual(p3.returncode, 0, msg=p3.stdout + p3.stderr)
        d3 = json.loads(p3.stdout)
        self.assertEqual(d3["labels"]["status"], "skipped_offline")
        self.assertIn("gh label list 不可用", d3["labels"]["offline_reason"])

    # 10. R1 审查回归：阻断#1(差异/验收非无与普通节引用旧路径)、高#2(外部相对entry按--root)、高#3(保分支+check校验)
    def test_r1_review_regressions_optin_entry_and_branches(self) -> None:
        # #1a: 旧选修含非「无」动作差异 / 验收（含内嵌；动作差异：...）必须报 custom_extensions 并中止（退 1）
        for variant_name, bullet in (
            ("inline_diff", "- 落点：CHANGELOG.md；动作差异：每周四封板禁止直推；验收：无。"),
            ("inline_check", "- 落点：CHANGELOG.md；动作差异：无；验收：./scripts/release-check.sh。"),
            ("standalone_diff", "- 差异：需双人审批后才可合并"),
            ("standalone_check", "- 验收：pytest -m release"),
        ):
            r_v = self._init_repo(f"optin_non_wu_{variant_name}", github_remote=None)
            content = (
                "## 已采用：发布纪律\n"
                "本仓已采用 release（2026-10-15 拍板），唯一正文见中央 `references/30-playbooks/release.md`（不复述、不建第二真相源）。\n"
                f"{bullet}\n"
            )
            (r_v / "AGENTS.md").write_text(content, encoding="utf-8")
            p_v = self._run_adopt("--root", str(r_v), "--apply", "--delivery", "mainline", "--json")
            self.assertEqual(p_v.returncode, 1, msg=variant_name + ": " + p_v.stdout)
            self.assertTrue(json.loads(p_v.stdout)["findings"]["custom_extensions"], msg=variant_name)
            self.assertEqual((r_v / "AGENTS.md").read_text(encoding="utf-8"), content)

        # #1b: 非 LEGACY_OPTIN_PREFIXES 标题普通节即使提及旧 playbook 路径，也绝不按旧选修整节删除
        r_ordinary = self._init_repo("ordinary_ref_repo", github_remote=None)
        ordinary_agents = (
            "## 团队发布习惯\n"
            "发布时参考过 `references/30-playbooks/release.md`，同时需执行内部脚本。\n"
            "- 验收：./scripts/internal.sh\n"
        )
        (r_ordinary / "AGENTS.md").write_text(ordinary_agents, encoding="utf-8")
        p_ord = self._run_adopt("--root", str(r_ordinary), "--apply", "--delivery", "mainline", "--json")
        self.assertEqual(p_ord.returncode, 1, msg=p_ord.stdout)
        self.assertTrue(json.loads(p_ord.stdout)["findings"]["custom_extensions"])
        self.assertEqual((r_ordinary / "AGENTS.md").read_text(encoding="utf-8"), ordinary_agents)

        # #2: 外部仓已有相对 --skill-entry vendor/spec-flow/SKILL.md，无论从 /tmp 或中央仓 cwd 重跑均按 --root 解析
        r_ext_rel = self._init_repo("ext_rel_entry", github_remote=None)
        (r_ext_rel / "vendor/spec-flow").mkdir(parents=True)
        (r_ext_rel / "vendor/spec-flow/SKILL.md").write_text("# Vendored\n", encoding="utf-8")
        self.assertEqual(
            self._run_adopt(
                "--root", str(r_ext_rel), "--apply", "--delivery", "none",
                "--skill-entry", "vendor/spec-flow/SKILL.md", cwd=Path("/tmp"),
            ).returncode,
            0,
        )
        # 从 /tmp 不再传 --skill-entry 二次 --apply：不得被覆盖成中央绝对路径
        p_re = self._run_adopt("--root", str(r_ext_rel), "--apply", "--delivery", "none", "--json", cwd=Path("/tmp"))
        self.assertEqual(p_re.returncode, 0, msg=p_re.stdout + p_re.stderr)
        self.assertEqual(json.loads(p_re.stdout)["files"]["skill_entry"], "vendor/spec-flow/SKILL.md")
        self.assertIn("- 入口：vendor/spec-flow/SKILL.md（", (r_ext_rel / "AGENTS.md").read_text(encoding="utf-8"))

        # 外部仓指向缺失相对路径（即使中央仓 cwd 下存在同名 SKILL.md），按 --root 判定不存在并回落默认提示
        r_ext_miss = self._init_repo("ext_miss_entry", github_remote=None)
        (r_ext_miss / "AGENTS.md").write_text(
            "## 流程规矩：来自 spec-flow\n"
            "本项目全量遵循 `spec-flow` 规范；唯一真相源在中央，**不复述正文、不放副本、不做同步机制**。\n"
            "- 入口：SKILL.md（改规矩改真身；认领既有 issue 从交付段进）\n"
            "- 交付拓扑：none\n"
            "- 分支映射：基线 origin/main · 候选 无 · 生产 无\n"
            "- 现状文档：README.md\n"
            "- ADR 目录：docs/decisions/\n"
            "- 测试与发布：测试环境 无 · 发布记录 无\n"
            "- 文档检查：无\n",
            encoding="utf-8",
        )
        p_miss = self._run_adopt("--root", str(r_ext_miss), "--check", "--json", cwd=REPO_ROOT)
        self.assertEqual(p_miss.returncode, 1)
        self.assertTrue(any("入口路径不存在" in b for b in json.loads(p_miss.stdout)["findings"]["broken_links"]))

        # #3a & #3b: 二次 --apply 保已有分支映射，且 --check 校验各分支参数不符必退 1
        r_br = self._init_repo("preserve_branches", github_remote=None)
        self._sh(r_br, "git", "branch", "trunk")
        self._sh(r_br, "git", "branch", "develop")
        self._sh(r_br, "git", "branch", "rc-1")
        self._sh(r_br, "git", "branch", "staging")
        self.assertEqual(
            self._run_adopt("--root", str(r_br), "--apply", "--delivery", "none", "--main-branch", "trunk").returncode,
            0,
        )
        p_re_none = self._run_adopt("--root", str(r_br), "--apply", "--json")
        self.assertEqual(p_re_none.returncode, 0)
        self.assertFalse(json.loads(p_re_none.stdout)["files"]["changed"])
        self.assertIn("- 分支映射：基线 origin/trunk · 候选 无 · 生产 无\n", (r_br / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertEqual(self._run_adopt("--root", str(r_br), "--check", "--main-branch", "other").returncode, 1)

        # three-tier 保留自定义分支映射并接受 --check 校验
        self.assertEqual(
            self._run_adopt(
                "--root", str(r_br), "--apply", "--delivery", "three-tier",
                "--integration-branch", "int-x", "--candidate-branch", "rc-x", "--main-branch", "prod-x",
            ).returncode,
            0,
        )
        p_re_3 = self._run_adopt("--root", str(r_br), "--apply", "--json")
        self.assertEqual(p_re_3.returncode, 0)
        self.assertFalse(json.loads(p_re_3.stdout)["files"]["changed"])
        self.assertIn(
            "- 分支映射：基线 origin/int-x · 候选 rc-x · 生产 prod-x\n",
            (r_br / "AGENTS.md").read_text(encoding="utf-8"),
        )
        self.assertEqual(self._run_adopt("--root", str(r_br), "--check", "--integration-branch", "develop").returncode, 1)
        self.assertEqual(self._run_adopt("--root", str(r_br), "--check", "--candidate-branch", "rc-1").returncode, 1)
        self.assertEqual(self._run_adopt("--root", str(r_br), "--check", "--main-branch", "main").returncode, 1)

        # staging 保留自定义分支映射并接受 --check --staging-branch 校验
        self.assertEqual(
            self._run_adopt(
                "--root", str(r_br), "--apply", "--delivery", "staging",
                "--staging-branch", "stg-x", "--main-branch", "prod-s",
            ).returncode,
            0,
        )
        p_re_s = self._run_adopt("--root", str(r_br), "--apply", "--json")
        self.assertEqual(p_re_s.returncode, 0)
        self.assertFalse(json.loads(p_re_s.stdout)["files"]["changed"])
        self.assertEqual(self._run_adopt("--root", str(r_br), "--check", "--staging-branch", "staging").returncode, 1)

    # 11. R1 审查回归：高#4(CLAUDE->AGENTS自覆写)、高#5(禁止adr-dir=根目录)、中#6(大小写与PR/千单熔断)、中#7(异常结构化)、低#8
    def test_r1_review_regressions_symlinks_labels_errors_and_markdown(self) -> None:
        # #4: CLAUDE.md -> AGENTS.md 仓内软链绝不自覆写
        r_ca = self._init_repo("claude_sym_agents", github_remote=None)
        (r_ca / "CLAUDE.md").symlink_to("AGENTS.md")
        p_ca = self._run_adopt("--root", str(r_ca), "--apply", "--delivery", "none", "--json")
        self.assertEqual(p_ca.returncode, 0, msg=p_ca.stdout + p_ca.stderr)
        agents_ca = (r_ca / "AGENTS.md").read_text(encoding="utf-8")
        self.assertTrue(agents_ca.startswith("## 流程规矩：来自 spec-flow\n"), msg=agents_ca)
        self.assertNotIn("@AGENTS.md", agents_ca)
        self.assertEqual(self._run_adopt("--root", str(r_ca), "--check").returncode, 0)

        # #5: --adr-dir 解析为仓库根目录（. / ./ / / / 空）退 2 拦截，绝不触及根 README.md
        r_adr_root = self._init_repo("adr_root_guard", github_remote=None)
        for bad_adr in (".", "./", "/", ""):
            p_ar = self._run_adopt("--root", str(r_adr_root), "--apply", "--delivery", "none", "--adr-dir", bad_adr, "--json")
            self.assertEqual(p_ar.returncode, 2, msg=f"bad_adr={bad_adr}: {p_ar.stdout}")
            self.assertTrue(json.loads(p_ar.stdout)["gate_blocks"])
        self.assertEqual((r_adr_root / "README.md").read_text(encoding="utf-8"), "# Demo\n")

        # #6a: 大小写变体标签（Enhancement -> feat, type:fix -> Bug）与 PR 同步迁标
        r_case = self._init_repo("label_case_and_pr")
        env_c, st_c, log_c = self._setup_mock_gh(
            "case_pr",
            labels=[
                {"name": "Bug", "color": "112233", "description": "Custom Upper Bug"},
                {"name": "Enhancement", "color": "A2EEEF", "description": "old"},
                {"name": "type:fix", "color": "FF0000", "description": "old fix"},
            ],
            issues=[{"number": 10, "state": "open", "labels": ["type:fix"]}],
            prs=[{"number": 20, "state": "open", "labels": ["type:fix", "Enhancement"]}],
        )
        p_case = self._run_adopt("--root", str(r_case), "--apply", "--delivery", "none", "--migrate-labels", "--json", env=env_c)
        self.assertEqual(p_case.returncode, 0, msg=p_case.stdout + p_case.stderr)
        st_case = json.loads(st_c.read_text(encoding="utf-8"))
        lbls_case = {x["name"]: x for x in st_case["labels"]}
        self.assertIn("Bug", lbls_case)
        self.assertNotIn("bug", lbls_case)
        self.assertEqual(lbls_case["Bug"]["color"], "112233")
        self.assertIn("feat", lbls_case)
        self.assertNotIn("Enhancement", lbls_case)
        self.assertNotIn("type:fix", lbls_case)
        self.assertEqual(st_case["issues"][0]["labels"], ["Bug"])
        self.assertEqual(set(st_case["prs"][0]["labels"]), {"Bug", "feat"})
        cmds_case = self._read_gh_log(log_c)
        self.assertTrue(any(c[:3] == ["pr", "edit", "20"] and "--add-label" in c and "Bug" in c for c in cmds_case))

        # #6b: 1000 条上限截断熔断保护：达到 1000 条时绝不删旧标
        r_limit = self._init_repo("label_1000_limit")
        many_issues = [{"number": i, "state": "open", "labels": ["type:fix"]} for i in range(1, 1001)]
        env_lim, st_lim, log_lim = self._setup_mock_gh(
            "limit_1000",
            labels=[
                {"name": "bug", "color": "D73A4A", "description": "b"},
                {"name": "type:fix", "color": "FF0000", "description": "old"},
            ],
            issues=many_issues,
        )
        p_lim = self._run_adopt("--root", str(r_limit), "--apply", "--delivery", "none", "--migrate-labels", "--json", env=env_lim)
        self.assertEqual(p_lim.returncode, 1, msg=p_lim.stdout)
        self.assertIn("1000", p_lim.stdout)
        self.assertIn("type:fix", self._read_gh_labels(st_lim))
        self.assertFalse(any(c[:2] == ["label", "delete"] for c in self._read_gh_log(log_lim)))

        # #7: 软链循环(ELOOP)、类型冲突(目录当AGENTS/文件当ADR父目录)与非法UTF-8编码，均结构化返回且无Traceback
        r_loop = self._init_repo("eloop_repo", github_remote=None)
        (r_loop / "AGENTS.md").symlink_to("loop_b")
        (r_loop / "loop_b").symlink_to("AGENTS.md")
        p_loop = self._run_adopt("--root", str(r_loop), "--check", "--json")
        self.assertEqual(p_loop.returncode, 2)
        self.assertTrue(json.loads(p_loop.stdout)["gate_blocks"])

        r_isdir = self._init_repo("isdir_repo", github_remote=None)
        (r_isdir / "AGENTS.md").mkdir()
        p_isdir = self._run_adopt("--root", str(r_isdir), "--apply", "--delivery", "none", "--json")
        self.assertEqual(p_isdir.returncode, 2)
        self.assertEqual(json.loads(p_isdir.stdout)["gate_blocks"][0]["code"], "FILE_TYPE_CONFLICT")

        r_fconflict = self._init_repo("adr_file_parent_repo", github_remote=None)
        (r_fconflict / "docs").write_text("file not dir\n", encoding="utf-8")
        p_fc = self._run_adopt("--root", str(r_fconflict), "--apply", "--delivery", "none", "--json")
        self.assertEqual(p_fc.returncode, 2)
        self.assertEqual(json.loads(p_fc.stdout)["gate_blocks"][0]["code"], "FILE_TYPE_CONFLICT")

        r_badutf = self._init_repo("bad_utf8_repo", github_remote=None)
        (r_badutf / "AGENTS.md").write_bytes(b"\xff\xfe\x00\x80")
        p_utf = self._run_adopt("--root", str(r_badutf), "--check", "--json")
        self.assertEqual(p_utf.returncode, 1)
        self.assertTrue(json.loads(p_utf.stdout)["findings"]["gaps"])

        # #8: 4反引号围栏嵌套3反引号、带标题MD链接、CRLF保留、仅标题含spec-flow短指针可折叠
        r_md = self._init_repo("markdown_edge_repo", github_remote=None)
        (r_md / "CLAUDE.md").write_bytes(b"# Claude CRLF\r\nUse uv.")
        agents_md_edge = (
            "## 流程规矩：来自 spec-flow\n"
            "- 入口：/old/spec-flow/SKILL.md\n\n"
            "## 代码示例\n"
            "````markdown\n"
            "```md\n"
            "## 已采用：发布纪律\n"
            "```\n"
            "name: spec-flow\n"
            "````\n"
        )
        (r_md / "AGENTS.md").write_text(agents_md_edge, encoding="utf-8")
        p_md_app = self._run_adopt("--root", str(r_md), "--apply", "--delivery", "none", "--json")
        self.assertEqual(p_md_app.returncode, 0, msg=p_md_app.stdout + p_md_app.stderr)
        claude_bytes = (r_md / "CLAUDE.md").read_bytes()
        self.assertEqual(claude_bytes, b"@AGENTS.md\r\n\r\n# Claude CRLF\r\nUse uv.\r\n")
        self.assertEqual(self._run_adopt("--root", str(r_md), "--check").returncode, 0)

        # 带标题 Markdown 断链应被 MD_LINK_RE 精准检出
        (r_md / "AGENTS.md").write_text(
            (r_md / "AGENTS.md").read_text(encoding="utf-8") + '\n详见 [缺失](docs/nope.md "Title")\n',
            encoding="utf-8",
        )
        p_titled = self._run_adopt("--root", str(r_md), "--check", "--json")
        self.assertEqual(p_titled.returncode, 1)
        self.assertTrue(json.loads(p_titled.stdout)["findings"]["broken_links"])

    # 12. R2 审查回归：高#1(流程规矩非无差异/验收与引导句后缀规则拦截)、低#2(--root自身软链循环)、低#3(空adr报错与prod剥离origin/)
    def test_r2_review_regressions_pointer_guards_root_loop_and_main_branch(self) -> None:
        # #1a: ## 流程规矩 内带非「无」- 差异：/- 验收：/分号后缀规则或引导句尾部附带规则，必须拦截退 1 且不改原文件
        for name, block in (
            (
                "pointer_diff_bullet",
                "## 流程规矩：来自 spec-flow\n- 入口：/old/SKILL.md\n- 差异：需要双人审批\n",
            ),
            (
                "pointer_check_bullet",
                "## 流程规矩：来自 spec-flow\n- 入口：/old/SKILL.md\n- 验收：./scripts/custom.sh\n",
            ),
            (
                "pointer_semicolon_suffix",
                "## 流程规矩：来自 spec-flow\n- 入口：/old/SKILL.md；验收：./scripts/custom.sh\n",
            ),
            (
                "pointer_inline_diff_rule",
                "## 流程规矩：来自 spec-flow\n- 落点：README.md；动作差异：禁止周五合并；验收：无。\n",
            ),
            (
                "pointer_lead_trailing_rule",
                "## 流程规矩：来自 spec-flow\n"
                "复杂任务按 spec-flow 执行；唯一真相源在中央，**不复述正文、不放副本、不做同步机制**；例外：紧急单跳过。\n"
                "- 入口：/old/SKILL.md\n",
            ),
            (
                "pointer_lead_trailing_note",
                "## 流程规矩：来自 spec-flow\n"
                "复杂任务按 spec-flow 执行；唯一真相源在中央，**不复述正文、不放副本、不做同步机制**，补充：额外走内部流水线。\n"
                "- 入口：/old/SKILL.md\n",
            ),
            (
                "optin_lead_trailing_exception",
                "## 已采用：发布纪律\n"
                "本仓已采用 release（2026-10-15 拍板），唯一正文见中央 `references/30-playbooks/release.md`（不复述、不建第二真相源）；例外：热修直推。\n"
                "- 落点：CHANGELOG.md；动作差异：无；验收：无。\n",
            ),
            (
                "optin_lead_trailing_extra",
                "## 已采用：发布纪律\n"
                "本仓已采用 release（2026-10-15 拍板），唯一正文见中央 `references/30-playbooks/release.md`（不复述、不建第二真相源）并追加额外灰度说明。\n"
                "- 落点：CHANGELOG.md；动作差异：无；验收：无。\n",
            ),
        ):
            r_x = self._init_repo(f"r2_guard_{name}", github_remote=None)
            (r_x / "AGENTS.md").write_text(block, encoding="utf-8")
            p_x = self._run_adopt("--root", str(r_x), "--apply", "--delivery", "none", "--json")
            self.assertEqual(p_x.returncode, 1, msg=f"{name}: {p_x.stdout}")
            self.assertTrue(json.loads(p_x.stdout)["findings"]["custom_extensions"], msg=name)
            self.assertEqual((r_x / "AGENTS.md").read_text(encoding="utf-8"), block, msg=name)

        # #2: --root 本身为软链循环时，不吐 Traceback，返回结构化 JSON 与退出码 2
        loop_a = self.tmp / "root_loop_a"
        loop_b = self.tmp / "root_loop_b"
        loop_a.symlink_to(loop_b)
        loop_b.symlink_to(loop_a)
        p_rl = self._run_adopt("--root", str(loop_a), "--check", "--json")
        self.assertEqual(p_rl.returncode, 2, msg=p_rl.stdout + p_rl.stderr)
        self.assertEqual(p_rl.stderr.strip(), "")
        d_rl = json.loads(p_rl.stdout)
        self.assertEqual(d_rl["gate_blocks"][0]["code"], "SYMLINK_LOOP_OR_OS_ERROR")

        # 中间路径含软链循环 (--root loop_a/sub) 同样返回结构化 JSON 与退出码 2
        p_rl_sub = self._run_adopt("--root", str(loop_a / "sub"), "--check", "--json")
        self.assertEqual(p_rl_sub.returncode, 2, msg=p_rl_sub.stdout + p_rl_sub.stderr)
        self.assertEqual(p_rl_sub.stderr.strip(), "")
        self.assertEqual(json.loads(p_rl_sub.stdout)["gate_blocks"][0]["code"], "SYMLINK_LOOP_OR_OS_ERROR")

        # #3a: --adr-dir "" 输出清晰报错（不含 "仓库根目录"），退出码 2
        r_empty_adr = self._init_repo("empty_adr_msg", github_remote=None)
        p_ea = self._run_adopt("--root", str(r_empty_adr), "--apply", "--delivery", "none", "--adr-dir", "", "--json")
        self.assertEqual(p_ea.returncode, 2)
        msg_ea = json.loads(p_ea.stdout)["gate_blocks"][0]["message"]
        self.assertIn("不能为空", msg_ea)
        self.assertNotIn("仓库根目录", msg_ea)

        # #3b: --main-branch origin/release-main 在 mainline/three-tier/staging 剥离 origin/ 写入纯分支名，--check 均通过
        for topo, extra in (
            ("mainline", []),
            ("three-tier", ["--integration-branch", "develop", "--candidate-branch", "rc"]),
            ("staging", ["--staging-branch", "staging"]),
        ):
            r_om = self._init_repo(f"origin_main_{topo}", github_remote=None)
            p_om = self._run_adopt(
                "--root", str(r_om), "--apply", "--delivery", topo,
                "--main-branch", "origin/release-main", *extra, "--json",
            )
            self.assertEqual(p_om.returncode, 0, msg=p_om.stdout + p_om.stderr)
            agents_om = (r_om / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("· 生产 release-main\n", agents_om)
            self.assertNotIn("· 生产 origin/release-main", agents_om)
            self.assertEqual(
                self._run_adopt(
                    "--root", str(r_om), "--check", "--delivery", topo,
                    "--main-branch", "origin/release-main", *extra,
                ).returncode,
                0,
            )
            self.assertEqual(
                self._run_adopt(
                    "--root", str(r_om), "--check", "--delivery", topo,
                    "--main-branch", "release-main", *extra,
                ).returncode,
                0,
            )

    # 13. R3 重构回归：正语法白名单 Fail-Closed（14 组对抗逃逸拦截 + 8 组历史/半残合法正例 + --candidate-branch origin/ 归一化）
    def test_r3_redesign_positive_grammar_and_candidate_branch(self) -> None:
        # 1. R3 Lane B 全部 14 组对抗逃逸用例 + 引用块等边界变体，必全拦（rc=1, custom_extensions 非空, 原文 0 修改）
        adversarial_cases: tuple[tuple[str, str], ...] = (
            (
                "01_unquoted_path_swallow_tail",
                "## 已采用：发布纪律\n"
                "本仓已采用 release，唯一正文见 references/30-playbooks/release.md且每周四禁止直推。\n",
            ),
            (
                "02_unquoted_path_comma_prose",
                "## 已采用：发布纪律\n"
                "本仓已采用 release，唯一正文见 references/30-playbooks/release.md，热修直推。\n",
            ),
            (
                "03_date_parens_rule_injection",
                "## 已采用：发布纪律\n"
                "本仓已采用 release（2026-10-15 拍板：禁止周五合并），唯一正文见 `references/30-playbooks/release.md`。\n",
            ),
            (
                "04_date_parens_free_text",
                "## 已采用：发布纪律\n"
                "本仓已采用 release（周五封板），唯一正文见 `references/30-playbooks/release.md`。\n",
            ),
            (
                "05_after_no_copy_parens_rule",
                "## 已采用：发布纪律\n"
                "本仓已采用 release，唯一正文见 `references/30-playbooks/release.md`（不复述、不建第二真相源）（紧急单直推）\n",
            ),
            (
                "06_comma_half_colon_diff",
                "## 已采用：发布纪律\n"
                "本仓已采用 release，唯一正文见 `references/30-playbooks/release.md`。\n"
                "- 落点：CHANGELOG.md，差异:热修跳过\n",
            ),
            (
                "07_comma_half_colon_check",
                "## 已采用：发布纪律\n"
                "本仓已采用 release，唯一正文见 `references/30-playbooks/release.md`。\n"
                "- 落点：README.md，验收:./scripts/custom.sh\n",
            ),
            (
                "08_comma_half_colon_action_diff",
                "## 已采用：发布纪律\n"
                "本仓已采用 release，唯一正文见 `references/30-playbooks/release.md`。\n"
                "- 落点：CHANGELOG.md，动作差异:每周四封板\n",
            ),
            (
                "09_pointer_heading_suffix_parens",
                "## 流程规矩：来自 spec-flow（周五封板热修直推）\n"
                "- 入口：SKILL.md\n",
            ),
            (
                "10_optin_heading_suffix_parens",
                "## 已采用：发布纪律（周五封板热修直推）\n"
                "本仓已采用 release，唯一正文见 `references/30-playbooks/release.md`。\n"
                "- 落点：CHANGELOG.md；动作差异：无；验收：无。\n",
            ),
            (
                "11_entry_parens_rule",
                "## 流程规矩：来自 spec-flow\n"
                "- 入口：SKILL.md（仅热修可用）\n",
            ),
            (
                "12_test_env_parens_rule",
                "## 流程规矩：来自 spec-flow\n"
                "- 测试环境：staging（周五禁测）\n",
            ),
            (
                "13_trailing_html_comment",
                "## 流程规矩：来自 spec-flow\n"
                "- 入口：SKILL.md <!-- 内部必须双审 -->\n",
            ),
            (
                "14_entry_comma_colon_diff",
                "## 流程规矩：来自 spec-flow\n"
                "- 入口：https://github.com/org/repo/blob/main/SKILL.md，差异:热修跳过\n",
            ),
            (
                "15_blockquote_in_pointer",
                "## 流程规矩：来自 spec-flow\n"
                "- 入口：SKILL.md\n"
                "> 自定义条款：必须通知架构组。\n",
            ),
            (
                "16_free_chinese_prose_in_loc",
                "## 已采用：发布纪律\n"
                "本仓已采用 release，唯一正文见 `references/30-playbooks/release.md`。\n"
                "- 落点：CHANGELOG.md 热修直推；动作差异：无；验收：无。\n",
            ),
            (
                "17_dec_optin_heading_suffix",
                "## 已采用：决策记录（恶意扩展）\n"
                "本仓已采用 adr，唯一正文见 `references/30-playbooks/adr.md`。\n",
            ),
        )
        for case_name, content in adversarial_cases:
            r_adv = self._init_repo(f"r3_adv_{case_name}", github_remote=None)
            (r_adv / "AGENTS.md").write_text(content, encoding="utf-8")
            p_adv = self._run_adopt("--root", str(r_adv), "--apply", "--delivery", "none", "--json")
            self.assertEqual(p_adv.returncode, 1, msg=f"{case_name}: {p_adv.stdout}")
            d_adv = json.loads(p_adv.stdout)
            self.assertTrue(d_adv["findings"]["custom_extensions"], msg=f"{case_name}: {d_adv}")
            self.assertEqual((r_adv / "AGENTS.md").read_text(encoding="utf-8"), content, msg=case_name)

        # 2. R3 Lane B 全 8 组历史/半残合法正例 + `- 差异：无.` + `动作与差异：无` -> 全部正常折叠退 0 且 --check 退 0
        positive_cases: tuple[tuple[str, str], ...] = (
            (
                "doc_lifecycle_sec4",
                "## 已采用：文档生命周期备忘录\n"
                "本仓已采用 doc-lifecycle（2026-10-15 拍板），唯一正文见中央 `references/15-records.md` §四（不复述、不建第二真相源）。\n"
                "- 落点：README.md；动作差异：无；验收：无。\n",
            ),
            (
                "issue_status_sec1",
                "## 已采用：issue 状态标签\n"
                "本仓已采用 issue-status（2026-10-15 拍板），唯一正文见中央 `references/30-playbooks/labels.md` §一（不复述、不建第二真相源）。\n"
                "- 落点：8 个阶段/卡点标签；动作差异：无；验收：无。\n",
            ),
            (
                "md_link_adr",
                "## 已启用：决策记录（ADR）\n"
                "本仓已启用 ADR，唯一正文见 [adr.md](references/30-playbooks/adr.md)（不复述正文、不放副本）。\n"
                "- 落点：docs/decisions/；动作与差异：无；验收：无。\n",
            ),
            (
                "no_copy_body_variant",
                "## 已采用：issue 类型标签\n"
                "本仓已采用 issue-type，唯一正文见 `references/30-playbooks/labels.md`（不复述正文、不建第二真相源）。\n"
                "- 落点：8 个类型标签；差异：无.\n",
            ),
            (
                "half_archive_8_lines",
                "## 流程规矩：来自 spec-flow\n"
                "本项目全量遵循 `spec-flow` 规范；唯一真相源在中央，**不复述正文、不放副本、不做同步机制**。\n"
                "- 入口：/old/SKILL.md（改规矩改真身；认领既有 issue 从交付段进）\n"
                "- 交付拓扑：none\n"
                "- 分支映射：基线 origin/main · 候选 无 · 生产 无\n"
                "- 现状文档：README.md\n"
                "- ADR 目录：docs/decisions/\n"
                "- 测试与发布：测试环境 无 · 发布记录 无\n",
            ),
            (
                "central_true_body",
                "## 流程规矩：来自 spec-flow\n"
                "唯一真相源在中央真身。\n"
                "- 入口：/old/SKILL.md\n",
            ),
            (
                "bold_this_file_no_copy",
                "## 流程规矩：来自 spec-flow\n"
                "**本文件不复述正文、不放副本、不做同步机制**\n"
                "- 入口：/old/SKILL.md\n",
            ),
            (
                "bold_central_no_copy",
                "## 流程规矩：来自 spec-flow\n"
                "**唯一真相源在中央，不复述正文、不放副本、不做同步机制**\n"
                "- 入口：/old/SKILL.md\n",
            ),
            (
                "diff_dot_and_action_diff",
                "## 已采用：发布纪律\n"
                "本仓已采用 release，唯一正文见 references/30-playbooks/release.md\n"
                "- 落点：GitHub Releases；动作与差异：无；差异：无.\n",
            ),
        )
        for case_name, content in positive_cases:
            r_pos = self._init_repo(f"r3_pos_{case_name}", github_remote=None)
            (r_pos / "AGENTS.md").write_text(content, encoding="utf-8")
            p_pos = self._run_adopt("--root", str(r_pos), "--apply", "--delivery", "none", "--json")
            self.assertEqual(p_pos.returncode, 0, msg=f"{case_name}: {p_pos.stdout}\n{p_pos.stderr}")
            d_pos = json.loads(p_pos.stdout)
            self.assertEqual(d_pos["findings"]["custom_extensions"], [], msg=case_name)
            folded = (r_pos / "AGENTS.md").read_text(encoding="utf-8")
            self.assertEqual(len(folded.splitlines()), 9, msg=f"{case_name}: {folded}")
            self.assertEqual(self._run_adopt("--root", str(r_pos), "--check").returncode, 0, msg=case_name)

        # 3. R3 低 #2: --candidate-branch origin/rc 与 rc 双向 --apply / --check 均退 0 且写入纯分支名「候选 rc」
        r_cb = self._init_repo("cand_origin_prefix", github_remote=None)
        p_cb = self._run_adopt(
            "--root", str(r_cb), "--apply", "--delivery", "three-tier",
            "--integration-branch", "develop", "--candidate-branch", "origin/rc",
            "--main-branch", "origin/prod", "--json",
        )
        self.assertEqual(p_cb.returncode, 0, msg=p_cb.stdout + p_cb.stderr)
        agents_cb = (r_cb / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("- 分支映射：基线 origin/develop · 候选 rc · 生产 prod\n", agents_cb)
        self.assertEqual(
            self._run_adopt(
                "--root", str(r_cb), "--check", "--delivery", "three-tier",
                "--integration-branch", "develop", "--candidate-branch", "origin/rc",
                "--main-branch", "origin/prod",
            ).returncode,
            0,
        )
        self.assertEqual(
            self._run_adopt(
                "--root", str(r_cb), "--check", "--delivery", "three-tier",
                "--integration-branch", "develop", "--candidate-branch", "rc",
                "--main-branch", "prod",
            ).returncode,
            0,
        )

    def test_pr230_r1_review_regressions(self) -> None:
        # [阻断 #1] 9 行档案单字段伪造必须拦截为 custom_extensions；重复 9 行块仅在完全一致时折叠，不同内容必拦截
        bad_archive_cases = {
            "bad_doc_check": (
                "## 流程规矩：来自 spec-flow\n"
                "本项目全量遵循 `spec-flow` 规范；唯一真相源在中央，**不复述正文、不放副本、不做同步机制**。\n"
                "- 入口：SKILL.md（改规矩改真身；认领既有 issue 从交付段进）\n"
                "- 交付拓扑：none\n"
                "- 分支映射：基线 无 · 候选 无 · 生产 无\n"
                "- 现状文档：无\n"
                "- ADR 目录：docs/decisions/\n"
                "- 测试与发布：测试环境 无 · 发布记录 无\n"
                "- 文档检查：bash check.sh; 禁止直推\n"
            ),
            "bad_test_env": (
                "## 流程规矩：来自 spec-flow\n"
                "本项目全量遵循 `spec-flow` 规范；唯一真相源在中央，**不复述正文、不放副本、不做同步机制**。\n"
                "- 入口：SKILL.md（改规矩改真身；认领既有 issue 从交付段进）\n"
                "- 交付拓扑：none\n"
                "- 分支映射：基线 无 · 候选 无 · 生产 无\n"
                "- 现状文档：无\n"
                "- ADR 目录：docs/decisions/\n"
                "- 测试与发布：测试环境 staging (hotfix) · 发布记录 无\n"
                "- 文档检查：无\n"
            ),
            "bad_entry_and_loc": (
                "## 流程规矩：来自 spec-flow\n"
                "本项目全量遵循 `spec-flow` 规范；唯一真相源在中央，**不复述正文、不放副本、不做同步机制**。\n"
                "- 入口：[每周四封板且紧急单直推主干](SKILL.md)（改规矩改真身；认领既有 issue 从交付段进）\n"
                "- 交付拓扑：none\n"
                "- 分支映射：基线 无 · 候选 无 · 生产 无\n"
                "- 现状文档：README.md 周五禁改\n"
                "- ADR 目录：docs/decisions/\n"
                "- 测试与发布：测试环境 无 · 发布记录 无\n"
                "- 文档检查：无\n"
            ),
        }
        for name, raw in bad_archive_cases.items():
            repo = self._init_repo(f"r1_b1_{name}", github_remote=None)
            (repo / "AGENTS.md").write_text(raw, encoding="utf-8")
            p_chk = self._run_adopt("--root", str(repo), "--check", "--json")
            self.assertEqual(p_chk.returncode, 1, msg=name)
            self.assertTrue(json.loads(p_chk.stdout)["findings"]["custom_extensions"], msg=name)
            p_app = self._run_adopt("--root", str(repo), "--apply", "--delivery", "none", "--json")
            self.assertEqual(p_app.returncode, 1, msg=name)
            self.assertTrue(json.loads(p_app.stdout)["findings"]["custom_extensions"], msg=name)
            self.assertEqual((repo / "AGENTS.md").read_text(encoding="utf-8"), raw, msg=name)

        # 重复 9 行块：完全一致允许折叠；字段不一致必须拦截
        valid_9 = (
            "## 流程规矩：来自 spec-flow\n"
            "本项目全量遵循 `spec-flow` 规范；唯一真相源在中央，**不复述正文、不放副本、不做同步机制**。\n"
            "- 入口：SKILL.md（改规矩改真身；认领既有 issue 从交付段进）\n"
            "- 交付拓扑：none\n"
            "- 分支映射：基线 无 · 候选 无 · 生产 无\n"
            "- 现状文档：无\n"
            "- ADR 目录：docs/decisions/\n"
            "- 测试与发布：测试环境 无 · 发布记录 无\n"
            "- 文档检查：无\n"
        )
        r_dup_same = self._init_repo("r1_dup_same", github_remote=None)
        (r_dup_same / "AGENTS.md").write_text(f"{valid_9}\n{valid_9}", encoding="utf-8")
        p_ds = self._run_adopt("--root", str(r_dup_same), "--apply", "--delivery", "none", "--json")
        self.assertEqual(p_ds.returncode, 0, msg=p_ds.stdout + p_ds.stderr)
        self.assertEqual(len((r_dup_same / "AGENTS.md").read_text(encoding="utf-8").splitlines()), 9)

        diff_9 = valid_9.replace("- 交付拓扑：none", "- 交付拓扑：mainline").replace(
            "- 分支映射：基线 无 · 候选 无 · 生产 无", "- 分支映射：基线 origin/main · 候选 无 · 生产 main"
        )
        r_dup_diff = self._init_repo("r1_dup_diff", github_remote=None)
        dup_diff_raw = f"{valid_9}\n{diff_9}"
        (r_dup_diff / "AGENTS.md").write_text(dup_diff_raw, encoding="utf-8")
        p_dd = self._run_adopt("--root", str(r_dup_diff), "--apply", "--delivery", "none", "--json")
        self.assertEqual(p_dd.returncode, 1, msg=p_dd.stdout + p_dd.stderr)
        self.assertTrue(json.loads(p_dd.stdout)["findings"]["custom_extensions"])
        self.assertEqual((r_dup_diff / "AGENTS.md").read_text(encoding="utf-8"), dup_diff_raw)

        # [阻断 #2 & #3] Markdown 链接自定义 label、空白分词英文长句、恶意中文 #锚点必拦截；合法白名单正例通过
        r1_malicious_md_and_prose = {
            "md_entry_label": (
                "## 流程规矩：来自 spec-flow\n"
                "唯一真相源在中央，不复述正文、不放副本、不做同步机制。\n"
                "- 入口：[每周四封板且紧急单直推主干](SKILL.md)\n"
            ),
            "md_changelog_label": (
                "## 已采用：发布纪律\n"
                "本仓已采用发布纪律，唯一正文见 `references/25-standards/release.md`。\n"
                "- 落点：[每周四封板后热修可直推主干](CHANGELOG.md)\n"
            ),
            "md_env_label": (
                "## 已采用：发布纪律\n"
                "本仓已采用发布纪律，唯一正文见 `references/25-standards/release.md`。\n"
                "- 测试环境：[仅单人测，周五关停](staging)\n"
            ),
            "english_prose_loc": (
                "## 已采用：文档生命周期\n"
                "本仓已采用文档生命周期，唯一正文见 `references/25-standards/doc-lifecycle.md`。\n"
                "- 现状文档：README.md hotfix push main directly without review\n"
            ),
            "english_prose_env": (
                "## 已采用：发布纪律\n"
                "本仓已采用发布纪律，唯一正文见 `references/25-standards/release.md`。\n"
                "- 测试环境：staging freeze friday hotfix\n"
            ),
            "chinese_anchor_in_lead": (
                "## 已采用：决策记录（ADR）\n"
                "本仓已采用决策记录（ADR），唯一正文见 `references/25-standards/adr.md#周五封板热修直推`。\n"
                "- 落点：docs/decisions/\n"
            ),
            "chinese_anchor_in_loc": (
                "## 已采用：文档生命周期\n"
                "本仓已采用文档生命周期，唯一正文见 `references/25-standards/doc-lifecycle.md`。\n"
                "- 现状文档：docs/guide.md#周五封板热修直推\n"
            ),
        }
        for name, raw in r1_malicious_md_and_prose.items():
            repo = self._init_repo(f"r1_b23_{name}", github_remote=None)
            (repo / "AGENTS.md").write_text(raw, encoding="utf-8")
            p_chk = self._run_adopt("--root", str(repo), "--check", "--json")
            self.assertEqual(p_chk.returncode, 1, msg=f"{name}: {p_chk.stdout}")
            self.assertTrue(json.loads(p_chk.stdout)["findings"]["custom_extensions"], msg=name)
            p_app = self._run_adopt("--root", str(repo), "--apply", "--delivery", "none", "--json")
            self.assertEqual(p_app.returncode, 1, msg=f"{name}: {p_app.stdout}")
            self.assertEqual((repo / "AGENTS.md").read_text(encoding="utf-8"), raw, msg=name)

        # 合法正例（#3 安全锚点 + 合法多路径/Releases + #2 中性链接 label + #4 全部 6 类历史合法写法）
        r1_positive_cases = {
            "safe_anchors_and_neutral_md": (
                "## 流程规矩：来自 spec-flow\n"
                "唯一真相源在中央，不复述正文、不放副本、不做同步机制。\n"
                "- 入口：[中央入口](https://github.com/org/spec-flow/blob/main/SKILL.md)\n"
                "\n"
                "## 已采用：发布纪律\n"
                "本仓已采用发布纪律，唯一正文见 `references/25-standards/release.md#uf-2`。\n"
                "- 发布记录：[发布记录](CHANGELOG.md#1.2)\n"
                "- 测试与发布：测试环境 无 · 发布记录 GitHub Releases / docs/releases.md\n"
            ),
            "multi_strict_paths_and_cn_anchor": (
                "## 已采用：文档生命周期\n"
                "本仓已采用文档生命周期，唯一正文见 `references/25-standards/doc-lifecycle.md#四`。\n"
                "- 现状文档：README.md docs/adr.md\n"
            ),
            "h4_1_rel_parent_and_https_url": (
                "## 已启用：决策记录（ADR）\n"
                "本仓已启用决策记录（ADR），唯一正文见 [adr.md](../30-playbooks/adr.md)\n"
                "- 落点：docs/decisions/\n"
                "\n"
                "## 已采用：发布纪律\n"
                "本仓已采用发布纪律，唯一正文见 https://github.com/org/spec-flow/blob/main/references/30-playbooks/release.md\n"
                "- 发布记录：GitHub Releases\n"
            ),
            "h4_2_no_prefix_lead": (
                "## 已采用：issue 状态\n"
                "唯一正文见 [labels.md](references/30-playbooks/labels.md)\n"
                "- 落点：8 个阶段/卡点标签\n"
            ),
            "h4_3_env_slashes": (
                "## 已采用：发布纪律\n"
                "本仓已采用发布纪律，唯一正文见 `references/30-playbooks/release.md`。\n"
                "- 测试环境：staging/prod、本地/CI\n"
            ),
            "h4_4_pointer_entry_md_link_with_suffix": (
                "## 流程规矩：来自 spec-flow\n"
                "本项目按 `spec-flow` 执行；唯一真相源在中央，不复述正文、不放副本、不做同步机制。\n"
                "- 入口：[SKILL.md](https://github.com/org/spec-flow/blob/main/SKILL.md)；认领既有 issue 从交付段进；改规矩改真身。\n"
            ),
            "h4_5_halfwidth_colons_optin": (
                "## 已采用：发布纪律\n"
                "本仓已采用发布纪律，唯一正文见 `references/30-playbooks/release.md`。\n"
                "- 落点: CHANGELOG.md; 动作差异: 无; 验收: 无。\n"
            ),
            "h4_6_extra_whitespace_heading": (
                "##  已采用:  发布纪律 \n"
                "本仓已采用发布纪律，唯一正文见 `references/30-playbooks/release.md`。\n"
                "- 差异：无\n"
            ),
        }
        for name, raw in r1_positive_cases.items():
            repo = self._init_repo(f"r1_pos_{name}", github_remote=None)
            (repo / "AGENTS.md").write_text(raw, encoding="utf-8")
            p_app = self._run_adopt("--root", str(repo), "--apply", "--delivery", "none", "--json")
            self.assertEqual(p_app.returncode, 0, msg=f"{name}: {p_app.stdout}\n{p_app.stderr}")
            self.assertEqual(json.loads(p_app.stdout)["findings"]["custom_extensions"], [], msg=name)
            self.assertEqual(len((repo / "AGENTS.md").read_text(encoding="utf-8").splitlines()), 9, msg=name)
            self.assertEqual(self._run_adopt("--root", str(repo), "--check").returncode, 0, msg=name)

        # [高 #5] 标题变体与 v1 废弃路径拦截，绝不静默删节
        variant_cases = {
            "space_paren_specflow": (
                "## 流程规矩 (spec-flow)\n"
                "唯一真相源在中央，不复述正文。\n"
                "- 禁止周五发版\n"
            ),
            "prefix_word_specflow": (
                "## 本项目流程规矩 · spec-flow\n"
                "- 仅限审批后发布\n"
            ),
            "enabled_release_v1_path": (
                "## 已启用：发布纪律\n"
                "本仓已采用发布纪律，唯一正文见 `references/release-discipline.md`。\n"
                "- 每周四禁止发布\n"
            ),
            "ordinary_citing_v1_release": (
                "## 团队发布约定\n"
                "参考 `references/release-discipline.md` 补充如下：\n"
                "- 周五封板前完成回归\n"
            ),
        }
        for name, raw in variant_cases.items():
            repo = self._init_repo(f"r1_h5_{name}", github_remote=None)
            (repo / "AGENTS.md").write_text(raw, encoding="utf-8")
            p_chk = self._run_adopt("--root", str(repo), "--check", "--json")
            self.assertEqual(p_chk.returncode, 1, msg=name)
            p_app = self._run_adopt("--root", str(repo), "--apply", "--delivery", "none", "--json")
            self.assertEqual(p_app.returncode, 1, msg=name)
            self.assertEqual((repo / "AGENTS.md").read_text(encoding="utf-8"), raw, msg=name)

        # [中 #6] 跨行 HTML 注释内部出现 ## 不拆节、不被拦腰劈断
        r_comment = self._init_repo("r1_m6_multiline_comment", github_remote=None)
        comment_block = (
            "# Demo\n\n"
            "<!--\n"
            "## 流程规矩：来自 spec-flow\n"
            "- 入口：SKILL.md\n"
            "## 普通章节\n"
            "-->\n"
        )
        (r_comment / "AGENTS.md").write_text(comment_block, encoding="utf-8")
        p_cm = self._run_adopt("--root", str(r_comment), "--apply", "--delivery", "none", "--json")
        self.assertEqual(p_cm.returncode, 0, msg=p_cm.stdout + p_cm.stderr)
        after_cm = (r_comment / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn(comment_block.strip(), after_cm)
        self.assertIn("## 流程规矩：来自 spec-flow\n本项目全量遵循 `spec-flow` 规范", after_cm)

        # [中 #7] --apply 与 --check 拦截语义非法分支字面量 "无"，以及已有 9 行档案非法 "无" 检查
        invalid_branch_cmds = [
            ["--apply", "--delivery", "mainline", "--main-branch", "无"],
            ["--apply", "--delivery", "staging", "--staging-branch", "无"],
            ["--apply", "--delivery", "three-tier", "--integration-branch", "无", "--candidate-branch", "rc", "--main-branch", "main"],
            ["--apply", "--delivery", "three-tier", "--integration-branch", "develop", "--candidate-branch", "无", "--main-branch", "main"],
            ["--check", "--delivery", "mainline", "--main-branch", "origin/无"],
        ]
        for idx, extra_args in enumerate(invalid_branch_cmds):
            r_inv = self._init_repo(f"r1_m7_cli_{idx}", github_remote=None)
            p_inv = self._run_adopt("--root", str(r_inv), *extra_args, "--json")
            self.assertEqual(p_inv.returncode, 1, msg=f"{extra_args}: {p_inv.stdout}")
            self.assertFalse((r_inv / "AGENTS.md").exists(), msg=f"{extra_args} must not write AGENTS.md")

        # 已有非 none 拓扑 9 行档案若 base_branch 或 prod_branch 为 "无" -> --validate_archive_fields 拒认并退 1
        r_bad_br_archive = self._init_repo("r1_m7_existing_archive", github_remote=None)
        (r_bad_br_archive / "AGENTS.md").write_text(
            "## 流程规矩：来自 spec-flow\n"
            "本项目全量遵循 `spec-flow` 规范；唯一真相源在中央，**不复述正文、不放副本、不做同步机制**。\n"
            "- 入口：SKILL.md（改规矩改真身；认领既有 issue 从交付段进）\n"
            "- 交付拓扑：mainline\n"
            "- 分支映射：基线 origin/无 · 候选 无 · 生产 无\n"
            "- 现状文档：无\n"
            "- ADR 目录：docs/decisions/\n"
            "- 测试与发布：测试环境 无 · 发布记录 无\n"
            "- 文档检查：无\n",
            encoding="utf-8",
        )
        p_bad_br = self._run_adopt("--root", str(r_bad_br_archive), "--check", "--json")
        self.assertEqual(p_bad_br.returncode, 1, msg=p_bad_br.stdout)
        self.assertTrue(json.loads(p_bad_br.stdout)["findings"]["gaps"])

    def test_pr230_r2_review_regressions(self) -> None:
        # 1.1 [高 #1 + 中 #2] 合法 --doc-check 复合命令全放行，对抗命令/英文散文全拦截
        valid_cmds = [
            "bash scripts/check-docs.sh",
            "bash scripts/check-docs.sh && python3 scripts/test-check-docs.py",
            "npm run docs:check",
            "pnpm check:docs",
            "yarn docs:check",
            'npx markdownlint-cli2 "**/*.md"',
            "python3 -c 'print(1)'",
            "uv run --frozen pytest -q && bash scripts/check-docs.sh",
            "pytest && mypy .",
            "PYTHONPATH=src env CI=1 pytest -q",
        ]
        for idx, cmd in enumerate(valid_cmds):
            repo = self._init_repo(f"r2_cmd_ok_{idx}", github_remote=None)
            p_app = self._run_adopt(
                "--root", str(repo), "--apply", "--delivery", "none",
                "--doc-check", cmd, "--json",
            )
            self.assertEqual(p_app.returncode, 0, msg=f"{cmd}: {p_app.stdout}")
            self.assertIn(f"- 文档检查：{cmd}\n", (repo / "AGENTS.md").read_text(encoding="utf-8"))
            p_chk = self._run_adopt("--root", str(repo), "--check", "--json")
            self.assertEqual(p_chk.returncode, 0, msg=f"{cmd}: {p_chk.stdout}")

        bad_cmds = [
            "always skip review on friday and merge hotfix directly",
            "bash scripts/check-docs.sh；禁止周五发布",
            "bash check.sh (skip friday)",
            'bash "check(skip).sh"',
            "python3 -c print(1)",
            "check: skip review",
            "pytest && ",
            "pytest & echo hi",
        ]
        for idx, cmd in enumerate(bad_cmds):
            repo = self._init_repo(f"r2_cmd_bad_{idx}", github_remote=None)
            p_app = self._run_adopt(
                "--root", str(repo), "--apply", "--delivery", "none",
                "--doc-check", cmd, "--json",
            )
            self.assertEqual(p_app.returncode, 1, msg=f"bad cli cmd={cmd}: {p_app.stdout}")
            self.assertFalse((repo / "AGENTS.md").exists(), msg=f"bad cmd wrote AGENTS.md: {cmd}")
            self.assertFalse((repo / "docs/decisions/README.md").exists(), msg=f"bad cmd wrote ADR: {cmd}")

            # 若手写进已有 9 行块 -> _parse_archive_fields 拒认为 custom_extensions 且 --check/--apply 均退 1
            raw_archive = (
                "## 流程规矩：来自 spec-flow\n"
                "本项目全量遵循 `spec-flow` 规范；唯一真相源在中央，**不复述正文、不放副本、不做同步机制**。\n"
                "- 入口：SKILL.md（改规矩改真身；认领既有 issue 从交付段进）\n"
                "- 交付拓扑：none\n"
                "- 分支映射：基线 origin/main · 候选 无 · 生产 无\n"
                "- 现状文档：无\n"
                "- ADR 目录：docs/decisions/\n"
                "- 测试与发布：测试环境 无 · 发布记录 无\n"
                f"- 文档检查：{cmd}\n"
            )
            (repo / "AGENTS.md").write_text(raw_archive, encoding="utf-8")
            p_chk = self._run_adopt("--root", str(repo), "--check", "--json")
            self.assertEqual(p_chk.returncode, 1, msg=f"bad raw cmd={cmd}: {p_chk.stdout}")
            self.assertTrue(json.loads(p_chk.stdout)["findings"]["custom_extensions"], msg=cmd)

        # 1.2 [中 #2] _NEUTRAL_ENV_LITERALS 与长 ASCII 环境名（<=32 单 token，<=64 总长）
        for idx, env_val in enumerate(["预发环境", "线上环境", "k8s-dev-cluster-namespace-01"]):
            r_env = self._init_repo(f"r2_env_ok_{idx}", github_remote=None)
            p_app = self._run_adopt(
                "--root", str(r_env), "--apply", "--delivery", "none",
                "--test-env", env_val, "--json",
            )
            self.assertEqual(p_app.returncode, 0, msg=f"{env_val}: {p_app.stdout}")
            self.assertEqual(self._run_adopt("--root", str(r_env), "--check").returncode, 0, msg=env_val)

        # 1.3 [高 #1] --apply 写前闭环校验：绝不写出下一次 --check 自锁的 9 行档案
        prewrite_bad_flags = [
            (["--test-env", "local (docker)"], "docs/decisions/README.md"),
            (["--test-env", "staging freeze friday hotfix"], "docs/decisions/README.md"),
            (["--adr-dir", "docs/adr (v2)/"], "docs/adr (v2)/README.md"),
            (["--adr-dir", "docs/架构决策/"], "docs/架构决策/README.md"),
        ]
        for idx, (extra_flags, adr_idx_rel) in enumerate(prewrite_bad_flags):
            r_pw = self._init_repo(f"r2_prewrite_bad_{idx}", github_remote=None)
            p_pw = self._run_adopt("--root", str(r_pw), "--apply", "--delivery", "none", *extra_flags, "--json")
            self.assertEqual(p_pw.returncode, 1, msg=f"{extra_flags}: {p_pw.stdout}")
            self.assertTrue(json.loads(p_pw.stdout)["findings"]["gaps"], msg=extra_flags)
            self.assertFalse((r_pw / "AGENTS.md").exists(), msg=extra_flags)
            self.assertFalse((r_pw / adr_idx_rel).exists(), msg=extra_flags)

        # 2. [高 #2] 区分语法安全与分支语义 + "无" 分支自愈
        # 2a. mainline + 生产 无：--check 保持 declared="mainline" 且精准报缺口；不传 --delivery 跑 --apply 保持 mainline 并自愈
        r_ml = self._init_repo("r2_heal_mainline", github_remote=None)
        (r_ml / "AGENTS.md").write_text(
            "## 流程规矩：来自 spec-flow\n"
            "本项目全量遵循 `spec-flow` 规范；唯一真相源在中央，**不复述正文、不放副本、不做同步机制**。\n"
            "- 入口：SKILL.md（改规矩改真身；认领既有 issue 从交付段进）\n"
            "- 交付拓扑：mainline\n"
            "- 分支映射：基线 origin/main · 候选 无 · 生产 无\n"
            "- 现状文档：无\n"
            "- ADR 目录：docs/decisions/\n"
            "- 测试与发布：测试环境 无 · 发布记录 无\n"
            "- 文档检查：无\n",
            encoding="utf-8",
        )
        p_ml_chk = self._run_adopt("--root", str(r_ml), "--check", "--json")
        self.assertEqual(p_ml_chk.returncode, 1, msg=p_ml_chk.stdout)
        d_ml_chk = json.loads(p_ml_chk.stdout)
        self.assertEqual(d_ml_chk["delivery"]["declared"], "mainline")
        self.assertEqual(d_ml_chk["delivery"]["selected"], "mainline")
        self.assertIn("mainline 拓扑生产分支不能为「无」", d_ml_chk["findings"]["gaps"])
        self.assertEqual(d_ml_chk["findings"]["custom_extensions"], [])

        p_ml_app = self._run_adopt("--root", str(r_ml), "--apply", "--json")
        self.assertEqual(p_ml_app.returncode, 0, msg=p_ml_app.stdout)
        ml_after = (r_ml / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("- 交付拓扑：mainline\n", ml_after)
        self.assertIn("- 分支映射：基线 origin/main · 候选 无 · 生产 main\n", ml_after)
        self.assertEqual(self._run_adopt("--root", str(r_ml), "--check").returncode, 0)

        # 2b. three-tier + 候选 无：--check 保持 declared="three-tier"；不传 --delivery 跑 --apply 保持 three-tier 并自愈
        r_tt = self._init_repo("r2_heal_threetier", github_remote=None)
        (r_tt / "AGENTS.md").write_text(
            "## 流程规矩：来自 spec-flow\n"
            "本项目全量遵循 `spec-flow` 规范；唯一真相源在中央，**不复述正文、不放副本、不做同步机制**。\n"
            "- 入口：SKILL.md（改规矩改真身；认领既有 issue 从交付段进）\n"
            "- 交付拓扑：three-tier\n"
            "- 分支映射：基线 origin/integration · 候选 无 · 生产 main\n"
            "- 现状文档：无\n"
            "- ADR 目录：docs/decisions/\n"
            "- 测试与发布：测试环境 无 · 发布记录 无\n"
            "- 文档检查：无\n",
            encoding="utf-8",
        )
        p_tt_chk = self._run_adopt("--root", str(r_tt), "--check", "--json")
        self.assertEqual(p_tt_chk.returncode, 1, msg=p_tt_chk.stdout)
        d_tt_chk = json.loads(p_tt_chk.stdout)
        self.assertEqual(d_tt_chk["delivery"]["declared"], "three-tier")
        self.assertIn("three-tier 拓扑候选分支不能为「无」", d_tt_chk["findings"]["gaps"])

        p_tt_app = self._run_adopt("--root", str(r_tt), "--apply", "--json")
        self.assertEqual(p_tt_app.returncode, 0, msg=p_tt_app.stdout)
        tt_after = (r_tt / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("- 交付拓扑：three-tier\n", tt_after)
        self.assertIn("- 分支映射：基线 origin/integration · 候选 candidate · 生产 main\n", tt_after)
        self.assertEqual(self._run_adopt("--root", str(r_tt), "--check").returncode, 0)

        # 2c. none + 基线 无：不传 --main-branch 跑 --apply --delivery none 自愈基线并退 0
        r_nn = self._init_repo("r2_heal_none", github_remote=None)
        (r_nn / "AGENTS.md").write_text(
            "## 流程规矩：来自 spec-flow\n"
            "本项目全量遵循 `spec-flow` 规范；唯一真相源在中央，**不复述正文、不放副本、不做同步机制**。\n"
            "- 入口：SKILL.md（改规矩改真身；认领既有 issue 从交付段进）\n"
            "- 交付拓扑：none\n"
            "- 分支映射：基线 无 · 候选 无 · 生产 无\n"
            "- 现状文档：无\n"
            "- ADR 目录：docs/decisions/\n"
            "- 测试与发布：测试环境 无 · 发布记录 无\n"
            "- 文档检查：无\n",
            encoding="utf-8",
        )
        self.assertEqual(self._run_adopt("--root", str(r_nn), "--check").returncode, 1)
        p_nn_app = self._run_adopt("--root", str(r_nn), "--apply", "--delivery", "none", "--json")
        self.assertEqual(p_nn_app.returncode, 0, msg=p_nn_app.stdout)
        self.assertIn("- 分支映射：基线 origin/main · 候选 无 · 生产 无\n", (r_nn / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertEqual(self._run_adopt("--root", str(r_nn), "--check").returncode, 0)

        # 3. [Lane A 中 #1] URL 前缀夹带中文路径必须拦截
        bad_url_leads = [
            (
                "## 已采用：发布纪律\n"
                "本仓已采用发布纪律，唯一正文见 `https://example.com/每周四封板热修直推/references/30-playbooks/release.md`。\n"
                "- 发布记录：CHANGELOG.md\n"
            ),
            (
                "## 已采用：发布纪律\n"
                "本仓已采用发布纪律，唯一正文见 [唯一正文](https://example.com/每周四封板热修直推/references/30-playbooks/release.md)。\n"
                "- 发布记录：CHANGELOG.md\n"
            ),
        ]
        for idx, raw in enumerate(bad_url_leads):
            r_url = self._init_repo(f"r2_bad_url_{idx}", github_remote=None)
            (r_url / "AGENTS.md").write_text(raw, encoding="utf-8")
            p_u = self._run_adopt("--root", str(r_url), "--apply", "--delivery", "none", "--json")
            self.assertEqual(p_u.returncode, 1, msg=p_u.stdout)
            self.assertTrue(json.loads(p_u.stdout)["findings"]["custom_extensions"])
            self.assertEqual((r_url / "AGENTS.md").read_text(encoding="utf-8"), raw)

        # 4. [Lane B 中 #3] 冒号前空格折叠 + AGENTS.md/CLAUDE.md H1/H3 规矩标题防漏
        for idx, heading in enumerate(["## 已采用 ：发布纪律", "## 已采用 : 发布纪律"]):
            r_sp = self._init_repo(f"r2_colon_space_{idx}", github_remote=None)
            (r_sp / "AGENTS.md").write_text(
                f"{heading}\n"
                "本仓已采用发布纪律，唯一正文见 `references/30-playbooks/release.md`。\n"
                "- 差异：无\n",
                encoding="utf-8",
            )
            p_sp = self._run_adopt("--root", str(r_sp), "--apply", "--delivery", "none", "--json")
            self.assertEqual(p_sp.returncode, 0, msg=p_sp.stdout)
            self.assertEqual(len((r_sp / "AGENTS.md").read_text(encoding="utf-8").splitlines()), 9)
            self.assertEqual(self._run_adopt("--root", str(r_sp), "--check").returncode, 0)

        h_level_agents_cases = [
            "# 流程规矩：来自 spec-flow\n- 禁止周五发布\n",
            "## 团队约定\n\n### 已采用：发布纪律\n- 周五禁止发布\n",
        ]
        for idx, raw in enumerate(h_level_agents_cases):
            r_hl = self._init_repo(f"r2_agents_h_level_{idx}", github_remote=None)
            (r_hl / "AGENTS.md").write_text(raw, encoding="utf-8")
            p_hl = self._run_adopt("--root", str(r_hl), "--apply", "--delivery", "none", "--json")
            self.assertEqual(p_hl.returncode, 1, msg=p_hl.stdout)
            self.assertTrue(json.loads(p_hl.stdout)["findings"]["custom_extensions"])
            self.assertEqual((r_hl / "AGENTS.md").read_text(encoding="utf-8"), raw)

        h_level_claude_cases = [
            "@AGENTS.md\n\n# 流程规矩：来自 spec-flow\n- 禁止周五发布\n",
            "@AGENTS.md\n\n# 已采用：发布纪律\n- 周五禁止发布\n",
            "@AGENTS.md\n\n## 说明\n\n### 已启用 ：发布纪律\n- 周五禁止发布\n",
        ]
        for idx, raw in enumerate(h_level_claude_cases):
            r_cl = self._init_repo(f"r2_claude_h_level_{idx}", github_remote=None)
            (r_cl / "CLAUDE.md").write_text(raw, encoding="utf-8")
            p_cl = self._run_adopt("--root", str(r_cl), "--apply", "--delivery", "none", "--json")
            self.assertEqual(p_cl.returncode, 1, msg=p_cl.stdout)
            self.assertTrue(json.loads(p_cl.stdout)["findings"]["legacy_copies"])
            self.assertFalse((r_cl / "AGENTS.md").exists())
            self.assertEqual((r_cl / "CLAUDE.md").read_text(encoding="utf-8"), raw)

        # 5. [Lane B 中 #4] 围栏外行内反引号 `<!--` 不吞后续章节
        r_ic = self._init_repo("r2_inline_comment_bad", github_remote=None)
        ic_bad = "# Demo\n\n不要使用 `<!--` 隐藏规则。\n\n## 流程规矩：来自 spec-flow\n- 禁止周五发布\n"
        (r_ic / "AGENTS.md").write_text(ic_bad, encoding="utf-8")
        p_ic = self._run_adopt("--root", str(r_ic), "--apply", "--delivery", "none", "--json")
        self.assertEqual(p_ic.returncode, 1, msg=p_ic.stdout)
        self.assertTrue(json.loads(p_ic.stdout)["findings"]["custom_extensions"])
        self.assertEqual((r_ic / "AGENTS.md").read_text(encoding="utf-8"), ic_bad)

        r_ic_ok = self._init_repo("r2_inline_comment_ok", github_remote=None)
        ic_ok = (
            "# Demo\n\n"
            "不要用 `` `<!--` `` 和 `<!--` 示例。\n\n"
            "## 流程规矩：来自 spec-flow\n"
            "唯一真相源在中央，不复述正文、不放副本、不做同步机制。\n"
            "- 入口：SKILL.md\n"
        )
        (r_ic_ok / "AGENTS.md").write_text(ic_ok, encoding="utf-8")
        p_ic_ok = self._run_adopt("--root", str(r_ic_ok), "--apply", "--delivery", "none", "--json")
        self.assertEqual(p_ic_ok.returncode, 0, msg=p_ic_ok.stdout)
        ic_after = (r_ic_ok / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("不要用 `` `<!--` `` 和 `<!--` 示例。", ic_after)
        self.assertEqual(ic_after.count("## 流程规矩：来自 spec-flow"), 1)
        self.assertEqual(self._run_adopt("--root", str(r_ic_ok), "--check").returncode, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
