"""备料包渲染与差异化两遍弹性预算内部模块（先裁后包绝不截断围栏，严守 --max-bytes）。"""
from __future__ import annotations

import re
from typing import Any

import review_prep_code as rp_code
import review_prep_spec as rp_spec

DEL_TEST_FN_RE = re.compile(r"^-\s*(?:(?:async\s+)?def\s+test_\w+|func\s+Test\w+|(?:it|test|describe)\s*\()")
SKIP_TEST_RE = re.compile(
    r"^[+-].*(?:@unittest\.skip|@pytest\.mark\.(?:skip|xfail)|pytest\.(?:skip|xfail)|"
    r"\b(?:xit|xdescribe|xtest)\s*\(|\.(?:skip|only)\s*\(|t\.Skip|skipTest\s*\()"
)
SPEC_INLINE_LIMIT = 10_240


def parse_changed_lines_by_file(unified_diff: str) -> dict[str, dict[str, Any]]:
    """按 hunk 计数状态机解析 unified diff，hunk 正文内 `+++ `/`--- `/`----` 永不劫持文件头或漂移行号。"""
    result: dict[str, dict[str, Any]] = {}
    cur_file: str | None = None
    pending_old: str | None = None
    old_ln = new_ln = old_rem = new_rem = 0
    for line in unified_diff.splitlines():
        if old_rem > 0 or new_rem > 0:
            if cur_file is None:
                old_rem = new_rem = 0; continue
            info = result[cur_file]
            if line.startswith("+"):
                info["added_lines"].add(new_ln); info["added_count"] += 1; info["diff_lines"].append(line)
                new_ln += 1; new_rem = max(0, new_rem - 1)
            elif line.startswith("-"):
                info["deleted_lines"].add(old_ln); info["deleted_count"] += 1; info["diff_lines"].append(line)
                old_ln += 1; old_rem = max(0, old_rem - 1)
            elif line.startswith(" "):
                info["diff_lines"].append(line)
                old_ln += 1; new_ln += 1; old_rem = max(0, old_rem - 1); new_rem = max(0, new_rem - 1)
            elif line.startswith("\\"):
                info["diff_lines"].append(line)
            else:
                old_rem = new_rem = 0
            if old_rem > 0 or new_rem > 0 or line.startswith(("+", "-", " ", "\\")):
                continue
        if line.startswith("diff --git "): cur_file, pending_old = None, None
        elif line.startswith("--- "):
            raw = line[4:].strip()
            pending_old = None if raw == "/dev/null" else raw.removeprefix("a/")
        elif line.startswith("+++ "):
            raw = line[4:].strip()
            cur_file = pending_old if raw == "/dev/null" else raw.removeprefix("b/")
            if cur_file:
                result.setdefault(cur_file, {"old_path": pending_old or cur_file, "added_lines": set(), "deleted_lines": set(), "hunk_headers": [], "added_count": 0, "deleted_count": 0, "diff_lines": []})
        elif cur_file is not None and (hm := rp_code.HUNK_RE.match(line)):
            old_ln, new_ln = int(hm.group(1)), int(hm.group(3))
            old_rem = int(hm.group(2)) if hm.group(2) is not None else 1
            new_rem = int(hm.group(4)) if hm.group(4) is not None else 1
            if hm.group(5).strip(): result[cur_file]["hunk_headers"].append(hm.group(5).strip())
            result[cur_file]["diff_lines"].append(line)
    return result


