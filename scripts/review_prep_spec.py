"""Spec & Markdown 机械质检（零误报硬拦截 vs 弱耦合预警）与结构化简报提取内部模块。"""
from __future__ import annotations

import posixpath
import re
from typing import Any, Callable
from urllib.parse import unquote

FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+[^)]*)?\)")
INLINE_CODE_RE = re.compile(r"(`+)(?!`).*?\1")
DECISION_ID_RE = re.compile(r"^[A-Z][A-Z0-9]*-[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*$")
RESERVED_GATE_RE = re.compile(r"^D[0-7]$")
NORMATIVE_MODAL_RE = re.compile(r"必须|严禁|禁止|一律|默认|不得|强制")
CODE_PATH_REF_RE = re.compile(
    r"`([A-Za-z0-9_./-]+\.(?:py|ts|tsx|js|jsx|go|rs|java|kt|cs|rb|php|md))"
    r"(?::(\d+)(?:-\d+)?|#([A-Za-z0-9_\u4e00-\u9fff.-]+))?`"
)
SPEC_NON_BODY_NAMES: frozenset[str] = frozenset({
    "readme.md",
    "index.md",
    "template.md",
    "changelog.md",
})
SPEC_SKIP_LABELS: dict[str, str] = {
    "archived": "历史归档",
    "index_page": "目录索引页",
    "subdir_doc": "子目录文档",
}


def classify_docs_specs_path(path: str) -> str | None:
    """将 docs/specs/ 下的 Markdown 路径分为 active_spec / archived / index_page / subdir_doc / None。"""
    norm = posixpath.normpath(path.replace("\\", "/"))
    if not norm.startswith("docs/specs/") or not norm.lower().endswith(".md"):
        return None
    rest = norm[len("docs/specs/"):]
    if rest.startswith("archive/"):
        return "archived"
    if rest.rsplit("/", 1)[-1].lower() in SPEC_NON_BODY_NAMES:
        return "index_page"
    if "/" in rest:
        return "subdir_doc"
    return "active_spec"


def unfenced_with_lineno(text: str) -> list[tuple[int, str]]:
    """剥离围栏代码块并保留 1-indexed 原行号。"""
    out: list[tuple[int, str]] = []
    fence: tuple[str, int] | None = None
    for idx, line in enumerate(text.splitlines(), 1):
        fm = FENCE_RE.match(line)
        if fm:
            tok, rest = fm.group(1), fm.group(2)
            if fence is None and not (tok[0] == "`" and "`" in rest):
                fence = (tok[0], len(tok))
                continue
            if fence is not None and tok[0] == fence[0] and len(tok) >= fence[1] and not rest.strip():
                fence = None
                continue
        if fence is None:
            out.append((idx, line))
    return out


def unfenced_no_html_comments(text: str) -> list[tuple[int, str]]:
    """先剥离围栏代码块、再剥离多行 HTML 注释，防代码块内 `<!--` 误吞后续正文。"""
    out: list[tuple[int, str]] = []
    in_comment = False
    for idx, line in unfenced_with_lineno(text):
        cur, pieces = line, []
        while cur:
            if in_comment:
                end = cur.find("-->")
                if end == -1:
                    cur = ""
                else:
                    cur = cur[end + 3:]
                    in_comment = False
            else:
                start = cur.find("<!--")
                if start == -1:
                    pieces.append(cur)
                    cur = ""
                else:
                    pieces.append(cur[:start])
                    cur = cur[start + 4:]
                    in_comment = True
        out.append((idx, "".join(pieces)))
    return out


def github_slug(heading: str) -> str:
    s = heading.strip().lower()
    s = re.sub(r"`([^`]*)`", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"[^\w\s\u4e00-\u9fff-]", "", s)
    return s.replace(" ", "-")


def heading_slugs_from_text(text: str) -> set[str]:
    slugs: set[str] = set()
    counts: dict[str, int] = {}
    for _, line in unfenced_with_lineno(text):
        m = HEADING_RE.match(line)
        if not m:
            continue
        base = github_slug(m.group(2))
        n = counts.get(base, 0)
        counts[base] = n + 1
        slugs.add(base if n == 0 else f"{base}-{n}")
    return slugs


