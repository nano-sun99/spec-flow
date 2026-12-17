#!/usr/bin/env python3
"""spec-flow 跨仓便携接入、体检、旧 5 选修折叠与安全迁标工具。

遵循 specs/2026-12-17-unified-full-standard-and-anti-rot.md §4.4 冻结契约：
- 纯 Python 3.9+ 标准库实现，元数据单一事实源来自 scripts/specflow_meta.py；
- 严格区分 --check（只读体检）、--apply（幂等落档与建标）、--migrate-labels（L0-1 迁标隔离闸）；
- 退出码：0=合规/落地全部成功；1=体检缺口或冲突报错；2=安全闸拦截。
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import errno
import json
import os
import posixpath
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

import specflow_meta  # noqa: E402

EXIT_OK = 0
EXIT_GAP = 1
EXIT_GATE = 2

ARCHIVE_TITLE = "## 流程规矩：来自 spec-flow"
ARCHIVE_LEAD = "本项目全量遵循 `spec-flow` 规范；唯一真相源在中央，**不复述正文、不放副本、不做同步机制**。"
ARCHIVE_ENTRY_SUFFIX = "（改规矩改真身；认领既有 issue 从交付段进）"

CANONICAL_OPTIN_HEADINGS: frozenset[str] = frozenset(
    {
        "## 已启用：决策记录（ADR）",
        "## 已启用：决策记录",
        "## 已采用：决策记录（ADR）",
        "## 已采用：决策记录",
        "## 已采用：文档生命周期备忘录",
        "## 已采用：文档生命周期",
        "## 已采用：issue 状态标签",
        "## 已采用：issue 状态",
        "## 已采用：issue 类型标签",
        "## 已采用：issue 类型",
        "## 已采用：发布纪律",
    }
)
LEGACY_OPTIN_PREFIXES: tuple[str, ...] = (
    "## 已启用：决策记录",
    "## 已采用：决策记录",
    "## 已采用：文档生命周期",
    "## 已采用：issue 状态",
    "## 已采用：issue 类型",
    "## 已采用：发布纪律",
)
LEGACY_PLAYBOOK_REFS: tuple[str, ...] = (
    "references/30-playbooks/adr.md",
    "references/30-playbooks/labels.md",
    "references/30-playbooks/release.md",
    "references/release-discipline.md",
)

STANDARD_LEGACY_BULLET_PREFIXES: tuple[str, ...] = (
    "- 入口：",
    "- 入口与已采选修",
    "- 落点：",
    "- 动作：",
    "- 差异：",
    "- 动作差异：",
    "- 动作与差异：",
    "- 验收：",
    "- 唯一正文：",
    "- 现状文档：",
    "- ADR 目录：",
    "- 目录：",
    "- 测试环境：",
    "- 发布记录：",
    "- 测试与发布：",
    "- 文档检查：",
    "- 交付拓扑：",
    "- 分支映射：",
    "- 形态：",
    "- 文档：",
)

LEGACY_COPY_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("name: spec-flow", re.compile(r"^\s*name:\s*spec-flow\s*$")),
    ("流程步骤表", re.compile(r"^#{1,4}\s+流程(?:步骤)?表\b")),
    ("审核档位表", re.compile(r"审核档位表")),
    ("L0 铁律副本", re.compile(r"^##\s+L0-[1-8]\b")),
    ("D0-D7 决策门副本", re.compile(r"^##\s+D[0-7]\b")),
)

CJK_RE = re.compile(r"[\u4e00-\u9fff]")
MD_LINK_RE = re.compile(
    r"\[[^\]]*\]\((?:<([^>]+)>|([^)\s]+))(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?\s*\)"
)
FENCE_OPEN_RE = re.compile(r"^(`{3,}|~{3,})")
GITHUB_URL_RE = re.compile(
    r"^(?:https?://github\.com/|git@github\.com:|ssh://git@github\.com/)([^/]+/[^/]+?)(?:\.git)?/?$"
)

ARCHIVE_RE_ENTRY = re.compile(r"^- 入口：(.+?)（改规矩改真身；认领既有 issue 从交付段进）$")
ARCHIVE_RE_DELIVERY = re.compile(r"^- 交付拓扑：(.+)$")
ARCHIVE_RE_BRANCHES = re.compile(r"^- 分支映射：基线 (.+?) · 候选 (.+?) · 生产 (.+)$")
ARCHIVE_RE_DOCS = re.compile(r"^- 现状文档：(.+)$")
ARCHIVE_RE_ADR = re.compile(r"^- ADR 目录：(.+)$")
ARCHIVE_RE_TEST_REL = re.compile(r"^- 测试与发布：测试环境 (.+?) · 发布记录 (.+)$")
ARCHIVE_RE_DOC_CHECK = re.compile(r"^- 文档检查：(.+)$")


def _status_label_meta() -> dict[str, tuple[str, str]]:
    return {name: (color, desc) for name, color, desc in specflow_meta.STATUS_LABELS}


def _type_label_meta() -> dict[str, tuple[str, str]]:
    return {name: (color, desc) for name, color, desc in specflow_meta.TYPE_LABELS}


def _all_canonical_label_meta() -> dict[str, tuple[str, str]]:
    meta = _type_label_meta()
    meta.update(_status_label_meta())
    return meta


def _run_cmd(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=str(cwd), text=True, capture_output=True, check=False)


def _read_utf8(path: Path) -> str:
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def _write_utf8(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def _unfenced_lines(text: str) -> list[str]:
    out: list[str] = []
    fence: tuple[str, int] | None = None
    for line in text.splitlines():
        st = line.lstrip()
        if fence:
            f_char, f_len = fence
            if re.match(rf"^{re.escape(f_char)}{{{f_len},}}\s*$", st):
                fence = None
            continue
        m_open = FENCE_OPEN_RE.match(st)
        if m_open:
            token = m_open.group(1)
            fence = (token[0], len(token))
            continue
        out.append(line)
    return out


def _get_git_common_dir(path: Path) -> Path | None:
    proc = _run_cmd(["git", "-C", str(path), "rev-parse", "--git-common-dir"], path)
    if proc.returncode != 0:
        return None
    raw = proc.stdout.strip()
    if not raw:
        return None
    p = Path(raw)
    if not p.is_absolute():
        p = path / p
    return p.resolve()


def _check_git_repo(root: Path) -> tuple[bool, str | None, Path | None]:
    if not root.exists() or not root.is_dir():
        return False, f"目标目录不存在或不是目录：{root}", None
    proc = _run_cmd(["git", "-C", str(root), "rev-parse", "--is-inside-work-tree"], root)
    if proc.returncode != 0 or proc.stdout.strip() != "true":
        return False, f"目标目录不是 Git 工作区：{root}", None
    common = _get_git_common_dir(root)
    if common is None:
        return False, f"无法解析 Git common-dir：{root}", None
    return True, None, common


def _parse_github_repo(remote_url: str) -> str | None:
    m = GITHUB_URL_RE.match(remote_url.strip())
    return m.group(1) if m else None


def _infer_git_facts(root: Path) -> dict[str, Any]:
    """只读探测分支、tag 与 GitHub 远端并推断推荐拓扑。"""
    branches_raw = _run_cmd(
        ["git", "-C", str(root), "for-each-ref", "--format=%(refname:short)", "refs/heads", "refs/remotes/origin"],
        root,
    )
    short_branches: set[str] = set()
    if branches_raw.returncode == 0:
        for line in branches_raw.stdout.splitlines():
            name = line.strip()
            if not name or name == "origin/HEAD":
                continue
            if name.startswith("origin/"):
                short_branches.add(name[len("origin/"):])
            else:
                short_branches.add(name)

    tags_proc = _run_cmd(["git", "-C", str(root), "tag", "-l"], root)
    tags = [t.strip() for t in tags_proc.stdout.splitlines() if t.strip()] if tags_proc.returncode == 0 else []

    head_proc = _run_cmd(["git", "-C", str(root), "symbolic-ref", "--short", "refs/remotes/origin/HEAD"], root)
    default_branch: str | None = None
    if head_proc.returncode == 0 and head_proc.stdout.strip():
        ref = head_proc.stdout.strip()
        default_branch = ref[len("origin/"):] if ref.startswith("origin/") else ref
    if not default_branch:
        cur = _run_cmd(["git", "-C", str(root), "branch", "--show-current"], root)
        cur_name = cur.stdout.strip() if cur.returncode == 0 else ""
        if "main" in short_branches:
            default_branch = "main"
        elif "master" in short_branches:
            default_branch = "master"
        elif cur_name:
            default_branch = cur_name
        else:
            default_branch = "main"

    remote_proc = _run_cmd(["git", "-C", str(root), "remote", "get-url", "origin"], root)
    remote_url = remote_proc.stdout.strip() if remote_proc.returncode == 0 else ""
    github_repo = _parse_github_repo(remote_url) if remote_url else None

    has_integ = bool({"integration", "develop", "dev"} & short_branches)
    has_prod = bool({"production", "prod"} & short_branches)
    has_cand = any(
        b in {"candidate", "release", "rc", "pre", "uat"}
        or b.startswith(("candidate-", "candidate/", "rc-", "rc/", "release-", "release/"))
        for b in short_branches
    )

    if "staging" in short_branches:
        inferred = "staging"
    elif (has_integ and has_cand) or (has_prod and has_cand) or (has_integ and has_prod):
        inferred = "three-tier"
    elif tags:
        inferred = "mainline"
    else:
        inferred = "none"

    return {
        "branches": sorted(short_branches),
        "tags": tags,
        "default_branch": default_branch,
        "remote_url": remote_url or None,
        "github_repo": github_repo,
        "inferred_delivery": inferred,
    }


def _check_symlink_target(path: Path, root: Path) -> tuple[bool, Path | None, str | None]:
    """校验路径及父链路是否指向仓外软链或存在软链循环。返回 (ok, resolved_target, error_msg)。"""
    try:
        root_res = root.resolve()
        resolved = path.resolve()
        if os.path.lexists(path):
            try:
                os.stat(path)
            except FileNotFoundError:
                pass
    except (OSError, RuntimeError) as exc:
        return False, None, f"安全闸拦截：{path} 软链解析失败或存在循环软链（{exc}）"

    try:
        resolved.relative_to(root_res)
    except ValueError:
        try:
            rel_disp: Path | str = path.relative_to(root_res)
        except ValueError:
            rel_disp = path
        return False, None, f"安全闸拦截：{rel_disp} 指向仓库外路径（{resolved}）"
    return True, resolved, None


@dataclass
class SectionBlock:
    kind: str  # "preamble" | "h2" | "post"
    heading: str
    lines: list[str]


def _scan_html_comments(line: str, in_comment: bool) -> tuple[str, bool]:
    """剥离单行内 HTML 注释并跟踪跨行注释状态；非注释态下忽略成对反引号行内代码中的 `<!--`。"""
    out: list[str] = []
    pos = 0
    n = len(line)
    while pos < n:
        if in_comment:
            end = line.find("-->", pos)
            if end == -1:
                return "".join(out), True
            in_comment = False
            pos = end + 3
            continue

        ch = line[pos]
        if ch == "`":
            k = 0
            while pos + k < n and line[pos + k] == "`":
                k += 1
            j = pos + k
            close_end = -1
            while j < n:
                if line[j] == "`":
                    m = 0
                    while j + m < n and line[j + m] == "`":
                        m += 1
                    if m == k:
                        close_end = j + m
                        break
                    j += m
                else:
                    j += 1
            if close_end != -1:
                out.append(line[pos:close_end])
                pos = close_end
            else:
                out.append(line[pos : pos + k])
                pos += k
            continue

        if line.startswith("<!--", pos):
            in_comment = True
            pos += 4
            continue

        out.append(ch)
        pos += 1
    return "".join(out), in_comment


def _advance_html_comment(line: str, in_comment: bool) -> bool:
    return _scan_html_comments(line, in_comment)[1]


def _unfenced_non_comment_lines(text: str) -> list[str]:
    """提取非围栏且剥离跨行/行内 HTML 注释后的可见行。"""
    out: list[str] = []
    fence: tuple[str, int] | None = None
    in_html_comment = False
    for line in text.splitlines():
        if in_html_comment:
            visible, in_html_comment = _scan_html_comments(line, True)
            if visible.strip():
                out.append(visible)
            continue
        st = line.lstrip()
        if fence:
            f_char, f_len = fence
            if re.match(rf"^{re.escape(f_char)}{{{f_len},}}\s*$", st):
                fence = None
            continue
        m_open = FENCE_OPEN_RE.match(st)
        if m_open:
            token = m_open.group(1)
            fence = (token[0], len(token))
            continue
        visible, in_html_comment = _scan_html_comments(line, False)
        out.append(visible)
    return out


def _parse_document_sections(text: str) -> list[SectionBlock]:
    """按非围栏、非跨行 HTML 注释的 ## / # 拆分文档，保留原文结构。"""
    blocks: list[SectionBlock] = []
    cur_kind = "preamble"
    cur_heading = ""
    cur_lines: list[str] = []
    fence: tuple[str, int] | None = None
    in_html_comment = False
    seen_h2 = False

    for line in text.splitlines():
        if in_html_comment:
            cur_lines.append(line)
            in_html_comment = _advance_html_comment(line, True)
            continue

        st = line.lstrip()
        if fence:
            cur_lines.append(line)
            f_char, f_len = fence
            if re.match(rf"^{re.escape(f_char)}{{{f_len},}}\s*$", st):
                fence = None
            continue
        m_open = FENCE_OPEN_RE.match(st)
        if m_open:
            token = m_open.group(1)
            fence = (token[0], len(token))
            cur_lines.append(line)
            continue

        next_in_comment = _advance_html_comment(line, False)
        if line.startswith("## "):
            if cur_lines or cur_kind == "h2":
                blocks.append(SectionBlock(cur_kind, cur_heading, cur_lines))
            cur_kind = "h2"
            cur_heading = line.strip()
            cur_lines = [line]
            seen_h2 = True
        elif seen_h2 and line.startswith("# ") and not line.startswith("## "):
            if cur_lines:
                blocks.append(SectionBlock(cur_kind, cur_heading, cur_lines))
            cur_kind = "post"
            cur_heading = line.strip()
            cur_lines = [line]
        else:
            cur_lines.append(line)
        in_html_comment = next_in_comment

    if cur_lines or cur_kind == "h2":
        blocks.append(SectionBlock(cur_kind, cur_heading, cur_lines))
    return blocks