def trim_test_file_diff(path: str, diff_lines: list[str], max_bytes: int) -> str:
    """严守 max_bytes，仅强制保留被删测试函数与 skip/xfail 变更行（绝不纳入普通新增测试函数）。"""
    added = sum(1 for ln in diff_lines if ln.startswith("+"))
    deleted = sum(1 for ln in diff_lines if ln.startswith("-"))
    raw = "\n".join(diff_lines)
    if len(raw.encode("utf-8")) <= max_bytes:
        return raw
    mandatory = list(dict.fromkeys(ln for ln in diff_lines if DEL_TEST_FN_RE.match(ln) or SKIP_TEST_RE.match(ln)))
    footer = f"\n# [测试 diff 已按配额截断：{path} 总变更 +{added}/-{deleted} 行]"
    f_bytes = len(footer.encode("utf-8"))
    m_hdr = "\n# [强制保留：被删测试函数 / skip / xfail 变更行]\n"
    m_kept, m_used = [], (len(m_hdr.encode("utf-8")) if mandatory else 0)
    for ln in mandatory:
        b = len((ln + "\n").encode("utf-8"))
        if m_used + b + f_bytes > max_bytes:
            break
        m_kept.append(ln); m_used += b
    m_blk = (m_hdr + "\n".join(m_kept)) if m_kept else ""
    head_budget = max(0, max_bytes - len((m_blk + footer).encode("utf-8")))
    kept, used = [], 0
    for ln in diff_lines:
        b = len((ln + "\n").encode("utf-8"))
        if used + b > head_budget:
            break
        kept.append(ln); used += b
    return "\n".join(kept) + m_blk + footer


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


def _wrap_fit(hdr: str, raw: str, label: str, lang: str, budget: int) -> str | None:
    """始终先按剩余字节裁切正文、再 wrap_untrusted，保证闭合反引号与结束哨兵 100% 完整且 <= budget。"""
    shell = utf8_len(hdr + wrap_untrusted("", label, lang)) + 16
    avail = budget - shell
    if avail < 64:
        return None
    body = truncate_utf8(raw, avail)
    entry = hdr + wrap_untrusted(body, label, lang)
    if utf8_len(entry) > budget:
        over = utf8_len(entry) - budget + 32
        if utf8_len(body) <= over + 32:
            return None
        body = truncate_utf8(body, utf8_len(body) - over)
        entry = hdr + wrap_untrusted(body, label, lang)
    return entry if utf8_len(entry) <= budget else None


def _wrap_fit_tail(hdr: str, raw: str, label: str, lang: str, budget: int) -> str | None:
    """自底向上保留尾行后封装不可信隔离块，确保紧凑预算下末段实测汇总不被头部挤掉且 <= budget。"""
    shell = utf8_len(hdr + wrap_untrusted("", label, lang)) + 16
    avail = budget - shell
    if avail < 64:
        return None
    if utf8_len(raw) <= avail:
        body = raw
    else:
        prefix = "... [已按字节预算截断前文]\n"
        p_bytes = utf8_len(prefix)
        kept: list[str] = []
        used = p_bytes
        for ln in reversed(raw.splitlines()):
            b = utf8_len(ln + "\n")
            if kept and used + b > avail:
                break
            if not kept and used + b > avail:
                ln = truncate_utf8(ln, max(16, avail - p_bytes - 4), "...")
            kept.append(ln); used += utf8_len(ln + "\n")
        kept.reverse()
        body = prefix + "\n".join(kept)
    entry = hdr + wrap_untrusted(body, label, lang)
    if utf8_len(entry) > budget:
        return _wrap_fit(hdr, body, label, lang, budget)
    return entry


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

    ev_excerpt = str(kw.get("evidence_excerpt") or "").strip() if kw["evidence_status"] == "OK" else ""
    ev_mode = "同 head 提交后实测；" if kw.get("evidence_after_commit") else ""
    if kw["evidence_status"] == "OK":
        ev_line_with_blk = f"TEST_EVIDENCE: OK（{ev_mode}mtime 校验通过 + 无末段显式失败，摘要见下方隔离块；默认采信同 SHA 实证）"
        ev_line_no_blk = f"TEST_EVIDENCE: OK（{ev_mode}mtime 校验通过 + 无末段显式失败；预算或内容原因未嵌摘要，默认采信同 SHA 实证）"
        ev_line = ev_line_with_blk
    else:
        ev_line_with_blk = ev_line_no_blk = "TEST_EVIDENCE: NOT_PROVIDED（未附 --evidence-file，请先核 PR/Issue 作者同 head SHA 自测输出，勿盲目重跑全量慢测试）"
        ev_line = ev_line_no_blk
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
    ev_idx = len(t0_lines) - 1
    if spec_checked := kw.get("spec_checked") or []:
        t0_lines.append(f"- **SPEC_CHECKED**: {', '.join(f'`{p}`' for p in spec_checked)}")
    if spec_skipped := kw.get("spec_skipped") or []:
        skipped_fmt = ", ".join(
            f"`{it['path']}` ({it['reason']}:{rp_spec.SPEC_SKIP_LABELS.get(it['reason'], it['reason'])})"
            for it in spec_skipped
        )
        t0_lines.append(f"- **SPEC_SKIPPED**: {skipped_fmt}")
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
    ev_blk = None
    if ev_excerpt:
        avail_for_ev = max_bytes - utf8_len(tier0) - 2
        if avail_for_ev > 200:
            ev_blk = _wrap_fit_tail("## 作者自测实证摘要（末 20 行去色）\n", ev_excerpt, "evidence", "text", min(1600, avail_for_ev))
    if kw["evidence_status"] == "OK" and ev_blk is None:
        t0_lines[ev_idx] = f"- **{ev_line_no_blk}**"
        tier0 = "\n".join(t0_lines)
    if utf8_len(tier0) >= max_bytes:
        return tier0
    if ev_blk is not None:
        tier0 = f"{tier0}\n\n{ev_blk}"
    remaining = max_bytes - utf8_len(tier0) - 2
    if remaining <= 0:
        return tier0
    if kind == "spec":
        return _render_spec_body(tier0, remaining, kw, changed_files, diff_info, read_head_text)
    return _render_code_body(tier0, remaining, kw, changed_files, diff_info, path_risk_hits, code_res, source_exts, read_head_text)


