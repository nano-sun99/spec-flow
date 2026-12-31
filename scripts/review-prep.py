#!/usr/bin/env python3
"""统一审核前置引擎（零依赖 Python 3.10+、严格只读）：0 Token 机械质检 + 风险定档 + 差异化弹性备料包。"""
from __future__ import annotations

import argparse, json, os, re, subprocess, sys
from pathlib import Path
from typing import Any

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

import review_prep_code as rp_code  # noqa: E402
import review_prep_pack as rp_pack  # noqa: E402
import review_prep_risk as rp_risk  # noqa: E402
import review_prep_spec as rp_spec  # noqa: E402

EXIT_OK, EXIT_CHECK_FAIL, EXIT_ARG, EXIT_EXTERNAL = 0, 1, 2, 4
DEFAULT_MAX_BYTES, DEFAULT_CALLER_THRESHOLD, DEFAULT_MODULE_THRESHOLD, DEFAULT_NET_LINES_THRESHOLD = 36000, 5, 3, 400
LARGE_BINARY_LIMIT = 1_048_576
EVIDENCE_EXCERPT_LINES, EVIDENCE_EXCERPT_MAX_BYTES = 20, 1200
SPEC_PATH_GLOBS: tuple[str, ...] = ("docs/specs/**", "docs/decisions/**", "references/**", "**/*.md")
ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
EVIDENCE_FAIL_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?:^|\s)FAILED(?:\s*\(|\s+\S|\s*$)"),
    re.compile(r"(?:^|\s)FAIL:\s"),
    re.compile(r"(?:^|\s)ERROR\s+collecting\b"),
    re.compile(r"(?i)\bexit\s+code\s*[:=]?\s*[1-9]\d*\b"),
    re.compile(r"^\s*(?:FAIL|ERROR)\s+\S+\s+\["),
    re.compile(r"(?i)\b[1-9]\d*\s+(?:failed|errors?)\b"),
)


class PrepError(Exception):
    def __init__(self, code: int, message: str) -> None:
        super().__init__(message); self.code, self.message = code, message


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise PrepError(EXIT_ARG, message)


def _need(cond: Any, msg: str, code: int = EXIT_ARG) -> None:
    if not cond:
        raise PrepError(code, msg)


def _git_bin() -> str:
    return os.environ.get("REVIEW_PREP_GIT_BIN", "").strip() or "git"


def _run_git(args: list[str], cwd: Path, label: str, *, allow_fail: bool = False, binary: bool = False) -> subprocess.CompletedProcess[Any]:
    cmd = [_git_bin(), "-c", "core.quotepath=false", *args]
    try:
        proc = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=not binary, timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise PrepError(EXIT_EXTERNAL, f"{label} 异常：{exc}") from exc
    if not allow_fail and proc.returncode != 0:
        err = (proc.stderr if isinstance(proc.stderr, str) else proc.stderr.decode("utf-8", "ignore")).strip()
        raise PrepError(EXIT_EXTERNAL, f"{label} 失败（exit {proc.returncode}）：{err}")
    return proc


def _compile_arg_glob(pattern: str, flag: str) -> rp_risk.GlobMatcher:
    try:
        return rp_risk.compile_glob(pattern)
    except ValueError as exc:
        raise PrepError(EXIT_ARG, f"{flag} 非法 glob {pattern!r}：{exc}") from exc


def _check_evidence(
    evidence_file: Path, repo_root: Path, changed_files: list[tuple[str, str]], *, after_commit: bool, head_ct: int | None,
) -> list[str]:
    if not evidence_file.is_file():
        return [f"EVIDENCE_MISSING {evidence_file} 不存在"]
    try:
        text = evidence_file.read_text(encoding="utf-8", errors="replace")
        ev_mtime = evidence_file.stat().st_mtime
    except OSError as exc:
        return [f"EVIDENCE_READ_ERROR {evidence_file}: {exc}"]
    if not text.strip():
        return [f"EVIDENCE_EMPTY {evidence_file} 内容为空"]
    errs: list[str] = []
    if after_commit and head_ct is not None:
        if ev_mtime < head_ct - 2:
            errs.append(f"EVIDENCE_STALE {evidence_file} mtime 早于 head 提交时间（--evidence-after-commit）")
    else:
        mtimes = [(repo_root / p).stat().st_mtime for st, p in changed_files if st != "D" and (repo_root / p).is_file()]
        if mtimes and ev_mtime < max(mtimes) - 2:
            errs.append(f"EVIDENCE_STALE {evidence_file} mtime 早于变更文件最后修改时间（先改码后测日志过期）")
    tail = [ANSI_RE.sub("", ln) for ln in text.splitlines() if ln.strip()][-50:]
    for ln in tail:
        if any(pat.search(ln) for pat in EVIDENCE_FAIL_PATTERNS):
            errs.append(f"EVIDENCE_FAILED_SUMMARY 末 50 行命中失败标记：{ln.strip()[:120]}"); break
    return errs


