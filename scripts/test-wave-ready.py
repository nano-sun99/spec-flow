#!/usr/bin/env python3
"""scripts/wave-ready.py 的离线确定性单测（零联网、零外部 CLI 依赖）。"""
from __future__ import annotations

import json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "wave-ready.py"
DEFAULT_REPO = "o/r"


def _make_exec(path: Path, body: str) -> Path:
    path.write_text("#!/usr/bin/env python3\n" + body, encoding="utf-8")
    path.chmod(0o755)
    return path


def _cmt(body: str, ts: str = "") -> dict[str, str]:
    return {"body": body, "createdAt": ts}


def _node(
    num: int,
    *,
    title: str | None = None,
    state: str = "OPEN",
    reason: str | None = None,
    repo: str = DEFAULT_REPO,
    comments: list[dict[str, str]] | None = None,
    comments_has_prev: bool = False,
    comments_start: str | None = None,
    blocked_by: list[dict[str, Any]] | None = None,
    bb_has_next: bool = False,
) -> dict[str, Any]:
    return {
        "number": num,
        "title": f"Task #{num}" if title is None else title,
        "state": state,
        "stateReason": reason,
        "repository": {"nameWithOwner": repo},
        "comments": {
            "pageInfo": {"hasPreviousPage": comments_has_prev, "startCursor": comments_start},
            "nodes": comments or [],
        },
        "blockedBy": {
            "pageInfo": {"hasNextPage": bb_has_next},
            "nodes": blocked_by or [],
        },
    }


def _dep(num: int, *, state: str = "OPEN", reason: str | None = None, repo: str = DEFAULT_REPO) -> dict[str, Any]:
    return {"number": num, "state": state, "stateReason": reason, "repository": {"nameWithOwner": repo}}


FAKE_GH_BODY = r"""
import json, pathlib, re, sys
cfg = json.loads(pathlib.Path(sys.argv[0]).with_name("fixture.json").read_text(encoding="utf-8"))
log_path = pathlib.Path(sys.argv[0]).with_name("gh_log.jsonl")
args = sys.argv[1:]
if args[:2] == ["pr", "list"]:
    st = args[args.index("--state") + 1] if "--state" in args else "open"
    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"kind": "pr_list", "state": st}) + "\n")
    print(json.dumps(cfg["open_prs"] if st == "open" else cfg["merged_prs"], ensure_ascii=False))
    sys.exit(0)
if args[:2] == ["repo", "view"]:
    print(json.dumps({"nameWithOwner": cfg.get("repo_view", "o/r")}))
    sys.exit(0)
if args[:2] != ["api", "graphql"]:
    sys.stderr.write(f"unexpected gh: {args}\n")
    sys.exit(9)
if "--header" in args or "-H" in args:
    sys.stderr.write("unexpected extra header\n")
    sys.exit(8)
req = json.loads(sys.stdin.read())
q, v = req.get("query", ""), req.get("variables", {})
with log_path.open("a", encoding="utf-8") as f:
    f.write(json.dumps({"kind": "graphql", "query": q, "variables": v}, ensure_ascii=False) + "\n")
if cfg.get("graphql_error"):
    print(json.dumps({"errors": [{"message": cfg["graphql_error"]}]}))
    sys.exit(0)
if "subIssues(" in q:
    if cfg.get("parent_null"):
        print(json.dumps({"data": {"repository": {"issue": None}}}))
        sys.exit(0)
    cursor = v.get("cursor")
    pages = cfg["sub_pages"]
    page = pages.get("__first__" if cursor is None else cursor)
    if page is None:
        print(json.dumps({"errors": [{"message": f"unknown cursor {cursor}"}]}))
        sys.exit(0)
    print(json.dumps({"data": {"repository": {"issue": {"number": v["parent"], "subIssues": page}}}}, ensure_ascii=False))
elif "comments(last:50,before:" in q:
    key = f"{v['number']}:{v['before']}"
    page = cfg["comment_pages"].get(key)
    if page is None:
        print(json.dumps({"errors": [{"message": f"missing comment page {key}"}]}))
        sys.exit(0)
    print(json.dumps({"data": {"repository": {"issue": {"comments": page}}}}, ensure_ascii=False))
elif "addBlockedBy(" in q:
    fail_on = cfg.get("fail_add_blocked_by")
    if fail_on and v.get("blockerId") == fail_on:
        msg = cfg.get("fail_add_blocked_by_msg", "mutation failed")
        print(json.dumps({"errors": [{"message": msg}]}))
        sys.exit(0)
    print(json.dumps({"data": {"addBlockedBy": {"issue": {"number": 1}, "blockingIssue": {"number": 2}}}}))
elif "addSubIssue(" in q:
    if cfg.get("fail_add_sub_issue"):
        print(json.dumps({"errors": [{"message": cfg["fail_add_sub_issue"]}]}))
        sys.exit(0)
    print(json.dumps({"data": {"addSubIssue": {"issue": {"number": 1}, "subIssue": {"number": 2}}}}))
elif "parent:issue(" in q and "child:issue(" in q:
    print(json.dumps({"data": {"repository": cfg["link_precheck"]}}, ensure_ascii=False))
elif "comments(last:50)" in q:
    repo_out = {}
    for m in re.finditer(r"(i\d+):issue\(number:(\d+)\)", q):
        alias, num = m.group(1), m.group(2)
        repo_out[alias] = cfg["ext_issues"].get(num)
    print(json.dumps({"data": {"repository": repo_out}}, ensure_ascii=False))
elif "issueOrPullRequest(" in q:
    if cfg.get("other_graphql_raw"):
        raw = cfg["other_graphql_raw"]
        print(json.dumps(raw["body"], ensure_ascii=False))
        if raw.get("stderr"):
            sys.stderr.write(raw["stderr"])
        sys.exit(raw.get("exit", 0))
    repo_out, errs = {}, []
    other_map = cfg.get("other_issues", {})
    for m in re.finditer(r"(i\d+):issueOrPullRequest\(number:(\d+)\)", q):
        alias, num = m.group(1), m.group(2)
        if num in other_map:
            entry = other_map[num]
            if entry == "NOT_FOUND":
                repo_out[alias] = None
                errs.append({"type": "NOT_FOUND", "path": ["repository", alias], "message": f"Could not resolve to an issue or pull request with the number of {num}."})
            elif entry == "PR":
                repo_out[alias] = {}
            else:
                repo_out[alias] = entry
        else:
            repo_out[alias] = {"number": int(num), "state": "OPEN"}
    payload = {"data": {"repository": repo_out}}
    if errs:
        payload["errors"] = errs
        print(json.dumps(payload, ensure_ascii=False))
        sys.stderr.write("gh: Could not resolve to an issue or pull request\n")
        sys.exit(1)
    print(json.dumps(payload, ensure_ascii=False))
else:
    sys.stderr.write(f"unhandled graphql: {q}\n")
    sys.exit(9)
"""

