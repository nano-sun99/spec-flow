"""spec-flow 脚本共享元数据单一事实源（Wave 1 全量内置目录布局）。"""

import hashlib as _hashlib
import os as _os
from pathlib import Path as _Path
from typing import Any as _Any

__all__ = [
    "DELIVERY_TOPOLOGIES",
    "TYPE_LABELS",
    "STATUS_LABELS",
    "STATUS_LABELS_BY_TOPOLOGY",
    "LABEL_MIGRATION_MAP",
    "ALWAYS_READ_REFS",
    "CORE_BUDGETS",
    "STANDARDS_MAX_CHARS",
    "PLAYBOOK_MAX_CHARS",
    "OTHER_RULE_BUDGETS",
    "MAX_VISIBLE_LINE",
    "ALWAYS_READ_MAX",
    "OWNER_CHECKS",
    "OWNER_SECTION_GUARDS",
    "EXTRA_DOC_FILES",
    "TOP_REF_ENTRIES",
    "DEFAULT_RULE_PATHS",
    "DEFAULT_RULE_EXCLUDE",
    "EVAL_BASELINE_GAP_WARN",
    "SPECS_BACKLOG_MAX_ACTIVE",
    "discover_active_rule_files",
    "compute_rule_tree_fingerprint",
]

# ── 1. 标签集合、旧标迁移映射与 4 档交付拓扑真理表 ────────────────────────

TYPE_LABELS: tuple[tuple[str, str, str], ...] = (
    ("feat", "1D76DB", "类型：新功能或能力变更"),
    ("bug", "D73A4A", "类型：行为不符合预期（含线上故障、回归）"),
    ("docs", "0075CA", "类型：文档、spec、README"),
    ("refactor", "6F42C1", "类型：不改外部行为的代码重构"),
    ("perf", "FBCA04", "类型：性能优化，需有可对比指标"),
    ("test", "0E8A16", "类型：测试、用例、测试基建"),
    ("chore", "BFD4F2", "类型：依赖、构建、CI、配置、杂务"),
    ("security", "B60205", "类型：安全整改或漏洞，可叠加在 bug/feat 上"),
)

STATUS_LABELS: tuple[tuple[str, str, str], ...] = (
    ("未开始", "EDEDED", "阶段：开了单还没动手（含挂账、待复现、待评估）"),
    ("进行中", "1D76DB", "阶段：已认领，改动还没合进 issue 分支"),
    ("待测试", "5319E7", "阶段：开发完成，预期交付已合入 issue 分支，等分支验收"),
    ("测试完成", "006B75", "阶段：issue 分支验收通过，等整条合入 staging 或候选"),
    ("待上线", "0E8A16", "阶段：整条已合入候选（不可逆），批次失败切 fix 修"),
    ("待验证", "C2E0C6", "阶段：已上线，剩现在能由我方主动去正式环境验的项，或方案期批准的长尾项；正文首行写下次看"),
    ("等拍板", "D93F0B", "卡点：等 owner 做决定，拍完摘掉"),
    ("受阻", "B60205", "卡点：等外部条件；正文首行写下次看"),
)

STATUS_LABELS_BY_TOPOLOGY: dict[str, tuple[str, ...]] = {
    "none": ("未开始", "进行中", "待测试", "等拍板", "受阻"),
    "mainline": ("未开始", "进行中", "待测试", "待上线", "待验证", "等拍板", "受阻"),
    "three-tier": ("未开始", "进行中", "待测试", "测试完成", "待上线", "待验证", "等拍板", "受阻"),
    "staging": ("未开始", "进行中", "待测试", "测试完成", "待上线", "待验证", "等拍板", "受阻"),
}

LABEL_MIGRATION_MAP: dict[str, str] = {
    "待验收": "待验证",
    "enhancement": "feat",
    "type:feat": "feat",
    "type:fix": "bug",
    "documentation": "docs",
    "type:docs": "docs",
    "type:refactor": "refactor",
    "type:chore": "chore",
}

