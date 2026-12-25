"""Code 1 跳外部调用提取、模块导入收窄、语义高危扫描与测试 diff 裁剪内部模块。"""
from __future__ import annotations

import ast
import os
import posixpath
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import review_prep_risk as rp_risk

DEFAULT_SOURCE_EXTENSIONS: tuple[str, ...] = (
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".go", ".rs", ".java", ".kt", ".cs", ".rb", ".php",
    ".vue", ".svelte", ".c", ".cc", ".cpp", ".h", ".hpp",
)
LOCK_BASENAMES: set[str] = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "uv.lock",
    "cargo.lock", "gemfile.lock", "go.sum", "composer.lock", "pipfile.lock", "bun.lock", "bun.lockb", "flake.lock",
}
GENERATED_DIRS: set[str] = {"dist", "build", ".next", "node_modules", "vendor", "coverage", "__pycache__"}
TEST_DIRS: set[str] = {"test", "tests", "__tests__", "e2e", "fixtures", "testdata"}
GENERIC_SYMBOLS: set[str] = {
    "get", "set", "run", "init", "main", "create", "update", "delete", "check", "validate",
    "handle", "render", "save", "parse", "load", "read", "write", "send", "close", "open",
    "start", "stop", "list", "find", "fetch", "build", "format", "process", "execute", "apply",
    "reset", "clear", "add", "remove", "put", "post", "patch", "call", "test", "helper",
    "utils", "config", "index", "default", "items", "value", "values", "data", "error", "result", "status", "type",
}
NON_PY_KEYWORDS: set[str] = {
    "if", "else", "for", "while", "switch", "case", "default", "catch", "try", "finally", "return",
    "break", "continue", "throw", "new", "super", "this", "self", "true", "false", "null", "nil", "none",
    "function", "class", "struct", "enum", "interface", "type", "impl", "fn", "def", "func",
    "var", "let", "const", "pub", "async", "await", "export", "import", "from", "package",
    "public", "private", "protected", "static", "final", "override", "match", "select", "defer", "go",
}
COMMENT_LINE_RE = rp_risk.COMMENT_LINE_RE
STRING_LIT_RE = re.compile(r"""(?:'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*")""")
HUNK_RE = rp_risk.HUNK_RE
IMPORT_LINE_RE = re.compile(
    r"^\s*(?:from\s+\S+\s+import\b|import\s+|export\s+.*\s+from\s+|.*require\s*\(|use\s+|using\s+|#include\s+|\S+\s+[\"'][^\"']+[\"'])"
)
NON_PY_DECL_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("func", re.compile(r"^\s*(?:export\s+(?:default\s+)?)?(?:async\s+)?function\s+([A-Za-z_$]\w*)\s*\(")),
    ("func", re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$]\w*)\s*(?::[^=]+)?=\s*(?:async\s*)?(?:\([^)]*\)|[A-Za-z_$]\w*)\s*=>")),
    ("class", re.compile(r"^\s*(?:export\s+(?:default\s+)?)?(?:abstract\s+)?(?:class|interface|enum|type)\s+([A-Za-z_$]\w*)\b")),
    ("func", re.compile(r"^\s*func\s+(?:\([^)]+\)\s+)?([A-Za-z_]\w*)\s*\(")),
    ("class", re.compile(r"^\s*type\s+([A-Za-z_]\w*)\s+(?:struct|interface)\b")),
    ("func", re.compile(r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?fn\s+([A-Za-z_]\w*)\b")),
    ("const", re.compile(r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:struct|enum|trait|const|static)\s+([A-Za-z_]\w*)\b")),
    ("func", re.compile(r"^\s*(?:public|private|protected|internal|static|final|override|async|\s)+[A-Za-z0-9_<>,?\[\]\s]+\s+([A-Za-z_]\w*)\s*\([^;]*\)\s*\{")),
    ("func", re.compile(r"^\s*(?:def|fun|function)\s+([A-Za-z_]\w*)\b")),
    ("func", re.compile(r"^\s*(?:public|private|protected|static|async)?\s*([A-Za-z_$]\w*)\s*\([^)]*\)\s*(?::\s*[^{;=]+)?\{")),
)
TEST_KEEP_RE = re.compile(
    r"^[+-]\s*(?:(?:async\s+)?def\s+test_\w+|func\s+Test\w+|(?:it|test|describe)\s*\(|"
    r".*(?:@unittest\.skip|@pytest\.mark\.(?:skip|xfail)|pytest\.(?:skip|xfail)|"
    r"\b(?:xit|xdescribe|xtest)\s*\(|\.(?:skip|only)\s*\(|t\.Skip|skipTest\s*\())"
)
LANG_FAMILY: dict[str, str] = {
    ".py": "py", ".go": "go", ".rs": "rs", ".rb": "rb", ".php": "php", ".cs": "cs",
    ".java": "jvm", ".kt": "jvm",
    ".ts": "js", ".tsx": "js", ".js": "js", ".jsx": "js", ".mjs": "js", ".cjs": "js", ".vue": "js", ".svelte": "js",
    ".c": "c", ".cc": "c", ".cpp": "c", ".h": "c", ".hpp": "c",
}


@dataclass
class SymbolInfo:
    name: str
    def_file: str
    kind: str = "func"
    outer_class: str = ""
    from_deleted: bool = False


@dataclass
class CallerHit:
    file: str
    lineno: int
    symbol: str
    def_file: str
    line_text: str
    imports_def_module: bool = False


@dataclass
class CodeAnalysis:
    symbols: list[SymbolInfo] = field(default_factory=list)
    caller_hits: list[CallerHit] = field(default_factory=list)
    external_caller_files: list[str] = field(default_factory=list)
    importer_only_files: list[str] = field(default_factory=list)
    importers_by_file: dict[str, set[str]] = field(default_factory=dict)
    unscoped_matches_filtered: int = 0
    generic_needs_manual_trace: list[str] = field(default_factory=list)
    semantic_hits: list[str] = field(default_factory=list)
    semantic_ddl_or_dep_hits: list[str] = field(default_factory=list)
    fail_closed_reasons: list[str] = field(default_factory=list)
    net_business_lines: int = 0
    business_modules: list[str] = field(default_factory=list)


def lang_family(path: str) -> str:
    ext = posixpath.splitext(path.lower())[1]
    return LANG_FAMILY.get(ext, ext)


def is_generated_or_lock(path: str) -> bool:
    norm = path.replace("\\", "/").lower()
    base = posixpath.basename(norm)
    if base in LOCK_BASENAMES or base.endswith((".min.js", ".min.css", ".bundle.js", ".map")):
        return True
    return bool(set(norm.split("/")[:-1]) & GENERATED_DIRS)


def is_test_file(path: str) -> bool:
    parts = path.replace("\\", "/").split("/")
    base, base_l = parts[-1], parts[-1].lower()
    if any(p.lower() in TEST_DIRS for p in parts[:-1]) or base_l == "conftest.py":
        return True
    if re.match(r"^(?:test[_-].+|.+_test)\.[a-z0-9]+$", base_l) or re.search(r"\.(?:test|spec)\.[a-z0-9]+$", base_l):
        return True
    return bool(re.match(r"^.+_spec\.[a-z0-9]+$", base_l) or re.match(r"^[A-Z].*Tests?\.(?:java|kt|cs)$", base))


def is_business_source(path: str, source_exts: set[str]) -> bool:
    return not is_generated_or_lock(path) and not is_test_file(path) and posixpath.splitext(path.lower())[1] in source_exts


def module_bucket(path: str) -> str:
    parts = [p for p in path.replace("\\", "/").split("/") if p]
    return f"{parts[0]}/{parts[1]}" if len(parts) >= 3 else (parts[0] if len(parts) == 2 else ".")


def parse_changed_lines_by_file(unified_diff: str) -> dict[str, dict[str, Any]]:
    """解析 unified diff，正确承接新增、修改、删除（+++ /dev/null）与重命名文件的 +/- 行号。"""
    result: dict[str, dict[str, Any]] = {}
    cur_file: str | None = None
    pending_old: str | None = None
    old_ln = new_ln = 0
    for line in unified_diff.splitlines():
        if line.startswith("diff --git "): cur_file, pending_old = None, None; continue
        if line.startswith("--- "):
            raw = line[4:].strip()
            pending_old = None if raw == "/dev/null" else raw.removeprefix("a/"); continue
        if line.startswith("+++ "):
            raw = line[4:].strip()
            cur_file = pending_old if raw == "/dev/null" else raw.removeprefix("b/")
            if cur_file:
                result.setdefault(cur_file, {"old_path": pending_old or cur_file, "added_lines": set(), "deleted_lines": set(), "hunk_headers": [], "added_count": 0, "deleted_count": 0, "diff_lines": []})
            continue
        if cur_file is None: continue
        info = result[cur_file]
        if hm := HUNK_RE.match(line):
            old_ln, new_ln = int(hm.group(1)), int(hm.group(3))
            if hm.group(5).strip(): info["hunk_headers"].append(hm.group(5).strip())
            info["diff_lines"].append(line)
        elif line.startswith("+") and not line.startswith("+++"):
            info["added_lines"].add(new_ln); info["added_count"] += 1; info["diff_lines"].append(line); new_ln += 1
        elif line.startswith("-") and not line.startswith("---"):
            info["deleted_lines"].add(old_ln); info["deleted_count"] += 1; info["diff_lines"].append(line); old_ln += 1
        elif line.startswith(" "):
            info["diff_lines"].append(line); old_ln += 1; new_ln += 1
    return result


def extract_python_symbols(
    path: str, source: str, target_lines: set[int], *, from_deleted: bool = False
) -> tuple[list[SymbolInfo], str | None]:
    if not target_lines or not source.strip():
        return [], None
    try:
        tree = ast.parse(source, filename=path)
    except SyntaxError as exc:
        return [], f"ast_parse_error:{path}:{exc.lineno}"
    found: dict[tuple[str, str], SymbolInfo] = {}
    overlaps = lambda n: (s := getattr(n, "lineno", None)) is not None and any(s <= ln <= (getattr(n, "end_lineno", s) or s) for ln in target_lines)

    def _visit(stmts: list[ast.stmt], cls: str) -> None:
        for node in stmts:
            if not overlaps(node):
                continue
            if isinstance(node, ast.ClassDef):
                subs = [c for c in node.body if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Assign, ast.AnnAssign)) and overlaps(c)]
                if subs:
                    _visit(node.body, node.name)
                if not subs or any(ln == node.lineno for ln in target_lines):
                    found[(node.name, "")] = SymbolInfo(node.name, path, "class", "", from_deleted)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                nested = [c for c in node.body if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and overlaps(c)]
                if nested:
                    _visit(nested, cls)
                if node.name.startswith("__") and node.name.endswith("__"):
                    if cls:
                        found[(cls, "")] = SymbolInfo(cls, path, "class", "", from_deleted)
                elif len(node.name) > 1:
                    found[(node.name, cls)] = SymbolInfo(node.name, path, "func", cls, from_deleted)
            elif isinstance(node, ast.Assign):
                for tgt in node.targets:
                    if isinstance(tgt, ast.Name) and len(tgt.id) > 1:
                        found[(tgt.id, cls)] = SymbolInfo(tgt.id, path, "const", cls, from_deleted)
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and len(node.target.id) > 1:
                found[(node.target.id, cls)] = SymbolInfo(node.target.id, path, "const", cls, from_deleted)

    _visit(tree.body, "")
    return list(found.values()), None


