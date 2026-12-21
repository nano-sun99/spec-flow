#!/usr/bin/env python3
"""scripts/wave-ready.py 的离线确定性单测（零联网、零外部 CLI 依赖）。"""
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
SCRIPT = REPO_ROOT / "scripts" / "wave-ready.py"

SAMPLE_PARENT_BODY = """# 父单 #112

## ② 子单、并行波次与三类依赖

```yaml
# wave-dag
- { id: 113, wave: 0, blocked_by: [], mode: real }
- { id: 114, wave: 0, blocked_by: [], mode: real }
- { id: 115, wave: 1, blocked_by: [113], mode: real }
- { id: 116, wave: 1, blocked_by: [114], mode: contract_mock, contract: "docs/specs/demo.md#§4.3" }
- { id: 117, wave: 2, blocked_by: [115], mode: real }
- { id: 118, wave: 2, blocked_by: [116], mode: contract_mock, contract: "docs/specs/demo.md#§4.4" }
- { id: 119, wave: 3, blocked_by: [115, 116, 117, 118], mode: integration }
```
"""


def _make_exec(path: Path, body: str) -> Path:
    path.write_text("#!/usr/bin/env python3\n" + body, encoding="utf-8")
    path.chmod(0o755)
    return path


class WaveReadyTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="test-wave-ready-"))
        self.work_dir = self.tmp / "repo"
        self.work_dir.mkdir()

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _make_fakes(
        self,
        *,
        parent_body: str = SAMPLE_PARENT_BODY,
        issues: dict[int, object] | None = None,
        open_prs: object = None,
        merged_prs: object = None,
        worktree_branches: list[str] | None = None,
        use_real_git: bool = False,
    ) -> dict[str, str]:
        data_file = self.tmp / "fixture.json"
        data_file.write_text(
            json.dumps({
                "parent": {"number": 112, "title": "parent", "body": parent_body, "state": "OPEN"},
                "issues": {str(k): v for k, v in (issues or {}).items()},
                "open_prs": [] if open_prs is None else open_prs,
                "merged_prs": [] if merged_prs is None else merged_prs,
                "wt_branches": worktree_branches or [],
            }, ensure_ascii=False),
            encoding="utf-8",
        )
        fake_gh = _make_exec(
            self.tmp / "fake_gh.py",
            f"""import json, pathlib, sys
data = json.loads(pathlib.Path({str(data_file)!r}).read_text(encoding="utf-8"))
args = sys.argv[1:]
if args[:2] == ["issue", "view"]:
    num = args[2]
    if num == "112":
        print(json.dumps(data["parent"], ensure_ascii=False))
    elif num in data["issues"]:
        print(json.dumps(data["issues"][num], ensure_ascii=False))
    else:
        print(json.dumps({{"number": int(num), "state": "OPEN", "stateReason": None, "comments": []}}))
elif args[:2] == ["pr", "list"]:
    st = args[args.index("--state") + 1] if "--state" in args else "open"
    print(json.dumps(data["open_prs"] if st == "open" else data["merged_prs"], ensure_ascii=False))
else:
    sys.stderr.write(f"unexpected gh: {{args}}\\n")
    sys.exit(9)
""",
        )
        env = {**os.environ, "WAVE_READY_GH_BIN": str(fake_gh)}
        if use_real_git:
            env.pop("WAVE_READY_GIT_BIN", None)
            return env
        fake_git = _make_exec(
            self.tmp / "fake_git.py",
            f"""import json, pathlib, sys
data = json.loads(pathlib.Path({str(data_file)!r}).read_text(encoding="utf-8"))
args = sys.argv[1:]
if args[:2] == ["worktree", "list"]:
    for b in data["wt_branches"]:
        print(f"worktree /tmp/wt-{{b.replace('/', '-')}}")
        print(f"branch refs/heads/{{b}}\\n")
elif args[:3] == ["remote", "get-url", "origin"]:
    print("https://github.com/o/r.git")
else:
    sys.exit(2)
""",
        )
        env["WAVE_READY_GIT_BIN"] = str(fake_git)
        return env

    def _run(self, *args: str, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            text=True, capture_output=True, check=False, env=env,
        )

    def test_streaming_unlock_and_contract_mock_metadata(self) -> None:
        # #114 closed (done), #113 still running in worktree -> #116 unlocks immediately with mode=contract_mock!
        env = self._make_fakes(
            issues={
                113: {"number": 113, "state": "OPEN", "stateReason": None, "comments": []},
                114: {"number": 114, "state": "CLOSED", "stateReason": "COMPLETED", "comments": []},
            },
            worktree_branches=["main", "issue/113"],
        )
        p = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env)
        self.assertEqual(p.returncode, 0, msg=p.stderr + p.stdout)
        res = json.loads(p.stdout)
        self.assertEqual([t["id"] for t in res["done"]], [114])
        self.assertEqual([t["id"] for t in res["running"]], [113])
        self.assertEqual([t["id"] for t in res["ready_to_spawn"]], [116])
        self.assertEqual(res["ready_to_spawn"][0]["mode"], "contract_mock")
        self.assertEqual(res["ready_to_spawn"][0]["contract"], "docs/specs/demo.md#§4.3")
        self.assertFalse(res["queue_drained"])
        # Human readable mode also succeeds
        p_txt = self._run("--parent", "112", "--cwd", str(self.work_dir), env=env)
        self.assertEqual(p_txt.returncode, 0, msg=p_txt.stderr)
        self.assertIn("READY_TO_SPAWN: #116[W1,mode=contract_mock, contract=docs/specs/demo.md#§4.3]", p_txt.stdout)
        self.assertIn("QUEUE_DRAINED: false", p_txt.stdout)

    def test_parked_and_queue_drained_park_and_drain_logic(self) -> None:
        # #113/#114/#116 done, #115 parked, #118 still running via open PR -> NOT drained yet!
        env1 = self._make_fakes(
            issues={
                113: {"number": 113, "state": "CLOSED", "stateReason": "COMPLETED", "comments": []},
                114: {"number": 114, "state": "CLOSED", "stateReason": "COMPLETED", "comments": []},
                116: {"number": 116, "state": "CLOSED", "stateReason": "COMPLETED", "comments": []},
                115: {"number": 115, "state": "OPEN", "stateReason": None, "comments": [
                    {"body": "```\n[hive-parked] inside fence ignored\n```"},
                    {"body": "[hive-parked] 缺外部字段口径"},
                ]},
            },
            open_prs=[{"number": 126, "headRefName": "issue/118", "baseRefName": "main", "body": "关联 issue：#118"}],
        )
        p1 = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env1)
        self.assertEqual(p1.returncode, 0, msg=p1.stderr)
        r1 = json.loads(p1.stdout)
        self.assertEqual([t["id"] for t in r1["parked"]], [115])
        self.assertEqual([t["id"] for t in r1["running"]], [118])
        self.assertFalse(r1["queue_drained"])
        b117 = next(t for t in r1["blocked"] if t["id"] == 117)
        self.assertEqual(b117["waiting_on_parked"], [115])

        # Once #118 merges and closes -> ready=[] and running=[] -> queue_drained=True
        env2 = self._make_fakes(
            issues={
                113: {"number": 113, "state": "CLOSED", "stateReason": "COMPLETED", "comments": []},
                114: {"number": 114, "state": "CLOSED", "stateReason": "COMPLETED", "comments": []},
                116: {"number": 116, "state": "CLOSED", "stateReason": "COMPLETED", "comments": []},
                118: {"number": 118, "state": "CLOSED", "stateReason": "COMPLETED", "comments": []},
                115: {"number": 115, "state": "OPEN", "stateReason": None, "comments": [
                    {"body": "[hive-parked] 缺外部字段口径"},
                ]},
            },
        )
        p2 = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env2)
        self.assertEqual(p2.returncode, 0, msg=p2.stderr)
        r2 = json.loads(p2.stdout)
        self.assertTrue(r2["queue_drained"])
        self.assertEqual([t["id"] for t in r2["parked"]], [115])
        self.assertEqual([t["id"] for t in r2["blocked"]], [117, 119])

        # Resuming #115 via [hive-resume] unparks it -> immediately becomes READY_TO_SPAWN
        env3 = self._make_fakes(
            issues={
                113: {"number": 113, "state": "CLOSED", "stateReason": "COMPLETED", "comments": []},
                114: {"number": 114, "state": "CLOSED", "stateReason": "COMPLETED", "comments": []},
                116: {"number": 116, "state": "CLOSED", "stateReason": "COMPLETED", "comments": []},
                118: {"number": 118, "state": "CLOSED", "stateReason": "COMPLETED", "comments": []},
                115: {"number": 115, "state": "OPEN", "stateReason": None, "comments": [
                    {"body": "[hive-parked] 缺外部字段口径"},
                    {"body": "[hive-resume] 用户已确认字段映射"},
                ]},
            },
        )
        p3 = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env3)
        self.assertEqual(p3.returncode, 0, msg=p3.stderr)
        r3 = json.loads(p3.stdout)
        self.assertEqual([t["id"] for t in r3["ready_to_spawn"]], [115])
        self.assertFalse(r3["queue_drained"])

    def test_cycle_missing_dag_cancelled_and_json_format(self) -> None:
        cyc = "```yaml\n# wave-dag\n- { id: 1, wave: 0, blocked_by: [2], mode: real }\n- { id: 2, wave: 1, blocked_by: [1], mode: real }\n```\n"
        self.assertEqual(self._run("--parent", "112", "--cwd", str(self.work_dir), env=self._make_fakes(parent_body=cyc)).returncode, 2)
        self.assertEqual(self._run("--parent", "112", "--cwd", str(self.work_dir), env=self._make_fakes(parent_body="no dag here")).returncode, 2)
        bad_m = "```yaml\n# wave-dag\n- { id: 1, wave: 0, blocked_by: [], mode: bogus }\n```\n"
        self.assertEqual(self._run("--parent", "112", "--cwd", str(self.work_dir), env=self._make_fakes(parent_body=bad_m)).returncode, 2)
        json_dag = '```json\n# wave-dag\n[{"id": 10, "wave": 0, "blocked_by": [], "mode": "real"}, {"id": 11, "wave": 1, "blocked_by": [10], "mode": "real"}]\n```\n'
        env_c = self._make_fakes(
            parent_body=json_dag,
            issues={10: {"number": 10, "state": "CLOSED", "stateReason": "NOT_PLANNED", "comments": []}},
        )
        p_c = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env_c)
        self.assertEqual(p_c.returncode, 0, msg=p_c.stderr)
        rc = json.loads(p_c.stdout)
        self.assertEqual([t["id"] for t in rc["cancelled"]], [10])
        self.assertEqual([t["id"] for t in rc["ready_to_spawn"]], [])
        self.assertEqual(rc["blocked"][0]["waiting_on_cancelled"], [10])
        # Partial merged PR + open PR keeps issue RUNNING, not prematurely DONE
        env_part = self._make_fakes(
            parent_body=json_dag,
            open_prs=[{"number": 21, "headRefName": "issue/10", "baseRefName": "main", "body": ""}],
            merged_prs=[{"number": 20, "headRefName": "issue/10", "baseRefName": "main", "body": ""}],
        )
        p_part = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env_part)
        self.assertEqual(p_part.returncode, 0, msg=p_part.stderr)
        rp = json.loads(p_part.stdout)
        self.assertEqual([t["id"] for t in rp["running"]], [10])
        self.assertEqual([t["id"] for t in rp["done"]], [])

    def test_pr_fence_staging_and_open_issue_priority(self) -> None:
        # 1) Fenced example + prose mention in sibling PR must NOT mark #115 done; staging merge to issue/113 must NOT mark #113 done
        # 2) #114 merged to staging (non-issue/*), OPEN, no wt/PR/parked -> DONE (unlocks #116)
        env1 = self._make_fakes(
            issues={
                113: {"number": 113, "state": "OPEN", "stateReason": None, "comments": []},
                114: {"number": 114, "state": "OPEN", "stateReason": None, "comments": []},
                115: {"number": 115, "state": "OPEN", "stateReason": None, "comments": []},
            },
            merged_prs=[
                {"number": 120, "headRefName": "feat/sub", "baseRefName": "issue/113", "body": "关联 issue：#113"},
                {
                    "number": 121, "headRefName": "issue/114", "baseRefName": "staging",
                    "body": "关联 issue：#114\n参见 关联 issue：#115\n```markdown\n关联 issue：#115\n```",
                },
            ],
        )
        p1 = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env1)
        self.assertEqual(p1.returncode, 0, msg=p1.stderr)
        r1 = json.loads(p1.stdout)
        self.assertEqual([t["id"] for t in r1["done"]], [114])
        self.assertEqual([t["id"] for t in r1["ready_to_spawn"]], [113, 116])
        self.assertNotIn(115, [t["id"] for t in r1["done"]])

        # 3) OPEN issue with prior merged PR + [hive-parked] MUST be parked (not done); with active worktree MUST be running (not done)
        env2 = self._make_fakes(
            issues={
                113: {"number": 113, "state": "OPEN", "stateReason": None, "comments": [{"body": "[hive-parked] 回滚后待人定"}]},
                114: {"number": 114, "state": "OPEN", "stateReason": None, "comments": []},
            },
            merged_prs=[
                {"number": 122, "headRefName": "issue/113", "baseRefName": "main", "body": "关联 issue：#113", "mergedAt": "2026-12-21T08:00:00Z"},
                {"number": 123, "headRefName": "issue/114", "baseRefName": "main", "body": "关联 issue：#114", "mergedAt": "2026-12-21T08:00:00Z"},
            ],
            worktree_branches=["main", "issue/114"],
        )
        p2 = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env2)
        self.assertEqual(p2.returncode, 0, msg=p2.stderr)
        r2 = json.loads(p2.stdout)
        self.assertEqual([t["id"] for t in r2["done"]], [])
        self.assertEqual([t["id"] for t in r2["parked"]], [113])
        self.assertEqual([t["id"] for t in r2["running"]], [114])

        # 4) OPEN issue rolled back & resumed AFTER mergedAt -> ready_to_spawn (not done)
        env3 = self._make_fakes(
            issues={
                113: {"number": 113, "state": "OPEN", "stateReason": None, "comments": [
                    {"createdAt": "2026-12-21T08:30:00Z", "body": "[hive-parked] 回滚"},
                    {"createdAt": "2026-12-21T09:00:00Z", "body": "[hive-resume] 重派"},
                ]},
            },
            merged_prs=[
                {"number": 122, "headRefName": "issue/113", "baseRefName": "main", "body": "关联 issue：#113", "mergedAt": "2026-12-21T08:00:00Z"},
            ],
        )
        p3 = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env3)
        self.assertEqual(p3.returncode, 0, msg=p3.stderr)
        r3 = json.loads(p3.stdout)
        self.assertIn(113, [t["id"] for t in r3["ready_to_spawn"]])
        self.assertNotIn(113, [t["id"] for t in r3["done"]])

    def test_commonmark_fences_and_colon_status_markers(self) -> None:
        # Info strings with spaces/symbols before # wave-dag must NOT flip fence parity
        body = (
            '```bash title="verify"\necho hi\n```\n'
            '```c++\nint x = 1;\n```\n'
            "## Wave DAG\n"
            "```yaml # dag\n# wave-dag\n"
            "- { id: 10, wave: 0, blocked_by: [], mode: real }\n"
            "- { id: 11, wave: 0, blocked_by: [], mode: real }\n"
            "- { id: 12, wave: 0, blocked_by: [], mode: real }\n"
            "```\n"
        )
        env = self._make_fakes(
            parent_body=body,
            issues={
                10: {"number": 10, "state": "OPEN", "stateReason": None, "comments": [
                    {"body": "```sh -e\necho 1\n```\n[hive-parked]：缺外部字段"},
                ]},
                11: {"number": 11, "state": "OPEN", "stateReason": None, "comments": [
                    {"body": "```text example\n[hive-parked] inside fence\n```"},
                ]},
                12: {"number": 12, "state": "OPEN", "stateReason": None, "comments": [
                    {"body": "```[hive-parked]``` 仅行内代码\n[hive-parked]: 真实搁置"},
                ]},
            },
        )
        p = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env)
        self.assertEqual(p.returncode, 0, msg=p.stderr + p.stdout)
        res = json.loads(p.stdout)
        self.assertEqual([t["id"] for t in res["parked"]], [10, 12])
        self.assertEqual([t["id"] for t in res["ready_to_spawn"]], [11])

    def test_real_git_worktree_prunable_detached_and_non_git_dir(self) -> None:
        git_repo = self.tmp / "real-repo"
        git_repo.mkdir()
        git_env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@e", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@e"}
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=git_repo, check=True, env=git_env)
        (git_repo / "README.md").write_text("hi\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=git_repo, check=True, env=git_env)
        subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=git_repo, check=True, env=git_env)
        wt113 = self.tmp / "wt-issue-113"
        wt114 = self.tmp / "wt-issue-114"
        wt115 = self.tmp / "wt-issue-115"
        subprocess.run(["git", "worktree", "add", "-q", "-b", "issue/113", str(wt113)], cwd=git_repo, check=True, env=git_env)
        subprocess.run(["git", "worktree", "add", "-q", "-b", "issue/114", str(wt114)], cwd=git_repo, check=True, env=git_env)
        subprocess.run(["git", "worktree", "add", "-q", "--detach", str(wt115)], cwd=git_repo, check=True, env=git_env)
        shutil.rmtree(wt114)  # prunable worktree (not pruned!)
        dag = (
            "```yaml\n# wave-dag\n"
            "- { id: 113, wave: 0, blocked_by: [], mode: real }\n"
            "- { id: 114, wave: 0, blocked_by: [], mode: real }\n"
            "- { id: 115, wave: 0, blocked_by: [], mode: real }\n"
            "```\n"
        )
        env = self._make_fakes(parent_body=dag, use_real_git=True)
        p = self._run("--parent", "112", "--repo", "o/r", "--cwd", str(git_repo), "--json", env=env)
        self.assertEqual(p.returncode, 0, msg=p.stderr + p.stdout)
        res = json.loads(p.stdout)
        self.assertEqual([t["id"] for t in res["running"]], [113, 115])
        self.assertEqual([t["id"] for t in res["ready_to_spawn"]], [114])

        # Non-git directory with explicit --repo gracefully degrades wt_issues to empty
        non_git = self.tmp / "non-git"
        non_git.mkdir()
        p_ng = self._run("--parent", "112", "--repo", "o/r", "--cwd", str(non_git), "--json", env=env)
        self.assertEqual(p_ng.returncode, 0, msg=p_ng.stderr + p_ng.stdout)
        self.assertEqual([t["id"] for t in json.loads(p_ng.stdout)["ready_to_spawn"]], [113, 114, 115])

    def test_yaml_json_parser_edge_cases_and_external_dep(self) -> None:
        # Duplicate keys in YAML and JSON must fail with exit 2
        dup_yaml = "```yaml\n# wave-dag\n- { id: 10, wave: 0, blocked_by: [99], blocked_by: [], mode: real }\n```\n"
        self.assertEqual(self._run("--parent", "112", "--cwd", str(self.work_dir), env=self._make_fakes(parent_body=dup_yaml)).returncode, 2)
        dup_json = '```json\n# wave-dag\n[{"id": 10, "wave": 0, "blocked_by": [99], "blocked_by": [], "mode": "real"}]\n```\n'
        self.assertEqual(self._run("--parent", "112", "--cwd", str(self.work_dir), env=self._make_fakes(parent_body=dup_json)).returncode, 2)

        # Double header (# wave-dag + wave-dag:), inline # comment, single-quoted backslash, extra array field, external dep #99
        rich_yaml = (
            "```yaml\n# wave-dag\nwave-dag:\n"
            "  # Wave 0\n"
            "  - { id: 10, wave: 0, blocked_by: [99], mode: contract_mock, contract: 'C:\\path\\', tags: [\"ui\", \"a,b\"] } # 前端单\n"
            "```\n"
        )
        env_blk = self._make_fakes(
            parent_body=rich_yaml,
            issues={99: {"number": 99, "state": "OPEN", "stateReason": None, "comments": []}},
        )
        p_blk = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env_blk)
        self.assertEqual(p_blk.returncode, 0, msg=p_blk.stderr + p_blk.stdout)
        r_blk = json.loads(p_blk.stdout)
        self.assertEqual(r_blk["blocked"][0]["waiting_on"], [99])
        self.assertEqual(r_blk["blocked"][0]["contract"], "C:\\path\\")

        env_ok = self._make_fakes(
            parent_body=rich_yaml,
            issues={99: {"number": 99, "state": "CLOSED", "stateReason": "COMPLETED", "comments": []}},
        )
        p_ok = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env_ok)
        self.assertEqual(p_ok.returncode, 0, msg=p_ok.stderr)
        self.assertEqual([t["id"] for t in json.loads(p_ok.stdout)["ready_to_spawn"]], [10])

    def test_fail_closed_malformed_gh_and_cli_arg_errors(self) -> None:
        simple_dag = "```yaml\n# wave-dag\n- { id: 10, wave: 0, blocked_by: [], mode: real }\n```\n"
        # Non-list gh pr list -> exit 4
        env_bad_pr = self._make_fakes(parent_body=simple_dag, open_prs={"unexpected": True})
        p_pr = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env_bad_pr)
        self.assertEqual(p_pr.returncode, 4, msg=p_pr.stdout + p_pr.stderr)
        self.assertFalse(json.loads(p_pr.stdout)["ok"])
        # Missing state in gh issue view -> exit 4
        env_bad_iss = self._make_fakes(parent_body=simple_dag, issues={10: {}})
        p_iss = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env_bad_iss)
        self.assertEqual(p_iss.returncode, 4, msg=p_iss.stdout + p_iss.stderr)
        self.assertFalse(json.loads(p_iss.stdout)["ok"])
        # Invalid CLI arguments -> exit 2 (with --json output)
        env_base = self._make_fakes(parent_body=simple_dag)
        for bad_args in (
            ("--parent", "0", "--cwd", str(self.work_dir), "--json"),
            ("--parent", "112", "--repo", "", "--cwd", str(self.work_dir), "--json"),
            ("--parent", "112", "--repo", "bad", "--cwd", str(self.work_dir), "--json"),
            ("--parent", "112", "--cwd", str(self.tmp / "nope"), "--json"),
        ):
            p = self._run(*bad_args, env=env_base)
            self.assertEqual(p.returncode, 2, msg=f"{bad_args}: {p.stdout} {p.stderr}")
            obj = json.loads(p.stdout)
            self.assertFalse(obj["ok"])
            self.assertEqual(obj["exit_code"], 2)


if __name__ == "__main__":
    unittest.main()
