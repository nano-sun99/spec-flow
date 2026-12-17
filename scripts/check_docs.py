#!/usr/bin/env python3
"""spec-flow 文档检查引擎（全部阈值与真身配置由 specflow_meta 驱动）。"""
from __future__ import annotations

import argparse
import json
import os
import posixpath
import re
import sys
from pathlib import Path
from urllib.parse import unquote

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

import specflow_meta  # noqa: E402

SKILL_FRONTMATTER_MAX = 500
SKILL_BODY_MAX_CHARS = 2600
SKILL_MAX_LINES = 60
SKILL_MAX_ALERTS = 3


def read_utf8(path: Path) -> str:
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def unfenced(text: str) -> list[str]:
    out, fence = [], None
    for line in text.splitlines():
        st = line.lstrip()
        if fence:
            if st.startswith(fence):
                fence = None
            continue
        if st.startswith("```") or st.startswith("~~~"):
            fence = st[:3]
            out.append("")
            continue
        out.append(line)
    return out


def visible_len(line: str) -> int:
    return len(re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line))


def github_slug(heading: str) -> str:
    # 对齐 GitHub github-slugger：转小写、去内联代码/链接语法、去标点（保留字母/数字/汉字/空格/连字符）、
    # 每个空格逐一替换为 '-'（不折叠连续空格，保持与 GitHub 渲染一致）。
    s = heading.strip().lower()
    s = re.sub(r"`([^`]*)`", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"[^\w\s\u4e00-\u9fff-]", "", s)
    return s.replace(" ", "-")


def heading_slugs(path: Path) -> set[str]:
    slugs: set[str] = set()
    counts: dict[str, int] = {}
    text = read_utf8(path)
    for line in unfenced(text):
        m = re.match(r"^#{1,6}\s+(.+?)\s*$", line)
        if not m:
            continue
        base = github_slug(m.group(1))
        n = counts.get(base, 0)
        counts[base] = n + 1
        slugs.add(base if n == 0 else f"{base}-{n}")
    return slugs


def exists_exact(root: Path, path: str) -> bool:
    if not path or path.startswith("/"):
        return False
    norm = posixpath.normpath(path)
    if norm.startswith("/") or norm.startswith("..") or norm == ".":
        return False
    cur = root
    for part in norm.split("/"):
        if not cur.is_dir() or part not in os.listdir(cur):
            return False
        cur = cur / part
    return cur.exists()


def strip_html_comments(text: str) -> str:
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def extract_fenced(text: str) -> str:
    out, fence = [], None
    for line in text.splitlines():
        st = line.lstrip()
        if fence:
            if st.startswith(fence):
                fence = None
            else:
                out.append(line)
            continue
        if st.startswith("```") or st.startswith("~~~"):
            fence = st[:3]
    return "\n".join(out)


def extract_h2_section(text: str, heading_prefix: str) -> str:
    collecting, out = False, []
    for line in text.splitlines():
        if line.startswith("## "):
            if collecting:
                break
            if line.startswith(heading_prefix):
                collecting = True
        if collecting:
            out.append(line)
    return "\n".join(out)


def is_warn(num: int, den: int) -> bool:
    return num * 10 >= den * 9


def fmt_pct(num: int, den: int) -> str:
    return f"{(num * 1000 // den) / 10:.1f}%"


def parse_readme_sections(text: str) -> list[tuple[str | None, str | None, int]]:
    out, fence, pending, pend_line = [], None, None, 0
    for i, line in enumerate(text.splitlines(), 1):
        st = line.lstrip()
        if fence:
            if st.startswith(fence):
                fence = None
            continue
        if st.startswith("```") or st.startswith("~~~"):
            fence = st[:3]
            continue
        m = re.fullmatch(r"<!--\s*s:([a-z0-9-]+)\s*-->", line.strip())
        if m:
            if pending is not None:
                out.append((pending, None, pend_line))
            pending, pend_line = m.group(1), i
            continue
        if re.match(r"##\s+\S", line):
            out.append((pending, line, i))
            pending = None
        elif st and pending is not None:
            out.append((pending, None, pend_line))
            pending = None
    if pending is not None:
        out.append((pending, None, pend_line))
    return out