def extract_non_python_symbols(
    path: str, source: str, target_lines: set[int], hunk_headers: list[str], *, from_deleted: bool = False
) -> list[SymbolInfo]:
    found: dict[str, SymbolInfo] = {}
    lines = source.splitlines()
    def _match_line(txt: str, *, search: bool = False) -> tuple[str, str] | None:
        for kind, pat in NON_PY_DECL_PATTERNS:
            m = pat.search(txt) if search else pat.match(txt)
            if m and m.group(1).lower() not in NON_PY_KEYWORDS and len(m.group(1)) > 1:
                return kind, m.group(1)
        return None
    for hdr in hunk_headers:
        if hit := _match_line(hdr, search=True):
            found[hit[1]] = SymbolInfo(hit[1], path, hit[0], "", from_deleted)
    for ln in sorted(target_lines):
        if not (1 <= ln <= len(lines)):
            continue
        if hit := _match_line(lines[ln - 1]):
            found[hit[1]] = SymbolInfo(hit[1], path, hit[0], "", from_deleted)
        depth = 0
        for idx in range(ln - 2, max(0, ln - 41) - 1, -1):
            row = lines[idx]
            depth += row.count("}") - row.count("{")
            if depth <= 0 and (hit := _match_line(row)):
                found[hit[1]] = SymbolInfo(hit[1], path, hit[0], "", from_deleted)
                break
    return list(found.values())