def _extract_evidence_excerpt(evidence_file: Path) -> str:
    """提取去色后的末段非空实测摘要（先去色再判空，自底向上保尾行，严守字节上限）。"""
    try:
        text = evidence_file.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    lines = [s for ln in text.splitlines() if (s := ANSI_RE.sub("", ln).rstrip()).strip()][-EVIDENCE_EXCERPT_LINES:]
    kept: list[str] = []
    used = 0
    for ln in reversed(lines):
        clipped = ln if len(ln.encode("utf-8")) <= 240 else rp_pack.truncate_utf8(ln, 240, "...")
        cost = len((clipped + "\n").encode("utf-8"))
        if kept and used + cost > EVIDENCE_EXCERPT_MAX_BYTES:
            break
        if not kept and cost > EVIDENCE_EXCERPT_MAX_BYTES:
            clipped = rp_pack.truncate_utf8(clipped, EVIDENCE_EXCERPT_MAX_BYTES - 1, "...")
        kept.append(clipped); used += len((clipped + "\n").encode("utf-8"))
    kept.reverse()
    return "\n".join(kept)


def _parse_pos_int(raw: str | None, flag: str) -> int | None:
    if raw is None:
        return None
    _need(re.fullmatch(r"\d+", raw) and int(raw) > 0, f"{flag} 必须为正整数：{raw!r}", EXIT_ARG)
    return int(raw)


def _read_opt_file(raw: str | None, flag: str) -> str:
    if not raw:
        return ""
    p = Path(raw)
    _need(p.is_file(), f"{flag} 不存在：{p}", EXIT_ARG)
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        raise PrepError(EXIT_EXTERNAL, f"{flag} 读取失败：{exc}") from exc