def _validate_archive_fields(fields: dict[str, str]) -> bool:
    if fields["delivery"] not in specflow_meta.DELIVERY_TOPOLOGIES:
        return False
    if not _is_safe_entry_token(fields["entry"]):
        return False
    if not all(_is_safe_branch_token(fields[k]) for k in ("base_branch", "candidate_branch", "prod_branch")):
        return False
    if not (_is_safe_loc_value(fields["docs"]) and _is_safe_loc_value(fields["adr_dir"]) and _is_safe_loc_value(fields["release_log"])):
        return False
    if not _is_safe_env_value(fields["test_env"]):
        return False
    if not _is_safe_cmd_value(fields["doc_check"]):
        return False
    return True


def _parse_archive_fields(lines: list[str]) -> dict[str, str] | None:
    if _has_html_comment("\n".join(lines)):
        return None
    non_empty = [ln for ln in lines if ln.strip()]
    if len(non_empty) != 9:
        return None
    if non_empty[0].strip() != ARCHIVE_TITLE or non_empty[1].strip() != ARCHIVE_LEAD:
        return None
    m_entry = ARCHIVE_RE_ENTRY.match(non_empty[2].strip())
    m_deliv = ARCHIVE_RE_DELIVERY.match(non_empty[3].strip())
    m_br = ARCHIVE_RE_BRANCHES.match(non_empty[4].strip())
    m_docs = ARCHIVE_RE_DOCS.match(non_empty[5].strip())
    m_adr = ARCHIVE_RE_ADR.match(non_empty[6].strip())
    m_tr = ARCHIVE_RE_TEST_REL.match(non_empty[7].strip())
    m_dc = ARCHIVE_RE_DOC_CHECK.match(non_empty[8].strip())
    if not all((m_entry, m_deliv, m_br, m_docs, m_adr, m_tr, m_dc)):
        return None
    assert m_entry and m_deliv and m_br and m_docs and m_adr and m_tr and m_dc
    fields = {
        "entry": m_entry.group(1).strip(),
        "delivery": m_deliv.group(1).strip(),
        "base_branch": m_br.group(1).strip(),
        "candidate_branch": m_br.group(2).strip(),
        "prod_branch": m_br.group(3).strip(),
        "docs": m_docs.group(1).strip(),
        "adr_dir": m_adr.group(1).strip(),
        "test_env": m_tr.group(1).strip(),
        "release_log": m_tr.group(2).strip(),
        "doc_check": m_dc.group(1).strip(),
    }
    if not _validate_archive_fields(fields):
        return None
    return fields


def _has_structural_extras(body_lines: list[str]) -> bool:
    for ln in body_lines:
        st = ln.strip()
        if not st:
            continue
        if st.startswith((">", "### ", "#### ", "```", "~~~", "|")):
            return True
        if re.match(r"^\d+\.\s", st):
            return True
    return False


_OPTIN_RULE_KEYWORDS = ("禁止", "必须", "严禁", "不得", "自定义", "例外", "审批", "通知", "冻结", "跳过", "抄送")

_SAFE_ANCHOR_RE = r"#(?:[A-Za-z0-9_.-]+|[一二三四五六七八九十]+(?:[、.．-][A-Za-z0-9_.-]+)?|[0-9]+(?:\.[0-9]+)*)"
_SAFE_ANCHOR_OPT_RE = rf"(?:{_SAFE_ANCHOR_RE})?"

_CANONICAL_POINTER_HEADING_RE = re.compile(
    r"^## 流程规矩(?:：\s*(?:来自\s*)?`?spec-flow`?|（`?spec-flow`?）)?$"
)
_CANONICAL_POINTER_LEAD_RE = re.compile(
    r"^(?:(?:(?:复杂任务按|本项目按)\s*`?spec-flow`?\s*执行|本项目全量遵循\s*`?spec-flow`?\s*规范)[；;]\s*)?"
    r"(?:"
    r"(?:唯一真相源在中央(?:真身)?[，,]\s*)?(?:\*\*)?(?:本文件)?不复述正文[、,，]\s*不放副本[、,，]\s*不做同步机制(?:\*\*)?[。.]?"
    r"|唯一真相源在中央(?:真身)?[。.]?"
    r")$"
)

_OPTIN_TARGET_CORE_RE = (
    r"(?:(?:https?://[A-Za-z0-9_./?&=%~:-]+/)?(?:\.\./)*"
    r"(?:references/[A-Za-z0-9_./-]+"
    r"|(?:15-records|release-discipline|30-playbooks/[A-Za-z0-9_.-]+|25-standards/[A-Za-z0-9_.-]+)\.md))"
)
_OPTIN_TARGET_BACKTICK_RE = rf"`(?:https?://[A-Za-z0-9_./?&=%~:-]+/)?(?:\.\./)*(?:references/[A-Za-z0-9_./-]+|(?:15-records|release-discipline|30-playbooks/[A-Za-z0-9_.-]+|25-standards/[A-Za-z0-9_.-]+)\.md){_SAFE_ANCHOR_OPT_RE}`"
_OPTIN_TARGET_PLAIN_RE = rf"{_OPTIN_TARGET_CORE_RE}{_SAFE_ANCHOR_OPT_RE}"
_OPTIN_TARGET_LINK_RE = rf"\[(?:[A-Za-z0-9_./~*-]+|唯一正文|正文|规范)\]\({_OPTIN_TARGET_CORE_RE}{_SAFE_ANCHOR_OPT_RE}\)"

_CANONICAL_OPTIN_LEAD_RE = re.compile(
    rf"^(?:(?:本仓|本项目)已(?:采用|启用)\s*"
    rf"(?:`?(?:adr|doc-lifecycle|issue-status|issue-type|release)`?"
    rf"|决策记录(?:（ADR）)?|文档生命周期(?:备忘录)?|issue\s*状态(?:标签)?|issue\s*类型(?:标签)?|发布纪律)"
    rf"(?:（\s*\d{{4}}-\d{{2}}-\d{{2}}(?:\s*拍板)?\s*）)?[，,]\s*)?"
    rf"唯一正文见(?:中央)?\s*(?:{_OPTIN_TARGET_BACKTICK_RE}|{_OPTIN_TARGET_PLAIN_RE}|{_OPTIN_TARGET_LINK_RE})"
    rf"(?:\s*§[一二三四五六七八九十0-9]+(?:\.[0-9]+)?)?"
    rf"(?:\s*（(?:本文件)?不复述(?:正文)?[、,，]\s*(?:不建第二真相源|不放副本(?:[、,，]\s*不做同步机制)?)）)?"
    rf"[。.]?$",
    re.IGNORECASE,
)

_POINTER_FIXED_BULLET_RE = re.compile(
    r"^- 入口与已采选修不随中央自改[；;]\s*补齐须明示更新接入[。.]?$"
)
_POINTER_ENTRY_BULLET_RE = re.compile(
    r"^- 入口：(?P<entry>(?:`?\[[^\[\]\n]+\]\([^()\s\n]+\)`?|[^；;，,（()）\n]+?))"
    r"(?:[；;]\s*(?:认领既有 issue 从交付段进|改规矩改真身)){0,2}[。.]?$"
)

_PLAIN_MD_LINK_RE = re.compile(r"\[([^\[\]\n]+)\]\(([^()\s\n]+)\)")
_PROTO_URL_STRIP_RE = re.compile(
    rf"(?:https?|ssh)://[A-Za-z0-9_./?&=%~:-]+{_SAFE_ANCHOR_OPT_RE}|git@[A-Za-z0-9_.-]+:[A-Za-z0-9_./-]+"
)
_SAFE_LOCAL_ENTRY_RE = re.compile(rf"^[A-Za-z0-9_./~-]+{_SAFE_ANCHOR_OPT_RE}$")
_SAFE_URL_ENTRY_RE = re.compile(
    rf"^(?:(?:https?|ssh)://[A-Za-z0-9_./?&=%~:-]+{_SAFE_ANCHOR_OPT_RE}|git@[A-Za-z0-9_.-]+:[A-Za-z0-9_./-]+)$"
)
_SAFE_BRANCH_TOKEN_RE = re.compile(r"^[A-Za-z0-9._/-]+$")
_SAFE_STRICT_PATH_RE = re.compile(
    rf"^(?=[A-Za-z0-9_./~*-]*[A-Za-z0-9_*~])"
    rf"(?:[A-Za-z0-9_.*~-]+/[A-Za-z0-9_./~*-]*|[A-Za-z0-9_./~-]*[*~][A-Za-z0-9_./~*-]*|[A-Za-z0-9_.-]*[A-Za-z0-9_-]\.[A-Za-z0-9_*-]+)"
    rf"{_SAFE_ANCHOR_OPT_RE}$"
)
_SAFE_ENV_TOKEN_RE = re.compile(r"^[A-Za-z0-9_.-]{1,32}$")
_SAFE_CMD_SCRIPT_RE = re.compile(r"^[A-Za-z0-9_./-]+$")
_CMD_ENV_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=[^\s]*$")
_SAFE_CMD_EXECUTABLES: frozenset[str] = frozenset(
    {
        "bash", "sh", "zsh", "python", "python3", "py", "pytest", "unittest",
        "uv", "poetry", "pdm", "pipenv", "ruff", "mypy", "flake8", "black", "isort",
        "npm", "npx", "pnpm", "yarn", "bun", "node", "deno", "make", "just",
        "cargo", "go", "mvn", "gradle", "bundle", "rake", "ruby", "php",
        "composer", "dotnet", "eslint", "prettier", "tsc",
        "markdownlint", "markdownlint-cli2", "lychee", "htmltest", "tox", "nox",
    }
)
_SAFE_MD_LABEL_RE = re.compile(r"^[A-Za-z0-9_./~*-]+$")
_NEUTRAL_MD_LABELS: frozenset[str] = frozenset(
    {
        "入口",
        "中央入口",
        "唯一正文",
        "正文",
        "文档",
        "发布记录",
        "现状文档",
        "目录",
        "ADR 目录",
        "文档生命周期",
        "决策记录",
        "发布纪律",
        "规范",
    }
)
_LABEL_COUNT_PHRASE_RE = re.compile(
    r"^\d+\s*个?(?:阶段|状态|卡点|类型)(?:/(?:阶段|状态|卡点|类型))*标(?:签)?$"
)
_NEUTRAL_LOC_LITERALS: frozenset[str] = frozenset(
    {
        "无",
        "现有记录",
        "GitHub",
        "Releases",
        "Release",
        "GitHub Releases",
        "Labels",
        "标签",
        "单主线",
        "三层",
        "三层发布",
        "无发布",
        "staging",
        "mainline",
        "three-tier",
        "none",
    }
)
_NEUTRAL_ENV_LITERALS: frozenset[str] = frozenset(
    {"无", "测试", "测试环境", "预发", "预发环境", "本地", "开发环境", "正式环境", "生产环境", "线上环境"}
)
_TOPOLOGY_OPTIN_LITERALS: frozenset[str] = frozenset(
    {"none", "mainline", "three-tier", "staging", "无发布", "单主线", "三层", "三层发布", "无"}
)
_CANONICAL_OPTIN_BULLET_KEYS: frozenset[str] = frozenset(
    {
        "差异",
        "动作差异",
        "验收",
        "动作与差异",
        "动作",
        "入口",
        "落点",
        "目录",
        "ADR 目录",
        "现状文档",
        "文档",
        "唯一正文",
        "发布记录",
        "测试环境",
        "测试与发布",
        "文档检查",
        "形态",
        "交付拓扑",
        "分支映射",
    }
)
_OPTIN_HEADING_BROAD_RE = re.compile(
    r"^##\s*(?:已采用|已启用)：\s*(?:决策记录|文档生命周期|issue\s*状态|issue\s*类型|发布纪律|(?:adr|doc-lifecycle|issue-status|issue-type|release)\b)",
    re.IGNORECASE,
)


def _normalize_heading_text(heading: str) -> str:
    s = heading.replace(":", "：").replace("(", "（").replace(")", "）")
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\s*：\s*", "：", s)
    s = re.sub(r"\s+（", "（", s)
    return s


def _strip_outer_backticks(token: str) -> str:
    s = token.strip()
    if len(s) >= 2 and s.startswith("`") and s.endswith("`") and "`" not in s[1:-1]:
        return s[1:-1].strip()
    return s


def _has_html_comment(text: str) -> bool:
    return "<!--" in text or "-->" in text


