#!/usr/bin/env python3
"""spec-flow 交付期极薄确定性控制面（6 条原子原语 + 跨 worktree 临时黑板）。

遵循 docs/specs/archive/2026-12-21-hive-delivery-and-control-plane.md §4.2–§4.4 冻结契约：
- 零外部依赖（仅 Python 3 标准库）、零常驻后台守护进程或自动调度循环；
- 黑板位于 `<common_git_dir>/spec-flow/`（绝不写入工作树或提交进 Git）；
- 退出码：
  - 0：成功
  - 2：参数 / Schema / evidence_path 缺失 / 非法 --allowed-actions / 定位校验失败（零副作用）
  - 3：安全红线 / 锁 / 未过审 / 预算超限 / 越界 scope_issues / 缺 dispatch_issue / 脏二进制 / 越权阻断
  - 4：外部命令（gh / 裁决官 CLI）执行失败或远端并发冲突
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
from typing import Any, Iterator

EXIT_OK = 0
EXIT_ARG_SCHEMA = 2
EXIT_GATE = 3
EXIT_EXTERNAL = 4

SCHEMA_VERSION = 1

ALLOWED_ACTIONS_ALL: tuple[str, ...] = (
    "dispatch_issue",
    "dispatch_review",
    "consult_arbiter",
    "merge_pr",
)
DEFAULT_FORBIDDEN_REDLINES: list[str] = [
    "prod_release_d6",
    "prod_rollback_d7",
    "force_push",
    "modify_frozen_spec",
    "new_unapproved_dependency",
    "cross_repo_write",
]
TASK_STAGES: tuple[str, ...] = (
    "queued",
    "in_progress",
    "in_review",
    "rework",
    "rewrite",
    "ready_to_merge",
    "merged",
    "cancelled",
    "halted",
)
DISPATCH_STAGES: frozenset[str] = frozenset({"in_progress", "rework", "rewrite"})
CLEAR_DONE_STAGES: frozenset[str] = frozenset({"merged", "cancelled"})
SEVERITIES: tuple[str, ...] = ("blocking", "high", "medium", "low")
LANES: tuple[str, ...] = ("A", "B", "single")
TIERS: tuple[str, ...] = ("light", "heavy")
ROUNDS: tuple[int, ...] = (1, 2, 3)
ARBITER_CLIS: tuple[str, ...] = ("agy", "claude", "codex")
MERGE_METHODS: tuple[str, ...] = ("merge", "squash")
WHITELIST_BRANCH_PREFIXES: tuple[str, ...] = ("fix/", "task/")
UNPLANNED_FIX_PREFIX = "fix/"
MAX_BINARY_BYTES = 1024 * 1024
DIFF_PREVIEW_LIMIT = 20000
STDIN_PREVIEW_LIMIT = 1200

REPO_SLUG_RE = re.compile(r"^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$")
DESIGN_SESSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
BLACKBOARD_CONTROL_FILES: frozenset[str] = frozenset(
    {"charter.json", "ACTIVE_CHARTER", "events.jsonl", ".lock", ".init.lock", ".arbiter.lock"}
)
COMMENT_HTML_URL_RE = re.compile(
    r"^https://github\.com/([^/]+/[^/]+)/issues/(\d+)#issuecomment-(\d+)$"
)
COMMENT_API_URL_RE = re.compile(
    r"^https://api\.github\.com/repos/([^/]+/[^/]+)/issues/comments/(\d+)$"
)
SHA_RE = re.compile(r"^[0-9a-fA-F]{7,64}$")

ARBITER_OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "verdict",
        "rationale",
        "recommends_waive_review",
        "requires_spec_change_or_adr",
        "markdown_body",
    ],
    "properties": {
        "verdict": {"type": "string"},
        "rationale": {"type": "string"},
        "recommends_waive_review": {"type": "boolean"},
        "requires_spec_change_or_adr": {"type": "boolean"},
        "markdown_body": {"type": "string"},
    },
}


class HiveError(Exception):
    """带契约退出码的受控异常。"""

    def __init__(self, code: int, message: str, detail: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.detail = detail or {}


class JsonFriendlyArgumentParser(argparse.ArgumentParser):
    """确保参数错误始终返回退出码 2。"""

    def error(self, message: str) -> None:  # type: ignore[override]
        raise HiveError(EXIT_ARG_SCHEMA, f"参数错误：{message}")


# ---------------------------------------------------------------------------
# 基础工具：时间、原子写、文件锁、子进程、Git 归一化
# ---------------------------------------------------------------------------

def iso_now_z() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso_utc(raw: str) -> datetime | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    s = raw.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _is_strict_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def _env_bin(env_name: str, default: str) -> str:
    val = os.environ.get(env_name, "").strip()
    return val if val else default


def _validate_repo_slug(slug: str) -> bool:
    if not REPO_SLUG_RE.match(slug):
        return False
    parts = slug.split("/")
    return len(parts) == 2 and all(p not in ("", ".", "..") and ".." not in p for p in parts)


def _run_proc(
    cmd: list[str],
    *,
    cwd: Path | None = None,
    stdin_text: str | None = None,
    timeout: int | None = None,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            cmd,
            cwd=str(cwd) if cwd is not None else None,
            input=stdin_text,
            text=True,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=env,
            check=False,
        )
    except FileNotFoundError as exc:
        raise HiveError(EXIT_EXTERNAL, f"外部命令不存在：{cmd[0]}（{exc}）") from exc
    except subprocess.TimeoutExpired as exc:
        raise HiveError(EXIT_EXTERNAL, f"外部命令超时：{cmd[0]}（{timeout}s）") from exc
    except OSError as exc:
        raise HiveError(EXIT_EXTERNAL, f"外部命令执行异常：{cmd[0]}（{exc}）") from exc


def _run_gh(args: list[str], *, cwd: Path | None = None, timeout: int = 60) -> subprocess.CompletedProcess[str]:
    gh_bin = _env_bin("HIVE_GH_BIN", "gh")
    return _run_proc([gh_bin, *args], cwd=cwd, timeout=timeout)


def _require_gh_ok(args: list[str], *, cwd: Path | None = None, action: str = "gh") -> str:
    proc = _run_gh(args, cwd=cwd)
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip()
        raise HiveError(EXIT_EXTERNAL, f"{action} 执行失败（exit {proc.returncode}）：{err}")
    return proc.stdout


def _require_gh_json(args: list[str], *, cwd: Path | None = None, action: str = "gh") -> Any:
    raw = _require_gh_ok(args, cwd=cwd, action=action)
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HiveError(EXIT_EXTERNAL, f"{action} 返回非合法 JSON：{exc}") from exc


def resolve_common_git_dir(repo_path: Path) -> Path:
    if not repo_path.exists() or not repo_path.is_dir():
        raise HiveError(EXIT_ARG_SCHEMA, f"仓库路径不存在或不是目录：{repo_path}")
    proc = _run_proc(
        ["git", "-C", str(repo_path), "rev-parse", "--path-format=absolute", "--git-common-dir"]
    )
    if proc.returncode != 0:
        proc = _run_proc(["git", "-C", str(repo_path), "rev-parse", "--git-common-dir"])
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip()
        raise HiveError(EXIT_ARG_SCHEMA, f"无法定位 Git common-dir（非 Git 仓？）：{repo_path} {err}")
    raw = proc.stdout.strip()
    if not raw:
        raise HiveError(EXIT_ARG_SCHEMA, f"Git common-dir 返回为空：{repo_path}")
    p = Path(raw)
    if not p.is_absolute():
        p = repo_path / p
    return p.resolve()


def resolve_repo_root(repo_path: Path) -> Path:
    proc = _run_proc(["git", "-C", str(repo_path), "rev-parse", "--show-toplevel"])
    if proc.returncode == 0 and proc.stdout.strip():
        return Path(proc.stdout.strip()).resolve()
    return repo_path.resolve()


def main_repo_from_common_dir(common_git_dir: Path) -> Path:
    if common_git_dir.name == ".git":
        return common_git_dir.parent.resolve()
    return common_git_dir.resolve()


def spec_flow_dir(common_git_dir: Path) -> Path:
    return common_git_dir / "spec-flow"


def active_pointer_path(common_git_dir: Path) -> Path:
    return spec_flow_dir(common_git_dir) / "ACTIVE_CHARTER"


def hive_dir_for(common_git_dir: Path, parent: int) -> Path:
    return spec_flow_dir(common_git_dir) / f"hive-{parent}"


def charter_path_for(common_git_dir: Path, parent: int) -> Path:
    return hive_dir_for(common_git_dir, parent) / "charter.json"


def task_path_for(common_git_dir: Path, parent: int, task_key: str) -> Path:
    return hive_dir_for(common_git_dir, parent) / "tasks" / f"{task_key}.json"


def events_path_for(common_git_dir: Path, parent: int) -> Path:
    return hive_dir_for(common_git_dir, parent) / "events.jsonl"


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=str(path.parent),
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as f:
            tmp_path = f.name
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
        tmp_path = None
    finally:
        if tmp_path is not None:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def atomic_write_json(path: Path, data: Any) -> None:
    atomic_write_text(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def read_json_file(path: Path, *, error_code: int = EXIT_GATE) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise HiveError(error_code, f"文件不存在：{path}") from exc
    except (OSError, json.JSONDecodeError) as exc:
        raise HiveError(error_code, f"JSON 读取或解析失败：{path}（{exc}）") from exc


def append_event(
    common_git_dir: Path,
    parent: int,
    event: str,
    task_key: str,
    issue: int | None,
    pr: int | None,
    actor: str,
    detail: dict[str, Any] | None = None,
) -> None:
    ep = events_path_for(common_git_dir, parent)
    ep.parent.mkdir(parents=True, exist_ok=True)
    rec = {
        "ts": iso_now_z(),
        "event": event,
        "task_key": task_key,
        "issue": issue,
        "pr": pr,
        "actor": actor,
        "detail": detail or {},
    }
    line = json.dumps(rec, ensure_ascii=False) + "\n"
    with open(ep, "a", encoding="utf-8", newline="\n") as f:
        f.write(line)
        f.flush()
        os.fsync(f.fileno())


def read_events(common_git_dir: Path, parent: int) -> list[dict[str, Any]]:
    ep = events_path_for(common_git_dir, parent)
    if not ep.exists():
        return []
    out: list[dict[str, Any]] = []
    for raw in ep.read_text(encoding="utf-8").splitlines():
        raw = raw.strip()
        if not raw:
            continue
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            out.append(obj)
    return out


@contextmanager
def file_lock(lock_path: Path, *, shared: bool = False, create_parent: bool = True) -> Iterator[None]:
    if create_parent:
        lock_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(lock_path), os.O_CREAT | os.O_RDWR, 0o600)
    try:
        mode = fcntl.LOCK_SH if shared else fcntl.LOCK_EX
        fcntl.flock(fd, mode)
        yield
    finally:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def _find_existing_charters(common_git_dir: Path) -> list[Path]:
    sf = spec_flow_dir(common_git_dir)
    if not sf.exists():
        return []
    return sorted(sf.glob("hive-*/charter.json"))


def _resolve_parent_optional(common_git_dir: Path, parent: int | None) -> int:
    if parent is not None:
        if not _is_strict_int(parent) or parent <= 0:
            raise HiveError(EXIT_ARG_SCHEMA, f"--parent 必须是正整数，收到：{parent}")
        return parent
    ptr = active_pointer_path(common_git_dir)
    if ptr.exists():
        target = Path(ptr.read_text(encoding="utf-8").strip())
        m = re.match(r"^hive-(\d+)$", target.parent.name)
        if m:
            return int(m.group(1))
    raise HiveError(EXIT_ARG_SCHEMA, "缺少 --parent <N> 且未找到有效的 ACTIVE_CHARTER 指针")


def _require_parent(parent: int | None) -> int:
    if parent is None or not _is_strict_int(parent) or parent <= 0:
        raise HiveError(EXIT_ARG_SCHEMA, "必须提供正整数 --parent <N>")
    return parent


def _resolve_task_target(issue: int | None, whitelist_pr: int | None) -> tuple[str, str, int | None, int | None]:
    has_issue = issue is not None
    has_wl = whitelist_pr is not None
    if has_issue == has_wl:
        raise HiveError(EXIT_ARG_SCHEMA, "必须二选一指定 --issue <I> 或 --whitelist-pr <P>")
    if has_issue:
        assert issue is not None
        if not _is_strict_int(issue) or issue <= 0:
            raise HiveError(EXIT_ARG_SCHEMA, f"--issue 必须是正整数，收到：{issue}")
        return "child_issue", f"issue-{issue}", issue, None
    assert whitelist_pr is not None
    if not _is_strict_int(whitelist_pr) or whitelist_pr <= 0:
        raise HiveError(EXIT_ARG_SCHEMA, f"--whitelist-pr 必须是正整数，收到：{whitelist_pr}")
    return "whitelist_pr", f"pr-{whitelist_pr}", None, whitelist_pr


def _parse_csv_list(raw: str, name: str) -> list[str]:
    if not raw or not raw.strip():
        raise HiveError(EXIT_ARG_SCHEMA, f"{name} 不能为空")
    items = [part.strip() for part in raw.split(",")]
    if any(not item for item in items):
        raise HiveError(EXIT_ARG_SCHEMA, f"{name} 含空条目：{raw}")
    deduped: list[str] = []
    for item in items:
        if item not in deduped:
            deduped.append(item)
    return deduped


def _parse_csv_ints(raw: str, name: str) -> list[int]:
    items = _parse_csv_list(raw, name)
    out: list[int] = []
    for item in items:
        try:
            val = int(item)
        except ValueError as exc:
            raise HiveError(EXIT_ARG_SCHEMA, f"{name} 含非整数：{item}") from exc
        if val <= 0:
            raise HiveError(EXIT_ARG_SCHEMA, f"{name} 必须全为正整数：{val}")
        if val not in out:
            out.append(val)
    return out


def _empty_counts() -> dict[str, int]:
    return {"blocking": 0, "high": 0, "medium": 0, "low": 0, "pre_existing": 0}


def _recompute_counts_from_findings(findings: list[dict[str, Any]]) -> dict[str, int]:
    counts = _empty_counts()
    for f in findings:
        if f.get("pre_existing") is True:
            counts["pre_existing"] += 1
        else:
            sev = f.get("severity")
            if sev in SEVERITIES:
                counts[sev] += 1
    return counts


def _derive_merge_ready_counts(lanes: dict[str, Any]) -> dict[str, int]:
    total = _empty_counts()
    for lane_entry in lanes.values():
        if not isinstance(lane_entry, dict):
            raise HiveError(EXIT_GATE, "review_state.lanes 条目非对象（fail-closed）")
        lane_findings = lane_entry.get("findings")
        if not isinstance(lane_findings, list):
            raise HiveError(EXIT_GATE, "review_state.lanes 缺少有效 findings 数组（fail-closed）")
        c = _recompute_counts_from_findings(lane_findings)
        for k in total:
            total[k] += int(c.get(k, 0))
    return total


def _default_task(task_key: str, kind: str, issue: int | None, pr: int | None) -> dict[str, Any]:
    return {
        "schema": SCHEMA_VERSION,
        "task_key": task_key,
        "kind": kind,
        "issue": issue,
        "pr": pr,
        "branch": "",
        "worktree": "",
        "stage": "queued",
        "rewrite_epoch": 0,
        "rewrite_pending_review": False,
        "rewrite_excluded_shas": [],
        "review_state": {
            "pr": pr,
            "head_sha": "",
            "rewrite_epoch": 0,
            "round": 0,
            "required_lanes": [],
            "lanes": {},
        },
        "merge_ready_counts": _empty_counts(),
        "open_findings": [],
        "oscillation_warning": False,
        "verify_commands": [],
        "tabu": [],
        "relay_count": 0,
        "merge_checkpoint": {
            "merge_commit_sha": "",
            "child_synced": False,
            "parent_synced": False,
            "worktree_cleaned": False,
        },
        "updated_at": iso_now_z(),
    }


def _issue_ref_regex(num: int) -> re.Pattern[str]:
    return re.compile(rf"(?<![0-9A-Za-z_])#{num}(?![0-9])")


def _auto_close_regex(issue_num: int) -> re.Pattern[str]:
    return re.compile(
        rf"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s*(?:[A-Za-z0-9._-]+/[A-Za-z0-9._-]+)?#{issue_num}(?![0-9])",
        re.IGNORECASE,
    )


def _link_issue_regex(issue_num: int) -> re.Pattern[str]:
    return re.compile(rf"关联\s*issue\s*[：:]\s*#{issue_num}(?![0-9])", re.IGNORECASE)


def _origin_issue_regex(parent_num: int) -> re.Pattern[str]:
    return re.compile(rf"源自\s*[：:]\s*#{parent_num}(?![0-9])")


def _halt_charter_locked(
    common_git_dir: Path,
    parent: int,
    charter: dict[str, Any],
    reason: str,
    *,
    actor: str = "orchestrator",
) -> None:
    if not charter.get("halted"):
        charter["halted"] = True
        charter["halted_at"] = iso_now_z()
        charter["halted_reason"] = reason
    elif not charter.get("halted_reason"):
        charter["halted_reason"] = reason
    atomic_write_json(charter_path_for(common_git_dir, parent), charter)
    append_event(
        common_git_dir,
        parent,
        "charter_halt",
        f"parent-{parent}",
        parent,
        None,
        actor,
        {"reason": reason},
    )


def _scan_covering_locks(
    common_git_dir: Path,
    parent: int,
    *,
    issue: int | None = None,
    pr: int | None = None,
) -> None:
    for cp in _find_existing_charters(common_git_dir):
        if cp.parent.name == f"hive-{parent}":
            continue
        other = read_json_file(cp, error_code=EXIT_GATE)
        if not isinstance(other, dict):
            raise HiveError(EXIT_GATE, f"检测到损坏的宪章文件（fail-closed）：{cp}")
        scope_issues = other.get("scope_issues", [])
        unplanned_fix_prs = other.get("unplanned_fix_prs", [])
        if not isinstance(scope_issues, list) or not isinstance(unplanned_fix_prs, list):
            raise HiveError(EXIT_GATE, f"检测到损坏的宪章列表字段（fail-closed）：{cp}")
        covers = False
        if issue is not None and issue in scope_issues:
            covers = True
        if pr is not None and pr in unplanned_fix_prs:
            covers = True
        if covers and (other.get("revoked") is True or other.get("halted") is True):
            raise HiveError(
                EXIT_GATE,
                f"检测到覆盖目标的其它停机/撤权宪章（fail-closed）：{cp}",
            )


def _load_and_verify_lease_locked(
    common_git_dir: Path,
    parent: int,
    *,
    required_action: str | None = None,
    issue: int | None = None,
    pr: int | None = None,
    check_wall: bool = True,
) -> dict[str, Any]:
    cp = charter_path_for(common_git_dir, parent)
    if not cp.exists():
        raise HiveError(EXIT_GATE, f"未找到父单 #{parent} 的宪章（拒绝无宪章操作）：{cp}")
    charter = read_json_file(cp, error_code=EXIT_GATE)
    if not isinstance(charter, dict) or charter.get("schema") != SCHEMA_VERSION:
        raise HiveError(EXIT_GATE, f"宪章 Schema 无效：{cp}")
    _scan_covering_locks(common_git_dir, parent, issue=issue, pr=pr)
    if charter.get("revoked") is True:
        raise HiveError(
            EXIT_GATE,
            f"宪章已被撤权（{charter.get('revoked_at', '')}）：{charter.get('revoked_reason', '')}",
        )
    if charter.get("halted") is True:
        raise HiveError(
            EXIT_GATE,
            f"宪章已处于停机锁（{charter.get('halted_at', '')}）：{charter.get('halted_reason', '')}",
        )
    if check_wall:
        approved_dt = parse_iso_utc(str(charter.get("approved_at", "")))
        if approved_dt is None:
            raise HiveError(EXIT_GATE, "宪章 approved_at 缺失或格式非法（fail-closed）")
        budget = charter.get("budget", {})
        max_wall = budget.get("max_wall_minutes")
        if not isinstance(max_wall, (int, float)) or isinstance(max_wall, bool) or max_wall <= 0:
            raise HiveError(EXIT_GATE, "宪章 budget.max_wall_minutes 非法（fail-closed）")
        elapsed_min = (datetime.now(timezone.utc) - approved_dt).total_seconds() / 60.0
        if elapsed_min > float(max_wall):
            reason = f"墙钟预算超限：{elapsed_min:.2f}m > {max_wall}m"
            _halt_charter_locked(common_git_dir, parent, charter, reason, actor="orchestrator")
            raise HiveError(EXIT_GATE, f"已自动触发 charter halt：{reason}")
    if required_action is not None:
        allowed = charter.get("allowed_actions", [])
        if not isinstance(allowed, list) or required_action not in allowed:
            raise HiveError(EXIT_GATE, f"宪章未授权动作：{required_action}")
    return charter


def _sha_matches_any(sha: str, candidates: list[str]) -> bool:
    norm = sha.strip().lower()
    for c in candidates:
        cn = str(c).strip().lower()
        if not cn:
            continue
        if norm == cn:
            return True
        if len(norm) >= 7 and len(cn) >= 7 and (norm.startswith(cn) or cn.startswith(norm)):
            return True
    return False


def _load_task_or_fail(common_git_dir: Path, parent: int, task_key: str) -> dict[str, Any]:
    tp = task_path_for(common_git_dir, parent, task_key)
    if not tp.exists():
        raise HiveError(EXIT_GATE, f"任务记录不存在：{task_key}（请先执行 task upsert）")
    task = read_json_file(tp, error_code=EXIT_GATE)
    if not isinstance(task, dict) or task.get("schema") != SCHEMA_VERSION:
        raise HiveError(EXIT_GATE, f"任务记录 Schema 无效：{tp}")
    return task


def _remove_active_pointer_if_matches(common_git_dir: Path, parent: int) -> None:
    ptr = active_pointer_path(common_git_dir)
    if not ptr.exists():
        return
    try:
        content = ptr.read_text(encoding="utf-8").strip()
    except OSError:
        return
    expected = charter_path_for(common_git_dir, parent).resolve()
    if content and Path(content).resolve() == expected:
        try:
            ptr.unlink()
        except OSError:
            pass


# ---------------------------------------------------------------------------
# 子命令 1：charter
# ---------------------------------------------------------------------------

def cmd_charter_init(args: argparse.Namespace) -> dict[str, Any]:
    repo_path = Path(args.repo_path)
    common_git_dir = resolve_common_git_dir(repo_path)
    parent = _require_parent(args.parent)

    gh_repo = (args.gh_repo or "").strip()
    if not _validate_repo_slug(gh_repo):
        raise HiveError(
            EXIT_ARG_SCHEMA,
            f"charter init 的 --repo 必须为合法 owner/repo 格式（收到：{gh_repo}）；"
            "本地仓路径请放在子命令前的全局 --repo <path>",
        )
    base_branches = _parse_csv_list(args.base_branches, "--base-branches")
    scope_issues = _parse_csv_ints(args.issues, "--issues")
    quote = (args.quote or "").strip()
    if not quote:
        raise HiveError(EXIT_ARG_SCHEMA, "--quote 不能为空")

    if args.allowed_actions is None:
        allowed_actions = list(ALLOWED_ACTIONS_ALL)
    else:
        allowed_actions = _parse_csv_list(args.allowed_actions, "--allowed-actions")
        invalid = [a for a in allowed_actions if a not in ALLOWED_ACTIONS_ALL]
        if invalid:
            raise HiveError(
                EXIT_ARG_SCHEMA,
                f"非法 --allowed-actions：{','.join(invalid)}（合法值：{','.join(ALLOWED_ACTIONS_ALL)}）",
            )

    arbiter_cli = (args.arbiter_cli or "").strip()
    if arbiter_cli and arbiter_cli not in ARBITER_CLIS:
        raise HiveError(EXIT_ARG_SCHEMA, f"非法 --arbiter-cli：{arbiter_cli}")
    design_session_id = (args.design_session or "").strip()
    if design_session_id and not DESIGN_SESSION_RE.match(design_session_id):
        raise HiveError(EXIT_ARG_SCHEMA, f"非法 --design-session（禁止前导 '-' 或非法字符）：{design_session_id}")
    project_cwd = (args.project_cwd or "").strip()
    if project_cwd:
        pc_path = Path(project_cwd)
        if not pc_path.exists() or not pc_path.is_dir():
            raise HiveError(EXIT_ARG_SCHEMA, f"--project-cwd 不存在或不是目录：{project_cwd}")
        project_cwd = str(pc_path.resolve())

    if args.max_wall_minutes <= 0:
        raise HiveError(EXIT_ARG_SCHEMA, "--max-wall-minutes 必须 > 0")
    if args.max_unplanned_fix_prs < 0:
        raise HiveError(EXIT_ARG_SCHEMA, "--max-unplanned-fix-prs 必须 >= 0")
    if args.max_review_rounds < 1:
        raise HiveError(EXIT_ARG_SCHEMA, "--max-review-rounds 必须 >= 1")
    if args.max_rewrites < 0:
        raise HiveError(EXIT_ARG_SCHEMA, "--max-rewrites 必须 >= 0")

    sf = spec_flow_dir(common_git_dir)
    init_lock = sf / ".init.lock"
    with file_lock(init_lock):
        cp = charter_path_for(common_git_dir, parent)
        if cp.exists():
            raise HiveError(EXIT_GATE, f"父单 #{parent} 的宪章已存在，严禁覆写或洗白锁：{cp}")
        ptr = active_pointer_path(common_git_dir)
        if ptr.exists():
            target_str = ptr.read_text(encoding="utf-8").strip()
            if target_str and Path(target_str).exists():
                raise HiveError(EXIT_GATE, f"同仓已存在未清理的活动/停机宪章：{target_str}")
        existing = _find_existing_charters(common_git_dir)
        if existing:
            raise HiveError(EXIT_GATE, f"同仓已存在未清理宪章：{existing[0]}")

        hd = hive_dir_for(common_git_dir, parent)
        created_hive_dir = not hd.exists()
        try:
            with file_lock(hd / ".lock"):
                (hd / "tasks").mkdir(parents=True, exist_ok=True)
                charter = {
                    "schema": SCHEMA_VERSION,
                    "parent_issue": parent,
                    "repo": gh_repo,
                    "orchestrator_client": (args.orchestrator_client or "").strip() or os.environ.get("HIVE_CLIENT", "cli"),
                    "orchestrator_session_id": (args.orchestrator_session_id or "").strip() or os.environ.get("HIVE_SESSION_ID", ""),
                    "approved_by_user_quote": quote,
                    "approved_at": iso_now_z(),
                    "allowed_base_branches": base_branches,
                    "scope_issues": scope_issues,
                    "unplanned_fix_prs": [],
                    "allowed_actions": allowed_actions,
                    "forbidden_redlines": list(DEFAULT_FORBIDDEN_REDLINES),
                    "arbiter": {
                        "enabled": bool(arbiter_cli),
                        "cli": arbiter_cli,
                        "design_session_id": design_session_id,
                        "readonly": True,
                        "fork_session": (False if arbiter_cli == "agy" else (not args.no_fork_session)) if arbiter_cli else False,
                        "project_cwd": project_cwd,
                    },
                    "budget": {
                        "max_wall_minutes": int(args.max_wall_minutes),
                        "max_unplanned_fix_prs": int(args.max_unplanned_fix_prs),
                        "max_review_rounds": int(args.max_review_rounds),
                        "max_rewrites": int(args.max_rewrites),
                    },
                    "revoked": False,
                    "revoked_at": "",
                    "revoked_reason": "",
                    "halted": False,
                    "halted_at": "",
                    "halted_reason": "",
                }
                comment_body = "\n".join(
                    [
                        f"## [hive-charter] 父单 #{parent} 交付宪章已签署",
                        f"- 仓库：`{gh_repo}`",
                        f"- 目标分支：`{', '.join(base_branches)}`",
                        f"- 授权子单：`{', '.join(f'#{i}' for i in scope_issues)}`",
                        f"- 授权动作：`{', '.join(allowed_actions)}`",
                        f"- 裁决官：`{arbiter_cli or 'disabled'}`（只读={True}，设计会话=`{(args.design_session or '').strip() or 'none'}`）",
                        f"- 预算：`max_wall_minutes={args.max_wall_minutes}`, `max_unplanned_fix_prs={args.max_unplanned_fix_prs}`, `max_review_rounds={args.max_review_rounds}`, `max_rewrites={args.max_rewrites}`",
                        f"- 签署时间：`{charter['approved_at']}`",
                        f"- 用户原话：{quote}",
                    ]
                )
                comment_url = _require_gh_ok(
                    ["issue", "comment", str(parent), "--repo", gh_repo, "--body", comment_body],
                    cwd=repo_path,
                    action="gh issue comment（宪章首评）",
                ).strip()
                # 首评成功后再落盘宪章，避免外部失败留下死锁目录
                atomic_write_json(cp, charter)
                atomic_write_text(ptr, f"{cp.resolve()}\n")
                append_event(
                    common_git_dir,
                    parent,
                    "charter_init",
                    f"parent-{parent}",
                    parent,
                    None,
                    "user",
                    {"comment_url": comment_url, "scope_issues": scope_issues, "allowed_actions": allowed_actions},
                )
        except HiveError:
            if created_hive_dir and not cp.exists() and hd.exists():
                shutil.rmtree(hd, ignore_errors=True)
            raise
    return {
        "ok": True,
        "command": "charter init",
        "parent_issue": parent,
        "charter_path": str(cp),
        "comment_url": comment_url,
        "charter": charter,
    }


def cmd_charter_status(args: argparse.Namespace) -> dict[str, Any]:
    common_git_dir = resolve_common_git_dir(Path(args.repo_path))
    parent = _resolve_parent_optional(common_git_dir, args.parent)
    cp = charter_path_for(common_git_dir, parent)
    if not cp.exists():
        raise HiveError(EXIT_GATE, f"未找到父单 #{parent} 的宪章：{cp}")
    with file_lock(hive_dir_for(common_git_dir, parent) / ".lock", shared=True):
        charter = read_json_file(cp, error_code=EXIT_GATE)
        tasks_dir = hive_dir_for(common_git_dir, parent) / "tasks"
        tasks: list[dict[str, Any]] = []
        if tasks_dir.exists():
            for tp in sorted(tasks_dir.glob("*.json")):
                t = read_json_file(tp, error_code=EXIT_GATE)
                if isinstance(t, dict):
                    tasks.append(t)
    approved_dt = parse_iso_utc(str(charter.get("approved_at", "")))
    elapsed = (
        round((datetime.now(timezone.utc) - approved_dt).total_seconds() / 60.0, 2)
        if approved_dt is not None
        else None
    )
    max_wall = charter.get("budget", {}).get("max_wall_minutes")
    return {
        "ok": True,
        "command": "charter status",
        "parent_issue": parent,
        "charter_path": str(cp),
        "wall_minutes_elapsed": elapsed,
        "wall_expired": bool(elapsed is not None and isinstance(max_wall, (int, float)) and elapsed > max_wall),
        "charter": charter,
        "tasks": [
            {
                "task_key": t.get("task_key"),
                "kind": t.get("kind"),
                "issue": t.get("issue"),
                "pr": t.get("pr"),
                "stage": t.get("stage"),
                "rewrite_epoch": t.get("rewrite_epoch"),
                "rewrite_pending_review": t.get("rewrite_pending_review"),
                "merge_ready_counts": t.get("merge_ready_counts"),
            }
            for t in tasks
        ],
    }


def cmd_charter_revoke(args: argparse.Namespace) -> dict[str, Any]:
    common_git_dir = resolve_common_git_dir(Path(args.repo_path))
    parent = _resolve_parent_optional(common_git_dir, args.parent)
    reason = (args.reason or "").strip()
    if not reason:
        raise HiveError(EXIT_ARG_SCHEMA, "--reason 不能为空")
    cp = charter_path_for(common_git_dir, parent)
    if not cp.exists():
        raise HiveError(EXIT_GATE, f"未找到父单 #{parent} 的宪章：{cp}")
    with file_lock(hive_dir_for(common_git_dir, parent) / ".lock"):
        if not cp.exists():
            raise HiveError(EXIT_GATE, f"未找到父单 #{parent} 的宪章：{cp}")
        charter = read_json_file(cp, error_code=EXIT_GATE)
        if not charter.get("revoked"):
            charter["revoked"] = True
            charter["revoked_at"] = iso_now_z()
            charter["revoked_reason"] = reason
        elif not charter.get("revoked_reason"):
            charter["revoked_reason"] = reason
        atomic_write_json(cp, charter)
        append_event(
            common_git_dir,
            parent,
            "charter_revoke",
            f"parent-{parent}",
            parent,
            None,
            "user",
            {"reason": reason},
        )
    return {"ok": True, "command": "charter revoke", "parent_issue": parent, "charter": charter}


def cmd_charter_halt(args: argparse.Namespace) -> dict[str, Any]:
    common_git_dir = resolve_common_git_dir(Path(args.repo_path))
    parent = _resolve_parent_optional(common_git_dir, args.parent)
    reason = (args.reason or "").strip()
    if not reason:
        raise HiveError(EXIT_ARG_SCHEMA, "--reason 不能为空")
    cp = charter_path_for(common_git_dir, parent)
    if not cp.exists():
        raise HiveError(EXIT_GATE, f"未找到父单 #{parent} 的宪章：{cp}")
    with file_lock(hive_dir_for(common_git_dir, parent) / ".lock"):
        if not cp.exists():
            raise HiveError(EXIT_GATE, f"未找到父单 #{parent} 的宪章：{cp}")
        charter = read_json_file(cp, error_code=EXIT_GATE)
        _halt_charter_locked(common_git_dir, parent, charter, reason, actor="orchestrator")
    return {"ok": True, "command": "charter halt", "parent_issue": parent, "charter": charter}


def _parse_comment_url(url: str) -> tuple[str, int | None, int]:
    s = url.strip()
    m_html = COMMENT_HTML_URL_RE.match(s)
    if m_html:
        return m_html.group(1), int(m_html.group(2)), int(m_html.group(3))
    m_api = COMMENT_API_URL_RE.match(s)
    if m_api:
        return m_api.group(1), None, int(m_api.group(2))
    raise HiveError(EXIT_ARG_SCHEMA, f"非法 --proof-comment-url 格式：{url}")


def cmd_charter_resume(args: argparse.Namespace) -> dict[str, Any]:
    repo_path = Path(args.repo_path)
    common_git_dir = resolve_common_git_dir(repo_path)
    parent = _resolve_parent_optional(common_git_dir, args.parent)
    url = (args.proof_comment_url or "").strip()
    nonce_file = (args.proof_nonce_file or "").strip()
    if bool(url) == bool(nonce_file):
        raise HiveError(EXIT_ARG_SCHEMA, "必须二选一指定 --proof-comment-url 或 --proof-nonce-file")
    parsed_url = _parse_comment_url(url) if url else None

    cp = charter_path_for(common_git_dir, parent)
    if not cp.exists():
        raise HiveError(EXIT_GATE, f"未找到父单 #{parent} 的宪章：{cp}")

    with file_lock(hive_dir_for(common_git_dir, parent) / ".lock"):
        if not cp.exists():
            raise HiveError(EXIT_GATE, f"未找到父单 #{parent} 的宪章：{cp}")
        charter = read_json_file(cp, error_code=EXIT_GATE)
        if not charter.get("revoked") and not charter.get("halted"):
            raise HiveError(EXIT_GATE, "当前宪章未处于撤权或停机状态，拒绝无意义 resume")

        lock_times: list[datetime] = []
        if charter.get("revoked"):
            dt = parse_iso_utc(str(charter.get("revoked_at", "")))
            if dt is None:
                raise HiveError(EXIT_GATE, "宪章 revoked_at 缺失或格式非法（fail-closed）")
            lock_times.append(dt)
        if charter.get("halted"):
            dt = parse_iso_utc(str(charter.get("halted_at", "")))
            if dt is None:
                raise HiveError(EXIT_GATE, "宪章 halted_at 缺失或格式非法（fail-closed）")
            lock_times.append(dt)
        if not lock_times:
            raise HiveError(EXIT_GATE, "宪章停机/撤权时间戳缺失（fail-closed）")
        lock_since = max(lock_times)

        proof_detail: dict[str, Any] = {}
        if parsed_url is not None:
            slug, issue_num, comment_id = parsed_url
            if slug != charter.get("repo"):
                raise HiveError(EXIT_GATE, f"凭证评论仓库 {slug} 与宪章仓库 {charter.get('repo')} 不匹配")
            if issue_num is not None and issue_num != parent:
                raise HiveError(EXIT_GATE, f"凭证评论父单 #{issue_num} 与目标父单 #{parent} 不匹配")
            comment = _require_gh_json(
                ["api", f"repos/{slug}/issues/comments/{comment_id}"],
                cwd=repo_path,
                action="gh api（读取恢复凭证评论）",
            )
            if not isinstance(comment, dict):
                raise HiveError(EXIT_EXTERNAL, "gh api 返回的评论对象非 JSON dict")
            issue_url = str(comment.get("issue_url", "")).strip().rstrip("/")
            expected_issue_url = f"https://api.github.com/repos/{slug}/issues/{parent}"
            if not issue_url or issue_url.lower() != expected_issue_url.lower():
                raise HiveError(
                    EXIT_GATE,
                    f"凭证评论 issue_url 不匹配（期望 {expected_issue_url}，收到 {issue_url or '<空>'}）",
                )
            created_at = parse_iso_utc(str(comment.get("created_at", "")))
            if created_at is None or created_at <= lock_since:
                raise HiveError(
                    EXIT_GATE,
                    f"凭证评论时间（{comment.get('created_at', '')}）必须严格晚于锁定时间（{lock_since.isoformat()}）",
                )
            user = comment.get("user") if isinstance(comment.get("user"), dict) else {}
            user_type = str(user.get("type", "")).strip().lower()
            user_login = str(user.get("login", "")).strip()
            if user_type != "user" or not user_login or user_login.lower().endswith("[bot]"):
                raise HiveError(
                    EXIT_GATE,
                    f"凭证评论作者非法或非人类 User：{user_login or '<空>'}（type={user_type or '<空>'}）",
                )
            proof_detail = {
                "proof_type": "comment_url",
                "comment_id": comment_id,
                "author": user_login,
                "created_at": str(comment.get("created_at", "")),
            }
        else:
            sf_root = spec_flow_dir(common_git_dir).resolve()
            nonces_dir = sf_root / "nonces"
            nf_raw = Path(nonce_file)
            nf_abs = nf_raw if nf_raw.is_absolute() else (Path.cwd() / nf_raw)
            if (
                nf_raw.name in ("", ".", "..")
                or nf_raw.name in BLACKBOARD_CONTROL_FILES
                or nf_raw.suffix != ".nonce"
                or ".." in nf_raw.parts
            ):
                raise HiveError(
                    EXIT_GATE,
                    f"非法 nonce 文件（须为白名单目录下 .nonce 后缀且禁止 '..' 与控制文件）：{nonce_file}",
                )
            if nf_abs.parent.is_symlink():
                raise HiveError(EXIT_GATE, f"nonce 父目录不得为符号链接（拒绝路径穿越）：{nonce_file}")
            nf_parent = nf_abs.parent.resolve()
            if nf_parent == nonces_dir and nonces_dir.is_symlink():
                raise HiveError(EXIT_GATE, f"nonces 目录不得为符号链接：{nonce_file}")
            if nf_parent not in (sf_root, nonces_dir):
                raise HiveError(
                    EXIT_GATE,
                    f"nonce 文件必须直放于 {sf_root} 或 {nonces_dir} 下（禁止 hive-*/archived/子目录）：{nonce_file}",
                )
            nf_candidate = nf_parent / nf_raw.name

            # 拒绝符号链接与非普通文件（不先 resolve 叶子节点以免绕过 O_NOFOLLOW，加 O_NONBLOCK 防 FIFO 挂起）
            try:
                chk_fd = os.open(str(nf_candidate), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            except OSError as exc:
                raise HiveError(EXIT_GATE, f"nonce 文件不可读或为符号链接（拒绝恢复）：{nonce_file}（{exc}）") from exc
            try:
                st_info = os.fstat(chk_fd)
                if not stat.S_ISREG(st_info.st_mode):
                    raise HiveError(EXIT_GATE, f"nonce 路径非普通文件（拒绝恢复）：{nonce_file}")
            finally:
                os.close(chk_fd)

            consumed_tmp = nf_parent / f".consumed-{os.getpid()}-{int(datetime.now(timezone.utc).timestamp() * 1_000_000)}.tmp"
            try:
                os.replace(nf_candidate, consumed_tmp)
            except OSError as exc:
                raise HiveError(EXIT_GATE, f"原子消费 nonce 文件失败：{exc}") from exc

            try:
                r_fd = os.open(str(consumed_tmp), os.O_RDONLY | os.O_NOFOLLOW)
                try:
                    if not stat.S_ISREG(os.fstat(r_fd).st_mode):
                        raise HiveError(EXIT_GATE, "消费后 nonce 非普通文件")
                    with os.fdopen(r_fd, "r", encoding="utf-8") as rf:
                        r_fd = -1
                        raw_nonce = rf.read().strip()
                finally:
                    if r_fd >= 0:
                        os.close(r_fd)
            finally:
                try:
                    os.unlink(consumed_tmp)
                except OSError:
                    pass

            if not raw_nonce:
                raise HiveError(EXIT_GATE, f"一次性人工 nonce 文件为空：{nonce_file}")
            digest = hashlib.sha256(raw_nonce.encode("utf-8")).hexdigest()
            consumed = set(str(x) for x in charter.get("consumed_nonces", []) if isinstance(x, str))
            for ev in read_events(common_git_dir, parent):
                if ev.get("event") == "charter_resumed" and isinstance(ev.get("detail"), dict):
                    prev_h = ev["detail"].get("nonce_sha256")
                    if isinstance(prev_h, str) and prev_h:
                        consumed.add(prev_h)
            if digest in consumed:
                raise HiveError(EXIT_GATE, "该 nonce 已被消费，拒绝重放")
            consumed_list = list(charter.get("consumed_nonces", [])) if isinstance(charter.get("consumed_nonces"), list) else []
            consumed_list.append(digest)
            charter["consumed_nonces"] = consumed_list
            proof_detail = {
                "proof_type": "nonce_file",
                "nonce_sha256": digest,
                "nonce_sha256_prefix": digest[:12],
            }

        charter["revoked"] = False
        charter["revoked_at"] = ""
        charter["revoked_reason"] = ""
        charter["halted"] = False
        charter["halted_at"] = ""
        charter["halted_reason"] = ""
        atomic_write_json(cp, charter)
        append_event(
            common_git_dir,
            parent,
            "charter_resumed",
            f"parent-{parent}",
            parent,
            None,
            "user",
            proof_detail,
        )
    return {
        "ok": True,
        "command": "charter resume",
        "parent_issue": parent,
        "proof": proof_detail,
        "charter": charter,
    }


def cmd_charter_clear(args: argparse.Namespace) -> dict[str, Any]:
    common_git_dir = resolve_common_git_dir(Path(args.repo_path))
    parent = _resolve_parent_optional(common_git_dir, args.parent)
    abandon = bool(args.abandon)
    reason = (args.reason or "").strip()
    if abandon and not reason:
        raise HiveError(EXIT_ARG_SCHEMA, "--abandon 必须提供非空 --reason")

    sf = spec_flow_dir(common_git_dir)
    hd = hive_dir_for(common_git_dir, parent)
    cp = charter_path_for(common_git_dir, parent)
    if not cp.exists():
        raise HiveError(EXIT_GATE, f"未找到父单 #{parent} 的宪章：{cp}")
    with file_lock(sf / ".init.lock"):
        if not cp.exists():
            raise HiveError(EXIT_GATE, f"未找到父单 #{parent} 的宪章：{cp}")
        if abandon:
            with file_lock(hd / ".lock"):
                if not cp.exists():
                    raise HiveError(EXIT_GATE, f"未找到父单 #{parent} 的宪章：{cp}")
                append_event(
                    common_git_dir,
                    parent,
                    "charter_abandoned",
                    f"parent-{parent}",
                    parent,
                    None,
                    "user",
                    {"reason": reason},
                )
                archived_root = sf / "archived"
                archived_root.mkdir(parents=True, exist_ok=True)
                stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
                dest = archived_root / f"hive-{parent}-{stamp}"
                idx = 1
                while dest.exists():
                    idx += 1
                    dest = archived_root / f"hive-{parent}-{stamp}-{idx}"
                _remove_active_pointer_if_matches(common_git_dir, parent)
                shutil.move(str(hd), str(dest))
            return {
                "ok": True,
                "command": "charter clear",
                "mode": "abandon",
                "parent_issue": parent,
                "archived_path": str(dest),
            }

        with file_lock(hd / ".lock"):
            if not cp.exists():
                raise HiveError(EXIT_GATE, f"未找到父单 #{parent} 的宪章：{cp}")
            charter = read_json_file(cp, error_code=EXIT_GATE)
            scope_issues = charter.get("scope_issues", [])
            unfinished: list[str] = []
            for iss in scope_issues:
                tp = task_path_for(common_git_dir, parent, f"issue-{iss}")
                if not tp.exists():
                    unfinished.append(f"issue-{iss}:missing")
                    continue
                t = read_json_file(tp, error_code=EXIT_GATE)
                st = t.get("stage", "")
                if st not in CLEAR_DONE_STAGES:
                    unfinished.append(f"issue-{iss}:{st}")
            if unfinished:
                raise HiveError(
                    EXIT_GATE,
                    f"scope_issues 尚未全部落于 {{merged, cancelled}}，拒绝 clear：{', '.join(unfinished)}",
                )
            append_event(
                common_git_dir,
                parent,
                "charter_cleared",
                f"parent-{parent}",
                parent,
                None,
                "orchestrator",
                {"scope_issues": scope_issues},
            )
            _remove_active_pointer_if_matches(common_git_dir, parent)
            shutil.rmtree(hd)
    return {
        "ok": True,
        "command": "charter clear",
        "mode": "clear",
        "parent_issue": parent,
    }


# ---------------------------------------------------------------------------
# 子命令 2：task
# ---------------------------------------------------------------------------

def cmd_task_upsert(args: argparse.Namespace) -> dict[str, Any]:
    common_git_dir = resolve_common_git_dir(Path(args.repo_path))
    parent = _require_parent(args.parent)
    kind, task_key, issue, wl_pr = _resolve_task_target(args.issue, args.whitelist_pr)

    if args.stage is not None and args.stage not in TASK_STAGES:
        raise HiveError(
            EXIT_ARG_SCHEMA,
            f"非法 --stage：{args.stage}（合法值：{','.join(TASK_STAGES)}）",
        )
    if args.pr is not None and (not _is_strict_int(args.pr) or args.pr <= 0):
        raise HiveError(EXIT_ARG_SCHEMA, f"--pr 必须是正整数：{args.pr}")
    if kind == "whitelist_pr" and args.pr is not None and args.pr != wl_pr:
        raise HiveError(EXIT_ARG_SCHEMA, f"--whitelist-pr ({wl_pr}) 与 --pr ({args.pr}) 不一致")

    hd = hive_dir_for(common_git_dir, parent)
    if not charter_path_for(common_git_dir, parent).exists():
        raise HiveError(EXIT_GATE, f"未找到父单 #{parent} 的宪章（拒绝无宪章操作）")

    with file_lock(hd / ".lock"):
        charter = _load_and_verify_lease_locked(
            common_git_dir,
            parent,
            issue=issue,
            pr=wl_pr if wl_pr is not None else args.pr,
            check_wall=True,
        )
        if kind == "child_issue":
            if issue not in charter.get("scope_issues", []):
                raise HiveError(
                    EXIT_GATE,
                    f"子单 #{issue} 越出宪章 scope_issues {charter.get('scope_issues', [])}",
                )
            if args.stage in DISPATCH_STAGES:
                if "dispatch_issue" not in charter.get("allowed_actions", []):
                    raise HiveError(
                        EXIT_GATE,
                        f"宪章未授权 dispatch_issue，禁止置子单 #{issue} 为 stage={args.stage}",
                    )

        tp = task_path_for(common_git_dir, parent, task_key)
        if tp.exists():
            task = read_json_file(tp, error_code=EXIT_GATE)
        else:
            task = _default_task(task_key, kind, issue, wl_pr)

        if kind == "whitelist_pr":
            task["pr"] = wl_pr
        elif args.pr is not None:
            task["pr"] = args.pr
        if args.branch is not None:
            task["branch"] = args.branch.strip()
        if args.worktree is not None:
            wt_raw = args.worktree.strip()
            task["worktree"] = str(Path(wt_raw).resolve()) if wt_raw else ""
        if args.stage is not None:
            task["stage"] = args.stage
        for t_item in args.add_tabu or []:
            val = t_item.strip()
            if val and val not in task["tabu"]:
                task["tabu"].append(val)
        for v_item in args.verify_cmd or []:
            val = v_item.strip()
            if val and val not in task["verify_commands"]:
                task["verify_commands"].append(val)
        task["updated_at"] = iso_now_z()

        atomic_write_json(tp, task)
        append_event(
            common_git_dir,
            parent,
            "task_upsert",
            task_key,
            issue,
            task.get("pr"),
            "orchestrator",
            {"stage": task["stage"], "branch": task["branch"], "worktree": task["worktree"]},
        )
    return {"ok": True, "command": "task upsert", "task_key": task_key, "task": task}


def cmd_task_mark_rewrite(args: argparse.Namespace) -> dict[str, Any]:
    common_git_dir = resolve_common_git_dir(Path(args.repo_path))
    parent = _require_parent(args.parent)
    kind, task_key, issue, wl_pr = _resolve_task_target(args.issue, args.whitelist_pr)
    base_sha = (args.base_sha or "").strip()
    reason = (args.reason or "").strip()
    if not base_sha or not SHA_RE.match(base_sha):
        raise HiveError(EXIT_ARG_SCHEMA, f"非法 --base-sha：{base_sha}")
    if not reason:
        raise HiveError(EXIT_ARG_SCHEMA, "--reason 不能为空")

    hd = hive_dir_for(common_git_dir, parent)
    if not charter_path_for(common_git_dir, parent).exists():
        raise HiveError(EXIT_GATE, f"未找到父单 #{parent} 的宪章（拒绝无宪章操作）")

    with file_lock(hd / ".lock"):
        charter = _load_and_verify_lease_locked(
            common_git_dir, parent, issue=issue, pr=wl_pr, check_wall=True
        )
        if kind == "child_issue" and issue not in charter.get("scope_issues", []):
            raise HiveError(EXIT_GATE, f"子单 #{issue} 越出宪章 scope_issues")
        task = _load_task_or_fail(common_git_dir, parent, task_key)
        max_rewrites = int(charter.get("budget", {}).get("max_rewrites", 0))
        cur_epoch = int(task.get("rewrite_epoch", 0))
        if cur_epoch >= max_rewrites:
            raise HiveError(
                EXIT_GATE,
                f"重画次数已达预算上限（rewrite_epoch={cur_epoch} >= max_rewrites={max_rewrites}）",
            )
        new_epoch = cur_epoch + 1
        task["rewrite_epoch"] = new_epoch
        excluded = list(task.get("rewrite_excluded_shas", []))
        if not _sha_matches_any(base_sha, excluded):
            excluded.append(base_sha)
        task["rewrite_excluded_shas"] = excluded
        task["review_state"] = {
            "pr": task.get("pr"),
            "head_sha": "",
            "rewrite_epoch": new_epoch,
            "round": 0,
            "required_lanes": [],
            "lanes": {},
        }
        task["merge_ready_counts"] = _empty_counts()
        # 保留 open_findings 供紧随其后的 report --relay-task 抽取给新分身
        task["rewrite_pending_review"] = True
        task["stage"] = "rewrite"
        task["updated_at"] = iso_now_z()

        atomic_write_json(task_path_for(common_git_dir, parent, task_key), task)
        append_event(
            common_git_dir,
            parent,
            "rewrite_marked",
            task_key,
            issue,
            task.get("pr"),
            "orchestrator",
            {"base_sha": base_sha, "reason": reason, "rewrite_epoch": new_epoch},
        )
    return {"ok": True, "command": "task mark-rewrite", "task_key": task_key, "task": task}


# ---------------------------------------------------------------------------
# 子命令 3：record-review
# ---------------------------------------------------------------------------

def _validate_report_json(
    report: Any,
    *,
    kind: str,
    issue: int | None,
    pr: int,
    lane: str,
    tier: str,
    round_num: int,
    head_sha: str,
) -> tuple[list[dict[str, Any]], str]:
    if not isinstance(report, dict):
        raise HiveError(EXIT_ARG_SCHEMA, "--report-json 顶层必须是 JSON 对象")
    if report.get("schema") != SCHEMA_VERSION:
        raise HiveError(EXIT_ARG_SCHEMA, f"--report-json schema 必须为 {SCHEMA_VERSION}")
    if not _is_strict_int(report.get("pr")) or report.get("pr") != pr:
        raise HiveError(EXIT_ARG_SCHEMA, f"--report-json pr ({report.get('pr')}) 与 --pr ({pr}) 不一致")
    if report.get("lane") != lane:
        raise HiveError(EXIT_ARG_SCHEMA, f"--report-json lane ({report.get('lane')}) 与 --lane ({lane}) 不一致")
    if report.get("tier") != tier:
        raise HiveError(EXIT_ARG_SCHEMA, f"--report-json tier ({report.get('tier')}) 与 --tier ({tier}) 不一致")
    if not _is_strict_int(report.get("round")) or report.get("round") != round_num:
        raise HiveError(EXIT_ARG_SCHEMA, f"--report-json round ({report.get('round')}) 与 --round ({round_num}) 不一致")
    r_sha = report.get("head_sha")
    if not isinstance(r_sha, str) or r_sha.strip().lower() != head_sha.lower():
        raise HiveError(EXIT_ARG_SCHEMA, f"--report-json head_sha ({r_sha}) 与 --head-sha ({head_sha}) 不一致")
    if kind == "child_issue" and "issue" in report:
        if not _is_strict_int(report.get("issue")) or report.get("issue") != issue:
            raise HiveError(EXIT_ARG_SCHEMA, f"--report-json issue ({report.get('issue')}) 与 --issue ({issue}) 不一致")
    findings = report.get("findings")
    if not isinstance(findings, list):
        raise HiveError(EXIT_ARG_SCHEMA, "--report-json findings 必须是数组")
    markdown_body = report.get("markdown_body")
    if not isinstance(markdown_body, str) or not markdown_body.strip():
        raise HiveError(EXIT_ARG_SCHEMA, "--report-json markdown_body 必须是非空字符串")

    normalized: list[dict[str, Any]] = []
    for idx, f in enumerate(findings):
        if not isinstance(f, dict):
            raise HiveError(EXIT_ARG_SCHEMA, f"findings[{idx}] 必须是对象")
        sev = f.get("severity")
        if sev not in SEVERITIES:
            raise HiveError(EXIT_ARG_SCHEMA, f"findings[{idx}].severity 非法：{sev}")
        pre_ex = f.get("pre_existing", False)
        if not isinstance(pre_ex, bool):
            raise HiveError(EXIT_ARG_SCHEMA, f"findings[{idx}].pre_existing 必须是布尔值")
        intro = f.get("introduced_by_rework", False)
        if not isinstance(intro, bool):
            raise HiveError(EXIT_ARG_SCHEMA, f"findings[{idx}].introduced_by_rework 必须是布尔值")
        ev = f.get("evidence_path", "")
        if ev is None:
            ev = ""
        if not isinstance(ev, str):
            raise HiveError(EXIT_ARG_SCHEMA, f"findings[{idx}].evidence_path 必须是字符串")
        if not pre_ex and sev in ("blocking", "high") and not ev.strip():
            raise HiveError(
                EXIT_ARG_SCHEMA,
                f"findings[{idx}] 为非存量 {sev} 发现，缺少非空 evidence_path",
            )
        normalized.append(
            {
                "id": str(f.get("id", "")),
                "severity": sev,
                "file": str(f.get("file", "")),
                "line": int(f.get("line", 0)) if _is_strict_int(f.get("line", 0)) else 0,
                "module": str(f.get("module", "")),
                "summary": str(f.get("summary", "")),
                "evidence_path": ev.strip(),
                "pre_existing": pre_ex,
                "introduced_by_rework": intro,
            }
        )
    return normalized, markdown_body


def cmd_record_review(args: argparse.Namespace) -> dict[str, Any]:
    repo_path = Path(args.repo_path)
    common_git_dir = resolve_common_git_dir(repo_path)
    parent = _require_parent(args.parent)
    kind, task_key, issue, wl_pr = _resolve_task_target(args.issue, args.whitelist_pr)
    pr = args.pr
    if not _is_strict_int(pr) or pr <= 0:
        raise HiveError(EXIT_ARG_SCHEMA, f"--pr 必须是正整数：{pr}")
    if kind == "whitelist_pr" and pr != wl_pr:
        raise HiveError(EXIT_ARG_SCHEMA, f"--whitelist-pr ({wl_pr}) 与 --pr ({pr}) 不一致")
    lane = args.lane
    tier = args.tier
    round_num = args.round
    head_sha = (args.head_sha or "").strip()
    if lane not in LANES:
        raise HiveError(EXIT_ARG_SCHEMA, f"非法 --lane：{lane}")
    if tier not in TIERS:
        raise HiveError(EXIT_ARG_SCHEMA, f"非法 --tier：{tier}")
    if tier == "heavy" and lane == "single":
        raise HiveError(EXIT_ARG_SCHEMA, "tier=heavy 强制要求双路 lane（A 或 B），禁止 single")
    if round_num not in ROUNDS:
        raise HiveError(EXIT_ARG_SCHEMA, f"非法 --round：{round_num}")
    if not SHA_RE.match(head_sha):
        raise HiveError(EXIT_ARG_SCHEMA, f"非法 --head-sha：{head_sha}")

    report_path = Path(args.report_json)
    if not report_path.exists() or not report_path.is_file():
        raise HiveError(EXIT_ARG_SCHEMA, f"--report-json 不存在：{report_path}")
    report = read_json_file(report_path, error_code=EXIT_ARG_SCHEMA)
    findings, markdown_body = _validate_report_json(
        report,
        kind=kind,
        issue=issue,
        pr=pr,
        lane=lane,
        tier=tier,
        round_num=round_num,
        head_sha=head_sha,
    )
    # 始终由脚本从 findings[] 重算，忽略任何手填 counts
    counts = _recompute_counts_from_findings(findings)

    hd = hive_dir_for(common_git_dir, parent)
    if not charter_path_for(common_git_dir, parent).exists():
        raise HiveError(EXIT_GATE, f"未找到父单 #{parent} 的宪章（拒绝无宪章操作）")

    with file_lock(hd / ".lock"):
        charter = _load_and_verify_lease_locked(
            common_git_dir,
            parent,
            required_action="dispatch_review",
            issue=issue,
            pr=pr,
            check_wall=True,
        )
        if kind == "child_issue" and issue not in charter.get("scope_issues", []):
            raise HiveError(EXIT_GATE, f"子单 #{issue} 越出宪章 scope_issues")
        max_rounds = int(charter.get("budget", {}).get("max_review_rounds", 3))
        if round_num > max_rounds:
            raise HiveError(
                EXIT_GATE,
                f"审核轮次超出宪章预算（round={round_num} > max_review_rounds={max_rounds}）",
            )
        task = _load_task_or_fail(common_git_dir, parent, task_key)
        if task.get("pr") is not None and int(task["pr"]) != pr:
            raise HiveError(EXIT_GATE, f"任务 {task_key} 已绑定 PR #{task['pr']}，与 --pr #{pr} 不一致")
        excluded = task.get("rewrite_excluded_shas", [])
        if _sha_matches_any(head_sha, excluded):
            raise HiveError(EXIT_GATE, f"head_sha {head_sha} 位于 rewrite_excluded_shas，拒绝重放旧报告")

        epoch = int(task.get("rewrite_epoch", 0))
        cur_rs = task.get("review_state", {}) if isinstance(task.get("review_state"), dict) else {}
        cur_pr = cur_rs.get("pr")
        cur_sha = str(cur_rs.get("head_sha", "")).strip()
        cur_epoch = cur_rs.get("rewrite_epoch", -1)
        cur_round = cur_rs.get("round", 0)
        cur_req = cur_rs.get("required_lanes", []) if isinstance(cur_rs.get("required_lanes"), list) else []
        cur_lanes = cur_rs.get("lanes", {}) if isinstance(cur_rs.get("lanes"), dict) else {}
        same_sha_epoch_pr = (
            bool(cur_sha)
            and _is_strict_int(cur_pr)
            and cur_pr == pr
            and cur_sha.lower() == head_sha.lower()
            and _is_strict_int(cur_epoch)
            and cur_epoch == epoch
        )
        same_bucket = same_sha_epoch_pr and _is_strict_int(cur_round) and cur_round == round_num
        if same_bucket and lane in cur_lanes:
            raise HiveError(
                EXIT_GATE,
                f"同桶（PR #{pr}/SHA {head_sha}/Epoch {epoch}/Round {round_num}）已存在 Lane {lane}，拒绝静默覆写",
            )
        if same_sha_epoch_pr:
            if _is_strict_int(cur_round) and round_num < cur_round:
                raise HiveError(EXIT_GATE, f"同 SHA 轮次倒退（{round_num} < {cur_round}），拒绝覆写")
            if set(cur_req) == {"A", "B"} and (tier == "light" or lane == "single"):
                raise HiveError(EXIT_GATE, "同 SHA 已开启 heavy 双路审核，禁止降档为 light/single")
            if _is_strict_int(cur_round) and round_num > cur_round and cur_lanes:
                cur_counts = _derive_merge_ready_counts(cur_lanes)
                if cur_counts["blocking"] > 0 or cur_counts["high"] > 0:
                    raise HiveError(
                        EXIT_GATE,
                        "同 SHA 仍存在未清零阻断/高危发现，禁止推进轮次洗白桶；请推新提交 SHA 或执行 task mark-rewrite",
                    )

        pr_info = _require_gh_json(
            ["pr", "view", str(pr), "--repo", charter["repo"], "--json", "number,headRefOid"],
            cwd=repo_path,
            action="gh pr view（核验 head_sha）",
        )
        if not isinstance(pr_info, dict):
            raise HiveError(EXIT_EXTERNAL, "gh pr view 返回非 JSON 对象")
        remote_head_oid = str(pr_info.get("headRefOid", "")).strip()
        if not remote_head_oid or remote_head_oid.lower() != head_sha.lower():
            raise HiveError(
                EXIT_GATE,
                f"--head-sha ({head_sha}) 与 PR #{pr} 当前 headRefOid ({remote_head_oid}) 不匹配",
            )

        issue_label = f"#{issue}" if issue is not None else "N/A"
        header = (
            f"## [hive-review] PR #{pr} | Issue {issue_label} | Epoch {epoch} "
            f"| Round {round_num} | Tier {tier} | Lane {lane} | SHA {head_sha}"
        )
        counts_line = (
            f"> 核验计数（脚本重算）：blocking={counts['blocking']}, high={counts['high']}, "
            f"medium={counts['medium']}, low={counts['low']}, pre_existing={counts['pre_existing']}"
        )
        comment_body = f"{header}\n\n{counts_line}\n\n{markdown_body}"
        comment_url = _require_gh_ok(
            ["pr", "comment", str(pr), "--repo", charter["repo"], "--body", comment_body],
            cwd=repo_path,
            action="gh pr comment（贴评审报告）",
        ).strip()

        if same_bucket:
            lanes_map = dict(cur_lanes)
            req_lanes = list(cur_req)
            if tier == "heavy" or set(req_lanes) == {"A", "B"}:
                req_lanes = ["A", "B"]
            elif not req_lanes:
                req_lanes = [lane]
        else:
            lanes_map = {}
            req_lanes = ["A", "B"] if tier == "heavy" else [lane]

        lanes_map[lane] = {
            "counts": counts,
            "comment_url": comment_url,
            "findings": findings,
            "recorded_at": iso_now_z(),
        }
        new_rs = {
            "pr": pr,
            "head_sha": head_sha,
            "rewrite_epoch": epoch,
            "round": round_num,
            "required_lanes": req_lanes,
            "lanes": lanes_map,
        }
        task["review_state"] = new_rs
        merged_counts = _derive_merge_ready_counts(lanes_map)
        task["merge_ready_counts"] = merged_counts

        open_findings: list[dict[str, Any]] = []
        for lk, lv in lanes_map.items():
            for f in lv.get("findings", []):
                open_findings.append(
                    {
                        "lane": lk,
                        "file": f.get("file", ""),
                        "line": f.get("line", 0),
                        "severity": f.get("severity", ""),
                        "summary": f.get("summary", ""),
                        "pre_existing": bool(f.get("pre_existing", False)),
                        "evidence_path": f.get("evidence_path", ""),
                    }
                )
        task["open_findings"] = open_findings

        all_lanes_ready = len(req_lanes) >= 1 and set(req_lanes) <= set(lanes_map.keys())
        if all_lanes_ready:
            task["rewrite_pending_review"] = False
            if task.get("stage") not in CLEAR_DONE_STAGES:
                if merged_counts["blocking"] == 0 and merged_counts["high"] == 0:
                    task["stage"] = "ready_to_merge"
                else:
                    task["stage"] = "in_review"
        elif task.get("stage") not in CLEAR_DONE_STAGES and not task.get("rewrite_pending_review"):
            task["stage"] = "in_review"

        rework_high_blocking = 0
        oscillation_triggered = False
        if round_num >= 2:
            dedup_rework: set[tuple[str, int, str, str]] = set()
            for lv in lanes_map.values():
                for f in lv.get("findings", []):
                    if (
                        f.get("pre_existing") is False
                        and f.get("introduced_by_rework") is True
                        and f.get("severity") in ("blocking", "high")
                    ):
                        dedup_rework.add(
                            (
                                str(f.get("file", "")),
                                int(f.get("line", 0)),
                                str(f.get("severity", "")),
                                str(f.get("summary", "")).strip(),
                            )
                        )
            rework_high_blocking = len(dedup_rework)
            if rework_high_blocking >= 2:
                prev_osc = bool(task.get("oscillation_warning", False))
                task["oscillation_warning"] = True
                if not prev_osc:
                    oscillation_triggered = True

        task["pr"] = pr
        task["updated_at"] = iso_now_z()
        atomic_write_json(task_path_for(common_git_dir, parent, task_key), task)
        append_event(
            common_git_dir,
            parent,
            "review_recorded",
            task_key,
            issue,
            pr,
            "reviewer",
            {
                "head_sha": head_sha,
                "rewrite_epoch": epoch,
                "round": round_num,
                "tier": tier,
                "lane": lane,
                "counts": counts,
                "comment_url": comment_url,
                "all_lanes_ready": all_lanes_ready,
            },
        )
        if oscillation_triggered:
            append_event(
                common_git_dir,
                parent,
                "oscillation_warn",
                task_key,
                issue,
                pr,
                "reviewer",
                {"round": round_num, "lane": lane, "rework_high_blocking": rework_high_blocking},
            )
    return {
        "ok": True,
        "command": "record-review",
        "task_key": task_key,
        "counts": counts,
        "merge_ready_counts": merged_counts,
        "all_lanes_ready": all_lanes_ready,
        "oscillation_warning": bool(task.get("oscillation_warning")),
        "comment_url": comment_url,
    }


# ---------------------------------------------------------------------------
# 子命令 4：consult（3 大 CLI 只读适配器 + 非阻塞 .arbiter.lock + 红线留评）
# ---------------------------------------------------------------------------

def _collect_worktree_paths(repo_root: Path, extra_cwd: Path | None = None) -> list[Path]:
    paths: list[Path] = []
    proc = _run_proc(["git", "-C", str(repo_root), "worktree", "list", "--porcelain"])
    if proc.returncode == 0:
        for line in proc.stdout.splitlines():
            if line.startswith("worktree "):
                wt = line[len("worktree "):].strip()
                if wt:
                    p = Path(wt).resolve()
                    if p not in paths:
                        paths.append(p)
    if not paths:
        paths.append(repo_root.resolve())
    if extra_cwd is not None:
        ep = extra_cwd.resolve()
        if ep.exists() and ep not in paths:
            chk = _run_proc(["git", "-C", str(ep), "rev-parse", "--is-inside-work-tree"])
            if chk.returncode == 0 and chk.stdout.strip() == "true":
                paths.append(ep)
    return paths


def _build_arbiter_command(
    cli: str,
    design_session_id: str,
    no_resume: bool,
    timeout: int,
    schema_json_str: str,
    schema_file_path: str,
) -> list[str]:
    if design_session_id and not DESIGN_SESSION_RE.match(design_session_id):
        raise HiveError(EXIT_GATE, f"非法 design_session_id（禁止前导 '-' 或非法字符）：{design_session_id}")
    if cli == "claude":
        cmd = [_env_bin("HIVE_CLAUDE_BIN", "claude")]
        if design_session_id and not no_resume:
            cmd.extend(["--resume", design_session_id, "--fork-session"])
        cmd.extend(
            [
                "--permission-mode",
                "plan",
                "--permission-prompts",
                "none",
                "--no-session-persistence",
                "--disallowedTools",
                "Edit,Write,MultiEdit,NotebookEdit,Bash",
                "--output-format",
                "json",
                "--json-schema",
                schema_json_str,
                "-p",
            ]
        )
        return cmd
    if cli == "codex":
        # -s read-only 必须置于 resume 之前
        cmd = [
            _env_bin("HIVE_CODEX_BIN", "codex"),
            "exec",
            "-s",
            "read-only",
            "--skip-git-repo-check",
            "--output-schema",
            schema_file_path,
        ]
        if design_session_id and not no_resume:
            cmd.extend(["resume", "--all", "--ephemeral", design_session_id, "-"])
        else:
            cmd.extend(["--ephemeral", "-"])
        return cmd
    if cli == "agy":
        cmd = [_env_bin("HIVE_AGY_BIN", "agy")]
        if design_session_id and not no_resume:
            cmd.extend(["--resume", design_session_id])
        cmd.extend(
            [
                "--mode",
                "plan",
                "--sandbox",
                "--settings",
                '{"permissions":{"deny":["write_file(*)","command(*)"]}}',
                "--print-timeout",
                f"{timeout}s",
                "--input-format",
                "stream-json",
                "--output-format",
                "stream-json",
                "--json-schema",
                schema_json_str,
            ]
        )
        return cmd
    raise HiveError(EXIT_GATE, f"不支持的裁决官 CLI：{cli}")


def _format_arbiter_stdin(cli: str, payload: str) -> str:
    if cli == "agy":
        return json.dumps({"event": "user", "message": {"content": payload}}, ensure_ascii=False) + "\n"
    return payload


def _build_consult_stdin(
    repo_root: Path,
    gh_repo: str,
    parent: int,
    issue: int | None,
    pr: int,
    question_text: str,
    dry_run: bool,
) -> str:
    spec_refs: list[str] = []
    specs_dir = repo_root / "docs" / "specs"
    if specs_dir.exists() and specs_dir.is_dir():
        for sp in sorted(specs_dir.glob("*.md"))[:20]:
            spec_refs.append(str(sp.relative_to(repo_root)))

    pr_summary = "(dry-run: 跳过远端 gh pr view)"
    comments_text = "(dry-run: 跳过远端评论链)"
    diff_text = "(dry-run: 跳过远端 gh pr diff)"
    if not dry_run:
        pr_view = _require_gh_json(
            ["pr", "view", str(pr), "--repo", gh_repo, "--json", "title,body,baseRefName,headRefOid,comments"],
            cwd=repo_root,
            action="gh pr view（打包裁决上下文）",
        )
        if isinstance(pr_view, dict):
            pr_summary = (
                f"title: {pr_view.get('title', '')}\n"
                f"base: {pr_view.get('baseRefName', '')}\n"
                f"head: {pr_view.get('headRefOid', '')}\n"
                f"body:\n{pr_view.get('body', '')}"
            )
            cmts = pr_view.get("comments", [])
            if isinstance(cmts, list) and cmts:
                parts: list[str] = []
                for c in cmts[-10:]:
                    if isinstance(c, dict):
                        author = c.get("author", {})
                        login = author.get("login", "") if isinstance(author, dict) else ""
                        parts.append(f"--- [{login} @ {c.get('createdAt', '')}] ---\n{c.get('body', '')}")
                comments_text = "\n".join(parts)

        raw_diff = _require_gh_ok(
            ["pr", "diff", str(pr), "--repo", gh_repo],
            cwd=repo_root,
            action="gh pr diff（打包裁决上下文）",
        )
        if len(raw_diff) > DIFF_PREVIEW_LIMIT:
            diff_text = raw_diff[:DIFF_PREVIEW_LIMIT] + "\n... [diff truncated]"
        else:
            diff_text = raw_diff

    return "\n\n".join(
        [
            "你是只读架构裁决官。严禁修改文件、严禁建议免审合并、严禁在评论区静默改写冻结规格。",
            f"# 上下文元信息\nrepo: {gh_repo}\nparent: #{parent}\nissue: #{issue if issue is not None else 'N/A'}\npr: #{pr}",
            "# 冻结规格引用\n" + ("\n".join(f"- {s}" for s in spec_refs) if spec_refs else "- (无)"),
            "# 裁决问题\n" + question_text,
            "# PR 摘要\n" + pr_summary,
            "# PR diff 摘要\n" + diff_text,
            "# PR 评论链\n" + comments_text,
        ]
    )


def _extract_arbiter_structured_output(stdout: str, *, cli: str = "") -> dict[str, Any]:
    raw = stdout.strip()
    if not raw:
        raise HiveError(EXIT_EXTERNAL, "裁决官 CLI 输出为空")
    try:
        parsed_single = json.loads(raw)
    except json.JSONDecodeError as orig_exc:
        last_result: dict[str, Any] | None = None
        for line in raw.splitlines():
            s = line.strip()
            if not s:
                continue
            try:
                ev = json.loads(s)
            except json.JSONDecodeError as line_exc:
                raise HiveError(EXIT_EXTERNAL, f"裁决官 CLI 输出非合法 JSON：{orig_exc}（行解析失败：{line_exc}）") from line_exc
            if isinstance(ev, dict) and ev.get("event") == "result" and isinstance(ev.get("result"), dict):
                last_result = ev["result"]
        if last_result is None:
            raise HiveError(EXIT_EXTERNAL, f"裁决官 CLI 输出非合法 JSON 或缺少 result 事件：{orig_exc}") from orig_exc
        obj = last_result
    else:
        if not isinstance(parsed_single, dict):
            raise HiveError(EXIT_EXTERNAL, "裁决官 CLI 输出顶层非 JSON 对象")
        obj = parsed_single
        if obj.get("is_error") is True:
            raise HiveError(
                EXIT_EXTERNAL,
                f"裁决官 CLI 返回错误：{obj.get('result') or obj.get('error') or 'is_error=true'}",
            )
        if obj.get("event") == "result" and isinstance(obj.get("result"), dict):
            obj = obj["result"]

    if obj.get("is_error") is True:
        raise HiveError(
            EXIT_EXTERNAL,
            f"裁决官 CLI 返回错误：{obj.get('result') or obj.get('error') or 'is_error=true'}",
        )
    if isinstance(obj.get("status"), str) and obj["status"] != "SUCCESS":
        raise HiveError(EXIT_EXTERNAL, f"裁决官 CLI 返回失败状态 {obj['status']}：{obj.get('error', '')}")

    if isinstance(obj.get("structured_output"), dict):
        obj = obj["structured_output"]
    elif isinstance(obj.get("result"), str) and "recommends_waive_review" not in obj:
        try:
            inner = json.loads(obj["result"])
            if isinstance(inner, dict):
                obj = inner
        except json.JSONDecodeError:
            pass
    elif isinstance(obj.get("response"), str) and "recommends_waive_review" not in obj:
        try:
            inner = json.loads(obj["response"])
            if isinstance(inner, dict):
                obj = inner
        except json.JSONDecodeError:
            pass
    required = ARBITER_OUTPUT_SCHEMA["required"]
    missing = [k for k in required if k not in obj]
    if missing:
        hint = f"（cli={cli}）" if cli else ""
        raise HiveError(EXIT_EXTERNAL, f"裁决官输出缺少必填字段{hint}：{', '.join(missing)}")
    if not isinstance(obj["recommends_waive_review"], bool):
        raise HiveError(EXIT_EXTERNAL, "裁决官输出 recommends_waive_review 必须是布尔值")
    if not isinstance(obj["requires_spec_change_or_adr"], bool):
        raise HiveError(EXIT_EXTERNAL, "裁决官输出 requires_spec_change_or_adr 必须是布尔值")
    if not isinstance(obj["verdict"], str) or not isinstance(obj["rationale"], str) or not isinstance(obj["markdown_body"], str):
        raise HiveError(EXIT_EXTERNAL, "裁决官输出字符串字段类型非法")
    return obj


def _run_arbiter_subprocess(
    cmd: list[str],
    *,
    cwd: Path,
    stdin_payload: str,
    timeout: int,
) -> tuple[int, str, str, bool]:
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=str(cwd),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            start_new_session=True,
        )
    except FileNotFoundError as exc:
        raise HiveError(EXIT_EXTERNAL, f"裁决官 CLI 不存在：{cmd[0]}（{exc}）") from exc
    except OSError as exc:
        raise HiveError(EXIT_EXTERNAL, f"启动裁决官 CLI 失败：{cmd[0]}（{exc}）") from exc

    timed_out = False
    try:
        out, err = proc.communicate(input=stdin_payload, timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            out, err = proc.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            for pipe in (proc.stdin, proc.stdout, proc.stderr):
                if pipe is not None:
                    try:
                        pipe.close()
                    except OSError:
                        pass
            out, err = "", ""
    return proc.returncode if proc.returncode is not None else -1, out, err, timed_out


def cmd_consult(args: argparse.Namespace) -> dict[str, Any]:
    repo_path = Path(args.repo_path)
    repo_root = resolve_repo_root(repo_path)
    common_git_dir = resolve_common_git_dir(repo_path)
    parent = _require_parent(args.parent)
    kind, task_key, issue, wl_pr = _resolve_task_target(args.issue, args.whitelist_pr)
    pr = args.pr
    if not _is_strict_int(pr) or pr <= 0:
        raise HiveError(EXIT_ARG_SCHEMA, f"--pr 必须是正整数：{pr}")
    if kind == "whitelist_pr" and pr != wl_pr:
        raise HiveError(EXIT_ARG_SCHEMA, f"--whitelist-pr ({wl_pr}) 与 --pr ({pr}) 不一致")
    timeout = int(args.timeout)
    if timeout <= 0:
        raise HiveError(EXIT_ARG_SCHEMA, "--timeout 必须是正整数")
    qf = Path(args.question_file)
    if not qf.exists() or not qf.is_file():
        raise HiveError(EXIT_ARG_SCHEMA, f"--question-file 不存在：{qf}")
    question_text = qf.read_text(encoding="utf-8")
    if not question_text.strip():
        raise HiveError(EXIT_ARG_SCHEMA, "--question-file 内容为空")

    hd = hive_dir_for(common_git_dir, parent)
    cp = charter_path_for(common_git_dir, parent)
    if not cp.exists():
        raise HiveError(EXIT_GATE, f"未找到父单 #{parent} 的宪章（拒绝无宪章操作）")

    schema_json_str = json.dumps(ARBITER_OUTPUT_SCHEMA, ensure_ascii=False, separators=(",", ":"))
    # Phase 1：短持 hd/.lock 验租约并读取配置，随即释放，避免阻塞并行子单
    with file_lock(hd / ".lock"):
        charter = _load_and_verify_lease_locked(
            common_git_dir,
            parent,
            required_action="consult_arbiter",
            issue=issue,
            pr=pr,
            check_wall=True,
        )
        if kind == "child_issue" and issue not in charter.get("scope_issues", []):
            raise HiveError(EXIT_GATE, f"子单 #{issue} 越出宪章 scope_issues")
        arbiter = charter.get("arbiter", {})
        if not isinstance(arbiter, dict) or arbiter.get("enabled") is not True:
            raise HiveError(EXIT_GATE, "当前宪章未启用 arbiter")
        cli = str(arbiter.get("cli", "")).strip()
        if cli not in ARBITER_CLIS:
            raise HiveError(EXIT_GATE, f"宪章 arbiter.cli 非法：{cli}")
        design_session_id = str(arbiter.get("design_session_id", "")).strip()
        project_cwd_raw = str(arbiter.get("project_cwd", "")).strip()
        if project_cwd_raw:
            cwd_path = Path(project_cwd_raw)
            if not cwd_path.exists() or not cwd_path.is_dir():
                raise HiveError(EXIT_ARG_SCHEMA, f"arbiter.project_cwd 不存在：{project_cwd_raw}")
            cwd_path = cwd_path.resolve()
        else:
            cwd_path = repo_root
        gh_repo = str(charter["repo"])
        hd_stat = hd.stat()
        hd_id = (hd_stat.st_dev, hd_stat.st_ino)
        charter_approved_at = str(charter.get("approved_at", ""))
        charter_repo = str(charter.get("repo", ""))

    if args.dry_run:
        stdin_payload = _build_consult_stdin(
            repo_root,
            gh_repo,
            parent,
            issue,
            pr,
            question_text,
            dry_run=True,
        )
        wire_stdin = _format_arbiter_stdin(cli, stdin_payload)
        dry_schema_path = str(hd / ".arbiter-output-schema.json")
        cmd = _build_arbiter_command(
            cli,
            design_session_id,
            bool(args.no_resume),
            timeout,
            schema_json_str,
            dry_schema_path,
        )
        return {
            "ok": True,
            "command": "consult",
            "dry_run": True,
            "cli": cli,
            "argv": cmd,
            "cwd": str(cwd_path),
            "schema": ARBITER_OUTPUT_SCHEMA,
            "stdin_format": "stream-json" if cli == "agy" else "text",
            "stdin_bytes": len(wire_stdin.encode("utf-8")),
            "stdin_summary": stdin_payload[:STDIN_PREVIEW_LIMIT],
        }

    if not cp.exists():
        raise HiveError(EXIT_GATE, f"裁决前父单 #{parent} 宪章已被清理或归档，拒绝继续调用裁决官")

    # Phase 2：仅持独立 .arbiter.lock 串行无 fork 裁决会话，不阻塞 hd/.lock；不设共享目录快照拉闸
    try:
        arbiter_lock_ctx = file_lock(hd / ".arbiter.lock", create_parent=False)
        arbiter_lock_ctx.__enter__()
    except FileNotFoundError as exc:
        raise HiveError(EXIT_GATE, f"裁决前父单 #{parent} 宪章已被清理或归档，拒绝继续调用裁决官") from exc
    try:
        try:
            cur_hd = hd.stat()
        except FileNotFoundError as exc:
            raise HiveError(EXIT_GATE, f"裁决前父单 #{parent} 宪章已被替换或归档，拒绝继续调用裁决官") from exc
        if (cur_hd.st_dev, cur_hd.st_ino) != hd_id or not cp.exists():
            raise HiveError(EXIT_GATE, f"裁决前父单 #{parent} 宪章已被替换或归档，拒绝继续调用裁决官")
        stdin_payload = _build_consult_stdin(
            repo_root,
            gh_repo,
            parent,
            issue,
            pr,
            question_text,
            dry_run=False,
        )
        wire_stdin = _format_arbiter_stdin(cli, stdin_payload)
        schema_tmp: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                prefix="hive-arbiter-schema-",
                suffix=".json",
                delete=False,
            ) as sf:
                schema_tmp = sf.name
                sf.write(schema_json_str + "\n")
                sf.flush()
                os.fsync(sf.fileno())
            cmd = _build_arbiter_command(
                cli,
                design_session_id,
                bool(args.no_resume),
                timeout,
                schema_json_str,
                schema_tmp,
            )
            rc, out, err, timed_out = _run_arbiter_subprocess(
                cmd,
                cwd=cwd_path,
                stdin_payload=wire_stdin,
                timeout=timeout,
            )
        finally:
            if schema_tmp is not None:
                try:
                    os.unlink(schema_tmp)
                except OSError:
                    pass
    finally:
        arbiter_lock_ctx.__exit__(None, None, None)

    # Phase 3：短持 hd/.lock 复核期间未被清理/替换/撤权/停机，然后留评记事件
    if not cp.exists():
        raise HiveError(EXIT_GATE, f"裁决期间父单 #{parent} 宪章已被清理或归档，拒绝继续回评")
    try:
        lock_ctx = file_lock(hd / ".lock", create_parent=False)
        lock_ctx.__enter__()
    except FileNotFoundError as exc:
        raise HiveError(EXIT_GATE, f"裁决期间父单 #{parent} 宪章已被清理或归档，拒绝继续回评") from exc
    try:
        try:
            cur_hd = hd.stat()
        except FileNotFoundError as exc:
            raise HiveError(EXIT_GATE, f"裁决期间父单 #{parent} 宪章已被替换或重建，拒绝继续回评") from exc
        if (cur_hd.st_dev, cur_hd.st_ino) != hd_id:
            raise HiveError(EXIT_GATE, f"裁决期间父单 #{parent} 宪章已被替换或重建，拒绝继续回评")
        charter = _load_and_verify_lease_locked(
            common_git_dir,
            parent,
            required_action="consult_arbiter",
            issue=issue,
            pr=pr,
            check_wall=True,
        )
        if str(charter.get("approved_at", "")) != charter_approved_at or str(charter.get("repo", "")) != charter_repo:
            raise HiveError(EXIT_GATE, "裁决期间宪章身份或仓库已变更，拒绝继续回评")
        if kind == "child_issue" and issue not in charter.get("scope_issues", []):
            raise HiveError(EXIT_GATE, f"裁决期间子单 #{issue} 已越出宪章 scope_issues")
        arbiter_after = charter.get("arbiter", {})
        if (
            not isinstance(arbiter_after, dict)
            or arbiter_after.get("enabled") is not True
            or str(arbiter_after.get("cli", "")).strip() != cli
        ):
            raise HiveError(EXIT_GATE, "裁决期间宪章 arbiter 配置已停用或变更，拒绝继续回评")

        if timed_out:
            raise HiveError(EXIT_EXTERNAL, f"裁决官 CLI（{cli}）超时（{timeout}s），已强杀进程组")
        if rc != 0:
            raise HiveError(EXIT_EXTERNAL, f"裁决官 CLI（{cli}）执行失败（exit {rc}）：{(err or out).strip()}")

        parsed = _extract_arbiter_structured_output(out, cli=cli)
        waive = parsed["recommends_waive_review"]
        spec_drift = parsed["requires_spec_change_or_adr"]
        blocked = waive or spec_drift
        issue_label = f"#{issue}" if issue is not None else "N/A"
        if blocked:
            flags: list[str] = []
            if waive:
                flags.append("recommends_waive_review=true")
            if spec_drift:
                flags.append("requires_spec_change_or_adr=true")
            header = f"## [红线拦截·已阻断] [hive-arbiter] PR #{pr} | Issue {issue_label} | CLI {cli}"
            comment_body = "\n\n".join(
                [
                    header,
                    f"> 触发红线：{', '.join(flags)}\n> verdict：{parsed['verdict']}\n> rationale：{parsed['rationale']}",
                    parsed["markdown_body"],
                ]
            )
            comment_url = _require_gh_ok(
                ["pr", "comment", str(pr), "--repo", gh_repo, "--body", comment_body],
                cwd=repo_root,
                action="gh pr comment（裁决红线拦截留证）",
            ).strip()
            append_event(
                common_git_dir,
                parent,
                "arbiter_blocked",
                task_key,
                issue,
                pr,
                "arbiter",
                {
                    "cli": cli,
                    "recommends_waive_review": waive,
                    "requires_spec_change_or_adr": spec_drift,
                    "verdict": parsed["verdict"],
                    "comment_url": comment_url,
                },
            )
            raise HiveError(
                EXIT_GATE,
                f"[红线拦截·已阻断] 裁决官触发越权标记（{', '.join(flags)}），已留评：{comment_url}",
                detail={"comment_url": comment_url, "blocked_flags": flags},
            )

        header = f"## [hive-arbiter] PR #{pr} | Issue {issue_label} | CLI {cli}"
        comment_body = "\n\n".join(
            [
                header,
                f"> verdict：{parsed['verdict']}\n> rationale：{parsed['rationale']}",
                parsed["markdown_body"],
            ]
        )
        comment_url = _require_gh_ok(
            ["pr", "comment", str(pr), "--repo", gh_repo, "--body", comment_body],
            cwd=repo_root,
            action="gh pr comment（回写裁决结果）",
        ).strip()
        append_event(
            common_git_dir,
            parent,
            "arbiter_consulted",
            task_key,
            issue,
            pr,
            "arbiter",
            {"cli": cli, "verdict": parsed["verdict"], "comment_url": comment_url},
        )
    finally:
        lock_ctx.__exit__(None, None, None)
    return {
        "ok": True,
        "command": "consult",
        "cli": cli,
        "verdict": parsed["verdict"],
        "comment_url": comment_url,
    }


# ---------------------------------------------------------------------------
# 子命令 5：merge（两段式屏障 + 7 项强核 + --reconcile 幂等续做）
# ---------------------------------------------------------------------------

def _is_binary_declared(pr_body: str, rel_path: str) -> bool:
    for line in pr_body.splitlines():
        m = re.match(
            r"^\s*(?:[-*]\s+)?(?:allow-binary|binary-allow|声明二进制)\s*[：:]\s*(.+?)\s*$",
            line,
            re.IGNORECASE,
        )
        if not m:
            continue
        val = m.group(1).strip()
        if val.startswith("`") and val.endswith("`") and len(val) >= 2:
            val = val[1:-1]
        if val == rel_path:
            return True
    return False


def _check_blob_large_binary(wt: Path, rev: str, rel_path: str, numstat_is_binary: bool) -> tuple[bool, int]:
    size_proc = _run_proc(["git", "-C", str(wt), "cat-file", "-s", f"{rev}:{rel_path}"])
    if size_proc.returncode != 0:
        err = (size_proc.stderr or size_proc.stdout or "").strip()
        raise HiveError(EXIT_GATE, f"无法读取 PR 变更文件大小（fail-closed）：{rel_path} {err}")
    try:
        size = int(size_proc.stdout.strip())
    except ValueError as exc:
        raise HiveError(EXIT_GATE, f"文件大小返回值非法（fail-closed）：{rel_path}") from exc
    if size <= MAX_BINARY_BYTES:
        return False, size
    if numstat_is_binary:
        return True, size
    try:
        p = subprocess.Popen(
            ["git", "-C", str(wt), "cat-file", "blob", f"{rev}:{rel_path}"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        found_nul = False
        try:
            assert p.stdout is not None
            while True:
                chunk = p.stdout.read(65536)
                if not chunk:
                    break
                if b"\x00" in chunk:
                    found_nul = True
                    break
        finally:
            if p.stdout is not None:
                p.stdout.close()
            if found_nul and p.poll() is None:
                p.terminate()
            try:
                _, stderr_bytes = p.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                p.kill()
                _, stderr_bytes = p.communicate(timeout=5)
        if not found_nul and p.returncode != 0:
            err = (stderr_bytes or b"").decode("utf-8", errors="replace").strip()
            raise HiveError(EXIT_GATE, f"流式读取 blob 检查二进制失败（fail-closed）：{rel_path} {err}")
        return found_nul, size
    except HiveError:
        raise
    except (OSError, subprocess.SubprocessError) as exc:
        raise HiveError(EXIT_GATE, f"检查二进制 blob 异常（fail-closed）：{rel_path}（{exc}）") from exc


def _find_base_ref(wt: Path, base_branch: str) -> str | None:
    for ref in (f"refs/heads/{base_branch}", f"refs/remotes/origin/{base_branch}", base_branch):
        proc = _run_proc(["git", "-C", str(wt), "rev-parse", "--verify", "--quiet", ref])
        if proc.returncode == 0 and proc.stdout.strip():
            return ref
    return None


def _check_no_large_undeclared_binary(
    wt: Path,
    reviewed_sha: str,
    base_branch: str,
    pr_body: str,
    pr_files: list[dict[str, Any]],
) -> None:
    base_ref = _find_base_ref(wt, base_branch)
    if base_ref is None:
        raise HiveError(
            EXIT_GATE,
            f"找不到目标基准分支 {base_branch}，无法校验 PR 变更树 > 1MB 二进制（fail-closed）",
        )
    candidates: dict[str, bool] = {}
    proc = _run_proc(
        [
            "git",
            "-C",
            str(wt),
            "-c",
            "core.quotePath=false",
            "diff",
            "-z",
            "--numstat",
            "--diff-filter=AMCRT",
            "-C",
            f"{base_ref}...{reviewed_sha}",
        ]
    )
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip()
        raise HiveError(EXIT_GATE, f"git diff 校验 PR 变更树失败（fail-closed）：{err}")
    tokens = proc.stdout.split("\0")
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if not tok:
            i += 1
            continue
        parts = tok.split("\t", 2)
        if len(parts) != 3:
            raise HiveError(EXIT_GATE, f"git diff -z --numstat 输出异常（fail-closed）：{tok!r}")
        add_s, del_s, path_field = parts
        if path_field == "":
            if i + 2 >= len(tokens):
                raise HiveError(EXIT_GATE, "git diff -z --numstat 重命名条目截断（fail-closed）")
            rel_path = tokens[i + 2]
            i += 3
        else:
            rel_path = path_field
            i += 1
        if rel_path:
            candidates[rel_path] = (add_s == "-" and del_s == "-")

    for fobj in pr_files:
        if isinstance(fobj, dict):
            fpath = str(fobj.get("path", "")).strip()
            if fpath and fpath not in candidates:
                exists_proc = _run_proc(["git", "-C", str(wt), "cat-file", "-e", f"{reviewed_sha}:{fpath}"])
                if exists_proc.returncode == 0:
                    candidates[fpath] = bool(fobj.get("isBinary", False))
    for rel_path, numstat_bin in candidates.items():
        if _is_binary_declared(pr_body, rel_path):
            continue
        is_big_bin, size = _check_blob_large_binary(wt, reviewed_sha, rel_path, numstat_bin)
        if is_big_bin:
            raise HiveError(
                EXIT_GATE,
                f"PR 变更树含 > 1MB 新增未声明二进制：{rel_path}（{size} bytes）",
            )


def _count_issue_ref_lines(body: str, num: int) -> int:
    pat = _issue_ref_regex(num)
    return sum(1 for line in body.splitlines() if pat.search(line))


def _split_md_table_cells(inner: str) -> list[str]:
    cells: list[str] = []
    start = 0
    i = 0
    n = len(inner)
    while i < n:
        if inner[i] == "|":
            bs = 0
            j = i - 1
            while j >= 0 and inner[j] == "\\":
                bs += 1
                j -= 1
            if bs % 2 == 0:
                cells.append(inner[start:i])
                start = i + 1
        i += 1
    cells.append(inner[start:])
    return cells


def _update_single_line_for_pr(body: str, pr: int, short_sha: str) -> str:
    pat = _issue_ref_regex(pr)
    lines = body.splitlines()
    matches = [i for i, line in enumerate(lines) if pat.search(line)]
    if len(matches) == 0:
        raise HiveError(EXIT_EXTERNAL, f"分拣表未命中 #{pr}，中止覆盖")
    if len(matches) > 1:
        raise HiveError(EXIT_EXTERNAL, f"分拣表命中多行 #{pr}（行 {[i + 1 for i in matches]}），拒绝模糊覆盖")
    idx = matches[0]
    line = lines[idx]
    line = re.sub(r"\[\s\]", "[x]", line, count=1)
    marker = f"已合入 {short_sha}" if short_sha else "已合入"
    sha_pat = re.compile(rf"(?<![0-9a-fA-F]){re.escape(short_sha)}(?![0-9a-fA-F])") if short_sha else None
    m_tbl = re.match(r"^(\s*\|)(.*)(\|\s*)$", line)
    if m_tbl:
        prefix, inner, suffix = m_tbl.group(1), m_tbl.group(2), m_tbl.group(3)
        cells = _split_md_table_cells(inner)
        merged_label = f"已合并（`{short_sha}`）" if short_sha else "已合并"
        pending_pat = re.compile(r"^(?:待审|审修中|待合|进行中|OPEN)(?:$|[\s（(·/])")
        merged_cell_pat = re.compile(r"^(?:已合并|已合入)(?:$|[\s（(])")
        replaced = False
        for ci, cell in enumerate(cells):
            norm = cell.strip().strip("`").strip()
            if pending_pat.match(norm):
                cells[ci] = f" {merged_label} "
                replaced = True
                break
        if replaced:
            line = f"{prefix}{'|'.join(cells)}{suffix}"
        else:
            already_marked = (
                any(merged_cell_pat.match(c.strip().strip("`").strip()) for c in cells)
                or ("已合入" in line)
                or (sha_pat is not None and bool(sha_pat.search(line)))
            )
            if not already_marked:
                last = cells[-1]
                rstripped = last.rstrip(" \t")
                trail = last[len(rstripped):]
                if not rstripped.strip():
                    cells[-1] = f" {marker} "
                else:
                    cells[-1] = f"{rstripped}（{marker}）{trail}"
                line = f"{prefix}{'|'.join(cells)}{suffix}"
    else:
        already_marked = (
            ("已合入" in line)
            or ("（已合并" in line)
            or ("(已合并" in line)
            or (sha_pat is not None and bool(sha_pat.search(line)))
        )
        if not already_marked:
            line = f"{line}（{marker}）"
    lines[idx] = line
    trailing = "\n" if body.endswith("\n") else ""
    return "\n".join(lines) + trailing


def _sync_issue_after_merge(
    *,
    repo_path: Path,
    gh_repo: str,
    issue_num: int,
    pr: int,
    short_sha: str,
    pre_updated_at: str | None,
    allow_append_if_missing: bool,
    label: str,
) -> None:
    cur = _require_gh_json(
        ["issue", "view", str(issue_num), "--repo", gh_repo, "--json", "number,body,updatedAt"],
        cwd=repo_path,
        action=f"gh issue view（{label}）",
    )
    if not isinstance(cur, dict):
        raise HiveError(EXIT_EXTERNAL, f"{label} #{issue_num} 返回非 JSON 对象")
    cur_updated = str(cur.get("updatedAt", ""))
    if pre_updated_at and cur_updated and cur_updated != pre_updated_at:
        raise HiveError(
            EXIT_EXTERNAL,
            f"{label} #{issue_num} updated_at 发生并发变化（{pre_updated_at} -> {cur_updated}），拒绝覆盖；可核对后执行 --reconcile",
        )
    cur_body = str(cur.get("body", ""))
    if allow_append_if_missing and not _issue_ref_regex(pr).search(cur_body):
        marker = f"- PR #{pr} 已合入（{short_sha}）" if short_sha else f"- PR #{pr} 已合入"
        new_body = (cur_body.rstrip() + "\n" + marker + "\n") if cur_body.strip() else (marker + "\n")
    else:
        new_body = _update_single_line_for_pr(cur_body, pr, short_sha)
    if new_body != cur_body:
        _require_gh_ok(
            ["issue", "edit", str(issue_num), "--repo", gh_repo, "--body", new_body],
            cwd=repo_path,
            action=f"gh issue edit（回写{label}）",
        )


def _run_merge_post_sync(
    *,
    common_git_dir: Path,
    repo_path: Path,
    parent: int,
    charter: dict[str, Any],
    task: dict[str, Any],
    task_key: str,
    pr: int,
    pre_child_updated_at: str | None,
    pre_parent_updated_at: str | None,
    cleanup_worktree: bool,
) -> dict[str, Any]:
    cp = task.setdefault(
        "merge_checkpoint",
        {"merge_commit_sha": "", "child_synced": False, "parent_synced": False, "worktree_cleaned": False},
    )
    tp = task_path_for(common_git_dir, parent, task_key)
    short_sha = str(cp.get("merge_commit_sha", ""))[:7]
    gh_repo = charter["repo"]
    cleanup_info: dict[str, Any] = {"branch_deleted": False, "warnings": []}

    if not cp.get("child_synced"):
        if task.get("kind") == "child_issue" and task.get("issue") is not None:
            _sync_issue_after_merge(
                repo_path=repo_path,
                gh_repo=gh_repo,
                issue_num=int(task["issue"]),
                pr=pr,
                short_sha=short_sha,
                pre_updated_at=pre_child_updated_at,
                allow_append_if_missing=True,
                label="子单",
            )
        cp["child_synced"] = True
        task["updated_at"] = iso_now_z()
        atomic_write_json(tp, task)

    if not cp.get("parent_synced"):
        _sync_issue_after_merge(
            repo_path=repo_path,
            gh_repo=gh_repo,
            issue_num=parent,
            pr=pr,
            short_sha=short_sha,
            pre_updated_at=pre_parent_updated_at,
            allow_append_if_missing=False,
            label="父单",
        )
        cp["parent_synced"] = True
        task["updated_at"] = iso_now_z()
        atomic_write_json(tp, task)

    if cleanup_worktree and not cp.get("worktree_cleaned"):
        main_repo = main_repo_from_common_dir(common_git_dir)
        wt_str = str(task.get("worktree", "")).strip()
        if wt_str and Path(wt_str).exists():
            rm_proc = _run_proc(["git", "-C", str(main_repo), "worktree", "remove", wt_str])
            if rm_proc.returncode != 0:
                err = (rm_proc.stderr or rm_proc.stdout or "").strip()
                raise HiveError(EXIT_EXTERNAL, f"git worktree remove 失败：{err}")
        branch = str(task.get("branch", "")).strip()
        if branch:
            chk = _run_proc(["git", "-C", str(main_repo), "show-ref", "--verify", "--quiet", f"refs/heads/{branch}"])
            if chk.returncode == 0:
                git_c_env = os.environ.copy()
                git_c_env["LC_ALL"] = "C"
                bd_proc = _run_proc(
                    ["git", "-C", str(main_repo), "branch", "-d", branch],
                    env=git_c_env,
                )
                if bd_proc.returncode == 0:
                    cleanup_info["branch_deleted"] = True
                else:
                    err = (bd_proc.stderr or bd_proc.stdout or "").strip()
                    if "not fully merged" in err.lower():
                        # 严禁升级 -D：squash/远端合入尚未 pull 到本地时安全保留本地分支
                        cleanup_info["warnings"].append(
                            f"本地分支 {branch} 尚未并入当前本地 HEAD（如 squash 或远端未 fetch），已安全保留未执行 -D"
                        )
                    else:
                        raise HiveError(EXIT_EXTERNAL, f"git branch -d {branch} 失败：{err}")
        cp["worktree_cleaned"] = True
        task["updated_at"] = iso_now_z()
        atomic_write_json(tp, task)

    return cleanup_info


def cmd_merge(args: argparse.Namespace) -> dict[str, Any]:
    repo_path = Path(args.repo_path)
    common_git_dir = resolve_common_git_dir(repo_path)
    parent = _require_parent(args.parent)
    kind, task_key, issue, wl_pr = _resolve_task_target(args.issue, args.whitelist_pr)
    pr = args.pr
    if not _is_strict_int(pr) or pr <= 0:
        raise HiveError(EXIT_ARG_SCHEMA, f"--pr 必须是正整数：{pr}")
    if kind == "whitelist_pr" and pr != wl_pr:
        raise HiveError(EXIT_ARG_SCHEMA, f"--whitelist-pr ({wl_pr}) 与 --pr ({pr}) 不一致")
    method = args.method
    if method not in MERGE_METHODS:
        raise HiveError(EXIT_ARG_SCHEMA, f"非法 --method：{method}")

    hd = hive_dir_for(common_git_dir, parent)
    cp_path = charter_path_for(common_git_dir, parent)
    if not cp_path.exists():
        raise HiveError(EXIT_GATE, f"未找到父单 #{parent} 的宪章（拒绝无宪章操作）")

    with file_lock(hd / ".lock"):
        if args.reconcile:
            charter = _load_and_verify_lease_locked(
                common_git_dir,
                parent,
                issue=issue,
                pr=pr,
                check_wall=False,
            )
            task = _load_task_or_fail(common_git_dir, parent, task_key)
            if task.get("pr") is not None and int(task["pr"]) != pr:
                raise HiveError(EXIT_GATE, f"任务 {task_key} 绑定 PR #{task['pr']}，与 --pr #{pr} 不一致")
            if task.get("stage") != "merged":
                raise HiveError(EXIT_GATE, f"任务 {task_key} 尚未合入（stage={task.get('stage')}），无法 --reconcile")

            # 按需幂等补录缺失的 merge_commit_sha 与白名单 unplanned_fix_prs
            mcp = task.setdefault(
                "merge_checkpoint",
                {"merge_commit_sha": "", "child_synced": False, "parent_synced": False, "worktree_cleaned": False},
            )
            if not mcp.get("merge_commit_sha"):
                try:
                    after_pr = _require_gh_json(
                        ["pr", "view", str(pr), "--repo", charter["repo"], "--json", "mergeCommit"],
                        cwd=repo_path,
                        action="gh pr view（reconcile 补录 mergeCommit）",
                    )
                    mc = after_pr.get("mergeCommit") if isinstance(after_pr, dict) else None
                    if isinstance(mc, dict) and mc.get("oid"):
                        mcp["merge_commit_sha"] = str(mc["oid"]).strip()
                        task["updated_at"] = iso_now_z()
                        atomic_write_json(task_path_for(common_git_dir, parent, task_key), task)
                except HiveError:
                    pass
            if kind == "whitelist_pr" and str(task.get("branch", "")).startswith(UNPLANNED_FIX_PREFIX):
                fixes = list(charter.get("unplanned_fix_prs", []))
                if pr not in fixes:
                    fixes.append(pr)
                    charter["unplanned_fix_prs"] = fixes
                    atomic_write_json(cp_path, charter)

            cleanup_info = _run_merge_post_sync(
                common_git_dir=common_git_dir,
                repo_path=repo_path,
                parent=parent,
                charter=charter,
                task=task,
                task_key=task_key,
                pr=pr,
                pre_child_updated_at=None,
                pre_parent_updated_at=None,
                cleanup_worktree=bool(args.cleanup_worktree),
            )
            append_event(
                common_git_dir,
                parent,
                "merge_reconciled",
                task_key,
                issue,
                pr,
                "orchestrator",
                {"merge_checkpoint": task.get("merge_checkpoint"), "cleanup": cleanup_info},
            )
            return {
                "ok": True,
                "command": "merge",
                "reconcile": True,
                "task_key": task_key,
                "merge_checkpoint": task.get("merge_checkpoint"),
                "branch_deleted": cleanup_info["branch_deleted"],
                "warnings": cleanup_info["warnings"],
            }

        # ① 租约、权限、墙钟预算、范围
        charter = _load_and_verify_lease_locked(
            common_git_dir,
            parent,
            required_action="merge_pr",
            issue=issue,
            pr=pr,
            check_wall=True,
        )
        task = _load_task_or_fail(common_git_dir, parent, task_key)
        if task.get("pr") is not None and int(task["pr"]) != pr:
            raise HiveError(EXIT_GATE, f"任务 {task_key} 绑定 PR #{task['pr']}，与 --pr #{pr} 不一致")
        if task.get("stage") == "merged":
            raise HiveError(EXIT_GATE, f"任务 {task_key} 已处于 merged 状态（如需续做后半程同步请传 --reconcile）")
        if kind == "child_issue" and issue not in charter.get("scope_issues", []):
            raise HiveError(EXIT_GATE, f"子单 #{issue} 越出宪章 scope_issues")

        pr_data = _require_gh_json(
            [
                "pr",
                "view",
                str(pr),
                "--repo",
                charter["repo"],
                "--json",
                "number,state,isDraft,baseRefName,headRefName,headRefOid,body,files,mergeCommit",
            ],
            cwd=repo_path,
            action="gh pr view（合入前 7 项强核）",
        )
        if not isinstance(pr_data, dict):
            raise HiveError(EXIT_EXTERNAL, "gh pr view 返回非 JSON 对象")

        head_branch = str(pr_data.get("headRefName", "")).strip()
        if kind == "whitelist_pr" and head_branch.startswith(UNPLANNED_FIX_PREFIX):
            planned = set(charter.get("unplanned_fix_prs", [])) | {pr}
            max_fix = int(charter.get("budget", {}).get("max_unplanned_fix_prs", 0))
            if len(planned) > max_fix:
                raise HiveError(
                    EXIT_GATE,
                    f"白名单 fix/* PR 计数超限（{len(planned)} > max_unplanned_fix_prs={max_fix}）",
                )

        # ② PR 状态、草稿、目标分支
        if pr_data.get("state") != "OPEN":
            raise HiveError(EXIT_GATE, f"PR #{pr} 状态非 OPEN：{pr_data.get('state')}")
        if pr_data.get("isDraft") is True:
            raise HiveError(EXIT_GATE, f"PR #{pr} 仍为 Draft，禁止合入")
        base_branch = str(pr_data.get("baseRefName", "")).strip()
        if base_branch not in charter.get("allowed_base_branches", []):
            raise HiveError(
                EXIT_GATE,
                f"PR #{pr} 目标分支 {base_branch} 不在 allowed_base_branches {charter.get('allowed_base_branches', [])}",
            )

        # ③ 审核 PR 绑定、SHA、required_lanes、重画门禁
        rs = task.get("review_state", {}) if isinstance(task.get("review_state"), dict) else {}
        rs_pr = rs.get("pr")
        if not _is_strict_int(rs_pr) or rs_pr != pr:
            raise HiveError(EXIT_GATE, f"review_state.pr ({rs_pr}) 与 --pr ({pr}) 不一致，拒绝跨 PR 串合")
        reviewed_sha = str(rs.get("head_sha", "")).strip()
        remote_head_oid = str(pr_data.get("headRefOid", "")).strip()
        if not reviewed_sha or reviewed_sha.lower() != remote_head_oid.lower():
            raise HiveError(
                EXIT_GATE,
                f"review_state.head_sha ({reviewed_sha}) 与远端 headRefOid ({remote_head_oid}) 不一致",
            )
        if task.get("rewrite_pending_review") is True:
            raise HiveError(EXIT_GATE, "重画后尚未完成独立重审（rewrite_pending_review=true），禁止合入")
        if _sha_matches_any(reviewed_sha, task.get("rewrite_excluded_shas", [])):
            raise HiveError(EXIT_GATE, f"reviewed_sha {reviewed_sha} 位于 rewrite_excluded_shas，禁止合入")
        if int(rs.get("rewrite_epoch", -1)) != int(task.get("rewrite_epoch", 0)):
            raise HiveError(EXIT_GATE, "review_state.rewrite_epoch 与当前 rewrite_epoch 不一致")
        req_lanes = rs.get("required_lanes", [])
        lanes_map = rs.get("lanes", {})
        if not isinstance(req_lanes, list) or len(req_lanes) < 1 or not isinstance(lanes_map, dict):
            raise HiveError(EXIT_GATE, "缺少有效的审核 required_lanes")
        if not (set(req_lanes) <= set(lanes_map.keys())):
            raise HiveError(
                EXIT_GATE,
                f"重审 lane 未齐（required={req_lanes}, actual={sorted(lanes_map.keys())}）",
            )

        # ④ 阻断 / 高危清零（从 lane 派生复算防篡改）
        derived = _derive_merge_ready_counts(lanes_map)
        cached = task.get("merge_ready_counts", {})
        if derived["blocking"] != 0 or derived["high"] != 0:
            raise HiveError(
                EXIT_GATE,
                f"仍存在未清零阻断/高危发现（blocking={derived['blocking']}, high={derived['high']}）",
            )
        if int(cached.get("blocking", 0)) != 0 or int(cached.get("high", 0)) != 0:
            raise HiveError(EXIT_GATE, "merge_ready_counts 显示仍有阻断/高危未清零")

        # ⑤ 双向挂载与禁自动关单词
        pr_body = str(pr_data.get("body", ""))
        parent_info = _require_gh_json(
            ["issue", "view", str(parent), "--repo", charter["repo"], "--json", "number,body,updatedAt"],
            cwd=repo_path,
            action="gh issue view（核验父单挂载）",
        )
        if not isinstance(parent_info, dict):
            raise HiveError(EXIT_EXTERNAL, "父单 gh issue view 返回非 JSON 对象")
        parent_body = str(parent_info.get("body", ""))
        pre_parent_updated_at = str(parent_info.get("updatedAt", ""))
        pre_child_updated_at: str | None = None

        if _auto_close_regex(parent).search(pr_body):
            raise HiveError(EXIT_GATE, f"PR #{pr} 正文含禁用的自动关父单词（#{parent}）")

        parent_lines = _count_issue_ref_lines(parent_body, pr)
        if parent_lines != 1:
            raise HiveError(
                EXIT_GATE,
                f"父单 #{parent} 分拣表须恰好命中 1 行 #{pr}（当前命中 {parent_lines} 行），拒绝合入",
            )

        if kind == "child_issue":
            assert issue is not None
            if not _link_issue_regex(issue).search(pr_body):
                raise HiveError(EXIT_GATE, f"PR #{pr} 正文缺少双向挂载标记「关联 issue：#{issue}」")
            if _auto_close_regex(issue).search(pr_body):
                raise HiveError(EXIT_GATE, f"PR #{pr} 正文含禁用的自动关单词（Closes/Fixes/Resolves #{issue}）")
            child_info = _require_gh_json(
                ["issue", "view", str(issue), "--repo", charter["repo"], "--json", "number,body,updatedAt"],
                cwd=repo_path,
                action="gh issue view（核验子单挂载）",
            )
            if not isinstance(child_info, dict):
                raise HiveError(EXIT_EXTERNAL, "子单 gh issue view 返回非 JSON 对象")
            child_body = str(child_info.get("body", ""))
            pre_child_updated_at = str(child_info.get("updatedAt", ""))
            child_lines = _count_issue_ref_lines(child_body, pr)
            if child_lines != 1:
                raise HiveError(
                    EXIT_GATE,
                    f"子单 #{issue} 正文须恰好命中 1 行 #{pr}（当前命中 {child_lines} 行），拒绝合入",
                )
        else:
            if not head_branch.startswith(WHITELIST_BRANCH_PREFIXES):
                raise HiveError(EXIT_GATE, f"白名单 PR #{pr} 分支 {head_branch} 须以 fix/ 或 task/ 开头")
            if not _link_issue_regex(parent).search(pr_body):
                raise HiveError(EXIT_GATE, f"白名单 PR #{pr} 缺少「关联 issue：#{parent}」")
            if not _origin_issue_regex(parent).search(pr_body):
                raise HiveError(EXIT_GATE, f"白名单 PR #{pr} 缺少「源自：#{parent}」")

        # ⑦ 先校验 worktree 干净与 HEAD，⑥ 依赖其本地对象检查 PR 变更树大二进制
        wt_str = str(task.get("worktree", "")).strip()
        if not wt_str:
            raise HiveError(EXIT_GATE, f"任务 {task_key} 未登记 worktree，无法校验本地工作区与变更树")
        wt = Path(wt_str)
        if not wt.exists() or not wt.is_dir():
            raise HiveError(EXIT_GATE, f"任务 worktree 目录不存在：{wt}")
        wt_status = _run_proc(["git", "-C", str(wt), "status", "--porcelain=v1", "-uall"])
        if wt_status.returncode != 0 or wt_status.stdout.strip() != "":
            raise HiveError(EXIT_GATE, f"worktree 不干净，禁止合入：{wt}")
        wt_head = _run_proc(["git", "-C", str(wt), "rev-parse", "HEAD"])
        if wt_head.returncode != 0 or wt_head.stdout.strip().lower() != reviewed_sha.lower():
            raise HiveError(
                EXIT_GATE,
                f"worktree HEAD ({wt_head.stdout.strip()}) 与 reviewed_head_sha ({reviewed_sha}) 不一致",
            )

        # ⑥ 变更树无 > 1MB 新增未声明二进制
        pr_files = pr_data.get("files", [])
        if not isinstance(pr_files, list):
            pr_files = []
        _check_no_large_undeclared_binary(wt, reviewed_sha, base_branch, pr_body, pr_files)

        # 二段式屏障：持锁复验租约后执行 gh pr merge --match-head-commit
        charter = _load_and_verify_lease_locked(
            common_git_dir,
            parent,
            required_action="merge_pr",
            issue=issue,
            pr=pr,
            check_wall=True,
        )
        merge_out = _require_gh_ok(
            [
                "pr",
                "merge",
                str(pr),
                "--repo",
                charter["repo"],
                f"--{method}",
                "--match-head-commit",
                reviewed_sha,
            ],
            cwd=wt,
            action="gh pr merge",
        ).strip()

        # 优先尝试取 merge_commit_sha；即使二次查询失败也绝不丢失已合并 checkpoint
        merge_commit_sha = ""
        try:
            after_pr = _require_gh_json(
                ["pr", "view", str(pr), "--repo", charter["repo"], "--json", "mergeCommit"],
                cwd=wt,
                action="gh pr view（读取 mergeCommit）",
            )
            mc = after_pr.get("mergeCommit") if isinstance(after_pr, dict) else None
            if isinstance(mc, dict) and mc.get("oid"):
                merge_commit_sha = str(mc["oid"]).strip()
        except HiveError:
            m_sha = re.search(r"\b([0-9a-f]{40})\b", merge_out)
            if m_sha:
                merge_commit_sha = m_sha.group(1)

        task["stage"] = "merged"
        task["pr"] = pr
        task["merge_checkpoint"] = {
            "merge_commit_sha": merge_commit_sha,
            "child_synced": False,
            "parent_synced": False,
            "worktree_cleaned": False,
        }
        task["updated_at"] = iso_now_z()
        atomic_write_json(task_path_for(common_git_dir, parent, task_key), task)

        if kind == "whitelist_pr" and head_branch.startswith(UNPLANNED_FIX_PREFIX):
            fixes = list(charter.get("unplanned_fix_prs", []))
            if pr not in fixes:
                fixes.append(pr)
                charter["unplanned_fix_prs"] = fixes
                atomic_write_json(cp_path, charter)

        append_event(
            common_git_dir,
            parent,
            "pr_merged",
            task_key,
            issue,
            pr,
            "orchestrator",
            {"method": method, "head_sha": reviewed_sha, "merge_commit_sha": merge_commit_sha},
        )

        # 后半程同步：若遇 502/并发冲突抛 EXIT_EXTERNAL，merge_checkpoint 已持久化供 --reconcile 续做
        cleanup_info = _run_merge_post_sync(
            common_git_dir=common_git_dir,
            repo_path=repo_path,
            parent=parent,
            charter=charter,
            task=task,
            task_key=task_key,
            pr=pr,
            pre_child_updated_at=pre_child_updated_at,
            pre_parent_updated_at=pre_parent_updated_at,
            cleanup_worktree=bool(args.cleanup_worktree),
        )
    return {
        "ok": True,
        "command": "merge",
        "reconcile": False,
        "task_key": task_key,
        "pr": pr,
        "merge_commit_sha": merge_commit_sha,
        "merge_checkpoint": task.get("merge_checkpoint"),
        "branch_deleted": cleanup_info["branch_deleted"],
        "warnings": cleanup_info["warnings"],
    }


# ---------------------------------------------------------------------------
# 子命令 6：report（战后体检单 + --relay-task 干净接力包）
# ---------------------------------------------------------------------------

def cmd_report(args: argparse.Namespace) -> dict[str, Any]:
    repo_path = Path(args.repo_path)
    repo_root = resolve_repo_root(repo_path)
    common_git_dir = resolve_common_git_dir(repo_path)
    parent = _resolve_parent_optional(common_git_dir, args.parent)
    hd = hive_dir_for(common_git_dir, parent)
    cp = charter_path_for(common_git_dir, parent)
    if not cp.exists():
        raise HiveError(EXIT_GATE, f"未找到父单 #{parent} 的宪章：{cp}")

    relay_key = (args.relay_task or "").strip()
    if relay_key:
        if not re.match(r"^(?:issue|pr)-\d+$", relay_key):
            raise HiveError(EXIT_ARG_SCHEMA, f"非法 --relay-task：{relay_key}（期望 issue-<I> 或 pr-<P>）")
        with file_lock(hd / ".lock"):
            charter = read_json_file(cp, error_code=EXIT_GATE)
            task = _load_task_or_fail(common_git_dir, parent, relay_key)
            wt_str = str(task.get("worktree", "")).strip()
            diff_stat = ""
            if wt_str and Path(wt_str).exists():
                wt = Path(wt_str)
                base_list = charter.get("allowed_base_branches", [])
                base_ref = _find_base_ref(wt, base_list[0]) if base_list else None
                if base_ref is not None:
                    ds_proc = _run_proc(["git", "-C", str(wt), "diff", "--stat", f"{base_ref}...HEAD"])
                    diff_stat = ds_proc.stdout.strip() if ds_proc.returncode == 0 else ""
                if not diff_stat:
                    ds_proc = _run_proc(["git", "-C", str(wt), "diff", "--stat"])
                    diff_stat = ds_proc.stdout.strip() if ds_proc.returncode == 0 else ""
            task["relay_count"] = int(task.get("relay_count", 0)) + 1
            task["updated_at"] = iso_now_z()
            atomic_write_json(task_path_for(common_git_dir, parent, relay_key), task)
            append_event(
                common_git_dir,
                parent,
                "context_relay",
                relay_key,
                task.get("issue"),
                task.get("pr"),
                "orchestrator",
                {"relay_count": task["relay_count"]},
            )
        return {
            "ok": True,
            "command": "report",
            "mode": "relay",
            "task_key": relay_key,
            "relay_count": task["relay_count"],
            "relay_pack": {
                "task_key": relay_key,
                "kind": task.get("kind"),
                "issue": task.get("issue"),
                "pr": task.get("pr"),
                "branch": task.get("branch"),
                "worktree": task.get("worktree"),
                "stage": task.get("stage"),
                "rewrite_epoch": task.get("rewrite_epoch"),
                "diff_stat": diff_stat,
                "open_findings": task.get("open_findings", []),
                "tabu": task.get("tabu", []),
                "verify_commands": task.get("verify_commands", []),
            },
        }

    with file_lock(hd / ".lock", shared=True):
        tasks_dir = hd / "tasks"
        tasks: list[dict[str, Any]] = []
        if tasks_dir.exists():
            for tp in sorted(tasks_dir.glob("*.json")):
                t = read_json_file(tp, error_code=EXIT_GATE)
                if isinstance(t, dict):
                    tasks.append(t)
        events = read_events(common_git_dir, parent)

    timestamps: list[datetime] = []
    timed_events: list[tuple[datetime, dict[str, Any]]] = []
    per_task_rounds: dict[str, int] = {}
    per_task_bh: dict[str, int] = {}
    per_task_pre: dict[str, int] = {}
    arbiter_blocked = 0

    for ev in events:
        ts = parse_iso_utc(str(ev.get("ts", "")))
        if ts is not None:
            timestamps.append(ts)
            timed_events.append((ts, ev))
        etype = ev.get("event", "")
        tkey = str(ev.get("task_key", ""))
        detail = ev.get("detail", {}) if isinstance(ev.get("detail"), dict) else {}
        if etype == "review_recorded":
            r = detail.get("round", 0)
            if _is_strict_int(r):
                per_task_rounds[tkey] = max(per_task_rounds.get(tkey, 0), r)
            cnts = detail.get("counts", {})
            if isinstance(cnts, dict):
                per_task_bh[tkey] = per_task_bh.get(tkey, 0) + int(cnts.get("blocking", 0)) + int(cnts.get("high", 0))
                per_task_pre[tkey] = per_task_pre.get(tkey, 0) + int(cnts.get("pre_existing", 0))
        elif etype == "arbiter_blocked":
            arbiter_blocked += 1

    timed_events.sort(key=lambda pair: pair[0])
    lock_open = False
    human_wait_min = 0.0
    prev_ts: datetime | None = None
    for ts, ev in timed_events:
        if prev_ts is not None:
            gap = (ts - prev_ts).total_seconds() / 60.0
            if lock_open or gap >= 30.0:
                human_wait_min += max(0.0, gap)
        etype = ev.get("event", "")
        if etype in ("charter_revoke", "charter_halt"):
            lock_open = True
        elif etype == "charter_resumed":
            lock_open = False
        prev_ts = ts

    timestamps.sort()
    total_span_min = 0.0
    if len(timestamps) >= 2:
        total_span_min = (timestamps[-1] - timestamps[0]).total_seconds() / 60.0
    if human_wait_min > total_span_min:
        human_wait_min = total_span_min
    active_wall_min = max(0.0, total_span_min - human_wait_min)

    main_repo = main_repo_from_common_dir(common_git_dir)
    all_wts = _collect_worktree_paths(repo_root)
    residual_wts = [str(p) for p in all_wts if p.resolve() != main_repo.resolve()]

    task_summaries = []
    for t in tasks:
        tk = str(t.get("task_key", ""))
        cur_round = int(t.get("review_state", {}).get("round", 0)) if isinstance(t.get("review_state"), dict) else 0
        task_summaries.append(
            {
                "task_key": tk,
                "kind": t.get("kind"),
                "issue": t.get("issue"),
                "pr": t.get("pr"),
                "stage": t.get("stage"),
                "rounds": max(per_task_rounds.get(tk, 0), cur_round),
                "rewrite_epoch": int(t.get("rewrite_epoch", 0)),
                "relay_count": int(t.get("relay_count", 0)),
                "oscillation_warning": bool(t.get("oscillation_warning", False)),
                "blocking_high_intercepted": per_task_bh.get(tk, 0),
                "pre_existing_intercepted": per_task_pre.get(tk, 0),
            }
        )

    return {
        "ok": True,
        "command": "report",
        "mode": "summary",
        "parent_issue": parent,
        "event_count": len(events),
        "total_span_minutes": round(total_span_min, 2),
        "human_wait_estimate_minutes": round(human_wait_min, 2),
        "active_wall_minutes": round(active_wall_min, 2),
        "total_blocking_high_intercepted": sum(per_task_bh.values()),
        "total_pre_existing_intercepted": sum(per_task_pre.values()),
        "total_arbiter_blocked": arbiter_blocked,
        "residual_worktrees": residual_wts,
        "tasks": task_summaries,
    }


# ---------------------------------------------------------------------------
# 参数解析与输出渲染
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    common_sub = JsonFriendlyArgumentParser(add_help=False)
    common_sub.add_argument("--repo", dest="repo_path", default=argparse.SUPPRESS, help="本地 Git 仓库路径")
    common_sub.add_argument("--parent", dest="parent", type=int, default=argparse.SUPPRESS, help="父单号")
    common_sub.add_argument("--json", dest="json_output", action="store_true", default=argparse.SUPPRESS, help="输出结构化 JSON")

    common_pj = JsonFriendlyArgumentParser(add_help=False)
    common_pj.add_argument("--parent", dest="parent", type=int, default=argparse.SUPPRESS, help="父单号")
    common_pj.add_argument("--json", dest="json_output", action="store_true", default=argparse.SUPPRESS, help="输出结构化 JSON")

    parser = JsonFriendlyArgumentParser(
        prog="hive.py",
        description="spec-flow 交付期极薄确定性控制面（6 原语 + 跨 worktree 临时黑板）",
    )
    parser.add_argument("--repo", dest="repo_path", default=".", help="本地 Git 仓库路径（默认 .）")
    parser.add_argument("--parent", dest="parent", type=int, default=None, help="父单号")
    parser.add_argument("--json", dest="json_output", action="store_true", default=False, help="输出结构化 JSON")

    top_sub = parser.add_subparsers(dest="command", required=True)

    # charter
    p_charter = top_sub.add_parser("charter", parents=[common_pj], help="交付宪章生命周期管理")
    ch_sub = p_charter.add_subparsers(dest="subcommand", required=True)

    p_ch_init = ch_sub.add_parser("init", parents=[common_pj], help="签署并初始化《交付宪章》")
    p_ch_init.add_argument("--repo", dest="gh_repo", required=True, help="GitHub 仓 slug（owner/repo）")
    p_ch_init.add_argument("--base-branches", required=True, help="允许合入的目标分支（逗号分隔）")
    p_ch_init.add_argument("--issues", required=True, help="授权子单号清单（逗号分隔）")
    p_ch_init.add_argument("--quote", required=True, help="用户显式签署原话")
    p_ch_init.add_argument("--allowed-actions", default=None, help="授权动作（逗号分隔，默认全 4 项）")
    p_ch_init.add_argument("--orchestrator-client", default="", help="主控客户端标识")
    p_ch_init.add_argument("--orchestrator-session-id", default="", help="主控会话 ID")
    p_ch_init.add_argument("--arbiter-cli", default="", help="裁决官 CLI（agy|claude|codex）")
    p_ch_init.add_argument("--design-session", default="", help="原设计会话 ID")
    p_ch_init.add_argument("--project-cwd", default="", help="裁决官工作目录")
    p_ch_init.add_argument("--no-fork-session", action="store_true", default=False, help="禁用会话 fork 标记")
    p_ch_init.add_argument("--max-wall-minutes", type=int, default=180, help="最大墙钟分钟预算")
    p_ch_init.add_argument("--max-unplanned-fix-prs", type=int, default=2, help="白名单 fix/* PR 上限")
    p_ch_init.add_argument("--max-review-rounds", type=int, default=3, help="最大审核轮次")
    p_ch_init.add_argument("--max-rewrites", type=int, default=1, help="最大重画次数")
    p_ch_init.set_defaults(func=cmd_charter_init)

    p_ch_status = ch_sub.add_parser("status", parents=[common_sub], help="查看宪章与任务摘要")
    p_ch_status.set_defaults(func=cmd_charter_status)

    p_ch_revoke = ch_sub.add_parser("revoke", parents=[common_sub], help="撤权锁定宪章")
    p_ch_revoke.add_argument("--reason", required=True, help="撤权原因")
    p_ch_revoke.set_defaults(func=cmd_charter_revoke)

    p_ch_halt = ch_sub.add_parser("halt", parents=[common_sub], help="停机锁定宪章")
    p_ch_halt.add_argument("--reason", required=True, help="停机原因")
    p_ch_halt.set_defaults(func=cmd_charter_halt)

    p_ch_resume = ch_sub.add_parser("resume", parents=[common_sub], help="凭带外人类凭证解除锁定")
    p_ch_resume.add_argument("--proof-comment-url", default="", help="父单恢复评论 URL")
    p_ch_resume.add_argument("--proof-nonce-file", default="", help="一次性人工 nonce 文件路径")
    p_ch_resume.set_defaults(func=cmd_charter_resume)

    p_ch_clear = ch_sub.add_parser("clear", parents=[common_sub], help="核验竣工并清理/归档黑板")
    p_ch_clear.add_argument("--abandon", action="store_true", default=False, help="异常放弃并归档流水")
    p_ch_clear.add_argument("--reason", default="", help="放弃原因（--abandon 必填）")
    p_ch_clear.set_defaults(func=cmd_charter_clear)

    # task
    p_task = top_sub.add_parser("task", parents=[common_sub], help="任务热态写入与重画标记")
    tk_sub = p_task.add_subparsers(dest="subcommand", required=True)

    p_tk_up = tk_sub.add_parser("upsert", parents=[common_sub], help="新增或更新任务状态")
    p_tk_up.add_argument("--issue", type=int, default=None, help="常规子单号")
    p_tk_up.add_argument("--whitelist-pr", dest="whitelist_pr", type=int, default=None, help="白名单 PR 号")
    p_tk_up.add_argument("--pr", type=int, default=None, help="关联 PR 号")
    p_tk_up.add_argument("--branch", default=None, help="工作分支")
    p_tk_up.add_argument("--worktree", default=None, help="worktree 路径")
    p_tk_up.add_argument("--stage", default=None, help="任务阶段")
    p_tk_up.add_argument("--add-tabu", action="append", default=[], help="追加避坑禁忌项")
    p_tk_up.add_argument("--verify-cmd", action="append", default=[], help="追加自证命令")
    p_tk_up.set_defaults(func=cmd_task_upsert)

    p_tk_rw = tk_sub.add_parser("mark-rewrite", parents=[common_sub], help="标记重画并拉黑旧 SHA")
    p_tk_rw.add_argument("--issue", type=int, default=None, help="常规子单号")
    p_tk_rw.add_argument("--whitelist-pr", dest="whitelist_pr", type=int, default=None, help="白名单 PR 号")
    p_tk_rw.add_argument("--base-sha", required=True, help="被重画淘汰的旧 SHA")
    p_tk_rw.add_argument("--reason", required=True, help="重画原因")
    p_tk_rw.set_defaults(func=cmd_task_mark_rewrite)

    # record-review
    p_rr = top_sub.add_parser("record-review", parents=[common_sub], help="校验、分桶记录并原样贴评审报告")
    p_rr.add_argument("--issue", type=int, default=None, help="常规子单号")
    p_rr.add_argument("--whitelist-pr", dest="whitelist_pr", type=int, default=None, help="白名单 PR 号")
    p_rr.add_argument("--pr", type=int, required=True, help="PR 号")
    p_rr.add_argument("--lane", required=True, help="审核路（A|B|single）")
    p_rr.add_argument("--tier", required=True, help="审核档位（light|heavy）")
    p_rr.add_argument("--round", type=int, required=True, help="审核轮次（1|2|3）")
    p_rr.add_argument("--head-sha", required=True, help="被审提交 SHA")
    p_rr.add_argument("--report-json", required=True, help="评审报告 JSON 文件路径")
    p_rr.set_defaults(func=cmd_record_review)

    # consult
    p_cs = top_sub.add_parser("consult", parents=[common_sub], help="只读咨询裁决官（快照防改仓 + 红线留评）")
    p_cs.add_argument("--issue", type=int, default=None, help="常规子单号")
    p_cs.add_argument("--whitelist-pr", dest="whitelist_pr", type=int, default=None, help="白名单 PR 号")
    p_cs.add_argument("--pr", type=int, required=True, help="PR 号")
    p_cs.add_argument("--question-file", required=True, help="裁决问题文件路径")
    p_cs.add_argument("--timeout", type=int, default=180, help="超时秒数（默认 180）")
    p_cs.add_argument("--no-resume", action="store_true", default=False, help="不续接原设计会话")
    p_cs.add_argument("--dry-run", action="store_true", default=False, help="仅打印将执行的命令与 stdin 摘要")
    p_cs.set_defaults(func=cmd_consult)

    # merge
    p_mg = top_sub.add_parser("merge", parents=[common_sub], help="两段式屏障 + 7 项原子强核合入 PR")
    p_mg.add_argument("--issue", type=int, default=None, help="常规子单号")
    p_mg.add_argument("--whitelist-pr", dest="whitelist_pr", type=int, default=None, help="白名单 PR 号")
    p_mg.add_argument("--pr", type=int, required=True, help="PR 号")
    p_mg.add_argument("--method", default="merge", help="合并方式（merge|squash）")
    p_mg.add_argument("--cleanup-worktree", action="store_true", default=False, help="合入后移除 worktree 与已合入分支")
    p_mg.add_argument("--reconcile", action="store_true", default=False, help="幂等续做后半程同步")
    p_mg.set_defaults(func=cmd_merge)

    # report
    p_rp = top_sub.add_parser("report", parents=[common_sub], help="输出战后体检单或干净接力包")
    p_rp.add_argument("--relay-task", default="", help="抽取指定任务（issue-<I> 或 pr-<P>）干净接力包")
    p_rp.set_defaults(func=cmd_report)

    return parser


def _print_human(result: dict[str, Any]) -> None:
    cmd = result.get("command", "")
    if cmd == "report" and result.get("mode") == "relay":
        rp = result["relay_pack"]
        print(f"# 干净接力包：{rp['task_key']}（第 {result['relay_count']} 次接力）")
        print(f"- stage={rp['stage']} epoch={rp['rewrite_epoch']} pr={rp['pr']} branch={rp['branch']}")
        print(f"- worktree={rp['worktree']}")
        print("\n## diff --stat\n" + (rp["diff_stat"] or "(empty)"))
        print("\n## open_findings")
        for f in rp["open_findings"]:
            print(f"- [{f.get('severity')}] {f.get('file')}:{f.get('line')} {f.get('summary')}")
        print("\n## tabu")
        for t in rp["tabu"]:
            print(f"- {t}")
        print("\n## verify_commands")
        for v in rp["verify_commands"]:
            print(f"- {v}")
        return
    if cmd == "report":
        print(f"# 交付体检单：父单 #{result['parent_issue']}")
        print(
            f"- 总跨度：{result['total_span_minutes']}m | 人等间隙估算：{result['human_wait_estimate_minutes']}m "
            f"| 活跃墙钟：{result['active_wall_minutes']}m"
        )
        print(
            f"- 拦截阻断/高危：{result['total_blocking_high_intercepted']} | Pre-existing：{result['total_pre_existing_intercepted']} "
            f"| 裁决拦截：{result['total_arbiter_blocked']}"
        )
        print(f"- 残留 worktree：{', '.join(result['residual_worktrees']) or '无'}")
        for t in result["tasks"]:
            print(
                f"  - {t['task_key']} stage={t['stage']} rounds={t['rounds']} "
                f"rewrite={t['rewrite_epoch']} relay={t['relay_count']} osc={t['oscillation_warning']}"
            )
        return
    print(json.dumps(result, ensure_ascii=False, indent=2))


def main(argv: list[str] | None = None) -> int:
    raw_argv = sys.argv[1:] if argv is None else argv
    want_json = "--json" in raw_argv
    parser = build_parser()
    try:
        args = parser.parse_args(raw_argv)
        want_json = bool(getattr(args, "json_output", want_json))
        result = args.func(args)
        if want_json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            _print_human(result)
        return EXIT_OK
    except HiveError as exc:
        if want_json:
            payload: dict[str, Any] = {
                "ok": False,
                "exit_code": exc.code,
                "error": exc.message,
            }
            if exc.detail:
                payload["detail"] = exc.detail
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        sys.stderr.write(f"[hive exit {exc.code}] {exc.message}\n")
        return exc.code


if __name__ == "__main__":
    raise SystemExit(main())
