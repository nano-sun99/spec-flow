"""配置加载、POSIX ** glob、路径词段高危匹配与业务语义/依赖节高危扫描内部模块。"""
from __future__ import annotations

import json
import posixpath
import re
from pathlib import Path
from typing import Any, Callable

import review_prep_spec as rp_spec

ALLOWED_CONFIG_KEYS: set[str] = {
    "max_bytes", "caller_threshold", "module_threshold", "net_lines_threshold",
    "risk_paths", "exclude_risk_paths", "allow_large_files", "source_extensions",
}
DEFAULT_RISK_SEGMENTS: set[str] = {
    "auth", "oauth", "jwt", "security", "rbac", "acl", "permission", "policy",
    "payment", "billing", "wallet", "ledger", "migration", "migrations",
    "schema", "ddl", "concurrency", "mutex", "constitution", "check-change",
}
SQL_DDL_RE = re.compile(
    r"\b(?:ALTER\s+TABLE|DROP\s+TABLE|DROP\s+INDEX|TRUNCATE(?:\s+TABLE)?|DELETE\s+FROM)\b",
    re.IGNORECASE,
)
CONCURRENCY_PRIM_RE = re.compile(
    r"\b(?:SELECT\s+FOR\s+UPDATE|select_for_update|transaction\.atomic|BEGIN\s+TRANSACTION|"
    r"ISOLATION\s+LEVEL\s+SERIALIZABLE|pthread_mutex|sync\.Mutex|sync\.RWMutex|"
    r"threading\.Lock|threading\.RLock|asyncio\.Lock|fcntl\.flock|pg_advisory_lock|O_NOFOLLOW|LOCK\s+TABLE)\b",
    re.IGNORECASE,
)
COMMENT_LINE_RE = re.compile(r"^\s*(?://|#|/\*|\*|--|<!--)")
HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@\s*(.*)$")


def compile_glob(pattern: str) -> re.Pattern[str]:
    """Python 3.10+ 确定性 POSIX glob 正则编译器（兼容 **/ 零层与多层目录）。"""
    pat = pattern.replace("\\", "/").strip().removeprefix("./")
    if pat.endswith("/"):
        pat += "**"
    out, i, n = ["^"], 0, len(pat)
    while i < n:
        ch = pat[i]
        if ch == "*":
            if i + 1 < n and pat[i + 1] == "*":
                if i + 2 < n and pat[i + 2] == "/":
                    out.append("(?:.*/)?")
                    i += 3
                elif i > 0 and pat[i - 1] == "/" and i + 2 == n:
                    out[-1] = "(?:/.*)?"
                    i += 2
                else:
                    out.append(".*")
                    i += 2
            else:
                out.append("[^/]*")
                i += 1
        elif ch == "?":
            out.append("[^/]")
            i += 1
        elif ch == "[":
            j = i + 1 + (1 if i + 1 < n and pat[i + 1] in ("!", "^") else 0)
            if j < n and pat[j] == "]":
                j += 1
            while j < n and pat[j] != "]":
                j += 1
            if j >= n:
                out.append(re.escape(ch))
                i += 1
            else:
                inner = pat[i + 1:j]
                out.append(f"[^{inner[1:]}]" if inner.startswith("!") else f"[{inner}]")
                i = j + 1
        else:
            out.append(re.escape(ch))
            i += 1
    out.append("$")
    return re.compile("".join(out))


def is_glob_pattern(expr: str) -> bool:
    return any(c in expr for c in ("/", "*", "?", "["))


def _path_word_tokens(path: str) -> set[str]:
    tokens: set[str] = set()
    for part in path.replace("\\", "/").split("/"):
        if not part:
            continue
        stem = part.rsplit(".", 1)[0] if "." in part else part
        if stem:
            tokens.add(stem.lower())
        for sub in re.split(r"[._-]+", part):
            if not sub:
                continue
            tokens.add(sub.lower())
            for ctok in re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", sub).split():
                cl = ctok.lower()
                tokens.add(cl)
                stripped = re.sub(r"\d+$", "", cl)
                if len(stripped) >= 3:
                    tokens.add(stripped)
    return tokens