def _render_spec_body(
    tier0: str, remaining: int, kw: Any, changed_files: list[tuple[str, str]],
    diff_info: dict[str, dict[str, Any]], read_head_text: Any,
) -> str:
    sections, used = [tier0], 0
    ordered = sorted(
        changed_files,
        key=lambda x: (
            0 if (kw["spec_only"] or rp_spec.classify_docs_specs_path(x[1]) == "active_spec")
            else (1 if x[1].startswith("docs/decisions/") else 2),
            x[1],
        ),
    )
    if kw["round_num"] >= 2 and kw["findings_text"]:
        f_cap = min(remaining - used - 2, max(256, int(remaining * 0.25)))
        if t1 := _wrap_fit("## 上轮未闭阻断/高危清单\n", kw["findings_text"], "findings", "markdown", f_cap):
            sections.append(t1); used += utf8_len(t1) + 2

    outlines: list[str] = []
    anchors: list[tuple[str, str, str]] = []
    inline_items: list[tuple[str, str, str, str]] = []
    seen_targets: set[str] = set()
    changed_path_set = {p for _, p in changed_files}
    for st, p in ordered:
        txt = read_head_text(p) or ""
        if (st == "A" or kw["spec_only"]) and utf8_len(txt) > SPEC_INLINE_LIMIT:
            outlines.append(_outline_block(p, _doc_meta(p, txt, kw["spec_metas"])))
            if len(anchors) < 5:
                anchors.extend(rp_spec.collect_spec_anchor_snippets(p, txt, read_head_text, seen_targets, 5 - len(anchors), changed_path_set))
        elif p in diff_info and diff_info[p]["diff_lines"]:
            inline_items.append((f"### Diff: `{p}`\n", "\n".join(diff_info[p]["diff_lines"]), f"diff:{p}", "diff"))
        elif txt:
            inline_items.append((f"### File: `{p}`\n", txt, f"file:{p}", "markdown"))

    if outlines and (o_avail := remaining - used - 2) > 64:
        o_blk = "## 结构化简报\n\n" + "\n\n".join(outlines)
        if utf8_len(o_blk) > o_avail:
            o_blk = truncate_utf8(o_blk, o_avail)
        if utf8_len(o_blk) <= o_avail:
            sections.append(o_blk); used += utf8_len(o_blk) + 2

    if anchors and (a_budget := remaining - used - 2) > 200:
        a_out = ["## 引用 ADR / 源码锚点片段（±10 行）"]
        a_used = utf8_len(a_out[0])
        for title, label, snip in anchors:
            rem_a = a_budget - a_used - 2
            if rem_a < 180:
                break
            if entry := _wrap_fit(f"### {title}\n", snip, label, "markdown" if label.startswith("adr:") else "", min(1600, rem_a)):
                a_out.append(entry); a_used += utf8_len(entry) + 2
        if len(a_out) > 1:
            blk = "\n\n".join(a_out); sections.append(blk); used += utf8_len(blk) + 2

    if inline_items and (d_budget := remaining - used - 2) > 200:
        d_out = ["## 文档 Diff"]
        d_used = utf8_len(d_out[0])
        for hdr, raw, label, lang in inline_items:
            rem_d = d_budget - d_used - 2
            if rem_d < 180:
                break
            if entry := _wrap_fit(hdr, raw, label, lang, rem_d):
                d_out.append(entry); d_used += utf8_len(entry) + 2
        if len(d_out) > 1:
            sections.append("\n\n".join(d_out))
    return "\n\n".join(sections)


