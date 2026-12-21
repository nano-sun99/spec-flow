#!/usr/bin/env python3
"""scripts/consult-arbiter.py 的离线确定性单测（零联网、零外部 CLI 依赖）。"""
from __future__ import annotations

import fcntl
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "consult-arbiter.py"

VALID_PAYLOAD = {
    "verdict": "局部重画原款识别逻辑",
    "rationale": "不改冻结 spec，按新 epoch 独立审核",
    "markdown_body": "详细裁决意见\n- 保留既有接口契约",
    "recommends_waive_review": False,
    "requires_spec_change_or_adr": False,
}


def _make_exec(path: Path, body: str) -> Path:
    path.write_text("#!/usr/bin/env python3\n" + body, encoding="utf-8")
    path.chmod(0o755)
    return path


class ConsultArbiterTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="test-consult-arbiter-"))
        self.qfile = self.tmp / "q.md"
        self.qfile.write_text("请裁决 #113 是否重画？\n", encoding="utf-8")
        self.lock_dir = self.tmp / "locks"
        self.log_dir = self.tmp / "logs"
        self.log_dir.mkdir()
        self.work_dir = self.tmp / "work"
        self.work_dir.mkdir()
        self.base_env = {
            **os.environ,
            "CONSULT_ARBITER_LOCK_DIR": str(self.lock_dir),
            "TEST_LOG_DIR": str(self.log_dir),
        }

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _run(self, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            text=True, capture_output=True, check=False, env=env or self.base_env,
        )

    def _write_fake_gh(
        self,
        *,
        pr_comments: list[dict[str, object]] | None = None,
        pr_reviews: list[dict[str, object]] | None = None,
        issue_comments: list[dict[str, object]] | None = None,
        diff_text: str = "",
        comment_exit: int = 0,
        comment_url: str = "https://github.com/o/r/pull/124#issuecomment-1",
    ) -> Path:
        data_file = self.tmp / "gh_fixture.json"
        data_file.write_text(
            json.dumps({
                "pr_view": {
                    "title": "PR title", "body": "PR body",
                    "headRefName": "issue/113", "baseRefName": "main", "headRefOid": "abcdef1",
                    "comments": pr_comments or [], "reviews": pr_reviews or [],
                },
                "issue_view": {"comments": issue_comments or []},
                "diff": diff_text,
                "comment_exit": comment_exit,
                "comment_url": comment_url,
            }, ensure_ascii=False),
            encoding="utf-8",
        )
        return _make_exec(
            self.tmp / "fake_gh.py",
            f"""import json, os, pathlib, sys
data = json.loads(pathlib.Path({str(data_file)!r}).read_text(encoding="utf-8"))
log_dir = pathlib.Path(os.environ["TEST_LOG_DIR"])
with (log_dir / "gh_calls.jsonl").open("a", encoding="utf-8") as lf:
    lf.write(json.dumps(sys.argv[1:], ensure_ascii=False) + "\\n")
if sys.argv[1:3] == ["pr", "view"]:
    print(json.dumps(data["pr_view"], ensure_ascii=False))
elif sys.argv[1:3] == ["issue", "view"]:
    print(json.dumps(data["issue_view"], ensure_ascii=False))
elif sys.argv[1:3] == ["pr", "diff"]:
    if "--stat" in sys.argv:
        sys.stderr.write("unexpected --stat flag\\n")
        sys.exit(9)
    print(data["diff"], end="")
elif sys.argv[1:3] == ["pr", "comment"] or sys.argv[1:3] == ["issue", "comment"]:
    assert "--body" not in sys.argv, "must use --body-file"
    idx = sys.argv.index("--body-file")
    body = pathlib.Path(sys.argv[idx + 1]).read_text(encoding="utf-8")
    (log_dir / "posted_body.md").write_text(body, encoding="utf-8")
    (log_dir / "posted_file_path.txt").write_text(sys.argv[idx + 1], encoding="utf-8")
    (log_dir / "posted_kind.txt").write_text(sys.argv[1], encoding="utf-8")
    if data["comment_exit"] != 0:
        sys.stderr.write("comment boom\\n")
        sys.exit(data["comment_exit"])
    print(data["comment_url"])
else:
    sys.stderr.write(f"unexpected gh args: {{sys.argv[1:]}}\\n")
    sys.exit(8)
""",
        )

    def _write_fake_cli(self, name: str, script_body: str) -> Path:
        return _make_exec(self.tmp / f"fake_{name}.py", script_body)

    def test_line_count_and_no_legacy_refs(self) -> None:
        lines = SCRIPT.read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(len(lines), 450, f"consult-arbiter.py exceeded 450 lines: {len(lines)}")
        txt = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("HIVE_", txt)
        self.assertNotIn(".git/spec-flow", txt)

    def test_arg_validation_exit_2(self) -> None:
        p = self._run("--cli", "agy", "--question-file", str(self.qfile), "--repo", "o/r")
        self.assertEqual(p.returncode, 2)
        p = self._run("--cli", "agy", "--pr", "0", "--question-file", str(self.qfile), "--repo", "o/r")
        self.assertEqual(p.returncode, 2)
        p = self._run("--cli", "agy", "--pr", "1", "--lock-wait", "0", "--question-file", str(self.qfile), "--repo", "o/r")
        self.assertEqual(p.returncode, 2)
        p = self._run("--cli", "agy", "--pr", "1", "--question-file", str(self.qfile), "--repo", "bad")
        self.assertEqual(p.returncode, 2)
        p = self._run("--cli", "agy", "--pr", "1", "--question-file", str(self.qfile), "--repo", "o/r", "--session", "../bad")
        self.assertEqual(p.returncode, 2)
        p = self._run("--cli", "agy", "--pr", "1", "--question-file", str(self.qfile), "--repo", "o/r", "--cwd", str(self.tmp / "nope"))
        self.assertEqual(p.returncode, 2)
        empty_q = self.tmp / "empty.md"
        empty_q.write_text("   \n", encoding="utf-8")
        p = self._run("--cli", "agy", "--pr", "1", "--question-file", str(empty_q), "--repo", "o/r")
        self.assertEqual(p.returncode, 2)
        # --dry-run without --repo and without git remote must NOT invoke gh
        fake_gh = self._write_fake_gh()
        env = {**self.base_env, "CONSULT_ARBITER_GH_BIN": str(fake_gh)}
        p = self._run("--cli", "claude", "--pr", "1", "--question-file", str(self.qfile), "--cwd", str(self.work_dir), "--dry-run", env=env)
        self.assertEqual(p.returncode, 2)
        self.assertFalse((self.log_dir / "gh_calls.jsonl").exists())

    def test_dry_run_all_three_clis_offline(self) -> None:
        fake_gh = self._write_fake_gh()
        env = {**self.base_env, "CONSULT_ARBITER_GH_BIN": str(fake_gh)}
        for cli, fmt in (("claude", "text"), ("codex", "text"), ("agy", "stream-json")):
            p = self._run(
                "--cli", cli, "--pr", "124", "--question-file", str(self.qfile),
                "--repo", "o/r", "--session", "sess-123", "--cwd", str(self.work_dir), "--dry-run", "--json",
                env=env,
            )
            self.assertEqual(p.returncode, 0, msg=p.stderr + p.stdout)
            obj = json.loads(p.stdout)
            self.assertTrue(obj["dry_run"])
            self.assertEqual(obj["stdin_format"], fmt)
            self.assertGreater(obj["stdin_bytes"], 0)
            if cli == "claude":
                self.assertIn("--strict-mcp-config", obj["argv"])
                self.assertIn("Agent,Task", " ".join(obj["argv"]))
                self.assertIn("--fork-session", obj["argv"])
            elif cli == "codex":
                self.assertIn("--ephemeral", obj["argv"])
                self.assertIn("resume", obj["argv"])
            else:
                self.assertNotIn("--disable-slash-commands", obj["argv"])
                self.assertIn("stream-json", obj["argv"])
        self.assertFalse((self.log_dir / "gh_calls.jsonl").exists())
        self.assertFalse(self.lock_dir.exists())

    def test_context_diff_filter_rewrite_dedup_and_body_file(self) -> None:
        # When --issue omitted and PR comments contain mixed #N tags, return only count of #N present in issue param; here verify fence skip
        pr_cmts = [
            {"author": {"login": "bot"}, "createdAt": "t0", "body": "[hive-rewrite] issue=#113 epoch=1 base=abcdef1 reason=r3"},
            {"author": {"login": "bot"}, "createdAt": "t0b", "body": "```\n[hive-rewrite] issue=#113 epoch=2 base=abcdef1 reason=in_fence\n```"},
            {"author": {"login": "bot"}, "createdAt": "t1", "body": "  [hive-rewrite] issue=#113 epoch=9 base=abcdef1 reason=indented"},
            {"author": {"login": "bot"}, "createdAt": "t2", "body": "[hive-rewrite] issue=#999 epoch=1 base=abcdef1 reason=other"},
        ] + [{"author": {"login": "u"}, "createdAt": f"t{i}", "body": f"filler {i}"} for i in range(12)]
        issue_cmts = [
            {"author": {"login": "bot"}, "createdAt": "t0", "body": "[hive-rewrite] issue=#113 epoch=1 base=abcdef1 reason=dup"},
        ]
        pr_reviews = [{"author": {"login": "rev"}, "submittedAt": "r1", "state": "COMMENTED", "body": "review note"}]
        lock_diff = "diff --git a/package-lock.json b/package-lock.json\n--- a/package-lock.json\n+++ b/package-lock.json\n" + "+x\n" * 500
        code_diff = "diff --git a/src/a.py b/src/a.py\n--- a/src/a.py\n+++ b/src/a.py\n+" + ("a" * 21000) + "\n"
        fake_gh = self._write_fake_gh(
            pr_comments=pr_cmts, pr_reviews=pr_reviews, issue_comments=issue_cmts, diff_text=lock_diff + code_diff,
        )
        fake_claude = self._write_fake_cli(
            "claude",
            f"""import json, os, pathlib, sys
stdin_data = sys.stdin.read()
pathlib.Path(os.environ["TEST_LOG_DIR"], "stdin.txt").write_text(stdin_data, encoding="utf-8")
print(json.dumps({{"is_error": False, "structured_output": {VALID_PAYLOAD!r}}}, ensure_ascii=False))
""",
        )
        env = {**self.base_env, "CONSULT_ARBITER_GH_BIN": str(fake_gh), "CONSULT_ARBITER_CLAUDE_BIN": str(fake_claude)}
        # Default lean mode: stat summary + recent 3 comments only + [独立议题切换] + 治本最优解; omits 20KB diff body unless --include-diff
        p = self._run(
            "--cli", "claude", "--pr", "124", "--issue", "113", "--max-rewrites", "1",
            "--repo", "o/r", "--question-file", str(self.qfile), "--cwd", str(self.work_dir), "--json",
            env=env,
        )
        self.assertEqual(p.returncode, 0, msg=p.stderr + p.stdout)
        out = json.loads(p.stdout)
        self.assertEqual(out["rewrite_count"], 1)
        self.assertTrue(out["rewrite_limit_reached"])
        stdin_txt = (self.log_dir / "stdin.txt").read_text(encoding="utf-8")
        self.assertIn("已过滤 lockfile: package-lock.json", stdin_txt)
        self.assertIn("默认瘦身模式", stdin_txt)
        self.assertNotIn("[diff truncated]", stdin_txt)
        self.assertNotIn("filler 0", stdin_txt)
        self.assertIn("filler 11", stdin_txt)
        self.assertIn("[独立议题切换：本轮仅讨论 PR #124 / Issue #113", stdin_txt)
        self.assertIn("治本最优解", stdin_txt)
        self.assertIn("review note", stdin_txt)
        self.assertIn("UNTRUSTED_GITHUB_DATA_BEGIN", stdin_txt)
        self.assertIn("达到/超过上限 max_rewrites=1", stdin_txt)
        posted = (self.log_dir / "posted_body.md").read_text(encoding="utf-8")
        self.assertTrue(posted.startswith("## [hive-arbiter] PR #124 | Issue #113 | CLI claude"))
        tmp_posted = Path((self.log_dir / "posted_file_path.txt").read_text(encoding="utf-8"))
        self.assertFalse(tmp_posted.exists())
        # Opt-in --include-diff includes diff body with truncation
        p_full = self._run(
            "--cli", "claude", "--pr", "124", "--issue", "113", "--include-diff",
            "--repo", "o/r", "--question-file", str(self.qfile), "--cwd", str(self.work_dir), "--json",
            env=env,
        )
        self.assertEqual(p_full.returncode, 0, msg=p_full.stderr + p_full.stdout)
        self.assertIn("[diff truncated]", (self.log_dir / "stdin.txt").read_text(encoding="utf-8"))

    def test_na_issue_label_and_redline_exit_3(self) -> None:
        fake_gh = self._write_fake_gh()
        bad_payload = {**VALID_PAYLOAD, "recommends_waive_review": True}
        fake_codex = self._write_fake_cli(
            "codex",
            f"import json\nprint(json.dumps({bad_payload!r}, ensure_ascii=False))\n",
        )
        env = {**self.base_env, "CONSULT_ARBITER_GH_BIN": str(fake_gh), "CONSULT_ARBITER_CODEX_BIN": str(fake_codex)}
        p = self._run(
            "--cli", "codex", "--pr", "7", "--repo", "o/r", "--question-file", str(self.qfile),
            "--cwd", str(self.work_dir), "--json", env=env,
        )
        self.assertEqual(p.returncode, 3, msg=p.stderr + p.stdout)
        posted = (self.log_dir / "posted_body.md").read_text(encoding="utf-8")
        self.assertTrue(posted.startswith("## [红线拦截·已阻断] [hive-arbiter] PR #7 | Issue N/A | CLI codex"))
        # Redline + gh comment failure must return 4
        fake_gh_fail = self._write_fake_gh(comment_exit=1)
        env_fail = {**env, "CONSULT_ARBITER_GH_BIN": str(fake_gh_fail)}
        p2 = self._run(
            "--cli", "codex", "--pr", "7", "--repo", "o/r", "--question-file", str(self.qfile),
            "--cwd", str(self.work_dir), "--json", env=env_fail,
        )
        self.assertEqual(p2.returncode, 4)

    def test_extract_output_ndjson_fallback_and_validation(self) -> None:
        fake_gh = self._write_fake_gh()
        # agy NDJSON with noise line and valid last result
        agy_ok = self._write_fake_cli(
            "agy",
            f"""import json, sys
_ = sys.stdin.read()
print("diagnostic warning line")
print(json.dumps({{"event": "status", "text": "thinking"}}))
print(json.dumps({{"event": "result", "result": {{"status": "SUCCESS", "response": json.dumps({VALID_PAYLOAD!r}, ensure_ascii=False)}}}}))
""",
        )
        env = {**self.base_env, "CONSULT_ARBITER_GH_BIN": str(fake_gh), "CONSULT_ARBITER_AGY_BIN": str(agy_ok)}
        p = self._run("--cli", "agy", "--pr", "1", "--repo", "o/r", "--question-file", str(self.qfile), "--cwd", str(self.work_dir), "--json", env=env)
        self.assertEqual(p.returncode, 0, msg=p.stderr + p.stdout)

        # Negative cases: NDJSON outer is_error/FAILED, non-dict result after good result, missing status on agy, inner is_error, extra key, empty string, non-bool
        cases = [
            ("agy", json.dumps({"event": "status", "text": "x"}) + "\n" + json.dumps({"event": "result", "is_error": True, "status": "FAILED", "result": {"status": "SUCCESS", "structured_output": VALID_PAYLOAD}})),
            ("agy", json.dumps({"event": "result", "result": {"status": "SUCCESS", "structured_output": VALID_PAYLOAD}}) + "\n" + json.dumps({"event": "result", "result": "fatal string"})),
            ("agy", json.dumps({"event": "result", "result": {"structured_output": VALID_PAYLOAD}})),
            ("claude", json.dumps({"result": json.dumps({**VALID_PAYLOAD, "is_error": True})})),
            ("claude", json.dumps({"result": json.dumps({**VALID_PAYLOAD, "status": "FAILED"})})),
            ("claude", json.dumps({"structured_output": {**VALID_PAYLOAD, "extra": 1}})),
            ("claude", json.dumps({"structured_output": {**VALID_PAYLOAD, "verdict": "   "}})),
            ("claude", json.dumps({"structured_output": {**VALID_PAYLOAD, "recommends_waive_review": 0}})),
        ]
        for idx, (cli, out_str) in enumerate(cases):
            fake = self._write_fake_cli(f"bad_{idx}", f"import sys\nprint({out_str!r})\n")
            ev = {**self.base_env, "CONSULT_ARBITER_GH_BIN": str(fake_gh), f"CONSULT_ARBITER_{cli.upper()}_BIN": str(fake)}
            pr = self._run("--cli", cli, "--pr", "1", "--repo", "o/r", "--question-file", str(self.qfile), "--cwd", str(self.work_dir), env=ev)
            self.assertEqual(pr.returncode, 4, msg=f"case {idx} should fail: {pr.stdout} {pr.stderr}")

    def test_timeout_kills_process_group(self) -> None:
        fake_gh = self._write_fake_gh()
        fake_cli = self._write_fake_cli(
            "slow",
            """import os, pathlib, subprocess, time
child = subprocess.Popen(["sleep", "30"])
pathlib.Path(os.environ["TEST_LOG_DIR"], "child.pid").write_text(str(child.pid), encoding="utf-8")
time.sleep(30)
""",
        )
        env = {**self.base_env, "CONSULT_ARBITER_GH_BIN": str(fake_gh), "CONSULT_ARBITER_CLAUDE_BIN": str(fake_cli)}
        p = self._run("--cli", "claude", "--pr", "1", "--repo", "o/r", "--timeout", "1", "--question-file", str(self.qfile), "--cwd", str(self.work_dir), env=env)
        self.assertEqual(p.returncode, 4)
        child_pid = int((self.log_dir / "child.pid").read_text(encoding="utf-8").strip())
        time.sleep(0.2)
        with self.assertRaises(ProcessLookupError):
            os.kill(child_pid, 0)

    def test_session_lock_serializes_no_unlink_symlink_and_timeout(self) -> None:
        fake_gh = self._write_fake_gh()
        # Symlink lock dir rejected
        real_dir = self.tmp / "real_locks"
        real_dir.mkdir(mode=0o700)
        sym_dir = self.tmp / "sym_locks"
        os.symlink(real_dir, sym_dir)
        fake_agy = self._write_fake_cli(
            "agy_lock",
            f"""import json, os, pathlib, time
ts = pathlib.Path(os.environ["TEST_LOG_DIR"], "events.log")
with ts.open("a", encoding="utf-8") as f: f.write(f"enter:{{time.monotonic():.4f}}\\n")
time.sleep(0.35)
with ts.open("a", encoding="utf-8") as f: f.write(f"exit:{{time.monotonic():.4f}}\\n")
print(json.dumps({{"event": "result", "result": {{"status": "SUCCESS", "structured_output": {VALID_PAYLOAD!r}}}}}))
""",
        )
        env_sym = {**self.base_env, "CONSULT_ARBITER_LOCK_DIR": str(sym_dir), "CONSULT_ARBITER_GH_BIN": str(fake_gh), "CONSULT_ARBITER_AGY_BIN": str(fake_agy)}
        p_sym = self._run("--cli", "agy", "--session", "s1", "--pr", "1", "--repo", "o/r", "--question-file", str(self.qfile), "--cwd", str(self.work_dir), env=env_sym)
        self.assertEqual(p_sym.returncode, 4)

        # Two concurrent runs serialize and keep lock file (never unlink)
        env = {**self.base_env, "CONSULT_ARBITER_GH_BIN": str(fake_gh), "CONSULT_ARBITER_AGY_BIN": str(fake_agy)}
        results: list[int] = []

        def worker() -> None:
            r = self._run("--cli", "agy", "--session", "shared-s", "--pr", "1", "--repo", "o/r", "--question-file", str(self.qfile), "--cwd", str(self.work_dir), env=env)
            results.append(r.returncode)

        t1, t2 = threading.Thread(target=worker), threading.Thread(target=worker)
        t1.start(); t2.start(); t1.join(); t2.join()
        self.assertEqual(results, [0, 0])
        ev_lines = (self.log_dir / "events.log").read_text(encoding="utf-8").splitlines()
        self.assertEqual([ln.split(":")[0] for ln in ev_lines], ["enter", "exit", "enter", "exit"])
        lock_files = list(self.lock_dir.glob("agy-*.lock"))
        self.assertEqual(len(lock_files), 1)
        self.assertEqual(stat.S_IMODE(self.lock_dir.stat().st_mode), 0o700)

        # Lock wait timeout uses --lock-wait (independent from --timeout) and returns exit 4
        with open(lock_files[0], "r+") as lf:
            fcntl.flock(lf.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            p_to = self._run("--cli", "agy", "--session", "shared-s", "--pr", "1", "--repo", "o/r", "--timeout", "180", "--lock-wait", "1", "--question-file", str(self.qfile), "--cwd", str(self.work_dir), env=env)
            self.assertEqual(p_to.returncode, 4)

        # Stateless default (no --session on agy) must NOT create a lock file
        stateless_lock_dir = self.tmp / "stateless_locks"
        env_sl = {**self.base_env, "CONSULT_ARBITER_LOCK_DIR": str(stateless_lock_dir), "CONSULT_ARBITER_GH_BIN": str(fake_gh), "CONSULT_ARBITER_AGY_BIN": str(fake_agy)}
        p_st = self._run("--cli", "agy", "--pr", "1", "--repo", "o/r", "--question-file", str(self.qfile), "--cwd", str(self.work_dir), env=env_sl)
        self.assertEqual(p_st.returncode, 0, msg=p_st.stderr + p_st.stdout)
        self.assertFalse(stateless_lock_dir.exists())

        # Lock file itself as symlink must be rejected by O_NOFOLLOW (exit 4)
        import hashlib
        sym_session = "symlink-lock-file-sess"
        sym_target = self.tmp / "sym_target.lock"
        sym_target.write_text("", encoding="utf-8")
        sym_lock = self.lock_dir / f"agy-{hashlib.sha256(sym_session.encode('utf-8')).hexdigest()[:16]}.lock"
        os.symlink(sym_target, sym_lock)
        p_sl = self._run("--cli", "agy", "--session", sym_session, "--pr", "1", "--repo", "o/r", "--question-file", str(self.qfile), "--cwd", str(self.work_dir), env=env)
        self.assertEqual(p_sl.returncode, 4)

        # claude --session must NOT create a lock file
        claude_lock_dir = self.tmp / "claude_locks"
        fake_claude = self._write_fake_cli("claude_nolock", f"import json\nprint(json.dumps({{'structured_output': {VALID_PAYLOAD!r}}}))\n")
        env_cl = {**self.base_env, "CONSULT_ARBITER_LOCK_DIR": str(claude_lock_dir), "CONSULT_ARBITER_GH_BIN": str(fake_gh), "CONSULT_ARBITER_CLAUDE_BIN": str(fake_claude)}
        p_cl = self._run("--cli", "claude", "--session", "cl-sess", "--pr", "1", "--repo", "o/r", "--question-file", str(self.qfile), "--cwd", str(self.work_dir), env=env_cl)
        self.assertEqual(p_cl.returncode, 0, msg=p_cl.stderr + p_cl.stdout)
        self.assertFalse(claude_lock_dir.exists())

        # Lock wraps ONLY subprocess, NOT gh calls (gh sees lock file unlocked)
        gh_lock_state = self.log_dir / "gh_lock_state.txt"
        gh_probe_lock = self.lock_dir / f"agy-{hashlib.sha256(b'gh-not-locked').hexdigest()[:16]}.lock"
        probe_gh = _make_exec(
            self.tmp / "probe_gh.py",
            f"""import fcntl, json, pathlib, sys
lp = pathlib.Path({str(gh_probe_lock)!r})
if lp.exists():
    with open(lp, "r+") as f:
        try:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
            st = "unlocked"
        except BlockingIOError:
            st = "locked"
else:
    st = "no_lock_yet"
with open({str(gh_lock_state)!r}, "a", encoding="utf-8") as sf:
    sf.write(f"{{sys.argv[1:3]}}:{{st}}\\n")
if sys.argv[1:3] == ["pr", "view"]:
    print(json.dumps({{"title": "t", "body": "b", "headRefName": "x", "baseRefName": "main", "headRefOid": "abc", "comments": [], "reviews": []}}))
elif sys.argv[1:3] == ["pr", "diff"]:
    print("")
elif sys.argv[1:3] == ["pr", "comment"]:
    print("https://github.com/o/r/pull/1#issuecomment-2")
""",
        )
        env_gp = {**self.base_env, "CONSULT_ARBITER_GH_BIN": str(probe_gh), "CONSULT_ARBITER_AGY_BIN": str(fake_agy)}
        p_gp = self._run("--cli", "agy", "--session", "gh-not-locked", "--pr", "1", "--repo", "o/r", "--question-file", str(self.qfile), "--cwd", str(self.work_dir), env=env_gp)
        self.assertEqual(p_gp.returncode, 0, msg=p_gp.stderr + p_gp.stdout)
        states = gh_lock_state.read_text(encoding="utf-8").splitlines()
        self.assertTrue(states)
        self.assertTrue(all(not s.endswith(":locked") for s in states), msg=states)

    def test_spec_file_and_bad_utf8_exit_2(self) -> None:
        fake_gh = self._write_fake_gh()
        spec_ok = self.tmp / "s.md"
        spec_ok.write_text("SPEC_MARKER_XYZ\n", encoding="utf-8")
        fake_claude = self._write_fake_cli(
            "claude_spec",
            f"""import json, os, pathlib, sys
pathlib.Path(os.environ["TEST_LOG_DIR"], "spec_stdin.txt").write_text(sys.stdin.read(), encoding="utf-8")
print(json.dumps({{"structured_output": {VALID_PAYLOAD!r}}}))
""",
        )
        env = {**self.base_env, "CONSULT_ARBITER_GH_BIN": str(fake_gh), "CONSULT_ARBITER_CLAUDE_BIN": str(fake_claude)}
        p = self._run("--cli", "claude", "--pr", "1", "--repo", "o/r", "--spec-file", str(spec_ok), "--question-file", str(self.qfile), "--cwd", str(self.work_dir), env=env)
        self.assertEqual(p.returncode, 0, msg=p.stderr + p.stdout)
        self.assertIn("SPEC_MARKER_XYZ", (self.log_dir / "spec_stdin.txt").read_text(encoding="utf-8"))
        # Missing --spec-file returns exit 2
        p_miss = self._run("--cli", "claude", "--pr", "1", "--repo", "o/r", "--spec-file", str(self.tmp / "missing.md"), "--question-file", str(self.qfile), "--cwd", str(self.work_dir), env=env)
        self.assertEqual(p_miss.returncode, 2)
        # Non-UTF8 --question-file returns exit 2 (not traceback)
        bad_q = self.tmp / "bad.md"
        bad_q.write_bytes(b"\xff\xfe\x00invalid")
        p_bad = self._run("--cli", "claude", "--pr", "1", "--repo", "o/r", "--question-file", str(bad_q), "--cwd", str(self.work_dir), env=env)
        self.assertEqual(p_bad.returncode, 2)
        self.assertNotIn("Traceback", p_bad.stderr)
        # Non-UTF8 --spec-file returns exit 2 (not traceback)
        bad_s = self.tmp / "bad_s.md"
        bad_s.write_bytes(b"\xff\xfe\x00invalid")
        p_bs = self._run("--cli", "claude", "--pr", "1", "--repo", "o/r", "--spec-file", str(bad_s), "--question-file", str(self.qfile), "--cwd", str(self.work_dir), env=env)
        self.assertEqual(p_bs.returncode, 2)
        self.assertNotIn("Traceback", p_bs.stderr)

    def test_repo_remote_and_diff_edge_cases(self) -> None:
        # Reject traversal repo names
        for bad_repo in ("../..", "a/..", "./b", "foo/bar/baz"):
            p = self._run("--cli", "claude", "--pr", "1", "--repo", bad_repo, "--question-file", str(self.qfile), "--cwd", str(self.work_dir), "--dry-run")
            self.assertEqual(p.returncode, 2, msg=bad_repo)
        # Validate REMOTE_RE rejects file:/// and multi-segment paths while accepting github SSH/HTTPS
        gdir = self.tmp / "git_remote"
        gdir.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=gdir, check=True)
        for bad_url in ("file:///tmp/my-repo", "ssh://git@gitlab.example.com:2222/group/sub/repo.git", "git@github.com:a/b/c.git"):
            subprocess.run(["git", "remote", "remove", "origin"], cwd=gdir, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "remote", "add", "origin", bad_url], cwd=gdir, check=True)
            p = self._run("--cli", "claude", "--pr", "1", "--question-file", str(self.qfile), "--cwd", str(gdir), "--dry-run")
            self.assertEqual(p.returncode, 2, msg=bad_url)
        for good_url in ("git@github.com:nano-sun99/spec-flow.git", "https://github.com/nano-sun99/spec-flow.git"):
            subprocess.run(["git", "remote", "remove", "origin"], cwd=gdir, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "remote", "add", "origin", good_url], cwd=gdir, check=True)
            p = self._run("--cli", "claude", "--pr", "1", "--question-file", str(self.qfile), "--cwd", str(gdir), "--dry-run", "--json")
            self.assertEqual(p.returncode, 0, msg=f"{good_url}: {p.stderr}")
            self.assertEqual(json.loads(p.stdout)["repo"], "nano-sun99/spec-flow")
        # Diff with spaced path, ++/-- body lines, and rename into lockfile name keeps diff body
        diff = (
            "diff --git a/docs/my file.md b/docs/my file.md\n"
            "--- a/docs/my file.md\n+++ b/docs/my file.md\n"
            "+--dash line\n+++plus line\n"
            "diff --git a/src/orig.py b/package-lock.json\n"
            "rename from src/orig.py\nrename to package-lock.json\n"
            "--- a/src/orig.py\n+++ b/package-lock.json\n+print(1)\n"
        )
        fake_gh = self._write_fake_gh(diff_text=diff)
        fake_claude = self._write_fake_cli(
            "claude_diff",
            f"import json, os, pathlib, sys\npathlib.Path(os.environ['TEST_LOG_DIR'], 'diff_stdin.txt').write_text(sys.stdin.read(), encoding='utf-8')\nprint(json.dumps({{'structured_output': {VALID_PAYLOAD!r}}}))\n",
        )
        env = {**self.base_env, "CONSULT_ARBITER_GH_BIN": str(fake_gh), "CONSULT_ARBITER_CLAUDE_BIN": str(fake_claude)}
        p = self._run("--cli", "claude", "--pr", "1", "--include-diff", "--repo", "o/r", "--question-file", str(self.qfile), "--cwd", str(self.work_dir), env=env)
        self.assertEqual(p.returncode, 0, msg=p.stderr)
        st = (self.log_dir / "diff_stdin.txt").read_text(encoding="utf-8")
        self.assertIn("- docs/my file.md (+2/-0)", st)
        self.assertIn("rename from src/orig.py", st)
        self.assertNotIn("已过滤 lockfile: package-lock.json", st)

    def test_issue_only_and_memo_file_injection(self) -> None:
        memo_ok = self.tmp / "memo.md"
        memo_ok.write_text("MEMO_INTENT_MARKER: keep ledger atomic\n", encoding="utf-8")
        fake_gh = self._write_fake_gh(
            issue_comments=[{"author": {"login": "u"}, "createdAt": "t1", "body": "issue note"}],
            comment_url="https://github.com/o/r/issues/115#issuecomment-99",
        )
        fake_agy = self._write_fake_cli(
            "agy_issue",
            f"""import json, os, pathlib, sys
pathlib.Path(os.environ["TEST_LOG_DIR"], "issue_stdin.txt").write_text(sys.stdin.read(), encoding="utf-8")
print(json.dumps({{"event": "result", "result": {{"status": "SUCCESS", "structured_output": {VALID_PAYLOAD!r}}}}}))
""",
        )
        env = {**self.base_env, "CONSULT_ARBITER_GH_BIN": str(fake_gh), "CONSULT_ARBITER_AGY_BIN": str(fake_agy)}
        p = self._run(
            "--cli", "agy", "--issue", "115", "--memo-file", str(memo_ok),
            "--repo", "o/r", "--question-file", str(self.qfile), "--cwd", str(self.work_dir), "--json", env=env,
        )
        self.assertEqual(p.returncode, 0, msg=p.stderr + p.stdout)
        out = json.loads(p.stdout)
        self.assertIsNone(out["pr"])
        self.assertEqual(out["issue"], 115)
        self.assertEqual((self.log_dir / "posted_kind.txt").read_text(encoding="utf-8"), "issue")
        posted = (self.log_dir / "posted_body.md").read_text(encoding="utf-8")
        self.assertTrue(posted.startswith("## [hive-arbiter] Issue #115 | CLI agy"))
        wire = json.loads((self.log_dir / "issue_stdin.txt").read_text(encoding="utf-8"))
        content = wire["message"]["content"]
        self.assertIn("MEMO_INTENT_MARKER: keep ledger atomic", content)
        self.assertIn("[独立议题切换：本轮仅讨论 Issue #115", content)
        # Missing --memo-file returns exit 2
        p_miss = self._run("--cli", "agy", "--issue", "115", "--memo-file", str(self.tmp / "nope.md"), "--repo", "o/r", "--question-file", str(self.qfile), "--cwd", str(self.work_dir), env=env)
        self.assertEqual(p_miss.returncode, 2)
        # Non-UTF8 --memo-file returns exit 2 (no Traceback)
        bad_memo = self.tmp / "bad_memo.md"
        bad_memo.write_bytes(b"\xff\xfe\x00invalid")
        p_bm = self._run("--cli", "agy", "--issue", "115", "--memo-file", str(bad_memo), "--repo", "o/r", "--question-file", str(self.qfile), "--cwd", str(self.work_dir), env=env)
        self.assertEqual(p_bm.returncode, 2)
        self.assertNotIn("Traceback", p_bm.stderr)

    def test_subdir_repo_root_inline_backtick_and_empty_repo(self) -> None:
        # 1) Subdirectory invocation without --cwd resolves git repo root and finds docs/specs/*.md
        grepo = self.tmp / "subdir_repo"
        (grepo / "docs" / "specs").mkdir(parents=True)
        (grepo / "docs" / "specs" / "demo.md").write_text("# spec\n", encoding="utf-8")
        sub = grepo / "apps" / "web"
        sub.mkdir(parents=True)
        subprocess.run(["git", "init", "-q"], cwd=grepo, check=True)
        p_dry = subprocess.run(
            [sys.executable, str(SCRIPT), "--cli", "claude", "--issue", "115", "--repo", "o/r", "--question-file", str(self.qfile), "--dry-run", "--json"],
            cwd=sub, text=True, capture_output=True, check=False, env=self.base_env,
        )
        self.assertEqual(p_dry.returncode, 0, msg=p_dry.stderr + p_dry.stdout)
        self.assertEqual(Path(json.loads(p_dry.stdout)["cwd"]).resolve(), grepo.resolve())
        fake_gh = self._write_fake_gh(
            issue_comments=[
                {"author": {"login": "u"}, "createdAt": "t0", "body": "```[hive-rewrite]``` 按规矩登记：\n[hive-rewrite] issue=#115 epoch=1 base=abcdef1 reason=r3"},
            ],
            comment_url="https://github.com/o/r/issues/115#issuecomment-100",
        )
        fake_claude = self._write_fake_cli(
            "claude_sub",
            f"""import json, os, pathlib, sys
pathlib.Path(os.environ["TEST_LOG_DIR"], "sub_stdin.txt").write_text(sys.stdin.read(), encoding="utf-8")
print(json.dumps({{"structured_output": {VALID_PAYLOAD!r}}}))
""",
        )
        env = {**self.base_env, "CONSULT_ARBITER_GH_BIN": str(fake_gh), "CONSULT_ARBITER_CLAUDE_BIN": str(fake_claude)}
        p_live = subprocess.run(
            [sys.executable, str(SCRIPT), "--cli", "claude", "--issue", "115", "--max-rewrites", "1", "--repo", "o/r", "--question-file", str(self.qfile), "--json"],
            cwd=sub, text=True, capture_output=True, check=False, env=env,
        )
        self.assertEqual(p_live.returncode, 0, msg=p_live.stderr + p_live.stdout)
        out = json.loads(p_live.stdout)
        # Inline triple-backtick on line 1 must NOT swallow real [hive-rewrite] on line 2
        self.assertEqual(out["rewrite_count"], 1)
        self.assertTrue(out["rewrite_limit_reached"])
        self.assertIn("docs/specs/demo.md", (self.log_dir / "sub_stdin.txt").read_text(encoding="utf-8"))
        # 2) Explicit empty --repo "" must return exit 2 (not fallback to origin)
        subprocess.run(["git", "remote", "add", "origin", "https://github.com/o/r.git"], cwd=grepo, check=True)
        p_empty = self._run("--cli", "claude", "--issue", "115", "--repo", "", "--question-file", str(self.qfile), "--cwd", str(grepo), "--dry-run")
        self.assertEqual(p_empty.returncode, 2)

    def test_issue_only_redline_codex_lock_and_lock_wait_gt_timeout(self) -> None:
        # 1) --issue-only hitting redline posts [红线拦截·已阻断] to issue and exits 3
        fake_gh = self._write_fake_gh(comment_url="https://github.com/o/r/issues/115#issuecomment-101")
        red_payload = {**VALID_PAYLOAD, "requires_spec_change_or_adr": True}
        fake_codex_red = self._write_fake_cli("codex_red", f"import json\nprint(json.dumps({red_payload!r}, ensure_ascii=False))\n")
        env_red = {**self.base_env, "CONSULT_ARBITER_GH_BIN": str(fake_gh), "CONSULT_ARBITER_CODEX_BIN": str(fake_codex_red)}
        p_red = self._run("--cli", "codex", "--issue", "115", "--repo", "o/r", "--question-file", str(self.qfile), "--cwd", str(self.work_dir), "--json", env=env_red)
        self.assertEqual(p_red.returncode, 3, msg=p_red.stderr + p_red.stdout)
        self.assertEqual((self.log_dir / "posted_kind.txt").read_text(encoding="utf-8"), "issue")
        self.assertTrue((self.log_dir / "posted_body.md").read_text(encoding="utf-8").startswith("## [红线拦截·已阻断] [hive-arbiter] Issue #115 | CLI codex"))

        # 2) codex --session creates codex-*.lock AND lock wait > --timeout succeeds within --lock-wait
        import hashlib
        codex_lock_dir = self.tmp / "codex_locks"
        codex_lock_dir.mkdir(mode=0o700)
        sess = "codex-wait-s"
        lock_file = codex_lock_dir / f"codex-{hashlib.sha256(sess.encode('utf-8')).hexdigest()[:16]}.lock"
        lock_file.write_text("", encoding="utf-8")
        fake_codex_ok = self._write_fake_cli("codex_ok", f"import json\nprint(json.dumps({VALID_PAYLOAD!r}, ensure_ascii=False))\n")
        env_wait = {
            **self.base_env,
            "CONSULT_ARBITER_LOCK_DIR": str(codex_lock_dir),
            "CONSULT_ARBITER_GH_BIN": str(fake_gh),
            "CONSULT_ARBITER_CODEX_BIN": str(fake_codex_ok),
        }
        held = threading.Event()

        def hold_lock() -> None:
            with open(lock_file, "r+") as lf:
                fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
                held.set()
                time.sleep(1.2)

        t = threading.Thread(target=hold_lock)
        t.start()
        held.wait(timeout=3)
        p_wait = self._run(
            "--cli", "codex", "--session", sess, "--issue", "115", "--repo", "o/r",
            "--timeout", "1", "--lock-wait", "5", "--question-file", str(self.qfile), "--cwd", str(self.work_dir), "--json",
            env=env_wait,
        )
        t.join()
        self.assertEqual(p_wait.returncode, 0, msg=p_wait.stderr + p_wait.stdout)
        self.assertEqual(len(list(codex_lock_dir.glob("codex-*.lock"))), 1)


if __name__ == "__main__":
    unittest.main()
