"""备料包渲染与差异化两遍弹性预算内部模块（Spec 简报 vs Code 四级预算 + 防注入动态围栏）。"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import review_prep_code as rp_code
import review_prep_spec as rp_spec

SPEC_INLINE_LIMIT = 10_240


def utf8_len(s: str) -> int:
    return len(s.encode("utf-8"))


def truncate_utf8(text: str, max_bytes: int, suffix: str = "\n... [已按字节预算截断]") -> str:
    raw = text.encode("utf-8")
    if len(raw) <= max_bytes:
        return text
    suf_b = suffix.encode("utf-8")
    if max_bytes <= len(suf_b):
        return raw[:max_bytes].decode("utf-8", "ignore")
    cut = raw[: max_bytes - len(suf_b)].decode("utf-8", "ignore")
    if "\n" in cut:
        cut = cut.rsplit("\n", 1)[0]
    return cut + suffix


def wrap_untrusted(content: str, label: str = "", lang: str = "") -> str:
    safe = content.replace("<<<END_UNTRUSTED_REPO_DATA>>>", "<<<END_UNTRUSTED_REPO_DATA (escaped)>>>")
    max_bt = max((len(m.group(0)) for m in re.finditer(r"`+", safe)), default=0)
    fence = "`" * max(4, max_bt + 1)
    tag = f" {label}" if label else ""
    return f"<<<UNTRUSTED_REPO_DATA{tag}>>>\n{fence}{lang}\n{safe}\n{fence}\n<<<END_UNTRUSTED_REPO_DATA>>>"


def _extract_pr_change_card(text: str) -> str:
    lines = text.splitlines()
    picked = [ln for ln in lines if re.search(r"目标|改动范围|不改什么|怎么验收|为何不开", ln)]
    return "\n".join(picked[:12]) if len(picked) >= 3 else "\n".join(lines[:25])


def _outline_block(rel: str, meta: dict[str, Any]) -> str:
    parts = [
        f"### Spec 简报：`{rel}`（{meta['line_count']} 行 / {meta['byte_size']:,} B，完整路径供审员一次 `Read`）",
        f"- 决定表 ID（{len(meta['decision_ids'])} 条）：{', '.join(meta['decision_ids']) or '(无)'}",
        "- 章节目录：",
    ]
    for lno, lvl, title in meta["outline"]:
        if lvl <= 4:
            parts.append(f"  {'  ' * (lvl - 1)}- L{lno} {'#' * lvl} {title}")
    return "\n".join(parts)


def _doc_meta(rel: str, txt: str, spec_metas: dict[str, dict[str, Any]]) -> dict[str, Any]:
    if rel in spec_metas:
        return spec_metas[rel]
    outline = [
        (lno, len(m.group(1)), m.group(2))
        for lno, ln in rp_spec.unfenced_with_lineno(txt)
        if (m := rp_spec.HEADING_RE.match(ln))
    ]
    return {
        "file": rel, "decision_ids": [], "is_component2": False,
        "outline": outline, "line_count": len(txt.splitlines()), "byte_size": utf8_len(txt),
    }


def render_pack(**kw: Any) -> str:
    kind: str = kw["kind"]
    max_bytes: int = kw["max_bytes"]
    code_res: rp_code.CodeAnalysis = kw["code_res"]
    changed_files: list[tuple[str, str]] = kw["changed_files"]
    diff_info: dict[str, dict[str, Any]] = kw["diff_info"]
    path_risk_hits: dict[str, str] = kw["path_risk_hits"]
    source_exts: set[str] = kw["source_exts"]
    read_head_text = kw["read_head_text"]

    ev_line = (
        "TEST_EVIDENCE: OK（mtime 仅验证非陈旧日志 + 无末段显式失败）"
        if kw["evidence_status"] == "OK"
        else "TEST_EVIDENCE: NOT_PROVIDED（审员须核 PR/Issue 自测实证）"
    )
    t0_lines = [
        "# Review Prep Pack",
        f"- **KIND**: `{kind}` · **ROUND**: `{kw['round_num']}` · **EPOCH**: `{kw['epoch']}`",
        f"- **REFS**: diff_base=`{kw['diff_base'][:12] or 'disk'}` → head=`{kw['head_sha'][:12] or 'disk'}` (base=`{kw['base_sha'][:12] or 'n/a'}`)",
        f"- **RECOMMENDED_TIER**: `{kw['recommended_tier']}` · 触发理由：{'; '.join(kw['tier_reasons']) or '三项均未命中高危线'}",
        f"- **FAIL_CLOSED**: `{str(bool(kw['fail_closed_reasons'])).lower()}`" + (f" · 原因：{'; '.join(kw['fail_closed_reasons'])}" if kw["fail_closed_reasons"] else ""),
        f"- **THRESHOLDS**: max_bytes=`{max_bytes}`, caller=`{kw['caller_thr']}`, module=`{kw['module_thr']}`, net_lines=`{kw['net_lines_thr']}`",
        "- **STAGE1_CHECK**: PASS（0 阻断）",
        f"- **{ev_line}**",
    ]
    for cw in kw["config_warnings"]:
        t0_lines.append(f"- **⚠ CONFIG_WARNING**: {cw}")
    if kw["spec_lint_warnings"]:
        t0_lines.append("- **SPEC_LINT_WARNINGS**:")
        for sw in kw["spec_lint_warnings"]:
            t0_lines.append(f"  - {sw}")
    if kind in ("code", "mixed"):
        t0_lines.append(
            f"- **BLAST_RADIUS**: external_callers=`{len(code_res.external_caller_files)}`, "
            f"modules=`{len(code_res.business_modules)}` ({', '.join(code_res.business_modules) or 'none'}), "
            f"net_business_lines=`{code_res.net_business_lines}`, "
            f"unscoped_matches_filtered=`{code_res.unscoped_matches_filtered}`"
        )
        if code_res.generic_needs_manual_trace:
            t0_lines.append(f"- **generic_symbol_needs_manual_trace**: {', '.join(code_res.generic_needs_manual_trace)}")
        if code_res.external_caller_files:
            t0_lines.append(f"- **受影响外部业务源码文件（{len(code_res.external_caller_files)}）**: {', '.join(f'`{f}`' for f in code_res.external_caller_files)}")
        if code_res.importer_only_files:
            t0_lines.append(f"- **仅模块导入外部源码（{len(code_res.importer_only_files)}）**: {', '.join(f'`{f}`' for f in code_res.importer_only_files)}")
    if kw["diff_stat"]:
        t0_lines.append("\n## Diff Stat\n" + wrap_untrusted(kw["diff_stat"], "diff-stat", "text"))

    tier0 = "\n".join(t0_lines)
    if utf8_len(tier0) >= max_bytes:
        return tier0
    remaining = max_bytes - utf8_len(tier0) - 4

    if kind == "spec":
        return _render_spec_body(tier0, remaining, kw, changed_files, diff_info, read_head_text)
    return _render_code_body(tier0, remaining, kw, changed_files, diff_info, path_risk_hits, code_res, source_exts, read_head_text)


def _render_spec_body(
    tier0: str, remaining: int, kw: Any, changed_files: list[tuple[str, str]],
    diff_info: dict[str, dict[str, Any]], read_head_text: Any,
) -> str:
    sections = [tier0]
    used = 0
    # 排序：docs/specs/* 优先于 docs/decisions/*，确保核心 Spec 目录永不被挤掉
    ordered = sorted(changed_files, key=lambda x: (0 if x[1].startswith("docs/specs/") else (1 if x[1].startswith("docs/decisions/") else 2), x[1]))
    if kw["round_num"] >= 2 and kw["findings_text"]:
        f_cap = max(512, int(remaining * 0.25))
        t1 = "## 上轮未闭阻断/高危清单\n" + wrap_untrusted(truncate_utf8(kw["findings_text"], f_cap - 120), "findings", "markdown")
        if used + utf8_len(t1) + 2 <= remaining:
            sections.append(t1); used += utf8_len(t1) + 2

    outlines: list[str] = []
    anchors: list[tuple[str, str, str]] = []
    inline_diffs: list[str] = []
    seen_targets: set[str] = set()
    changed_path_set = {p for _, p in changed_files}
    for st, p in ordered:
        txt = read_head_text(p) or ""
        if (st == "A" or kw["spec_only"]) and utf8_len(txt) > SPEC_INLINE_LIMIT:
            meta = _doc_meta(p, txt, kw["spec_metas"])
            outlines.append(_outline_block(p, meta))
            if len(anchors) < 5:
                anchors.extend(rp_spec.collect_spec_anchor_snippets(p, txt, read_head_text, seen_targets, 5 - len(anchors), changed_path_set))
        elif p in diff_info and diff_info[p]["diff_lines"]:
            inline_diffs.append(f"### Diff: `{p}`\n" + wrap_untrusted("\n".join(diff_info[p]["diff_lines"]), f"diff:{p}", "diff"))
        elif txt:
            inline_diffs.append(f"### File: `{p}`\n" + wrap_untrusted(txt, f"file:{p}", "markdown"))

    if outlines:
        o_blk = "## 结构化简报\n\n" + "\n\n".join(outlines)
        if used + utf8_len(o_blk) + 2 > remaining:
            o_blk = truncate_utf8(o_blk, max(512, remaining - used - 2))
        sections.append(o_blk); used += utf8_len(o_blk) + 2

    if anchors and remaining - used > 300:
        a_out = ["## 引用 ADR / 源码锚点片段（±10 行）"]
        a_used = utf8_len(a_out[0])
        a_budget = remaining - used - 2
        for title, label, snip in anchors:
            entry = f"### {title}\n" + wrap_untrusted(truncate_utf8(snip, 1400), label, "markdown" if label.startswith("adr:") else "")
            if a_used + utf8_len(entry) + 2 > a_budget:
                break
            a_out.append(entry); a_used += utf8_len(entry) + 2
        if len(a_out) > 1:
            blk = "\n\n".join(a_out)
            sections.append(blk); used += utf8_len(blk) + 2

    if inline_diffs and remaining - used > 300:
        d_out = ["## 文档 Diff"]
        d_used = utf8_len(d_out[0])
        d_budget = remaining - used - 2
        for entry in inline_diffs:
            if d_used + utf8_len(entry) + 2 > d_budget:
                rem_d = d_budget - d_used - 2
                if rem_d > 256:
                    d_out.append(truncate_utf8(entry, rem_d))
                break
            d_out.append(entry); d_used += utf8_len(entry) + 2
        if len(d_out) > 1:
            sections.append("\n\n".join(d_out))
    return "\n\n".join(sections)


def _render_code_body(
    tier0: str, remaining: int, kw: Any, changed_files: list[tuple[str, str]],
    diff_info: dict[str, dict[str, Any]], path_risk_hits: dict[str, str],
    code_res: rp_code.CodeAnalysis, source_exts: set[str], read_head_text: Any,
) -> str:
    sections = [tier0]
    used = 0
    # Tier 1（上限 15%，余量回流）
    t1_cap = int(remaining * 0.15)
    t1_parts: list[str] = []
    if kw["round_num"] >= 2 and kw["findings_text"]:
        t1_parts.append("### 上轮未闭阻断/高危\n" + wrap_untrusted(kw["findings_text"], "findings", "markdown"))
    else:
        if kw["pr_body_text"]:
            t1_parts.append("### PR 变更卡\n" + wrap_untrusted(_extract_pr_change_card(kw["pr_body_text"]), "pr-body", "markdown"))
        for sf in kw["spec_files_arg"]:
            sp = Path(sf)
            txt = sp.read_text(encoding="utf-8", errors="replace") if sp.is_file() else (read_head_text(sf) or "")
            if txt:
                t1_parts.append(f"### Spec 验收锚点（`{sf}`）\n" + wrap_untrusted(rp_spec.extract_spec_acceptance_excerpt(txt, 2200), f"spec:{sf}", "markdown"))
    if t1_parts and t1_cap > 256:
        t1_blk = truncate_utf8("## Tier 1 · 审查锚点\n\n" + "\n\n".join(t1_parts), t1_cap)
        sections.append(t1_blk); used += utf8_len(t1_blk) + 2

    # Tier 2（保底预留 28%，用不完回流 Tier 3；高危路径定义文件的调用方最先置顶）
    t2_cap = int(remaining * 0.28)
    sem_def_files = {h.split(":", 1)[1] for h in code_res.semantic_hits if ":" in h}
    t2_blk = _build_tier2_callers(code_res, set(path_risk_hits), sem_def_files, read_head_text, min(t2_cap, max(0, remaining - used - 2)))
    if t2_blk:
        sections.append(t2_blk); used += utf8_len(t2_blk) + 2

    # Tier 3（吃尽剩余预算，严格 <= remaining - used）
    t3_budget = max(0, remaining - used - 2)
    if t3_budget > 256:
        t3_blk = _build_tier3_diffs(changed_files, diff_info, path_risk_hits, code_res, source_exts, t3_budget, kw["spec_metas"], read_head_text)
        if t3_blk:
            sections.append(t3_blk)
    return "\n\n".join(sections)


def _build_tier2_callers(
    code_res: rp_code.CodeAnalysis, path_risk_defs: set[str], sem_risk_defs: set[str], read_head_text: Any, cap_bytes: int
) -> str:
    if not code_res.caller_hits or cap_bytes < 300:
        return ""
    rank_def = lambda df: 0 if df in path_risk_defs else (1 if df in sem_risk_defs else 2)
    by_file: dict[str, list[rp_code.CallerHit]] = {}
    for h in code_res.caller_hits:
        by_file.setdefault(h.file, []).append(h)
    for fp in by_file:
        by_file[fp].sort(key=lambda h: (rank_def(h.def_file), 0 if h.imports_def_module else 1, h.lineno))
    ordered_files = sorted(
        by_file.keys(),
        key=lambda f: (
            min(rank_def(x.def_file) for x in by_file[f]),
            0 if any(x.imports_def_module for x in by_file[f]) else 1,
            -len(by_file[f]), f,
        ),
    )
    out = ["## Tier 2 · 1 跳外部业务调用点（±5 行）"]
    used = utf8_len(out[0])
    sym_counts: dict[str, int] = {}
    for fp in ordered_files:
        src = read_head_text(fp)
        if not src:
            continue
        src_lines = src.splitlines()
        snippets: list[str] = []
        emitted_lines: list[int] = []
        for h in by_file[fp]:
            if len(snippets) >= 3 or sym_counts.get(h.symbol, 0) >= 6:
                continue
            if any(abs(h.lineno - prev) <= 5 for prev in emitted_lines):
                continue
            sym_counts[h.symbol] = sym_counts.get(h.symbol, 0) + 1
            emitted_lines.append(h.lineno)
            lo, hi = max(1, h.lineno - 5), min(len(src_lines), h.lineno + 5)
            snip = "\n".join(f"{i}: {src_lines[i - 1]}" for i in range(lo, hi + 1))
            snippets.append(f"# symbol={h.symbol} (from {h.def_file}) L{h.lineno}\n{snip}")
        if not snippets:
            continue
        entry = f"### `{fp}`\n" + wrap_untrusted("\n---\n".join(snippets), f"caller:{fp}", "")
        if used + utf8_len(entry) + 2 > cap_bytes:
            break
        out.append(entry); used += utf8_len(entry) + 2
    return "\n\n".join(out) if len(out) > 1 else ""


def _build_tier3_diffs(
    changed_files: list[tuple[str, str]], diff_info: dict[str, dict[str, Any]],
    path_risk_hits: dict[str, str], code_res: rp_code.CodeAnalysis,
    source_exts: set[str], budget: int, spec_metas: dict[str, dict[str, Any]], read_head_text: Any,
) -> str:
    sem_files = {h.split(":", 1)[1] for h in code_res.semantic_hits if ":" in h}

    def _prio(item: tuple[str, str]) -> tuple[int, str]:
        _, p = item
        if p in path_risk_hits: return (0, p)
        if p in sem_files: return (1, p)
        if rp_code.is_business_source(p, source_exts): return (2, p)
        if rp_code.is_test_file(p): return (4, p)
        return (3, p)

    ordered = sorted(changed_files, key=_prio)
    out = ["## Tier 3 · 核心 Diff（风险序）"]
    used = utf8_len(out[0])
    skipped: list[str] = []
    footer_reserve = 220

    for st, p in ordered:
        info = diff_info.get(p)
        if rp_code.is_generated_or_lock(p):
            skipped.append(f"`{p}` (+{info['added_count'] if info else 0}/-{info['deleted_count'] if info else 0})")
            continue
        if st == "A" and p.endswith(".md"):
            txt = read_head_text(p) or ""
            if utf8_len(txt) > SPEC_INLINE_LIMIT:
                entry = _outline_block(p, _doc_meta(p, txt, spec_metas))
                rem = budget - used - footer_reserve - 2
                if rem < 256:
                    skipped.append(f"`{p}` (预算不足)"); continue
                entry = truncate_utf8(entry, rem)
                out.append(entry); used += utf8_len(entry) + 2
                continue
        if not info or not info["diff_lines"]:
            continue
        tag = f" [HIGH_RISK:{path_risk_hits[p]}]" if p in path_risk_hits else ""
        hdr = f"### `{p}` ({st}, +{info['added_count']}/-{info['deleted_count']}){tag}\n"
        shell_cost = utf8_len(hdr + wrap_untrusted("", f"diff:{p}", "diff")) + 16
        avail = budget - used - footer_reserve - shell_cost - 2
        if avail < 256:
            skipped.append(f"`{p}` (+{info['added_count']}/-{info['deleted_count']})")
            continue
        body = rp_code.trim_test_file_diff(p, info["diff_lines"], min(avail, max(1500, budget // 4))) if rp_code.is_test_file(p) else truncate_utf8("\n".join(info["diff_lines"]), avail)
        entry = hdr + wrap_untrusted(body, f"diff:{p}", "diff")
        if used + utf8_len(entry) + 2 > budget - footer_reserve:
            # 二次严裁防动态加长反引号越界
            extra_over = (used + utf8_len(entry) + 2) - (budget - footer_reserve)
            body = truncate_utf8(body, max(128, utf8_len(body) - extra_over - 32))
            entry = hdr + wrap_untrusted(body, f"diff:{p}", "diff")
            if used + utf8_len(entry) + 2 > budget:
                skipped.append(f"`{p}` (+{info['added_count']}/-{info['deleted_count']})")
                continue
        out.append(entry); used += utf8_len(entry) + 2

    if skipped:
        skip_ln = truncate_utf8(f"- 已跳过/仅统计文件：{', '.join(skipped)}", max(64, budget - used - 2))
        if used + utf8_len(skip_ln) + 2 <= budget:
            out.append(skip_ln)
    return "\n\n".join(out) if len(out) > 1 else ""