def run_prep(args: argparse.Namespace) -> tuple[int, dict[str, Any], str]:
    cwd = Path(args.cwd).resolve() if args.cwd else Path.cwd()
    _need(cwd.is_dir(), f"--cwd 不存在或非目录：{cwd}", EXIT_ARG)
    _need(args.kind in ("auto", "spec", "code", "mixed"), f"--kind 非法：{args.kind!r}", EXIT_ARG)
    _need(re.fullmatch(r"[123]", args.round), f"--round 必须为 1/2/3：{args.round!r}", EXIT_ARG)
    round_num = int(args.round)
    _need(re.fullmatch(r"\d+", args.epoch), f"--epoch 必须为非负整数：{args.epoch!r}", EXIT_ARG)
    epoch = int(args.epoch)
    grep_timeout = _parse_pos_int(os.environ.get("REVIEW_PREP_GREP_TIMEOUT") or "15", "REVIEW_PREP_GREP_TIMEOUT") or 15

    if args.spec_only:
        _need(args.spec_file, "--spec-only 模式必须至少传入 1 个 --spec-file", EXIT_ARG)
    else:
        _need(args.base, "非 --spec-only 模式必须传入 --base <ref>", EXIT_ARG)
    if round_num >= 2:
        _need(args.findings_file, "round >= 2 必须传入 --findings-file", EXIT_ARG)
        if not args.spec_only:
            _need(args.prev_head, "round >= 2 必须传入 --prev-head <ref>", EXIT_ARG)

    cfg: dict[str, Any] = {}
    if args.config:
        loaded, cfg_err = rp_risk.load_config_json(Path(args.config))
        _need(cfg_err is None and loaded is not None, cfg_err or "配置非法", EXIT_ARG)
        cfg = loaded
    max_bytes = _parse_pos_int(args.max_bytes, "--max-bytes") or cfg.get("max_bytes", DEFAULT_MAX_BYTES)
    caller_thr = _parse_pos_int(args.caller_threshold, "--caller-threshold") or cfg.get("caller_threshold", DEFAULT_CALLER_THRESHOLD)
    module_thr = _parse_pos_int(args.module_threshold, "--module-threshold") or cfg.get("module_threshold", DEFAULT_MODULE_THRESHOLD)
    net_lines_thr = _parse_pos_int(args.net_lines_threshold, "--net-lines-threshold") or cfg.get("net_lines_threshold", DEFAULT_NET_LINES_THRESHOLD)
    findings_text = _read_opt_file(args.findings_file, "--findings-file")
    pr_body_text = _read_opt_file(args.pr_body_file, "--pr-body-file")

    repo_root = cwd
    if not args.spec_only:
        repo_root = Path(_run_git(["rev-parse", "--show-toplevel"], cwd, "git rev-parse --show-toplevel").stdout.strip()).resolve()
    else:
        probe = _run_git(["rev-parse", "--show-toplevel"], cwd, "git rev-parse", allow_fail=True)
        if probe.returncode == 0 and probe.stdout.strip():
            repo_root = Path(probe.stdout.strip()).resolve()

    source_exts = {(e.lower() if e.startswith(".") else f".{e.lower()}") for e in cfg.get("source_extensions", list(rp_code.DEFAULT_SOURCE_EXTENSIONS))}
    allow_large_globs = [
        _compile_arg_glob(g, "--allow-large-file")
        for g in (list(cfg.get("allow_large_files", [])) + list(args.allow_large_file or []))
    ]
    fail_closed_reasons, config_warnings, agents_risk_raw = [], [], []
    if (agents_file := repo_root / "AGENTS.md").is_file():
        try:
            agents_txt = agents_file.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            raise PrepError(EXIT_EXTERNAL, f"读取 AGENTS.md 失败：{exc}") from exc
        agents_risk_raw, agents_err = rp_risk.parse_agents_md_risk_paths(agents_txt)
        if agents_err:
            fail_closed_reasons.append(agents_err)

    raw_excludes: list[str] = list(cfg.get("exclude_risk_paths", []))
    if raw_excludes:
        config_warnings.append(f"HIGHLIGHT_EXCLUDE_RISK_PATHS: 显式排除内置高危规则 {', '.join(raw_excludes)}")
    exclude_segs = {e.lower() for e in raw_excludes if not rp_risk.is_glob_pattern(e)}
    exclude_globs = [_compile_arg_glob(e, "--config.exclude_risk_paths") for e in raw_excludes if rp_risk.is_glob_pattern(e)]

    active_segments = set(rp_risk.DEFAULT_RISK_SEGMENTS) - exclude_segs
    active_globs: list[tuple[str, rp_risk.GlobMatcher]] = []
    for item in agents_risk_raw + list(cfg.get("risk_paths", [])):
        if rp_risk.is_glob_pattern(item):
            active_globs.append((item, _compile_arg_glob(item, "risk_paths")))
        elif item.lower() not in exclude_segs:
            active_segments.add(item.lower())
    # CLI --risk-path 最高优先级，不受 --config.exclude_risk_paths 压制
    cli_segments: set[str] = set()
    cli_globs: list[tuple[str, rp_risk.GlobMatcher]] = []
    for item in args.risk_path or []:
        if rp_risk.is_glob_pattern(item):
            cli_globs.append((item, _compile_arg_glob(item, "--risk-path")))
        else:
            cli_segments.add(item.lower())

    hard_errors: list[str] = []
    spec_globs = [rp_risk.compile_glob(g) for g in SPEC_PATH_GLOBS]
    changed_files: list[tuple[str, str]] = []
    diff_info: dict[str, dict[str, Any]] = {}
    diff_stat = base_sha = head_sha = diff_base = ""
    head_ct: int | None = None
    r1_files: set[str] = set()
    use_disk = args.allow_dirty or args.spec_only
    explicit_disk_files: dict[str, Path] = {}

    if args.spec_only:
        for sf in args.spec_file:
            full = (Path(sf) if Path(sf).is_absolute() else (cwd / sf)).resolve()
            _need(full.is_file(), f"--spec-file 不存在：{sf}", EXIT_ARG)
            try:
                rel = full.relative_to(repo_root).as_posix()
            except ValueError:
                rel = full.as_posix()
            explicit_disk_files[rel] = full
            changed_files.append(("A", rel))
    else:
        if not args.allow_dirty and _run_git(["status", "--porcelain"], repo_root, "git status").stdout.strip():
            hard_errors.append("DIRTY_WORKTREE 工作区存在未提交改动（未传 --allow-dirty）")
        base_sha = _run_git(["rev-parse", "--verify", f"{args.base}^{{commit}}"], repo_root, "git rev-parse --base").stdout.strip()
        head_sha = _run_git(["rev-parse", "--verify", f"{args.head}^{{commit}}"], repo_root, "git rev-parse --head").stdout.strip()
        ct_raw = _run_git(["show", "-s", "--format=%ct", head_sha], repo_root, "git show %ct").stdout.strip()
        head_ct = int(ct_raw) if ct_raw.isdigit() else None

        if round_num == 1:
            diff_base = base_sha if args.two_dot else _run_git(["merge-base", base_sha, head_sha], repo_root, "git merge-base").stdout.strip()
        else:
            prev_sha = _run_git(["rev-parse", "--verify", f"{args.prev_head}^{{commit}}"], repo_root, "git rev-parse --prev-head").stdout.strip()
            anc = _run_git(["merge-base", "--is-ancestor", prev_sha, head_sha], repo_root, "git merge-base --is-ancestor", allow_fail=True)
            if anc.returncode == 0:
                diff_base = prev_sha
                r1_mb = base_sha if args.two_dot else _run_git(["merge-base", base_sha, prev_sha], repo_root, "git merge-base r1").stdout.strip()
                r1_files = {ln.strip() for ln in _run_git(["diff", "--name-only", r1_mb, prev_sha], repo_root, "git diff r1").stdout.splitlines() if ln.strip()}
            elif anc.returncode == 1:
                fail_closed_reasons.append("prev_head_not_ancestor_rebased")
                diff_base = base_sha if args.two_dot else _run_git(["merge-base", base_sha, head_sha], repo_root, "git merge-base fallback").stdout.strip()
            else:
                raise PrepError(EXIT_EXTERNAL, f"git merge-base --is-ancestor 失败（exit {anc.returncode}）")

        diff_target = [] if args.allow_dirty else [head_sha]
        for ln in _run_git(["diff", "--name-status", "-M", diff_base, *diff_target], repo_root, "git diff --name-status").stdout.splitlines():
            if not ln.strip(): continue
            parts = ln.split("\t")
            st_code = parts[0][0]
            changed_files.append((st_code, parts[-1] if st_code in ("R", "C") and len(parts) >= 3 else parts[1]))
        if args.allow_dirty:
            seen_cf = {p for _, p in changed_files}
            for uf in _run_git(["ls-files", "--others", "--exclude-standard"], repo_root, "git ls-files --others").stdout.splitlines():
                if uf.strip() and uf.strip() not in seen_cf: changed_files.append(("A", uf.strip()))
        diff_stat = _run_git(["diff", "--stat", diff_base, *diff_target], repo_root, "git diff --stat").stdout.strip()
        diff_info = rp_pack.parse_changed_lines_by_file(_run_git(["diff", "--no-color", "-U3", diff_base, *diff_target], repo_root, "git diff").stdout)
        if args.allow_dirty:
            for st, p in changed_files:
                if st == "A" and p not in diff_info and (repo_root / p).is_file():
                    raw_b = (repo_root / p).read_bytes()
                    if b"\x00" not in raw_b[:8192]:
                        lns = raw_b.decode("utf-8", "replace").splitlines()
                        diff_info[p] = {"old_path": p, "added_lines": set(range(1, len(lns) + 1)), "deleted_lines": set(), "hunk_headers": [], "added_count": len(lns), "deleted_count": 0, "diff_lines": [f"@@ -0,0 +1,{len(lns)} @@"] + [f"+{x}" for x in lns]}
        if not changed_files:
            hard_errors.append("EMPTY_DIFF 变更文件数为 0（防空包误过审）")

    def read_head_bytes(rel: str) -> bytes | None:
        if use_disk:
            if rel in explicit_disk_files:
                try: return explicit_disk_files[rel].read_bytes()
                except OSError as exc: raise PrepError(EXIT_EXTERNAL, f"读取 {rel} 失败：{exc}") from exc
            if Path(rel).is_absolute():
                return None
            cand = (repo_root / rel).resolve()
            if not cand.is_relative_to(repo_root) or not cand.is_file():
                return None
            try: return cand.read_bytes()
            except OSError as exc: raise PrepError(EXIT_EXTERNAL, f"读取 {rel} 失败：{exc}") from exc
        p = _run_git(["show", f"{head_sha}:{rel}"], repo_root, f"git show {rel}", allow_fail=True, binary=True)
        return p.stdout if p.returncode == 0 else None

    read_head_text = lambda rel: b.decode("utf-8", "replace") if (b := read_head_bytes(rel)) is not None else None
    def read_mb_text(rel: str) -> str | None:
        if args.spec_only or not diff_base: return None
        p = _run_git(["show", f"{diff_base}:{rel}"], repo_root, f"git show mb:{rel}", allow_fail=True, binary=True)
        return p.stdout.decode("utf-8", "replace") if p.returncode == 0 else None

    def exists_in_target(rel: str) -> bool:
        if use_disk:
            if rel in explicit_disk_files: return explicit_disk_files[rel].exists()
            if Path(rel).is_absolute(): return False
            cand = (repo_root / rel).resolve()
            return cand.is_relative_to(repo_root) and cand.exists()
        return _run_git(["cat-file", "-e", f"{head_sha}:{rel}"], repo_root, f"git cat-file {rel}", allow_fail=True).returncode == 0

    ls_files_target = lambda: (_run_git(["ls-files"] if use_disk else ["ls-tree", "-r", "--name-only", head_sha], repo_root, "git ls", allow_fail=True).stdout.splitlines())

    if args.spec_only: kind = "spec"
    elif args.kind != "auto": kind = args.kind
    else:
        doc_cnt = sum(1 for _, p in changed_files if any(gm.match(p.replace("\\", "/")) for gm in spec_globs))
        kind = "spec" if (doc_cnt == len(changed_files) and doc_cnt > 0) else ("code" if doc_cnt == 0 else "mixed")

    # ── 阶段 1：0 Token 零误报硬质检 ──────────────────────────────────────
    for st, p in changed_files:
        if st == "D" or any(gm.match(p) for gm in allow_large_globs): continue
        raw_b = read_head_bytes(p)
        if raw_b is not None and len(raw_b) > LARGE_BINARY_LIMIT and b"\x00" in raw_b[:8192]:
            hard_errors.append(f"LARGE_BINARY {p} ({len(raw_b):,} B > 1 MB，未命中 --allow-large-file 白名单)")
    if changed_mds := [
        p for st, p in changed_files
        if st != "D" and p.lower().endswith(".md")
        and (args.spec_only or rp_spec.classify_docs_specs_path(p) != "archived")
    ]:
        hard_errors.extend(rp_spec.check_markdown_links(changed_mds, read_head_text, exists_in_target))

    spec_lint_warnings: list[str] = []
    spec_metas: dict[str, dict[str, Any]] = {}
    spec_checked: list[str] = []
    spec_skipped: list[dict[str, str]] = []
    if kind in ("spec", "mixed"):
        if args.spec_only:
            spec_targets = [p for _, p in changed_files]
        else:
            spec_targets = []
            for st, p in changed_files:
                if st == "D":
                    continue
                cls = rp_spec.classify_docs_specs_path(p)
                if cls == "active_spec":
                    spec_targets.append(p)
                elif cls is not None:
                    spec_skipped.append({"path": p, "reason": cls})
        for sp in spec_targets:
            if (txt := read_head_text(sp)) is not None:
                s_errs, s_warns, s_meta = rp_spec.check_spec_document(sp, txt)
                hard_errors.extend(s_errs); spec_lint_warnings.extend(s_warns); spec_metas[sp] = s_meta
                spec_checked.append(sp)

    evidence_status, evidence_excerpt = "NOT_PROVIDED", ""
    if args.evidence_file:
        ev_path = Path(args.evidence_file)
        ev_errs = _check_evidence(ev_path, repo_root, changed_files, after_commit=args.evidence_after_commit, head_ct=head_ct)
        hard_errors.extend(ev_errs); evidence_status = "FAILED" if ev_errs else "OK"
        if not ev_errs:
            evidence_excerpt = _extract_evidence_excerpt(ev_path)

    if hard_errors:
        err_payload = {
            "ok": False, "exit_code": EXIT_CHECK_FAIL, "kind": kind, "round": round_num,
            "hard_errors": hard_errors, "spec_lint_warnings": spec_lint_warnings,
            "spec_checked": spec_checked, "spec_skipped": spec_skipped, "evidence_status": evidence_status,
        }
        return EXIT_CHECK_FAIL, err_payload, "STAGE1_HARD_CHECK_FAILED:\n" + "\n".join(f"- {e}" for e in hard_errors)

    # ── 阶段 2：爆炸半径分析 + 风险定档（最高风险优先 + Fail-Closed） ──────
    code_res = rp_code.analyze_code_blast_radius(
        _git_bin(), repo_root, changed_files, diff_info, source_exts,
        None if use_disk else head_sha, read_head_text, read_mb_text, ls_files_target, grep_timeout=grep_timeout,
    ) if kind in ("code", "mixed") else rp_code.CodeAnalysis()
    fail_closed_reasons.extend(code_res.fail_closed_reasons)

    path_risk_hits = {
        p: hit for _, p in changed_files
        if (hit := rp_risk.match_high_risk_path(p, active_segments, active_globs, exclude_globs, cli_segments=cli_segments, cli_globs=cli_globs))
    }
    tier_reasons: list[str] = []
    if fail_closed_reasons: tier_reasons.append(f"fail_closed({'; '.join(fail_closed_reasons)})")
    if round_num == 1:
        if path_risk_hits: tier_reasons.append(f"high_risk_path({', '.join(f'{k}:{v}' for k, v in sorted(path_risk_hits.items())[:5])})")
        if code_res.semantic_hits: tier_reasons.append(f"high_risk_semantic({', '.join(code_res.semantic_hits[:5])})")
        if len(code_res.external_caller_files) >= caller_thr: tier_reasons.append(f"blast_radius_callers({len(code_res.external_caller_files)}>={caller_thr})")
        if len(code_res.business_modules) >= module_thr: tier_reasons.append(f"blast_radius_modules({len(code_res.business_modules)}>={module_thr})")
        if code_res.net_business_lines > net_lines_thr: tier_reasons.append(f"blast_radius_net_lines({code_res.net_business_lines}>{net_lines_thr})")
        if epoch >= 1: tier_reasons.append(f"rewrite_epoch({epoch})")
    else:
        if args.regression: tier_reasons.append("regression_flag")
        if code_res.net_business_lines > net_lines_thr: tier_reasons.append(f"incremental_net_lines({code_res.net_business_lines}>{net_lines_thr})")
        if new_risk := {p: v for p, v in path_risk_hits.items() if p not in r1_files}: tier_reasons.append(f"new_high_risk_path({', '.join(sorted(new_risk)[:5])})")
        if code_res.semantic_ddl_or_dep_hits: tier_reasons.append(f"new_ddl_or_dep({', '.join(code_res.semantic_ddl_or_dep_hits[:5])})")
    recommended_tier = "heavy" if tier_reasons else "light"

    # Tier 1 --spec-file 读取：非脏区回放优先读 <head> 快照，避免跨 --cwd 或历史回放串读当前磁盘
    tier1_specs: list[tuple[str, str]] = []
    if not args.spec_only:
        for sf in args.spec_file or []:
            sp = Path(sf)
            txt = None
            if not sp.is_absolute() and not use_disk:
                txt = read_head_text(sf.replace("\\", "/").removeprefix("./"))
            if txt is None:
                cand = sp if sp.is_absolute() else (cwd / sp)
                if cand.is_file():
                    try: txt = cand.read_text(encoding="utf-8", errors="replace")
                    except OSError as exc: raise PrepError(EXIT_EXTERNAL, f"读取 --spec-file 失败：{exc}") from exc
            if txt:
                tier1_specs.append((sf, txt))

    pack = rp_pack.render_pack(
        kind=kind, round_num=round_num, epoch=epoch, base_sha=base_sha, head_sha=head_sha, diff_base=diff_base,
        max_bytes=max_bytes, caller_thr=caller_thr, module_thr=module_thr, net_lines_thr=net_lines_thr,
        recommended_tier=recommended_tier, tier_reasons=tier_reasons, fail_closed_reasons=fail_closed_reasons,
        config_warnings=config_warnings, spec_lint_warnings=spec_lint_warnings, evidence_status=evidence_status,
        evidence_excerpt=evidence_excerpt, evidence_after_commit=bool(args.evidence_after_commit and head_ct is not None and not use_disk),
        diff_stat=diff_stat, changed_files=changed_files, diff_info=diff_info, code_res=code_res,
        path_risk_hits=path_risk_hits, source_exts=source_exts, spec_metas=spec_metas,
        spec_checked=spec_checked, spec_skipped=spec_skipped,
        tier1_specs=tier1_specs, findings_text=findings_text, pr_body_text=pr_body_text,
        read_head_text=read_head_text, spec_only=args.spec_only,
    )
    payload: dict[str, Any] = {
        "ok": True, "exit_code": EXIT_OK, "kind": kind, "round": round_num, "epoch": epoch,
        "recommended_tier": recommended_tier, "tier_reasons": tier_reasons,
        "fail_closed": bool(fail_closed_reasons), "fail_closed_reasons": fail_closed_reasons,
        "evidence_status": evidence_status, "config_warnings": config_warnings,
        "spec_lint_warnings": spec_lint_warnings, "spec_checked": spec_checked, "spec_skipped": spec_skipped,
        "thresholds": {"max_bytes": max_bytes, "caller_threshold": caller_thr, "module_threshold": module_thr, "net_lines_threshold": net_lines_thr},
        "metrics": {
            "changed_files": len(changed_files), "external_caller_files": code_res.external_caller_files,
            "importer_only_files": code_res.importer_only_files, "caller_count": len(code_res.external_caller_files),
            "module_count": len(code_res.business_modules), "business_modules": code_res.business_modules,
            "net_business_lines": code_res.net_business_lines, "unscoped_matches_filtered": code_res.unscoped_matches_filtered,
            "generic_symbol_needs_manual_trace": code_res.generic_needs_manual_trace, "pack_bytes": rp_pack.utf8_len(pack),
        },
        "high_risk_path_hits": path_risk_hits, "high_risk_semantic_hits": code_res.semantic_hits,
    }
    return EXIT_OK, payload, pack