FAKE_GIT_BODY = r"""
import json, os, pathlib, sys
cfg = json.loads(pathlib.Path(sys.argv[0]).with_name("fixture.json").read_text(encoding="utf-8"))
args = sys.argv[1:]
if args[:2] == ["worktree", "list"]:
    if cfg.get("require_c_locale"):
        if os.environ.get("LC_ALL") != "C" or "LANGUAGE" in os.environ:
            sys.stderr.write("致命错误：不是 git 仓库（或者任何父目录）：.git\n")
            sys.exit(128)
    if cfg.get("non_git"):
        sys.stderr.write("fatal: not a git repository (or any of the parent directories): .git\n")
        sys.exit(128)
    for b in cfg["wt_branches"]:
        print(f"worktree /tmp/wt-{b.replace('/', '-')}")
        print(f"branch refs/heads/{b}\n")
elif args[:3] == ["remote", "get-url", "origin"]:
    if cfg.get("non_git"):
        sys.exit(128)
    print(f"https://github.com/{cfg.get('remote_repo', 'o/r')}.git")
else:
    sys.exit(2)
"""


class WaveReadyTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="test-wave-ready-"))
        self.work_dir = self.tmp / "repo"
        self.work_dir.mkdir()
        self.log_file = self.tmp / "gh_log.jsonl"

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _make_fakes(
        self,
        *,
        sub_nodes: list[dict[str, Any]] | None = None,
        sub_pages: dict[str, dict[str, Any]] | None = None,
        comment_pages: dict[str, dict[str, Any]] | None = None,
        ext_issues: dict[int, Any] | None = None,
        other_issues: dict[int, Any] | None = None,
        other_graphql_raw: dict[str, Any] | None = None,
        open_prs: Any = None,
        merged_prs: Any = None,
        wt_branches: list[str] | None = None,
        parent_null: bool = False,
        graphql_error: str | None = None,
        link_precheck: dict[str, Any] | None = None,
        fail_add_blocked_by: str | None = None,
        fail_add_blocked_by_msg: str = "mutation failed",
        fail_add_sub_issue: str | None = None,
        non_git: bool = False,
        require_c_locale: bool = False,
        remote_repo: str = DEFAULT_REPO,
        use_real_git: bool = False,
        extra_env: dict[str, str] | None = None,
    ) -> dict[str, str]:
        if sub_pages is None:
            sub_pages = {"__first__": {"pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": sub_nodes or []}}
        self.log_file.unlink(missing_ok=True)
        (self.tmp / "fixture.json").write_text(
            json.dumps({
                "sub_pages": sub_pages,
                "comment_pages": comment_pages or {},
                "ext_issues": {str(k): v for k, v in (ext_issues or {}).items()},
                "other_issues": {str(k): v for k, v in (other_issues or {}).items()},
                "other_graphql_raw": other_graphql_raw,
                "open_prs": [] if open_prs is None else open_prs,
                "merged_prs": [] if merged_prs is None else merged_prs,
                "wt_branches": wt_branches or [],
                "parent_null": parent_null,
                "graphql_error": graphql_error,
                "link_precheck": link_precheck or {},
                "fail_add_blocked_by": fail_add_blocked_by,
                "fail_add_blocked_by_msg": fail_add_blocked_by_msg,
                "fail_add_sub_issue": fail_add_sub_issue,
                "non_git": non_git,
                "require_c_locale": require_c_locale,
                "remote_repo": remote_repo,
            }, ensure_ascii=False),
            encoding="utf-8",
        )
        fake_gh = _make_exec(self.tmp / "fake_gh.py", FAKE_GH_BODY)
        env = {**os.environ, "WAVE_READY_GH_BIN": str(fake_gh)}
        if extra_env:
            env.update(extra_env)
        if use_real_git:
            env.pop("WAVE_READY_GIT_BIN", None)
        else:
            env["WAVE_READY_GIT_BIN"] = str(_make_exec(self.tmp / "fake_git.py", FAKE_GIT_BODY))
        return env

    def _run(self, *args: str, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run([sys.executable, str(SCRIPT), *args], text=True, capture_output=True, check=False, env=env)

    def _gh_log(self) -> list[dict[str, Any]]:
        if not self.log_file.exists():
            return []
        return [json.loads(ln) for ln in self.log_file.read_text(encoding="utf-8").splitlines() if ln.strip()]

    def test_flattened_graphql_pagination_streaming_unlock_and_clean_schema(self) -> None:
        # 2 pages of subIssues in unsorted order -> sorted by id; #114 closed -> #116 unlocks; #113 running
        sub_pages = {
            "__first__": {
                "pageInfo": {"hasNextPage": True, "endCursor": "CUR_P2"},
                "nodes": [
                    _node(116, title="Frontend UI", blocked_by=[_dep(114, state="CLOSED", reason="COMPLETED")]),
                    _node(114, title="Base schema", state="CLOSED", reason="COMPLETED"),
                ],
            },
            "CUR_P2": {
                "pageInfo": {"hasNextPage": False, "endCursor": None},
                "nodes": [
                    _node(113, title="Backend API"),
                    _node(115, title="Worker", blocked_by=[_dep(113)]),
                    _node(119, title="Integration", blocked_by=[_dep(116), _dep(115)]),
                ],
            },
        }
        env = self._make_fakes(sub_pages=sub_pages, wt_branches=["main", "issue/113"])
        p = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env)
        self.assertEqual(p.returncode, 0, msg=p.stderr + p.stdout)
        res = json.loads(p.stdout)
        self.assertEqual([t["id"] for t in res["done"]], [114])
        self.assertEqual([t["id"] for t in res["running"]], [113])
        self.assertEqual([t["id"] for t in res["ready_to_spawn"]], [116])
        self.assertEqual([t["id"] for t in res["blocked"]], [115, 119])
        self.assertFalse(res["queue_drained"])
        # Verify minimal task schema: exact keys {id, title, blocked_by} with zero legacy keys
        self.assertEqual(set(res["ready_to_spawn"][0].keys()), {"id", "title", "blocked_by"})
        self.assertEqual(res["ready_to_spawn"][0]["title"], "Frontend UI")
        self.assertEqual(res["blocked"][1]["blocked_by"], [115, 116])  # sorted stably
        # Verify flattened cost=1 GraphQL query (2 pages, blockedBy does NOT nest comments)
        gql_calls = [e for e in self._gh_log() if e["kind"] == "graphql"]
        self.assertEqual(len(gql_calls), 2)
        self.assertIsNone(gql_calls[0]["variables"]["cursor"])
        self.assertEqual(gql_calls[1]["variables"]["cursor"], "CUR_P2")
        bb_part = gql_calls[0]["query"].split("blockedBy(")[1]
        self.assertNotIn("comments", bb_part)
        # Human readable output
        p_txt = self._run("--parent", "112", "--cwd", str(self.work_dir), env=env)
        self.assertEqual(p_txt.returncode, 0, msg=p_txt.stderr)
        self.assertIn("READY_TO_SPAWN: #116", p_txt.stdout)
        self.assertIn("BLOCKED: #115 (waiting #113), #119 (waiting #115,#116)", p_txt.stdout)
        self.assertIn("QUEUE_DRAINED: false", p_txt.stdout)

    def test_external_same_repo_blockers_batch_lookup_and_cross_repo_isolation(self) -> None:
        # External same-repo blockers: #90 OPEN+[hive-parked], #91 CLOSED+NOT_PLANNED, #92 OPEN+merged PR (DONE), #93 CLOSED+COMPLETED
        # Cross-repo blockers: other/repo#113 OPEN (must NOT match local merged PR #113 or wt #113!),
        #                      other/repo#94 CLOSED+NOT_PLANNED, other/repo#95 CLOSED+COMPLETED
        nodes = [
            _node(113, repo="O/R"),  # case-insensitive same-repo subIssue allowed
            _node(200, blocked_by=[_dep(90), _dep(91, state="CLOSED", reason="NOT_PLANNED"), _dep(92), _dep(93, state="CLOSED", reason="COMPLETED")]),
            _node(201, blocked_by=[
                _dep(113, repo="other/repo"),
                _dep(94, state="CLOSED", reason="NOT_PLANNED", repo="other/repo"),
                _dep(95, state="CLOSED", reason="COMPLETED", repo="other/repo"),
            ]),
            _node(202, blocked_by=[_dep(92), _dep(95, state="CLOSED", reason="COMPLETED", repo="other/repo")]),
        ]
        ext_issues = {
            90: {"number": 90, "comments": {"pageInfo": {"hasPreviousPage": True, "startCursor": "E90_1"}, "nodes": [_cmt("recent noise")]}},
            92: {"number": 92, "comments": {"pageInfo": {"hasPreviousPage": False, "startCursor": None}, "nodes": []}},
        }
        env = self._make_fakes(
            sub_nodes=nodes,
            ext_issues=ext_issues,
            comment_pages={"90:E90_1": {"pageInfo": {"hasPreviousPage": False, "startCursor": None}, "nodes": [_cmt("[hive-parked] 外部前置待确认")]}},
            merged_prs=[
                {"number": 500, "headRefName": "issue/92", "baseRefName": "main", "body": "", "mergedAt": "2026-12-22T01:00:00Z"},
                {"number": 501, "headRefName": "issue/113", "baseRefName": "main", "body": "", "mergedAt": "2026-12-22T01:00:00Z"},
            ],
        )
        p = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env)
        self.assertEqual(p.returncode, 0, msg=p.stderr + p.stdout)
        res = json.loads(p.stdout)
        self.assertEqual([t["id"] for t in res["done"]], [113])
        self.assertEqual([t["id"] for t in res["ready_to_spawn"]], [202])
        b200 = next(t for t in res["blocked"] if t["id"] == 200)
        self.assertEqual(b200["waiting_on"], [90, 91])
        self.assertEqual(b200["waiting_on_parked"], [90])
        self.assertEqual(b200["waiting_on_cancelled"], [91])
        b201 = next(t for t in res["blocked"] if t["id"] == 201)
        # other/repo#113 MUST remain blocking despite local merged PR #113!
        self.assertEqual(b201["waiting_on"], ["other/repo#113", "other/repo#94"])
        self.assertEqual(b201["waiting_on_parked"], [])
        self.assertEqual(b201["waiting_on_cancelled"], ["other/repo#94"])
        # Batch lookup only queried OPEN same-repo external blockers (#90 and #92), NOT #91/#93 or cross-repo!
        # Plus 1 backward comment page for external blocker #90
        gql_calls = [e for e in self._gh_log() if e["kind"] == "graphql"]
        self.assertEqual(len(gql_calls), 3)
        ext_q = gql_calls[1]["query"]
        self.assertIn("i90:issue(number:90)", ext_q)
        self.assertIn("i92:issue(number:92)", ext_q)
        self.assertNotIn("91", ext_q)
        self.assertNotIn("93", ext_q)
        self.assertEqual(gql_calls[2]["variables"]["number"], 90)
        self.assertEqual(gql_calls[2]["variables"]["before"], "E90_1")
        # Cross-repo subIssue must fail-closed with exit 4
        env_xsub = self._make_fakes(sub_nodes=[_node(300, repo="other/repo")])
        p_xsub = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env_xsub)
        self.assertEqual(p_xsub.returncode, 4, msg=p_xsub.stdout + p_xsub.stderr)
        self.assertFalse(json.loads(p_xsub.stdout)["ok"])

    def test_blocked_by_truncation_and_comment_backward_paging(self) -> None:
        # 1) blockedBy.hasNextPage == true -> fail-closed exit 4
        env_trunc = self._make_fakes(sub_nodes=[_node(10, bb_has_next=True)])
        p_t = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env_trunc)
        self.assertEqual(p_t.returncode, 4, msg=p_t.stdout + p_t.stderr)
        self.assertEqual(json.loads(p_t.stdout)["exit_code"], 4)

        # 2) #10 has [hive-parked] buried 2 pages back (tail 50 only has fenced marker);
        #    #11 already has [hive-resume] in tail 50 -> must NOT page back for #11!
        #    #12 pages back to beginning with no marker -> READY_TO_SPAWN
        nodes = [
            _node(10, comments=[_cmt("```\n[hive-parked] inside fence\n```")], comments_has_prev=True, comments_start="C10_1"),
            _node(11, comments=[_cmt("[hive-resume] 最新已恢复")], comments_has_prev=True, comments_start="C11_1"),
            _node(12, comments=[_cmt("progress update")], comments_has_prev=True, comments_start="C12_1"),
        ]
        comment_pages = {
            "10:C10_1": {"pageInfo": {"hasPreviousPage": True, "startCursor": "C10_2"}, "nodes": [_cmt("still working")]},
            "10:C10_2": {"pageInfo": {"hasPreviousPage": False, "startCursor": None}, "nodes": [_cmt("[hive-parked] 55 条前被搁置", "2026-12-20T00:00:00Z")]},
            "12:C12_1": {"pageInfo": {"hasPreviousPage": False, "startCursor": None}, "nodes": [_cmt("initial note")]},
        }
        env = self._make_fakes(sub_nodes=nodes, comment_pages=comment_pages)
        p = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env)
        self.assertEqual(p.returncode, 0, msg=p.stderr + p.stdout)
        res = json.loads(p.stdout)
        self.assertEqual([t["id"] for t in res["parked"]], [10])
        self.assertEqual([t["id"] for t in res["ready_to_spawn"]], [11, 12])
        # Confirm #11 did NOT trigger backward paging
        paged_nums = [e["variables"]["number"] for e in self._gh_log() if e["kind"] == "graphql" and "before:" in e["query"]]
        self.assertEqual(paged_nums, [10, 10, 12])

        # 3) Missing/looping startCursor fails closed with exit 4
        env_bad_cur = self._make_fakes(sub_nodes=[_node(10, comments=[_cmt("hi")], comments_has_prev=True, comments_start=None)])
        self.assertEqual(self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env_bad_cur).returncode, 4)

    def test_park_and_drain_pr_fences_staging_and_resume_after_merge(self) -> None:
        # 1) #114 merged to staging (non-issue/*), OPEN -> DONE; PR targeting issue/113 ignored; fenced/prose #115 ignored
        env1 = self._make_fakes(
            sub_nodes=[
                _node(113),
                _node(114),
                _node(115, comments=[_cmt("```sh -e\necho 1\n```\n[hive-parked]：缺字段")]),
                _node(116, blocked_by=[_dep(114)]),
                _node(117, blocked_by=[_dep(115)]),
                _node(118, comments=[_cmt("```[hive-parked]``` 仅行内代码\n[hive-parked]: 真实搁置")]),
            ],
            merged_prs=[
                {"number": 120, "headRefName": "feat/sub", "baseRefName": "issue/113", "body": "关联 issue：#113", "mergedAt": "2026-12-21T08:00:00Z"},
                {"number": 121, "headRefName": "issue/114", "baseRefName": "staging", "body": "关联 issue：#114\n参见 关联 issue：#115\n```md\n关联 issue：#115\n```", "mergedAt": "2026-12-21T08:00:00Z"},
            ],
            open_prs=[{"number": 126, "headRefName": "issue/113", "baseRefName": "main", "body": "关联 issue：#113"}],
        )
        r1 = json.loads(self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env1).stdout)
        self.assertEqual([t["id"] for t in r1["done"]], [114])
        self.assertEqual([t["id"] for t in r1["running"]], [113])
        self.assertEqual([t["id"] for t in r1["parked"]], [115, 118])
        self.assertEqual([t["id"] for t in r1["ready_to_spawn"]], [116])
        self.assertEqual(next(t for t in r1["blocked"] if t["id"] == 117)["waiting_on_parked"], [115])
        self.assertFalse(r1["queue_drained"])

        # 2) Queue drained when only parked + blocked + done remain
        env2 = self._make_fakes(
            sub_nodes=[
                _node(114, state="CLOSED", reason="COMPLETED"),
                _node(115, comments=[_cmt("[hive-parked] waiting user")]),
                _node(117, blocked_by=[_dep(115)]),
            ],
        )
        r2 = json.loads(self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env2).stdout)
        self.assertTrue(r2["queue_drained"])

        # 3) OPEN issue with merged PR + [hive-resume] AFTER mergedAt -> READY_TO_SPAWN (not DONE);
        #    OPEN issue with merged PR + open PR -> RUNNING (not DONE)
        env3 = self._make_fakes(
            sub_nodes=[
                _node(10, comments=[_cmt("[hive-parked] 回滚", "2026-12-21T08:30:00Z"), _cmt("[hive-resume] 重派", "2026-12-21T09:00:00Z")]),
                _node(11),
            ],
            open_prs=[{"number": 21, "headRefName": "issue/11", "baseRefName": "main", "body": ""}],
            merged_prs=[
                {"number": 20, "headRefName": "issue/10", "baseRefName": "main", "body": "", "mergedAt": "2026-12-21T08:00:00Z"},
                {"number": 22, "headRefName": "issue/11", "baseRefName": "main", "body": "", "mergedAt": "2026-12-21T08:00:00Z"},
            ],
        )
        r3 = json.loads(self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env3).stdout)
        self.assertEqual([t["id"] for t in r3["ready_to_spawn"]], [10])
        self.assertEqual([t["id"] for t in r3["running"]], [11])
        self.assertEqual(r3["done"], [])

    def test_cycles_empty_subissues_and_malformed_responses(self) -> None:
        # 2-node cycle -> exit 2
        env_cyc = self._make_fakes(sub_nodes=[_node(1, blocked_by=[_dep(2)]), _node(2, blocked_by=[_dep(1)])])
        self.assertEqual(self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env_cyc).returncode, 2)
        # Self-cycle -> exit 2
        env_self = self._make_fakes(sub_nodes=[_node(1, blocked_by=[_dep(1)])])
        self.assertEqual(self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env_self).returncode, 2)
        # Empty subIssues -> exit 2 (MUST NOT return fake queue_drained: true)
        env_empty = self._make_fakes(sub_nodes=[])
        p_emp = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env_empty)
        self.assertEqual(p_emp.returncode, 2, msg=p_emp.stdout + p_emp.stderr)
        self.assertFalse(json.loads(p_emp.stdout)["ok"])
        # Parent missing / GraphQL error / malformed PR list / bad state -> exit 4
        self.assertEqual(self._run("--parent", "999", "--cwd", str(self.work_dir), "--json", env=self._make_fakes(parent_null=True)).returncode, 4)
        self.assertEqual(self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=self._make_fakes(graphql_error="boom")).returncode, 4)
        self.assertEqual(self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=self._make_fakes(sub_nodes=[_node(1)], open_prs={"bad": 1})).returncode, 4)
        self.assertEqual(self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=self._make_fakes(sub_nodes=[_node(1, state="WEIRD")])).returncode, 4)
        # Invalid CLI args -> exit 2 with JSON error envelope
        env_ok = self._make_fakes(sub_nodes=[_node(1)])
        for bad in (("--parent", "0"), ("--parent", "112", "--repo", ""), ("--parent", "112", "--repo", "bad"), ("--parent", "112", "--cwd", str(self.tmp / "nope"))):
            p = self._run(*bad, "--json", env=env_ok)
            self.assertEqual(p.returncode, 2, msg=f"{bad}: {p.stdout} {p.stderr}")
            self.assertEqual(json.loads(p.stdout)["exit_code"], 2)

    def test_lc_all_c_locale_and_real_git_worktree_detection(self) -> None:
        # 1) Fake git enforces LC_ALL=C and no LANGUAGE under zh_CN locale in non-git dir
        env_zh = self._make_fakes(
            sub_nodes=[_node(113)],
            non_git=True,
            require_c_locale=True,
            extra_env={"LC_ALL": "zh_CN.UTF-8", "LANG": "zh_CN.UTF-8", "LANGUAGE": "zh_CN"},
        )
        p_zh = self._run("--parent", "112", "--repo", "o/r", "--cwd", str(self.work_dir), "--json", env=env_zh)
        self.assertEqual(p_zh.returncode, 0, msg=p_zh.stdout + p_zh.stderr)
        self.assertEqual([t["id"] for t in json.loads(p_zh.stdout)["ready_to_spawn"]], [113])

        # 2) Real git worktree (active branch, prunable deleted wt, detached path) + non-git dir under zh_CN locale
        git_repo = self.tmp / "real-repo"
        git_repo.mkdir()
        git_env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@e", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@e"}
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=git_repo, check=True, env=git_env)
        (git_repo / "README.md").write_text("hi\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=git_repo, check=True, env=git_env)
        subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=git_repo, check=True, env=git_env)
        wt113, wt114, wt115 = self.tmp / "wt-issue-113", self.tmp / "wt-issue-114", self.tmp / "wt-issue-115"
        subprocess.run(["git", "worktree", "add", "-q", "-b", "issue/113", str(wt113)], cwd=git_repo, check=True, env=git_env)
        subprocess.run(["git", "worktree", "add", "-q", "-b", "issue/114", str(wt114)], cwd=git_repo, check=True, env=git_env)
        subprocess.run(["git", "worktree", "add", "-q", "--detach", str(wt115)], cwd=git_repo, check=True, env=git_env)
        shutil.rmtree(wt114)  # prunable worktree
        env_real = self._make_fakes(
            sub_nodes=[_node(113), _node(114), _node(115)],
            use_real_git=True,
            extra_env={"LC_ALL": "zh_CN.UTF-8", "LANG": "zh_CN.UTF-8", "LANGUAGE": "zh_CN"},
        )
        p_real = self._run("--parent", "112", "--repo", "o/r", "--cwd", str(git_repo), "--json", env=env_real)
        self.assertEqual(p_real.returncode, 0, msg=p_real.stderr + p_real.stdout)
        r_real = json.loads(p_real.stdout)
        self.assertEqual([t["id"] for t in r_real["running"]], [113, 115])
        self.assertEqual([t["id"] for t in r_real["ready_to_spawn"]], [114])
        non_git = self.tmp / "non-git"
        non_git.mkdir()
        p_ng = self._run("--parent", "112", "--repo", "o/r", "--cwd", str(non_git), "--json", env=env_real)
        self.assertEqual(p_ng.returncode, 0, msg=p_ng.stderr + p_ng.stdout)
        self.assertEqual([t["id"] for t in json.loads(p_ng.stdout)["ready_to_spawn"]], [113, 114, 115])

    def test_link_atomic_order_dedup_idempotency_and_cross_repo_blocker_isolation(self) -> None:
        # #116 has existing same-repo blocker #113 and cross-repo blocker other/repo#114;
        # passing --blocked-by 114,113,114,115 must dedup preserving order -> [114, 113, 115],
        # skip #113 ONLY (NOT #114!), run addBlockedBy(#114), addBlockedBy(#115), THEN addSubIssue!
        precheck = {
            "parent": {"id": "ID_112", "number": 112},
            "child": {
                "id": "ID_116", "number": 116, "parent": None,
                "blockedBy": {
                    "pageInfo": {"hasNextPage": False},
                    "nodes": [
                        {"number": 113, "repository": {"nameWithOwner": "O/R"}},
                        {"number": 114, "repository": {"nameWithOwner": "other/repo"}},
                    ],
                },
            },
            "b114": {"id": "ID_114", "number": 114},
            "b113": {"id": "ID_113", "number": 113},
            "b115": {"id": "ID_115", "number": 115},
        }
        env = self._make_fakes(link_precheck=precheck)
        p = self._run("link", "--parent", "112", "--child", "116", "--blocked-by", "114,113,114,115", "--cwd", str(self.work_dir), "--json", env=env)
        self.assertEqual(p.returncode, 0, msg=p.stderr + p.stdout)
        res = json.loads(p.stdout)
        self.assertEqual(res["added_blocked_by"], [114, 115])
        self.assertEqual(res["skipped_blocked_by"], [113])
        self.assertTrue(res["sub_issue_added"])
        # Verify exact call sequence: 1 precheck -> addBlockedBy(ID_114) -> addBlockedBy(ID_115) -> addSubIssue(ID_112, ID_116)
        gql = [e for e in self._gh_log() if e["kind"] == "graphql"]
        self.assertEqual(len(gql), 4)
        self.assertIn("addBlockedBy(", gql[1]["query"])
        self.assertEqual(gql[1]["variables"], {"childId": "ID_116", "blockerId": "ID_114"})
        self.assertIn("addBlockedBy(", gql[2]["query"])
        self.assertEqual(gql[2]["variables"], {"childId": "ID_116", "blockerId": "ID_115"})
        self.assertIn("addSubIssue(", gql[3]["query"])
        self.assertEqual(gql[3]["variables"], {"parentId": "ID_112", "childId": "ID_116"})

        # Fully idempotent re-run when child already belongs to same parent (case-insensitive) and blockers already exist -> 0 mutations
        precheck_done = {
            "parent": {"id": "ID_112", "number": 112},
            "child": {
                "id": "ID_116", "number": 116,
                "parent": {"number": 112, "repository": {"nameWithOwner": "O/R"}},
                "blockedBy": {"pageInfo": {"hasNextPage": False}, "nodes": [{"number": 114, "repository": {"nameWithOwner": "o/r"}}]},
            },
            "b114": {"id": "ID_114", "number": 114},
        }
        env_idem = self._make_fakes(link_precheck=precheck_done)
        p_idem = self._run("link", "--parent", "112", "--child", "116", "--blocked-by", "114", "--cwd", str(self.work_dir), "--json", env=env_idem)
        self.assertEqual(p_idem.returncode, 0, msg=p_idem.stderr + p_idem.stdout)
        r_idem = json.loads(p_idem.stdout)
        self.assertEqual(r_idem["added_blocked_by"], [])
        self.assertEqual(r_idem["skipped_blocked_by"], [114])
        self.assertFalse(r_idem["sub_issue_added"])
        self.assertEqual(len(self._gh_log()), 1)  # precheck only, zero mutations!

        # Human-readable link output + link without --blocked-by
        p_txt = self._run("link", "--parent", "112", "--child", "116", "--blocked-by", "114", "--cwd", str(self.work_dir), env=env_idem)
        self.assertEqual(p_txt.returncode, 0, msg=p_txt.stderr)
        self.assertIn("LINKED: parent=#112 child=#116 sub_issue_added=false", p_txt.stdout)
        env_nobb = self._make_fakes(link_precheck={
            "parent": {"id": "ID_112", "number": 112},
            "child": {"id": "ID_117", "number": 117, "parent": None, "blockedBy": {"pageInfo": {"hasNextPage": False}, "nodes": []}},
        })
        p_nobb = self._run("link", "--parent", "112", "--child", "117", "--cwd", str(self.work_dir), "--json", env=env_nobb)
        self.assertEqual(p_nobb.returncode, 0, msg=p_nobb.stderr + p_nobb.stdout)
        r_nobb = json.loads(p_nobb.stdout)
        self.assertEqual(r_nobb["added_blocked_by"], [])
        self.assertEqual(r_nobb["skipped_blocked_by"], [])
        self.assertTrue(r_nobb["sub_issue_added"])
        self.assertEqual(len(self._gh_log()), 2)

    def test_link_conflicts_failures_and_validation(self) -> None:
        # 1) Partial write failure: if addBlockedBy fails (even with "already" in message!), exit 4 and NEVER call addSubIssue
        precheck = {
            "parent": {"id": "ID_112", "number": 112},
            "child": {"id": "ID_116", "number": 116, "parent": None, "blockedBy": {"pageInfo": {"hasNextPage": False}, "nodes": []}},
            "b114": {"id": "ID_114", "number": 114},
            "b115": {"id": "ID_115", "number": 115},
        }
        env_fail = self._make_fakes(link_precheck=precheck, fail_add_blocked_by="ID_115", fail_add_blocked_by_msg="Issue already blocked")
        p_fail = self._run("link", "--parent", "112", "--child", "116", "--blocked-by", "114,115", "--cwd", str(self.work_dir), "--json", env=env_fail)
        self.assertEqual(p_fail.returncode, 4, msg=p_fail.stdout + p_fail.stderr)
        self.assertFalse(any("addSubIssue(" in e.get("query", "") for e in self._gh_log()))

        # 2) Existing different parent (same-repo #999 OR cross-repo other/repo#112) -> exit 2 with zero mutations
        for other_p in (
            {"number": 999, "repository": {"nameWithOwner": "o/r"}},
            {"number": 112, "repository": {"nameWithOwner": "other/repo"}},
        ):
            env_cp = self._make_fakes(link_precheck={
                "parent": {"id": "ID_112", "number": 112},
                "child": {"id": "ID_116", "number": 116, "parent": other_p, "blockedBy": {"pageInfo": {"hasNextPage": False}, "nodes": []}},
            })
            p_cp = self._run("link", "--parent", "112", "--child", "116", "--cwd", str(self.work_dir), "--json", env=env_cp)
            self.assertEqual(p_cp.returncode, 2, msg=p_cp.stdout + p_cp.stderr)
            self.assertEqual(len(self._gh_log()), 1)

        # 3) Null targets (parent / child / blocker) and blockedBy.hasNextPage == true -> exit 4 with zero mutations
        for bad_pre in (
            {"parent": None, "child": {"id": "ID_116", "number": 116, "parent": None, "blockedBy": {"pageInfo": {"hasNextPage": False}, "nodes": []}}, "b114": {"id": "ID_114", "number": 114}},
            {"parent": {"id": "ID_112", "number": 112}, "child": None, "b114": {"id": "ID_114", "number": 114}},
            {"parent": {"id": "ID_112", "number": 112}, "child": {"id": "ID_116", "number": 116, "parent": None, "blockedBy": {"pageInfo": {"hasNextPage": False}, "nodes": []}}, "b114": None},
            {"parent": {"id": "ID_112", "number": 112}, "child": {"id": "ID_116", "number": 116, "parent": None, "blockedBy": {"pageInfo": {"hasNextPage": True}, "nodes": []}}, "b114": {"id": "ID_114", "number": 114}},
        ):
            env_b = self._make_fakes(link_precheck=bad_pre)
            p_b = self._run("link", "--parent", "112", "--child", "116", "--blocked-by", "114", "--cwd", str(self.work_dir), "--json", env=env_b)
            self.assertEqual(p_b.returncode, 4, msg=p_b.stdout + p_b.stderr)
            self.assertEqual(len(self._gh_log()), 1)

        # 4) Argument validation errors -> exit 2 with ZERO gh calls
        env_v = self._make_fakes(link_precheck=precheck)
        for bad_args in (
            ("link", "--parent", "112", "--child", "112"),                        # C == P
            ("link", "--parent", "112", "--child", "116", "--blocked-by", "116"), # C in blocked_by
            ("link", "--parent", "112", "--child", "116", "--blocked-by", "112"), # P in blocked_by
            ("link", "--parent", "112", "--child", "116", "--blocked-by", ""),    # empty segment
            ("link", "--parent", "112", "--child", "116", "--blocked-by", "1,,2"),
            ("link", "--parent", "112", "--child", "116", "--blocked-by", "1,"),
            ("link", "--parent", "112", "--child", "116", "--blocked-by", "0"),
            ("link", "--parent", "112", "--child", "116", "--blocked-by", "-3"),
            ("link", "--parent", "112", "--child", "116", "--blocked-by", "abc"),
            ("link", "--parent", "0", "--child", "116"),
            ("link", "--parent", "112", "--child", "0"),
        ):
            self.log_file.unlink(missing_ok=True)
            p_v = self._run(*bad_args, "--cwd", str(self.work_dir), "--json", env=env_v)
            self.assertEqual(p_v.returncode, 2, msg=f"{bad_args}: {p_v.stdout} {p_v.stderr}")
            self.assertEqual(self._gh_log(), [], msg=f"{bad_args} should make zero gh calls")

    def test_concurrency_slots_scope_critical_path_and_queue_drained(self) -> None:
        # Scenario from spec Example 3 + diamond DAG + has_worktree/has_open_pr + cancelled downstream:
        # Parent #300 has:
        #   RUNNING: #298 (worktree only), #299 (open PR + worktree), plus other-repo #288 (worktree) & #289 (open PR)
        #   READY:
        #     #301 (leaf -> unblocks 0)
        #     #302 (blocks cancelled #320 only -> unblocks 0)
        #     #304 (blocks #310 -> #311 -> unblocks 2)
        #     #305 (diamond: blocks #306, #307; both block #308 -> transitive unblocks 3, NOT 4)
        #   PARKED: #330 (even with stale worktree issue/330, MUST NOT count in repo_in_flight)
        nodes = [
            _node(298, title="Running WT only"),
            _node(299, title="Running WT + PR"),
            _node(301, title="Leaf A"),
            _node(302, title="Leaf B (cancelled child)"),
            _node(304, title="Chain head"),
            _node(305, title="Critical diamond head"),
            _node(306, blocked_by=[_dep(305)]),
            _node(307, blocked_by=[_dep(305)]),
            _node(308, blocked_by=[_dep(306), _dep(307)]),
            _node(310, blocked_by=[_dep(304)]),
            _node(311, blocked_by=[_dep(310)]),
            _node(320, state="CLOSED", reason="NOT_PLANNED", blocked_by=[_dep(302)]),
            _node(330, comments=[_cmt("[hive-parked] wait")]),
        ]
        env = self._make_fakes(
            sub_nodes=nodes,
            wt_branches=["main", "issue/288", "issue/298", "issue/299", "issue/330"],
            open_prs=[
                {"number": 401, "headRefName": "issue/299", "baseRefName": "main", "body": ""},
                {"number": 402, "headRefName": "feat/other", "baseRefName": "main", "body": "关联 issue：#289"},
            ],
        )

        # 1) Default (omitted --max-in-flight -> unlimited, id-ascending order preserved, no extra text lines)
        p_def = self._run("--parent", "300", "--cwd", str(self.work_dir), "--json", env=env)
        self.assertEqual(p_def.returncode, 0, msg=p_def.stderr + p_def.stdout)
        r_def = json.loads(p_def.stdout)
        self.assertEqual([t["id"] for t in r_def["ready_to_spawn"]], [301, 302, 304, 305])
        self.assertIsNone(r_def["max_in_flight"])
        self.assertIsNone(r_def["available_slots"])
        self.assertEqual(r_def["scope"], "repo")
        self.assertEqual(r_def["in_flight_count"], 4)  # 298, 299, 288, 289 (330 parked excluded)
        self.assertEqual(r_def["parent_running_count"], 2)
        self.assertEqual(r_def["other_repo_in_flight"], [288, 289])
        self.assertEqual(r_def["queued_by_limit"], [])
        self.assertFalse(r_def["queue_drained"])
        # Verify has_worktree / has_open_pr on running entries
        run_map = {t["id"]: t for t in r_def["running"]}
        self.assertTrue(run_map[298]["has_worktree"])
        self.assertFalse(run_map[298]["has_open_pr"])
        self.assertTrue(run_map[299]["has_worktree"])
        self.assertTrue(run_map[299]["has_open_pr"])
        # Plain text without --max-in-flight must NOT emit QUEUED_BY_LIMIT / CONCURRENCY
        p_def_txt = self._run("--parent", "300", "--cwd", str(self.work_dir), env=env)
        self.assertEqual(p_def_txt.returncode, 0, msg=p_def_txt.stderr)
        self.assertNotIn("QUEUED_BY_LIMIT:", p_def_txt.stdout)
        self.assertNotIn("CONCURRENCY:", p_def_txt.stdout)

        # 2) --scope repo --max-in-flight 5: in_flight=4 -> available_slots=1 -> #305 (unblocks 3) wins over #304 (2), #301/#302 (0)
        p_repo = self._run("--parent", "300", "--max-in-flight", "5", "--cwd", str(self.work_dir), "--json", env=env)
        self.assertEqual(p_repo.returncode, 0, msg=p_repo.stderr + p_repo.stdout)
        r_repo = json.loads(p_repo.stdout)
        self.assertEqual(r_repo["max_in_flight"], 5)
        self.assertEqual(r_repo["scope"], "repo")
        self.assertEqual(r_repo["in_flight_count"], 4)
        self.assertEqual(r_repo["available_slots"], 1)
        self.assertEqual([t["id"] for t in r_repo["ready_to_spawn"]], [305])
        self.assertEqual([t["id"] for t in r_repo["queued_by_limit"]], [304, 301, 302])
        self.assertFalse(r_repo["queue_drained"])
        # Plain text with --max-in-flight > 0 emits QUEUED_BY_LIMIT and CONCURRENCY
        p_repo_txt = self._run("--parent", "300", "--max-in-flight", "5", "--cwd", str(self.work_dir), env=env)
        self.assertEqual(p_repo_txt.returncode, 0, msg=p_repo_txt.stderr)
        self.assertIn("READY_TO_SPAWN: #305", p_repo_txt.stdout)
        self.assertIn("QUEUED_BY_LIMIT: #304, #301, #302", p_repo_txt.stdout)
        self.assertIn("CONCURRENCY: scope=repo in_flight=4/5 (parent=2, other=2) available_slots=1", p_repo_txt.stdout)

        # 3) --scope parent --max-in-flight 4: only parent running (2) counts -> available_slots=2 -> #305, #304
        p_par = self._run("--parent", "300", "--max-in-flight", "4", "--scope", "parent", "--cwd", str(self.work_dir), "--json", env=env)
        self.assertEqual(p_par.returncode, 0, msg=p_par.stderr + p_par.stdout)
        r_par = json.loads(p_par.stdout)
        self.assertEqual(r_par["scope"], "parent")
        self.assertEqual(r_par["in_flight_count"], 2)
        self.assertEqual(r_par["parent_running_count"], 2)
        self.assertEqual(r_par["other_repo_in_flight"], [288, 289])
        self.assertEqual(r_par["available_slots"], 2)
        self.assertEqual([t["id"] for t in r_par["ready_to_spawn"]], [305, 304])
        self.assertEqual([t["id"] for t in r_par["queued_by_limit"]], [301, 302])

        # 4) Explicit --max-in-flight 0 behaves identically to unlimited
        p_zero = self._run("--parent", "300", "--max-in-flight", "0", "--cwd", str(self.work_dir), "--json", env=env)
        self.assertEqual(p_zero.returncode, 0, msg=p_zero.stderr + p_zero.stdout)
        r_zero = json.loads(p_zero.stdout)
        self.assertIsNone(r_zero["max_in_flight"])
        self.assertIsNone(r_zero["available_slots"])
        self.assertEqual([t["id"] for t in r_zero["ready_to_spawn"]], [301, 302, 304, 305])

        # 5) queue_drained MUST be False when other_repo_in_flight fills all slots (running=[], ready_to_spawn=[], queued_by_limit=[#10])
        env_full = self._make_fakes(sub_nodes=[_node(10)], wt_branches=["main", "issue/900", "issue/901"])
        p_full = self._run("--parent", "300", "--max-in-flight", "2", "--cwd", str(self.work_dir), "--json", env=env_full)
        self.assertEqual(p_full.returncode, 0, msg=p_full.stderr + p_full.stdout)
        r_full = json.loads(p_full.stdout)
        self.assertEqual(r_full["running"], [])
        self.assertEqual(r_full["ready_to_spawn"], [])
        self.assertEqual([t["id"] for t in r_full["queued_by_limit"]], [10])
        self.assertEqual(r_full["available_slots"], 0)
        self.assertFalse(r_full["queue_drained"])

    def test_concurrency_bad_args_json_exit_2(self) -> None:
        env = self._make_fakes(sub_nodes=[_node(1)])
        for bad in (
            ("--parent", "112", "--max-in-flight", "-1"),
            ("--parent", "112", "--max-in-flight", "abc"),
            ("--parent", "112", "--max-in-flight", "1.5"),
            ("--parent", "112", "--max-in-flight", ""),
            ("--parent", "112", "--scope", "global"),
            ("--parent", "112", "--scope", ""),
            ("link", "--parent", "112", "--child", "113", "--max-in-flight", "2"),
            ("link", "--parent", "112", "--child", "113", "--scope", "repo"),
        ):
            self.log_file.unlink(missing_ok=True)
            p = self._run(*bad, "--cwd", str(self.work_dir), "--json", env=env)
            self.assertEqual(p.returncode, 2, msg=f"{bad}: stdout={p.stdout!r} stderr={p.stderr!r}")
            body = json.loads(p.stdout)
            self.assertFalse(body["ok"])
            self.assertEqual(body["exit_code"], 2)
            self.assertEqual(self._gh_log(), [], msg=f"{bad} should make zero gh calls")
        # 补充覆盖：--parent 非整数 --json 结构化 exit 2 + 非 JSON 坏参数 stderr 输出
        p_par = self._run("--parent", "abc", "--cwd", str(self.work_dir), "--json", env=env)
        self.assertEqual(p_par.returncode, 2)
        self.assertEqual(json.loads(p_par.stdout)["exit_code"], 2)
        p_txt = self._run("--parent", "112", "--max-in-flight", "bad", "--cwd", str(self.work_dir), env=env)
        self.assertEqual(p_txt.returncode, 2)
        self.assertIn("ERROR (2):", p_txt.stderr)

    def test_repo_scope_excludes_closed_stale_worktrees_and_handles_not_found(self) -> None:
        # 模拟真实 taoxi-oa 现场：11 个已 CLOSED（无 open PR）的历史僵尸 worktree + 1 个真实 OPEN 他单 #500
        # + 1 个虽已 CLOSED 但仍有 open PR 的 #501 + 1 个 PR 号 #502 + 1 个远端不存在的 #99999（NOT_FOUND）
        # + 1 个本父单已 DONE 仍留本地 worktree 的 #10
        closed_ids = list(range(801, 812))  # 11 stale closed worktrees
        other_issues: dict[int, Any] = {i: {"number": i, "state": "CLOSED"} for i in closed_ids}
        other_issues[500] = {"number": 500, "state": "OPEN"}
        other_issues[501] = {"number": 501, "state": "CLOSED"}
        other_issues[502] = "PR"
        other_issues[99999] = "NOT_FOUND"
        nodes = [
            _node(10, state="CLOSED", reason="COMPLETED"),
            _node(11, title="Ready W0 A"),
            _node(12, title="Ready W0 B"),
            _node(13, title="Ready W0 C"),
        ]
        wt_branches = ["main", "issue/10", "issue/500", "issue/501", "issue/502", "issue/99999"] + [f"issue/{i}" for i in closed_ids]
        env = self._make_fakes(
            sub_nodes=nodes,
            wt_branches=wt_branches,
            open_prs=[{"number": 701, "headRefName": "issue/501", "baseRefName": "main", "body": ""}],
            other_issues=other_issues,
        )
        p = self._run("--parent", "150", "--max-in-flight", "6", "--cwd", str(self.work_dir), "--json", env=env)
        self.assertEqual(p.returncode, 0, msg=p.stderr + p.stdout)
        res = json.loads(p.stdout)
        # 11 个 CLOSED 无 open PR 的僵尸 worktree 与父单已 DONE 的 #10 均不占槽，进 stale_worktrees
        self.assertEqual(res["stale_worktrees"], [10, *closed_ids])
        # 在途他单仅剩 #500(OPEN)、#501(有 open PR)、#502(PR号保守计入)、#99999(NOT_FOUND保守计入) = 4
        self.assertEqual(res["other_repo_in_flight"], [500, 501, 502, 99999])
        self.assertEqual(res["in_flight_count"], 4)
        self.assertEqual(res["available_slots"], 2)
        self.assertEqual([t["id"] for t in res["ready_to_spawn"]], [11, 12])
        self.assertEqual([t["id"] for t in res["queued_by_limit"]], [13])
        # 纯文本输出包含 STALE_WORKTREES
        p_txt = self._run("--parent", "150", "--max-in-flight", "6", "--cwd", str(self.work_dir), env=env)
        self.assertEqual(p_txt.returncode, 0, msg=p_txt.stderr)
        self.assertIn("STALE_WORKTREES: #10, #801", p_txt.stdout)
        self.assertIn("available_slots=2", p_txt.stdout)
        # 纯 11 个已关闭僵尸 worktree 时，--max-in-flight 4 应完整释放全部 4 槽（复现原 #150 卡死现场）
        env_pure_stale = self._make_fakes(
            sub_nodes=[_node(151), _node(152), _node(153), _node(154)],
            wt_branches=["main"] + [f"issue/{i}" for i in closed_ids],
            other_issues={i: {"number": i, "state": "CLOSED"} for i in closed_ids},
        )
        r_pure = json.loads(self._run("--parent", "150", "--max-in-flight", "4", "--cwd", str(self.work_dir), "--json", env=env_pure_stale).stdout)
        self.assertEqual(r_pure["in_flight_count"], 0)
        self.assertEqual(r_pure["available_slots"], 4)
        self.assertEqual([t["id"] for t in r_pure["ready_to_spawn"]], [151, 152, 153, 154])
        self.assertEqual(r_pure["stale_worktrees"], closed_ids)
        # 父单子单 #10 已 CLOSED 但仍有 follow-up open PR 时不得误入 stale_worktrees
        env_closed_open_pr = self._make_fakes(
            sub_nodes=[_node(10, state="CLOSED", reason="COMPLETED"), _node(11)],
            wt_branches=["main", "issue/10"],
            open_prs=[{"number": 777, "headRefName": "issue/10", "baseRefName": "main", "body": ""}],
        )
        r_cop = json.loads(self._run("--parent", "150", "--cwd", str(self.work_dir), "--json", env=env_closed_open_pr).stdout)
        self.assertEqual(r_cop["stale_worktrees"], [])
        # Fail-closed 负例：allow_not_found=True 时 NOT_FOUND 混杂 FORBIDDEN，或 exit!=0 但无/空 errors 均必须 exit 4
        for bad_raw in (
            {"exit": 1, "stderr": "forbidden\n", "body": {"data": {"repository": {"i999": None}}, "errors": [{"type": "NOT_FOUND", "message": "nf"}, {"type": "FORBIDDEN", "message": "denied"}]}},
            {"exit": 1, "stderr": "proxy failed\n", "body": {"data": {"repository": {"i999": {"number": 999, "state": "CLOSED"}}}}},
            {"exit": 1, "stderr": "empty errs\n", "body": {"data": {"repository": {"i999": {"number": 999, "state": "CLOSED"}}}, "errors": []}},
        ):
            env_bad = self._make_fakes(sub_nodes=[_node(11)], wt_branches=["main", "issue/999"], other_graphql_raw=bad_raw)
            p_bad = self._run("--parent", "150", "--cwd", str(self.work_dir), "--json", env=env_bad)
            self.assertEqual(p_bad.returncode, 4, msg=f"{bad_raw}: {p_bad.stdout} {p_bad.stderr}")


if __name__ == "__main__":
    unittest.main()