def check_markdown_links(
    md_files: list[str],
    read_fn: Callable[[str], str | None],
    exists_fn: Callable[[str], bool],
) -> list[str]:
    """核查变更 Markdown 文件的仓内相对链接与精确 GitHub #锚点可达性。"""
    errors: list[str] = []
    slug_cache: dict[str, set[str]] = {}
    for rel in md_files:
        text = read_fn(rel)
        if text is None:
            continue
        for lineno, line in unfenced_no_html_comments(text):
            line_no_code = INLINE_CODE_RE.sub("", line)
            for m in LINK_RE.finditer(line_no_code):
                raw = m.group(1).strip()
                if not raw or raw.startswith(("http://", "https://", "mailto:", "tel:", "data:")):
                    continue
                target_part, anchor = (raw.split("#", 1) + [""])[:2]
                target_part = unquote(target_part.split("?", 1)[0])
                if not target_part:
                    # 文档内部自锚点（兼容 --spec-only 指向仓外绝对路径文件）
                    target_path = rel
                else:
                    if target_part.startswith("/"):
                        errors.append(f"BROKEN_LINK {rel}:{lineno} -> {raw}（禁止以 / 开头绝对路径）")
                        continue
                    rel_dir = posixpath.dirname(rel)
                    target_path = posixpath.normpath(
                        posixpath.join(rel_dir, target_part) if rel_dir else target_part
                    )
                    if target_path.startswith("..") or target_path.startswith("/"):
                        errors.append(f"BROKEN_LINK {rel}:{lineno} -> {raw}（越出仓根目录）")
                        continue
                    if not exists_fn(target_path):
                        errors.append(f"BROKEN_LINK {rel}:{lineno} -> {raw}（目标 {target_path} 不存在）")
                        continue
                if anchor and target_path.lower().endswith(".md"):
                    if target_path not in slug_cache:
                        t_text = read_fn(target_path)
                        slug_cache[target_path] = heading_slugs_from_text(t_text) if t_text is not None else set()
                    decoded = unquote(anchor)
                    if decoded not in slug_cache[target_path]:
                        errors.append(f"BROKEN_ANCHOR {rel}:{lineno} -> {raw}（锚点 #{decoded} 不存在）")
    return errors


def _split_md_row(line: str) -> list[str]:
    s = line.strip().removeprefix("|").removesuffix("|")
    return [c.strip() for c in s.split("|")]


def _is_sep_row(line: str) -> bool:
    cells = _split_md_row(line)
    return bool(cells) and all(re.fullmatch(r":?-{2,}:?", c.replace(" ", "")) for c in cells)


def _extract_tables(lines: list[tuple[int, str]]) -> list[dict[str, Any]]:
    tables: list[dict[str, Any]] = []
    cur_heading, i = "", 0
    while i < len(lines):
        lineno, line = lines[i]
        if hm := HEADING_RE.match(line):
            cur_heading = hm.group(2)
            i += 1
            continue
        if "|" in line and i + 1 < len(lines) and _is_sep_row(lines[i + 1][1]):
            header = _split_md_row(line)
            rows: list[tuple[int, list[str]]] = []
            j = i + 2
            while j < len(lines) and "|" in lines[j][1] and lines[j][1].strip() and not HEADING_RE.match(lines[j][1]):
                rows.append((lines[j][0], _split_md_row(lines[j][1])))
                j += 1
            tables.append({
                "heading": cur_heading, "start_line": lineno,
                "end_line": rows[-1][0] if rows else lines[i + 1][0],
                "header": header, "rows": rows,
            })
            i = j
            continue
        i += 1
    return tables


def _find_decision_col_map(header: list[str]) -> dict[str, int] | None:
    cols: dict[str, int] = {}
    for idx, cell in enumerate(header):
        c = re.sub(r"[`*_\s]", "", cell)
        if c.upper() == "ID" and "id" not in cols:
            cols["id"] = idx
        elif "决定" in c and "decision" not in cols:
            cols["decision"] = idx
        elif "来源" in c and "source" not in cols:
            cols["source"] = idx
        elif "覆盖" in c and "coverage" not in cols:
            cols["coverage"] = idx
        elif "状态" in c and "status" not in cols:
            cols["status"] = idx
    return cols if {"id", "decision", "source", "status"}.issubset(cols) else None


