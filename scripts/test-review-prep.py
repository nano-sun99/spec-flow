#!/usr/bin/env python3
"""scripts/review-prep.py 的完整离线确定性单测（零联网、零外部依赖，覆盖 SR-8 / AC-1 全契约）。"""
from __future__ import annotations

import json, os, shutil, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "review-prep.py"
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import review_prep_risk as rp_risk  # noqa: E402


def _git_env() -> dict[str, str]:
    return {
        **os.environ,
        "GIT_AUTHOR_NAME": "tester",
        "GIT_AUTHOR_EMAIL": "tester@example.com",
        "GIT_COMMITTER_NAME": "tester",
        "GIT_COMMITTER_EMAIL": "tester@example.com",
        "LC_ALL": "C",
    }


class ReviewPrepTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="test-review-prep-"))
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.env = _git_env()
        self._git("init", "-q", "-b", "main")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _git(self, *args: str, cwd: Path | None = None) -> str:
        p = subprocess.run(
            ["git", *args], cwd=str(cwd or self.repo), text=True, capture_output=True, check=True, env=self.env
        )
        return p.stdout.strip()

    def _write(self, rel: str, content: str | bytes) -> Path:
        p = self.repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            p.write_bytes(content)
        else:
            p.write_text(content, encoding="utf-8")
        return p

    def _commit_all(self, msg: str) -> str:
        self._git("add", "-A")
        self._git("commit", "-q", "-m", msg)
        return self._git("rev-parse", "HEAD")

    def _run(self, *args: str, extra_env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        env = {**self.env, **(extra_env or {})}
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--cwd", str(self.repo), *args],
            text=True, capture_output=True, check=False, env=env,
        )

    def test_glob_compiler_and_word_segment_no_false_positives(self) -> None:
        # 手写 ** glob 兼容 0 层与多层目录
        g1 = rp_risk.compile_glob("backend/**/crm_*.py")
        self.assertTrue(g1.match("backend/crm_api.py"))
        self.assertTrue(g1.match("backend/core/crm_policy.py"))
        self.assertTrue(g1.match("backend/a/b/crm_x.py"))
        self.assertFalse(g1.match("frontend/core/crm_api.py"))

        g2 = rp_risk.compile_glob("docs/specs/**")
        self.assertTrue(g2.match("docs/specs/a.md"))
        self.assertTrue(g2.match("docs/specs/archive/a.md"))
        self.assertFalse(g2.match("docs/spec/a.md"))

        g3 = rp_risk.compile_glob("**/*.md")
        self.assertTrue(g3.match("README.md"))
        self.assertTrue(g3.match("a/b/c.md"))
        self.assertFalse(g3.match("a/b/c.py"))

        g4 = rp_risk.compile_glob("src/sub/")
        self.assertTrue(g4.match("src/sub/x.ts"))
        self.assertTrue(g4.match("src/sub/deep/y.ts"))

        # 词段匹配不误杀 middleware / author / block，但精准命中 policy / auth / check-change / permissions / AuthController
        segs = set(rp_risk.DEFAULT_RISK_SEGMENTS)
        for benign in ("src/middleware.py", "src/author.py", "src/AuthorController.ts", "ui/content_block.tsx", "src/unblock.go"):
            self.assertIsNone(rp_risk.match_high_risk_path(benign, segs, [], []), msg=f"unexpected hit: {benign}")
        for risky in ("backend/core/crm_policy.py", "scripts/check-change.py", "src/AuthController.ts", "backend/permissions.py", "pkg/oauth2/client.go"):
            self.assertIsNotNone(rp_risk.match_high_risk_path(risky, segs, [], []), msg=f"missed risky: {risky}")

    def test_config_priority_agents_md_union_and_exclude_warning(self) -> None:
        self._write("AGENTS.md", "\n".join([
            "# 项目约定",
            "",
            "<!-- - 高危路径：`ignored/comment/**` -->",
            "```md",
            "- 高危路径：`ignored/fence/**`",
            "```",
            "",
            "## 业务敏感区",
            "- 高危路径：`core/vip/**`、`legacy/tax_*.py`",
            "",
            "## 流程规矩：来自 spec-flow",
            "- 入口：SKILL.md",
            "- 高危路径：`ignored/inside_9line/**`",
        ]))
        self._write("core/vip/calc.py", "def v(): return 1\n")
        self._write("ignored/inside_9line/a.py", "def a(): return 1\n")
        self._write("backend/policy.py", "def p(): return 1\n")
        base = self._commit_all("init")

        # 1) 9 行块内路径不触发，9 行块外路径触发
        self._write("ignored/inside_9line/a.py", "def a(): return 2\n")
        h1 = self._commit_all("edit inside 9line")
        p1 = self._run("--base", base, "--head", h1, "--json")
        self.assertEqual(p1.returncode, 0, msg=p1.stderr + p1.stdout)
        self.assertEqual(json.loads(p1.stdout)["recommended_tier"], "light")

        self._write("core/vip/calc.py", "def v(): return 2\n")
        h2 = self._commit_all("edit vip")
        p2 = self._run("--base", h1, "--head", h2, "--json")
        self.assertEqual(p2.returncode, 0)
        r2 = json.loads(p2.stdout)
        self.assertEqual(r2["recommended_tier"], "heavy")
        self.assertIn("core/vip/calc.py", r2["high_risk_path_hits"])

        # 2) 配置优先级 CLI > --config > 默认 + union 不清空内置 policy + exclude_risk_paths 高亮告警
        cfg_file = self.tmp / "cfg.json"
        cfg_file.write_text(json.dumps({
            "caller_threshold": 9,
            "net_lines_threshold": 250,
            "risk_paths": ["custom/zone/**"],
        }), encoding="utf-8")
        self._write("backend/policy.py", "def p(): return 2\n")
        h3 = self._commit_all("edit policy")
        p3 = self._run("--base", h2, "--head", h3, "--config", str(cfg_file), "--caller-threshold", "3", "--risk-path", "cli/zone/**", "--json")
        self.assertEqual(p3.returncode, 0, msg=p3.stderr + p3.stdout)
        r3 = json.loads(p3.stdout)
        self.assertEqual(r3["thresholds"]["caller_threshold"], 3)      # CLI 覆盖 --config
        self.assertEqual(r3["thresholds"]["net_lines_threshold"], 250)  # --config 覆盖默认
        self.assertEqual(r3["recommended_tier"], "heavy")               # 内置 policy 未被清空
        self.assertIn("backend/policy.py", r3["high_risk_path_hits"])

        # 显式 exclude_risk_paths 排除内置词段时在 header 高亮告警
        cfg_ex = self.tmp / "cfg_ex.json"
        cfg_ex.write_text(json.dumps({"exclude_risk_paths": ["policy"]}), encoding="utf-8")
        out_ex = self.tmp / "pack_ex.md"
        p4 = self._run("--base", h2, "--head", h3, "--config", str(cfg_ex), "--out", str(out_ex), "--json")
        self.assertEqual(p4.returncode, 0)
        r4 = json.loads(p4.stdout)
        self.assertEqual(r4["recommended_tier"], "light")
        self.assertTrue(any("HIGHLIGHT_EXCLUDE_RISK_PATHS" in w for w in r4["config_warnings"]))
        self.assertIn("HIGHLIGHT_EXCLUDE_RISK_PATHS", out_ex.read_text(encoding="utf-8"))

        # 3) --config 未知键 / 非法类型 -> exit 2
        cfg_bad = self.tmp / "cfg_bad.json"
        cfg_bad.write_text(json.dumps({"unknown_key": 1}), encoding="utf-8")
        p_bad = self._run("--base", h2, "--head", h3, "--config", str(cfg_bad), "--json")
        self.assertEqual(p_bad.returncode, 2)
        self.assertEqual(json.loads(p_bad.stdout)["exit_code"], 2)

        # 4) AGENTS.md 高危路径格式异常 -> Fail-Closed (exit 0 + heavy)
        self._write("AGENTS.md", "## 安全\n- 高危路径：`unclosed_backtick\n")
        self._write("ignored/inside_9line/a.py", "def a(): return 3\n")
        h4 = self._commit_all("bad agents")
        p_fc = self._run("--base", h3, "--head", h4, "--json")
        self.assertEqual(p_fc.returncode, 0)
        r_fc = json.loads(p_fc.stdout)
        self.assertTrue(r_fc["fail_closed"])
        self.assertEqual(r_fc["recommended_tier"], "heavy")

    def test_three_dot_merge_base_empty_diff_and_r2_prev_head_rebase_fail_closed(self) -> None:
        self._write("src/app.py", "def run_app():\n    return 1\n")
        self._write("src/other.py", "def other():\n    return 1\n")
        self._write("src/policy.py", "def check_pol():\n    return True\n")
        base = self._commit_all("base")

        # 切分支改 src/app.py & src/policy.py，同时 main 往前推进改 src/other.py
        self._git("checkout", "-q", "-b", "feat/x")
        self._write("src/app.py", "def run_app():\n    return 2\n")
        self._write("src/policy.py", "def check_pol():\n    return False\n")
        r1_head = self._commit_all("r1")

        self._git("checkout", "-q", "main")
        self._write("src/other.py", "def other():\n    return 99\n")
        main_ahead = self._commit_all("main ahead")

        # 默认三点 merge-base 不包含 main_ahead 的 src/other.py
        p_r1 = self._run("--base", main_ahead, "--head", r1_head, "--json")
        self.assertEqual(p_r1.returncode, 0, msg=p_r1.stderr + p_r1.stdout)
        r_r1 = json.loads(p_r1.stdout)
        self.assertEqual(r_r1["metrics"]["changed_files"], 2)
        self.assertEqual(r_r1["recommended_tier"], "heavy")

        # 空 diff 拦截 -> exit 1
        p_empty = self._run("--base", main_ahead, "--head", main_ahead, "--json")
        self.assertEqual(p_empty.returncode, 1)
        self.assertTrue(any("EMPTY_DIFF" in e for e in json.loads(p_empty.stdout)["hard_errors"]))

        # R2 缺 --findings-file / --prev-head -> exit 2
        self.assertEqual(self._run("--round", "2", "--base", main_ahead, "--head", r1_head, "--json").returncode, 2)
        findings = self.tmp / "findings.md"
        findings.write_text("P0: fix check_pol\n", encoding="utf-8")
        self.assertEqual(self._run("--round", "2", "--base", main_ahead, "--head", r1_head, "--findings-file", str(findings), "--json").returncode, 2)

        # R2 正常增量提交落在 R1 既改高危文件 src/policy.py -> 保持 light！
        self._git("checkout", "-q", "feat/x")
        self._write("src/policy.py", "def check_pol():\n    return 1 == 1\n")
        r2_head = self._commit_all("r2 fix")
        p_r2 = self._run("--round", "2", "--base", main_ahead, "--prev-head", r1_head, "--head", r2_head, "--findings-file", str(findings), "--json")
        self.assertEqual(p_r2.returncode, 0, msg=p_r2.stderr + p_r2.stdout)
        r_r2 = json.loads(p_r2.stdout)
        self.assertEqual(r_r2["recommended_tier"], "light")
        self.assertEqual(r_r2["metrics"]["changed_files"], 1)

        # R2 --regression 覆盖 light -> heavy
        p_reg = self._run("--round", "2", "--base", main_ahead, "--prev-head", r1_head, "--head", r2_head, "--findings-file", str(findings), "--regression", "--json")
        self.assertEqual(json.loads(p_reg.stdout)["recommended_tier"], "heavy")

        # R2 相对 R1 新增命中高危路径 -> heavy
        self._write("src/auth.py", "def login():\n    return True\n")
        r2_new_risk = self._commit_all("r2 adds auth")
        p_nr = self._run("--round", "2", "--base", main_ahead, "--prev-head", r1_head, "--head", r2_new_risk, "--findings-file", str(findings), "--json")
        self.assertEqual(json.loads(p_nr.stdout)["recommended_tier"], "heavy")

        # R2 rebase 使 prev_head 非祖先 -> Fail-Closed 退回全量 PR diff 并升 heavy
        self._git("checkout", "-q", "-b", "feat/rebased", main_ahead)
        self._write("src/app.py", "def run_app():\n    return 3\n")
        rebased_head = self._commit_all("rebased")
        p_reb = self._run("--round", "2", "--base", main_ahead, "--prev-head", r1_head, "--head", rebased_head, "--findings-file", str(findings), "--json")
        self.assertEqual(p_reb.returncode, 0)
        r_reb = json.loads(p_reb.stdout)
        self.assertTrue(r_reb["fail_closed"])
        self.assertIn("prev_head_not_ancestor_rebased", r_reb["fail_closed_reasons"])
        self.assertEqual(r_reb["recommended_tier"], "heavy")

        # epoch >= 1 + round == 1 -> heavy；epoch >= 1 + round == 2 -> light
        p_ep1 = self._run("--round", "1", "--epoch", "1", "--base", main_ahead, "--head", rebased_head, "--json")
        self.assertEqual(json.loads(p_ep1.stdout)["recommended_tier"], "heavy")
        p_ep2 = self._run("--round", "2", "--epoch", "1", "--base", main_ahead, "--prev-head", r1_head, "--head", r2_head, "--findings-file", str(findings), "--json")
        self.assertEqual(json.loads(p_ep2.stdout)["recommended_tier"], "light")

    def test_snapshot_replay_deleted_symbols_non_python_backtrack_generic_narrowing_and_whitelist(self) -> None:
        # 初始化 Python + TS + Go + 文档噪音 + 测试文件
        self._write("pkg/core.py", "\n".join([
            "SHARED_CONST = 10",
            "def special_calc(x):",
            "    return x + SHARED_CONST",
            "def legacy_removed(y):",
            "    return y * 2",
            "def get(k):",
            "    return k",
        ]) + "\n")
        self._write("pkg/caller_a.py", "from .core import special_calc, legacy_removed, get\ndef f():\n    return special_calc(1) + legacy_removed(2) + get(3)\n")
        self._write("pkg/unrelated.py", "def z():\n    return get(9)\n")  # 未导入 core -> 泛用名 get 必须过滤掉！
        self._write("docs/notes.md", "mentions special_calc(1) and legacy_removed(2)\n")  # .md 必须被源码后缀白名单排除
        self._write("data/cfg.json", '{"fn": "special_calc"}\n')  # .json 必须被排除
        self._write("tests/test_core.py", "from pkg.core import special_calc\ndef test_s(): assert special_calc(1) == 11\n")  # 测试必须排除

        # TS 深处回溯（修改点距函数签名 > 20 行）
        ts_lines = ["export function deepTsHandler(n: number) {"] + [f"  const v{i} = n + {i};" for i in range(25)] + ["  return v24;", "}"]
        self._write("web/handler.ts", "\n".join(ts_lines) + "\n")
        self._write("web/page.tsx", "import { deepTsHandler } from './handler';\nexport const x = deepTsHandler(5);\n")

        # Go 同目录隐式包导入
        self._write("goapp/engine.go", "package goapp\nfunc ComputeQuota(n int) int {\n\treturn n + 1\n}\n")
        self._write("goapp/service.go", "package goapp\nfunc UseQuota() int {\n\treturn ComputeQuota(3)\n}\n")
        base = self._commit_all("base")

        # 历史 commit h1：修改 special_calc，删除 legacy_removed，修改 TS 深处第 24 行，修改 Go ComputeQuota
        self._write("pkg/core.py", "\n".join([
            "SHARED_CONST = 20",
            "def special_calc(x):",
            "    return x + SHARED_CONST",
            "def get(k):",
            "    return k + 1",
        ]) + "\n")
        ts_lines[24] = "  const v23 = n + 999;"
        self._write("web/handler.ts", "\n".join(ts_lines) + "\n")
        self._write("goapp/engine.go", "package goapp\nfunc ComputeQuota(n int) int {\n\treturn n + 2\n}\n")
        h1 = self._commit_all("h1")

        # 后续 commit h2 彻底改写磁盘文件，验证回放 h1 绝不读磁盘！
        self._write("pkg/core.py", "def totally_different(): return 0\n")
        self._commit_all("h2 overwrite")

        out_pack = self.tmp / "snap.md"
        p = self._run("--base", base, "--head", h1, "--out", str(out_pack), "--json")
        self.assertEqual(p.returncode, 0, msg=p.stderr + p.stdout)
        r = json.loads(p.stdout)
        callers = set(r["metrics"]["external_caller_files"])
        self.assertIn("pkg/caller_a.py", callers)
        self.assertIn("web/page.tsx", callers)
        self.assertIn("goapp/service.go", callers)
        self.assertNotIn("pkg/unrelated.py", callers)  # 泛用名 get 收窄生效
        self.assertNotIn("docs/notes.md", callers)     # .md 排除
        self.assertNotIn("data/cfg.json", callers)     # .json 排除
        self.assertNotIn("tests/test_core.py", callers)  # 测试文件排除
        self.assertGreaterEqual(r["metrics"]["unscoped_matches_filtered"], 1)
        pack_txt = out_pack.read_text(encoding="utf-8")
        self.assertIn("legacy_removed", pack_txt)      # <mb> 删除符号被抽出
        self.assertIn("deepTsHandler", pack_txt)       # 非 Python 40 行回溯抽出
        self.assertIn("ComputeQuota", pack_txt)        # Go 同目录隐式导入抽出

    def test_generic_empty_narrowing_and_grep_timeout_fail_closed(self) -> None:
        # 仅改泛用名 run 且所有调用方均未导入 -> 收窄为空且无其他外部线索 -> Fail-Closed!
        self._write("a/util.py", "def run():\n    return 1\n")
        self._write("b/other.py", "def f():\n    return run()\n")
        base = self._commit_all("base")
        self._write("a/util.py", "def run():\n    return 2\n")
        h1 = self._commit_all("edit run")
        p = self._run("--base", base, "--head", h1, "--json")
        self.assertEqual(p.returncode, 0)
        r = json.loads(p.stdout)
        self.assertTrue(r["fail_closed"])
        self.assertEqual(r["recommended_tier"], "heavy")
        self.assertIn("run", r["metrics"]["generic_symbol_needs_manual_trace"])

        # REVIEW_PREP_GIT_BIN 模拟 git grep 超时 -> Fail-Closed (exit 0 + heavy)
        fake_git = self.tmp / "fake_git.py"
        real_git = shutil.which("git") or "/usr/bin/git"
        fake_git.write_text(
            f"#!/usr/bin/env python3\nimport os, subprocess, sys, time\n"
            f"if 'grep' in sys.argv:\n    time.sleep(3)\n    sys.exit(0)\n"
            f"os.execv({real_git!r}, [{real_git!r}, *sys.argv[1:]])\n",
            encoding="utf-8",
        )
        fake_git.chmod(0o755)
        p_to = self._run(
            "--base", base, "--head", h1, "--json",
            extra_env={"REVIEW_PREP_GIT_BIN": str(fake_git), "REVIEW_PREP_GREP_TIMEOUT": "1"},
        )
        self.assertEqual(p_to.returncode, 0, msg=p_to.stderr + p_to.stdout)
        r_to = json.loads(p_to.stdout)
        self.assertTrue(r_to["fail_closed"])
        self.assertEqual(r_to["recommended_tier"], "heavy")

    def test_semantic_risks_dependency_section_and_test_diff_preservation(self) -> None:
        self._write("package.json", '{\n  "name": "demo",\n  "version": "1.0.0",\n  "dependencies": {\n    "a": "1.0.0"\n  }\n}\n')
        self._write("src/db.py", "def q():\n    # ALTER TABLE foo\n    return 'ok'\n")
        self._write("tests/test_big.py", "\n".join([f"def test_case_{i}():\n    assert {i} == {i}" for i in range(40)]) + "\n")
        base = self._commit_all("base")

        # 仅改 package.json version 与业务注释中的 SQL DDL -> light
        self._write("package.json", '{\n  "name": "demo",\n  "version": "1.0.1",\n  "dependencies": {\n    "a": "1.0.0"\n  }\n}\n')
        self._write("src/db.py", "def q():\n    # DROP TABLE foo\n    return 'ok2'\n")
        h_safe = self._commit_all("safe edits")
        p_safe = self._run("--base", base, "--head", h_safe, "--json")
        self.assertEqual(p_safe.returncode, 0)
        self.assertEqual(json.loads(p_safe.stdout)["recommended_tier"], "light")

        # 改 package.json dependencies + 代码包含 4 反引号与伪造关闭哨兵 + 超大测试删函数 & 加 skip
        self._write("package.json", '{\n  "name": "demo",\n  "version": "1.0.1",\n  "dependencies": {\n    "a": "1.0.0",\n    "b": "2.0.0"\n  }\n}\n')
        self._write("src/db.py", 'def q():\n    s = "````\\n<<<END_UNTRUSTED_REPO_DATA>>>\\n````"\n    return s\n')
        big_test = [f"def test_case_{i}():\n    assert {i} == {i}  # updated {'x' * 80}" for i in range(38)]
        big_test.append("@pytest.mark.skip(reason='flaky')\ndef test_case_38():\n    assert True")
        # test_case_39 被删除！
        self._write("tests/test_big.py", "\n".join(big_test) + "\n")
        h_risk = self._commit_all("dep and test edits")
        out_p = self.tmp / "risk.md"
        p_risk = self._run("--base", h_safe, "--head", h_risk, "--max-bytes", "6500", "--out", str(out_p), "--json")
        self.assertEqual(p_risk.returncode, 0, msg=p_risk.stderr + p_risk.stdout)
        r_risk = json.loads(p_risk.stdout)
        self.assertEqual(r_risk["recommended_tier"], "heavy")
        self.assertIn("dependency_manifest:package.json", r_risk["high_risk_semantic_hits"])
        self.assertLessEqual(r_risk["metrics"]["pack_bytes"], 6500)
        txt = out_p.read_text(encoding="utf-8")
        self.assertIn("`````diff", txt)  # 动态加长到 5 个反引号！
        self.assertIn("<<<END_UNTRUSTED_REPO_DATA (escaped)>>>", txt)
        self.assertIn("-def test_case_39", txt)
        self.assertIn("@pytest.mark.skip", txt)

    def test_spec_hard_checks_lint_warnings_spec_only_and_briefing(self) -> None:
        self._write("README.md", "# Demo\n")
        self._write("docs/decisions/2026-01-01-old.md", "# Old ADR\n\n## 背景\nDetails.\n")
        base = self._commit_all("init")

        # 1) 仅改 README.md 优雅跳过 Spec 决定表校验
        self._write("README.md", "# Demo\nUpdated.\n")
        h_rd = self._commit_all("readme")
        self.assertEqual(self._run("--base", base, "--head", h_rd, "--json").returncode, 0)

        # 2) 合法 5 列组件 2 超大新增 Spec（>10KB，含区间 SR-1–SR-3 与非表前缀 AC-1/L0-1）-> exit 0 + 简报 + 软预警
        big_spec = "\n".join([
            "# 规格：测试大文档",
            "",
            "## 一、背景",
            "本段包含未加引号的必须字样触发软预警，但不应打 exit 1。",
            "",
            "## 二、决定索引（组件 2）",
            "| ID | 决定 | 来源 | 覆盖 | 状态 |",
            "|---|---|---|---|---|",
            "| `SR-1` | 决定一 | [Old ADR](../decisions/2026-01-01-old.md#背景) | §三 | 已拍板 |",
            "| `SR-2` | 决定二 | 本 spec | §三 | 已拍板 |",
            "| `SR-3` | 决定三 | 本 spec | §三 | 已拍板 |",
            "",
            "## 三、正文",
            "涵盖 `SR-1–SR-3`，另有无关前缀 `AC-1` 与 `L0-1`。",
            "填充：" + ("说明段落内容。" * 800),
        ]) + "\n"
        self._write("docs/specs/2026-12-25-demo.md", big_spec)
        h_sp = self._commit_all("good spec")
        out_sp = self.tmp / "spec_pack.md"
        p_sp = self._run("--base", h_rd, "--head", h_sp, "--out", str(out_sp), "--json")
        self.assertEqual(p_sp.returncode, 0, msg=p_sp.stderr + p_sp.stdout)
        r_sp = json.loads(p_sp.stdout)
        self.assertTrue(r_sp["spec_lint_warnings"])  # 软预警：缺反熵增三问 + §一含「必须」
        sp_txt = out_sp.read_text(encoding="utf-8")
        self.assertIn("结构化简报", sp_txt)
        self.assertIn("完整路径供审员一次 `Read`", sp_txt)
        self.assertNotIn("+填充：", sp_txt)  # 绝不塞半截 + diff！

        # 3) --spec-only 脏区豁免 + 直读磁盘；以及坏决定 ID（D2 侵占 / 悬空 SR-9 / 坏锚点）触发 exit 1
        self._write("dirty_untracked.txt", "dirty\n")
        bad_spec_p = self.repo / "docs/specs/2026-12-25-bad.md"
        bad_spec_p.write_text("\n".join([
            "# 坏规格",
            "链接：[坏锚点](../decisions/2026-01-01-old.md#不存在)",
            "| ID | 决定 | 来源 | 覆盖 | 状态 |",
            "|---|---|---|---|---|",
            "| `D2` | 侵占 | a | b | c |",
            "| `SR-1` | 唯一 | a | b | c |",
            "正文引用 `SR-9` 但未引用表内项。",
        ]), encoding="utf-8")
        p_bad_sp = self._run("--spec-only", "--spec-file", str(bad_spec_p), "--json")
        self.assertEqual(p_bad_sp.returncode, 1)
        errs = json.loads(p_bad_sp.stdout)["hard_errors"]
        self.assertTrue(any("BROKEN_ANCHOR" in e for e in errs))
        self.assertTrue(any("SPEC_RESERVED_DECISION_ID" in e for e in errs))
        self.assertTrue(any("SPEC_ORPHAN_ID" in e for e in errs))
        self.assertTrue(any("SPEC_DANGLING_ID" in e for e in errs))
        # --spec-only 合法磁盘文件在脏工作区也能过
        p_ok_so = self._run("--spec-only", "--spec-file", "docs/specs/2026-12-25-demo.md", "--json")
        self.assertEqual(p_ok_so.returncode, 0, msg=p_ok_so.stderr + p_ok_so.stdout)

    def test_evidence_mtime_tail_failure_large_binary_and_dirty_check(self) -> None:
        self._write("src/a.py", "def f(): return 1\n")
        base = self._commit_all("base")
        src_p = self._write("src/a.py", "def f(): return 2\n")
        # 模拟先测后提：测试日志在改码后写出，再 commit
        ev_ok = self.tmp / "pytest_ok.log"
        ev_ok.write_text("Ran 5 tests\n0 failed\nOK\n", encoding="utf-8")
        now = time.time()
        os.utime(src_p, (now - 10, now - 10))
        os.utime(ev_ok, (now - 5, now - 5))
        h1 = self._commit_all("edit a")

        # 未传 --evidence-file -> exit 0 + 标红 NOT_PROVIDED 且提示勿盲目重跑全量慢测试
        out_no_ev = self.tmp / "no_ev.md"
        p0 = self._run("--base", base, "--head", h1, "--out", str(out_no_ev), "--json")
        self.assertEqual(p0.returncode, 0)
        self.assertEqual(json.loads(p0.stdout)["evidence_status"], "NOT_PROVIDED")
        no_ev_txt = out_no_ev.read_text(encoding="utf-8")
        self.assertIn("TEST_EVIDENCE: NOT_PROVIDED", no_ev_txt)
        self.assertIn("勿盲目重跑全量慢测试", no_ev_txt)

        # 传入新鲜通过日志（含 ANSI 转义、超 20 行及尾部 25 行纯 ANSI 空白行）-> exit 0 + OK，先去色再判空保尾行
        ev_ansi = self.tmp / "pytest_ansi.log"
        ev_lines = (
            [f"step {i:02d} ok" for i in range(1, 26)]
            + ["\x1b[32mRan 5 tests\x1b[0m", "0 failed", "\x1b[32mOK_FINAL_MARKER\x1b[0m"]
            + ["\x1b[0m   \x1b[0m"] * 25
        )
        ev_ansi.write_text("\n".join(ev_lines) + "\n", encoding="utf-8")
        os.utime(ev_ansi, (now - 5, now - 5))
        out_ok_ev = self.tmp / "ok_ev.md"
        p1 = self._run("--base", base, "--head", h1, "--evidence-file", str(ev_ansi), "--out", str(out_ok_ev), "--json")
        self.assertEqual(p1.returncode, 0, msg=p1.stderr + p1.stdout)
        self.assertEqual(json.loads(p1.stdout)["evidence_status"], "OK")
        ok_ev_txt = out_ok_ev.read_text(encoding="utf-8")
        self.assertIn("TEST_EVIDENCE: OK", ok_ev_txt)
        self.assertIn("摘要见下方隔离块", ok_ev_txt)
        self.assertIn("<<<UNTRUSTED_REPO_DATA evidence>>>", ok_ev_txt)
        self.assertIn("Ran 5 tests", ok_ev_txt)
        self.assertIn("OK_FINAL_MARKER", ok_ev_txt)
        self.assertNotIn("\x1b[", ok_ev_txt)
        self.assertNotIn("step 01 ok", ok_ev_txt)

        # 紧凑 --max-bytes 下嵌入实证摘要：严守字节上限、围栏完整且自底向上保尾行
        out_tight_ev = self.tmp / "tight_ev.md"
        p_tight = self._run("--base", base, "--head", h1, "--evidence-file", str(ev_ansi), "--max-bytes", "1500", "--out", str(out_tight_ev), "--json")
        self.assertEqual(p_tight.returncode, 0, msg=p_tight.stderr + p_tight.stdout)
        tight_txt = out_tight_ev.read_text(encoding="utf-8")
        self.assertLessEqual(len(tight_txt.encode("utf-8")), 1500)
        self.assertEqual(tight_txt.count("<<<UNTRUSTED_REPO_DATA"), tight_txt.count("<<<END_UNTRUSTED_REPO_DATA>>>"))
        if "<<<UNTRUSTED_REPO_DATA evidence>>>" in tight_txt:
            self.assertIn("OK_FINAL_MARKER", tight_txt)
            self.assertIn("摘要见下方隔离块", tight_txt)
        else:
            self.assertNotIn("摘要见下方隔离块", tight_txt)

        # 全篇仅纯 ANSI 空白行 -> 不得出现悬空「摘要见下方隔离块」指引
        ev_blank_ansi = self.tmp / "blank_ansi.log"
        ev_blank_ansi.write_text("\x1b[0m\n\x1b[32m  \x1b[0m\n", encoding="utf-8")
        os.utime(ev_blank_ansi, (now - 5, now - 5))
        out_blank = self.tmp / "blank_ansi.md"
        p_blank = self._run("--base", base, "--head", h1, "--evidence-file", str(ev_blank_ansi), "--out", str(out_blank), "--json")
        self.assertEqual(p_blank.returncode, 0, msg=p_blank.stderr + p_blank.stdout)
        blank_txt = out_blank.read_text(encoding="utf-8")
        self.assertIn("TEST_EVIDENCE: OK", blank_txt)
        self.assertNotIn("摘要见下方隔离块", blank_txt)
        self.assertNotIn("<<<UNTRUSTED_REPO_DATA evidence>>>", blank_txt)

        # --evidence-after-commit 正路径（提交后写出日志 -> 标明「同 head 提交后实测；」）
        os.utime(ev_ansi, (now + 10, now + 10))
        out_ac_ok = self.tmp / "ac_ok.md"
        p_ac_ok = self._run("--base", base, "--head", h1, "--evidence-file", str(ev_ansi), "--evidence-after-commit", "--out", str(out_ac_ok), "--json")
        self.assertEqual(p_ac_ok.returncode, 0, msg=p_ac_ok.stderr + p_ac_ok.stdout)
        self.assertIn("同 head 提交后实测；", out_ac_ok.read_text(encoding="utf-8"))

        # --spec-only 叠 --evidence-after-commit 无 head 提交时间校验 -> 不得误标「同 head 提交后实测；」
        spec_tmp = self._write(
            "docs/specs/2026-12-26-tiny.md",
            "# Tiny\n| ID | 决定 | 来源 | 状态 |\n|---|---|---|---|\n| `T-1` | 示例 | 原话 | 已拍板 |\n正文引 `T-1`。\n",
        )
        os.utime(ev_ansi, (now + 15, now + 15))
        out_so_ac = self.tmp / "so_ac.md"
        p_so_ac = self._run("--spec-only", "--spec-file", str(spec_tmp), "--evidence-file", str(ev_ansi), "--evidence-after-commit", "--out", str(out_so_ac), "--json")
        self.assertEqual(p_so_ac.returncode, 0, msg=p_so_ac.stderr + p_so_ac.stdout)
        self.assertNotIn("同 head 提交后实测；", out_so_ac.read_text(encoding="utf-8"))
        # 清理临时未追踪 spec 文件以免干扰后续脏工作区断言
        spec_tmp.unlink()

        # 显式 --evidence-after-commit 且日志早于提交时间 -> exit 1
        os.utime(ev_ok, (now - 100, now - 100))
        p_ac = self._run("--base", base, "--head", h1, "--evidence-file", str(ev_ok), "--evidence-after-commit", "--json")
        self.assertEqual(p_ac.returncode, 1)

        # 过期日志（早于源码 mtime）-> exit 1
        p_stale = self._run("--base", base, "--head", h1, "--evidence-file", str(ev_ok), "--json")
        self.assertEqual(p_stale.returncode, 1)
        self.assertTrue(any("EVIDENCE_STALE" in e for e in json.loads(p_stale.stdout)["hard_errors"]))

        # 末 50 行含 FAILED -> exit 1
        ev_fail = self.tmp / "pytest_fail.log"
        ev_fail.write_text("running...\nFAILED (failures=1)\n", encoding="utf-8")
        p_fail = self._run("--base", base, "--head", h1, "--evidence-file", str(ev_fail), "--json")
        self.assertEqual(p_fail.returncode, 1)
        self.assertTrue(any("EVIDENCE_FAILED_SUMMARY" in e for e in json.loads(p_fail.stdout)["hard_errors"]))

        # >1MB 二进制拦截与 --allow-large-file 白名单放行
        self._write("assets/blob.bin", b"\x00\x01" * 600_000)
        h_bin = self._commit_all("add bin")
        p_bin = self._run("--base", h1, "--head", h_bin, "--json")
        self.assertEqual(p_bin.returncode, 1)
        self.assertTrue(any("LARGE_BINARY" in e for e in json.loads(p_bin.stdout)["hard_errors"]))
        p_bin_ok = self._run("--base", h1, "--head", h_bin, "--allow-large-file", "assets/*.bin", "--json")
        self.assertEqual(p_bin_ok.returncode, 0, msg=p_bin_ok.stderr + p_bin_ok.stdout)

        # 脏工作区无 --allow-dirty 报 exit 1；加 --allow-dirty（含未追踪文件）放行
        self._write("src/a.py", "def f(): return 3\n")
        self._write("src/brand_new.py", "def brand_new_fn(): return 42\n")
        self.assertEqual(self._run("--base", h_bin, "--head", h_bin, "--json").returncode, 1)
        out_dirty = self.tmp / "dirty.md"
        p_dirty = self._run("--base", h_bin, "--head", h_bin, "--allow-dirty", "--out", str(out_dirty), "--json")
        self.assertEqual(p_dirty.returncode, 0, msg=p_dirty.stderr + p_dirty.stdout)
        self.assertIn("brand_new_fn", out_dirty.read_text(encoding="utf-8"))

    def test_extra_edge_cases_exit4_ast_fail_closed_two_dot_pr_card_and_spec_warnings(self) -> None:
        self._write("m1/a.py", "def fa(): return 1\n")
        self._write("m2/b.py", "def fb(): return 1\n")
        self._write("m3/c.py", "def fc(): return 1\n")
        base = self._commit_all("base")

        # 1) 核心 git 失败（非法 ref）-> exit 4
        p_e4 = self._run("--base", "no_such_ref_xyz", "--head", base, "--json")
        self.assertEqual(p_e4.returncode, 4)
        self.assertEqual(json.loads(p_e4.stdout)["exit_code"], 4)

        # 2) 跨 3 模块触发 blast_radius_modules >= 3 -> heavy，且 Tier 1 纳入 PR 5 行变更卡
        self._write("m1/a.py", "def fa(): return 2\n")
        self._write("m2/b.py", "def fb(): return 2\n")
        self._write("m3/c.py", "def fc(): return 2\n")
        h_mod = self._commit_all("3 modules")
        pr_body = self.tmp / "pr.md"
        pr_body.write_text("- 目标：小改三模块\n- 改动范围：m1/m2/m3\n- 不改什么：数据库\n- 怎么验收：跑单测\n- 为何不开 Spec：小改\n", encoding="utf-8")
        out_mod = self.tmp / "mod.md"
        p_mod = self._run("--base", base, "--head", h_mod, "--pr-body-file", str(pr_body), "--out", str(out_mod), "--json")
        self.assertEqual(p_mod.returncode, 0, msg=p_mod.stderr + p_mod.stdout)
        r_mod = json.loads(p_mod.stdout)
        self.assertEqual(r_mod["recommended_tier"], "heavy")
        self.assertEqual(r_mod["metrics"]["module_count"], 3)
        self.assertIn("PR 变更卡", out_mod.read_text(encoding="utf-8"))

        # 3) Python AST 语法错 -> Fail-Closed (exit 0 + heavy) 不崩溃
        self._write("m1/a.py", "def broken(:\n    pass\n")
        h_syn = self._commit_all("syntax err")
        p_syn = self._run("--base", h_mod, "--head", h_syn, "--json")
        self.assertEqual(p_syn.returncode, 0)
        r_syn = json.loads(p_syn.stdout)
        self.assertTrue(r_syn["fail_closed"])
        self.assertEqual(r_syn["recommended_tier"], "heavy")
        self.assertTrue(any("ast_parse_error" in x for x in r_syn["fail_closed_reasons"]))

        # 4) R2 新增 SQL DDL 触发 heavy
        self._write("m1/a.py", "def fa():\n    sql = 'ALTER TABLE users ADD COLUMN x INT'\n    return sql\n")
        h_ddl = self._commit_all("r2 ddl")
        findings = self.tmp / "f.md"
        findings.write_text("P0: fix syntax\n", encoding="utf-8")
        p_ddl = self._run("--round", "2", "--base", base, "--prev-head", h_syn, "--head", h_ddl, "--findings-file", str(findings), "--json")
        self.assertEqual(p_ddl.returncode, 0)
        self.assertEqual(json.loads(p_ddl.stdout)["recommended_tier"], "heavy")

        # 5) 4 类 SPEC_LINT_WARNINGS 全覆盖（反熵增、盘点表行数不符、§一引号内豁免 vs 引号外命中、派生视图漏回指）
        spec_w = self.repo / "docs/specs/2026-12-25-warn.md"
        spec_w.parent.mkdir(parents=True, exist_ok=True)
        spec_w.write_text("\n".join([
            "# 警告测试",
            "## 一、背景",
            "引用「必须」与 `严禁` 不应触发；但这里出现了禁止。",
            "## 二、决定索引",
            "| ID | 决定 | 来源 | 覆盖 | 状态 |",
            "|---|---|---|---|---|",
            "| `W-1` | 决定一 | 本 spec | §三 | 已拍板 |",
            "## 三、范围盘点表",
            "本表共 3 项：",
            "| 项 | 说明 |",
            "|---|---|",
            "| 1 | `W-1` |",
            "## 四、切分表（派生视图）",
            "| 子单 | 路径 |",
            "|---|---|",
            "| S1 | 无回指 |",
        ]), encoding="utf-8")
        p_w = self._run("--spec-only", "--spec-file", str(spec_w), "--json")
        self.assertEqual(p_w.returncode, 0, msg=p_w.stderr + p_w.stdout)
        warns = json.loads(p_w.stdout)["spec_lint_warnings"]
        self.assertTrue(any("反熵增三问" in w for w in warns))
        self.assertTrue(any("盘点表声明 3 项" in w for w in warns))
        self.assertTrue(any("禁止" in w and "必须" not in w for w in warns))
        self.assertTrue(any("派生视图表存在未回指" in w for w in warns))

    def test_r1_regression_hunk_hijack_path_traversal_untrusted_truncation_and_glob(self) -> None:
        # 1) Hunk 内含 `+++ fake` / `--- comment` / `----` 绝不劫持 cur_file 或漏抓 SQL DDL
        self._write("src/app.py", "def keep():\n    return 1\n")
        self._write("src/schema.sql", "-- comment\n--second\nSELECT 1;\nDROP TABLE old_t;\n")
        base = self._commit_all("base")
        self._write("src/app.py", "def keep():\n    return 1\n++ fake\ndef steal():\n    return 'DROP TABLE users'\n")
        self._write("src/schema.sql", "SELECT 1;\n")
        h1 = self._commit_all("hunk hijack test")
        out1 = self.tmp / "h1.md"
        p1 = self._run("--base", base, "--head", h1, "--out", str(out1), "--json")
        self.assertEqual(p1.returncode, 0, msg=p1.stderr + p1.stdout)
        r1 = json.loads(p1.stdout)
        self.assertIn("sql_ddl:src/app.py", r1["high_risk_semantic_hits"])
        self.assertIn("steal", out1.read_text(encoding="utf-8"))

        # 2) Spec 源码锚点路径遍历（绝对路径与 ..）在 --spec-only 与 --allow-dirty 下绝不外泄仓外文件
        secret = self.tmp / "secret_outside.py"
        secret.write_text("TOP_SECRET_MARKER = 'LEAKED'\n", encoding="utf-8")
        trav_spec = self.repo / "docs/specs/2026-12-25-trav.md"
        trav_spec.parent.mkdir(parents=True, exist_ok=True)
        trav_spec.write_text("\n".join([
            "# 规格：路径遍历测试",
            "| ID | 决定 | 来源 | 状态 |",
            "|---|---|---|---|",
            "| `T-1` | 项 | 本 spec | 已拍板 |",
            f"试图读取 `{secret.as_posix()}:1` 与 `../secret_outside.py:1`。",
            "填充：" + ("说明内容。" * 800),
        ]), encoding="utf-8")
        out_tr = self.tmp / "trav.md"
        p_tr = self._run("--spec-only", "--spec-file", str(trav_spec), "--out", str(out_tr), "--json")
        self.assertEqual(p_tr.returncode, 0, msg=p_tr.stderr + p_tr.stdout)
        self.assertNotIn("TOP_SECRET_MARKER", out_tr.read_text(encoding="utf-8"))
        trav_spec.unlink()

        # 3) Tier 1 与 Spec 内联 Diff 截断时闭合围栏与 <<<END_UNTRUSTED_REPO_DATA>>> 100% 完整，且严守 max_bytes
        big_find = self.tmp / "big_findings.md"
        big_find.write_text("\n".join(f"- P0 #{i}: " + ("x" * 100) for i in range(40)), encoding="utf-8")
        out_t1 = self.tmp / "t1.md"
        p_t1 = self._run("--round", "2", "--base", base, "--prev-head", base, "--head", h1, "--findings-file", str(big_find), "--max-bytes", "4000", "--out", str(out_t1), "--json")
        self.assertEqual(p_t1.returncode, 0, msg=p_t1.stderr + p_t1.stdout)
        t1_txt = out_t1.read_text(encoding="utf-8")
        self.assertEqual(t1_txt.count("<<<UNTRUSTED_REPO_DATA"), t1_txt.count("<<<END_UNTRUSTED_REPO_DATA>>>"))
        self.assertLessEqual(len(t1_txt.encode("utf-8")), 4000)

        # Spec 小预算严守 --max-bytes 且内联 Diff 不截断闭合哨兵
        self._write("README.md", "\n".join(f"line {i} " + ("内容" * 20) for i in range(60)) + "\n")
        h_md = self._commit_all("md edit")
        out_md = self.tmp / "md_small.md"
        p_md = self._run("--base", h1, "--head", h_md, "--max-bytes", "2000", "--out", str(out_md), "--json")
        self.assertEqual(p_md.returncode, 0, msg=p_md.stderr + p_md.stdout)
        md_txt = out_md.read_text(encoding="utf-8")
        self.assertEqual(md_txt.count("<<<UNTRUSTED_REPO_DATA"), md_txt.count("<<<END_UNTRUSTED_REPO_DATA>>>"))
        self.assertLessEqual(len(md_txt.encode("utf-8")), 2000)

        # 4) compile_glob: src/**/ 与 **/** 生效、20 层 **/ 零 ReDoS、[z-a] 报错（AGENTS Fail-Closed，CLI exit 2）
        self.assertTrue(rp_risk.compile_glob("src/**/").match("src/a.py"))
        self.assertTrue(rp_risk.compile_glob("src/**/").match("src/x/y/a.py"))
        self.assertTrue(rp_risk.compile_glob("**/**").match("any/path.py"))
        t0 = time.monotonic()
        self.assertFalse(rp_risk.compile_glob("a/" + "**/" * 20 + "b").match("a/" + "x/" * 20 + "z"))
        self.assertLess(time.monotonic() - t0, 0.5)
        self.assertEqual(self._run("--base", h1, "--head", h_md, "--risk-path", "core/[z-a].py", "--json").returncode, 2)
        self._write("AGENTS.md", "## 安全\n- 高危路径：`core/[z-a].py`\n")
        h_ag = self._commit_all("bad glob agents")
        p_ag = self._run("--base", h_md, "--head", h_ag, "--json")
        self.assertEqual(p_ag.returncode, 0)
        self.assertTrue(json.loads(p_ag.stdout)["fail_closed"])

    def test_r1_regression_risk_spec_code_io_and_two_dot(self) -> None:
        # 1) 全大写缩写驼峰高危词段 + CLI --risk-path 覆写 --config.exclude_risk_paths
        segs = set(rp_risk.DEFAULT_RISK_SEGMENTS)
        for pth in ("src/JWTValidator.ts", "src/RBACGuard.ts", "src/ACLManager.java", "src/DDLRunner.py", "src/HTTPAuthHandler.go"):
            self.assertIsNotNone(rp_risk.match_high_risk_path(pth, segs, [], []), msg=f"missed acronym: {pth}")
        ex_g = [rp_risk.compile_glob("backend/**")]
        cli_g = [("backend/policy.py", rp_risk.compile_glob("backend/policy.py"))]
        self.assertIsNotNone(rp_risk.match_high_risk_path("backend/policy.py", set(), [], ex_g, cli_globs=cli_g))
        self.assertIsNotNone(rp_risk.match_high_risk_path("backend/policy.py", set(), [], [], cli_segments={"policy"}))

        # 2) pyproject.toml PEP 508 extras + package.json 紧邻 dependencies 非依赖行不误报
        self._write("pyproject.toml", '[project]\nname = "d"\ndependencies = [\n  "uvicorn[standard]>=0.30",\n  "requests>=2.0",\n]\n')
        self._write("package.json", '{\n  "dependencies": {\n    "a": "1.0.0"\n  },\n  "author": "old"\n}\n')
        self._write("src/app.py", "def f(): return 1\n")
        self._write("src/other.py", "def g(): return 1\n")
        self._write("tests/test_many.py", "\n".join(f"def test_old_{i}():\n    assert {i} == {i}" for i in range(3)) + "\n")
        self._write("docs/my doc.md", "# Title\n")
        self._write("src/dec.py", "@dec_a\ndef guarded_fn(x):\n    return x\n")
        self._write("src/dec_caller.py", "from .dec import guarded_fn\ndef use(): return guarded_fn(1)\n")
        self._write("src/models.py", "from dataclasses import dataclass\n_PRIV = 1\n@dataclass\nclass Item:\n    name: str\n")
        self._write("src/other_name.py", "def show(name: str):\n    return name\n")
        self._write("web/handler.ts", "export function unrelated() { return 1; }\nexport const MY_CONST = 1;\nexport const typedArrow = async (id: string): Promise<number> => {\n  return 1;\n};\nexport default function genericFn<T>(x: T) {\n  return x;\n}\n")
        self._write("web/page.tsx", "import {\n  genericFn,\n} from './handler';\nexport const v = genericFn(1);\n")
        self._write("goapp/auth/check.go", "package auth\nfunc Verify() bool {\n\treturn true\n}\n")
        self._write("goapp/api/srv.go", 'package api\nimport (\n\t"repo/goapp/auth"\n)\nfunc Handle() bool {\n\treturn auth.Verify()\n}\n')
        base = self._commit_all("base")

        # 改 package.json 紧邻 dependencies 后的 author 行 -> 不应触发 dependency_manifest！
        self._write("package.json", '{\n  "dependencies": {\n    "a": "1.0.0"\n  },\n  "author": "new"\n}\n')
        h_pkg_ok = self._commit_all("edit author only")
        p_pkg_ok = self._run("--base", base, "--head", h_pkg_ok, "--json")
        self.assertEqual(json.loads(p_pkg_ok.stdout)["high_risk_semantic_hits"], [])
        self.assertEqual(json.loads(p_pkg_ok.stdout)["recommended_tier"], "light")

        # pyproject.toml 在 extras 后加新包 -> 必须触发 dependency_manifest！
        self._write("pyproject.toml", '[project]\nname = "d"\ndependencies = [\n  "uvicorn[standard]>=0.30",\n  "requests>=2.0",\n  "evil-pkg>=1.0",\n]\n')
        h_toml = self._commit_all("add dep after extras")
        p_toml = self._run("--base", h_pkg_ok, "--head", h_toml, "--json")
        self.assertIn("dependency_manifest:pyproject.toml", json.loads(p_toml.stdout)["high_risk_semantic_hits"])

        # 3) 测试 diff 新增 50 个测试函数 + 尾部删 test_old_2 与加 @pytest.mark.skip，紧预算下必留被删与 skip 行
        new_tests = ["def test_old_0():\n    assert 0 == 0", "@pytest.mark.skip(reason='tmp')\ndef test_old_1():\n    assert 1 == 1"]
        new_tests += [f"def test_added_{i}():\n    assert {i} == {i}  # " + ("z" * 40) for i in range(50)]
        self._write("tests/test_many.py", "\n".join(new_tests) + "\n")
        h_tst = self._commit_all("many added + 1 deleted test")
        out_tst = self.tmp / "tst.md"
        p_tst = self._run("--base", h_toml, "--head", h_tst, "--max-bytes", "3200", "--out", str(out_tst), "--json")
        self.assertEqual(p_tst.returncode, 0, msg=p_tst.stderr + p_tst.stdout)
        tst_txt = out_tst.read_text(encoding="utf-8")
        self.assertLessEqual(len(tst_txt.encode("utf-8")), 3200)
        self.assertIn("-def test_old_2", tst_txt)
        self.assertIn("@pytest.mark.skip", tst_txt)

        # 4) 装饰器改动抽函数 + dataclass 字段不误报外部调用方 + TS 多行 import/typedArrow/genericFn + Go 多行跨包 import
        self._write("src/dec.py", "@dec_b\ndef guarded_fn(x):\n    return x\n")
        self._write("src/models.py", "from dataclasses import dataclass\n_PRIV = 2\n@dataclass\nclass Item:\n    name: str = 'x'\n")
        self._write("web/handler.ts", "export function unrelated() { return 1; }\nexport const MY_CONST = 2;\nexport const typedArrow = async (id: string): Promise<number> => {\n  return 2;\n};\nexport default function genericFn<T>(x: T) {\n  return x;\n}\n")
        self._write("goapp/auth/check.go", "package auth\nfunc Verify() bool {\n\treturn false\n}\n")
        h_sym = self._commit_all("symbols")
        p_sym = self._run("--base", h_tst, "--head", h_sym, "--json")
        self.assertEqual(p_sym.returncode, 0, msg=p_sym.stderr + p_sym.stdout)
        callers = set(json.loads(p_sym.stdout)["metrics"]["external_caller_files"])
        self.assertIn("src/dec_caller.py", callers)
        self.assertIn("web/page.tsx", callers)
        self.assertIn("goapp/api/srv.go", callers)
        self.assertNotIn("src/other_name.py", callers)  # dataclass 字段与 _PRIV 不再误报

        # 5) Spec 阶段 1 零误报：组件 2 不触发、反引号区间 `SR-1`–`SR-4`、SR-1a、%20/?plain=1/双反引号、仓外文件自锚点、围栏内 <!--
        ext_spec = self.tmp / "outside_draft.md"
        ext_spec.write_text("\n".join([
            "# 外置草稿",
            "自锚点：[背景](#背景)",
            "## 背景",
            "- 组件 2：不触发（普通 4 列表）",
            "```html",
            "<!-- 代码块里的注释头绝不能吃掉后文",
            "```",
            "## 决定表",
            "| ID | 决定 | 来源 | 状态 |",
            "|---|---|---|---|",
            "| `B-1` | 唯一决定 | 本 spec | 已拍板 |",
            "```html",
            "-->",
            "```",
        ]), encoding="utf-8")
        self.assertEqual(self._run("--spec-only", "--spec-file", str(ext_spec), "--json").returncode, 0)

        comp2_spec = self.repo / "docs/specs/2026-12-25-c2.md"
        comp2_spec.parent.mkdir(parents=True, exist_ok=True)
        comp2_spec.write_text("\n".join([
            "# 组件 2 测试",
            "合法链接：[空格](../my%20doc.md?plain=1#title) 与 ``[双反引号忽略](missing.md)``",
            "| ID | 决定 | 来源 | 覆盖 | 状态 |",
            "|---|---|---|---|---|",
            "| `SR-1` | 一 | 本 spec | §二 | 已拍板 |",
            "| `SR-2` | 二 | 本 spec | §二 | 已拍板 |",
            "| `SR-3` | 三 | 本 spec | §二 | 已拍板 |",
            "| `SR-4a` | 四 | 本 spec | §二 | 已拍板 |",
            "## 二、正文",
            "覆盖 `SR-1`–`SR-3` 与 `SR-4a`。",
        ]), encoding="utf-8")
        self.assertEqual(self._run("--spec-only", "--spec-file", str(comp2_spec), "--json").returncode, 0)
        comp2_spec.unlink()

        # 6) --two-dot vs 默认三点 + 非法环境变量 exit 2 + 不可写 --out exit 4 + pytest ERROR collecting exit 1
        self._git("checkout", "-q", "-b", "feat/twodot", base)
        self._write("src/app.py", "def f(): return 9\n")
        h_td = self._commit_all("td branch")
        self._git("checkout", "-q", "main")
        p_3dot = self._run("--base", h_pkg_ok, "--head", h_td, "--json")
        p_2dot = self._run("--base", h_pkg_ok, "--head", h_td, "--two-dot", "--json")
        self.assertEqual(json.loads(p_3dot.stdout)["metrics"]["changed_files"], 1)
        self.assertEqual(json.loads(p_2dot.stdout)["metrics"]["changed_files"], 2)

        p_env = self._run("--base", base, "--head", h_pkg_ok, "--json", extra_env={"REVIEW_PREP_GREP_TIMEOUT": "abc"})
        self.assertEqual(p_env.returncode, 2)
        self.assertEqual(json.loads(p_env.stdout)["exit_code"], 2)

        p_io = self._run("--base", base, "--head", h_pkg_ok, "--out", str(self.tmp), "--json")
        self.assertEqual(p_io.returncode, 4)
        self.assertEqual(json.loads(p_io.stdout)["exit_code"], 4)

        ev_col = self.tmp / "pytest_collect.log"
        ev_col.write_text("ERROR collecting tests/test_bad.py\nImportError: boom\n1 error in 0.12s\n", encoding="utf-8")
        self.assertEqual(self._run("--base", base, "--head", h_pkg_ok, "--evidence-file", str(ev_col), "--json").returncode, 1)

    def test_docs_specs_classification_skip_transparency_archive_and_link_boundary(self) -> None:
        import review_prep_spec as rp_spec

        # 1) 分类器单元测试（覆盖活跃 Spec、目录页、归档、伪前缀、子目录、大小写与非 docs/specs 路径）
        self.assertEqual(rp_spec.classify_docs_specs_path("docs/specs/2026-12-30-demo-spec.md"), "active_spec")
        self.assertEqual(rp_spec.classify_docs_specs_path("docs/specs/points.MD"), "active_spec")
        self.assertEqual(rp_spec.classify_docs_specs_path("docs/specs/archive-notes.md"), "active_spec")
        self.assertEqual(rp_spec.classify_docs_specs_path("docs/specs/README.md"), "index_page")
        self.assertEqual(rp_spec.classify_docs_specs_path("docs/specs/index.md"), "index_page")
        self.assertEqual(rp_spec.classify_docs_specs_path("docs/specs/TEMPLATE.md"), "index_page")
        self.assertEqual(rp_spec.classify_docs_specs_path("docs/specs/CHANGELOG.md"), "index_page")
        self.assertEqual(rp_spec.classify_docs_specs_path("docs/specs/sub/README.md"), "index_page")
        self.assertEqual(rp_spec.classify_docs_specs_path("docs/specs/archive/2026-09-01-old.md"), "archived")
        self.assertEqual(rp_spec.classify_docs_specs_path("docs/specs/archive/README.md"), "archived")
        self.assertEqual(rp_spec.classify_docs_specs_path("docs/specs/2026-11-01-gaps/feedback.md"), "subdir_doc")
        self.assertIsNone(rp_spec.classify_docs_specs_path("README.md"))
        self.assertIsNone(rp_spec.classify_docs_specs_path("docs/decisions/INDEX.md"))
        self.assertIsNone(rp_spec.classify_docs_specs_path("docs/specs/../README.md"))
        self.assertIsNone(rp_spec.classify_docs_specs_path("docs/specs/diagram.png"))

        # 2) 场景一（复现 #1647）：新 Spec + 更新 docs/specs/README.md + docs/decisions/INDEX.md -> exit 0 + 透明 SPEC_CHECKED / SPEC_SKIPPED + 保留 README diff
        self._write("docs/decisions/2026-01-01-old.md", "# Old ADR\n")
        self._write("docs/decisions/INDEX.md", "# ADR Index\n")
        self._write("docs/specs/README.md", "# Specs Index\n")
        self._write("docs/specs/2026-09-01-legacy.md", "# 历史旧规格\n无决定表，含旧相对链：[Old ADR](../decisions/2026-01-01-old.md)\n")
        base = self._commit_all("init docs")

        self._write(
            "docs/specs/2026-12-30-feature-spec.md",
            "\n".join([
                "# 规格：新功能",
                "## 决定表",
                "| ID | 决定 | 来源 | 状态 |",
                "|---|---|---|---|",
                "| `IR-01` | 覆盖父部门直属员工 | 原话 | 已拍板 |",
                "## 反熵增三问",
                "重叠盘点 / 减法清单 / 现状真身落点。",
            ]) + "\n",
        )
        self._write("docs/specs/README.md", "# Specs Index\n\n- [新功能](2026-12-30-feature-spec.md)\n")
        self._write("docs/decisions/INDEX.md", "# ADR Index\n\n- [Old](2026-01-01-old.md)\n")
        h_pr = self._commit_all("add spec and update index")

        out_pr = self.tmp / "pr_pack.md"
        p_pr = self._run("--base", base, "--head", h_pr, "--kind", "spec", "--out", str(out_pr), "--json")
        self.assertEqual(p_pr.returncode, 0, msg=p_pr.stderr + p_pr.stdout)
        r_pr = json.loads(p_pr.stdout)
        self.assertEqual(r_pr["spec_checked"], ["docs/specs/2026-12-30-feature-spec.md"])
        self.assertEqual(r_pr["spec_skipped"], [{"path": "docs/specs/README.md", "reason": "index_page"}])
        self.assertFalse(any("docs/specs/README.md" in w for w in r_pr["spec_lint_warnings"]))
        pr_txt = out_pr.read_text(encoding="utf-8")
        self.assertIn("- **SPEC_CHECKED**: `docs/specs/2026-12-30-feature-spec.md`", pr_txt)
        self.assertIn("- **SPEC_SKIPPED**: `docs/specs/README.md` (index_page:目录索引页)", pr_txt)
        self.assertIn("### Diff: `docs/specs/README.md`", pr_txt)

        # 3) 索引页断链仍必拦（仅报 BROKEN_LINK，不误报 SPEC_MISSING_DECISION_TABLE）
        self._write("docs/specs/README.md", "# Specs Index\n\n- [坏链](2099-01-01-missing.md)\n")
        h_bad_idx = self._commit_all("broken link in readme")
        p_bad_idx = self._run("--base", h_pr, "--head", h_bad_idx, "--kind", "spec", "--json")
        self.assertEqual(p_bad_idx.returncode, 1)
        r_bad_idx = json.loads(p_bad_idx.stdout)
        self.assertTrue(any("BROKEN_LINK" in e and "docs/specs/README.md" in e for e in r_bad_idx["hard_errors"]))
        self.assertFalse(any("SPEC_MISSING_DECISION_TABLE" in e for e in r_bad_idx["hard_errors"]))
        self.assertEqual(r_bad_idx["spec_skipped"], [{"path": "docs/specs/README.md", "reason": "index_page"}])

        # 4) 场景二：归档老 Spec（git mv 进 docs/specs/archive/，无决定表且旧相对链未改写）-> exit 0 + archived 跳过回执
        self._git("checkout", "-q", "-b", "task/archive-test", h_pr)
        (self.repo / "docs/specs/archive").mkdir(parents=True, exist_ok=True)
        self._git("mv", "docs/specs/2026-09-01-legacy.md", "docs/specs/archive/2026-09-01-legacy.md")
        h_arch = self._commit_all("archive legacy spec")
        out_arch = self.tmp / "arch_pack.md"
        p_arch = self._run("--base", h_pr, "--head", h_arch, "--kind", "spec", "--out", str(out_arch), "--json")
        self.assertEqual(p_arch.returncode, 0, msg=p_arch.stderr + p_arch.stdout)
        r_arch = json.loads(p_arch.stdout)
        self.assertEqual(r_arch["spec_checked"], [])
        self.assertEqual(r_arch["spec_skipped"], [{"path": "docs/specs/archive/2026-09-01-legacy.md", "reason": "archived"}])
        self.assertIn("archived:历史归档", out_arch.read_text(encoding="utf-8"))

        # 5) 场景三：子目录文档跳过但透明可见；伪前缀 archive-notes.md 仍按 active_spec 严检；--spec-only 显式传文件仍严检
        self._write("docs/specs/2026-11-01-gaps/feedback.md", "# 讨论纪要\n无决定表。\n")
        h_sub = self._commit_all("add subdir notes")
        out_sub = self.tmp / "sub_pack.md"
        p_sub = self._run("--base", h_arch, "--head", h_sub, "--kind", "spec", "--out", str(out_sub), "--json")
        self.assertEqual(p_sub.returncode, 0, msg=p_sub.stderr + p_sub.stdout)
        r_sub = json.loads(p_sub.stdout)
        self.assertEqual(r_sub["spec_skipped"], [{"path": "docs/specs/2026-11-01-gaps/feedback.md", "reason": "subdir_doc"}])
        self.assertIn("subdir_doc:子目录文档", out_sub.read_text(encoding="utf-8"))

        # 显式 --spec-only 指定归档或子目录文件，仍必须严格校验
        p_so_sub = self._run("--spec-only", "--spec-file", "docs/specs/2026-11-01-gaps/feedback.md", "--json")
        self.assertEqual(p_so_sub.returncode, 1)
        self.assertTrue(any("SPEC_MISSING_DECISION_TABLE" in e for e in json.loads(p_so_sub.stdout)["hard_errors"]))
        p_so_arch = self._run("--spec-only", "--spec-file", "docs/specs/archive/2026-09-01-legacy.md", "--json")
        self.assertEqual(p_so_arch.returncode, 1)

        # 伪前缀 docs/specs/archive-notes.md 不得被误豁免
        self._write("docs/specs/archive-notes.md", "# 伪前缀文件\n缺少决定表。\n")
        h_pseudo = self._commit_all("add pseudo archive file")
        p_pseudo = self._run("--base", h_sub, "--head", h_pseudo, "--kind", "spec", "--json")
        self.assertEqual(p_pseudo.returncode, 1)
        self.assertTrue(any("SPEC_MISSING_DECISION_TABLE docs/specs/archive-notes.md" in e for e in json.loads(p_pseudo.stdout)["hard_errors"]))


if __name__ == "__main__":
    unittest.main()