def _is_safe_md_target(target: str) -> bool:
    t = target.strip()
    if not t or _has_html_comment(t):
        return False
    if any(ch in t for ch in (" ", "\t", "\"", "'", "(", ")", "（", "）")):
        return False
    return bool(_SAFE_STRICT_PATH_RE.fullmatch(t) or _SAFE_URL_ENTRY_RE.fullmatch(t))


def _is_safe_md_link(label: str, target: str) -> bool:
    lbl = label.strip()
    tgt = target.strip()
    if not lbl or _has_html_comment(lbl):
        return False
    if not (_SAFE_MD_LABEL_RE.fullmatch(lbl) or lbl in _NEUTRAL_MD_LABELS):
        return False
    return _is_safe_md_target(tgt)


def _check_and_strip_md_links(val: str) -> tuple[bool, str]:
    """校验值内全部 Markdown 链接（白名单 label + 安全 target）并将其剥离。"""
    if _has_html_comment(val):
        return False, ""

    def _repl(match: re.Match[str]) -> str:
        label, target = match.group(1), match.group(2)
        if not _is_safe_md_link(label, target):
            raise ValueError("unsafe md link")
        return " " + target.strip() + " "

    try:
        replaced = _PLAIN_MD_LINK_RE.sub(_repl, val)
    except ValueError:
        return False, ""

    rem = _PROTO_URL_STRIP_RE.sub(" ", replaced)
    if any(ch in rem for ch in ("(", ")", "（", "）", ":", "：", "。", "[", "]")):
        return False, ""
    if any(kw in rem for kw in _OPTIN_RULE_KEYWORDS):
        return False, ""
    return True, replaced


def _is_safe_entry_token(val: str) -> bool:
    raw = val.strip()
    if not raw or _has_html_comment(raw):
        return False
    if any(ch in raw for ch in (",", "，")):
        return False
    s = _strip_outer_backticks(raw)
    m_link = _PLAIN_MD_LINK_RE.fullmatch(s)
    if m_link:
        return _is_safe_md_link(m_link.group(1), m_link.group(2))
    if any(ch in s for ch in ("(", ")", "（", "）", " ", "\t", "。", "[", "]")):
        return False
    if any(kw in s for kw in _OPTIN_RULE_KEYWORDS):
        return False
    return bool(_SAFE_URL_ENTRY_RE.fullmatch(s) or _SAFE_LOCAL_ENTRY_RE.fullmatch(s))


def _is_safe_branch_token(val: str) -> bool:
    s = _strip_outer_backticks(val.strip())
    return s == "无" or bool(_SAFE_BRANCH_TOKEN_RE.fullmatch(s))


def _is_safe_loc_value(val: str) -> bool:
    raw = val.strip()
    if not raw:
        return False
    ok, stripped = _check_and_strip_md_links(raw)
    if not ok:
        return False
    phrases = [p.strip() for p in re.split(r"[、,，·]+|\s+/\s+|->|→", stripped) if p.strip()]
    if not phrases:
        return False
    for ph in phrases:
        if ph in _NEUTRAL_LOC_LITERALS or _LABEL_COUNT_PHRASE_RE.fullmatch(ph):
            continue
        subs = ph.split()
        if len(subs) > 1:
            for sub in subs:
                tok = _strip_outer_backticks(sub)
                if not tok:
                    continue
                if _SAFE_STRICT_PATH_RE.fullmatch(tok) or _SAFE_URL_ENTRY_RE.fullmatch(tok):
                    continue
                return False
        else:
            tok = _strip_outer_backticks(ph)
            if (
                tok in _NEUTRAL_LOC_LITERALS
                or _LABEL_COUNT_PHRASE_RE.fullmatch(tok)
                or _SAFE_STRICT_PATH_RE.fullmatch(tok)
                or _SAFE_URL_ENTRY_RE.fullmatch(tok)
            ):
                continue
            return False
    return True


def _is_safe_env_value(val: str) -> bool:
    raw = val.strip()
    if not raw or len(raw) > 64:
        return False
    ok, stripped = _check_and_strip_md_links(raw)
    if not ok:
        return False
    parts = [p.strip() for p in re.split(r"[/、,，·]+", stripped) if p.strip()]
    if not parts:
        return False
    for part in parts:
        tok = _strip_outer_backticks(part)
        if tok in _NEUTRAL_ENV_LITERALS or _SAFE_ENV_TOKEN_RE.fullmatch(tok):
            continue
        return False
    return True


def _split_and_outside_quotes(cmd: str) -> list[str] | None:
    """按引号外 && 拆分命令，禁止孤立 & 与空子命令。"""
    subs: list[str] = []
    start = 0
    quote: str | None = None
    i = 0
    n = len(cmd)
    while i < n:
        ch = cmd[i]
        if quote is not None:
            if quote == "'" and ch == "'":
                quote = None
            elif quote == '"':
                if ch == "\\" and i + 1 < n and cmd[i + 1] in ('"', "\\", "$", "`"):
                    i += 2
                    continue
                if ch == '"':
                    quote = None
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch
            i += 1
            continue
        if ch == "\\" and i + 1 < n:
            i += 2
            continue
        if ch == "&":
            if i + 1 < n and cmd[i + 1] == "&":
                sub = cmd[start:i].strip()
                if not sub:
                    return None
                subs.append(sub)
                i += 2
                start = i
                continue
            return None
        i += 1
    if quote is not None:
        return None
    tail = cmd[start:].strip()
    if not tail:
        return None
    subs.append(tail)
    return subs


def _parse_safe_subcmd(sub: str) -> list[str] | None:
    """POSIX 引号感知拆解子命令，强制括号仅允许紧跟 -c/-e/--eval 的带引号参数内。"""
    tokens: list[str] = []
    cur: list[str] = []
    in_tok = False
    tok_quoted = False
    tok_has_parens = False
    quote: str | None = None
    i = 0
    n = len(sub)

    while i < n:
        ch = sub[i]
        if quote is not None:
            if quote == "'":
                if ch == "'":
                    quote = None
                else:
                    if ch in ("(", ")"):
                        tok_has_parens = True
                    cur.append(ch)
            else:
                if ch == "\\" and i + 1 < n and sub[i + 1] in ('"', "\\", "$", "`"):
                    cur.append(sub[i + 1])
                    i += 2
                    continue
                if ch == '"':
                    quote = None
                else:
                    if ch in ("(", ")"):
                        tok_has_parens = True
                    cur.append(ch)
            i += 1
            continue

        if ch in ("(", ")"):
            return None
        if ch.isspace():
            if in_tok:
                if tok_has_parens and not (tok_quoted and tokens and tokens[-1] in ("-c", "-e", "--eval")):
                    return None
                tokens.append("".join(cur))
                cur = []
                in_tok = False
                tok_quoted = False
                tok_has_parens = False
            i += 1
            continue
        in_tok = True
        if ch in ("'", '"'):
            quote = ch
            tok_quoted = True
            i += 1
            continue
        if ch == "\\" and i + 1 < n:
            nxt = sub[i + 1]
            if nxt in ("(", ")"):
                return None
            cur.append(nxt)
            i += 2
            continue
        cur.append(ch)
        i += 1

    if quote is not None:
        return None
    if in_tok:
        if tok_has_parens and not (tok_quoted and tokens and tokens[-1] in ("-c", "-e", "--eval")):
            return None
        tokens.append("".join(cur))
    return tokens if tokens else None


def _is_safe_cmd_value(val: str) -> bool:
    raw = val.strip()
    if not raw or _has_html_comment(raw):
        return False
    s = _strip_outer_backticks(raw)
    if s == "无":
        return True
    if not s or len(s) > 120 or CJK_RE.search(s):
        return False
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in s):
        return False
    if any(ch in s for ch in ("；", ";", "：", "。", "<", ">", "（", "）", "[", "]", "|", "`", "$")):
        return False
    if ": " in s or s.endswith(":"):
        return False
    subs = _split_and_outside_quotes(s)
    if not subs:
        return False
    for sub in subs:
        tokens = _parse_safe_subcmd(sub)
        if not tokens:
            return False
        try:
            if shlex.split(sub) != tokens:
                return False
        except ValueError:
            return False
        idx = 0
        while idx < len(tokens) and _CMD_ENV_ASSIGN_RE.fullmatch(tokens[idx]):
            idx += 1
        if idx < len(tokens) and tokens[idx] == "env":
            idx += 1
            while idx < len(tokens) and _CMD_ENV_ASSIGN_RE.fullmatch(tokens[idx]):
                idx += 1
        if idx >= len(tokens):
            return False
        cmd0 = tokens[idx]
        if cmd0 in _SAFE_CMD_EXECUTABLES:
            continue
        if ("/" in cmd0 or cmd0.endswith((".sh", ".py"))) and _SAFE_CMD_SCRIPT_RE.fullmatch(cmd0):
            continue
        return False
    return True


def _is_canonical_pointer_lead(ln: str) -> bool:
    s = ln.strip()
    if not s or _has_html_comment(s):
        return False
    if s.startswith("**") and s.endswith("**") and len(s) >= 4:
        inner = s[2:-2]
        if "**" not in inner:
            s = inner.strip()
    if any(kw in s for kw in _OPTIN_RULE_KEYWORDS):
        return False
    return bool(_CANONICAL_POINTER_LEAD_RE.fullmatch(s))


def _is_canonical_optin_lead(ln: str) -> bool:
    s = ln.strip()
    if not s or _has_html_comment(s):
        return False
    if any(kw in s for kw in _OPTIN_RULE_KEYWORDS):
        return False
    return bool(_CANONICAL_OPTIN_LEAD_RE.fullmatch(s))


def _is_safe_optin_bullet(ln: str) -> bool:
    if not ln.startswith("- ") or _has_html_comment(ln):
        return False
    if ln.startswith("- 入口与已采选修"):
        return bool(_POINTER_FIXED_BULLET_RE.fullmatch(ln))
    body = ln[2:].strip().rstrip("。.")
    segments = [seg.strip() for seg in re.split(r"[；;]", body) if seg.strip()]
    if not segments:
        return False
    for seg in segments:
        if "：" in seg:
            key, val = seg.split("：", 1)
        elif ":" in seg:
            key, val = seg.split(":", 1)
        else:
            return False
        key = key.strip()
        val = val.strip()
        if key not in _CANONICAL_OPTIN_BULLET_KEYS:
            return False
        if key in ("差异", "动作差异", "验收", "动作与差异"):
            if val.rstrip("。.") != "无":
                return False
        elif key == "动作":
            if val.rstrip("。.") not in ("无", "默认"):
                return False
        elif key == "入口":
            if not _is_safe_entry_token(val):
                return False
        elif key in ("落点", "目录", "ADR 目录", "现状文档", "文档", "唯一正文", "发布记录"):
            if not _is_safe_loc_value(val):
                return False
        elif key == "测试环境":
            if not _is_safe_env_value(val):
                return False
        elif key == "测试与发布":
            m_tr = re.fullmatch(r"测试环境\s+(.+?)\s*·\s*发布记录\s+(.+)", val)
            if not m_tr or not (_is_safe_env_value(m_tr.group(1)) and _is_safe_loc_value(m_tr.group(2))):
                return False
        elif key == "文档检查":
            if not _is_safe_cmd_value(val):
                return False
        elif key in ("形态", "交付拓扑"):
            if _strip_outer_backticks(val) not in _TOPOLOGY_OPTIN_LITERALS:
                return False
        elif key == "分支映射":
            m_br = re.fullmatch(r"基线\s+(.+?)\s*·\s*候选\s+(.+?)\s*·\s*生产\s+(.+)", val)
            if not m_br or not all(_is_safe_branch_token(g) for g in m_br.groups()):
                return False
        else:
            return False
    return True


def _is_safe_pointer_bullet(ln: str) -> bool:
    if not ln.startswith("- ") or _has_html_comment(ln):
        return False
    if _POINTER_FIXED_BULLET_RE.fullmatch(ln):
        return True
    m_entry = ARCHIVE_RE_ENTRY.fullmatch(ln)
    if m_entry:
        return _is_safe_entry_token(m_entry.group(1).strip())
    m_deliv = ARCHIVE_RE_DELIVERY.fullmatch(ln)
    if m_deliv:
        return m_deliv.group(1).strip() in specflow_meta.DELIVERY_TOPOLOGIES
    m_br = ARCHIVE_RE_BRANCHES.fullmatch(ln)
    if m_br:
        return all(_is_safe_branch_token(g.strip()) for g in m_br.groups())
    m_docs = ARCHIVE_RE_DOCS.fullmatch(ln)
    if m_docs:
        return _is_safe_loc_value(m_docs.group(1).strip())
    m_adr = ARCHIVE_RE_ADR.fullmatch(ln)
    if m_adr:
        return _is_safe_loc_value(m_adr.group(1).strip())
    m_tr = ARCHIVE_RE_TEST_REL.fullmatch(ln)
    if m_tr:
        return _is_safe_env_value(m_tr.group(1).strip()) and _is_safe_loc_value(m_tr.group(2).strip())
    m_dc = ARCHIVE_RE_DOC_CHECK.fullmatch(ln)
    if m_dc:
        return _is_safe_cmd_value(m_dc.group(1).strip())
    m_old_ent = _POINTER_ENTRY_BULLET_RE.fullmatch(ln)
    if m_old_ent:
        return _is_safe_entry_token(m_old_ent.group("entry").strip())
    return _is_safe_optin_bullet(ln)