def match_high_risk_path(
    path: str,
    active_segments: set[str],
    active_globs: list[tuple[str, re.Pattern[str]]],
    exclude_globs: list[re.Pattern[str]],
) -> str | None:
    norm = path.replace("\\", "/")
    if any(rx.match(norm) for rx in exclude_globs):
        return None
    tokens = _path_word_tokens(norm)
    for seg in sorted(active_segments):
        s = seg.lower()
        if s in tokens or f"{s}s" in tokens or f"{s}es" in tokens or (s.endswith("y") and f"{s[:-1]}ies" in tokens):
            return f"segment:{seg}"
    for raw, rx in active_globs:
        if rx.match(norm):
            return f"glob:{raw}"
    return None


def parse_agents_md_risk_paths(text: str) -> tuple[list[str], str | None]:
    """仅解析 AGENTS.md 中 9 行 `## 流程规矩：来自 spec-flow` 块外独立普通节的 `- 高危路径：`。"""
    cleaned = rp_spec.strip_html_comments_preserve_lines(text)
    in_spec_flow_block, found = False, []
    for lno, line in rp_spec.unfenced_with_lineno(cleaned):
        if hm := re.match(r"^##\s+(.+?)\s*$", line):
            in_spec_flow_block = hm.group(1).strip().startswith("流程规矩")
            continue
        if in_spec_flow_block or not (m := re.match(r"^\s*[-*]\s*高危路径[：:]\s*(.*)$", line)):
            continue
        raw = m.group(1).strip()
        if not raw or raw.count("`") % 2 != 0:
            return [], f"agents_md_risk_paths_parse_error:L{lno}"
        for part in re.split(r"[,，、]", raw):
            tok = part.strip()
            if tok.startswith("`") and tok.endswith("`") and len(tok) >= 2:
                tok = tok[1:-1].strip()
            if not tok or "`" in tok or tok.startswith("/") or ".." in tok.split("/") or tok.count("[") != tok.count("]"):
                return [], f"agents_md_risk_paths_parse_error:L{lno}:{part!r}"
            found.append(tok)
    return found, None