DELIVERY_TOPOLOGIES: dict[str, dict[str, _Any]] = {
    "none": {
        "description": "无独立发版流（文档仓、内部工具、技能仓等）",
        "base_branch": "origin/<main>",
        "pr_target": "<main>",
        "status_labels": STATUS_LABELS_BY_TOPOLOGY["none"],
        "active_gates": ("D0", "D1", "D2", "D3", "D4"),
        "d5_enabled": False,
        "d6_enabled": False,
        "d7_enabled": False,
        "release_stage_active": False,
        "merge_preview_required": False,
        "uses_candidate": False,
        "uses_tags": False,
        "uses_prod_snapshot": False,
        "release_safety_invariants_active": True,
        "close_preconditions": "验收通过 + 竣工回写 + spec 归档（D4 ② 后）",
    },
    "mainline": {
        "description": "单主线以不可变 tag 发版",
        "base_branch": "origin/<main>",
        "pr_target": "<main>",
        "status_labels": STATUS_LABELS_BY_TOPOLOGY["mainline"],
        "active_gates": ("D0", "D1", "D2", "D3", "D4", "D6", "D7"),
        "d5_enabled": False,
        "d6_enabled": True,
        "d7_enabled": True,
        "release_stage_active": True,
        "merge_preview_required": False,
        "uses_candidate": False,
        "uses_tags": True,
        "uses_prod_snapshot": True,
        "release_safety_invariants_active": True,
        "close_preconditions": "批次 + rc + D6 + 监控 + 快照 + 上线分拣",
    },
    "three-tier": {
        "description": "集成 → 候选 → 生产三层线",
        "base_branch": "origin/<集成>",
        "pr_target": "<集成>",
        "status_labels": STATUS_LABELS_BY_TOPOLOGY["three-tier"],
        "active_gates": ("D0", "D1", "D2", "D3", "D4", "D6", "D7"),
        "d5_enabled": False,
        "d6_enabled": True,
        "d7_enabled": True,
        "release_stage_active": True,
        "merge_preview_required": False,
        "uses_candidate": True,
        "uses_tags": True,
        "uses_prod_snapshot": True,
        "release_safety_invariants_active": True,
        "close_preconditions": "批次 + rc + D6 + 监控 + 快照（生产分支树 = tag + 祖先快照）+ 上线分拣",
    },
    "staging": {
        "description": "多单并发、按单预演合 staging",
        "base_branch": "origin/staging",
        "pr_target": "staging",
        "status_labels": STATUS_LABELS_BY_TOPOLOGY["staging"],
        "active_gates": ("D0", "D1", "D2", "D3", "D4", "D5", "D6", "D7"),
        "d5_enabled": True,
        "d6_enabled": True,
        "d7_enabled": True,
        "release_stage_active": True,
        "merge_preview_required": True,
        "uses_candidate": True,
        "uses_tags": True,
        "uses_prod_snapshot": True,
        "release_safety_invariants_active": True,
        "close_preconditions": "合入预演 + D5 + 批次/rc/D6 + 快照 + 上线分拣",
    },
}

# ── 2. 规则树预算与发现口径（Wave 1 全量内置布局）───────────────────────────

ALWAYS_READ_REFS: tuple[str, ...] = (
    "references/00-constitution.md",
    "references/10-stages.md",
    "references/15-records.md",
    "references/20-decisions.md",
)

CORE_BUDGETS: dict[str, tuple[int, int]] = {
    "references/00-constitution.md": (62, 2800),
    "references/10-stages.md": (110, 4500),
    "references/15-records.md": (110, 4500),
    "references/20-decisions.md": (110, 4500),
}

STANDARDS_MAX_CHARS: int = 5000
PLAYBOOK_MAX_CHARS: int = 3000

OTHER_RULE_BUDGETS: dict[str, int] = {
    "references/50-adapters/README.md": 3500,
    "references/README.md": 1800,
}

MAX_VISIBLE_LINE: int = 220
ALWAYS_READ_MAX: int = 16500