def _is_standard_legacy_pointer(heading: str, body_lines: list[str]) -> bool:
    text = "\n".join(body_lines)
    if _has_html_comment(heading) or _has_html_comment(text):
        return False
    if not _CANONICAL_POINTER_HEADING_RE.fullmatch(_normalize_heading_text(heading)):
        return False
    if "spec-flow" not in heading.lower() and "spec-flow" not in text.lower():
        return False
    if _has_structural_extras(body_lines):
        return False
    non_empty = [ln.strip() for ln in body_lines if ln.strip()]
    if len(non_empty) > 8:
        return False
    for ln in non_empty:
        if ln.startswith("- "):
            if _is_safe_pointer_bullet(ln):
                continue
            return False
        if _is_canonical_pointer_lead(ln):
            continue
        return False
    return True


def _is_standard_legacy_optin(heading: str, body_lines: list[str]) -> bool:
    text = "\n".join(body_lines)
    if _has_html_comment(heading) or _has_html_comment(text):
        return False
    if _normalize_heading_text(heading) not in CANONICAL_OPTIN_HEADINGS:
        return False
    if _has_structural_extras(body_lines):
        return False
    non_empty = [ln.strip() for ln in body_lines if ln.strip()]
    if len(non_empty) > 6:
        return False
    for ln in non_empty:
        if ln.startswith("- "):
            if _is_safe_optin_bullet(ln):
                continue
            return False
        if _is_canonical_optin_lead(ln):
            continue
        return False
    return True


def _classify_h2_block(heading: str, body_lines: list[str]) -> tuple[bool, bool, bool]:
    norm_h = _normalize_heading_text(heading)
    body_text_lower = "\n".join(body_lines).lower()
    is_specflow_heading = (
        ("流程规矩" in norm_h and "spec-flow" in norm_h.lower())
        or (norm_h.startswith("## 流程规矩") and ("spec-flow" in norm_h.lower() or "spec-flow" in body_text_lower))
    )
    is_optin_heading = bool(_OPTIN_HEADING_BROAD_RE.match(norm_h))
    unfenced_body = "\n".join(_unfenced_lines("\n".join(body_lines)))
    mentions_legacy_pb = any(ref in unfenced_body for ref in LEGACY_PLAYBOOK_REFS)
    return is_specflow_heading, is_optin_heading, mentions_legacy_pb


_ATX_HEADING_RE = re.compile(r"^ {0,3}(#{1,6})\s+(.+?)\s*$")


def _extract_atx_heading_as_h2(line: str) -> str | None:
    m = _ATX_HEADING_RE.match(line)
    if not m:
        return None
    title = re.sub(r"\s+#+\s*$", "", m.group(2)).strip()
    if not title:
        return None
    return f"## {title}"


def _find_atx_rule_conflicts(lines: list[str], *, min_level: int = 1) -> list[tuple[str, bool, bool, bool]]:
    """扫描非围栏非注释行中的 ATX 标题，按 H2 口径核检是否命中 spec-flow 规矩/选修/旧路径。"""
    visible_lines = _unfenced_non_comment_lines("\n".join(lines))
    headings: list[tuple[int, str, str]] = []
    for idx, ln in enumerate(visible_lines):
        m = _ATX_HEADING_RE.match(ln)
        if not m or len(m.group(1)) < min_level:
            continue
        as_h2 = _extract_atx_heading_as_h2(ln)
        if as_h2:
            headings.append((idx, ln.strip(), as_h2))
    hits: list[tuple[str, bool, bool, bool]] = []
    for pos, (line_idx, raw_heading, as_h2) in enumerate(headings):
        next_idx = headings[pos + 1][0] if pos + 1 < len(headings) else len(visible_lines)
        ctx = visible_lines[line_idx + 1 : next_idx]
        is_sf, is_optin, mentions_pb = _classify_h2_block(as_h2, ctx)
        if is_sf or is_optin or mentions_pb:
            hits.append((raw_heading, is_sf, is_optin, mentions_pb))
    return hits


@dataclass
class SectionAnalysis:
    archive_fields: dict[str, str] | None = None
    foldable_indices: list[int] = field(default_factory=list)
    legacy_optins: list[str] = field(default_factory=list)
    custom_extensions: list[dict[str, Any]] = field(default_factory=list)
    legacy_copies: list[str] = field(default_factory=list)


def _analyze_agents_sections(text: str) -> SectionAnalysis:
    analysis = SectionAnalysis()
    blocks = _parse_document_sections(text)
    standard_archive_idx: int | None = None

    for idx, blk in enumerate(blocks):
        if blk.kind != "h2":
            for label, pat in LEGACY_COPY_PATTERNS:
                for ln in _unfenced_lines("\n".join(blk.lines)):
                    if pat.search(ln):
                        analysis.legacy_copies.append(f"{label}（命中：{ln.strip()[:80]}）")
                        break
            for raw_heading, is_sf, is_optin, mentions_pb in _find_atx_rule_conflicts(blk.lines):
                if is_optin or mentions_pb:
                    analysis.legacy_optins.append(raw_heading)
                if is_sf or is_optin or mentions_pb:
                    analysis.custom_extensions.append(
                        {
                            "heading": raw_heading,
                            "reason": "非标准 ## 级别标题包含 spec-flow 规矩/选修/旧路径引用，中止自动覆盖",
                            "excerpt": [ln for ln in blk.lines if ln.strip()][:6],
                        }
                    )
            continue

        body = blk.lines[1:]
        fields = _parse_archive_fields(blk.lines)
        if fields is not None and standard_archive_idx is None:
            analysis.archive_fields = fields
            standard_archive_idx = idx
            analysis.foldable_indices.append(idx)
            continue

        if fields is not None and standard_archive_idx is not None:
            if fields == analysis.archive_fields:
                analysis.foldable_indices.append(idx)
            else:
                analysis.custom_extensions.append(
                    {
                        "heading": blk.heading,
                        "reason": "重复出现且字段与首块存在差异的 9 行档案块，中止自动合并",
                        "excerpt": [ln for ln in body if ln.strip()][:6],
                    }
                )
            continue

        is_specflow_heading, is_optin_heading, mentions_legacy_pb = _classify_h2_block(blk.heading, body)

        if is_specflow_heading:
            if _is_standard_legacy_pointer(blk.heading, body):
                analysis.foldable_indices.append(idx)
            else:
                analysis.custom_extensions.append(
                    {
                        "heading": blk.heading,
                        "reason": "疑似包含项目自定义扩展正文，中止自动覆盖",
                        "excerpt": [ln for ln in body if ln.strip()][:6],
                    }
                )
            continue

        if is_optin_heading:
            analysis.legacy_optins.append(blk.heading)
            if _is_standard_legacy_optin(blk.heading, body):
                analysis.foldable_indices.append(idx)
            else:
                analysis.custom_extensions.append(
                    {
                        "heading": blk.heading,
                        "reason": "旧选修段落含疑似自定义扩展正文（或非「无」差异/验收），中止自动覆盖",
                        "excerpt": [ln for ln in body if ln.strip()][:6],
                    }
                )
            continue

        if mentions_legacy_pb:
            analysis.legacy_optins.append(blk.heading)
            analysis.custom_extensions.append(
                {
                    "heading": blk.heading,
                    "reason": "普通项目段落提及旧 playbook 路径，保留原节并中止自动覆盖，请人工确认迁移",
                    "excerpt": [ln for ln in body if ln.strip()][:6],
                }
            )
            continue

        for raw_heading, is_sf, is_optin, _ in _find_atx_rule_conflicts(body, min_level=3):
            if is_optin:
                analysis.legacy_optins.append(raw_heading)
            if is_sf or is_optin:
                analysis.custom_extensions.append(
                    {
                        "heading": raw_heading,
                        "reason": "子标题包含疑似 spec-flow 规矩/选修内容，保留原节并中止自动覆盖",
                        "excerpt": [ln for ln in body if ln.strip()][:6],
                    }
                )
                break

        for label, pat in LEGACY_COPY_PATTERNS:
            for ln in _unfenced_lines("\n".join(blk.lines)):
                if pat.search(ln):
                    analysis.legacy_copies.append(f"{blk.heading}: {label}")
                    break

    return analysis


def _detect_claude_conflicts(claude_text: str) -> list[str]:
    conflicts: list[str] = []
    for label, pat in LEGACY_COPY_PATTERNS:
        for ln in _unfenced_lines(claude_text):
            if pat.search(ln):
                conflicts.append(f"CLAUDE.md 含旧副本特征「{label}」")
                break
    for blk in _parse_document_sections(claude_text):
        if blk.kind != "h2":
            sub_hits = _find_atx_rule_conflicts(blk.lines)
            for raw_heading, is_sf, is_optin, mentions_pb in sub_hits:
                if is_sf or is_optin:
                    conflicts.append(f"CLAUDE.md 含独立规矩/选修段落「{raw_heading}」")
                elif mentions_pb:
                    conflicts.append(f"CLAUDE.md 含旧指针引用段落「{raw_heading}」")
            if not sub_hits:
                vis = "\n".join(_unfenced_non_comment_lines("\n".join(blk.lines)))
                if any(ref in vis for ref in LEGACY_PLAYBOOK_REFS):
                    conflicts.append(f"CLAUDE.md 含旧指针引用段落「{blk.heading or '(顶部导言)'}」")
            continue
        is_sf, is_optin, mentions_pb = _classify_h2_block(blk.heading, blk.lines[1:])
        if is_sf or is_optin:
            conflicts.append(f"CLAUDE.md 含独立规矩/选修段落「{blk.heading}」")
        elif mentions_pb:
            conflicts.append(f"CLAUDE.md 含旧指针引用段落「{blk.heading}」")
        else:
            for raw_heading, sub_sf, sub_optin, sub_pb in _find_atx_rule_conflicts(blk.lines[1:], min_level=3):
                if sub_sf or sub_optin:
                    conflicts.append(f"CLAUDE.md 含独立规矩/选修段落「{raw_heading}」")
                elif sub_pb:
                    conflicts.append(f"CLAUDE.md 含旧指针引用段落「{raw_heading}」")
    return conflicts


def _has_top_level_at_agents(claude_text: str) -> bool:
    for ln in _unfenced_lines(claude_text):
        if ln.rstrip() == "@AGENTS.md":
            return True
    return False


def _prepare_claude_with_at_agents(existing: str | None) -> str:
    if existing is None or not existing.strip():
        return "@AGENTS.md\n"
    if _has_top_level_at_agents(existing):
        return existing
    eol = "\r\n" if "\r\n" in existing else "\n"
    lines = existing.splitlines()
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    body = eol.join(lines)
    return f"@AGENTS.md{eol}{eol}{body}{eol}"


def _format_origin_branch(name: str) -> str:
    s = name.strip()
    if s.startswith("origin/"):
        return s
    return f"origin/{s}"


def _strip_origin_prefix(ref: str) -> str:
    s = ref.strip()
    return s[len("origin/"):] if s.startswith("origin/") else s


def _is_real_branch(ref: str | None) -> bool:
    return bool(ref) and _strip_origin_prefix(ref) not in ("", "无")


def _resolve_branch_mapping(
    delivery: str,
    git_facts: dict[str, Any],
    args: argparse.Namespace,
    existing_fields: dict[str, str] | None = None,
) -> tuple[str, str, str]:
    branches = set(git_facts["branches"])
    explicit_main = _strip_origin_prefix(args.main_branch) if args.main_branch else None
    default_main = explicit_main or git_facts["default_branch"] or "main"
    prev_deliv = existing_fields.get("delivery") if existing_fields else None
    prev_base = existing_fields.get("base_branch") if existing_fields else None
    prev_cand = existing_fields.get("candidate_branch") if existing_fields else None
    prev_prod = existing_fields.get("prod_branch") if existing_fields else None

    if delivery == "none":
        if explicit_main:
            base = _format_origin_branch(explicit_main)
        elif prev_deliv in ("none", "mainline") and _is_real_branch(prev_base):
            assert prev_base is not None
            base = prev_base
        elif _is_real_branch(prev_prod):
            assert prev_prod is not None
            base = _format_origin_branch(prev_prod)
        else:
            base = _format_origin_branch(default_main)
        return base, "无", "无"

    if delivery == "mainline":
        if explicit_main:
            base = _format_origin_branch(explicit_main)
            prod = explicit_main
        else:
            if prev_deliv in ("none", "mainline") and _is_real_branch(prev_base):
                assert prev_base is not None
                base = prev_base
            else:
                base = _format_origin_branch(default_main)
            if prev_deliv in ("mainline", "three-tier", "staging") and _is_real_branch(prev_prod):
                assert prev_prod is not None
                prod = _strip_origin_prefix(prev_prod)
            elif prev_deliv == "none" and _is_real_branch(prev_base):
                assert prev_base is not None
                prod = _strip_origin_prefix(prev_base)
            else:
                prod = "production" if "production" in branches else ("prod" if "prod" in branches else default_main)
        return base, "无", prod

    if delivery == "three-tier":
        integ = args.integration_branch
        if not integ:
            if prev_deliv == "three-tier" and _is_real_branch(prev_base):
                assert prev_base is not None
                integ_ref = prev_base
            else:
                for cand in ("integration", "develop", "dev"):
                    if cand in branches:
                        integ = cand
                        break
                integ_ref = _format_origin_branch(integ or "integration")
        else:
            integ_ref = _format_origin_branch(integ)

        cand_br = _strip_origin_prefix(args.candidate_branch) if args.candidate_branch else None
        if not cand_br:
            if prev_deliv == "three-tier" and _is_real_branch(prev_cand):
                assert prev_cand is not None
                cand_br = _strip_origin_prefix(prev_cand)
            else:
                for cand in ("candidate", "release", "rc", "pre", "uat"):
                    if cand in branches:
                        cand_br = cand
                        break
                if not cand_br:
                    for b in sorted(branches):
                        if b.startswith(("candidate-", "candidate/", "rc-", "rc/", "release-", "release/")):
                            cand_br = b
                            break
                cand_br = cand_br or "candidate"

        prod = explicit_main
        if not prod:
            if prev_deliv in ("mainline", "three-tier", "staging") and _is_real_branch(prev_prod):
                assert prev_prod is not None
                prod = _strip_origin_prefix(prev_prod)
            elif prev_deliv == "none" and _is_real_branch(prev_base):
                assert prev_base is not None
                prod = _strip_origin_prefix(prev_base)
            else:
                for cand in ("production", "prod", default_main):
                    if cand in branches:
                        prod = cand
                        break
                prod = prod or default_main
        return integ_ref, cand_br, prod

    if delivery == "staging":
        if args.staging_branch:
            stg_ref = _format_origin_branch(args.staging_branch)
        elif prev_deliv == "staging" and _is_real_branch(prev_base):
            assert prev_base is not None
            stg_ref = prev_base
        else:
            stg_ref = _format_origin_branch("staging")

        prod = explicit_main
        if not prod:
            if prev_deliv in ("mainline", "three-tier", "staging") and _is_real_branch(prev_prod):
                assert prev_prod is not None
                prod = _strip_origin_prefix(prev_prod)
            elif prev_deliv == "none" and _is_real_branch(prev_base):
                assert prev_base is not None
                prod = _strip_origin_prefix(prev_base)
            else:
                for cand in ("production", "prod", default_main):
                    if cand in branches:
                        prod = cand
                        break
                prod = prod or default_main
        return stg_ref, "无", prod

    raise ValueError(f"未知交付拓扑：{delivery}")


