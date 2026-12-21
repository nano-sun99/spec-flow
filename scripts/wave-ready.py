#!/usr/bin/env python3
"""无状态父单 wave-dag 就绪队列计算工具（纯只读、零外部依赖、零本地状态）。"""
from __future__ import annotations

import argparse, json, os, re, subprocess, sys
from pathlib import Path
from typing import Any

EXIT_OK, EXIT_ARG, EXIT_EXTERNAL = 0, 2, 4
GH_TIMEOUT = 30
VALID_MODES = frozenset({"real", "contract_mock", "integration"})
REPO_RE = re.compile(r"^(?!\.\.?/)(?!.*/\.\.?$)[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$")
REMOTE_RE = re.compile(r"^(?:(?:https?|ssh|git)://[^/\s]+/|git@[^:\s]+:)([A-Za-z0-9._-]+/[A-Za-z0-9._-]+?)(?:\.git)?/?$")
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
STATUS_RE = re.compile(r"^\[(hive-parked|hive-resume)\](?:[\s:：]|$)")
LINK_ISSUE_RE = re.compile(r"^\s*(?:[-*]\s*)?关联\s*issue[：:]\s*#(\d+)\b", re.IGNORECASE)
BRANCH_ISSUE_RE = re.compile(r"^issue/(\d+)$")
WT_PATH_ISSUE_RE = re.compile(r"(?:^|[-_/\\])issue[-_/\\](\d+)$")


class WaveError(Exception):
    def __init__(self, code: int, message: str) -> None:
        super().__init__(message); self.code, self.message = code, message


def _next_fence(ln: str, fence: tuple[str, int] | None) -> tuple[tuple[str, int] | None, bool]:
    fm = FENCE_RE.match(ln)
    if not fm:
        return fence, False
    tok, rest = fm.group(1), fm.group(2)
    if fence is None:
        if tok[0] == "`" and "`" in rest:
            return None, False
        return (tok[0], len(tok)), True
    if tok[0] == fence[0] and len(tok) >= fence[1] and not rest.strip():
        return None, True
    return fence, False