def build_parser() -> _Parser:
    p = _Parser(description="spec-flow 统一审核前置引擎（0 Token 质检 + 爆炸半径备料包）")
    for flag, kw in (
        ("--kind", {"default": "auto"}), ("--base", {}), ("--head", {"default": "HEAD"}),
        ("--two-dot", {"action": "store_true"}), ("--round", {"default": "1"}), ("--prev-head", {}),
        ("--spec-only", {"action": "store_true"}), ("--cwd", {}), ("--spec-file", {"action": "append", "default": None}),
        ("--findings-file", {}), ("--evidence-file", {}), ("--evidence-after-commit", {"action": "store_true"}),
        ("--pr-body-file", {}), ("--epoch", {"default": "0"}), ("--regression", {"action": "store_true"}),
        ("--config", {}), ("--max-bytes", {}), ("--caller-threshold", {}), ("--module-threshold", {}),
        ("--net-lines-threshold", {}), ("--risk-path", {"action": "append", "default": None}),
        ("--allow-large-file", {"action": "append", "default": None}), ("--allow-dirty", {"action": "store_true"}),
        ("--out", {}), ("--json", {"action": "store_true"}),
    ):
        p.add_argument(flag, **kw)
    return p


def main(argv: list[str] | None = None) -> int:
    raw = sys.argv[1:] if argv is None else argv
    as_json = "--json" in raw
    try:
        args = build_parser().parse_args(raw); as_json = args.json
        code, payload, text = run_prep(args)
        if code == EXIT_OK and args.out:
            try:
                out_path = Path(args.out)
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(text, encoding="utf-8")
                payload["out_file"] = str(out_path)
            except OSError as exc:
                raise PrepError(EXIT_EXTERNAL, f"--out 写入失败：{exc}") from exc
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else EXIT_ARG
    except PrepError as exc:
        print(json.dumps({"ok": False, "exit_code": exc.code, "error": exc.message}, ensure_ascii=False)) if as_json else print(f"ERROR ({exc.code}): {exc.message}", file=sys.stderr)
        return exc.code
    if code != EXIT_OK:
        print(json.dumps(payload, ensure_ascii=False)) if as_json else print(text, file=sys.stderr)
        return code
    if as_json: print(json.dumps(payload, ensure_ascii=False))
    elif not args.out: print(text)
    else: print(f"REVIEW_PREP_OK: tier={payload['recommended_tier']} pack_bytes={payload['metrics']['pack_bytes']} out={args.out}")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