def _resolve_skill_entry(
    root: Path,
    central_root: Path,
    central_common: Path | None,
    same_repo: bool,
    explicit_entry: str | None,
    existing_fields: dict[str, str] | None,
) -> tuple[str, bool]:
    if explicit_entry:
        return explicit_entry.strip(), False
    if same_repo:
        return "SKILL.md", False
    if existing_fields and existing_fields.get("entry"):
        prev = existing_fields["entry"]
        if _check_local_path_valid(root, prev):
            return prev, False
    # 外部仓默认填入中央主仓 SKILL.md，并在 --check 提示确认
    if (
        central_common is not None
        and central_common.name == ".git"
        and (central_common.parent / "SKILL.md").is_file()
    ):
        return str((central_common.parent / "SKILL.md").resolve()), True
    return str((central_root / "SKILL.md").resolve()), True


def _resolve_single_default_docs(root: Path) -> str:
    if (root / "README.md").is_file():
        return "README.md"
    if (root / "docs/README.md").is_file():
        return "docs/README.md"
    return "无"


def _resolve_default_adr_dir(root: Path) -> str:
    if (root / "docs/decisions").is_dir():
        return "docs/decisions/"
    if (root / "docs/adr").is_dir():
        return "docs/adr/"
    return "docs/decisions/"


def _resolve_default_doc_check(root: Path) -> str:
    if (root / "scripts/check-docs.sh").is_file():
        return "bash scripts/check-docs.sh"
    return "无"


def _resolve_default_release_log(root: Path, delivery: str, git_facts: dict[str, Any]) -> str:
    if (root / "CHANGELOG.md").is_file():
        return "CHANGELOG.md"
    if delivery != "none" and git_facts.get("github_repo"):
        return "GitHub Releases"
    return "无"


def _render_archive_block(
    *,
    skill_entry: str,
    delivery: str,
    base_branch: str,
    candidate_branch: str,
    prod_branch: str,
    docs: str,
    adr_dir: str,
    test_env: str,
    release_log: str,
    doc_check: str,
) -> str:
    return "\n".join(
        [
            ARCHIVE_TITLE,
            ARCHIVE_LEAD,
            f"- 入口：{skill_entry}{ARCHIVE_ENTRY_SUFFIX}",
            f"- 交付拓扑：{delivery}",
            f"- 分支映射：基线 {base_branch} · 候选 {candidate_branch} · 生产 {prod_branch}",
            f"- 现状文档：{docs}",
            f"- ADR 目录：{adr_dir}",
            f"- 测试与发布：测试环境 {test_env} · 发布记录 {release_log}",
            f"- 文档检查：{doc_check}",
        ]
    )


def _fold_agents_markdown(existing: str | None, archive_block: str, foldable_indices: list[int]) -> str:
    """将已有 AGENTS.md 中的旧指针/旧 5 选修幂等折叠为单块 9 行档案，无多余空行且保证尾换行。"""
    block_clean = archive_block.strip("\n")
    if existing is None or not existing.strip():
        return block_clean + "\n"

    blocks = _parse_document_sections(existing)
    fold_set = set(foldable_indices)
    rendered_parts: list[str] = []
    inserted = False

    for idx, blk in enumerate(blocks):
        if idx in fold_set:
            if not inserted:
                rendered_parts.append(block_clean)
                inserted = True
            continue
        chunk = "\n".join(blk.lines).strip("\n")
        if chunk.strip():
            rendered_parts.append(chunk)

    if not inserted:
        rendered_parts.append(block_clean)

    return "\n\n".join(rendered_parts) + "\n"


def _render_adr_index_template() -> str:
    return (
        "# 架构决策记录（ADR）索引\n\n"
        "本目录存放本项目跨任务长期架构决策记录（ADR）；每条记录独立成文，"
        "取代时新建 ADR 互链，不修改已取代记录的原正文。\n\n"
        "## ADR 清单\n\n"
        "| 日期 | 文件 / ID | 状态 | 说明 |\n"
        "|---|---|---|---|\n"
        "| — | 暂无（命中跨任务长期影响时新增 `YYYY-MM-DD-<slug>.md`） | — | — |\n\n"
        "## 新增指引\n\n"
        "- **触发条件**：仅当用户明确拍板且命中跨任务长期影响时新增 ADR（影响其他 issue/spec/worktree、"
        "改变对外契约/边界/安全/部署、明确否决合理备选、或取代既有 ADR）；局部实现与普通重构不写 ADR。\n"
        "- **命名与字段**：文件命名为 `YYYY-MM-DD-<slug>.md`（ID 默认 `ADR-YYYYMMDD-<slug>`），"
        "包含背景、决定正文、备选方案与接受代价、重开条件及状态（`生效中` / `已被取代` / `已废止`）。\n"
    )


def _check_markdown_links(root: Path, rel_file: str, text: str) -> list[str]:
    errors: list[str] = []
    rel_dir = posixpath.dirname(rel_file)
    for m in MD_LINK_RE.finditer("\n".join(_unfenced_lines(text))):
        raw = m.group(1) or m.group(2)
        if not raw or raw.startswith(("http://", "https://", "mailto:", "#")):
            continue
        target_part = raw.split("#", 1)[0]
        if not target_part:
            continue
        if target_part.startswith("/"):
            if not Path(target_part).exists():
                errors.append(f"{rel_file} → {raw}（路径不存在）")
            continue
        joined = posixpath.normpath(posixpath.join(rel_dir, target_part) if rel_dir else target_part)
        if joined.startswith(".."):
            errors.append(f"{rel_file} → {raw}（越出仓库范围）")
            continue
        if not (root / joined).exists():
            errors.append(f"{rel_file} → {raw}（断链）")
    return errors


def _check_local_path_valid(root: Path, value: str) -> bool:
    if value.startswith(("http://", "https://")):
        return True
    p = Path(value).expanduser()
    if p.is_absolute():
        return p.exists()
    return (root / value).exists()


def _probe_github_labels(root: Path, github_repo: str | None) -> tuple[bool, list[dict[str, str]], str | None]:
    if not github_repo:
        return False, [], "未配置 GitHub 远端"
    if shutil.which("gh") is None:
        return False, [], "未检测到 gh 命令"
    proc = _run_cmd(
        ["gh", "label", "list", "--repo", github_repo, "--limit", "1000", "--json", "name,color,description"],
        root,
    )
    if proc.returncode != 0:
        detail = proc.stderr.strip() or proc.stdout.strip() or f"exit={proc.returncode}"
        return False, [], f"gh label list 不可用（{detail}）"
    try:
        data = json.loads(proc.stdout or "[]")
    except json.JSONDecodeError as exc:
        return False, [], f"gh label list 返回非 JSON（{exc}）"
    if not isinstance(data, list):
        return False, [], "gh label list 返回结构异常"
    cleaned: list[dict[str, str]] = []
    for item in data:
        if isinstance(item, dict) and isinstance(item.get("name"), str):
            cleaned.append(
                {
                    "name": item["name"],
                    "color": str(item.get("color") or "").lstrip("#").upper(),
                    "description": str(item.get("description") or ""),
                }
            )
    return True, cleaned, None


def _analyze_labels(existing_list: list[dict[str, str]], delivery: str) -> dict[str, Any]:
    by_name = {item["name"]: item for item in existing_list}
    by_lower = {item["name"].lower(): item for item in existing_list}

    type_meta = _type_label_meta()
    status_meta = _status_label_meta()
    active_status_names = specflow_meta.STATUS_LABELS_BY_TOPOLOGY[delivery]

    expected: list[tuple[str, str, str]] = list(specflow_meta.TYPE_LABELS) + [
        (name, status_meta[name][0], status_meta[name][1]) for name in active_status_names
    ]

    pending_migrations: list[dict[str, Any]] = []
    blocked_targets_lower: set[str] = set()
    for src, dst in specflow_meta.LABEL_MIGRATION_MAP.items():
        src_item = by_name.get(src) or by_lower.get(src.lower())
        if src_item is not None:
            actual_src = src_item["name"]
            dst_item = by_name.get(dst) or by_lower.get(dst.lower())
            target_exists = dst_item is not None
            actual_dst = dst_item["name"] if dst_item is not None else dst
            pending_migrations.append(
                {
                    "from": actual_src,
                    "to": actual_dst,
                    "strategy": "merge_issues" if target_exists else "rename",
                    "target_exists": target_exists,
                }
            )
            blocked_targets_lower.add(dst.lower())

    missing: list[dict[str, str]] = []
    skipped_create: list[dict[str, str]] = []
    existing_diffs: list[dict[str, str]] = []

    for name, exp_color, exp_desc in expected:
        cur = by_name.get(name) or by_lower.get(name.lower())
        if cur is None:
            item = {"name": name, "color": exp_color.upper(), "description": exp_desc}
            if name.lower() in blocked_targets_lower:
                skipped_create.append(item)
            else:
                missing.append(item)
        else:
            cur_color = cur["color"].lstrip("#").upper()
            cur_desc = cur["description"]
            if cur_color != exp_color.upper() or cur_desc != exp_desc:
                existing_diffs.append(
                    {
                        "name": cur["name"],
                        "existing_color": cur_color,
                        "expected_color": exp_color.upper(),
                        "existing_description": cur_desc,
                        "expected_description": exp_desc,
                    }
                )

    known_cjk_lower = {k.lower() for k in status_meta.keys()} | {
        k.lower() for k in specflow_meta.LABEL_MIGRATION_MAP.keys()
    }
    manual_cjk = [
        item["name"]
        for item in existing_list
        if CJK_RE.search(item["name"]) and item["name"].lower() not in known_cjk_lower
    ]

    return {
        "expected_type_count": len(type_meta),
        "expected_status_count": len(active_status_names),
        "missing": missing,
        "skipped_create": skipped_create,
        "existing_diffs": existing_diffs,
        "pending_migrations": pending_migrations,
        "manual_cjk_labels": manual_cjk,
    }


_GH_LIST_LIMIT = 1000


def _list_labeled_items(root: Path, github_repo: str, kind: str, label: str) -> tuple[list[int] | None, str | None]:
    """查询带指定标签的全部 Issue 或 PR 编号列表，若触及 1000 上限则熔断报错。"""
    proc = _run_cmd(
        [
            "gh",
            kind,
            "list",
            "--repo",
            github_repo,
            "--label",
            label,
            "--state",
            "all",
            "--limit",
            str(_GH_LIST_LIMIT),
            "--json",
            "number",
        ],
        root,
    )
    if proc.returncode != 0:
        return None, f"gh {kind} list --label {label} 失败：{proc.stderr.strip() or proc.stdout.strip()}"
    try:
        items = json.loads(proc.stdout or "[]")
    except json.JSONDecodeError as exc:
        return None, f"gh {kind} list --label {label} 返回非 JSON：{exc}"
    if not isinstance(items, list):
        return None, f"gh {kind} list --label {label} 返回结构异常"
    if len(items) >= _GH_LIST_LIMIT:
        return None, (
            f"熔断中止：gh {kind} list --label {label} 返回达 {_GH_LIST_LIMIT} 条上限存在截断风险，"
            "拒绝执行迁标与删旧标，请分页人工核对处理。"
        )
    nums: list[int] = []
    for obj in items:
        if isinstance(obj, dict) and "number" in obj:
            nums.append(int(obj["number"]))
    return nums, None