def _run(cmd: list[str], cwd: Path, label: str, timeout: int = GH_TIMEOUT) -> str:
    try:
        p = subprocess.run(cmd, cwd=str(cwd), text=True, capture_output=True, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise WaveError(EXIT_EXTERNAL, f"{label} 异常：{exc}") from exc
    if p.returncode != 0:
        raise WaveError(EXIT_EXTERNAL, f"{label} 失败（exit {p.returncode}）：{(p.stderr or p.stdout).strip()}")
    return p.stdout


def _gh_json(args: list[str], cwd: Path, label: str) -> Any:
    gh_bin = os.environ.get("WAVE_READY_GH_BIN", "").strip() or "gh"
    try:
        return json.loads(_run([gh_bin, *args], cwd, label))
    except json.JSONDecodeError as exc:
        raise WaveError(EXIT_EXTERNAL, f"{label} 返回非合法 JSON：{exc}") from exc


def _resolve_repo(explicit: str | None, cwd: Path) -> str:
    if explicit is not None:
        repo = explicit.strip()
        if not REPO_RE.fullmatch(repo):
            raise WaveError(EXIT_ARG, f"--repo 格式非法（须为 owner/repo）：{repo}")
        return repo
    git_bin = os.environ.get("WAVE_READY_GIT_BIN", "").strip() or "git"
    try:
        m = REMOTE_RE.fullmatch(_run([git_bin, "remote", "get-url", "origin"], cwd, "git remote", timeout=10).strip())
        if m and REPO_RE.fullmatch(m.group(1)):
            return m.group(1)
    except WaveError:
        pass
    data = _gh_json(["repo", "view", "--json", "nameWithOwner"], cwd, "gh repo view")
    nwo = str(data.get("nameWithOwner", "")).strip() if isinstance(data, dict) else ""
    if not REPO_RE.fullmatch(nwo):
        raise WaveError(EXIT_EXTERNAL, f"无法推断合法 GitHub 仓库：{nwo!r}")
    return nwo


def _strip_yaml_comment(raw: str) -> str:
    q: str | None = None
    i, n = 0, len(raw)
    while i < n:
        ch = raw[i]
        if q == '"':
            if ch == "\\" and i + 1 < n:
                i += 2; continue
            if ch == '"':
                q = None
        elif q == "'":
            if ch == "'":
                if i + 1 < n and raw[i + 1] == "'":
                    i += 2; continue
                q = None
        else:
            if ch in "\"'":
                q = ch
            elif ch == "#" and (i == 0 or raw[i - 1] in " \t"):
                return raw[:i].rstrip()
        i += 1
    return raw.rstrip()


def _parse_quoted(s: str, i: int, raw: str) -> tuple[str, int]:
    q, i, n, buf = s[i], i + 1, len(s), []
    while i < n:
        ch = s[i]
        if q == "'":
            if ch == "'":
                if i + 1 < n and s[i + 1] == "'":
                    buf.append("'"); i += 2; continue
                return "".join(buf), i + 1
            buf.append(ch); i += 1
        else:
            if ch == "\\" and i + 1 < n:
                i += 1; buf.append(s[i]); i += 1; continue
            if ch == '"':
                return "".join(buf), i + 1
            buf.append(ch); i += 1
    raise WaveError(EXIT_ARG, f"wave-dag 字符串未闭合：{raw}")


def _parse_flow_array(s: str, i: int, raw: str) -> tuple[list[Any], int]:
    i += 1; n = len(s); items: list[Any] = []
    while i < n:
        while i < n and s[i] in " ,\t":
            i += 1
        if i >= n:
            break
        if s[i] == "]":
            return items, i + 1
        if s[i] in "\"'":
            val, i = _parse_quoted(s, i, raw)
            items.append(val)
        else:
            v0 = i
            while i < n and s[i] not in ",]":
                i += 1
            tok = s[v0:i].strip()
            if tok:
                items.append(int(tok.lstrip("#")) if re.fullmatch(r"#?-?\d+", tok) else tok)
    raise WaveError(EXIT_ARG, f"wave-dag 数组未闭合：{raw}")


def _parse_flow_item(raw: str) -> dict[str, Any]:
    s = _strip_yaml_comment(raw).strip()
    s = s[2:].strip() if s.startswith("- ") else s
    if not (s.startswith("{") and s.endswith("}")):
        raise WaveError(EXIT_ARG, f"wave-dag 行格式非法（须为 '- {{ ... }}' 或 JSON 数组）：{raw}")
    inner, out, i, n = s[1:-1], {}, 0, len(s) - 2
    while i < n:
        while i < n and inner[i] in " ,\t":
            i += 1
        if i >= n:
            break
        if inner[i] in "\"'":
            key, i = _parse_quoted(inner, i, raw)
        else:
            k0 = i
            while i < n and inner[i] not in ": \t":
                i += 1
            key = inner[k0:i].strip()
        if not key:
            raise WaveError(EXIT_ARG, f"wave-dag 键名为空：{raw}")
        if key in out:
            raise WaveError(EXIT_ARG, f"wave-dag 存在重复键 {key!r}：{raw}")
        while i < n and inner[i] in " \t":
            i += 1
        if i >= n or inner[i] != ":":
            raise WaveError(EXIT_ARG, f"wave-dag 缺少 ':'：{raw}")
        i += 1
        while i < n and inner[i] in " \t":
            i += 1
        if i >= n:
            raise WaveError(EXIT_ARG, f"wave-dag 字段 {key} 缺值：{raw}")
        if inner[i] == "[":
            out[key], i = _parse_flow_array(inner, i, raw)
        elif inner[i] in "\"'":
            out[key], i = _parse_quoted(inner, i, raw)
        else:
            v0 = i
            while i < n and inner[i] != ",":
                i += 1
            val = inner[v0:i].strip()
            out[key] = int(val) if re.fullmatch(r"-?\d+", val) else val
        while i < n and inner[i] in " \t":
            i += 1
        if i < n and inner[i] != ",":
            raise WaveError(EXIT_ARG, f"wave-dag 字段缺少 ',' 分隔：{raw}")
    return out


def _no_dup_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in pairs:
        if k in out:
            raise WaveError(EXIT_ARG, f"wave-dag JSON 存在重复键：{k!r}")
        out[k] = v
    return out


def parse_wave_dag(body: str) -> list[dict[str, Any]]:
    blocks: list[list[str]] = []
    fence: tuple[str, int] | None = None
    cur: list[str] = []
    for ln in body.splitlines():
        new_fence, is_fence = _next_fence(ln, fence)
        if is_fence:
            if fence is None and new_fence is not None:
                cur = []
            elif fence is not None and new_fence is None:
                blocks.append(cur)
            fence = new_fence
            continue
        if fence is not None:
            cur.append(ln)
    dag_lines: list[str] | None = None
    for b in blocks:
        non_empty = [x for x in b if x.strip()]
        if non_empty and non_empty[0].strip().lower() in ("# wave-dag", "wave-dag:"):
            rest = non_empty[1:]
            while rest and (rest[0].strip().lower() in ("# wave-dag", "wave-dag:") or rest[0].strip().startswith("#")):
                rest = rest[1:]
            dag_lines = rest
            break
    if dag_lines is None:
        raise WaveError(EXIT_ARG, "父单正文未找到含 '# wave-dag' 标记的代码块")
    raw_text = "\n".join(dag_lines).strip()
    if raw_text.startswith("["):
        try:
            items = json.loads(raw_text, object_pairs_hook=_no_dup_pairs)
        except json.JSONDecodeError as exc:
            raise WaveError(EXIT_ARG, f"wave-dag JSON 解析失败：{exc}") from exc
        if not isinstance(items, list):
            raise WaveError(EXIT_ARG, "wave-dag JSON 须为数组")
    else:
        items = [_parse_flow_item(ln) for ln in dag_lines if _strip_yaml_comment(ln).strip()]
    if not items:
        raise WaveError(EXIT_ARG, "wave-dag 为空")
    tasks: list[dict[str, Any]] = []
    seen: set[int] = set()
    for it in items:
        if not isinstance(it, dict):
            raise WaveError(EXIT_ARG, f"wave-dag 条目非对象：{it!r}")
        tid, wave, deps, mode = it.get("id"), it.get("wave"), it.get("blocked_by", []), it.get("mode", "real")
        if type(tid) is not int or tid <= 0 or tid in seen:
            raise WaveError(EXIT_ARG, f"wave-dag id 非法或重复：{tid!r}")
        if type(wave) is not int or wave < 0:
            raise WaveError(EXIT_ARG, f"wave-dag #{tid} wave 须为非负整数：{wave!r}")
        if not isinstance(deps, list) or any(type(d) is not int or d <= 0 for d in deps) or tid in deps:
            raise WaveError(EXIT_ARG, f"wave-dag #{tid} blocked_by 非法或自依赖：{deps!r}")
        if mode not in VALID_MODES:
            raise WaveError(EXIT_ARG, f"wave-dag #{tid} mode 非法（合法：{sorted(VALID_MODES)}）：{mode!r}")
        seen.add(tid)
        entry: dict[str, Any] = {"id": tid, "wave": wave, "blocked_by": deps, "mode": mode}
        if it.get("contract"):
            entry["contract"] = str(it["contract"])
        tasks.append(entry)
    dep_map = {t["id"]: [d for d in t["blocked_by"] if d in seen] for t in tasks}
    color: dict[int, int] = {}

    def dfs(u: int) -> None:
        color[u] = 1
        for v in dep_map[u]:
            if color.get(v) == 1:
                raise WaveError(EXIT_ARG, f"wave-dag 存在循环依赖（涉及 #{u} -> #{v}）")
            if color.get(v, 0) == 0:
                dfs(v)
        color[u] = 2

    for tid in seen:
        if color.get(tid, 0) == 0:
            dfs(tid)
    return sorted(tasks, key=lambda x: (x["wave"], x["id"]))


def _last_status(comments: list[Any]) -> tuple[str, str]:
    last, last_ts = "", ""
    for c in comments:
        body = c.get("body", "") if isinstance(c, dict) and isinstance(c.get("body"), str) else ""
        ts = str(c.get("createdAt") or "") if isinstance(c, dict) else ""
        fence: tuple[str, int] | None = None
        for ln in body.splitlines():
            fence, is_fence = _next_fence(ln, fence)
            if is_fence or fence is not None:
                continue
            m = STATUS_RE.match(ln)
            if m:
                last, last_ts = m.group(1), ts
    return last, last_ts


def _is_parked(comments: list[Any]) -> bool:
    return _last_status(comments)[0] == "hive-parked"


def _extract_linked_issues(body: str) -> set[int]:
    found: set[int] = set()
    fence: tuple[str, int] | None = None
    for ln in body.splitlines():
        fence, is_fence = _next_fence(ln, fence)
        if is_fence or fence is not None:
            continue
        m = LINK_ISSUE_RE.match(ln)
        if m:
            found.add(int(m.group(1)))
    return found


def _pr_issues_for_state(repo: str, state: str, cwd: Path) -> dict[int, str]:
    prs = _gh_json(
        ["pr", "list", "--repo", repo, "--state", state, "--limit", "200", "--json", "number,headRefName,baseRefName,body,mergedAt"],
        cwd, f"gh pr list ({state})",
    )
    if not isinstance(prs, list):
        raise WaveError(EXIT_EXTERNAL, f"gh pr list ({state}) 返回结构非 JSON 数组")
    found: dict[int, str] = {}
    for pr in prs:
        if not isinstance(pr, dict):
            raise WaveError(EXIT_EXTERNAL, f"gh pr list ({state}) 含非对象条目")
        base_ref = str(pr.get("baseRefName") or "")
        if state == "merged" and base_ref.startswith("issue/"):
            continue
        ts = str(pr.get("mergedAt") or "")
        ids: set[int] = set()
        bm = BRANCH_ISSUE_RE.match(str(pr.get("headRefName") or ""))
        if bm:
            ids.add(int(bm.group(1)))
        body = pr.get("body")
        if isinstance(body, str):
            ids.update(_extract_linked_issues(body))
        for iid in ids:
            if iid not in found or ts > found[iid]:
                found[iid] = ts
    return found


def _active_worktree_issues(cwd: Path, allow_non_git: bool = False) -> set[int]:
    git_bin = os.environ.get("WAVE_READY_GIT_BIN", "").strip() or "git"
    try:
        out = _run([git_bin, "worktree", "list", "--porcelain"], cwd, "git worktree list", timeout=10)
    except WaveError as exc:
        if allow_non_git and "not a git repository" in exc.message.lower():
            return set()
        raise
    found: set[int] = set()
    stanzas: list[list[str]] = []
    cur: list[str] = []
    for ln in out.splitlines():
        if not ln.strip():
            if cur:
                stanzas.append(cur); cur = []
        else:
            cur.append(ln.strip())
    if cur:
        stanzas.append(cur)
    for st in stanzas:
        if any(ln == "prunable" or ln.startswith("prunable ") for ln in st):
            continue
        wt_path, branch_ref, detached = "", "", False
        for ln in st:
            if ln.startswith("worktree "):
                wt_path = ln[len("worktree "):].strip()
            elif ln.startswith("branch refs/heads/"):
                branch_ref = ln[len("branch refs/heads/"):].strip()
            elif ln == "detached":
                detached = True
        bm = BRANCH_ISSUE_RE.match(branch_ref) if branch_ref else None
        if bm:
            found.add(int(bm.group(1)))
        elif detached and wt_path:
            pm = WT_PATH_ISSUE_RE.search(wt_path.rstrip("/\\"))
            if pm:
                found.add(int(pm.group(1)))
    return found


def compute_queue(parent: int, repo: str, cwd: Path, allow_non_git: bool = False) -> dict[str, Any]:
    parent_obj = _gh_json(["issue", "view", str(parent), "--repo", repo, "--json", "number,title,body,state"], cwd, "gh issue view parent")
    if not isinstance(parent_obj, dict) or not isinstance(parent_obj.get("body"), str):
        raise WaveError(EXIT_EXTERNAL, f"无法读取父单 #{parent} 正文")
    tasks = parse_wave_dag(parent_obj["body"])
    wt_issues = _active_worktree_issues(cwd, allow_non_git=allow_non_git)
    open_pr_issues = _pr_issues_for_state(repo, "open", cwd)
    merged_pr_issues = _pr_issues_for_state(repo, "merged", cwd)
    all_ids = sorted({t["id"] for t in tasks} | {d for t in tasks for d in t["blocked_by"]})
    states = {
        iid: _gh_json(["issue", "view", str(iid), "--repo", repo, "--json", "number,state,stateReason,comments"], cwd, f"gh issue view #{iid}")
        for iid in all_ids
    }
    done_ids: set[int] = set(); parked_ids: set[int] = set(); cancelled_ids: set[int] = set()
    for iid, iv in states.items():
        if not isinstance(iv, dict):
            raise WaveError(EXIT_EXTERNAL, f"无法读取子单 #{iid}")
        st = str(iv.get("state") or "").upper()
        if st not in ("OPEN", "CLOSED"):
            raise WaveError(EXIT_EXTERNAL, f"子单 #{iid} 状态非法或缺失：{iv.get('state')!r}")
        raw_cmts = iv.get("comments", [])
        if not isinstance(raw_cmts, list):
            raise WaveError(EXIT_EXTERNAL, f"子单 #{iid} comments 字段非数组")
        reason = str(iv.get("stateReason") or "").upper()
        status, status_ts = _last_status(raw_cmts)
        if st == "CLOSED" and reason == "NOT_PLANNED":
            cancelled_ids.add(iid)
        elif st == "CLOSED":
            done_ids.add(iid)
        elif status == "hive-parked":
            parked_ids.add(iid)
        elif iid in merged_pr_issues and iid not in open_pr_issues and iid not in wt_issues:
            merged_ts = merged_pr_issues[iid]
            if not (status == "hive-resume" and status_ts and merged_ts and status_ts > merged_ts):
                done_ids.add(iid)
    done, cancelled, parked, running, ready, blocked = [], [], [], [], [], []
    for t in tasks:
        tid = t["id"]
        if tid in cancelled_ids:
            cancelled.append(t)
        elif tid in done_ids:
            done.append(t)
        elif tid in parked_ids:
            parked.append(t)
        elif tid in wt_issues or tid in open_pr_issues:
            running.append(t)
        else:
            waiting = [d for d in t["blocked_by"] if d not in done_ids]
            if not waiting:
                ready.append(t)
            else:
                blocked.append({
                    **t, "waiting_on": waiting,
                    "waiting_on_parked": [d for d in waiting if d in parked_ids],
                    "waiting_on_cancelled": [d for d in waiting if d in cancelled_ids],
                })
    return {
        "ok": True, "parent": parent, "repo": repo,
        "ready_to_spawn": ready, "running": running, "blocked": blocked,
        "parked": parked, "done": done, "cancelled": cancelled,
        "queue_drained": len(ready) == 0 and len(running) == 0,
    }


def _fmt_task(t: dict[str, Any]) -> str:
    extra = f", contract={t['contract']}" if t.get("contract") else ""
    wait = f" (waiting {','.join('#' + str(d) for d in t['waiting_on'])})" if t.get("waiting_on") else ""
    return f"#{t['id']}[W{t['wave']},mode={t['mode']}{extra}]{wait}"


def main(argv: list[str] | None = None) -> int:
    raw_argv = sys.argv[1:] if argv is None else argv
    as_json = "--json" in raw_argv
    p = argparse.ArgumentParser(description="无状态父单 wave-dag 流式就绪队列计算器")
    p.add_argument("--parent", required=True, type=int)
    p.add_argument("--repo"); p.add_argument("--cwd"); p.add_argument("--json", action="store_true")
    try:
        args = p.parse_args(raw_argv); as_json = args.json
        if args.parent <= 0:
            raise WaveError(EXIT_ARG, f"--parent 必须为正整数：{args.parent}")
        cwd = Path(args.cwd).resolve() if args.cwd else Path.cwd()
        if not cwd.is_dir():
            raise WaveError(EXIT_ARG, f"--cwd 不存在或非目录：{cwd}")
        res = compute_queue(args.parent, _resolve_repo(args.repo, cwd), cwd, allow_non_git=args.repo is not None)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else EXIT_ARG
    except WaveError as exc:
        if as_json:
            print(json.dumps({"ok": False, "exit_code": exc.code, "error": exc.message}, ensure_ascii=False))
        else:
            print(f"ERROR ({exc.code}): {exc.message}", file=sys.stderr)
        return exc.code
    if as_json:
        print(json.dumps(res, ensure_ascii=False))
    else:
        for label, key in (("READY_TO_SPAWN", "ready_to_spawn"), ("RUNNING", "running"), ("PARKED", "parked"), ("BLOCKED", "blocked"), ("DONE", "done"), ("CANCELLED", "cancelled")):
            vals = ", ".join(_fmt_task(t) for t in res[key]) or "(none)"
            print(f"{label}: {vals}")
        print(f"QUEUE_DRAINED: {str(res['queue_drained']).lower()}")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