def _baseline_sort_key(name: str) -> tuple[int, str, str, str]:
    m = re.match(r"^(\d{4}-\d{2}-\d{2})(?:-(.+))?\.json$", name)
    if m:
        return (1, m.group(1), m.group(2) or "", name)
    return (0, "", "", name)


def check_eval_baseline_gap(root: Path) -> None:
    sdir = root / "evals" / "scenarios"
    bdir = root / "evals" / "baselines"
    scenario_files = sorted(p for p in sdir.glob("*.json") if p.is_file()) if sdir.is_dir() else []
    baseline_files = (
        sorted((p for p in bdir.glob("*.json") if p.is_file()), key=lambda p: _baseline_sort_key(p.name))
        if bdir.is_dir()
        else []
    )
    if not scenario_files and not bdir.is_dir():
        return
    if not baseline_files:
        print(
            f"[黄] Eval 基线欠账预警：evals/scenarios/ 共 {len(scenario_files)} 条场景，"
            "evals/baselines/ 尚无基线文件（请按 AGENTS.md 第 5 条刷新真模型基线）"
        )
        return
    latest = baseline_files[-1]
    try:
        data = json.loads(read_utf8(latest))
        results = data.get("results") if isinstance(data, dict) else None
        if not isinstance(results, list):
            raise ValueError("缺少 results 数组")
        covered = len(results)
    except Exception as exc:  # noqa: BLE001
        print(f"[黄] Eval 基线欠账预警：最新基线 {latest.name} 无法解析（{exc}），请刷新 evals/baselines/")
        return
    gap = len(scenario_files) - covered
    if gap >= specflow_meta.EVAL_BASELINE_GAP_WARN:
        print(
            f"[黄] Eval 基线欠账预警：当前 {len(scenario_files)} 条场景，最新基线 {latest.name} "
            f"仅覆盖 {covered} 条（欠账 {gap} ≥ {specflow_meta.EVAL_BASELINE_GAP_WARN}），请刷新 evals/baselines/"
        )


def check_specs_backlog(root: Path) -> None:
    specs_dir = root / "docs" / "specs"
    if not specs_dir.is_dir():
        return
    active_specs = sorted(
        p.name for p in specs_dir.iterdir()
        if p.is_file() and p.name.endswith(".md")
    )
    if len(active_specs) > specflow_meta.SPECS_BACKLOG_MAX_ACTIVE:
        preview = "、".join(active_specs[:5])
        label = "前 5 份：" if len(active_specs) > 5 else "列表："
        print(
            f"[黄] 活跃规格滞留预警：docs/specs/ 现有 {len(active_specs)} 份未归档规格"
            f"（上限 {specflow_meta.SPECS_BACKLOG_MAX_ACTIVE}；{label}{preview}），"
            "请按关单收尾规则归档至 docs/specs/archive/"
        )