def _expand_prefixed_ids(text: str, prefixes: set[str]) -> set[str]:
    """仅对决定表自身前缀提取 ID，兼容反引号包裹区间（`SR-1`–`SR-4`）及字母/多级后缀 ID。"""
    if not prefixes:
        return set()
    pref_pat = "|".join(re.escape(p) for p in sorted(prefixes, key=len, reverse=True))
    found: set[str] = set()
    range_re = re.compile(
        rf"(?<![A-Za-z0-9_-])({pref_pat})-(\d+)`?\s*[–—~～]\s*`?(?:({pref_pat})-)?(\d+)(?![A-Za-z0-9_-])"
    )

    def _consume_range(m: re.Match[str]) -> str:
        p1, a, p2, b = m.group(1), int(m.group(2)), m.group(3), int(m.group(4))
        if (p2 is None or p2 == p1) and a <= b and (b - a) <= 200:
            for k in range(a, b + 1):
                found.add(f"{p1}-{k}")
            return " "
        return m.group(0)

    rest = range_re.sub(_consume_range, text)
    single_re = re.compile(
        rf"(?<![A-Za-z0-9_-])({pref_pat})-([A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*)(?![A-Za-z0-9_-])"
    )
    for m in single_re.finditer(rest):
        found.add(f"{m.group(1)}-{m.group(2)}")
    return found