def _run_git_grep_batch(
    git_bin: str, cwd: Path, patterns: list[str], head_ref: str | None,
    source_exts: set[str], timeout: int, *, word_match: bool = True,
) -> tuple[list[tuple[str, int, str]], str | None]:
    if not patterns: return [], None
    cmd = [git_bin, "-c", "core.quotepath=false", "grep", "-n", "-F", "-I", *(["-w"] if word_match else [])]
    for p in patterns: cmd.extend(["-e", p])
    cmd.extend(["--untracked" if head_ref is None else head_ref, "--", *(f"*{ext}" for ext in sorted(source_exts))])
    try:
        proc = subprocess.run(cmd, cwd=str(cwd), text=True, capture_output=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return [], f"git_grep_timeout({timeout}s)"
    except OSError as exc:
        return [], f"git_grep_os_error:{exc}"
    if proc.returncode not in (0, 1):
        return [], f"git_grep_error(exit {proc.returncode}):{(proc.stderr or '').strip()[:120]}"
    if proc.returncode == 1 or not proc.stdout: return [], None
    prefix = f"{head_ref}:" if head_ref is not None else ""
    hits: list[tuple[str, int, str]] = []
    for raw in proc.stdout.splitlines():
        if prefix and raw.startswith(prefix): raw = raw[len(prefix):]
        parts = raw.split(":", 2)
        if len(parts) >= 3 and parts[1].isdigit(): hits.append((parts[0], int(parts[1]), parts[2]))
    return hits, None


def _is_valid_symbol_usage(line: str, sym: SymbolInfo, is_generic: bool, target_path: str) -> bool:
    """过滤字符串字面量、同名函数定义行与无关关键字参数，确保函数符号命中真实调用/导入/引用。"""
    cleaned = STRING_LIT_RE.sub('""', line)
    name = re.escape(sym.name)
    if not re.search(rf"\b{name}\b", cleaned):
        return False
    if sym.kind != "func" or lang_family(target_path) == "rb":
        return True
    if re.match(rf"^\s*(?:(?:async\s+)?def|(?:export\s+(?:default\s+)?)?(?:async\s+)?function|func(?:\s*\([^)]*\))?)\s+{name}\s*\(", line):
        return False
    if IMPORT_LINE_RE.match(line) or re.search(rf"\b{name}\s*\(", cleaned):
        return True
    return not is_generic and bool(re.search(rf"\.{name}\b(?!\s*=)", cleaned))


def analyze_code_blast_radius(
    git_bin: str, cwd: Path, changed_files: list[tuple[str, str]], diff_info: dict[str, dict[str, Any]],
    source_exts: set[str], head_ref: str | None,
    read_head_fn: Callable[[str], str | None], read_mb_fn: Callable[[str], str | None], ls_files_fn: Callable[[], list[str]],
) -> CodeAnalysis:
    res = CodeAnalysis()
    timeout = int(os.environ.get("REVIEW_PREP_GREP_TIMEOUT", "15") or "15")
    changed_set = {p for _, p in changed_files}
    biz_files = [(st, p) for st, p in changed_files if is_business_source(p, source_exts)]

    mods: set[str] = set()
    for _, p in biz_files:
        mods.add(module_bucket(p))
        if info := diff_info.get(p):
            res.net_business_lines += info["added_count"] + info["deleted_count"]
    res.business_modules = sorted(mods)
    res.semantic_hits, res.semantic_ddl_or_dep_hits = rp_risk.scan_semantic_risks(
        changed_files, diff_info, lambda p: is_business_source(p, source_exts), is_test_file, read_head_fn
    )
    if not biz_files:
        return res

    # 1. 双端符号抽取（<head> + <mb> 删除/改名符号）
    sym_map: dict[tuple[str, str, str], SymbolInfo] = {}
    export_default_files: set[str] = set()
    for st, p in biz_files:
        info = diff_info.get(p, {})
        old_p = info.get("old_path", p)
        ext = posixpath.splitext(p.lower())[1]
        head_src = read_head_fn(p) if st != "D" else None
        mb_src = read_mb_fn(old_p) if st != "A" else None
        if head_src and re.search(r"\bexport\s+default\b", head_src):
            export_default_files.add(p)
        if ext == ".py":
            for src, lns, is_del in ((head_src, info.get("added_lines", set()), False), (mb_src, info.get("deleted_lines", set()), True)):
                if src is not None and lns:
                    syms, err = extract_python_symbols(p, src, lns, from_deleted=is_del)
                    if err: res.fail_closed_reasons.append(err)
                    for s in syms:
                        sym_map.setdefault((s.name, s.def_file, s.outer_class), s)
        else:
            for src, lns, is_del in ((head_src, info.get("added_lines", set()), False), (mb_src, info.get("deleted_lines", set()), True)):
                if src is not None and lns:
                    for s in extract_non_python_symbols(p, src, lns, info.get("hunk_headers", []), from_deleted=is_del):
                        sym_map.setdefault((s.name, s.def_file, s.outer_class), s)
    res.symbols = list(sym_map.values())

    # 2. 模块导入层扫描（+ Go 同目录隐式包导入）
    stem_to_files: dict[str, list[str]] = {}
    for _, p in biz_files:
        res.importers_by_file[p] = set()
        stem, _ = posixpath.splitext(posixpath.basename(p))
        parent = posixpath.basename(posixpath.dirname(p))
        mod_stem = parent if stem in ("index", "__init__", "mod") and parent else (stem if len(stem) > 1 else "")
        if mod_stem:
            stem_to_files.setdefault(mod_stem, []).append(p)
    all_stems = sorted(stem_to_files)
    for i in range(0, len(all_stems), 45):
        batch = all_stems[i:i + 45]
        hits, err = _run_git_grep_batch(git_bin, cwd, batch, head_ref, source_exts, timeout, word_match=False)
        if err:
            res.fail_closed_reasons.append(err); break
        for fpath, _, ltxt in hits:
            if fpath in changed_set or not is_business_source(fpath, source_exts) or not IMPORT_LINE_RE.match(ltxt):
                continue
            for stem in batch:
                if re.search(rf"(?<![A-Za-z0-9_]){re.escape(stem)}(?![A-Za-z0-9_])", ltxt):
                    for def_f in stem_to_files[stem]:
                        if lang_family(fpath) == lang_family(def_f):
                            res.importers_by_file[def_f].add(fpath)

    go_dirs = {posixpath.dirname(p) for _, p in biz_files if p.endswith(".go")}
    if go_dirs:
        for repo_f in ls_files_fn():
            if repo_f.endswith(".go") and repo_f not in changed_set and is_business_source(repo_f, source_exts):
                d = posixpath.dirname(repo_f)
                if d in go_dirs:
                    for _, p in biz_files:
                        if p.endswith(".go") and posixpath.dirname(p) == d:
                            res.importers_by_file[p].add(repo_f)

    # 3. 单批多 -e git grep 1 跳调用提取 + 同语言族 + 调用语法过滤 + 泛用名收窄
    outer_classes = sorted({s.outer_class for s in res.symbols if s.outer_class})
    search_terms = sorted({s.name for s in res.symbols} | set(outer_classes))
    raw_by_term: dict[str, list[tuple[str, int, str]]] = {t: [] for t in search_terms}
    for i in range(0, len(search_terms), 45):
        batch = search_terms[i:i + 45]
        hits, err = _run_git_grep_batch(git_bin, cwd, batch, head_ref, source_exts, timeout, word_match=True)
        if err:
            res.fail_closed_reasons.append(err); break
        term_re = re.compile(r"\b(" + "|".join(re.escape(t) for t in sorted(batch, key=len, reverse=True)) + r")\b")
        for fpath, lno, ltxt in hits:
            if fpath in changed_set or not is_business_source(fpath, source_exts) or COMMENT_LINE_RE.match(ltxt):
                continue
            for tm in term_re.finditer(ltxt):
                raw_by_term[tm.group(1)].append((fpath, lno, ltxt))

    class_files = {c: {fp for fp, _, _ in raw_by_term.get(c, [])} for c in outer_classes}
    caller_files: set[str] = set()
    kept_hits: list[CallerHit] = []
    seen_hit: set[tuple[str, int, str]] = set()
    for sym in res.symbols:
        def_fam = lang_family(sym.def_file)
        same_lang_hits = [(fp, lno, ltxt) for fp, lno, ltxt in raw_by_term.get(sym.name, []) if lang_family(fp) == def_fam]
        distinct_files = {fp for fp, _, _ in same_lang_hits}
        is_generic = (sym.name.lower() in GENERIC_SYMBOLS) or (len(distinct_files) > 20)
        importers = res.importers_by_file.get(sym.def_file, set())
        cls_f = class_files.get(sym.outer_class, set()) if sym.outer_class else set()
        valid_any = matched = 0
        for fp, lno, ltxt in same_lang_hits:
            if not _is_valid_symbol_usage(ltxt, sym, is_generic, fp):
                res.unscoped_matches_filtered += 1
                continue
            valid_any += 1
            imp_hit = fp in importers
            if is_generic and not (imp_hit or fp in cls_f):
                res.unscoped_matches_filtered += 1
                continue
            key = (fp, lno, sym.name)
            if key in seen_hit:
                continue
            seen_hit.add(key); caller_files.add(fp); matched += 1
            kept_hits.append(CallerHit(fp, lno, sym.name, sym.def_file, ltxt.strip(), imp_hit))
        if is_generic and valid_any > 0 and matched == 0 and sym.name not in res.generic_needs_manual_trace:
            res.generic_needs_manual_trace.append(sym.name)

    all_importers = set().union(*res.importers_by_file.values()) if res.importers_by_file else set()
    for ed_f in export_default_files:
        caller_files.update(res.importers_by_file.get(ed_f, set()))
    res.importer_only_files = sorted(all_importers - caller_files)
    res.external_caller_files = sorted(caller_files)
    res.caller_hits = kept_hits
    if res.generic_needs_manual_trace and not res.external_caller_files and not res.importer_only_files:
        res.fail_closed_reasons.append(f"generic_symbol_needs_manual_trace:{','.join(res.generic_needs_manual_trace[:5])}")
    return res


def trim_test_file_diff(path: str, diff_lines: list[str], max_bytes: int) -> str:
    added = sum(1 for ln in diff_lines if ln.startswith("+") and not ln.startswith("+++"))
    deleted = sum(1 for ln in diff_lines if ln.startswith("-") and not ln.startswith("---"))
    raw = "\n".join(diff_lines)
    if len(raw.encode("utf-8")) <= max_bytes:
        return raw
    mandatory = list(dict.fromkeys(
        ln for ln in diff_lines
        if (ln.startswith("-") and re.match(r"^-\s*(?:(?:async\s+)?def\s+test_\w+|func\s+Test\w+|(?:it|test|describe)\s*\()", ln))
        or TEST_KEEP_RE.match(ln)
    ))
    m_blk = ("\n# [强制保留：被删测试函数 / skip / xfail 变更行]\n" + "\n".join(mandatory)) if mandatory else ""
    footer = f"\n# [测试 diff 已按配额截断：{path} 总变更 +{added}/-{deleted} 行]"
    head_budget = max(256, max_bytes - len((m_blk + footer).encode("utf-8")))
    kept, used = [], 0
    for ln in diff_lines:
        b = len((ln + "\n").encode("utf-8"))
        if used + b > head_budget:
            break
        kept.append(ln); used += b
    return "\n".join(kept) + m_blk + footer