def load_config_json(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    if not path.is_file():
        return None, f"--config 文件不存在：{path}"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"--config JSON 解析失败：{exc}"
    if not isinstance(data, dict):
        return None, "--config 根节点必须为 JSON 对象"
    unknown = sorted(set(data.keys()) - ALLOWED_CONFIG_KEYS)
    if unknown:
        return None, f"--config 含未白名单字段：{', '.join(unknown)}"
    for k in ("max_bytes", "caller_threshold", "module_threshold", "net_lines_threshold"):
        if k in data and not (type(data[k]) is int and data[k] > 0):
            return None, f"--config.{k} 必须为正整数"
    for k in ("risk_paths", "exclude_risk_paths", "allow_large_files", "source_extensions"):
        if k in data:
            v = data[k]
            if not (isinstance(v, list) and all(isinstance(x, str) and x.strip() for x in v)):
                return None, f"--config.{k} 必须为非空字符串数组"
    return data, None


def scan_semantic_risks(
    changed_files: list[tuple[str, str]],
    diff_info: dict[str, dict[str, Any]],
    is_biz_fn: Callable[[str], bool],
    is_test_fn: Callable[[str], bool],
    read_head_fn: Callable[[str], str | None],
) -> tuple[list[str], list[str]]:
    """仅扫业务源码 +/- 非注释行与依赖清单依赖节增删行。"""
    all_hits: list[str] = []
    ddl_or_dep: list[str] = []
    for _, path in changed_files:
        info = diff_info.get(path)
        if not info:
            continue
        base_l = posixpath.basename(path).lower()
        if dep_hit := _check_dependency_manifest_diff(path, base_l, info["diff_lines"], read_head_fn):
            all_hits.append(dep_hit)
            ddl_or_dep.append(dep_hit)
            continue
        ext = posixpath.splitext(path.lower())[1]
        if not (is_biz_fn(path) or (ext == ".sql" and not is_test_fn(path))):
            continue
        ddl_m = conc_m = False
        for dl in info["diff_lines"]:
            if not dl.startswith(("+", "-")) or dl.startswith(("+++", "---")) or COMMENT_LINE_RE.match(dl[1:]):
                continue
            if not ddl_m and SQL_DDL_RE.search(dl[1:]):
                all_hits.append(f"sql_ddl:{path}")
                ddl_or_dep.append(f"sql_ddl:{path}")
                ddl_m = True
            if not conc_m and CONCURRENCY_PRIM_RE.search(dl[1:]):
                all_hits.append(f"concurrency_primitive:{path}")
                conc_m = True
    return all_hits, ddl_or_dep


def _check_dependency_manifest_diff(
    path: str, base_l: str, diff_lines: list[str], read_head_fn: Callable[[str], str | None]
) -> str | None:
    if re.fullmatch(r"requirements.*\.txt", base_l):
        return f"dependency_manifest:{path}" if any(
            dl.startswith(("+", "-")) and not dl.startswith(("+++", "---"))
            and dl[1:].strip() and not dl[1:].strip().startswith("#")
            for dl in diff_lines
        ) else None
    if base_l == "go.mod":
        return f"dependency_manifest:{path}" if any(
            dl.startswith(("+", "-")) and not dl.startswith(("+++", "---")) and (
                dl[1:].strip().startswith("require")
                or re.match(r"^[A-Za-z0-9._/-]+\s+v\d+\.\d+", dl[1:].strip())
            )
            for dl in diff_lines
        ) else None
    if base_l not in ("package.json", "pyproject.toml", "cargo.toml"):
        return None
    text = read_head_fn(path) or ""
    if base_l == "package.json":
        keys = ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies", "overrides", "resolutions")
        dep_lines, key_hit = _json_dep_lines(text, keys), lambda s: any(f'"{k}"' in s for k in keys)
    else:
        dep_lines, key_hit = _toml_dep_lines(text), lambda s: bool(re.search(r"\bdependencies\b", s))
    cur_new = 0
    for dl in diff_lines:
        if hm := HUNK_RE.match(dl):
            cur_new = int(hm.group(3))
            continue
        if dl.startswith("+") and not dl.startswith("+++"):
            if cur_new in dep_lines or key_hit(dl):
                return f"dependency_manifest:{path}"
            cur_new += 1
        elif dl.startswith("-") and not dl.startswith("---"):
            if cur_new in dep_lines or (cur_new - 1) in dep_lines or key_hit(dl):
                return f"dependency_manifest:{path}"
        elif dl.startswith(" "):
            cur_new += 1
    return None


def _json_dep_lines(text: str, keys: tuple[str, ...]) -> set[int]:
    out: set[int] = set()
    in_blk, depth = False, 0
    pat = re.compile(r'"(' + "|".join(keys) + r')"\s*:\s*\{')
    for idx, ln in enumerate(text.splitlines(), 1):
        if not in_blk and pat.search(ln):
            in_blk, depth = True, ln.count("{") - ln.count("}")
            out.add(idx)
            if depth <= 0:
                in_blk = False
        elif in_blk:
            out.add(idx)
            depth += ln.count("{") - ln.count("}")
            if depth <= 0:
                in_blk = False
    return out


def _toml_dep_lines(text: str) -> set[int]:
    out: set[int] = set()
    in_sec = in_arr = False
    for idx, ln in enumerate(text.splitlines(), 1):
        st = ln.strip()
        if st.startswith("[") and not in_arr:
            in_sec = bool(re.search(r"dependencies", st, re.IGNORECASE))
            if in_sec:
                out.add(idx)
        elif re.match(r"^(?:optional-)?dependencies\s*=\s*\[", st):
            in_arr = "]" not in st.split("[", 1)[1]
            out.add(idx)
        elif in_arr:
            out.add(idx)
            if "]" in st:
                in_arr = False
        elif in_sec:
            out.add(idx)
    return out