def check_spec_document(rel: str, text: str) -> tuple[list[str], list[str], dict[str, Any]]:
    """对单份 Spec 执行零误报硬质检 + 弱耦合预警，并返回元信息。"""
    hard_errors: list[str] = []
    warnings: list[str] = []
    lines = unfenced_no_html_comments(text)
    body_text = "\n".join(ln for _, ln in lines)
    tables = _extract_tables(lines)

    dec_table: dict[str, Any] | None = None
    dec_cols: dict[str, int] | None = None
    for tbl in tables:
        if (cmap := _find_decision_col_map(tbl["header"])) is not None:
            dec_table, dec_cols = tbl, cmap
            break

    table_ids: list[str] = []
    seen_ids: set[str] = set()
    is_comp2 = False
    if dec_table is None or dec_cols is None:
        bad_dec = next((t for t in tables if "决定" in t["heading"] and any(c.strip().upper() == "ID" for c in t["header"])), None)
        if bad_dec is not None:
            hard_errors.append(f"SPEC_DECISION_TABLE_COLUMNS {rel}:{bad_dec['start_line']} 决定表缺少必选列（须含 ID/决定/来源/状态）")
        else:
            hard_errors.append(f"SPEC_MISSING_DECISION_TABLE {rel} 缺少含 ID/决定/来源/状态 的决定表")
    else:
        is_comp2 = (
            ("coverage" in dec_cols)
            or ("决定 owner 对账" in body_text)
            or bool(re.search(r"组件\s*2[^。\n]{0,20}(?<!不)触发", body_text))
        )
        if not dec_table["rows"]:
            hard_errors.append(f"SPEC_EMPTY_DECISION_TABLE {rel}:{dec_table['start_line']} 决定表为空")
        for rline, cells in dec_table["rows"]:
            cell = lambda k: cells[dec_cols[k]].strip() if dec_cols[k] < len(cells) else ""
            raw_id = cell("id").strip("`").strip()
            if not raw_id:
                hard_errors.append(f"SPEC_INVALID_DECISION_ID {rel}:{rline} 决定表行缺少 ID")
                continue
            if RESERVED_GATE_RE.fullmatch(raw_id):
                hard_errors.append(f"SPEC_RESERVED_DECISION_ID {rel}:{rline} 决定 ID `{raw_id}` 侵占硬闸空间 D0–D7")
            elif not DECISION_ID_RE.fullmatch(raw_id):
                hard_errors.append(f"SPEC_INVALID_DECISION_ID {rel}:{rline} 决定 ID 格式非法：`{raw_id}`")
            if raw_id in seen_ids:
                hard_errors.append(f"SPEC_DUPLICATE_DECISION_ID {rel}:{rline} 决定 ID 重复：`{raw_id}`")
            seen_ids.add(raw_id)
            table_ids.append(raw_id)
            for req_key, label in (("decision", "决定"), ("source", "来源"), ("status", "状态")):
                if not cell(req_key):
                    hard_errors.append(f"SPEC_EMPTY_DECISION_CELL {rel}:{rline} `{raw_id}` 缺少「{label}」内容")

        if is_comp2 and table_ids:
            prefixes = {tid.split("-", 1)[0] for tid in table_ids if "-" in tid}
            outside_text = "\n".join(
                ln for lno, ln in lines if not (dec_table["start_line"] <= lno <= dec_table["end_line"])
            )
            body_ids = _expand_prefixed_ids(outside_text, prefixes)
            table_id_set = set(table_ids)
            if orphans := sorted(table_id_set - body_ids):
                hard_errors.append(f"SPEC_ORPHAN_ID {rel} 组件 2 存在孤儿决定 ID（表内有、正文未引用）：{', '.join(orphans)}")
            if dangling := sorted(body_ids - table_id_set):
                hard_errors.append(f"SPEC_DANGLING_ID {rel} 组件 2 存在悬空决定 ID（正文引用但不在决定表）：{', '.join(dangling)}")

    # 弱耦合预警（SPEC_LINT_WARNINGS，绝不打 exit 1）
    has_anti_entropy = ("反熵增三问" in body_text) or (
        ("重叠盘点" in body_text or "已有重叠" in body_text) and "减法清单" in body_text and "现状真身" in body_text
    )
    if not has_anti_entropy:
        warnings.append(f"{rel}: 未检测到「反熵增三问」（重叠盘点 / 减法清单 / 现状真身落点）段落")

    for tbl in tables:
        if "盘点表" in tbl["heading"]:
            sec_txt = "\n".join(ln for lno, ln in lines if max(1, tbl["start_line"] - 8) <= lno <= tbl["start_line"])
            if m_decl := re.search(r"(?:共|合计|总计|计)\s*`?(\d+)`?\s*(?:项|行|条)", sec_txt):
                if int(m_decl.group(1)) != len(tbl["rows"]):
                    warnings.append(f"{rel}:{tbl['start_line']}: 盘点表声明 {m_decl.group(1)} 项，但实际表行 {len(tbl['rows'])} 行")

    in_summary, summary_hits = False, []
    for lno, ln in lines:
        if hm := HEADING_RE.match(ln):
            if len(hm.group(1)) == 2:
                in_summary = bool(re.match(r"^(?:一[、.\s]|1[、.\s]|摘要|背景)", hm.group(2).strip()))
            continue
        if in_summary and not ln.lstrip().startswith(">"):
            scrubbed = re.sub(r"`[^`]*`|「[^」]*」|“[^”]*”|\"[^\"]*\"|'[^']*'", "", ln)
            if m_mod := NORMATIVE_MODAL_RE.search(scrubbed):
                summary_hits.append(f"L{lno}({m_mod.group(0)})")
    if summary_hits:
        warnings.append(f"{rel}: 摘要/§一 含疑似规范性情态词：{', '.join(summary_hits[:6])}")

    if is_comp2 and table_ids:
        prefixes = {tid.split("-", 1)[0] for tid in table_ids if "-" in tid}
        pref_re = re.compile(rf"\b(?:{'|'.join(re.escape(p) for p in prefixes)})-[A-Za-z0-9]+")
        for tbl in tables:
            if tbl is not dec_table and ("派生视图" in tbl["heading"] or "切分表" in tbl["heading"]):
                missing = [f"L{rl}" for rl, cells in tbl["rows"] if not pref_re.search(" ".join(cells))]
                if missing:
                    warnings.append(f"{rel}:{tbl['start_line']}: 派生视图表存在未回指决定 ID 的行：{', '.join(missing[:6])}")

    outline = [(lno, len(m.group(1)), m.group(2)) for lno, ln in lines if (m := HEADING_RE.match(ln))]
    meta = {
        "file": rel, "decision_ids": table_ids, "is_component2": is_comp2,
        "outline": outline, "line_count": len(text.splitlines()), "byte_size": len(text.encode("utf-8")),
    }
    return hard_errors, warnings, meta


