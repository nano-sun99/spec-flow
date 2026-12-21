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
        issues: dict[int, dict[str, object]] | None = None,
        open_prs: list[dict[str, object]] | None = None,
        merged_prs: list[dict[str, object]] | None = None,
        worktree_branches: list[str] | None = None,
    ) -> dict[str, str]:
        data_file = self.tmp / "fixture.json"
        data_file.write_text(
            json.dumps({
                "parent": {"number": 112, "title": "parent", "body": parent_body, "state": "OPEN"},
                "issues": {str(k): v for k, v in (issues or {}).items()},
                "open_prs": open_prs or [],
                "merged_prs": merged_prs or [],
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
        return {**os.environ, "WAVE_READY_GH_BIN": str(fake_gh), "WAVE_READY_GIT_BIN": str(fake_git)}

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
            open_prs=[{"number": 126, "headRefName": "issue/118", "body": "关联 issue：#118"}],
        )
        p1 = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env1)
        self.assertEqual(p1.returncode, 0, msg=p1.stderr)
        r1 = json.loads(p1.stdout)
        self.assertEqual([t["id"] for t in r1["parked"]], [115])
        self.assertEqual([t["id"] for t in r1["running"]], [118])
        self.assertFalse(r1["queue_drained"])
        b117 = next(t for t in r1["blocked"] if t["id"] == 117)
        self.assertEqual(b117["waiting_on_parked"], [115])

        # Once #118 merges and closes -> ready=[] and running=[] -> queue_drained=True (now safe to report parked #115!)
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
        # Cycle detected -> exit 2
        cyc = "```yaml\n# wave-dag\n- { id: 1, wave: 0, blocked_by: [2], mode: real }\n- { id: 2, wave: 1, blocked_by: [1], mode: real }\n```\n"
        p_cyc = self._run("--parent", "112", "--cwd", str(self.work_dir), env=self._make_fakes(parent_body=cyc))
        self.assertEqual(p_cyc.returncode, 2)
        # Missing wave-dag block -> exit 2
        p_miss = self._run("--parent", "112", "--cwd", str(self.work_dir), env=self._make_fakes(parent_body="no dag here"))
        self.assertEqual(p_miss.returncode, 2)
        # Invalid mode -> exit 2
        bad_m = "```yaml\n# wave-dag\n- { id: 1, wave: 0, blocked_by: [], mode: bogus }\n```\n"
        p_bm = self._run("--parent", "112", "--cwd", str(self.work_dir), env=self._make_fakes(parent_body=bad_m))
        self.assertEqual(p_bm.returncode, 2)
        # JSON array wave-dag + NOT_PLANNED cancelled issue does NOT unblock downstream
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
            open_prs=[{"number": 21, "headRefName": "issue/10", "body": ""}],
            merged_prs=[{"number": 20, "headRefName": "issue/10", "body": ""}],
        )
        p_part = self._run("--parent", "112", "--cwd", str(self.work_dir), "--json", env=env_part)
        self.assertEqual(p_part.returncode, 0, msg=p_part.stderr)
        rp = json.loads(p_part.stdout)
        self.assertEqual([t["id"] for t in rp["running"]], [10])
        self.assertEqual([t["id"] for t in rp["done"]], [])


if __name__ == "__main__":
    unittest.main()