def run_checks(root: Path) -> int:
    red = False

    def report(ok: bool, msg: str) -> None:
        nonlocal red
        red = red or not ok
        print(("[绿] " if ok else "[红] ") + msg)

    try:
        # ── 1. SKILL.md frontmatter 与预算 ─────────────────────────────────
        skill_text = read_utf8(root / "SKILL.md")
        lines = skill_text.splitlines(keepends=True)
        if not lines or lines[0].rstrip("\r\n") != "---":
            raise ValueError("SKILL.md 开头没有 frontmatter")
        end = None
        for i in range(1, len(lines)):
            s = lines[i].rstrip("\r\n")
            if s == "---":
                end = i
                break
            if not (s.strip() == "" or re.match(r"[A-Za-z0-9_-]+\s*:", s) or s[:1] in " \t"):
                break
        if end is None:
            raise ValueError("SKILL.md frontmatter 缺少结束行 ---")
        front = "".join(lines[:end + 1])
        body = "".join(lines[end + 1:])
        meta: dict[str, str] = {}
        for line in lines[1:end]:
            m = re.fullmatch(r"(name|description): ([^\r\n]+)[\r\n]*", line)
            if not m or m.group(1) in meta:
                raise ValueError("frontmatter 仅允许不重复的 name 与单行 description")
            meta[m.group(1)] = m.group(2)
        if meta.get("name") != "spec-flow":
            raise ValueError("frontmatter name 必须为 spec-flow")
        desc = json.loads(meta.get("description", ""))
        if not isinstance(desc, str) or not desc.strip() or "\n" in desc or "\r" in desc:
            raise ValueError("frontmatter description 必须为非空单行字符串")

        report(len(front) <= SKILL_FRONTMATTER_MAX, f"SKILL.md frontmatter {len(front)} / {SKILL_FRONTMATTER_MAX} 字")
        report(
            len(body) <= SKILL_BODY_MAX_CHARS and len(lines) <= SKILL_MAX_LINES,
            f"SKILL.md 正文 {len(body):,} / {SKILL_BODY_MAX_CHARS:,} 字，{len(lines)} / {SKILL_MAX_LINES} 行",
        )
        alerts = body.count("⚠") + body.count("⛔")
        report(alerts <= SKILL_MAX_ALERTS, f"SKILL.md 警示符 {alerts} / {SKILL_MAX_ALERTS}")

        # ── 2. 分层预算：必读核总上限 + L0 严控 + 按需单文件预算 + 单行上限 ─
        budget_err: list[str] = []
        budget_warn: list[str] = []
        always_read_chars = len(body)
        skill_ok = len(body) <= SKILL_BODY_MAX_CHARS and len(lines) <= SKILL_MAX_LINES
        if skill_ok and (is_warn(len(body), SKILL_BODY_MAX_CHARS) or is_warn(len(lines), SKILL_MAX_LINES)):
            pct = (
                fmt_pct(len(body), SKILL_BODY_MAX_CHARS)
                if len(body) * SKILL_MAX_LINES >= len(lines) * SKILL_BODY_MAX_CHARS
                else fmt_pct(len(lines), SKILL_MAX_LINES)
            )
            budget_warn.append(f"SKILL.md正文({len(lines)}/{SKILL_MAX_LINES}行, {len(body)}/{SKILL_BODY_MAX_CHARS}字, {pct})")

        for path, (max_l, max_c) in specflow_meta.CORE_BUDGETS.items():
            if not exists_exact(root, path):
                budget_err.append(f"缺失 {path}")
                continue
            t = read_utf8(root / path)
            lc, cc = len(t.splitlines()), len(t)
            if path in specflow_meta.ALWAYS_READ_REFS:
                always_read_chars += cc
            if lc > max_l or cc > max_c:
                budget_err.append(f"{path}({lc}/{max_l}行, {cc}/{max_c}字)")
            elif is_warn(lc, max_l) or is_warn(cc, max_c):
                budget_warn.append(f"{path}({lc}/{max_l}行, {cc}/{max_c}字)")

        for path in specflow_meta.ALWAYS_READ_REFS:
            if path not in specflow_meta.CORE_BUDGETS and exists_exact(root, path):
                always_read_chars += len(read_utf8(root / path))

        if always_read_chars <= specflow_meta.ALWAYS_READ_MAX and is_warn(always_read_chars, specflow_meta.ALWAYS_READ_MAX):
            budget_warn.append(
                f"必读核({always_read_chars:,}/{specflow_meta.ALWAYS_READ_MAX:,}字, "
                f"{fmt_pct(always_read_chars, specflow_meta.ALWAYS_READ_MAX)})"
            )
        report(
            not budget_err,
            "核心层单文件预算全部达标" if not budget_err else "核心层超预算：" + "；".join(budget_err),
        )
        report(
            always_read_chars <= specflow_meta.ALWAYS_READ_MAX,
            f"必读核字数（SKILL正文+L0-L2）{always_read_chars:,} / {specflow_meta.ALWAYS_READ_MAX:,} 字",
        )

        pb_root = root / "references" / "30-playbooks"
        playbook_files = (
            sorted(
                (Path(dp) / f).relative_to(root).as_posix()
                for dp, _, fs in os.walk(pb_root)
                for f in fs
                if f.endswith(".md") and (Path(dp) / f).is_file()
            )
            if pb_root.is_dir()
            else []
        )
        pb_err: list[str] = []
        for path in playbook_files:
            cc = len(read_utf8(root / path))
            if cc > specflow_meta.PLAYBOOK_MAX_CHARS:
                pb_err.append(f"{path}({cc}/{specflow_meta.PLAYBOOK_MAX_CHARS}字)")
            elif is_warn(cc, specflow_meta.PLAYBOOK_MAX_CHARS):
                budget_warn.append(f"{path}({cc}/{specflow_meta.PLAYBOOK_MAX_CHARS}字)")
        report(
            not pb_err,
            f"按需 Playbook 单文件预算全部达标（{len(playbook_files)} 份，每份 ≤ {specflow_meta.PLAYBOOK_MAX_CHARS:,} 字）"
            if not pb_err
            else "Playbook 超预算：" + "；".join(pb_err),
        )

        active_rule_files = specflow_meta.discover_active_rule_files(root)
        other_rule_files = [
            p for p in active_rule_files
            if p != "SKILL.md" and p not in specflow_meta.CORE_BUDGETS and p not in set(playbook_files)
        ]
        other_err: list[str] = []
        for path in other_rule_files:
            cap = (
                specflow_meta.STANDARDS_MAX_CHARS
                if path.startswith("references/25-standards/")
                else specflow_meta.OTHER_RULE_BUDGETS.get(path, specflow_meta.STANDARDS_MAX_CHARS)
            )
            cc = len(read_utf8(root / path))
            if cc > cap:
                other_err.append(f"{path}({cc}/{cap}字)")
            elif is_warn(cc, cap):
                budget_warn.append(f"{path}({cc}/{cap}字)")
        report(
            not other_err,
            f"其余现行规则单文件预算全部达标（{len(other_rule_files)} 份，覆盖全部 {len(active_rule_files)} 份现行规则单文件上限）"
            if not other_err
            else "其余现行规则超预算：" + "；".join(other_err),
        )

        any_budget_over = (
            (not skill_ok)
            or bool(budget_err)
            or (always_read_chars > specflow_meta.ALWAYS_READ_MAX)
            or bool(pb_err)
            or bool(other_err)
        )
        if budget_warn:
            print("[黄] 预算预警（≥90%，新增须优先清理复述或合并旧条款）：" + "；".join(budget_warn))
        elif not any_budget_over:
            print("[信息] 全部规则预算余量充足（均 < 90%）")

        total_rule_chars = sum(len(read_utf8(root / path)) for path in active_rule_files)
        print(f"[信息] 全仓现行规则总字数 {total_rule_chars:,} 字（覆盖 {len(active_rule_files)} 份文件，观测统计、不设全仓硬上限）")

        long_lines: list[str] = []
        for path in active_rule_files:
            raw_lines = read_utf8(root / path).splitlines()
            start_idx = 0
            if path == "SKILL.md" and raw_lines and raw_lines[0].strip() == "---":
                for j in range(1, len(raw_lines)):
                    if raw_lines[j].strip() == "---":
                        start_idx = j + 1
                        break
            for i in range(start_idx, len(raw_lines)):
                vlen = visible_len(raw_lines[i])
                if vlen > specflow_meta.MAX_VISIBLE_LINE:
                    long_lines.append(f"{path}:{i + 1}({vlen}字)")
        report(
            not long_lines,
            f"现行规则正文单行可见字数均 ≤ {specflow_meta.MAX_VISIBLE_LINE}（覆盖 {len(active_rule_files)} 份文件）"
            if not long_lines
            else "单行超长：" + "、".join(long_lines[:10]),
        )

        # ── 3. 相对链接、精确 GitHub #锚点可达性与零归档外链 ──────────────
        extra_docs = [p for p in specflow_meta.EXTRA_DOC_FILES if (root / p).is_file()]
        refs_root = root / "references"
        all_ref_mds = (
            sorted(
                (Path(dp) / f).relative_to(root).as_posix()
                for dp, _, fs in os.walk(refs_root)
                for f in fs
                if f.endswith(".md") and (Path(dp) / f).is_file()
            )
            if refs_root.is_dir()
            else []
        )
        all_check_files = ["SKILL.md", "README.md", "README.zh-CN.md"] + extra_docs + all_ref_mds
        active_rule_set = set(active_rule_files)
        slug_cache: dict[str, set[str]] = {}
        link_err, archive_err = [], []
        for rel in all_check_files:
            if not (root / rel).is_file():
                continue
            text = "\n".join(unfenced(read_utf8(root / rel)))
            for m in re.finditer(r"\[[^\]]*\]\(([^)\s]+)\)", text):
                raw = m.group(1)
                if raw.startswith(("http://", "https://", "mailto:")):
                    continue
                target_part, anchor = (raw.split("#", 1) + [""])[:2]
                if target_part.startswith("/"):
                    link_err.append(f"{rel} → {raw}（禁止以 / 开头绝对路径）")
                    continue
                if not target_part:
                    target_path = rel
                else:
                    rel_dir = posixpath.dirname(rel)
                    target_path = posixpath.normpath(posixpath.join(rel_dir, target_part) if rel_dir else target_part)
                if not exists_exact(root, target_path):
                    link_err.append(f"{rel} → {raw}")
                    continue
                if rel in active_rule_set and (target_path == "docs/archive" or target_path.startswith("docs/archive/")):
                    archive_err.append(f"{rel} → {target_path}")
                if anchor and (root / target_path).is_file() and target_path.endswith(".md"):
                    if target_path not in slug_cache:
                        slug_cache[target_path] = heading_slugs(root / target_path)
                    decoded_anchor = unquote(anchor)
                    if decoded_anchor not in slug_cache[target_path]:
                        link_err.append(f"{rel} → {raw}（锚点不存在）")
        report(
            not link_err,
            f"全部相对链接与精确 #锚点可达（核查 {len(all_check_files)} 份文件）"
            if not link_err
            else "断链 / 坏锚点：" + "、".join(link_err),
        )
        report(
            not archive_err,
            "现行规则无指向 docs/archive 的遗留依赖"
            if not archive_err
            else "仍依赖归档文件：" + "、".join(archive_err),
        )

        # ── 4. 核心 owner 章节、分段专检与全目录孤儿文件 ──────────────────
        owner_err: list[str] = []
        for path, tokens in specflow_meta.OWNER_CHECKS.items():
            if not exists_exact(root, path):
                owner_err.append(f"缺失核心文件 {path}")
                continue
            source_txt = body if path == "SKILL.md" else read_utf8(root / path)
            raw_txt = strip_html_comments(source_txt)
            body_txt = "\n".join(unfenced(raw_txt))
            for tok in tokens:
                if tok not in body_txt:
                    owner_err.append(f"{path} 非围栏正文缺「{tok}」")

        for path, heading_prefix, token, fenced_only, label in specflow_meta.OWNER_SECTION_GUARDS:
            if not exists_exact(root, path):
                if path not in specflow_meta.OWNER_CHECKS:
                    owner_err.append(f"缺失核心文件 {path}")
                continue
            source_txt = body if path == "SKILL.md" else read_utf8(root / path)
            raw_txt = strip_html_comments(source_txt)
            sec_src = raw_txt if fenced_only else "\n".join(unfenced(raw_txt))
            sec = extract_h2_section(sec_src, heading_prefix)
            if fenced_only:
                sec = extract_fenced(sec)
            if token not in sec:
                owner_err.append(f"{path} {label}缺「{token}」")

        skill_links = set(re.findall(r"\]\((references/[^)#\s]+\.md)(?:#[^)\s]*)?\)", "\n".join(unfenced(skill_text))))
        case_mds = [p for p in all_ref_mds if p.startswith("references/40-cases/") and p != "references/40-cases/INDEX.md"]
        nav_targets = [p for p in active_rule_files if p != "SKILL.md"] + (
            ["references/40-cases/INDEX.md"] if exists_exact(root, "references/40-cases/INDEX.md") else []
        )
        orphans = [p for p in nav_targets if p not in skill_links]
        if orphans:
            owner_err.append("SKILL.md 未链接：" + "、".join(orphans))
        if not exists_exact(root, "references/40-cases/INDEX.md"):
            owner_err.append("缺失 references/40-cases/INDEX.md")
        else:
            idx_text = "\n".join(unfenced(read_utf8(root / "references/40-cases/INDEX.md")))
            idx_links = set(re.findall(r"\]\(([^)#\s]+\.md)(?:#[^)\s]*)?\)", idx_text))
            orphan_cases = [posixpath.basename(p) for p in case_mds if posixpath.basename(p) not in idx_links]
            if orphan_cases:
                owner_err.append("40-cases/INDEX.md 未登记：" + "、".join(orphan_cases))
        report(
            not owner_err,
            f"核心 owner 章节、{len(nav_targets)} 份导航与 {len(case_mds)} 份案例索引齐全"
            if not owner_err
            else "结构缺失：" + "；".join(owner_err),
        )

        # ── 5. 双语 README 同步 ────────────────────────────────────────────
        readmes = {n: read_utf8(root / n) for n in ("README.md", "README.zh-CN.md")}
        secs = {n: parse_readme_sections(t) for n, t in readmes.items()}
        ma = [m or "（无标记）" for m, _, _ in secs["README.md"]]
        mb = [m or "（无标记）" for m, _, _ in secs["README.zh-CN.md"]]
        diff: list[str] = []
        for name, arr in (("README.md", ma), ("README.zh-CN.md", mb)):
            dups = sorted({x for x in arr if x != "（无标记）" and arr.count(x) > 1})
            if dups:
                diff.append(f"{name} 节标记重复：" + "、".join(dups))
        if [x for x in ma if x not in mb]:
            diff.append("仅 README.md 有：" + "、".join(x for x in ma if x not in mb))
        if [x for x in mb if x not in ma]:
            diff.append("仅 README.zh-CN.md 有：" + "、".join(x for x in mb if x not in ma))
        if not diff and ma != mb:
            diff.append("顺序不一致")
        report(
            not diff,
            f"双语 README 节标记 {len(ma)} / {len(mb)} 一一对应且无重复"
            if not diff
            else "双语节标记不一致：" + "；".join(diff),
        )

        loose = [f"{n}:{ln} 标记 s:{m} 未贴 ## 标题" for n in secs for m, h, ln in secs[n] if m and not h]
        loose += [f"{n}:{ln} 标题「{h.strip()}」无标记" for n in secs for m, h, ln in secs[n] if h and not m]
        report(not loose, "每个节标记均贴着 ## 标题" if not loose else "；".join(loose))

        top_refs = sorted(specflow_meta.TOP_REF_ENTRIES)
        unlisted = [p for p in top_refs if not all(p in readmes[n] for n in readmes)]
        report(
            not unlisted,
            f"双语 README 均点到全部 {len(top_refs)} 项核心参考入口"
            if not unlisted
            else "双语 README 漏列：" + "、".join(unlisted),
        )

        bogus = sorted({
            p for n in readmes
            for p in re.findall(r"(?<![/\w.-])references/[^\s`'\"()<>\[\]|，。；：、）]+?\.md", "\n".join(unfenced(readmes[n])))
            if not exists_exact(root, p)
        })
        report(
            not bogus,
            "README 内点到的 references 路径均存在"
            if not bogus
            else "README 指向不存在路径：" + "、".join(bogus),
        )

        # ── 6. 机械化防腐纯 [黄] 预警（不影响退出码 0）─────────────────────
        check_eval_baseline_gap(root)
        check_specs_backlog(root)

    except Exception as exc:  # noqa: BLE001
        report(False, f"文档检查异常：{exc}")

    print("红" if red else "绿")
    return 1 if red else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="spec-flow 文档检查引擎")
    parser.add_argument("--root", default=None, help="仓库根目录（默认为脚本上两级目录）")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parent.parent
    return run_checks(root)


if __name__ == "__main__":
    sys.exit(main())
