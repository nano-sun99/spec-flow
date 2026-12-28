#!/usr/bin/env python3
"""无状态 GitHub 原生 subIssues/blockedBy 就绪队列计算与拆单挂载工具（零依赖、零本地状态）。"""
from __future__ import annotations

import argparse, json, os, re, subprocess, sys
from pathlib import Path
from typing import Any

EXIT_OK, EXIT_ARG, EXIT_EXTERNAL, GH_TIMEOUT = 0, 2, 4, 30
REPO_RE = re.compile(r"^(?!\.\.?/)(?!.*/\.\.?$)[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$")
REMOTE_RE = re.compile(r"^(?:(?:https?|ssh|git)://[^/\s]+/|git@[^:\s]+:)([A-Za-z0-9._-]+/[A-Za-z0-9._-]+?)(?:\.git)?/?$")
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
STATUS_RE = re.compile(r"^\[(hive-parked|hive-resume)\](?:[\s:：]|$)")
LINK_ISSUE_RE = re.compile(r"^\s*(?:[-*]\s*)?关联\s*issue[：:]\s*#(\d+)\b", re.IGNORECASE)
BRANCH_ISSUE_RE = re.compile(r"^issue/(\d+)$")
WT_PATH_ISSUE_RE = re.compile(r"(?:^|[-_/\\])issue[-_/\\](\d+)$")
SUB_ISSUES_Q = "query($owner:String!,$name:String!,$parent:Int!,$cursor:String){repository(owner:$owner,name:$name){issue(number:$parent){number subIssues(first:50,after:$cursor){pageInfo{hasNextPage endCursor} nodes{number title state stateReason repository{nameWithOwner} comments(last:50){pageInfo{hasPreviousPage startCursor} nodes{body createdAt}} blockedBy(first:20){pageInfo{hasNextPage} nodes{number state stateReason repository{nameWithOwner}}}}}}}}"
COMMENTS_BEFORE_Q = "query($owner:String!,$name:String!,$number:Int!,$before:String!){repository(owner:$owner,name:$name){issue(number:$number){comments(last:50,before:$before){pageInfo{hasPreviousPage startCursor} nodes{body createdAt}}}}}"
ADD_BLOCKED_BY_M = "mutation($childId:ID!,$blockerId:ID!){addBlockedBy(input:{issueId:$childId,blockingIssueId:$blockerId}){issue{number} blockingIssue{number}}}"
ADD_SUB_ISSUE_M = "mutation($parentId:ID!,$childId:ID!){addSubIssue(input:{issueId:$parentId,subIssueId:$childId}){issue{number} subIssue{number}}}"

class WaveError(Exception):
    def __init__(self, code: int, message: str) -> None:
        super().__init__(message); self.code, self.message = code, message

class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise WaveError(EXIT_ARG, message)

def _need(cond: Any, msg: str, code: int = EXIT_EXTERNAL) -> None:
    if not cond: raise WaveError(code, msg)

def _run(cmd: list[str], cwd: Path, label: str, *, timeout: int = GH_TIMEOUT, stdin: str | None = None, c_locale: bool = False) -> str:
    env = ({k: v for k, v in os.environ.items() if k != "LANGUAGE"} | {"LC_ALL": "C"}) if c_locale else None
    try:
        p = subprocess.run(cmd, cwd=str(cwd), input=stdin, text=True, capture_output=True, timeout=timeout, check=False, env=env)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise WaveError(EXIT_EXTERNAL, f"{label} 异常：{exc}") from exc
    _need(p.returncode == 0, f"{label} 失败（exit {p.returncode}）：{(p.stderr or p.stdout).strip()}")
    return p.stdout

def _gh_json(args: list[str], cwd: Path, label: str, *, stdin: str | None = None) -> Any:
    try:
        return json.loads(_run([os.environ.get("WAVE_READY_GH_BIN", "").strip() or "gh", *args], cwd, label, stdin=stdin))
    except json.JSONDecodeError as exc:
        raise WaveError(EXIT_EXTERNAL, f"{label} 返回非合法 JSON：{exc}") from exc