def _apply_label_migrations(
    root: Path,
    github_repo: str,
    existing_list: list[dict[str, str]],
) -> tuple[list[dict[str, Any]], str | None]:
    canonical = _all_canonical_label_meta()
    by_name = {item["name"]: dict(item) for item in existing_list}
    by_lower = {item["name"].lower(): dict(item) for item in existing_list}
    migrated: list[dict[str, Any]] = []

    for src, dst in specflow_meta.LABEL_MIGRATION_MAP.items():
        src_item = by_name.get(src) or by_lower.get(src.lower())
        if src_item is None:
            continue
        actual_src = src_item["name"]
        dst_item = by_name.get(dst) or by_lower.get(dst.lower())
        if dst_item is None:
            color, desc = canonical[dst]
            proc = _run_cmd(
                [
                    "gh",
                    "label",
                    "edit",
                    actual_src,
                    "--repo",
                    github_repo,
                    "--name",
                    dst,
                    "--color",
                    color,
                    "--description",
                    desc,
                ],
                root,
            )
            if proc.returncode != 0:
                return migrated, f"gh label edit {actual_src} -> {dst} 失败：{proc.stderr.strip() or proc.stdout.strip()}"
            by_name.pop(actual_src, None)
            by_lower.pop(actual_src.lower(), None)
            new_entry = {"name": dst, "color": color.upper(), "description": desc}
            by_name[dst] = new_entry
            by_lower[dst.lower()] = new_entry
            migrated.append(
                {"from": actual_src, "to": dst, "strategy": "rename", "issues_moved": [], "prs_moved": []}
            )
        else:
            actual_dst = dst_item["name"]
            issue_nums, err_iss = _list_labeled_items(root, github_repo, "issue", actual_src)
            if err_iss or issue_nums is None:
                return migrated, err_iss
            pr_nums, err_pr = _list_labeled_items(root, github_repo, "pr", actual_src)
            if err_pr or pr_nums is None:
                return migrated, err_pr

            moved_issues: list[int] = []
            for num in issue_nums:
                edit_proc = _run_cmd(
                    [
                        "gh",
                        "issue",
                        "edit",
                        str(num),
                        "--repo",
                        github_repo,
                        "--add-label",
                        actual_dst,
                        "--remove-label",
                        actual_src,
                    ],
                    root,
                )
                if edit_proc.returncode != 0:
                    return migrated, (
                        f"gh issue edit #{num} ({actual_src} -> {actual_dst}) 失败："
                        f"{edit_proc.stderr.strip() or edit_proc.stdout.strip()}"
                    )
                moved_issues.append(num)

            moved_prs: list[int] = []
            for num in pr_nums:
                edit_pr_proc = _run_cmd(
                    [
                        "gh",
                        "pr",
                        "edit",
                        str(num),
                        "--repo",
                        github_repo,
                        "--add-label",
                        actual_dst,
                        "--remove-label",
                        actual_src,
                    ],
                    root,
                )
                if edit_pr_proc.returncode != 0:
                    return migrated, (
                        f"gh pr edit #{num} ({actual_src} -> {actual_dst}) 失败："
                        f"{edit_pr_proc.stderr.strip() or edit_pr_proc.stdout.strip()}"
                    )
                moved_prs.append(num)

            del_proc = _run_cmd(
                ["gh", "label", "delete", actual_src, "--repo", github_repo, "--yes"],
                root,
            )
            if del_proc.returncode != 0:
                return migrated, (
                    f"gh label delete {actual_src} 失败：{del_proc.stderr.strip() or del_proc.stdout.strip()}"
                )
            by_name.pop(actual_src, None)
            by_lower.pop(actual_src.lower(), None)
            migrated.append(
                {
                    "from": actual_src,
                    "to": actual_dst,
                    "strategy": "merge_issues",
                    "issues_moved": moved_issues,
                    "prs_moved": moved_prs,
                }
            )

    return migrated, None


def _create_missing_labels(
    root: Path,
    github_repo: str,
    missing_items: list[dict[str, str]],
) -> tuple[list[str], str | None]:
    created: list[str] = []
    for item in missing_items:
        proc = _run_cmd(
            [
                "gh",
                "label",
                "create",
                item["name"],
                "--repo",
                github_repo,
                "--color",
                item["color"],
                "--description",
                item["description"],
            ],
            root,
        )
        if proc.returncode != 0:
            return created, f"gh label create {item['name']} 失败：{proc.stderr.strip() or proc.stdout.strip()}"
        created.append(item["name"])
    return created, None


def _format_human_report(res: dict[str, Any]) -> str:
    mode_tag = "执行落档" if res["mode"] == "apply" else "只读体检"
    lines: list[str] = [
        f"[{mode_tag}] 目标仓库：{res['root']}",
        f"中央入口：{res['files']['skill_entry']}（{'同仓相对路径' if res['same_repo'] else '外部仓'}）",
    ]
    if res["files"]["skill_entry_needs_confirm"]:
        lines.append("提示：外部仓未显式传 --skill-entry，请确认中央入口路径或改传远端地址。")

    deliv = res["delivery"]
    conf_note = "（按分支事实推断，待确认）" if deliv["needs_confirmation"] else ""
    lines.append(f"交付拓扑：{deliv['selected']}{conf_note}")
    lines.append(f"ADR 索引：{res['files']['adr_index_path']}（{'存在' if res['files']['adr_index_exists'] else '缺失'}）")

    lbl = res["labels"]
    if lbl["status"] == "skipped_offline":
        lines.append(f"远端标签：离线跳过远端标签检查/创建（{lbl['offline_reason']}）")
    else:
        lines.append(
            f"远端标签（{lbl['github_repo']}）：期望 {lbl['expected_type_count']} 类型 + "
            f"{lbl['expected_status_count']} 状态；缺失 {len(lbl['missing'])}"
            + (f"（含待迁跳过 {len(lbl['skipped_create'])}）" if lbl["skipped_create"] else "")
            + f"；待迁移旧标 {len(lbl['pending_migrations'])}；同名差异保留 {len(lbl['existing_diffs'])}"
        )
        if lbl["existing_diffs"]:
            lines.append(
                "同名已有标签色值/描述差异（零覆盖保留）："
                + "、".join(d["name"] for d in lbl["existing_diffs"])
            )
        if lbl["pending_migrations"]:
            lines.append(
                "待迁移旧标："
                + "、".join(f"{m['from']}→{m['to']}({m['strategy']})" for m in lbl["pending_migrations"])
            )
        if lbl["manual_cjk_labels"]:
            lines.append(
                "中文自定义标签（只报不自动映射）：" + "、".join(lbl["manual_cjk_labels"])
            )
        if lbl["created"]:
            lines.append("本次新建标签：" + "、".join(lbl["created"]))
        if lbl["migrated"]:
            lines.append(
                "本次迁移标签：" + "、".join(f"{m['from']}→{m['to']}" for m in lbl["migrated"])
            )

    findings = res["findings"]
    if findings["legacy_optins"]:
        lines.append("识别旧 5 选修/旧指针段落：" + "、".join(findings["legacy_optins"]))
    if findings["legacy_copies"]:
        lines.append("识别旧副本特征：" + "；".join(findings["legacy_copies"]))
    if findings["custom_extensions"]:
        for ext in findings["custom_extensions"]:
            lines.append(f"冲突拦截（{ext['heading']}）：{ext['reason']} | 摘录：{ext['excerpt']}")
    if findings["broken_links"]:
        lines.append("断链/失效路径：" + "；".join(findings["broken_links"]))
    if findings["gaps"]:
        lines.append("发现缺口：" + "；".join(findings["gaps"]))
    if findings["warnings"]:
        lines.append("提示：" + "；".join(findings["warnings"]))

    if res["files"]["actions_taken"]:
        lines.append("执行变更：" + "；".join(res["files"]["actions_taken"]))
    if res["gate_blocks"]:
        for g in res["gate_blocks"]:
            lines.append(f"[安全闸拦截/{g['code']}] {g['message']}")

    if res["mode"] == "check" and findings["gaps"] and res["files"]["proposed_block"]:
        lines.append("\n拟写单块 9 行档案：\n" + res["files"]["proposed_block"])

    status_txt = {0: "合规/成功", 1: "发现缺口或冲突", 2: "安全闸拦截"}.get(res["exit_code"], "异常")
    lines.append(f"结论（exit={res['exit_code']}）：{status_txt}")
    return "\n".join(lines)


def _base_result(mode: str, root_str: str, central_root: Path) -> dict[str, Any]:
    return {
        "schema": 1,
        "mode": mode,
        "root": root_str,
        "central_root": str(central_root),
        "same_repo": False,
        "exit_code": EXIT_OK,
        "gate_blocks": [],
        "delivery": {
            "selected": None,
            "inferred": None,
            "declared": None,
            "needs_confirmation": False,
            "topology_meta": None,
        },
        "files": {
            "agents_exists": False,
            "agents_target": "AGENTS.md",
            "claude_exists": False,
            "claude_has_at_agents": False,
            "trailing_newline_ok": True,
            "skill_entry": "",
            "skill_entry_needs_confirm": False,
            "adr_dir": "docs/decisions/",
            "adr_index_path": "docs/decisions/README.md",
            "adr_index_exists": False,
            "proposed_block": "",
            "actions_taken": [],
            "changed": False,
        },
        "findings": {
            "gaps": [],
            "legacy_optins": [],
            "legacy_copies": [],
            "custom_extensions": [],
            "broken_links": [],
            "warnings": [],
        },
        "labels": {
            "status": "skipped_offline",
            "offline_reason": None,
            "github_repo": None,
            "expected_type_count": len(specflow_meta.TYPE_LABELS),
            "expected_status_count": 0,
            "missing": [],
            "skipped_create": [],
            "existing_diffs": [],
            "pending_migrations": [],
            "manual_cjk_labels": [],
            "created": [],
            "migrated": [],
        },
    }


def _collect_local_findings(
    *,
    raw_root: Path,
    mode: str,
    args: argparse.Namespace,
    same_repo: bool,
    agents_exists: bool,
    claude_exists: bool,
    agents_text: str | None,
    claude_text: str | None,
    agents_target: str,
    claude_target: str,
    claude_has_at_agents: bool,
    analysis: SectionAnalysis,
    existing_fields: dict[str, str] | None,
    selected_delivery: str,
    skill_entry: str,
    docs_val: str,
    adr_norm: str,
    adr_index_rel: str | None,
    adr_index_exists: bool,
    res: dict[str, Any],
) -> None:
    """汇总本地文件缺口、断链、旧选修/副本及自定义扩展冲突。"""
    broken_links: list[str] = []
    if agents_text is not None:
        broken_links.extend(_check_markdown_links(raw_root, agents_target, agents_text))
    if claude_text is not None:
        broken_links.extend(_check_markdown_links(raw_root, claude_target, claude_text))

    check_entry = existing_fields["entry"] if (mode == "check" and existing_fields) else skill_entry
    if not _check_local_path_valid(raw_root, check_entry):
        broken_links.append(f"入口路径不存在：{check_entry}")
    if same_repo and not args.skill_entry and existing_fields and existing_fields["entry"] != "SKILL.md":
        res["findings"]["gaps"].append(
            f"同仓入口须用相对路径 SKILL.md（当前为：{existing_fields['entry']}）"
        )

    check_docs = existing_fields["docs"] if (mode == "check" and existing_fields) else docs_val
    if check_docs != "无":
        for item in re.split(r"[,，、]", check_docs):
            doc_p = item.strip()
            if doc_p and not _check_local_path_valid(raw_root, doc_p):
                broken_links.append(f"现状文档不存在：{doc_p}")

    res["findings"]["broken_links"] = broken_links

    if not agents_exists:
        res["findings"]["gaps"].append("仅有 CLAUDE.md，缺失 AGENTS.md" if claude_exists else "缺失 AGENTS.md")
    elif existing_fields is None:
        res["findings"]["gaps"].append("AGENTS.md 缺少「## 流程规矩：来自 spec-flow」单块 9 行档案")
    else:
        if existing_fields["delivery"] not in specflow_meta.DELIVERY_TOPOLOGIES:
            res["findings"]["gaps"].append(f"AGENTS.md 交付拓扑非法：{existing_fields['delivery']}")
        elif args.delivery and existing_fields["delivery"] != args.delivery:
            res["findings"]["gaps"].append(
                f"AGENTS.md 当前交付拓扑为 {existing_fields['delivery']}，与期望 {args.delivery} 不一致"
            )
        if existing_fields["delivery"] != "three-tier" and existing_fields["candidate_branch"] != "无":
            res["findings"]["gaps"].append(
                f"非 three-tier 拓扑（{existing_fields['delivery']}）候选分支应为「无」，当前为 {existing_fields['candidate_branch']}"
            )
        if existing_fields["delivery"] == "three-tier" and existing_fields["candidate_branch"] == "无":
            res["findings"]["gaps"].append("three-tier 拓扑候选分支不能为「无」")
        if existing_fields["delivery"] in ("mainline", "three-tier", "staging"):
            if _strip_origin_prefix(existing_fields["base_branch"]) in ("", "无"):
                res["findings"]["gaps"].append(f"{existing_fields['delivery']} 拓扑基线分支不能为「无」")
            if existing_fields["prod_branch"] in ("", "无"):
                res["findings"]["gaps"].append(f"{existing_fields['delivery']} 拓扑生产分支不能为「无」")
        elif _strip_origin_prefix(existing_fields["base_branch"]) in ("", "无"):
            res["findings"]["gaps"].append("基线分支不能为「无」")
        if mode == "check":
            eff_deliv = args.delivery or existing_fields["delivery"]
            if args.main_branch:
                exp_main_base = _format_origin_branch(args.main_branch)
                exp_main_prod = _strip_origin_prefix(args.main_branch)
                if eff_deliv in ("none", "mainline") and existing_fields["base_branch"] != exp_main_base:
                    res["findings"]["gaps"].append(
                        f"主干基线分支与预期不一致（当前 {existing_fields['base_branch']} vs {exp_main_base}）"
                    )
                if eff_deliv in ("mainline", "three-tier", "staging") and existing_fields["prod_branch"] != exp_main_prod:
                    res["findings"]["gaps"].append(
                        f"生产分支与预期不一致（当前 {existing_fields['prod_branch']} vs {exp_main_prod}）"
                    )
            if (
                args.integration_branch
                and eff_deliv == "three-tier"
                and existing_fields["base_branch"] != _format_origin_branch(args.integration_branch)
            ):
                res["findings"]["gaps"].append(
                    f"集成分支与预期不一致（当前 {existing_fields['base_branch']} vs {_format_origin_branch(args.integration_branch)}）"
                )
            if (
                args.staging_branch
                and eff_deliv == "staging"
                and existing_fields["base_branch"] != _format_origin_branch(args.staging_branch)
            ):
                res["findings"]["gaps"].append(
                    f"staging 分支与预期不一致（当前 {existing_fields['base_branch']} vs {_format_origin_branch(args.staging_branch)}）"
                )
            if (
                args.candidate_branch
                and eff_deliv == "three-tier"
                and existing_fields["candidate_branch"] != _strip_origin_prefix(args.candidate_branch)
            ):
                res["findings"]["gaps"].append(
                    f"候选分支与预期不一致（当前 {existing_fields['candidate_branch']} vs {_strip_origin_prefix(args.candidate_branch)}）"
                )
            exp_adr = None if not args.adr_dir else ("无" if args.adr_dir == "无" else args.adr_dir.strip().rstrip("/") + "/")
            for arg_val, field_key, label in (
                (args.skill_entry, "entry", "入口"),
                (exp_adr, "adr_dir", "ADR 目录"),
                (args.docs, "docs", "现状文档"),
                (args.doc_check, "doc_check", "文档检查"),
                (args.test_env, "test_env", "测试环境"),
                (args.release_log, "release_log", "发布记录"),
            ):
                if arg_val and existing_fields[field_key] != arg_val:
                    res["findings"]["gaps"].append(
                        f"{label}与预期不一致（当前 {existing_fields[field_key]} vs {arg_val}）"
                    )

    if claude_exists and not claude_has_at_agents:
        res["findings"]["gaps"].append("CLAUDE.md 缺少非代码块顶格 @AGENTS.md")
    if analysis.legacy_optins:
        res["findings"]["gaps"].append("存在待折叠旧 5 选修/旧指针段落：" + "、".join(analysis.legacy_optins))
    if res["findings"]["legacy_copies"]:
        res["findings"]["gaps"].append("存在旧副本特征：" + "；".join(res["findings"]["legacy_copies"]))
    if analysis.custom_extensions:
        res["findings"]["gaps"].append("存在疑似项目自定义扩展规则冲突，需人工确认")
    if broken_links:
        res["findings"]["gaps"].append("存在断链或缺失路径：" + "；".join(broken_links))
    if adr_norm != "无" and not adr_index_exists and not args.no_init_adr:
        res["findings"]["gaps"].append(f"缺失 ADR 索引：{adr_index_rel}")

    if not res["files"]["trailing_newline_ok"]:
        res["findings"]["warnings"].append("AGENTS.md 文件末尾缺少换行符（--apply 将自动补齐）")