def _render_code_body(
    tier0: str, remaining: int, kw: Any, changed_files: list[tuple[str, str]],
    diff_info: dict[str, dict[str, Any]], path_risk_hits: dict[str, str],
    code_res: rp_code.CodeAnalysis, source_exts: set[str], read_head_text: Any,
) -> str:
    sections, used = [tier0], 0
    # Tier 1（上限 15%，先裁后包绝不截断围栏，余量回流）
    t1_cap = min(remaining - 2, int(remaining * 0.15))
    t1_raw: list[tuple[str, str, str, str]] = []
    if kw["round_num"] >= 2 and kw["findings_text"]:
        t1_raw.append(("### 上轮未闭阻断/高危\n", kw["findings_text"], "findings", "markdown"))
    else:
        if kw["pr_body_text"]:
            t1_raw.append(("### PR 变更卡\n", _extract_pr_change_card(kw["pr_body_text"]), "pr-body", "markdown"))
        for sf, stxt in kw["tier1_specs"]:
            t1_raw.append((f"### Spec 验收锚点（`{sf}`）\n", rp_spec.extract_spec_acceptance_excerpt(stxt, 2200), f"spec:{sf}", "markdown"))
    if t1_raw and t1_cap > 200:
        t1_out = ["## Tier 1 · 审查锚点"]
        t1_used = utf8_len(t1_out[0])
        for hdr, raw, label, lang in t1_raw:
            rem_t1 = t1_cap - t1_used - 2
            if rem_t1 < 180:
                break
            if entry := _wrap_fit(hdr, raw, label, lang, rem_t1):
                t1_out.append(entry); t1_used += utf8_len(entry) + 2
        if len(t1_out) > 1:
            t1_blk = "\n\n".join(t1_out); sections.append(t1_blk); used += utf8_len(t1_blk) + 2

    # Tier 2（保底预留 28%，用不完回流 Tier 3）
    t2_cap = min(int(remaining * 0.28), max(0, remaining - used - 2))
    sem_def_files = {h.split(":", 1)[1] for h in code_res.semantic_hits if ":" in h}
    if t2_blk := _build_tier2_callers(code_res, set(path_risk_hits), sem_def_files, read_head_text, t2_cap):
        sections.append(t2_blk); used += utf8_len(t2_blk) + 2

    # Tier 3（吃尽剩余预算）
    t3_budget = max(0, remaining - used - 2)
    if t3_budget > 200:
        if t3_blk := _build_tier3_diffs(changed_files, diff_info, path_risk_hits, code_res, source_exts, t3_budget, kw["spec_metas"], read_head_text):
            sections.append(t3_blk)
    return "\n\n".join(sections)


