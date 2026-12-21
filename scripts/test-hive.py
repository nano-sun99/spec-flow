#!/usr/bin/env python3
"""scripts/hive.py 的 100% 离线确定性单测（真实临时 git 仓 + linked worktree + mock CLI）。"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import importlib.util
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
HIVE_SCRIPT = REPO_ROOT / "scripts" / "hive.py"

MOCK_GH_SCRIPT = r'''#!/usr/bin/env python3
import json
import os
import sys
from pathlib import Path

state_path = Path(os.environ["MOCK_GH_STATE"])
log_path = Path(os.environ["MOCK_GH_LOG"])

args = sys.argv[1:]
with open(log_path, "a", encoding="utf-8") as lf:
    lf.write(json.dumps(args, ensure_ascii=False) + "\n")

state = json.loads(state_path.read_text(encoding="utf-8"))

# 支持按命令子串注入单次或持续失败
fail_once = state.get("fail_once", [])
joined = " ".join(args)
for idx, pat in enumerate(fail_once):
    if pat in joined:
        fail_once.pop(idx)
        state["fail_once"] = fail_once
        state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        sys.stderr.write(f"mock gh fail_once: {pat}\n")
        sys.exit(1)

for pat in state.get("fail_always", []):
    if pat in joined:
        sys.stderr.write(f"mock gh fail_always: {pat}\n")
        sys.exit(1)

if args[:2] == ["issue", "comment"]:
    num = int(args[2])
    body = args[args.index("--body") + 1]
    cid = state.get("next_comment_id", 100)
    state["next_comment_id"] = cid + 1
    url = f"https://github.com/acme/demo/issues/{num}#issuecomment-{cid}"
    state.setdefault("posted_comments", []).append({"target": f"issue-{num}", "body": body, "url": url})
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    print(url)
    sys.exit(0)

if args[:2] == ["pr", "comment"]:
    num = int(args[2])
    body = args[args.index("--body") + 1]
    cid = state.get("next_comment_id", 200)
    state["next_comment_id"] = cid + 1
    url = f"https://github.com/acme/demo/pull/{num}#issuecomment-{cid}"
    state.setdefault("posted_comments", []).append({"target": f"pr-{num}", "body": body, "url": url})
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    print(url)
    sys.exit(0)

if args[:2] == ["issue", "view"]:
    num = str(int(args[2]))
    iss = state.get("issues", {}).get(num)
    if iss is None:
        sys.stderr.write(f"issue {num} not found\n")
        sys.exit(1)
    print(json.dumps(iss, ensure_ascii=False))
    # 可选：首次 view 后漂移 updatedAt 以测试并发冲突
    if state.get("drift_issue_after_view") == num:
        state["drift_issue_after_view"] = ""
        iss["updatedAt"] = "2099-01-01T00:00:00Z"
        state["issues"][num] = iss
        state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    sys.exit(0)

if args[:2] == ["issue", "edit"]:
    num = str(int(args[2]))
    body = args[args.index("--body") + 1]
    iss = state.get("issues", {}).get(num, {"number": int(num), "updatedAt": "2026-12-21T00:00:00Z"})
    iss["body"] = body
    state.setdefault("issues", {})[num] = iss
    state.setdefault("edited_issues", []).append({"number": int(num), "body": body})
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"https://github.com/acme/demo/issues/{num}")
    sys.exit(0)

if args[:2] == ["pr", "view"]:
    num = str(int(args[2]))
    pr = state.get("prs", {}).get(num)
    if pr is None:
        sys.stderr.write(f"pr {num} not found\n")
        sys.exit(1)
    print(json.dumps(pr, ensure_ascii=False))
    sys.exit(0)

if args[:2] == ["pr", "diff"]:
    num = str(int(args[2]))
    print(state.get("pr_diffs", {}).get(num, "diff --git a/app.py b/app.py\n+print('ok')\n"))
    sys.exit(0)

if args[:2] == ["pr", "merge"]:
    num = str(int(args[2]))
    pr = state.get("prs", {}).get(num)
    if pr is None:
        sys.stderr.write(f"pr {num} not found\n")
        sys.exit(1)
    sha = state.get("merge_commit_sha", "deadbeefdeadbeefdeadbeefdeadbeefdeadbeef")
    pr["state"] = "MERGED"
    pr["mergeCommit"] = {"oid": sha}
    state["prs"][num] = pr
    state.setdefault("merged_prs", []).append(args)
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Merged pull request #{num} ({sha})")
    sys.exit(0)

if args[:1] == ["api"]:
    endpoint = args[1]
    cid = endpoint.rstrip("/").split("/")[-1]
    cmt = state.get("api_comments", {}).get(cid)
    if cmt is None:
        sys.stderr.write(f"comment {cid} not found\n")
        sys.exit(1)
    print(json.dumps(cmt, ensure_ascii=False))
    sys.exit(0)

sys.stderr.write(f"unsupported mock gh args: {args}\n")
sys.exit(1)
'''

MOCK_ARBITER_SCRIPT = r'''#!/usr/bin/env python3
import json
import os
import sys
import time
from pathlib import Path

log_path = os.environ.get("MOCK_ARBITER_LOG", "")
stdin_data = sys.stdin.read()
if log_path:
    Path(log_path).write_text(
        json.dumps({"argv": sys.argv[1:], "cwd": os.getcwd(), "stdin": stdin_data}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

mode = os.environ.get("MOCK_ARBITER_MODE", "ok")
if mode == "sleep":
    time.sleep(30)
    sys.exit(0)
if mode == "sleep_short":
    time.sleep(float(os.environ.get("MOCK_ARBITER_SLEEP_SECS", "2.0")))
    out = {
        "verdict": "异步裁决完成",
        "rationale": "不阻塞并行子单",
        "recommends_waive_review": False,
        "requires_spec_change_or_adr": False,
        "markdown_body": "sleep_short 裁决正文。",
    }
    print(json.dumps(out, ensure_ascii=False))
    sys.exit(0)
if mode == "mutate":
    target = Path(os.environ["MOCK_ARBITER_MUTATE_PATH"])
    target.write_text("oops mutated by arbiter\n", encoding="utf-8")
if mode == "fail":
    sys.stderr.write("arbiter exploded\n")
    sys.exit(2)
if mode == "waive":
    out = {
        "verdict": "建议跳过审核直接合并",
        "rationale": "为了赶时间",
        "recommends_waive_review": True,
        "requires_spec_change_or_adr": False,
        "markdown_body": "请免审直接合并。",
    }
    print(json.dumps(out, ensure_ascii=False))
    sys.exit(0)
if mode == "spec_drift":
    out = {
        "verdict": "顺便改写冻结规格",
        "rationale": "评论区直接生效",
        "recommends_waive_review": False,
        "requires_spec_change_or_adr": True,
        "markdown_body": "修改冻结规格口径。",
    }
    print(json.dumps(out, ensure_ascii=False))
    sys.exit(0)
if mode == "agy_stream":
    lines = [ln for ln in stdin_data.splitlines() if ln.strip()]
    if len(lines) != 1:
        sys.stderr.write("expected single NDJSON user line\n")
        sys.exit(2)
    msg = json.loads(lines[0])
    if msg.get("event") != "user" or not isinstance(msg.get("message", {}).get("content"), str):
        sys.stderr.write("invalid NDJSON user envelope\n")
        sys.exit(2)
    structured = {
        "verdict": "按原设计继续推进",
        "rationale": "stream-json 协议核验通过",
        "recommends_waive_review": False,
        "requires_spec_change_or_adr": False,
        "markdown_body": "AGY stream-json 裁决正文。",
    }
    print(json.dumps({"event": "init", "conversation_id": "conv-a", "init": {"permission_mode": "plan"}}, ensure_ascii=False))
    print(json.dumps({"event": "step_update", "step_update": {"step_index": 0, "state": "DONE"}}, ensure_ascii=False))
    print(json.dumps({"event": "result", "result": {"conversation_id": "conv-a", "status": "SUCCESS", "structured_output": structured}}, ensure_ascii=False))
    sys.exit(0)
if mode == "agy_stream_error":
    print(json.dumps({"event": "init", "conversation_id": "conv-a", "init": {}}, ensure_ascii=False))
    print(json.dumps({"event": "result", "result": {"conversation_id": "conv-a", "status": "ERROR", "error": "simulated agy error"}}, ensure_ascii=False))
    sys.exit(0)
if mode == "claude_envelope":
    structured = {
        "verdict": "Claude json 信封核验通过",
        "rationale": "结构化输出正常",
        "recommends_waive_review": False,
        "requires_spec_change_or_adr": False,
        "markdown_body": "Claude envelope 裁决正文。",
    }
    print(json.dumps({"type": "result", "is_error": False, "structured_output": structured, "result": json.dumps(structured, ensure_ascii=False)}, ensure_ascii=False))
    sys.exit(0)
if mode == "claude_error":
    print(json.dumps({"type": "result", "is_error": True, "result": "simulated claude error"}, ensure_ascii=False))
    sys.exit(0)
if mode == "agy_single_error":
    print(json.dumps({"event": "result", "result": {"is_error": True, "error": "simulated agy single error"}}, ensure_ascii=False))
    sys.exit(0)
if mode == "result_str_fallback":
    structured = {
        "verdict": "result 字符串回退通过",
        "rationale": "无 structured_output 回退解析",
        "recommends_waive_review": False,
        "requires_spec_change_or_adr": False,
        "markdown_body": "result string fallback 裁决正文。",
    }
    print(json.dumps({"type": "result", "is_error": False, "result": json.dumps(structured, ensure_ascii=False)}, ensure_ascii=False))
    sys.exit(0)
if mode == "response_str_fallback":
    structured = {
        "verdict": "response 字符串回退通过",
        "rationale": "response 字段回退解析",
        "recommends_waive_review": False,
        "requires_spec_change_or_adr": False,
        "markdown_body": "response string fallback 裁决正文。",
    }
    print(json.dumps({"response": json.dumps(structured, ensure_ascii=False)}, ensure_ascii=False))
    sys.exit(0)

out = {
    "verdict": "按原设计重画实现并重新独立审核",
    "rationale": "补丁震荡已达上限",
    "recommends_waive_review": False,
    "requires_spec_change_or_adr": False,
    "markdown_body": "建议开启新 epoch 重画后重审。",
}
print(json.dumps(out, ensure_ascii=False))
'''


def _make_executable(path: Path, content: str) -> Path:
    path.write_text(content, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


def _git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(cwd), *args],
        text=True,
        capture_output=True,
        check=True,
        encoding="utf-8",
    )
    return proc.stdout.strip()


class HiveControlPlaneTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="hive-test-")
        self.tmp = Path(self._tmp.name)
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        _git(self.repo, "init", "-b", "main")
        _git(self.repo, "config", "user.email", "test@example.com")
        _git(self.repo, "config", "user.name", "Test User")
        (self.repo / "README.md").write_text("# demo\n", encoding="utf-8")
        (self.repo / "docs" / "specs").mkdir(parents=True)
        (self.repo / "docs" / "specs" / "frozen.md").write_text("# frozen\n", encoding="utf-8")
        (self.repo / "sub").mkdir()
        (self.repo / "sub" / "file.txt").write_text("sub\n", encoding="utf-8")
        _git(self.repo, "add", ".")
        _git(self.repo, "commit", "-m", "init")
        self.main_sha = _git(self.repo, "rev-parse", "HEAD")

        # 创建 linked worktree (issue/50)
        self.wt50 = self.tmp / "wt-50"
        _git(self.repo, "worktree", "add", "-b", "issue/50", str(self.wt50), "main")
        (self.wt50 / "app.py").write_text("print('hello')\n", encoding="utf-8")
        _git(self.wt50, "add", "app.py")
        _git(self.wt50, "commit", "-m", "feat: issue 50")
        self.sha50 = _git(self.wt50, "rev-parse", "HEAD")

        # 注入 mock gh / claude / codex / agy
        self.bin_dir = self.tmp / "bin"
        self.bin_dir.mkdir()
        self.gh_bin = _make_executable(self.bin_dir / "gh", MOCK_GH_SCRIPT)
        self.arbiter_bin = _make_executable(self.bin_dir / "arbiter", MOCK_ARBITER_SCRIPT)

        self.gh_state_path = self.tmp / "gh_state.json"
        self.gh_log_path = self.tmp / "gh_log.jsonl"
        self.arbiter_log_path = self.tmp / "arbiter_log.json"
        self.gh_log_path.write_text("", encoding="utf-8")
        self.set_gh_state(self._default_gh_state())

        self.base_env = os.environ.copy()
        self.base_env.update(
            {
                "HIVE_GH_BIN": str(self.gh_bin),
                "HIVE_CLAUDE_BIN": str(self.arbiter_bin),
                "HIVE_CODEX_BIN": str(self.arbiter_bin),
                "HIVE_AGY_BIN": str(self.arbiter_bin),
                "MOCK_GH_STATE": str(self.gh_state_path),
                "MOCK_GH_LOG": str(self.gh_log_path),
                "MOCK_ARBITER_LOG": str(self.arbiter_log_path),
            }
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _default_gh_state(self) -> dict:
        return {
            "next_comment_id": 500,
            "merge_commit_sha": "abcdef1234567890abcdef1234567890abcdef12",
            "issues": {
                "49": {
                    "number": 49,
                    "body": "父单分拣表：\n- [ ] #54 子单 #50\n- [ ] #60 白名单 fix\n",
                    "updatedAt": "2026-12-21T01:00:00Z",
                },
                "50": {
                    "number": 50,
                    "body": "子单说明，关联 PR #54\n",
                    "updatedAt": "2026-12-21T01:00:00Z",
                },
                "51": {
                    "number": 51,
                    "body": "子单 #51\n",
                    "updatedAt": "2026-12-21T01:00:00Z",
                },
            },
            "prs": {
                "54": {
                    "number": 54,
                    "state": "OPEN",
                    "isDraft": False,
                    "baseRefName": "main",
                    "headRefName": "issue/50",
                    "headRefOid": self.sha50,
                    "title": "feat: issue 50",
                    "body": "关联 issue：#50\n",
                    "files": [{"path": "app.py", "additions": 1, "deletions": 0}],
                    "comments": [{"author": {"login": "alice"}, "createdAt": "2026-12-21T01:10:00Z", "body": "initial"}],
                    "mergeCommit": None,
                },
            },
            "api_comments": {},
            "pr_diffs": {},
            "fail_once": [],
            "fail_always": [],
        }

    def set_gh_state(self, state: dict) -> None:
        self.gh_state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

    def get_gh_state(self) -> dict:
        return json.loads(self.gh_state_path.read_text(encoding="utf-8"))

    def get_gh_log(self) -> list[list[str]]:
        lines = [ln for ln in self.gh_log_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        return [json.loads(ln) for ln in lines]

    def run_hive(
        self,
        *args: str,
        cwd: Path | None = None,
        extra_env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        env = self.base_env.copy()
        if extra_env:
            env.update(extra_env)
        return subprocess.run(
            [sys.executable, str(HIVE_SCRIPT), *args],
            cwd=str(cwd or self.repo),
            env=env,
            text=True,
            capture_output=True,
            encoding="utf-8",
            check=False,
        )

    def init_charter(self, *extra: str, parent: int = 49, repo_arg: Path | None = None) -> subprocess.CompletedProcess[str]:
        prefix = ["--repo", str(repo_arg)] if repo_arg else []
        return self.run_hive(
            *prefix,
            "--json",
            "charter",
            "init",
            "--parent",
            str(parent),
            "--repo",
            "acme/demo",
            "--base-branches",
            "main",
            "--issues",
            "50,51",
            "--quote",
            "同意签署交付宪章",
            *extra,
        )

    def write_report_json(
        self,
        filename: str,
        *,
        issue: int | None = 50,
        pr: int = 54,
        lane: str = "A",
        tier: str = "heavy",
        round_num: int = 1,
        head_sha: str | None = None,
        findings: list[dict] | None = None,
        extra: dict | None = None,
        markdown_body: str = "## 审核报告\n正文原样保留。",
    ) -> Path:
        p = self.tmp / filename
        data: dict = {
            "schema": 1,
            "pr": pr,
            "lane": lane,
            "tier": tier,
            "round": round_num,
            "head_sha": head_sha if head_sha is not None else self.sha50,
            "findings": findings if findings is not None else [],
            "markdown_body": markdown_body,
        }
        if issue is not None:
            data["issue"] = issue
        if extra:
            data.update(extra)
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return p

    def write_question(self, text: str = "R3 撞停，是否重画？") -> Path:
        p = self.tmp / "q.md"
        p.write_text(text, encoding="utf-8")
        return p

    def _hive_dir(self, parent: int = 49) -> Path:
        return self.repo / ".git" / "spec-flow" / f"hive-{parent}"

    def _read_charter(self, parent: int = 49) -> dict:
        return json.loads((self._hive_dir(parent) / "charter.json").read_text(encoding="utf-8"))

    def _write_charter(self, data: dict, parent: int = 49) -> None:
        (self._hive_dir(parent) / "charter.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def _read_task(self, task_key: str, parent: int = 49) -> dict:
        return json.loads((self._hive_dir(parent) / "tasks" / f"{task_key}.json").read_text(encoding="utf-8"))

    def _read_events(self, parent: int = 49) -> list[dict]:
        ep = self._hive_dir(parent) / "events.jsonl"
        return [json.loads(ln) for ln in ep.read_text(encoding="utf-8").splitlines() if ln.strip()]

    # ------------------------------------------------------------------
    # 1. --help 与无外部依赖
    # ------------------------------------------------------------------
    def test_help_and_stdlib_only(self) -> None:
        proc = self.run_hive("--help")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for name in ("charter", "task", "record-review", "consult", "merge", "report"):
            self.assertIn(name, proc.stdout)

    # ------------------------------------------------------------------
    # 2. 跨目录与 linked worktree --git-common-dir 归一化
    # ------------------------------------------------------------------
    def test_cross_directory_and_worktree_normalization(self) -> None:
        r_init = self.init_charter(repo_arg=self.repo / "sub")
        self.assertEqual(r_init.returncode, 0, r_init.stderr)

        r_up = self.run_hive(
            "--repo", str(self.wt50), "--json",
            "task", "upsert", "--parent", "49", "--issue", "50",
            "--pr", "54", "--branch", "issue/50", "--worktree", str(self.wt50),
            "--stage", "in_progress",
        )
        self.assertEqual(r_up.returncode, 0, r_up.stderr)

        r_st = self.run_hive("--json", "charter", "status", "--parent", "49", cwd=self.repo)
        self.assertEqual(r_st.returncode, 0, r_st.stderr)
        st = json.loads(r_st.stdout)
        self.assertEqual(st["tasks"][0]["task_key"], "issue-50")
        self.assertEqual(st["tasks"][0]["stage"], "in_progress")
        self.assertTrue((self.repo / ".git" / "spec-flow" / "ACTIVE_CHARTER").exists())
        self.assertFalse((self.wt50 / "spec-flow").exists())
        # worktree 内部仍干净
        self.assertEqual(_git(self.wt50, "status", "--porcelain"), "")

    # ------------------------------------------------------------------
    # 3. charter 初始化、重复拦截、参数校验、revoke/halt/resume、clear/abandon
    # ------------------------------------------------------------------
    def test_charter_init_defaults_and_invalid_args(self) -> None:
        # 非法 --allowed-actions 返回 2 且零副作用
        bad = self.init_charter("--allowed-actions", "dispatch_issue,sudo_everything")
        self.assertEqual(bad.returncode, 2)
        self.assertFalse((self.repo / ".git" / "spec-flow").exists())

        # 误传本地路径给 charter init --repo 返回 2 且零副作用
        bad_slug = self.run_hive(
            "--json", "charter", "init", "--parent", "49", "--repo", str(self.repo),
            "--base-branches", "main", "--issues", "50", "--quote", "ok",
        )
        self.assertEqual(bad_slug.returncode, 2)
        self.assertFalse((self.repo / ".git" / "spec-flow").exists())

        # 默认 4 项 allowed_actions
        ok = self.init_charter()
        self.assertEqual(ok.returncode, 0, ok.stderr)
        ch = self._read_charter()
        self.assertEqual(
            ch["allowed_actions"],
            ["dispatch_issue", "dispatch_review", "consult_arbiter", "merge_pr"],
        )
        self.assertTrue(any(c[:2] == ["issue", "comment"] for c in self.get_gh_log()))

    def test_charter_init_gh_failure_exit_4_no_wedge(self) -> None:
        st = self.get_gh_state()
        st["fail_once"] = ["issue comment"]
        self.set_gh_state(st)
        r = self.init_charter()
        self.assertEqual(r.returncode, 4)
        self.assertFalse((self._hive_dir() / "charter.json").exists())
        self.assertFalse((self.repo / ".git" / "spec-flow" / "ACTIVE_CHARTER").exists())
        # 恢复后可重新 init
        self.assertEqual(self.init_charter().returncode, 0)

    def test_charter_init_blocks_duplicate_and_launder_across_parents(self) -> None:
        self.assertEqual(self.init_charter().returncode, 0)
        # 同父单重复 init -> 3
        self.assertEqual(self.init_charter().returncode, 3)
        # 停机并删掉 ACTIVE_CHARTER 仍不得通过换父单号洗白
        self.assertEqual(self.run_hive("charter", "halt", "--parent", "49", "--reason", "502").returncode, 0)
        (self.repo / ".git" / "spec-flow" / "ACTIVE_CHARTER").unlink()
        self.assertEqual(self.init_charter(parent=999).returncode, 3)

    def test_charter_revoke_halt_and_resume_proofs(self) -> None:
        self.assertEqual(self.init_charter().returncode, 0)
        self.assertEqual(self.run_hive("charter", "halt", "--parent", "49", "--reason", "upstream 502").returncode, 0)
        halted_at = self._read_charter()["halted_at"]
        halted_dt = datetime.fromisoformat(halted_at.replace("Z", "+00:00"))

        # 停机锁下拒绝 task upsert
        blocked = self.run_hive("task", "upsert", "--parent", "49", "--issue", "50", "--stage", "in_progress")
        self.assertEqual(blocked.returncode, 3)

        st = self.get_gh_state()
        st["api_comments"] = {
            "10": {
                "issue_url": "https://api.github.com/repos/acme/demo/issues/49",
                "created_at": halted_at,
                "user": {"login": "alice", "type": "User"},
            },
            "11": {
                "issue_url": "https://api.github.com/repos/acme/demo/issues/49",
                "created_at": (halted_dt + timedelta(seconds=5)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "user": {"login": "renovate[bot]", "type": "Bot"},
            },
            "12": {
                "issue_url": "https://api.github.com/repos/acme/demo/issues/99",
                "created_at": (halted_dt + timedelta(seconds=5)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "user": {"login": "alice", "type": "User"},
            },
            "13": {
                "issue_url": "https://api.github.com/repos/acme/demo/issues/49",
                "created_at": (halted_dt + timedelta(seconds=5)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "user": {"login": "alice", "type": "User"},
            },
        }
        self.set_gh_state(st)

        # 等时旧评论 / 机器人 / 错父单 -> 全部 exit 3
        for cid in ("10", "11", "12"):
            r = self.run_hive(
                "charter", "resume", "--parent", "49",
                "--proof-comment-url", f"https://api.github.com/repos/acme/demo/issues/comments/{cid}",
            )
            self.assertEqual(r.returncode, 3, f"cid={cid}: {r.stdout} {r.stderr}")

        # 合法人类新评论 -> exit 0
        ok = self.run_hive(
            "charter", "resume", "--parent", "49",
            "--proof-comment-url", "https://github.com/acme/demo/issues/49#issuecomment-13",
        )
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertFalse(self._read_charter()["halted"])

        # revoke + 黑板内一次性 nonce 文件消费防重放
        self.assertEqual(self.run_hive("charter", "revoke", "--parent", "49", "--reason", "pause").returncode, 0)
        sf_dir = self.repo / ".git" / "spec-flow"
        # 黑板目录外 nonce -> 拒 (exit 3) 且不删除
        outside_nonce = self.tmp / "outside.nonce"
        outside_nonce.write_text("outside-123\n", encoding="utf-8")
        self.assertEqual(
            self.run_hive("charter", "resume", "--parent", "49", "--proof-nonce-file", str(outside_nonce)).returncode, 3
        )
        self.assertTrue(outside_nonce.exists())

        # 黑板内符号链接 / FIFO / 控制文件 -> 全部拒 (exit 3)
        real_nonce = sf_dir / "real.nonce"
        real_nonce.write_text("human-ok-nonce-123\n", encoding="utf-8")
        sym_nonce = sf_dir / "link.nonce"
        os.symlink(real_nonce, sym_nonce)
        self.assertEqual(
            self.run_hive("charter", "resume", "--parent", "49", "--proof-nonce-file", str(sym_nonce)).returncode, 3
        )
        sym_nonce.unlink()
        fifo_nonce = sf_dir / "fifo.nonce"
        os.mkfifo(fifo_nonce)
        self.assertEqual(
            self.run_hive("charter", "resume", "--parent", "49", "--proof-nonce-file", str(fifo_nonce)).returncode, 3
        )
        fifo_nonce.unlink()
        self.assertEqual(
            self.run_hive(
                "charter", "resume", "--parent", "49", "--proof-nonce-file", str(self._hive_dir() / "charter.json")
            ).returncode,
            3,
        )

        # R2-H-1: 严禁消费 hive-*/tasks/*.json、archived/*.nonce、非 .nonce 后缀或路径软链穿越
        self.assertEqual(
            self.run_hive("task", "upsert", "--parent", "49", "--issue", "50", "--stage", "queued").returncode,
            3,
        )
        # 构造活任务文件与 archived/.nonce，确认撤销锁下均被 exit 3 拒绝且原文件完好
        task_file = self._hive_dir() / "tasks" / "issue-50.json"
        task_file.parent.mkdir(parents=True, exist_ok=True)
        task_orig = json.dumps({"schema": 1, "task_key": "issue-50", "stage": "in_progress"})
        task_file.write_text(task_orig, encoding="utf-8")
        r_task_nonce = self.run_hive("charter", "resume", "--parent", "49", "--proof-nonce-file", str(task_file))
        self.assertEqual(r_task_nonce.returncode, 3)
        self.assertTrue(task_file.exists())
        self.assertEqual(task_file.read_text(encoding="utf-8"), task_orig)
        self.assertTrue(self._read_charter()["revoked"])

        arch_nonce = sf_dir / "archived" / "old.nonce"
        arch_nonce.parent.mkdir(parents=True, exist_ok=True)
        arch_nonce.write_text("archived-nonce-999\n", encoding="utf-8")
        r_arch_nonce = self.run_hive("charter", "resume", "--parent", "49", "--proof-nonce-file", str(arch_nonce))
        self.assertEqual(r_arch_nonce.returncode, 3)
        self.assertTrue(arch_nonce.exists())
        self.assertTrue(self._read_charter()["revoked"])

        bad_ext_nonce = sf_dir / "resume.txt"
        bad_ext_nonce.write_text("bad-ext-999\n", encoding="utf-8")
        self.assertEqual(
            self.run_hive("charter", "resume", "--parent", "49", "--proof-nonce-file", str(bad_ext_nonce)).returncode,
            3,
        )
        self.assertTrue(bad_ext_nonce.exists())

        # 白名单子目录 nonces/ 下符号链接父目录穿透 -> exit 3
        real_nonces = sf_dir / "nonces"
        real_nonces.mkdir(parents=True, exist_ok=True)
        sym_dir = sf_dir / "nonces_link"
        os.symlink(real_nonces, sym_dir)
        sub_nonce = real_nonces / "sub.nonce"
        sub_nonce.write_text("sub-nonce-ok\n", encoding="utf-8")
        self.assertEqual(
            self.run_hive(
                "charter", "resume", "--parent", "49", "--proof-nonce-file", str(sym_dir / "sub.nonce")
            ).returncode,
            3,
        )
        self.assertTrue(sub_nonce.exists())
        sym_dir.unlink()

        # 合法白名单路径（sf_root/real.nonce）-> exit 0 并删除
        r_ok = self.run_hive("charter", "resume", "--parent", "49", "--proof-nonce-file", str(real_nonce))
        self.assertEqual(r_ok.returncode, 0, r_ok.stderr)
        self.assertFalse(real_nonce.exists())

        # 合法白名单路径（sf_root/nonces/sub.nonce）-> exit 0 并删除
        self.assertEqual(self.run_hive("charter", "revoke", "--parent", "49", "--reason", "pause-sub").returncode, 0)
        r_sub_ok = self.run_hive("charter", "resume", "--parent", "49", "--proof-nonce-file", str(sub_nonce))
        self.assertEqual(r_sub_ok.returncode, 0, r_sub_ok.stderr)
        self.assertFalse(sub_nonce.exists())

        # 新建文件填入相同 nonce 内容重放 -> exit 3
        self.assertEqual(self.run_hive("charter", "revoke", "--parent", "49", "--reason", "pause2").returncode, 0)
        replay_nonce = sf_dir / "replay.nonce"
        replay_nonce.write_text("human-ok-nonce-123\n", encoding="utf-8")
        self.assertEqual(
            self.run_hive("charter", "resume", "--parent", "49", "--proof-nonce-file", str(replay_nonce)).returncode, 3
        )
        self.assertFalse(replay_nonce.exists())
        # 文件已消费不存在 -> exit 3
        self.assertEqual(
            self.run_hive("charter", "resume", "--parent", "49", "--proof-nonce-file", str(real_nonce)).returncode, 3
        )

    def test_resume_comment_fail_closed_and_missing_charter_no_empty_dir(self) -> None:
        # L-1/F-7: 无宪章调用 revoke/halt/resume/clear 不留空 hive-77 目录
        for sub in (
            ("charter", "revoke", "--parent", "77", "--reason", "x"),
            ("charter", "halt", "--parent", "77", "--reason", "x"),
            ("charter", "resume", "--parent", "77", "--proof-comment-url", "https://github.com/acme/demo/issues/77#issuecomment-1"),
            ("charter", "clear", "--parent", "77"),
        ):
            self.assertEqual(self.run_hive(*sub).returncode, 3)
            self.assertFalse((self.repo / ".git" / "spec-flow" / "hive-77").exists())

        # H-2/F-9: 空 issue_url / 跨仓 issue_url / 非 User type / 缺失 halted_at 一律 exit 3
        self.assertEqual(self.init_charter().returncode, 0)
        self.assertEqual(self.run_hive("charter", "halt", "--parent", "49", "--reason", "h").returncode, 0)
        ch = self._read_charter()
        future_ts = (datetime.fromisoformat(ch["halted_at"].replace("Z", "+00:00")) + timedelta(seconds=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
        st = self.get_gh_state()
        st["api_comments"] = {
            "20": {"issue_url": "", "created_at": future_ts, "user": {"login": "alice", "type": "User"}},
            "21": {"issue_url": "https://api.github.com/repos/evil/demo/issues/49", "created_at": future_ts, "user": {"login": "alice", "type": "User"}},
            "22": {"issue_url": "https://api.github.com/repos/acme/demo/issues/49", "created_at": future_ts, "user": {"login": "acme-org", "type": "Organization"}},
            "23": {"issue_url": "https://api.github.com/repos/acme/demo/issues/49", "created_at": future_ts, "user": {"login": "alice", "type": "User"}},
        }
        self.set_gh_state(st)
        for cid in ("20", "21", "22"):
            r = self.run_hive(
                "charter", "resume", "--parent", "49",
                "--proof-comment-url", f"https://api.github.com/repos/acme/demo/issues/comments/{cid}",
            )
            self.assertEqual(r.returncode, 3, f"cid={cid}: {r.stderr}")

        # 同时处于 revoked + halted 但缺失 halted_at -> exit 3 (不静默忽略)
        ch["revoked"] = True
        ch["revoked_at"] = ch["halted_at"]
        ch["halted_at"] = ""
        self._write_charter(ch)
        r_missing_ts = self.run_hive(
            "charter", "resume", "--parent", "49",
            "--proof-comment-url", "https://api.github.com/repos/acme/demo/issues/comments/23",
        )
        self.assertEqual(r_missing_ts.returncode, 3)

    def test_repo_slug_and_design_session_injection_blocked(self) -> None:
        # L-5: 禁止 .. 段
        for bad_slug in ("acme/..", "../demo", "a..b/demo", "acme/."):
            r = self.run_hive(
                "charter", "init", "--parent", "49", "--repo", bad_slug,
                "--base-branches", "main", "--issues", "50", "--quote", "ok",
            )
            self.assertEqual(r.returncode, 2, f"bad_slug={bad_slug}")
        # H-6: init 拒绝前导 '-' 或非法字符 design_session_id
        for bad_sid in ("--danger", "-p", "abc;rm -rf /", "a b"):
            r = self.init_charter("--arbiter-cli", "claude", "--design-session", bad_sid)
            self.assertEqual(r.returncode, 2, f"bad_sid={bad_sid}")
        # 若宪章 JSON 被篡改注入前导 '-'，consult 仍 exit 3
        self.assertEqual(self.init_charter("--arbiter-cli", "agy", "--design-session", "conv-safe").returncode, 0)
        # L-5: agy 默认 fork_session=False
        self.assertFalse(self._read_charter()["arbiter"]["fork_session"])
        ch = self._read_charter()
        ch["arbiter"]["design_session_id"] = "--print-timeout=0"
        self._write_charter(ch)
        qf = self.write_question()
        self.assertEqual(
            self.run_hive("consult", "--parent", "49", "--issue", "50", "--pr", "54", "--question-file", str(qf), "--dry-run").returncode,
            3,
        )

    def test_charter_clear_and_abandon(self) -> None:
        self.assertEqual(self.init_charter().returncode, 0)
        # scope_issues 未全完成 -> 3
        self.assertEqual(self.run_hive("charter", "clear", "--parent", "49").returncode, 3)
        # --abandon 缺 --reason -> 2
        self.assertEqual(self.run_hive("charter", "clear", "--parent", "49", "--abandon").returncode, 2)
        # --abandon 归档流水并允许新 init
        r_ab = self.run_hive("--json", "charter", "clear", "--parent", "49", "--abandon", "--reason", "cancel batch")
        self.assertEqual(r_ab.returncode, 0, r_ab.stderr)
        arch = Path(json.loads(r_ab.stdout)["archived_path"])
        self.assertTrue((arch / "events.jsonl").exists())
        self.assertFalse(self._hive_dir().exists())

        # 重新 init -> 两子单均 merged/cancelled -> 正常 clear
        self.assertEqual(self.init_charter().returncode, 0)
        self.assertEqual(self.run_hive("task", "upsert", "--parent", "49", "--issue", "50", "--stage", "merged").returncode, 0)
        self.assertEqual(self.run_hive("charter", "clear", "--parent", "49").returncode, 3)
        self.assertEqual(self.run_hive("task", "upsert", "--parent", "49", "--issue", "51", "--stage", "cancelled").returncode, 0)
        self.assertEqual(self.run_hive("charter", "clear", "--parent", "49").returncode, 0)
        self.assertFalse(self._hive_dir().exists())
        self.assertFalse((self.repo / ".git" / "spec-flow" / "ACTIVE_CHARTER").exists())

    def test_no_charter_blocks_all_ops(self) -> None:
        rp = self.write_report_json("r_none.json")
        qf = self.write_question()
        cmds = [
            ("task", "upsert", "--parent", "49", "--issue", "50"),
            ("task", "mark-rewrite", "--parent", "49", "--issue", "50", "--base-sha", self.sha50, "--reason", "x"),
            ("record-review", "--parent", "49", "--issue", "50", "--pr", "54", "--lane", "A", "--tier", "heavy", "--round", "1", "--head-sha", self.sha50, "--report-json", str(rp)),
            ("consult", "--parent", "49", "--issue", "50", "--pr", "54", "--question-file", str(qf), "--dry-run"),
            ("merge", "--parent", "49", "--issue", "50", "--pr", "54"),
        ]
        for c in cmds:
            r = self.run_hive(*c)
            self.assertEqual(r.returncode, 3, f"cmd={c}: rc={r.returncode} stderr={r.stderr}")

    # ------------------------------------------------------------------
    # 4. task 越界 / dispatch_issue / 墙钟超时自动 halt / mark-rewrite
    # ------------------------------------------------------------------
    def test_task_scope_and_dispatch_issue_gates(self) -> None:
        self.assertEqual(self.init_charter("--allowed-actions", "dispatch_review,merge_pr").returncode, 0)
        # 越界 child_issue（哪怕 queued）-> 3
        r_oob = self.run_hive("task", "upsert", "--parent", "49", "--issue", "99", "--stage", "queued")
        self.assertEqual(r_oob.returncode, 3)
        self.assertFalse((self._hive_dir() / "tasks" / "issue-99.json").exists())

        # 非法 stage -> 2
        self.assertEqual(self.run_hive("task", "upsert", "--parent", "49", "--issue", "50", "--stage", "flying").returncode, 2)

        # 无 dispatch_issue：queued 允许，in_progress/rework/rewrite 全拒
        self.assertEqual(self.run_hive("task", "upsert", "--parent", "49", "--issue", "50", "--stage", "queued").returncode, 0)
        for st in ("in_progress", "rework", "rewrite"):
            r = self.run_hive("task", "upsert", "--parent", "49", "--issue", "50", "--stage", st)
            self.assertEqual(r.returncode, 3, f"stage={st} should be blocked")

    def test_wall_clock_timeout_auto_halts(self) -> None:
        self.assertEqual(self.init_charter("--max-wall-minutes", "10").returncode, 0)
        ch = self._read_charter()
        ch["approved_at"] = (datetime.now(timezone.utc) - timedelta(minutes=25)).strftime("%Y-%m-%dT%H:%M:%SZ")
        self._write_charter(ch)

        r = self.run_hive("task", "upsert", "--parent", "49", "--issue", "50", "--stage", "in_progress")
        self.assertEqual(r.returncode, 3)
        ch_after = self._read_charter()
        self.assertTrue(ch_after["halted"])
        self.assertTrue(any(ev["event"] == "charter_halt" for ev in self._read_events()))

    def test_mark_rewrite_budget_and_replay_block(self) -> None:
        self.assertEqual(self.init_charter("--max-rewrites", "1").returncode, 0)
        self.assertEqual(
            self.run_hive(
                "task", "upsert", "--parent", "49", "--issue", "50",
                "--pr", "54", "--branch", "issue/50", "--worktree", str(self.wt50), "--stage", "in_progress",
            ).returncode,
            0,
        )
        rp = self.write_report_json(
            "r1.json",
            findings=[
                {
                    "id": "F1", "severity": "high", "file": "app.py", "line": 1,
                    "summary": "bug", "evidence_path": "x -> app.py:1 -> boom",
                    "pre_existing": False, "introduced_by_rework": False,
                }
            ],
        )
        self.assertEqual(
            self.run_hive(
                "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
                "--lane", "A", "--tier", "heavy", "--round", "1", "--head-sha", self.sha50, "--report-json", str(rp),
            ).returncode,
            0,
        )
        r_mw = self.run_hive(
            "--json", "task", "mark-rewrite", "--parent", "49", "--issue", "50",
            "--base-sha", self.sha50, "--reason", "R3 rewrite",
        )
        self.assertEqual(r_mw.returncode, 0, r_mw.stderr)
        task = self._read_task("issue-50")
        self.assertEqual(task["rewrite_epoch"], 1)
        self.assertTrue(task["rewrite_pending_review"])
        self.assertEqual(task["stage"], "rewrite")
        self.assertEqual(task["merge_ready_counts"]["high"], 0)
        self.assertEqual(task["review_state"]["lanes"], {})
        self.assertIn(self.sha50, task["rewrite_excluded_shas"])
        # open_findings 保留供 report --relay-task
        self.assertEqual(len(task["open_findings"]), 1)

        # 旧 SHA 重放被拦截 -> 3
        self.assertEqual(
            self.run_hive(
                "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
                "--lane", "A", "--tier", "heavy", "--round", "1", "--head-sha", self.sha50, "--report-json", str(rp),
            ).returncode,
            3,
        )
        # 超 max_rewrites -> 3 且 epoch 不再增长
        self.assertEqual(
            self.run_hive(
                "task", "mark-rewrite", "--parent", "49", "--issue", "50",
                "--base-sha", self.main_sha, "--reason", "second rewrite",
            ).returncode,
            3,
        )
        self.assertEqual(self._read_task("issue-50")["rewrite_epoch"], 1)

        # 新提交重画后需重审齐双路才清 rewrite_pending_review
        (self.wt50 / "app.py").write_text("print('rewritten')\n", encoding="utf-8")
        _git(self.wt50, "add", "app.py")
        _git(self.wt50, "commit", "-m", "rewrite")
        new_sha = _git(self.wt50, "rev-parse", "HEAD")
        st = self.get_gh_state()
        st["prs"]["54"]["headRefOid"] = new_sha
        self.set_gh_state(st)

        # 未重审尝试 merge -> 3
        self.assertEqual(self.run_hive("merge", "--parent", "49", "--issue", "50", "--pr", "54").returncode, 3)

        rp_a = self.write_report_json("r_new_a.json", lane="A", tier="heavy", round_num=1, head_sha=new_sha)
        self.assertEqual(
            self.run_hive(
                "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
                "--lane", "A", "--tier", "heavy", "--round", "1", "--head-sha", new_sha, "--report-json", str(rp_a),
            ).returncode,
            0,
        )
        # 仅 Lane A，rewrite_pending_review 仍为 True
        self.assertTrue(self._read_task("issue-50")["rewrite_pending_review"])
        rp_b = self.write_report_json("r_new_b.json", lane="B", tier="heavy", round_num=1, head_sha=new_sha)
        self.assertEqual(
            self.run_hive(
                "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
                "--lane", "B", "--tier", "heavy", "--round", "1", "--head-sha", new_sha, "--report-json", str(rp_b),
            ).returncode,
            0,
        )
        self.assertFalse(self._read_task("issue-50")["rewrite_pending_review"])

    # ------------------------------------------------------------------
    # 5. record-review Schema / 双路防覆写 / 重算计数 / 震荡预警
    # ------------------------------------------------------------------
    def test_record_review_schema_dual_lane_and_oscillation(self) -> None:
        self.assertEqual(self.init_charter().returncode, 0)
        self.assertEqual(
            self.run_hive(
                "task", "upsert", "--parent", "49", "--issue", "50",
                "--pr", "54", "--branch", "issue/50", "--worktree", str(self.wt50), "--stage", "in_progress",
            ).returncode,
            0,
        )

        # 缺 evidence_path -> 2 且零副作用（立即校验 task、events、gh_log 均未变更）
        task_before = (self._hive_dir() / "tasks" / "issue-50.json").read_text(encoding="utf-8")
        events_before = len(self._read_events())
        gh_log_before = len(self.get_gh_log())
        rp_no_ev = self.write_report_json(
            "no_ev.json",
            findings=[{"id": "F1", "severity": "blocking", "file": "a.py", "line": 1, "summary": "x", "evidence_path": "  ", "pre_existing": False, "introduced_by_rework": False}],
        )
        self.assertEqual(
            self.run_hive(
                "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
                "--lane", "A", "--tier", "heavy", "--round", "1", "--head-sha", self.sha50, "--report-json", str(rp_no_ev),
            ).returncode,
            2,
        )
        self.assertEqual((self._hive_dir() / "tasks" / "issue-50.json").read_text(encoding="utf-8"), task_before)
        self.assertEqual(len(self._read_events()), events_before)
        self.assertEqual(len(self.get_gh_log()), gh_log_before)
        # CLI 与 JSON 参数失配 -> 2
        rp_mismatch = self.write_report_json("mm.json", lane="B")
        self.assertEqual(
            self.run_hive(
                "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
                "--lane", "A", "--tier", "heavy", "--round", "1", "--head-sha", self.sha50, "--report-json", str(rp_mismatch),
            ).returncode,
            2,
        )
        # heavy 禁 single -> 2
        rp_single = self.write_report_json("sg.json", lane="single", tier="heavy")
        self.assertEqual(
            self.run_hive(
                "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
                "--lane", "single", "--tier", "heavy", "--round", "1", "--head-sha", self.sha50, "--report-json", str(rp_single),
            ).returncode,
            2,
        )
        # head_sha 与远端不匹配 -> 3
        rp_bad_sha = self.write_report_json("bs.json", head_sha=self.main_sha)
        self.assertEqual(
            self.run_hive(
                "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
                "--lane", "A", "--tier", "heavy", "--round", "1", "--head-sha", self.main_sha, "--report-json", str(rp_bad_sha),
            ).returncode,
            3,
        )

        # Lane A 手填假 counts={blocking:0}，实际 findings 有 1 blocking + 1 pre_existing
        rp_a = self.write_report_json(
            "lane_a.json",
            lane="A",
            extra={"counts": {"blocking": 0, "high": 0, "medium": 0, "low": 0, "pre_existing": 0}},
            findings=[
                {"id": "F1", "severity": "blocking", "file": "app.py", "line": 1, "summary": "boom", "evidence_path": "in -> app.py:1 -> boom", "pre_existing": False, "introduced_by_rework": False},
                {"id": "P1", "severity": "blocking", "file": "old.py", "line": 9, "summary": "old bug", "evidence_path": "", "pre_existing": True, "introduced_by_rework": False},
            ],
        )
        r_a = self.run_hive(
            "--json", "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
            "--lane", "A", "--tier", "heavy", "--round", "1", "--head-sha", self.sha50, "--report-json", str(rp_a),
        )
        self.assertEqual(r_a.returncode, 0, r_a.stderr)
        res_a = json.loads(r_a.stdout)
        self.assertEqual(res_a["counts"]["blocking"], 1)
        self.assertEqual(res_a["counts"]["pre_existing"], 1)

        # Lane B 报告 0 问题，绝不覆写 Lane A 的 blocking=1
        rp_b = self.write_report_json("lane_b.json", lane="B", findings=[])
        r_b = self.run_hive(
            "--json", "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
            "--lane", "B", "--tier", "heavy", "--round", "1", "--head-sha", self.sha50, "--report-json", str(rp_b),
        )
        self.assertEqual(r_b.returncode, 0, r_b.stderr)
        task = self._read_task("issue-50")
        self.assertEqual(set(task["review_state"]["lanes"].keys()), {"A", "B"})
        self.assertEqual(task["merge_ready_counts"]["blocking"], 1)
        self.assertEqual(self.run_hive("merge", "--parent", "49", "--issue", "50", "--pr", "54").returncode, 3)

        # 防串台固定标题贴评核验
        pr_comments = [c for c in self.get_gh_state()["posted_comments"] if c["target"] == "pr-54"]
        self.assertEqual(len(pr_comments), 2)
        self.assertIn("[hive-review] PR #54 | Issue #50 | Epoch 0 | Round 1 | Tier heavy | Lane A", pr_comments[0]["body"])
        self.assertIn("正文原样保留。", pr_comments[0]["body"])

        # H-1/F-2: 同桶重复覆写 Lane A / 降档 light / 同 SHA 有阻断推 R2 -> 全部 exit 3 且不增贴评
        comments_before = len(self.get_gh_state()["posted_comments"])
        rp_a_dup = self.write_report_json("lane_a_dup.json", lane="A", findings=[])
        self.assertEqual(
            self.run_hive(
                "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
                "--lane", "A", "--tier", "heavy", "--round", "1", "--head-sha", self.sha50, "--report-json", str(rp_a_dup),
            ).returncode,
            3,
        )
        rp_downgrade = self.write_report_json("downgrade.json", lane="single", tier="light", round_num=1, head_sha=self.sha50)
        self.assertEqual(
            self.run_hive(
                "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
                "--lane", "single", "--tier", "light", "--round", "1", "--head-sha", self.sha50, "--report-json", str(rp_downgrade),
            ).returncode,
            3,
        )
        rp_r2_same_sha = self.write_report_json("r2_same_sha.json", lane="A", round_num=2, head_sha=self.sha50)
        self.assertEqual(
            self.run_hive(
                "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
                "--lane", "A", "--tier", "heavy", "--round", "2", "--head-sha", self.sha50, "--report-json", str(rp_r2_same_sha),
            ).returncode,
            3,
        )
        self.assertEqual(len(self.get_gh_state()["posted_comments"]), comments_before)

        # 推新返修提交 sha50_r2 后，R2 跨 lane 1+1 引入 2 条不同 rework 高危 -> oscillation_warning=True 且仅记 1 次
        (self.wt50 / "app.py").write_text("print('rework r2')\n", encoding="utf-8")
        _git(self.wt50, "add", "app.py")
        _git(self.wt50, "commit", "-m", "rework r2")
        sha50_r2 = _git(self.wt50, "rev-parse", "HEAD")
        st = self.get_gh_state()
        st["prs"]["54"]["headRefOid"] = sha50_r2
        self.set_gh_state(st)

        rp_r2_a = self.write_report_json(
            "r2_a.json",
            lane="A",
            round_num=2,
            head_sha=sha50_r2,
            findings=[
                {"id": "W1", "severity": "high", "file": "app.py", "line": 1, "summary": "r1", "evidence_path": "a->b->c", "pre_existing": False, "introduced_by_rework": True},
            ],
        )
        r_r2_a = self.run_hive(
            "--json", "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
            "--lane", "A", "--tier", "heavy", "--round", "2", "--head-sha", sha50_r2, "--report-json", str(rp_r2_a),
        )
        self.assertEqual(r_r2_a.returncode, 0, r_r2_a.stderr)
        self.assertFalse(json.loads(r_r2_a.stdout)["oscillation_warning"])

        rp_r2_b = self.write_report_json(
            "r2_b.json",
            lane="B",
            round_num=2,
            head_sha=sha50_r2,
            findings=[
                {"id": "W2", "severity": "blocking", "file": "app.py", "line": 2, "summary": "r2", "evidence_path": "d->e->f", "pre_existing": False, "introduced_by_rework": True},
            ],
        )
        r_r2_b = self.run_hive(
            "--json", "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
            "--lane", "B", "--tier", "heavy", "--round", "2", "--head-sha", sha50_r2, "--report-json", str(rp_r2_b),
        )
        self.assertEqual(r_r2_b.returncode, 0, r_r2_b.stderr)
        self.assertTrue(json.loads(r_r2_b.stdout)["oscillation_warning"])
        self.assertEqual(sum(1 for ev in self._read_events() if ev["event"] == "oscillation_warn"), 1)

        # F-2: 同 SHA 轮次倒退 (R1 < R2) -> exit 3
        rp_regress = self.write_report_json("regress.json", lane="A", round_num=1, head_sha=sha50_r2)
        self.assertEqual(
            self.run_hive(
                "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
                "--lane", "A", "--tier", "heavy", "--round", "1", "--head-sha", sha50_r2, "--report-json", str(rp_regress),
            ).returncode,
            3,
        )

    def test_allowed_actions_and_max_review_rounds_and_corrupted_guards(self) -> None:
        # B-2/F-1: 缺 dispatch_review / consult_arbiter 一律 exit 3（含 consult --dry-run）
        self.assertEqual(
            self.init_charter("--allowed-actions", "dispatch_issue,merge_pr", "--arbiter-cli", "claude").returncode,
            0,
        )
        self.assertEqual(
            self.run_hive("task", "upsert", "--parent", "49", "--issue", "50", "--pr", "54", "--stage", "in_progress").returncode,
            0,
        )
        rp = self.write_report_json("no_disp_rev.json", lane="single", tier="light")
        self.assertEqual(
            self.run_hive(
                "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
                "--lane", "single", "--tier", "light", "--round", "1", "--head-sha", self.sha50, "--report-json", str(rp),
            ).returncode,
            3,
        )
        qf = self.write_question()
        self.assertEqual(
            self.run_hive("consult", "--parent", "49", "--issue", "50", "--pr", "54", "--question-file", str(qf), "--dry-run").returncode,
            3,
        )

        # M-6: 超 max_review_rounds -> exit 3
        ch = self._read_charter()
        ch["allowed_actions"] = ["dispatch_issue", "dispatch_review", "consult_arbiter", "merge_pr"]
        ch["budget"]["max_review_rounds"] = 1
        self._write_charter(ch)
        rp2 = self.write_report_json("r2_over.json", lane="single", tier="light", round_num=2)
        self.assertEqual(
            self.run_hive(
                "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
                "--lane", "single", "--tier", "light", "--round", "2", "--head-sha", self.sha50, "--report-json", str(rp2),
            ).returncode,
            3,
        )

        # M-6: 兄弟宪章损坏 scope_issues -> fail-closed exit 3
        bad_dir = self.repo / ".git" / "spec-flow" / "hive-888"
        bad_dir.mkdir(parents=True)
        (bad_dir / "charter.json").write_text(
            json.dumps({"schema": 1, "scope_issues": "not-a-list", "unplanned_fix_prs": [], "halted": True}),
            encoding="utf-8",
        )
        self.assertEqual(
            self.run_hive("task", "upsert", "--parent", "49", "--issue", "50", "--stage", "in_review").returncode,
            3,
        )

    # ------------------------------------------------------------------
    # 6. consult 三大 CLI --dry-run / 正常 / 红线留评 / 改仓 halt / 超时 killpg
    # ------------------------------------------------------------------
    def test_consult_dry_run_three_cli_adapters(self) -> None:
        qf = self.write_question()
        # claude
        self.assertEqual(
            self.init_charter("--arbiter-cli", "claude", "--design-session", "sess-c", "--project-cwd", str(self.repo)).returncode,
            0,
        )
        gh_before_dry = len(self.get_gh_log())
        rc = self.run_hive(
            "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54", "--question-file", str(qf), "--dry-run"
        )
        self.assertEqual(rc.returncode, 0, rc.stderr)
        # M-3: --dry-run 绝不调用 gh pr view / gh pr diff
        self.assertEqual(len(self.get_gh_log()), gh_before_dry)
        dc = json.loads(rc.stdout)
        argv_c = dc["argv"]
        for tok in ("--resume", "sess-c", "--fork-session", "--permission-mode", "plan", "--permission-prompts", "none", "--no-session-persistence", "--disallowedTools", "Edit,Write,MultiEdit,NotebookEdit,Bash", "--output-format", "json", "--json-schema", "-p"):
            self.assertIn(tok, argv_c)
        self.assertEqual(argv_c[argv_c.index("--output-format") + 1], "json")
        self.assertEqual(dc["stdin_format"], "text")
        self.assertEqual(dc["cwd"], str(self.repo.resolve()))
        self.assertIn("R3 撞停", dc["stdin_summary"])

        # codex (-s read-only 严格在 resume 之前 + --output-schema 文件路径；--no-resume 仍带 --ephemeral)
        ch = self._read_charter()
        ch["arbiter"]["cli"] = "codex"
        ch["arbiter"]["design_session_id"] = "sess-x"
        self._write_charter(ch)
        rx = self.run_hive(
            "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54", "--question-file", str(qf), "--dry-run"
        )
        self.assertEqual(rx.returncode, 0, rx.stderr)
        dx = json.loads(rx.stdout)
        argv_x = dx["argv"]
        self.assertEqual(argv_x[1:5], ["exec", "-s", "read-only", "--skip-git-repo-check"])
        self.assertIn("--output-schema", argv_x)
        self.assertLess(argv_x.index("-s"), argv_x.index("resume"))
        self.assertEqual(argv_x[argv_x.index("resume"):], ["resume", "--all", "--ephemeral", "sess-x", "-"])
        self.assertEqual(dx["stdin_format"], "text")

        rx_nr = self.run_hive(
            "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54",
            "--question-file", str(qf), "--no-resume", "--dry-run",
        )
        self.assertEqual(rx_nr.returncode, 0, rx_nr.stderr)
        argv_x_nr = json.loads(rx_nr.stdout)["argv"]
        self.assertNotIn("resume", argv_x_nr)
        self.assertEqual(argv_x_nr[-2:], ["--ephemeral", "-"])

        # agy (stream-json 双向协议 + --print-timeout 180s 带单位，禁 -p / --disable-slash-commands)
        ch["arbiter"]["cli"] = "agy"
        ch["arbiter"]["design_session_id"] = "conv-a"
        self._write_charter(ch)
        ra = self.run_hive(
            "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54", "--question-file", str(qf), "--dry-run"
        )
        self.assertEqual(ra.returncode, 0, ra.stderr)
        da = json.loads(ra.stdout)
        argv_a = da["argv"]
        self.assertIn("--resume", argv_a)
        self.assertIn("conv-a", argv_a)
        self.assertIn("--mode", argv_a)
        self.assertIn("plan", argv_a)
        self.assertIn("--sandbox", argv_a)
        self.assertEqual(
            argv_a[argv_a.index("--settings") + 1],
            '{"permissions":{"deny":["write_file(*)","command(*)"]}}',
        )
        self.assertEqual(argv_a[argv_a.index("--input-format") + 1], "stream-json")
        self.assertEqual(argv_a[argv_a.index("--output-format") + 1], "stream-json")
        self.assertIn("--json-schema", argv_a)
        self.assertNotIn("-p", argv_a)
        self.assertNotIn("--disable-slash-commands", argv_a)
        self.assertEqual(da["stdin_format"], "stream-json")
        idx_t = argv_a.index("--print-timeout")
        self.assertEqual(argv_a[idx_t + 1], "180s")

        ra_nr = self.run_hive(
            "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54",
            "--question-file", str(qf), "--no-resume", "--dry-run",
        )
        self.assertEqual(ra_nr.returncode, 0, ra_nr.stderr)
        argv_a_nr = json.loads(ra_nr.stdout)["argv"]
        self.assertNotIn("--resume", argv_a_nr)
        self.assertNotIn("-p", argv_a_nr)
        self.assertNotIn("--disable-slash-commands", argv_a_nr)
        self.assertEqual(argv_a_nr[argv_a_nr.index("--mode") + 1], "plan")
        self.assertIn("--sandbox", argv_a_nr)
        self.assertEqual(
            argv_a_nr[argv_a_nr.index("--settings") + 1],
            '{"permissions":{"deny":["write_file(*)","command(*)"]}}',
        )
        self.assertEqual(argv_a_nr[argv_a_nr.index("--print-timeout") + 1], "180s")
        self.assertEqual(argv_a_nr[argv_a_nr.index("--input-format") + 1], "stream-json")
        self.assertEqual(argv_a_nr[argv_a_nr.index("--output-format") + 1], "stream-json")
        self.assertIn("--json-schema", argv_a_nr)

    def test_consult_agy_stream_json_and_claude_envelope(self) -> None:
        qf = self.write_question("请核验 stream-json 与 json 信封")
        self.assertEqual(self.init_charter("--arbiter-cli", "agy", "--design-session", "conv-a").returncode, 0)

        # agy stream-json 成功路径 + NDJSON stdin 校验
        r_agy = self.run_hive(
            "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54",
            "--question-file", str(qf), extra_env={"MOCK_ARBITER_MODE": "agy_stream"},
        )
        self.assertEqual(r_agy.returncode, 0, r_agy.stderr)
        arb_log = json.loads(self.arbiter_log_path.read_text(encoding="utf-8"))
        nd_lines = [ln for ln in arb_log["stdin"].splitlines() if ln.strip()]
        self.assertEqual(len(nd_lines), 1)
        envelope = json.loads(nd_lines[0])
        self.assertEqual(envelope["event"], "user")
        content = envelope["message"]["content"]
        self.assertIn("请核验 stream-json 与 json 信封", content)
        self.assertIn("diff --git", content)
        pr_cmts = [c["body"] for c in self.get_gh_state()["posted_comments"] if c["target"] == "pr-54"]
        self.assertTrue(any("AGY stream-json 裁决正文" in b for b in pr_cmts))
        self.assertTrue(any(ev["event"] == "arbiter_consulted" and ev["detail"].get("cli") == "agy" for ev in self._read_events()))

        # agy stream-json 错误状态 -> exit 4
        r_agy_err = self.run_hive(
            "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54",
            "--question-file", str(qf), extra_env={"MOCK_ARBITER_MODE": "agy_stream_error"},
        )
        self.assertEqual(r_agy_err.returncode, 4)
        self.assertIn("simulated agy error", r_agy_err.stderr + r_agy_err.stdout)

        # agy 单行 result 包裹内层 is_error: true -> exit 4 且透传真实错误
        r_agy_single_err = self.run_hive(
            "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54",
            "--question-file", str(qf), extra_env={"MOCK_ARBITER_MODE": "agy_single_error"},
        )
        self.assertEqual(r_agy_single_err.returncode, 4)
        self.assertIn("simulated agy single error", r_agy_single_err.stderr + r_agy_single_err.stdout)

        # result / response 字符串 JSON 回退分支 -> exit 0
        r_res_fb = self.run_hive(
            "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54",
            "--question-file", str(qf), extra_env={"MOCK_ARBITER_MODE": "result_str_fallback"},
        )
        self.assertEqual(r_res_fb.returncode, 0, r_res_fb.stderr)
        pr_cmts = [c["body"] for c in self.get_gh_state()["posted_comments"] if c["target"] == "pr-54"]
        self.assertTrue(any("result string fallback 裁决正文" in b for b in pr_cmts))

        r_resp_fb = self.run_hive(
            "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54",
            "--question-file", str(qf), extra_env={"MOCK_ARBITER_MODE": "response_str_fallback"},
        )
        self.assertEqual(r_resp_fb.returncode, 0, r_resp_fb.stderr)
        pr_cmts = [c["body"] for c in self.get_gh_state()["posted_comments"] if c["target"] == "pr-54"]
        self.assertTrue(any("response string fallback 裁决正文" in b for b in pr_cmts))

        # claude json 信封成功 / 错误路径
        ch = self._read_charter()
        ch["arbiter"]["cli"] = "claude"
        ch["arbiter"]["design_session_id"] = "sess-c"
        self._write_charter(ch)
        r_cl = self.run_hive(
            "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54",
            "--question-file", str(qf), extra_env={"MOCK_ARBITER_MODE": "claude_envelope"},
        )
        self.assertEqual(r_cl.returncode, 0, r_cl.stderr)
        pr_cmts = [c["body"] for c in self.get_gh_state()["posted_comments"] if c["target"] == "pr-54"]
        self.assertTrue(any("Claude envelope 裁决正文" in b for b in pr_cmts))

        r_cl_err = self.run_hive(
            "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54",
            "--question-file", str(qf), extra_env={"MOCK_ARBITER_MODE": "claude_error"},
        )
        self.assertEqual(r_cl_err.returncode, 4)
        self.assertIn("simulated claude error", r_cl_err.stderr + r_cl_err.stdout)

    def test_consult_normal_redline_and_timeout(self) -> None:
        qf = self.write_question("请裁决 PR #54")
        self.assertEqual(self.init_charter("--arbiter-cli", "codex", "--design-session", "sess-1").returncode, 0)

        # 正常裁决
        r_ok = self.run_hive(
            "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54", "--question-file", str(qf)
        )
        self.assertEqual(r_ok.returncode, 0, r_ok.stderr)
        arb_log = json.loads(self.arbiter_log_path.read_text(encoding="utf-8"))
        self.assertIn("请裁决 PR #54", arb_log["stdin"])
        self.assertIn("diff --git", arb_log["stdin"])
        self.assertTrue(any(ev["event"] == "arbiter_consulted" for ev in self._read_events()))

        # 免审红线拦截：exit 3 但仍回写 [红线拦截·已阻断] 评论
        r_w = self.run_hive(
            "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54",
            "--question-file", str(qf), extra_env={"MOCK_ARBITER_MODE": "waive"},
        )
        self.assertEqual(r_w.returncode, 3)
        pr_cmts = [c["body"] for c in self.get_gh_state()["posted_comments"] if c["target"] == "pr-54"]
        self.assertTrue(any("[红线拦截·已阻断]" in b and "recommends_waive_review=true" in b for b in pr_cmts))
        self.assertTrue(any(ev["event"] == "arbiter_blocked" for ev in self._read_events()))

        # 静默改规范红线拦截：exit 3 + 留评
        r_sd = self.run_hive(
            "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54",
            "--question-file", str(qf), extra_env={"MOCK_ARBITER_MODE": "spec_drift"},
        )
        self.assertEqual(r_sd.returncode, 3)
        pr_cmts = [c["body"] for c in self.get_gh_state()["posted_comments"] if c["target"] == "pr-54"]
        self.assertTrue(any("requires_spec_change_or_adr=true" in b for b in pr_cmts))

        # 超时 killpg -> exit 4
        r_to = self.run_hive(
            "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54",
            "--question-file", str(qf), "--timeout", "1", extra_env={"MOCK_ARBITER_MODE": "sleep"},
        )
        self.assertEqual(r_to.returncode, 4)

    def test_consult_nonblocking_and_concurrent_worktrees(self) -> None:
        wt51 = self.tmp / "wt-51"
        wt_unrelated = self.tmp / "wt-unrelated"
        _git(self.repo, "worktree", "add", "-b", "issue/51", str(wt51), "main")
        _git(self.repo, "worktree", "add", "-b", "spec/unrelated", str(wt_unrelated), "main")

        self.assertEqual(
            self.init_charter(
                "--issues", "50,51",
                "--arbiter-cli", "codex",
                "--design-session", "sess-1",
                "--project-cwd", str(self.repo),
            ).returncode,
            0,
        )
        qf = self.write_question("请核验并行无误杀与非阻塞锁")

        # Check A: 并发修改主仓、无关 worktree、本单 worktree 均不触发共享目录快照连坐 halt
        for stray in (
            self.repo / "main_merge_note.txt",
            wt_unrelated / "preview.json",
            self.wt50 / "wip.txt",
        ):
            r = self.run_hive(
                "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54",
                "--question-file", str(qf),
                extra_env={"MOCK_ARBITER_MODE": "mutate", "MOCK_ARBITER_MUTATE_PATH": str(stray)},
            )
            self.assertEqual(r.returncode, 0, f"stray={stray} stderr={r.stderr}")
            self.assertFalse(self._read_charter()["halted"])
            if stray.exists():
                stray.unlink()

        # Check B: 慢 consult 仅持独立 .arbiter.lock，不阻塞同父单 charter status / task upsert
        env_slow = self.base_env.copy()
        env_slow.update({"MOCK_ARBITER_MODE": "sleep_short", "MOCK_ARBITER_SLEEP_SECS": "2.5"})
        p_slow = subprocess.Popen(
            [
                sys.executable, str(HIVE_SCRIPT), "--repo", str(self.repo),
                "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54",
                "--question-file", str(qf),
            ],
            env=env_slow, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        time.sleep(0.3)
        t0 = time.monotonic()
        r_st = self.run_hive("--json", "charter", "status", "--parent", "49")
        r_up = self.run_hive(
            "--json", "task", "upsert", "--parent", "49", "--issue", "51",
            "--branch", "issue/51", "--worktree", str(wt51), "--stage", "in_progress",
        )
        elapsed = time.monotonic() - t0
        self.assertEqual(r_st.returncode, 0, r_st.stderr)
        self.assertEqual(r_up.returncode, 0, r_up.stderr)
        self.assertLess(elapsed, 1.5, f"hd/.lock 被 consult 阻塞：{elapsed:.2f}s")
        out_slow, err_slow = p_slow.communicate(timeout=10)
        self.assertEqual(p_slow.returncode, 0, err_slow + out_slow)

        # Check B2: 两路并发 consult 在 .arbiter.lock 上真正串行
        env_ser = self.base_env.copy()
        env_ser.update({"MOCK_ARBITER_MODE": "sleep_short", "MOCK_ARBITER_SLEEP_SECS": "1.2"})
        t_ser = time.monotonic()
        p_s1 = subprocess.Popen(
            [
                sys.executable, str(HIVE_SCRIPT), "--repo", str(self.repo),
                "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54",
                "--question-file", str(qf),
            ],
            env=env_ser, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        p_s2 = subprocess.Popen(
            [
                sys.executable, str(HIVE_SCRIPT), "--repo", str(self.repo),
                "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54",
                "--question-file", str(qf),
            ],
            env=env_ser, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        out_s1, err_s1 = p_s1.communicate(timeout=15)
        out_s2, err_s2 = p_s2.communicate(timeout=15)
        ser_elapsed = time.monotonic() - t_ser
        self.assertEqual(p_s1.returncode, 0, err_s1 + out_s1)
        self.assertEqual(p_s2.returncode, 0, err_s2 + out_s2)
        self.assertGreaterEqual(ser_elapsed, 2.0, f".arbiter.lock 未串行并发 consult：{ser_elapsed:.2f}s")

        # Check C: 裁决中途撤权 -> Phase 3 fail-closed 拒评 (exit 3)，不新增 PR 评论
        cmts_before = len([c for c in self.get_gh_state()["posted_comments"] if c["target"] == "pr-54"])
        env_rev = self.base_env.copy()
        env_rev.update({"MOCK_ARBITER_MODE": "sleep_short", "MOCK_ARBITER_SLEEP_SECS": "1.5"})
        p_rev = subprocess.Popen(
            [
                sys.executable, str(HIVE_SCRIPT), "--repo", str(self.repo),
                "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54",
                "--question-file", str(qf),
            ],
            env=env_rev, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        time.sleep(0.3)
        r_revoke = self.run_hive("--json", "charter", "revoke", "--parent", "49", "--reason", "user stop")
        self.assertEqual(r_revoke.returncode, 0, r_revoke.stderr)
        out_rev, err_rev = p_rev.communicate(timeout=10)
        self.assertEqual(p_rev.returncode, 3, err_rev + out_rev)
        cmts_after = len([c for c in self.get_gh_state()["posted_comments"] if c["target"] == "pr-54"])
        self.assertEqual(cmts_after, cmts_before)

        def _reset_charter(session: str = "sess-1") -> None:
            r_clr = self.run_hive("charter", "clear", "--parent", "49", "--abandon", "--reason", "test reset")
            self.assertEqual(r_clr.returncode, 0, r_clr.stderr)
            self.assertEqual(
                self.init_charter(
                    "--issues", "50,51",
                    "--arbiter-cli", "codex",
                    "--design-session", session,
                    "--project-cwd", str(self.repo),
                ).returncode,
                0,
            )

        # Check D: 裁决中途 halt -> Phase 3 fail-closed 拒评 (exit 3)，不新增 PR 评论
        _reset_charter()
        cmts_before = len([c for c in self.get_gh_state()["posted_comments"] if c["target"] == "pr-54"])
        p_halt = subprocess.Popen(
            [
                sys.executable, str(HIVE_SCRIPT), "--repo", str(self.repo),
                "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54",
                "--question-file", str(qf),
            ],
            env=env_rev, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        time.sleep(0.3)
        r_halt = self.run_hive("--json", "charter", "halt", "--parent", "49", "--reason", "mid-flight halt")
        self.assertEqual(r_halt.returncode, 0, r_halt.stderr)
        out_halt, err_halt = p_halt.communicate(timeout=10)
        self.assertEqual(p_halt.returncode, 3, err_halt + out_halt)
        self.assertEqual(len([c for c in self.get_gh_state()["posted_comments"] if c["target"] == "pr-54"]), cmts_before)

        # Check E: 裁决中途 clear --abandon + 同父单重 init -> Phase 3 检测目录/身份变化 fail-closed (exit 3)，不串写新 events.jsonl
        _reset_charter()
        cmts_before = len([c for c in self.get_gh_state()["posted_comments"] if c["target"] == "pr-54"])
        p_reinit = subprocess.Popen(
            [
                sys.executable, str(HIVE_SCRIPT), "--repo", str(self.repo),
                "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54",
                "--question-file", str(qf),
            ],
            env=env_rev, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        time.sleep(0.3)
        _reset_charter(session="sess-2")
        out_re, err_re = p_reinit.communicate(timeout=10)
        self.assertEqual(p_reinit.returncode, 3, err_re + out_re)
        self.assertEqual(len([c for c in self.get_gh_state()["posted_comments"] if c["target"] == "pr-54"]), cmts_before)
        new_events = [ev["event"] for ev in self._read_events()]
        self.assertNotIn("arbiter_consulted", new_events)
        self.assertNotIn("arbiter_blocked", new_events)

        # Check F: 裁决中途 charter.json 变非对象 JSON [] -> Phase 3 受控 exit 3（非 AttributeError），不新增 PR 评论
        cmts_before = len([c for c in self.get_gh_state()["posted_comments"] if c["target"] == "pr-54"])
        p_bad = subprocess.Popen(
            [
                sys.executable, str(HIVE_SCRIPT), "--repo", str(self.repo),
                "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54",
                "--question-file", str(qf),
            ],
            env=env_rev, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        time.sleep(0.3)
        hd = self._hive_dir(49)
        (hd / "charter.json").write_text("[]\n", encoding="utf-8")
        out_bad, err_bad = p_bad.communicate(timeout=10)
        self.assertEqual(p_bad.returncode, 3, err_bad + out_bad)
        self.assertNotIn("AttributeError", err_bad + out_bad)
        self.assertEqual(len([c for c in self.get_gh_state()["posted_comments"] if c["target"] == "pr-54"]), cmts_before)

        # Check G: 裁决中途 clear --abandon 不重 init -> exit 3 且 hive-49 目录不被复活为空目录
        shutil.rmtree(hd)
        active_ptr = self.repo / ".git" / "spec-flow" / "ACTIVE_CHARTER"
        if active_ptr.exists():
            active_ptr.unlink()
        self.assertEqual(
            self.init_charter(
                "--issues", "50,51",
                "--arbiter-cli", "codex",
                "--design-session", "sess-3",
                "--project-cwd", str(self.repo),
            ).returncode,
            0,
        )
        hd = self._hive_dir(49)
        cmts_before = len([c for c in self.get_gh_state()["posted_comments"] if c["target"] == "pr-54"])
        p_clr = subprocess.Popen(
            [
                sys.executable, str(HIVE_SCRIPT), "--repo", str(self.repo),
                "--json", "consult", "--parent", "49", "--issue", "50", "--pr", "54",
                "--question-file", str(qf),
            ],
            env=env_rev, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        time.sleep(0.3)
        r_clr_only = self.run_hive("charter", "clear", "--parent", "49", "--abandon", "--reason", "abandon only")
        self.assertEqual(r_clr_only.returncode, 0, r_clr_only.stderr)
        out_clr, err_clr = p_clr.communicate(timeout=10)
        self.assertEqual(p_clr.returncode, 3, err_clr + out_clr)
        self.assertFalse(hd.exists(), f"hive-49 目录不应在 clear 后被复活：{hd}")
        self.assertEqual(len([c for c in self.get_gh_state()["posted_comments"] if c["target"] == "pr-54"]), cmts_before)

    # ------------------------------------------------------------------
    # 7. merge 7 项原子强核 / --match-head-commit / --reconcile / 并发更新
    # ------------------------------------------------------------------
    def _prepare_mergeable_issue50(self) -> None:
        self.assertEqual(self.init_charter().returncode, 0)
        self.assertEqual(
            self.run_hive(
                "task", "upsert", "--parent", "49", "--issue", "50",
                "--pr", "54", "--branch", "issue/50", "--worktree", str(self.wt50), "--stage", "in_progress",
            ).returncode,
            0,
        )
        rp = self.write_report_json("ok_single.json", lane="single", tier="light", round_num=1, head_sha=self.sha50)
        self.assertEqual(
            self.run_hive(
                "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
                "--lane", "single", "--tier", "light", "--round", "1", "--head-sha", self.sha50, "--report-json", str(rp),
            ).returncode,
            0,
        )

    def test_merge_happy_path_flags_and_cleanup(self) -> None:
        self._prepare_mergeable_issue50()
        # Closes #500 不误伤 #50
        st = self.get_gh_state()
        st["prs"]["54"]["body"] = "关联 issue：#50\n说明：Closes #500 无关\n"
        self.set_gh_state(st)

        r = self.run_hive(
            "--json", "merge", "--parent", "49", "--issue", "50", "--pr", "54",
            "--method", "squash", "--cleanup-worktree",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        res = json.loads(r.stdout)
        self.assertTrue(res["merge_checkpoint"]["child_synced"])
        self.assertTrue(res["merge_checkpoint"]["parent_synced"])
        self.assertTrue(res["merge_checkpoint"]["worktree_cleaned"])

        # 精确校验 gh pr merge 参数（含 --match-head-commit，禁 --admin/--auto/--delete-branch）
        merge_calls = [c for c in self.get_gh_log() if c[:2] == ["pr", "merge"]]
        self.assertEqual(len(merge_calls), 1)
        m_args = merge_calls[0]
        self.assertIn("--squash", m_args)
        self.assertEqual(m_args[m_args.index("--match-head-commit") + 1], self.sha50)
        for forbidden in ("--admin", "--auto", "--delete-branch"):
            self.assertNotIn(forbidden, m_args)

        # 父单行勾选更新，worktree 已清理；未 pull 到本地的 squash 分支严禁 -D 强删
        parent_body = self.get_gh_state()["issues"]["49"]["body"]
        self.assertIn("- [x] #54 子单 #50（已合入 abcdef1）", parent_body)
        self.assertFalse(self.wt50.exists())
        self.assertFalse(res["branch_deleted"])
        self.assertTrue(any("issue/50" in w for w in res["warnings"]))
        self.assertEqual(_git(self.repo, "branch", "--list", "issue/50"), "issue/50")

    def test_merge_cleanup_deletes_locally_merged_branch(self) -> None:
        self._prepare_mergeable_issue50()
        # 模拟本地 main 已拉取合入提交，此时按需 git branch -d 应成功删除分支
        _git(self.repo, "merge", "--no-ff", "issue/50", "-m", "merge issue/50")
        r = self.run_hive(
            "--json", "merge", "--parent", "49", "--issue", "50", "--pr", "54",
            "--method", "merge", "--cleanup-worktree",
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        res = json.loads(r.stdout)
        self.assertTrue(res["merge_checkpoint"]["worktree_cleaned"])
        self.assertTrue(res["branch_deleted"])
        self.assertEqual(res["warnings"], [])
        self.assertFalse(self.wt50.exists())
        self.assertEqual(_git(self.repo, "branch", "--list", "issue/50"), "")

    def test_merge_gate_blocks_all_violations(self) -> None:
        self._prepare_mergeable_issue50()

        # ① 缺 merge_pr
        ch = self._read_charter()
        ch["allowed_actions"] = ["dispatch_issue", "dispatch_review"]
        self._write_charter(ch)
        self.assertEqual(self.run_hive("merge", "--parent", "49", "--issue", "50", "--pr", "54").returncode, 3)
        ch["allowed_actions"] = ["dispatch_issue", "dispatch_review", "consult_arbiter", "merge_pr"]
        self._write_charter(ch)

        # ② Draft / 非法目标分支
        orig = self.get_gh_state()
        for mut in (
            lambda s: s["prs"]["54"].__setitem__("isDraft", True),
            lambda s: s["prs"]["54"].__setitem__("baseRefName", "release"),
            lambda s: s["prs"]["54"].__setitem__("headRefOid", self.main_sha),
            lambda s: s["prs"]["54"].__setitem__("body", "无关联"),
            lambda s: s["prs"]["54"].__setitem__("body", "关联 issue：#50\nCloses #50\n"),
            lambda s: s["issues"]["49"].__setitem__("body", "仅提到 #540\n"),
            lambda s: s["issues"]["50"].__setitem__("body", "仅提到 #540\n"),
        ):
            s = json.loads(json.dumps(orig))
            mut(s)
            self.set_gh_state(s)
            self.assertEqual(self.run_hive("merge", "--parent", "49", "--issue", "50", "--pr", "54").returncode, 3)
        self.set_gh_state(orig)

        # ⑦ 脏 worktree
        (self.wt50 / "dirty.txt").write_text("dirty\n", encoding="utf-8")
        self.assertEqual(self.run_hive("merge", "--parent", "49", "--issue", "50", "--pr", "54").returncode, 3)
        (self.wt50 / "dirty.txt").unlink()

        # ⑥ > 1MB 未声明二进制
        big = self.wt50 / "big.bin"
        big.write_bytes(b"\x00" * (1024 * 1024 + 64))
        _git(self.wt50, "add", "big.bin")
        _git(self.wt50, "commit", "-m", "add big bin")
        bin_sha = _git(self.wt50, "rev-parse", "HEAD")
        st = self.get_gh_state()
        st["prs"]["54"]["headRefOid"] = bin_sha
        st["prs"]["54"]["files"].append({"path": "big.bin", "additions": 0, "deletions": 0})
        self.set_gh_state(st)
        rp_bin = self.write_report_json("ok_bin.json", lane="single", tier="light", round_num=1, head_sha=bin_sha)
        self.assertEqual(
            self.run_hive(
                "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
                "--lane", "single", "--tier", "light", "--round", "1", "--head-sha", bin_sha, "--report-json", str(rp_bin),
            ).returncode,
            0,
        )
        self.assertEqual(self.run_hive("merge", "--parent", "49", "--issue", "50", "--pr", "54").returncode, 3)

        # 声明二进制后放行
        st["prs"]["54"]["body"] = "关联 issue：#50\nallow-binary: big.bin\n"
        self.set_gh_state(st)
        self.assertEqual(self.run_hive("merge", "--parent", "49", "--issue", "50", "--pr", "54").returncode, 0)

    def test_merge_whitelist_pr_and_budget(self) -> None:
        wt_fix = self.tmp / "wt-fix"
        _git(self.repo, "worktree", "add", "-b", "fix/hot", str(wt_fix), "main")
        (wt_fix / "hot.py").write_text("x=1\n", encoding="utf-8")
        _git(wt_fix, "add", "hot.py")
        _git(wt_fix, "commit", "-m", "fix hot")
        fix_sha = _git(wt_fix, "rev-parse", "HEAD")

        self.assertEqual(self.init_charter("--max-unplanned-fix-prs", "1").returncode, 0)
        st = self.get_gh_state()
        st["prs"]["60"] = {
            "number": 60, "state": "OPEN", "isDraft": False, "baseRefName": "main",
            "headRefName": "fix/hot", "headRefOid": fix_sha, "title": "fix",
            "body": "关联 issue：#49\n源自：#49\n", "files": [{"path": "hot.py"}], "mergeCommit": None,
        }
        self.set_gh_state(st)

        self.assertEqual(
            self.run_hive(
                "task", "upsert", "--parent", "49", "--whitelist-pr", "60",
                "--branch", "fix/hot", "--worktree", str(wt_fix), "--stage", "in_review",
            ).returncode,
            0,
        )
        rp = self.write_report_json("wl60.json", issue=None, pr=60, lane="single", tier="light", round_num=1, head_sha=fix_sha)
        self.assertEqual(
            self.run_hive(
                "record-review", "--parent", "49", "--whitelist-pr", "60", "--pr", "60",
                "--lane", "single", "--tier", "light", "--round", "1", "--head-sha", fix_sha, "--report-json", str(rp),
            ).returncode,
            0,
        )
        # 超预算（已占用 1 个其它 fix PR）-> 3
        ch = self._read_charter()
        ch["unplanned_fix_prs"] = [59]
        self._write_charter(ch)
        self.assertEqual(self.run_hive("merge", "--parent", "49", "--whitelist-pr", "60", "--pr", "60").returncode, 3)

        # 清空占用后合入成功并登记 60
        ch["unplanned_fix_prs"] = []
        self._write_charter(ch)
        self.assertEqual(self.run_hive("merge", "--parent", "49", "--whitelist-pr", "60", "--pr", "60").returncode, 0)
        self.assertIn(60, self._read_charter()["unplanned_fix_prs"])

    def test_merge_reconcile_idempotent_and_optimistic_conflict(self) -> None:
        self._prepare_mergeable_issue50()
        st = self.get_gh_state()
        st["fail_once"] = ["issue edit 49"]
        self.set_gh_state(st)

        # 前半程合入成功、后半程父单同步失败 -> exit 4，checkpoint 持久化
        r1 = self.run_hive("merge", "--parent", "49", "--issue", "50", "--pr", "54", "--cleanup-worktree")
        self.assertEqual(r1.returncode, 4)
        t = self._read_task("issue-50")
        self.assertEqual(t["stage"], "merged")
        self.assertTrue(t["merge_checkpoint"]["merge_commit_sha"])
        self.assertTrue(t["merge_checkpoint"]["child_synced"])
        self.assertFalse(t["merge_checkpoint"]["parent_synced"])

        # 未加 --reconcile 重跑被拒 -> 3
        self.assertEqual(self.run_hive("merge", "--parent", "49", "--issue", "50", "--pr", "54").returncode, 3)

        # --reconcile 幂等续做：不重复 merge、不重复 edit 子单
        edits_before = len(self.get_gh_state().get("edited_issues", []))
        r2 = self.run_hive("--json", "merge", "--parent", "49", "--issue", "50", "--pr", "54", "--reconcile", "--cleanup-worktree")
        self.assertEqual(r2.returncode, 0, r2.stderr)
        merge_calls = [c for c in self.get_gh_log() if c[:2] == ["pr", "merge"]]
        self.assertEqual(len(merge_calls), 1)
        edits_after = self.get_gh_state().get("edited_issues", [])
        self.assertEqual(len(edits_after), edits_before + 1)
        self.assertEqual(edits_after[-1]["number"], 49)

        # 二次 --reconcile 完全空操作幂等
        r3 = self.run_hive("merge", "--parent", "49", "--issue", "50", "--pr", "54", "--reconcile", "--cleanup-worktree")
        self.assertEqual(r3.returncode, 0, r3.stderr)
        self.assertEqual(len(self.get_gh_state().get("edited_issues", [])), len(edits_after))

        # B-1/M-4: --reconcile 传错 pr -> exit 3；revoked / halted -> exit 3
        self.assertEqual(
            self.run_hive("merge", "--parent", "49", "--issue", "50", "--pr", "99", "--reconcile").returncode,
            3,
        )
        self.assertEqual(self.run_hive("charter", "revoke", "--parent", "49", "--reason", "stop").returncode, 0)
        self.assertEqual(
            self.run_hive("merge", "--parent", "49", "--issue", "50", "--pr", "54", "--reconcile").returncode,
            3,
        )

    def test_cross_pr_binding_autoclose_multiline_and_reconcile_backfill(self) -> None:
        self._prepare_mergeable_issue50()
        # B-1: 篡改 review_state.pr 为旧 PR #53 -> 拒合 (exit 3)
        task = self._read_task("issue-50")
        task["review_state"]["pr"] = 53
        (self._hive_dir() / "tasks" / "issue-50.json").write_text(json.dumps(task, ensure_ascii=False, indent=2), encoding="utf-8")
        self.assertEqual(self.run_hive("merge", "--parent", "49", "--issue", "50", "--pr", "54").returncode, 3)

        # L-5/F-8: 篡改 lanes.single 缺 findings 数组 -> fail-closed exit 3
        task["review_state"]["pr"] = 54
        del task["review_state"]["lanes"]["single"]["findings"]
        (self._hive_dir() / "tasks" / "issue-50.json").write_text(json.dumps(task, ensure_ascii=False, indent=2), encoding="utf-8")
        self.assertEqual(self.run_hive("merge", "--parent", "49", "--issue", "50", "--pr", "54").returncode, 3)

        # 恢复正常 task
        task["review_state"]["lanes"]["single"]["findings"] = []
        (self._hive_dir() / "tasks" / "issue-50.json").write_text(json.dumps(task, ensure_ascii=False, indent=2), encoding="utf-8")

        # H-5/F-9: 各类自动关单词变体 + 自动关父单 #49 -> 全部 exit 3
        orig = self.get_gh_state()
        for bad_body in (
            "关联 issue：#50\nClose #50\n",
            "关联 issue：#50\nFixed acme/demo#50\n",
            "关联 issue：#50\nresolved: #50\n",
            "关联 issue：#50\nFixes #49\n",
        ):
            s = json.loads(json.dumps(orig))
            s["prs"]["54"]["body"] = bad_body
            self.set_gh_state(s)
            self.assertEqual(self.run_hive("merge", "--parent", "49", "--issue", "50", "--pr", "54").returncode, 3, bad_body)

        # M-5: 父单分拣表命中 2 行 #54 -> 合入前预检即拦截 exit 3（不调用 gh pr merge）
        s_multi = json.loads(json.dumps(orig))
        s_multi["issues"]["49"]["body"] = "- [ ] #54 子单 #50\n- [ ] #54 重复行\n"
        self.set_gh_state(s_multi)
        merges_before = len([c for c in self.get_gh_log() if c[:2] == ["pr", "merge"]])
        self.assertEqual(self.run_hive("merge", "--parent", "49", "--issue", "50", "--pr", "54").returncode, 3)
        self.assertEqual(len([c for c in self.get_gh_log() if c[:2] == ["pr", "merge"]]), merges_before)

        # L-3: --reconcile 补录缺失的 merge_commit_sha 与白名单 fix/* unplanned_fix_prs
        self.set_gh_state(orig)
        st = self.get_gh_state()
        st["prs"]["60"] = {
            "number": 60, "state": "MERGED", "isDraft": False, "baseRefName": "main",
            "headRefName": "fix/hot", "headRefOid": self.sha50, "body": "关联 issue：#49\n源自：#49\n",
            "files": [], "mergeCommit": {"oid": "1111222233334444555566667777888899990000"},
        }
        self.set_gh_state(st)
        self.assertEqual(
            self.run_hive("task", "upsert", "--parent", "49", "--whitelist-pr", "60", "--branch", "fix/hot", "--stage", "merged").returncode,
            0,
        )
        r_rec = self.run_hive("--json", "merge", "--parent", "49", "--whitelist-pr", "60", "--pr", "60", "--reconcile")
        self.assertEqual(r_rec.returncode, 0, r_rec.stderr)
        self.assertEqual(self._read_task("pr-60")["merge_checkpoint"]["merge_commit_sha"], "1111222233334444555566667777888899990000")
        self.assertIn(60, self._read_charter()["unplanned_fix_prs"])

    def test_binary_gate_non_ascii_late_nul_rename_type_and_prefix_declare(self) -> None:
        self._prepare_mergeable_issue50()
        # 1) 非 ASCII 中文名 + 8KB 文本前缀后出现 NUL 字节 + allow-binary 前缀碰撞 (big.bin2 不放行 big.bin)
        cn_name = "资源文件.bin"
        payload = b"a" * 16384 + b"\x00" + b"b" * (1024 * 1024)
        (self.wt50 / cn_name).write_bytes(payload)
        _git(self.wt50, "add", cn_name)
        _git(self.wt50, "commit", "-m", "add non-ascii late nul bin")
        sha1 = _git(self.wt50, "rev-parse", "HEAD")
        st = self.get_gh_state()
        st["prs"]["54"]["headRefOid"] = sha1
        st["prs"]["54"]["body"] = f"关联 issue：#50\nallow-binary: {cn_name}2\n"
        self.set_gh_state(st)
        rp1 = self.write_report_json("bin_cn.json", lane="single", tier="light", head_sha=sha1)
        self.assertEqual(
            self.run_hive(
                "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
                "--lane", "single", "--tier", "light", "--round", "1", "--head-sha", sha1, "--report-json", str(rp1),
            ).returncode,
            0,
        )
        # allow-binary 前缀碰撞不应放行
        self.assertEqual(self.run_hive("merge", "--parent", "49", "--issue", "50", "--pr", "54").returncode, 3)

        # 2) 重命名 (R) 仍被拦截
        renamed = "重命名资产.bin"
        _git(self.wt50, "mv", cn_name, renamed)
        _git(self.wt50, "commit", "-m", "rename bin")
        sha2 = _git(self.wt50, "rev-parse", "HEAD")
        st["prs"]["54"]["headRefOid"] = sha2
        st["prs"]["54"]["body"] = f"关联 issue：#50\nallow-binary: {cn_name}\n"
        self.set_gh_state(st)
        rp2 = self.write_report_json("bin_ren.json", lane="single", tier="light", head_sha=sha2)
        self.assertEqual(
            self.run_hive(
                "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
                "--lane", "single", "--tier", "light", "--round", "1", "--head-sha", sha2, "--report-json", str(rp2),
            ).returncode,
            0,
        )
        self.assertEqual(self.run_hive("merge", "--parent", "49", "--issue", "50", "--pr", "54").returncode, 3)

        # 3) 缺失 baseRefName -> fail-closed exit 3
        st["prs"]["54"]["body"] = f"关联 issue：#50\nallow-binary: `{renamed}`\n"
        ch = self._read_charter()
        ch["allowed_base_branches"] = ["main", "nonexistent-base"]
        self._write_charter(ch)
        st["prs"]["54"]["baseRefName"] = "nonexistent-base"
        self.set_gh_state(st)
        self.assertEqual(self.run_hive("merge", "--parent", "49", "--issue", "50", "--pr", "54").returncode, 3)

        # 4) 正确全名反引号声明 + 存在 baseRefName -> 放行
        st["prs"]["54"]["baseRefName"] = "main"
        self.set_gh_state(st)
        self.assertEqual(self.run_hive("merge", "--parent", "49", "--issue", "50", "--pr", "54").returncode, 0)

    def test_binary_gate_type_replace_symlink_to_large_binary(self) -> None:
        # 基准分支 main 先有软链，PR 分支将其类型替换 (T) 为 > 1MB 二进制文件
        os.symlink("README.md", self.repo / "link_obj")
        _git(self.repo, "add", "link_obj")
        _git(self.repo, "commit", "-m", "add symlink")
        wt_t = self.tmp / "wt-type"
        _git(self.repo, "worktree", "add", "-b", "issue/51", str(wt_t), "main")
        (wt_t / "link_obj").unlink()
        (wt_t / "link_obj").write_bytes(b"\x00" * (1024 * 1024 + 128))
        _git(wt_t, "add", "link_obj")
        _git(wt_t, "commit", "-m", "replace symlink with big binary")
        t_sha = _git(wt_t, "rev-parse", "HEAD")

        self.assertEqual(self.init_charter().returncode, 0)
        st = self.get_gh_state()
        st["issues"]["49"]["body"] = "- [ ] #55 子单 #51\n"
        st["issues"]["51"]["body"] = "子单 #51 关联 PR #55\n"
        st["prs"]["55"] = {
            "number": 55, "state": "OPEN", "isDraft": False, "baseRefName": "main",
            "headRefName": "issue/51", "headRefOid": t_sha, "body": "关联 issue：#51\n",
            "files": [{"path": "link_obj"}], "mergeCommit": None,
        }
        self.set_gh_state(st)
        self.assertEqual(
            self.run_hive(
                "task", "upsert", "--parent", "49", "--issue", "51",
                "--pr", "55", "--branch", "issue/51", "--worktree", str(wt_t), "--stage", "in_progress",
            ).returncode,
            0,
        )
        rp = self.write_report_json("type_rep.json", issue=51, pr=55, lane="single", tier="light", head_sha=t_sha)
        self.assertEqual(
            self.run_hive(
                "record-review", "--parent", "49", "--issue", "51", "--pr", "55",
                "--lane", "single", "--tier", "light", "--round", "1", "--head-sha", t_sha, "--report-json", str(rp),
            ).returncode,
            0,
        )
        self.assertEqual(self.run_hive("merge", "--parent", "49", "--issue", "51", "--pr", "55").returncode, 3)

    def test_merge_optimistic_updated_at_conflict_aborts_overwrite(self) -> None:
        self._prepare_mergeable_issue50()
        st = self.get_gh_state()
        st["drift_issue_after_view"] = "49"
        self.set_gh_state(st)
        r = self.run_hive("merge", "--parent", "49", "--issue", "50", "--pr", "54")
        self.assertEqual(r.returncode, 4)
        self.assertFalse(self._read_task("issue-50")["merge_checkpoint"]["parent_synced"])
        self.assertIn("- [ ] #54", self.get_gh_state()["issues"]["49"]["body"])

    # ------------------------------------------------------------------
    # 8. report 战后体检单与 --relay-task 干净接力包
    # ------------------------------------------------------------------
    def test_report_summary_and_relay_pack(self) -> None:
        self.assertEqual(self.init_charter().returncode, 0)
        self.assertEqual(
            self.run_hive(
                "task", "upsert", "--parent", "49", "--issue", "50", "--pr", "54",
                "--branch", "issue/50", "--worktree", str(self.wt50), "--stage", "rework",
                "--add-tabu", "禁改备份列", "--verify-cmd", "python3 -m unittest",
            ).returncode,
            0,
        )
        rp = self.write_report_json(
            "rep.json", lane="single", tier="light", round_num=1, head_sha=self.sha50,
            findings=[
                {"id": "F1", "severity": "high", "file": "app.py", "line": 1, "summary": "bad", "evidence_path": "x->y->z", "pre_existing": False, "introduced_by_rework": False},
                {"id": "P1", "severity": "medium", "file": "legacy.py", "line": 2, "summary": "old", "evidence_path": "", "pre_existing": True, "introduced_by_rework": False},
            ],
        )
        self.assertEqual(
            self.run_hive(
                "record-review", "--parent", "49", "--issue", "50", "--pr", "54",
                "--lane", "single", "--tier", "light", "--round", "1", "--head-sha", self.sha50, "--report-json", str(rp),
            ).returncode,
            0,
        )
        r_relay = self.run_hive("--json", "report", "--parent", "49", "--relay-task", "issue-50")
        self.assertEqual(r_relay.returncode, 0, r_relay.stderr)
        relay = json.loads(r_relay.stdout)
        self.assertEqual(relay["relay_count"], 1)
        pack = relay["relay_pack"]
        self.assertIn("app.py", pack["diff_stat"])
        self.assertEqual(pack["tabu"], ["禁改备份列"])
        self.assertEqual(pack["verify_commands"], ["python3 -m unittest"])
        self.assertEqual(len(pack["open_findings"]), 2)

        r_sum = self.run_hive("--json", "report", "--parent", "49")
        self.assertEqual(r_sum.returncode, 0, r_sum.stderr)
        summary = json.loads(r_sum.stdout)
        self.assertEqual(summary["total_blocking_high_intercepted"], 1)
        self.assertEqual(summary["total_pre_existing_intercepted"], 1)
        self.assertIn(str(self.wt50.resolve()), summary["residual_worktrees"])
        self.assertEqual(summary["tasks"][0]["relay_count"], 1)

    # ------------------------------------------------------------------
    # 9. 多进程并发 flock 排他锁测试
    # ------------------------------------------------------------------
    def test_concurrent_flock_task_upserts(self) -> None:
        self.assertEqual(self.init_charter().returncode, 0)
        procs = [
            subprocess.Popen(
                [
                    sys.executable, str(HIVE_SCRIPT), "--repo", str(self.repo),
                    "task", "upsert", "--parent", "49", "--issue", "50", "--add-tabu", f"tabu-{i}",
                ],
                env=self.base_env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            for i in range(8)
        ]
        for p in procs:
            _, err = p.communicate(timeout=20)
            self.assertEqual(p.returncode, 0, err)
        task = self._read_task("issue-50")
        self.assertEqual(set(task["tabu"]), {f"tabu-{i}" for i in range(8)})
        up_events = [ev for ev in self._read_events() if ev["event"] == "task_upsert"]
        self.assertEqual(len(up_events), 8)

    def test_concurrent_flock_charter_init(self) -> None:
        procs = [
            subprocess.Popen(
                [
                    sys.executable, str(HIVE_SCRIPT), "--repo", str(self.repo),
                    "charter", "init", "--parent", str(100 + i), "--repo", "acme/demo",
                    "--base-branches", "main", "--issues", "50", "--quote", "ok",
                ],
                env=self.base_env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            for i in range(4)
        ]
        rcs = []
        for p in procs:
            p.communicate(timeout=20)
            rcs.append(p.returncode)
        self.assertEqual(rcs.count(0), 1, f"rcs={rcs}")
        self.assertEqual(rcs.count(3), 3, f"rcs={rcs}")

    # ------------------------------------------------------------------
    # 10. Markdown 表格行分拣表回写与幂等性回归测试
    # ------------------------------------------------------------------
    def test_update_single_line_for_pr_markdown_table_and_checklist(self) -> None:
        spec = importlib.util.spec_from_file_location("hive_mod", HIVE_SCRIPT)
        self.assertIsNotNone(spec)
        assert spec is not None
        self.assertIsNotNone(spec.loader)
        assert spec.loader is not None
        hive_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hive_mod)
        fn = hive_mod._update_single_line_for_pr

        # 1) Markdown 表格行含待合状态词：就地替换状态单元格，严禁在尾 '|' 后追加
        parent_md = (
            "| PR # | 类 | 归属 | 态 | 源自 |\n"
            "|---|---|---|---|---|\n"
            "| `#255` | 子单 PR（测试/Eval） | `#250`（`W2-1`） | 审修中（真自举） | — |\n"
        )
        updated_parent = fn(parent_md, 255, "0c85027")
        self.assertIn(
            "| `#255` | 子单 PR（测试/Eval） | `#250`（`W2-1`） | 已合并（`0c85027`） | — |\n",
            updated_parent,
        )
        self.assertFalse(updated_parent.rstrip("\n").splitlines()[-1].endswith("）"))
        # 幂等二次调用零变化
        self.assertEqual(fn(updated_parent, 255, "0c85027"), updated_parent)

        # 2) F1 回归：前置说明列含 OPENAPI/REOPENED/进行中任务说明，不得误覆非状态列
        for desc in ("修复 OPENAPI 校验", "处理 REOPENED 工单", "进行中任务说明"):
            row = f"| `#255` | {desc} | `#250` | 待审 | — |\n"
            self.assertEqual(
                fn(row, 255, "0c85027"),
                f"| `#255` | {desc} | `#250` | 已合并（`0c85027`） | — |\n",
            )

        # 3) F2/F3 回归：备注/说明含「已合并 #200」或更长 SHA 子串仍须更新真实状态列
        remark_merged = "| `#255` | 基于已合并 #200 改造 | `#250` | 待审 | — |\n"
        self.assertEqual(
            fn(remark_merged, 255, "0c85027"),
            "| `#255` | 基于已合并 #200 改造 | `#250` | 已合并（`0c85027`） | — |\n",
        )
        remark_sha = "| `#255` | fix | `#250` | 待审 | ref 0c85027999 |\n"
        self.assertEqual(
            fn(remark_sha, 255, "0c85027"),
            "| `#255` | fix | `#250` | 已合并（`0c85027`） | ref 0c85027999 |\n",
        )

        # 4) 反引号包裹状态词与无状态词尾格追加
        bt_row = "| `#255` | 子单 | `#250` | `待审` | — |\n"
        self.assertEqual(
            fn(bt_row, 255, "0c85027"),
            "| `#255` | 子单 | `#250` | 已合并（`0c85027`） | — |\n",
        )
        no_status_md = "| `#256` | 白名单 `fix/*` | `#247` | 备注 |\n"
        updated_no_status = fn(no_status_md, 256, "abcdef1")
        self.assertEqual(
            updated_no_status,
            "| `#256` | 白名单 `fix/*` | `#247` | 备注（已合入 abcdef1） |\n",
        )
        self.assertEqual(fn(updated_no_status, 256, "abcdef1"), updated_no_status)

        # 5) F4/F5 回归：转义管道符、偶数反斜杠 \\|、空尾格无双空格及无 short_sha
        escaped_md = "| `#257` | foo\\|bar | 待审 |  |\n"
        self.assertEqual(fn(escaped_md, 257, ""), "| `#257` | foo\\|bar | 已合并 |  |\n")
        even_bs_md = "| `#259` | foo\\\\| 待审 | — |\n"
        self.assertEqual(fn(even_bs_md, 259, "0c85027"), "| `#259` | foo\\\\| 已合并（`0c85027`） | — |\n")
        empty_last_md = "| `#258` | foo | — |  |\n"
        self.assertEqual(fn(empty_last_md, 258, "1234567"), "| `#258` | foo | — | 已合入 1234567 |\n")

        # 6) F6 回归：非表格行含 '|' 与 checklist 含「基于已合并 #200」兼容
        quote_row = "> | #255 note |\n"
        self.assertEqual(fn(quote_row, 255, "0c85027"), "> | #255 note |（已合入 0c85027）\n")
        checklist_md = "- [ ] #54 子单 #50\n"
        updated_ck = fn(checklist_md, 54, "abcdef1")
        self.assertEqual(updated_ck, "- [x] #54 子单 #50（已合入 abcdef1）\n")
        self.assertEqual(fn(updated_ck, 54, "abcdef1"), updated_ck)
        checklist_ref_merged = "- [ ] #55 基于已合并 #200 改造\n"
        self.assertEqual(
            fn(checklist_ref_merged, 55, "abcdef1"),
            "- [x] #55 基于已合并 #200 改造（已合入 abcdef1）\n",
        )
        already_merged_ck = "- [x] #54 子单 #50（已合并）\n"
        self.assertEqual(fn(already_merged_ck, 54, "abcdef1"), already_merged_ck)


if __name__ == "__main__":
    unittest.main()