def _apply_local_files(
    *,
    args: argparse.Namespace,
    agents_exists: bool,
    claude_exists: bool,
    agents_resolved: Path,
    claude_resolved: Path,
    agents_text: str | None,
    claude_text: str | None,
    proposed_block: str,
    analysis: SectionAnalysis,
    adr_norm: str,
    adr_index_rel: str | None,
    adr_index_resolved: Path | None,
    adr_index_exists: bool,
    res: dict[str, Any],
) -> None:
    """将单块 9 行档案、CLAUDE.md 引用与 ADR 索引幂等落盘。"""
    proposed_fields = _parse_archive_fields(proposed_block.splitlines())
    if (
        agents_text is not None
        and agents_text.endswith("\n")
        and analysis.archive_fields is not None
        and analysis.archive_fields == proposed_fields
        and len(analysis.foldable_indices) == 1
        and not analysis.legacy_optins
    ):
        new_agents_text = agents_text
    else:
        new_agents_text = _fold_agents_markdown(agents_text, proposed_block, analysis.foldable_indices)
    if agents_text != new_agents_text:
        _write_utf8(agents_resolved, new_agents_text)
        res["files"]["changed"] = True
        action = "新建 AGENTS.md" if not agents_exists else (
            "折叠更新 AGENTS.md" if analysis.legacy_optins else "更新 AGENTS.md"
        )
        res["files"]["actions_taken"].append(action)

    if claude_exists and claude_resolved != agents_resolved:
        new_claude_text = _prepare_claude_with_at_agents(claude_text)
        if claude_text != new_claude_text:
            _write_utf8(claude_resolved, new_claude_text)
            res["files"]["changed"] = True
            res["files"]["actions_taken"].append("在 CLAUDE.md 补充顶格 @AGENTS.md")

    should_init_adr = (args.init_adr or (not args.no_init_adr and not adr_index_exists)) and adr_norm != "无"
    if should_init_adr and adr_index_resolved is not None and not adr_index_resolved.exists():
        _write_utf8(adr_index_resolved, _render_adr_index_template())
        res["files"]["changed"] = True
        res["files"]["adr_index_exists"] = True
        res["files"]["actions_taken"].append(f"初始化 ADR 索引 {adr_index_rel}")


def _apply_remote_labels(
    *,
    raw_root: Path,
    repo_slug: str,
    selected_delivery: str,
    migrate_labels: bool,
    existing_labels: list[dict[str, str]],
    res: dict[str, Any],
) -> int:
    """执行远端建标或显式 --migrate-labels 迁标，返回退出码。"""
    if migrate_labels:
        migrated, mig_err = _apply_label_migrations(raw_root, repo_slug, existing_labels)
        res["labels"]["migrated"] = migrated
        if mig_err:
            res["findings"]["gaps"].append(mig_err)
            return EXIT_GAP
        ok_after, after_labels, err_after = _probe_github_labels(raw_root, repo_slug)
        if not ok_after:
            res["findings"]["gaps"].append(err_after or "迁移后刷新标签列表失败")
            return EXIT_GAP
        after_info = _analyze_labels(after_labels, selected_delivery)
        created, cr_err = _create_missing_labels(raw_root, repo_slug, after_info["missing"])
        res["labels"]["created"] = created
        res["labels"]["missing"] = after_info["missing"]
        res["labels"]["existing_diffs"] = after_info["existing_diffs"]
        res["labels"]["pending_migrations"] = after_info["pending_migrations"]
        res["labels"]["manual_cjk_labels"] = after_info["manual_cjk_labels"]
        res["labels"]["skipped_create"] = after_info["skipped_create"]
        if cr_err:
            res["findings"]["gaps"].append(cr_err)
            return EXIT_GAP
        res["labels"]["status"] = "applied"
        return EXIT_OK

    created, cr_err = _create_missing_labels(raw_root, repo_slug, res["labels"]["missing"])
    res["labels"]["created"] = created
    if cr_err:
        res["findings"]["gaps"].append(cr_err)
        return EXIT_GAP
    res["labels"]["status"] = "applied"

    if res["labels"]["pending_migrations"]:
        res["labels"]["status"] = "partial_gate_blocked" if created else "gate_blocked"
        names = ", ".join(f"{m['from']}→{m['to']}" for m in res["labels"]["pending_migrations"])
        res["gate_blocks"].append(
            {
                "code": "MIGRATION_GATE_BLOCKED",
                "message": (
                    f"安全闸拦截：检测到待迁移旧标（{names}），未传 --migrate-labels 拒绝自动改名/删标；"
                    "请在 L0-1 确认后追加 --migrate-labels 执行迁标。"
                ),
            }
        )
        return EXIT_GATE
    return EXIT_OK


def _check_adr_dir_type_conflicts(raw_root: Path, adr_dir_resolved: Path, adr_index_resolved: Path) -> str | None:
    cur = raw_root
    for part in adr_dir_resolved.relative_to(raw_root).parts:
        cur = cur / part
        if os.path.lexists(cur) and cur.exists() and not cur.is_dir():
            return f"类型冲突：ADR 目录路径分量不是目录（{cur.relative_to(raw_root).as_posix()} 为文件）"
    if adr_index_resolved.exists() and adr_index_resolved.is_dir():
        return f"类型冲突：ADR 索引路径是目录而非文件（{adr_index_resolved.relative_to(raw_root).as_posix()}）"
    return None