def collect_spec_anchor_snippets(
    rel: str, text: str, read_fn: Callable[[str], str | None],
    seen_targets: set[str], max_items: int = 5, skip_paths: set[str] | None = None,
) -> list[tuple[str, str, str]]:
    """提取文中引用的仓内现行 ADR 关键节与仓内源码路径 ±10 行锚点（严禁绝对路径与 .. 遍历）。"""
    out: list[tuple[str, str, str]] = []
    rel_dir = posixpath.dirname(rel) if not rel.startswith("/") else ""
    skip = skip_paths or set()
    for _, line in unfenced_no_html_comments(text):
        for lm in LINK_RE.finditer(line):
            raw = lm.group(1).strip()
            if not raw or raw.startswith(("http://", "https://", "mailto:")):
                continue
            tpart, anchor = (raw.split("#", 1) + [""])[:2]
            tpart = unquote(tpart.split("?", 1)[0])
            if not tpart or tpart.startswith("/"):
                continue
            resolved = posixpath.normpath(posixpath.join(rel_dir, tpart) if rel_dir else tpart)
            if resolved == rel or resolved in seen_targets or resolved in skip or resolved.startswith(("..", "/")):
                continue
            if resolved.startswith("docs/decisions/") and resolved.endswith(".md"):
                seen_targets.add(resolved)
                if target_txt := read_fn(resolved):
                    snip = _extract_md_anchor_snippet(target_txt, unquote(anchor), radius=10)
                    title = f"`{resolved}`" + (f"#{unquote(anchor)}" if anchor else "")
                    out.append((title, f"adr:{resolved}", snip))
            if len(out) >= max_items:
                return out
        for cm in CODE_PATH_REF_RE.finditer(line):
            raw_cpath, cline_s = cm.group(1), cm.group(2)
            if not cline_s or raw_cpath.startswith("/"):
                continue
            cpath = posixpath.normpath(raw_cpath.removeprefix("./"))
            if cpath.startswith(("..", "/")) or ".." in cpath.split("/"):
                continue
            key = f"{cpath}:{cline_s}"
            if key in seen_targets or cpath == rel:
                continue
            if (target_txt := read_fn(cpath)) is None:
                continue
            seen_targets.add(key)
            ln_no = int(cline_s)
            src_lines = target_txt.splitlines()
            lo, hi = max(1, ln_no - 10), min(len(src_lines), ln_no + 10)
            snip = "\n".join(f"{i}: {src_lines[i - 1]}" for i in range(lo, hi + 1))
            out.append((f"`{cpath}:L{lo}-L{hi}`", f"ref:{cpath}", snip))
            if len(out) >= max_items:
                return out
    return out


def _extract_md_anchor_snippet(text: str, anchor: str, radius: int = 10) -> str:
    src_lines = text.splitlines()
    if anchor:
        counts: dict[str, int] = {}
        for lno, line in unfenced_with_lineno(text):
            if not (m := HEADING_RE.match(line)):
                continue
            base = github_slug(m.group(2))
            n = counts.get(base, 0)
            counts[base] = n + 1
            if (base if n == 0 else f"{base}-{n}") == anchor:
                lo, hi = max(1, lno), min(len(src_lines), lno + radius * 2)
                return "\n".join(f"{i}: {src_lines[i - 1]}" for i in range(lo, hi + 1))
    return "\n".join(f"{i}: {src_lines[i - 1]}" for i in range(1, min(len(src_lines), 10) + 1))


def extract_spec_acceptance_excerpt(text: str, max_chars: int = 3500) -> str:
    lines = text.splitlines()
    hit_ranges: list[tuple[int, int]] = []
    in_sec, sec_start, sec_lvl = False, 0, 2
    for idx, line in enumerate(lines):
        if m := HEADING_RE.match(line):
            lvl, title = len(m.group(1)), m.group(2)
            if in_sec and lvl <= sec_lvl:
                hit_ranges.append((sec_start, idx))
                in_sec = False
            if re.search(r"验收|AC-|切分表|契约|决定索引", title):
                in_sec, sec_start, sec_lvl = True, idx, lvl
    if in_sec:
        hit_ranges.append((sec_start, len(lines)))
    if not hit_ranges:
        return text[:max_chars]
    return "\n\n".join("\n".join(lines[s:e]) for s, e in hit_ranges)[:max_chars]