OWNER_CHECKS: dict[str, list[str]] = {
    "SKILL.md": ["开 spec 必读"],
    "references/00-constitution.md": [f"## L0-{i} " for i in range(1, 9)],
    "references/10-stages.md": ["### 澄清", "### 设计", "### 交付", "### 发布"],
    "references/15-records.md": [
        "获批依据",
        "预期交付",
        "四种载体",
        "原生关联",
        "替换式变更载体处置表",
        "观察式例外",
    ],
    "references/20-decisions.md": [f"## D{i} " for i in range(0, 8)] + ["## 交互卡片契约", "阻塞式", "Wave"],
    "references/25-standards/hive-critique.md": ["三拍节奏", "Critic Brief", "暂不做", "不冒充", "排除理由"],
    "references/25-standards/hive-delivery.md": ["交付宪章", "上下文工程师", "重画", "consult-arbiter.py", "wave-ready.py", "Park-and-Drain", "max_rewrites", "match-head-commit"],
    "references/25-standards/parent-issue.md": ["单内自治", "Wave", "subIssues", "blockedBy"],
    "references/25-standards/spec-governance.md": ["唯一权威顺序", "决定 owner 对账", "并行切分表四项阻断", "review-prep.py"],
    "references/25-standards/review-contract.md": ["文档检查", "Lane A", "Lane B", "review-prep.py", "需裁决", "Pre-existing", "重画"],
    "references/25-standards/split-planning.md": [
        "拆单三问",
        "1 项只归 1 单",
        "同波次写入面真互斥",
        "Wave 0 底座供给完备",
        "Wave 0 大体量可拆分",
        "单内自足验收闭环",
        "底座缺件熔断红线",
        "D3 改旧全组同步清点",
        "Execution Worker Brief",
    ],
    "references/50-adapters/README.md": ["只指向式契约", "交付拓扑", "scripts/adopt.py", "可执行资产升级闸"],
}

OWNER_SECTION_GUARDS: tuple[tuple[str, str, str, bool, str], ...] = (
    ("references/00-constitution.md", "## L0-7 ", "唯一推导", False, "L0-7 正文"),
    ("references/25-standards/review-contract.md", "## 六、", "已拍板决定不复审", True, "§六派审模板"),
)

EXTRA_DOC_FILES: tuple[str, ...] = (
    "AGENTS.md",
    "docs/changes/README.md",
    "docs/decisions/README.md",
    "docs/archive/v1/README.md",
)

TOP_REF_ENTRIES: tuple[str, ...] = (
    "references/00-constitution.md",
    "references/10-stages.md",
    "references/15-records.md",
    "references/20-decisions.md",
    "references/25-standards/",
    "references/30-playbooks/",
    "references/40-cases/",
    "references/50-adapters/",
    "references/README.md",
)

DEFAULT_RULE_PATHS: list[str] = ["SKILL.md", "references/"]
DEFAULT_RULE_EXCLUDE: list[str] = ["references/40-cases/", "references/README.md"]

EVAL_BASELINE_GAP_WARN: int = 5
SPECS_BACKLOG_MAX_ACTIVE: int = 3


def _read_utf8(path: _Path) -> str:
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def _strip_frontmatter(text: str) -> str:
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].rstrip("\r\n") != "---":
        return text
    for i in range(1, len(lines)):
        if lines[i].rstrip("\r\n") == "---":
            return "".join(lines[i + 1:])
    return text


def discover_active_rule_files(root: _Path) -> list[str]:
    """返回现行规则文件相对路径排序列表（排除 40-cases，保留 references/README.md）。"""
    root_path = _Path(root)
    files: list[str] = []
    if (root_path / "SKILL.md").is_file():
        files.append("SKILL.md")
    refs_dir = root_path / "references"
    if refs_dir.is_dir():
        for dp, _, fs in _os.walk(refs_dir):
            rel_dir = _Path(dp).relative_to(root_path).as_posix()
            if rel_dir == "references/40-cases" or rel_dir.startswith("references/40-cases/"):
                continue
            for name in fs:
                if not name.endswith(".md"):
                    continue
                if not (_Path(dp) / name).is_file():
                    continue
                rel = f"{rel_dir}/{name}"
                files.append(rel)
    return sorted(files)


def compute_rule_tree_fingerprint(root: _Path) -> dict[str, _Any]:
    """计算当前仓规则树指纹（纯文件口径，不含 git rev 探测）。"""
    root_path = _Path(root)
    always_read_chars = 0
    skill_path = root_path / "SKILL.md"
    if skill_path.is_file():
        always_read_chars += len(_strip_frontmatter(_read_utf8(skill_path)))
    for rel in ALWAYS_READ_REFS:
        ref_path = root_path / rel
        if ref_path.is_file():
            always_read_chars += len(_read_utf8(ref_path))

    active = discover_active_rule_files(root_path)
    hasher = _hashlib.sha256()
    total_chars = 0
    for rel in active:
        txt = _read_utf8(root_path / rel)
        total_chars += len(txt)
        hasher.update(rel.encode("utf-8") + b"\0" + txt.encode("utf-8") + b"\0")

    return {
        "always_read_chars": always_read_chars,
        "total_rule_chars": total_chars,
        "active_rule_file_count": len(active),
        "rule_tree_sha256": hasher.hexdigest(),
        "active_files": active,
    }