def _run_adopt_inner(args: argparse.Namespace, res: dict[str, Any], central_root: Path, mode: str, raw_root: Path) -> dict[str, Any]:
    if args.migrate_labels and not args.apply:
        res["gate_blocks"].append(
            {
                "code": "MIGRATE_LABELS_REQUIRES_APPLY",
                "message": "--migrate-labels 必须与 --apply 联用，禁止单独使用或配合 --check。",
            }
        )
        res["exit_code"] = EXIT_GATE
        return res

    is_git, git_err, target_common = _check_git_repo(raw_root)
    if not is_git:
        res["gate_blocks"].append({"code": "NOT_GIT_REPO", "message": git_err or "非 Git 目录"})
        res["exit_code"] = EXIT_GATE
        return res

    central_common = _get_git_common_dir(central_root)
    same_repo = central_common is not None and target_common == central_common
    res["same_repo"] = same_repo

    ok_a, agents_resolved, err_a = _check_symlink_target(raw_root / "AGENTS.md", raw_root)
    if not ok_a:
        res["gate_blocks"].append({"code": "OUT_OF_REPO_SYMLINK", "message": err_a})
        res["exit_code"] = EXIT_GATE
        return res
    ok_c, claude_resolved, err_c = _check_symlink_target(raw_root / "CLAUDE.md", raw_root)
    if not ok_c:
        res["gate_blocks"].append({"code": "OUT_OF_REPO_SYMLINK", "message": err_c})
        res["exit_code"] = EXIT_GATE
        return res

    assert agents_resolved is not None and claude_resolved is not None
    if agents_resolved.exists() and agents_resolved.is_dir():
        res["gate_blocks"].append(
            {"code": "FILE_TYPE_CONFLICT", "message": f"类型冲突：{agents_resolved.relative_to(raw_root).as_posix()} 是目录而非文件"}
        )
        res["exit_code"] = EXIT_GATE
        return res
    if claude_resolved.exists() and claude_resolved.is_dir():
        res["gate_blocks"].append(
            {"code": "FILE_TYPE_CONFLICT", "message": f"类型冲突：{claude_resolved.relative_to(raw_root).as_posix()} 是目录而非文件"}
        )
        res["exit_code"] = EXIT_GATE
        return res

    same_claude_target = claude_resolved == agents_resolved
    agents_exists = agents_resolved.is_file()
    claude_exists = claude_resolved.is_file() and not same_claude_target
    try:
        agents_text = _read_utf8(agents_resolved) if agents_exists else None
    except UnicodeDecodeError as exc:
        res["findings"]["gaps"].append(f"编码错误：{agents_resolved.relative_to(raw_root).as_posix()} 非合法 UTF-8（{exc}）")
        res["exit_code"] = EXIT_GAP
        return res
    try:
        claude_text = _read_utf8(claude_resolved) if claude_exists else None
    except UnicodeDecodeError as exc:
        res["findings"]["gaps"].append(f"编码错误：{claude_resolved.relative_to(raw_root).as_posix()} 非合法 UTF-8（{exc}）")
        res["exit_code"] = EXIT_GAP
        return res

    agents_target = agents_resolved.relative_to(raw_root).as_posix()
    claude_target = claude_resolved.relative_to(raw_root).as_posix()

    res["files"]["agents_exists"] = agents_exists
    res["files"]["agents_target"] = agents_target
    res["files"]["claude_exists"] = claude_resolved.is_file()
    res["files"]["trailing_newline_ok"] = agents_text is None or agents_text.endswith("\n")
    res["files"]["claude_has_at_agents"] = (
        True if same_claude_target else (_has_top_level_at_agents(claude_text) if claude_text is not None else False)
    )

    analysis = _analyze_agents_sections(agents_text) if agents_text is not None else SectionAnalysis()
    existing_fields = analysis.archive_fields
    res["findings"]["legacy_optins"] = analysis.legacy_optins
    res["findings"]["legacy_copies"] = analysis.legacy_copies
    res["findings"]["custom_extensions"] = analysis.custom_extensions
    if claude_text is not None and not same_claude_target:
        res["findings"]["legacy_copies"].extend(_detect_claude_conflicts(claude_text))

    git_facts = _infer_git_facts(raw_root)
    inferred_delivery = git_facts["inferred_delivery"]
    declared_delivery = existing_fields["delivery"] if existing_fields else None
    res["delivery"]["inferred"] = inferred_delivery
    res["delivery"]["declared"] = declared_delivery

    if args.delivery:
        selected_delivery = args.delivery
    elif declared_delivery in specflow_meta.DELIVERY_TOPOLOGIES:
        selected_delivery = declared_delivery
    else:
        selected_delivery = inferred_delivery

    res["delivery"]["selected"] = selected_delivery
    res["delivery"]["topology_meta"] = specflow_meta.DELIVERY_TOPOLOGIES[selected_delivery]
    if not args.delivery and declared_delivery not in specflow_meta.DELIVERY_TOPOLOGIES:
        res["delivery"]["needs_confirmation"] = True

    invalid_branch_gaps: list[str] = []
    for flag_name, raw_val, check_active in (
        ("--main-branch", args.main_branch, True),
        ("--integration-branch", args.integration_branch, True),
        ("--staging-branch", args.staging_branch, True),
        ("--candidate-branch", args.candidate_branch, selected_delivery == "three-tier"),
    ):
        if not check_active or raw_val is None:
            continue
        stripped_val = _strip_origin_prefix(raw_val)
        if not stripped_val or stripped_val == "无" or not _is_safe_branch_token(stripped_val):
            invalid_branch_gaps.append(f"{flag_name} 分支参数非法：{raw_val!r}（不能为「无」、空值或含非法字符）")
    if invalid_branch_gaps:
        res["findings"]["gaps"].extend(invalid_branch_gaps)
        res["exit_code"] = EXIT_GAP
        return res

    skill_entry, entry_needs_confirm = _resolve_skill_entry(
        raw_root, central_root, central_common, same_repo, args.skill_entry, existing_fields
    )
    res["files"]["skill_entry"] = skill_entry
    res["files"]["skill_entry_needs_confirm"] = entry_needs_confirm

    base_br, cand_br, prod_br = _resolve_branch_mapping(selected_delivery, git_facts, args, existing_fields)
    if args.candidate_branch and selected_delivery != "three-tier":
        res["findings"]["warnings"].append(
            f"当前交付拓扑为 {selected_delivery}，--candidate-branch={args.candidate_branch} 已忽略（候选字段保留「无」）"
        )

    docs_val = args.docs or (existing_fields["docs"] if existing_fields else _resolve_single_default_docs(raw_root))
    if args.adr_dir is not None and not args.adr_dir.strip():
        res["gate_blocks"].append(
            {
                "code": "INVALID_ADR_DIR",
                "message": "安全闸拦截：ADR 目录参数不能为空，请指定子目录（如 docs/decisions/）或传「无」。",
            }
        )
        res["exit_code"] = EXIT_GATE
        return res
    adr_raw = (
        args.adr_dir
        if args.adr_dir is not None
        else (existing_fields["adr_dir"] if existing_fields else _resolve_default_adr_dir(raw_root))
    )
    adr_stripped = adr_raw.strip()
    if adr_stripped == "无":
        adr_norm = "无"
    elif not adr_stripped:
        res["gate_blocks"].append(
            {
                "code": "INVALID_ADR_DIR",
                "message": "安全闸拦截：ADR 目录不能为空，请指定子目录（如 docs/decisions/）或设为「无」。",
            }
        )
        res["exit_code"] = EXIT_GATE
        return res
    elif adr_stripped.rstrip("/") == "":
        adr_norm = "/"
    else:
        adr_norm = adr_stripped.rstrip("/") + "/"
    test_env = args.test_env or (existing_fields["test_env"] if existing_fields else "无")
    release_log = args.release_log or (
        existing_fields["release_log"] if existing_fields else _resolve_default_release_log(raw_root, selected_delivery, git_facts)
    )
    doc_check = args.doc_check or (existing_fields["doc_check"] if existing_fields else _resolve_default_doc_check(raw_root))
    res["files"]["adr_dir"] = adr_norm

    adr_index_rel: str | None = None
    adr_index_resolved: Path | None = None
    adr_index_exists = False
    if adr_norm != "无":
        adr_candidate = raw_root / adr_norm.rstrip("/") if adr_norm != "/" else Path("/")
        ok_ad, adr_dir_resolved, err_ad = _check_symlink_target(adr_candidate, raw_root)
        if not ok_ad:
            res["gate_blocks"].append({"code": "OUT_OF_REPO_SYMLINK", "message": err_ad})
            res["exit_code"] = EXIT_GATE
            return res
        assert adr_dir_resolved is not None
        if adr_dir_resolved == raw_root:
            res["gate_blocks"].append(
                {
                    "code": "INVALID_ADR_DIR",
                    "message": f"安全闸拦截：--adr-dir 不能解析为仓库根目录（{adr_raw}），请使用子目录如 docs/decisions/。",
                }
            )
            res["exit_code"] = EXIT_GATE
            return res
        ok_idx, adr_index_resolved, err_idx = _check_symlink_target(adr_dir_resolved / "README.md", raw_root)
        if not ok_idx:
            res["gate_blocks"].append({"code": "OUT_OF_REPO_SYMLINK", "message": err_idx})
            res["exit_code"] = EXIT_GATE
            return res
        assert adr_index_resolved is not None
        type_err = _check_adr_dir_type_conflicts(raw_root, adr_dir_resolved, adr_index_resolved)
        if type_err:
            res["gate_blocks"].append({"code": "FILE_TYPE_CONFLICT", "message": type_err})
            res["exit_code"] = EXIT_GATE
            return res
        adr_index_rel = adr_index_resolved.relative_to(raw_root).as_posix()
        adr_index_exists = adr_index_resolved.is_file()
        res["files"]["adr_index_path"] = adr_index_rel
        res["files"]["adr_index_exists"] = adr_index_exists
    else:
        res["files"]["adr_index_path"] = None
        res["files"]["adr_index_exists"] = False

    proposed_block = _render_archive_block(
        skill_entry=skill_entry,
        delivery=selected_delivery,
        base_branch=base_br,
        candidate_branch=cand_br,
        prod_branch=prod_br,
        docs=docs_val,
        adr_dir=adr_norm,
        test_env=test_env,
        release_log=release_log,
        doc_check=doc_check,
    )
    res["files"]["proposed_block"] = proposed_block

    _collect_local_findings(
        raw_root=raw_root,
        mode=mode,
        args=args,
        same_repo=same_repo,
        agents_exists=agents_exists,
        claude_exists=claude_exists,
        agents_text=agents_text,
        claude_text=claude_text,
        agents_target=agents_target,
        claude_target=claude_target,
        claude_has_at_agents=res["files"]["claude_has_at_agents"],
        analysis=analysis,
        existing_fields=existing_fields,
        selected_delivery=selected_delivery,
        skill_entry=skill_entry,
        docs_val=docs_val,
        adr_norm=adr_norm,
        adr_index_rel=adr_index_rel,
        adr_index_exists=adr_index_exists,
        res=res,
    )

    gh_online, existing_labels, offline_reason = _probe_github_labels(raw_root, git_facts["github_repo"])
    res["labels"]["github_repo"] = git_facts["github_repo"]
    res["labels"]["expected_status_count"] = len(specflow_meta.STATUS_LABELS_BY_TOPOLOGY[selected_delivery])

    if not gh_online:
        res["labels"]["status"] = "skipped_offline"
        res["labels"]["offline_reason"] = offline_reason
        res["findings"]["warnings"].append(f"离线跳过远端标签检查/创建（{offline_reason}）")
    else:
        lbl_info = _analyze_labels(existing_labels, selected_delivery)
        res["labels"].update(lbl_info)
        res["labels"]["status"] = "checked"
        if lbl_info["missing"] or lbl_info["skipped_create"]:
            names = [x["name"] for x in lbl_info["missing"]] + [x["name"] for x in lbl_info["skipped_create"]]
            res["findings"]["gaps"].append("缺失 GitHub 标签：" + "、".join(names))
        if lbl_info["pending_migrations"]:
            res["findings"]["gaps"].append(
                "存在待迁移旧标签：" + "、".join(f"{m['from']}→{m['to']}" for m in lbl_info["pending_migrations"])
            )

    if mode == "check":
        res["exit_code"] = EXIT_GAP if res["findings"]["gaps"] else EXIT_OK
        return res

    if analysis.custom_extensions or res["findings"]["legacy_copies"]:
        res["exit_code"] = EXIT_GAP
        return res

    proposed_errors: list[str] = []
    if not _is_safe_entry_token(skill_entry):
        proposed_errors.append(f"入口参数无法通过 9 行档案白名单校验：{skill_entry!r}")
    if not _is_safe_loc_value(docs_val):
        proposed_errors.append(f"现状文档参数无法通过 9 行档案白名单校验：{docs_val!r}")
    if not _is_safe_loc_value(adr_norm):
        proposed_errors.append(f"ADR 目录参数无法通过 9 行档案白名单校验：{adr_norm!r}")
    if not _is_safe_env_value(test_env):
        proposed_errors.append(f"测试环境参数无法通过 9 行档案白名单校验：{test_env!r}")
    if not _is_safe_loc_value(release_log):
        proposed_errors.append(f"发布记录参数无法通过 9 行档案白名单校验：{release_log!r}")
    if not _is_safe_cmd_value(doc_check):
        proposed_errors.append(f"文档检查参数无法通过 9 行档案白名单校验：{doc_check!r}")
    if selected_delivery != "none":
        if not _is_real_branch(base_br) or not _is_real_branch(prod_br):
            proposed_errors.append(f"{selected_delivery} 拓扑基线/生产分支不能为「无」")
        if selected_delivery == "three-tier" and not _is_real_branch(cand_br):
            proposed_errors.append("three-tier 拓扑候选分支不能为「无」")
    elif not _is_real_branch(base_br):
        proposed_errors.append("基线分支不能为「无」")
    if _parse_archive_fields(proposed_block.splitlines()) is None and not proposed_errors:
        proposed_errors.append("待写入 9 行档案未能通过结构化白名单自校验")
    if proposed_errors:
        res["findings"]["gaps"].extend(proposed_errors)
        res["exit_code"] = EXIT_GAP
        return res

    _apply_local_files(
        args=args,
        agents_exists=agents_exists,
        claude_exists=claude_exists,
        agents_resolved=agents_resolved,
        claude_resolved=claude_resolved,
        agents_text=agents_text,
        claude_text=claude_text,
        proposed_block=proposed_block,
        analysis=analysis,
        adr_norm=adr_norm,
        adr_index_rel=adr_index_rel,
        adr_index_resolved=adr_index_resolved,
        adr_index_exists=adr_index_exists,
        res=res,
    )

    if gh_online and git_facts["github_repo"]:
        res["exit_code"] = _apply_remote_labels(
            raw_root=raw_root,
            repo_slug=git_facts["github_repo"],
            selected_delivery=selected_delivery,
            migrate_labels=bool(args.migrate_labels),
            existing_labels=existing_labels,
            res=res,
        )
        return res

    res["exit_code"] = EXIT_OK
    return res


def _run_adopt(args: argparse.Namespace) -> dict[str, Any]:
    central_root = Path(__file__).resolve().parent.parent
    mode = "apply" if args.apply else "check"
    res = _base_result(mode, str(args.root), central_root)
    try:
        try:
            os.stat(args.root)
        except FileNotFoundError:
            if os.path.lexists(args.root):
                raise
        raw_root = Path(args.root).resolve()
        res["root"] = str(raw_root)
        return _run_adopt_inner(args, res, central_root, mode, raw_root)
    except (OSError, RuntimeError) as exc:
        code = (
            "SYMLINK_LOOP_OR_OS_ERROR"
            if (isinstance(exc, RuntimeError) or getattr(exc, "errno", None) == errno.ELOOP)
            else "FILESYSTEM_ERROR"
        )
        res["gate_blocks"].append({"code": code, "message": f"文件系统安全拦截：{exc}"})
        res["exit_code"] = EXIT_GATE
        return res
    except UnicodeDecodeError as exc:
        res["findings"]["gaps"].append(f"文件编码错误（非 UTF-8）：{exc}")
        res["exit_code"] = EXIT_GAP
        return res


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="spec-flow 中央跨仓便携接入、体检与标签安全迁移工具",
    )
    parser.add_argument("--root", default=".", help="目标 Git 仓库根目录（默认 .）")
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument("--check", action="store_true", help="严格只读体检（零文件写入、零 Git/gh 变更）")
    mode_group.add_argument("--apply", action="store_true", help="写入/折叠单块 9 行档案、初始化 ADR 索引并建标")
    parser.add_argument(
        "--migrate-labels",
        action="store_true",
        help="必须与 --apply 联用，显式启用 L0-1 旧标安全迁移",
    )
    parser.add_argument(
        "--delivery",
        choices=tuple(specflow_meta.DELIVERY_TOPOLOGIES.keys()),
        default=None,
        help="交付拓扑（none / mainline / three-tier / staging）",
    )
    parser.add_argument("--main-branch", default=None, help="主干或生产分支名")
    parser.add_argument("--integration-branch", default=None, help="three-tier 集成分支名")
    parser.add_argument("--candidate-branch", default=None, help="three-tier 候选分支名（其余拓扑忽略）")
    parser.add_argument("--staging-branch", default=None, help="staging 预演分支名")
    parser.add_argument("--docs", default=None, help="现状文档路径清单（逗号分隔）")
    parser.add_argument("--adr-dir", default=None, help="ADR 目录（默认 docs/decisions/）")
    parser.add_argument("--test-env", default=None, help="测试环境说明")
    parser.add_argument("--release-log", default=None, help="发布记录路径或 GitHub Releases")
    parser.add_argument("--doc-check", default=None, help="文档检查命令")
    parser.add_argument("--skill-entry", default=None, help="中央 SKILL.md 入口路径或远端 URL")
    adr_group = parser.add_mutually_exclusive_group()
    adr_group.add_argument("--init-adr", action="store_true", help="缺失 ADR 索引时显式初始化 README.md")
    adr_group.add_argument("--no-init-adr", action="store_true", help="跳过检查与初始化 ADR 索引")
    parser.add_argument("--json", action="store_true", help="输出结构化 JSON 报告")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    result = _run_adopt(args)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(_format_human_report(result))
    return int(result["exit_code"])


if __name__ == "__main__":
    sys.exit(main())
