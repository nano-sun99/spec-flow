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
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})([A-Za-z0-9_-]*)\s*$")
STATUS_RE = re.compile(r"^\[(hive-parked|hive-resume)\](?:\s|$)")
LINK_ISSUE_RE = re.compile(r"关联\s*issue[：:]\s*#(\d+)", re.IGNORECASE)
BRANCH_ISSUE_RE = re.compile(r"^issue/(\d+)$")


class WaveError(Exception):
    def __init__(self, code: int, message: str) -> None:
        super().__init__(message); self.code, self.message = code, message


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
    if explicit:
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


def _parse_flow_item(raw: str) -> dict[str, Any]:
    s = raw.strip()[2:].strip() if raw.strip().startswith("- ") else raw.strip()
    if not (s.startswith("{") and s.endswith("}")):
        raise WaveError(EXIT_ARG, f"wave-dag 行格式非法（须为 '- {{ ... }}' 或 JSON 数组）：{raw}")
    inner, out, i, n = s[1:-1], {}, 0, len(s) - 2
    while i < n:
        while i < n and inner[i] in " ,\t":
            i += 1
        if i >= n:
            break
        k0 = i
        while i < n and inner[i] not in ": \t":
            i += 1
        key = inner[k0:i].strip().strip("\"'")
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
            end = inner.find("]", i)
            if end == -1:
                raise WaveError(EXIT_ARG, f"wave-dag 数组未闭合：{raw}")
            try:
                out[key] = [int(x.strip().lstrip("#")) for x in inner[i + 1:end].split(",") if x.strip()]
            except ValueError as exc:
                raise WaveError(EXIT_ARG, f"wave-dag {key} 须为正整数列表：{raw}") from exc
            i = end + 1
        elif inner[i] in "\"'":
            q, i, buf = inner[i], i + 1, []
            while i < n and inner[i] != q:
                if inner[i] == "\\" and i + 1 < n:
                    i += 1
                buf.append(inner[i]); i += 1
            if i >= n:
                raise WaveError(EXIT_ARG, f"wave-dag 字符串未闭合：{raw}")
            out[key] = "".join(buf); i += 1
        else:
            v0 = i
            while i < n and inner[i] != ",":
                i += 1
            val = inner[v0:i].strip()
            out[key] = int(val) if re.fullmatch(r"-?\d+", val) else val
    return out


def parse_wave_dag(body: str) -> list[dict[str, Any]]:
    blocks, fence, cur = [], None, []
    for ln in body.splitlines():
        fm = FENCE_RE.match(ln)
        if fm:
            tok = fm.group(1)
            if fence is None:
                fence, cur = (tok[0], len(tok)), []
            elif tok[0] == fence[0] and len(tok) >= fence[1] and not fm.group(2):
                blocks.append(cur); fence = None
            continue
        if fence is not None:
            cur.append(ln)
    dag_lines = next(([x for x in b if x.strip()][1:] for b in blocks if [x for x in b if x.strip()] and [x for x in b if x.strip()][0].strip().lower() in ("# wave-dag", "wave-dag:")), None)
    if dag_lines is None:
        raise WaveError(EXIT_ARG, "父单正文未找到含 '# wave-dag' 标记的代码块")
    raw_text = "\n".join(dag_lines).strip()
    if raw_text.startswith("["):
        try:
            items = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise WaveError(EXIT_ARG, f"wave-dag JSON 解析失败：{exc}") from exc
        if not isinstance(items, list):
            raise WaveError(EXIT_ARG, "wave-dag JSON 须为数组")
    else:
        items = [_parse_flow_item(ln) for ln in dag_lines if ln.strip() and not ln.strip().startswith("#")]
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


def _is_parked(comments: list[Any]) -> bool:
    last = ""
    for c in comments:
        body = c.get("body", "") if isinstance(c, dict) and isinstance(c.get("body"), str) else ""
        fence: tuple[str, int] | None = None
        for ln in body.splitlines():
            fm = FENCE_RE.match(ln)
            if fm:
                tok = fm.group(1)
                if fence is None:
                    fence = (tok[0], len(tok))
                elif tok[0] == fence[0] and len(tok) >= fence[1] and not fm.group(2):
                    fence = None
                continue
            if fence is None:
                m = STATUS_RE.match(ln)
                if m:
                    last = m.group(1)
    return last == "hive-parked"


def _pr_issues_for_state(repo: str, state: str, cwd: Path) -> set[int]:
    prs = _gh_json(["pr", "list", "--repo", repo, "--state", state, "--limit", "100", "--json", "number,headRefName,body"], cwd, f"gh pr list ({state})")
    found: set[int] = set()
    if isinstance(prs, list):
        for pr in prs:
            if not isinstance(pr, dict):
                continue
            bm = BRANCH_ISSUE_RE.match(str(pr.get("headRefName", "")))
            if bm:
                found.add(int(bm.group(1)))
            for lm in LINK_ISSUE_RE.finditer(str(pr.get("body", ""))):
                found.add(int(lm.group(1)))
    return found


def _active_worktree_issues(cwd: Path) -> set[int]:
    git_bin = os.environ.get("WAVE_READY_GIT_BIN", "").strip() or "git"
    out = _run([git_bin, "worktree", "list", "--porcelain"], cwd, "git worktree list", timeout=10)
    return {
        int(m.group(1))
        for ln in out.splitlines() if ln.startswith("branch refs/heads/")
        for m in [BRANCH_ISSUE_RE.match(ln[len("branch refs/heads/"):].strip())] if m
    }


def compute_queue(parent: int, repo: str, cwd: Path) -> dict[str, Any]:
    parent_obj = _gh_json(["issue", "view", str(parent), "--repo", repo, "--json", "number,title,body,state"], cwd, "gh issue view parent")
    if not isinstance(parent_obj, dict) or not isinstance(parent_obj.get("body"), str):
        raise WaveError(EXIT_EXTERNAL, f"无法读取父单 #{parent} 正文")
    tasks = parse_wave_dag(parent_obj["body"])
    wt_issues = _active_worktree_issues(cwd)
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
        st, reason = str(iv.get("state", "")).upper(), str(iv.get("stateReason") or "").upper()
        if st == "CLOSED" and reason == "NOT_PLANNED":
            cancelled_ids.add(iid)
        elif st == "CLOSED" or (iid in merged_pr_issues and iid not in open_pr_issues):
            done_ids.add(iid)
        elif _is_parked(iv.get("comments", []) if isinstance(iv.get("comments"), list) else []):
            parked_ids.add(iid)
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
        res = compute_queue(args.parent, _resolve_repo(args.repo, cwd), cwd)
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