def _gh_graphql(query: str, variables: dict[str, Any], cwd: Path, label: str, *, allow_not_found: bool = False) -> dict[str, Any]:
    stdin = json.dumps({"query": query, "variables": variables}, ensure_ascii=False)
    cmd = [os.environ.get("WAVE_READY_GH_BIN", "").strip() or "gh", "api", "graphql", "--input", "-"]
    try: p = subprocess.run(cmd, cwd=str(cwd), input=stdin, text=True, capture_output=True, timeout=GH_TIMEOUT, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc: raise WaveError(EXIT_EXTERNAL, f"{label} 异常：{exc}") from exc
    try: resp = json.loads(p.stdout) if p.stdout.strip() else None
    except json.JSONDecodeError as exc:
        if p.returncode != 0: raise WaveError(EXIT_EXTERNAL, f"{label} 失败（exit {p.returncode}）：{(p.stderr or p.stdout).strip()}") from exc
        raise WaveError(EXIT_EXTERNAL, f"{label} 返回非合法 JSON：{exc}") from exc
    if p.returncode != 0 and not (allow_not_found and isinstance(resp, dict) and isinstance(resp.get("data"), dict) and bool(resp.get("errors"))):
        raise WaveError(EXIT_EXTERNAL, f"{label} 失败（exit {p.returncode}）：{(p.stderr or p.stdout).strip()}")
    _need(isinstance(resp, dict), f"{label} 返回非 JSON 对象")
    if errs := resp.get("errors"):
        items = errs if isinstance(errs, list) else [errs]
        if not (allow_not_found and all(isinstance(e, dict) and e.get("type") == "NOT_FOUND" for e in items)):
            raise WaveError(EXIT_EXTERNAL, f"{label} GraphQL 错误：{'; '.join(str(e.get('message', e)) if isinstance(e, dict) else str(e) for e in items)}")
    _need(isinstance(resp.get("data"), dict), f"{label} 缺少 data 对象")
    return resp["data"]

def _resolve_repo(explicit: str | None, cwd: Path) -> str:
    if explicit is not None:
        repo = explicit.strip()
        _need(REPO_RE.fullmatch(repo), f"--repo 格式非法（须为 owner/repo）：{repo}", EXIT_ARG)
        return repo
    try:
        m = REMOTE_RE.fullmatch(_run([os.environ.get("WAVE_READY_GIT_BIN", "").strip() or "git", "remote", "get-url", "origin"], cwd, "git remote", timeout=10, c_locale=True).strip())
        if m and REPO_RE.fullmatch(m.group(1)): return m.group(1)
    except WaveError:
        pass
    data = _gh_json(["repo", "view", "--json", "nameWithOwner"], cwd, "gh repo view")
    nwo = str(data.get("nameWithOwner", "")).strip() if isinstance(data, dict) else ""
    _need(REPO_RE.fullmatch(nwo), f"无法推断合法 GitHub 仓库：{nwo!r}")
    return nwo

def _node_repo(node: dict[str, Any], label: str) -> str:
    r = node.get("repository")
    nwo = r.get("nameWithOwner").strip() if isinstance(r, dict) and isinstance(r.get("nameWithOwner"), str) else ""
    _need(REPO_RE.fullmatch(nwo), f"{label} 缺少合法 repository.nameWithOwner")
    return nwo

def _check_conn(conn: Any, label: str, page_key: str) -> tuple[list[Any], dict[str, Any]]:
    _need(isinstance(conn, dict) and isinstance(conn.get("nodes"), list) and isinstance(conn.get("pageInfo"), dict) and type(conn["pageInfo"].get(page_key)) is bool, f"{label} 连接结构或 pageInfo.{page_key} 非法")
    return conn["nodes"], conn["pageInfo"]

def _check_state(node: dict[str, Any], label: str) -> tuple[str, str]:
    st = str(node.get("state") or "").upper()
    _need(st in ("OPEN", "CLOSED"), f"{label} 状态非法或缺失：{node.get('state')!r}")
    return st, str(node.get("stateReason") or "").upper()

def _unmasked_lines(text: str) -> list[str]:
    out: list[str] = []; fence: tuple[str, int] | None = None
    for ln in text.splitlines():
        if fm := FENCE_RE.match(ln):
            tok, rest = fm.group(1), fm.group(2)
            if fence is None and not (tok[0] == "`" and "`" in rest): fence = (tok[0], len(tok)); continue
            if fence is not None and tok[0] == fence[0] and len(tok) >= fence[1] and not rest.strip(): fence = None; continue
        if fence is None: out.append(ln)
    return out

def _resolve_comment_status(owner: str, name: str, num: int, conn: Any, cwd: Path) -> tuple[str, str]:
    seen: set[str] = set(); cur = conn
    while True:
        nodes, pi = _check_conn(cur, f"#{num} comments", "hasPreviousPage")
        last, last_ts = "", ""
        for c in nodes:
            if isinstance(c, dict) and isinstance(c.get("body"), str):
                ts = str(c.get("createdAt") or "")
                for ln in _unmasked_lines(c["body"]):
                    if m := STATUS_RE.match(ln): last, last_ts = m.group(1), ts
        if last or not pi["hasPreviousPage"]: return last, last_ts
        before = pi.get("startCursor")
        _need(isinstance(before, str) and before and before not in seen, f"#{num} comments 翻页游标非法或循环：{before!r}")
        seen.add(before)
        r_obj = _gh_graphql(COMMENTS_BEFORE_Q, {"owner": owner, "name": name, "number": num, "before": before}, cwd, f"gh graphql comments #{num}").get("repository")
        iss = r_obj.get("issue") if isinstance(r_obj, dict) else None
        _need(isinstance(iss, dict), f"前翻 #{num} 评论失败：issue 为空")
        cur = iss.get("comments")

def _pr_issues(repo: str, state: str, cwd: Path) -> dict[int, str]:
    prs = _gh_json(["pr", "list", "--repo", repo, "--state", state, "--limit", "200", "--json", "number,headRefName,baseRefName,body,mergedAt"], cwd, f"gh pr list ({state})")
    _need(isinstance(prs, list), f"gh pr list ({state}) 返回结构非 JSON 数组")
    found: dict[int, str] = {}
    for pr in prs:
        _need(isinstance(pr, dict), f"gh pr list ({state}) 含非对象条目")
        if state == "merged" and str(pr.get("baseRefName") or "").startswith("issue/"): continue
        ts = str(pr.get("mergedAt") or "")
        ids = {int(bm.group(1))} if (bm := BRANCH_ISSUE_RE.match(str(pr.get("headRefName") or ""))) else set()
        if isinstance(pr.get("body"), str): ids.update(int(m.group(1)) for ln in _unmasked_lines(pr["body"]) if (m := LINK_ISSUE_RE.match(ln)))
        for iid in ids:
            if iid not in found or ts > found[iid]: found[iid] = ts
    return found

def _active_worktrees(cwd: Path, allow_non_git: bool = False) -> set[int]:
    try:
        out = _run([os.environ.get("WAVE_READY_GIT_BIN", "").strip() or "git", "worktree", "list", "--porcelain"], cwd, "git worktree list", timeout=10, c_locale=True)
    except WaveError as exc:
        if allow_non_git and "not a git repository" in exc.message.lower(): return set()
        raise
    found: set[int] = set()
    for block in re.split(r"\r?\n\r?\n", out.strip()):
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines or any(ln == "prunable" or ln.startswith("prunable ") for ln in lines): continue
        wt = next((ln[9:].strip() for ln in lines if ln.startswith("worktree ")), "")
        br = next((ln[18:].strip() for ln in lines if ln.startswith("branch refs/heads/")), "")
        if bm := BRANCH_ISSUE_RE.match(br): found.add(int(bm.group(1)))
        elif "detached" in lines and wt and (pm := WT_PATH_ISSUE_RE.search(wt.rstrip("/\\"))): found.add(int(pm.group(1)))
    return found

def _check_cycles(tasks: list[dict[str, Any]]) -> None:
    sub_ids = {t["id"] for t in tasks}
    dep_map = {t["id"]: [d for d in t["blocked_by"] if isinstance(d, int) and d in sub_ids] for t in tasks}
    color: dict[int, int] = {}
    def dfs(u: int) -> None:
        color[u] = 1
        for v in dep_map[u]:
            _need(color.get(v) != 1, f"任务图存在循环依赖（涉及 #{u} -> #{v}）", EXIT_ARG)
            if color.get(v, 0) == 0: dfs(v)
        color[u] = 2
    for tid in sorted(sub_ids):
        if color.get(tid, 0) == 0: dfs(tid)

def compute_queue(parent: int, repo: str, cwd: Path, allow_non_git: bool = False, max_in_flight: int = 0, scope: str = "repo") -> dict[str, Any]:
    owner, name = repo.split("/", 1)
    repo_l, cursor, seen_cursors, sub_nodes = repo.lower(), None, set(), {}
    while True:
        r_obj = _gh_graphql(SUB_ISSUES_Q, {"owner": owner, "name": name, "parent": parent, "cursor": cursor}, cwd, f"gh graphql subIssues #{parent}").get("repository")
        p_obj = r_obj.get("issue") if isinstance(r_obj, dict) else None
        _need(isinstance(p_obj, dict), f"父单 #{parent} 不存在或非 Issue")
        nodes, pi = _check_conn(p_obj.get("subIssues"), f"父单 #{parent} subIssues", "hasNextPage")
        for n in nodes:
            _need(isinstance(n, dict) and type(n.get("number")) is int and n["number"] > 0 and isinstance(n.get("title"), str), f"父单 #{parent} 含非法 subIssue 节点")
            n_repo = _node_repo(n, f"子单 #{n['number']}")
            _need(n_repo.lower() == repo_l, f"跨仓 subIssue 不受支持：{n_repo}#{n['number']}（当前仓库 {repo}）")
            sub_nodes.setdefault(n["number"], n)
        if not pi["hasNextPage"]: break
        cursor = pi.get("endCursor")
        _need(isinstance(cursor, str) and cursor and cursor not in seen_cursors, f"父单 #{parent} subIssues 翻页游标非法或循环：{cursor!r}")
        seen_cursors.add(cursor)
    _need(sub_nodes, f"父单 #{parent} 无原生 subIssues（请先使用 link 挂载子单）", EXIT_ARG)

    norm = lambda k: k.lower() if isinstance(k, str) else k
    tasks: list[dict[str, Any]] = []; sub_state: dict[int, tuple[str, str]] = {}; ext_same: dict[int, tuple[str, str]] = {}
    done_k: set[int | str] = set(); parked_k: set[int | str] = set(); cancelled_k: set[int | str] = set()
    for tid in sorted(sub_nodes):
        n = sub_nodes[tid]
        sub_state[tid] = _check_state(n, f"子单 #{tid}")
        bb_nodes, bb_pi = _check_conn(n.get("blockedBy"), f"子单 #{tid} blockedBy", "hasNextPage")
        _need(not bb_pi["hasNextPage"], f"子单 #{tid} blockedBy 超 20 条发生截断（hasNextPage=true），拒绝计算")
        deps: dict[int | str, int | str] = {}
        for b in bb_nodes:
            _need(isinstance(b, dict) and type(b.get("number")) is int and b["number"] > 0, f"子单 #{tid} 含非法 blockedBy 节点")
            b_st, b_reason = _check_state(b, f"子单 #{tid} 的 blockedBy #{b['number']}")
            b_repo = _node_repo(b, f"子单 #{tid} 的 blockedBy #{b['number']}")
            if b_repo.lower() == repo_l:
                deps[b["number"]] = b["number"]
                if b["number"] not in sub_nodes: ext_same[b["number"]] = (b_st, b_reason)
            else:
                key = f"{b_repo}#{b['number']}"
                deps[key.lower()] = key
                if b_st == "CLOSED": (cancelled_k if b_reason == "NOT_PLANNED" else done_k).add(key.lower())
        tasks.append({"id": tid, "title": n["title"], "blocked_by": sorted(deps.values(), key=lambda x: (0, x, "") if isinstance(x, int) else (1, 0, x.lower()))})
    _check_cycles(tasks)

    wt_issues = _active_worktrees(cwd, allow_non_git=allow_non_git)
    open_prs, merged_prs = _pr_issues(repo, "open", cwd), _pr_issues(repo, "merged", cwd)
    def classify(iid: int, st: str, reason: str, status: str, ts: str) -> None:
        if st == "CLOSED": (cancelled_k if reason == "NOT_PLANNED" else done_k).add(iid)
        elif status == "hive-parked": parked_k.add(iid)
        elif iid in merged_prs and iid not in open_prs and iid not in wt_issues and not (status == "hive-resume" and ts and merged_prs[iid] and ts > merged_prs[iid]): done_k.add(iid)

    for tid, n in sub_nodes.items():
        st, reason = sub_state[tid]
        classify(tid, st, reason, *(_resolve_comment_status(owner, name, tid, n.get("comments"), cwd) if st == "OPEN" else ("", "")))
    ext_open: list[int] = []
    for eid, (est, er) in sorted(ext_same.items()):
        if est == "CLOSED": classify(eid, est, er, "", "")
        else: ext_open.append(eid)
    for i in range(0, len(ext_open), 50):
        batch = ext_open[i:i + 50]
        fields = " ".join(f"i{x}:issue(number:{x}){{number comments(last:50){{pageInfo{{hasPreviousPage startCursor}} nodes{{body createdAt}}}}}}" for x in batch)
        r_obj = _gh_graphql(f"query($owner:String!,$name:String!){{repository(owner:$owner,name:$name){{{fields}}}}}", {"owner": owner, "name": name}, cwd, "gh graphql external blockers").get("repository")
        _need(isinstance(r_obj, dict), "外部前置单补查缺少 repository 对象")
        for eid in batch:
            iss = r_obj.get(f"i{eid}")
            _need(isinstance(iss, dict), f"外部前置单 #{eid} 不存在或无法读取")
            classify(eid, *ext_same[eid], *_resolve_comment_status(owner, name, eid, iss.get("comments"), cwd))

    done, cancelled, parked, running, ready, blocked = [], [], [], [], [], []
    for t in tasks:
        tid = t["id"]
        if tid in cancelled_k: cancelled.append(t)
        elif tid in done_k: done.append(t)
        elif tid in parked_k: parked.append(t)
        elif tid in wt_issues or tid in open_prs: running.append({**t, "has_worktree": tid in wt_issues, "has_open_pr": tid in open_prs})
        elif waiting := [d for d in t["blocked_by"] if norm(d) not in done_k]:
            blocked.append({**t, "waiting_on": waiting, "waiting_on_parked": [d for d in waiting if norm(d) in parked_k], "waiting_on_cancelled": [d for d in waiting if norm(d) in cancelled_k]})
        else: ready.append(t)

    other_wt_only = sorted(wt_issues - set(open_prs) - set(sub_nodes) - set(ext_same))
    other_closed: set[int] = set()
    for i in range(0, len(other_wt_only), 50):
        batch = other_wt_only[i:i + 50]
        fields = " ".join(f"i{x}:issueOrPullRequest(number:{x}){{... on Issue{{number state}}}}" for x in batch)
        r_obj = _gh_graphql(f"query($owner:String!,$name:String!){{repository(owner:$owner,name:$name){{{fields}}}}}", {"owner": owner, "name": name}, cwd, "gh graphql repo worktrees", allow_not_found=True).get("repository")
        _need(isinstance(r_obj, dict), "全仓 worktree 补查缺少 repository 对象")
        for wid in batch:
            iss = r_obj.get(f"i{wid}")
            if isinstance(iss, dict) and str(iss.get("state") or "").upper() == "CLOSED": other_closed.add(wid)
    stale_worktrees = sorted(((wt_issues - set(open_prs)) & (done_k | cancelled_k)) | other_closed)
    repo_in_flight_ids = (wt_issues | set(open_prs)) - (done_k | cancelled_k | parked_k | other_closed)
    other_repo_in_flight = sorted(repo_in_flight_ids - {t["id"] for t in running})
    in_flight_count = len(repo_in_flight_ids) if scope == "repo" else len(running)
    queued_by_limit: list[dict[str, Any]] = []
    available_slots: int | None = None
    if max_in_flight > 0:
        children: dict[int, list[int]] = {t["id"]: [] for t in tasks}
        for t in tasks:
            if t["id"] not in done_k and t["id"] not in cancelled_k:
                for d in t["blocked_by"]:
                    if isinstance(d, int) and d in children: children[d].append(t["id"])
        memo: dict[int, frozenset[int]] = {}
        def _reach(u: int) -> frozenset[int]:
            if u not in memo:
                s: set[int] = set()
                for v in children[u]: s.add(v); s.update(_reach(v))
                memo[u] = frozenset(s)
            return memo[u]
        ready.sort(key=lambda t: (-len(_reach(t["id"])), t["id"]))
        available_slots = max(0, max_in_flight - in_flight_count)
        queued_by_limit, ready = ready[available_slots:], ready[:available_slots]
    return {
        "ok": True, "parent": parent, "repo": repo, "ready_to_spawn": ready, "running": running,
        "blocked": blocked, "parked": parked, "done": done, "cancelled": cancelled,
        "max_in_flight": max_in_flight if max_in_flight > 0 else None, "scope": scope,
        "in_flight_count": in_flight_count, "parent_running_count": len(running),
        "other_repo_in_flight": other_repo_in_flight, "stale_worktrees": stale_worktrees,
        "available_slots": available_slots,
        "queued_by_limit": queued_by_limit, "queue_drained": not ready and not running and not queued_by_limit,
    }

def _parse_blocked_by(raw_list: list[str] | None, parent: int, child: int) -> list[int]:
    out: list[int] = []; seen: set[int] = set()
    for raw in raw_list or []:
        for seg in raw.split(","):
            tok = seg.strip()
            _need(re.fullmatch(r"\d+", tok) and int(tok) > 0, f"--blocked-by 含空段或非正整数：{raw!r}", EXIT_ARG)
            val = int(tok)
            _need(val not in (child, parent), f"--blocked-by 禁止包含子单 #{child} 或父单 #{parent}：{val}", EXIT_ARG)
            if val not in seen: seen.add(val); out.append(val)
    return out

def link_issue(parent: int, child: int, blocked_by: list[int], repo: str, cwd: Path) -> dict[str, Any]:
    owner, name = repo.split("/", 1)
    b_fields = " ".join(f"b{b}:issue(number:{b}){{id number}}" for b in blocked_by)
    q = f"query($owner:String!,$name:String!){{repository(owner:$owner,name:$name){{parent:issue(number:{parent}){{id number}} child:issue(number:{child}){{id number parent{{number repository{{nameWithOwner}}}} blockedBy(first:100){{pageInfo{{hasNextPage}} nodes{{number repository{{nameWithOwner}}}}}}}} {b_fields}}}}}"
    r_obj = _gh_graphql(q, {"owner": owner, "name": name}, cwd, "gh graphql link precheck").get("repository")
    _need(isinstance(r_obj, dict), "link 预检缺少 repository 对象")
    def _nid(key: str, desc: str) -> tuple[dict[str, Any], str]:
        node = r_obj.get(key)
        _need(isinstance(node, dict) and isinstance(node.get("id"), str) and node["id"], f"{desc} 不存在或非 Issue")
        return node, node["id"]
    _, p_id = _nid("parent", f"父单 #{parent}")
    c_node, c_id = _nid("child", f"子单 #{child}")
    b_ids = {b: _nid(f"b{b}", f"前置单 #{b}")[1] for b in blocked_by}

    repo_l, already_sub, cur_p = repo.lower(), False, c_node.get("parent")
    if cur_p is not None:
        _need(isinstance(cur_p, dict) and type(cur_p.get("number")) is int and cur_p["number"] > 0, f"子单 #{child} 现有 parent 结构非法")
        cp_repo = _node_repo(cur_p, f"子单 #{child} 现有 parent")
        _need(cp_repo.lower() == repo_l and cur_p["number"] == parent, f"子单 #{child} 已挂于其他父单 {cp_repo}#{cur_p['number']}，拒绝挂载至 {repo}#{parent}", EXIT_ARG)
        already_sub = True
    bb_nodes, bb_pi = _check_conn(c_node.get("blockedBy"), f"子单 #{child} blockedBy", "hasNextPage")
    _need(not bb_pi["hasNextPage"], f"子单 #{child} 现有 blockedBy 超 100 条截断（hasNextPage=true），拒绝挂载")
    existing_bb: set[int] = set()
    for bn in bb_nodes:
        _need(isinstance(bn, dict) and type(bn.get("number")) is int and bn["number"] > 0, f"子单 #{child} 现有 blockedBy 含非法节点")
        if _node_repo(bn, f"子单 #{child} 现有 blockedBy").lower() == repo_l: existing_bb.add(bn["number"])

    added_bb: list[int] = []; skipped_bb: list[int] = []
    for b in blocked_by:
        if b in existing_bb: skipped_bb.append(b)
        else: _gh_graphql(ADD_BLOCKED_BY_M, {"childId": c_id, "blockerId": b_ids[b]}, cwd, f"addBlockedBy #{child}<-#{b}"); added_bb.append(b)
    sub_added = False
    if not already_sub:
        _gh_graphql(ADD_SUB_ISSUE_M, {"parentId": p_id, "childId": c_id}, cwd, f"addSubIssue #{parent}->#{child}")
        sub_added = True
    return {"ok": True, "repo": repo, "parent": parent, "child": child, "added_blocked_by": added_bb, "skipped_blocked_by": skipped_bb, "sub_issue_added": sub_added}

def main(argv: list[str] | None = None) -> int:
    raw = sys.argv[1:] if argv is None else argv
    is_link, as_json = bool(raw and raw[0] == "link"), "--json" in raw
    p = _Parser(description="GitHub 原生 subIssues/blockedBy 就绪队列查询与拆单挂载（子命令：link）")
    p.add_argument("--parent", required=True, type=int)
    if is_link: p.add_argument("--child", required=True, type=int); p.add_argument("--blocked-by", action="append", default=None)
    else: p.add_argument("--max-in-flight", default="0"); p.add_argument("--scope", default="repo")
    p.add_argument("--repo"); p.add_argument("--cwd"); p.add_argument("--json", action="store_true")
    try:
        args = p.parse_args(raw[1:] if is_link else raw); as_json = args.json
        _need(args.parent > 0, f"--parent 必须为正整数：{args.parent}", EXIT_ARG)
        cwd = Path(args.cwd).resolve() if args.cwd else Path.cwd()
        _need(cwd.is_dir(), f"--cwd 不存在或非目录：{cwd}", EXIT_ARG)
        if is_link:
            _need(args.child > 0 and args.child != args.parent, f"--child 必须为正整数且不能等于 --parent：{args.child}", EXIT_ARG)
            res = link_issue(args.parent, args.child, _parse_blocked_by(args.blocked_by, args.parent, args.child), _resolve_repo(args.repo, cwd), cwd)
        else:
            _need(re.fullmatch(r"\d+", args.max_in_flight), f"--max-in-flight 必须为非负整数：{args.max_in_flight!r}", EXIT_ARG)
            _need(args.scope in ("repo", "parent"), f"--scope 必须为 repo 或 parent：{args.scope!r}", EXIT_ARG)
            res = compute_queue(args.parent, _resolve_repo(args.repo, cwd), cwd, allow_non_git=args.repo is not None, max_in_flight=int(args.max_in_flight), scope=args.scope)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else EXIT_ARG
    except WaveError as exc:
        print(json.dumps({"ok": False, "exit_code": exc.code, "error": exc.message}, ensure_ascii=False)) if as_json else print(f"ERROR ({exc.code}): {exc.message}", file=sys.stderr)
        return exc.code
    if as_json: print(json.dumps(res, ensure_ascii=False))
    elif is_link: print(f"LINKED: parent=#{res['parent']} child=#{res['child']} sub_issue_added={str(res['sub_issue_added']).lower()} added_blocked_by={res['added_blocked_by']} skipped_blocked_by={res['skipped_blocked_by']}")
    else:
        fmt = lambda t: f"#{t['id']}" + (f" (waiting {','.join(f'#{d}' if isinstance(d, int) else d for d in t['waiting_on'])})" if t.get("waiting_on") else "")
        for label, key in (("READY_TO_SPAWN", "ready_to_spawn"), ("RUNNING", "running"), ("PARKED", "parked"), ("BLOCKED", "blocked"), ("DONE", "done"), ("CANCELLED", "cancelled")):
            print(f"{label}: {', '.join(fmt(t) for t in res[key]) or '(none)'}")
        print(f"QUEUE_DRAINED: {str(res['queue_drained']).lower()}")
        if res["max_in_flight"] is not None:
            print(f"QUEUED_BY_LIMIT: {', '.join(fmt(t) for t in res['queued_by_limit']) or '(none)'}")
            print(f"CONCURRENCY: scope={res['scope']} in_flight={res['in_flight_count']}/{res['max_in_flight']} (parent={res['parent_running_count']}, other={len(res['other_repo_in_flight'])}) available_slots={res['available_slots']}")
        if res["stale_worktrees"]:
            print(f"STALE_WORKTREES: {', '.join(f'#{i}' for i in res['stale_worktrees'])}")
    return EXIT_OK

if __name__ == "__main__":
    raise SystemExit(main())