def _build_tier2_callers(
    code_res: rp_code.CodeAnalysis, path_risk_defs: set[str], sem_risk_defs: set[str], read_head_text: Any, cap_bytes: int
) -> str:
    if not code_res.caller_hits or cap_bytes < 240:
        return ""
    rank_def = lambda df: 0 if df in path_risk_defs else (1 if df in sem_risk_defs else 2)
    by_file: dict[str, list[rp_code.CallerHit]] = {}
    for h in code_res.caller_hits:
        by_file.setdefault(h.file, []).append(h)
    for fp in by_file:
        by_file[fp].sort(key=lambda h: (rank_def(h.def_file), 0 if h.imports_def_module else 1, h.lineno))
    ordered_files = sorted(
        by_file.keys(),
        key=lambda f: (min(rank_def(x.def_file) for x in by_file[f]), 0 if any(x.imports_def_module for x in by_file[f]) else 1, -len(by_file[f]), f),
    )
    out = ["## Tier 2 · 1 跳外部业务调用点（±5 行）"]
    used = utf8_len(out[0])
    sym_counts: dict[str, int] = {}
    for fp in ordered_files:
        if not (src := read_head_text(fp)):
            continue
        src_lines, snippets, emitted_lines = src.splitlines(), [], []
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
                rem = budget - used - footer_reserve - 2
                if rem < 180:
                    skipped.append(f"`{p}` (预算不足)"); continue
                entry = truncate_utf8(_outline_block(p, _doc_meta(p, txt, spec_metas)), rem)
                out.append(entry); used += utf8_len(entry) + 2; continue
        if not info or not info["diff_lines"]:
            continue
        tag = f" [HIGH_RISK:{path_risk_hits[p]}]" if p in path_risk_hits else ""
        hdr = f"### `{p}` ({st}, +{info['added_count']}/-{info['deleted_count']}){tag}\n"
        file_budget = budget - used - footer_reserve - 2
        if file_budget < 200:
            skipped.append(f"`{p}` (+{info['added_count']}/-{info['deleted_count']})"); continue
        if rp_code.is_test_file(p):
            shell_cost = utf8_len(hdr + wrap_untrusted("", f"diff:{p}", "diff")) + 24
            test_cap = min(file_budget - shell_cost, max(1500, budget // 4))
            if test_cap < 120:
                skipped.append(f"`{p}` (+{info['added_count']}/-{info['deleted_count']})"); continue
            raw_body = trim_test_file_diff(p, info["diff_lines"], test_cap)
            entry = hdr + wrap_untrusted(raw_body, f"diff:{p}", "diff")
            if utf8_len(entry) > file_budget:
                raw_body = trim_test_file_diff(p, info["diff_lines"], max(120, test_cap - (utf8_len(entry) - file_budget) - 24))
                entry = hdr + wrap_untrusted(raw_body, f"diff:{p}", "diff")
                if utf8_len(entry) > file_budget:
                    skipped.append(f"`{p}` (+{info['added_count']}/-{info['deleted_count']})"); continue
        else:
            entry = _wrap_fit(hdr, "\n".join(info["diff_lines"]), f"diff:{p}", "diff", file_budget)
            if entry is None:
                skipped.append(f"`{p}` (+{info['added_count']}/-{info['deleted_count']})"); continue
        out.append(entry); used += utf8_len(entry) + 2

    if skipped:
        skip_ln = truncate_utf8(f"- 已跳过/仅统计文件：{', '.join(skipped)}", max(64, budget - used - 2))
        if used + utf8_len(skip_ln) + 2 <= budget:
            out.append(skip_ln)
    return "\n\n".join(out) if len(out) > 1 else ""
