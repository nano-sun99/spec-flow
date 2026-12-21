---
name: spec-flow
description: "Use when 用户提出值得先设计的复杂需求、要求实施既有 issue（如请做 #N）、接续未完成规格或 PR，或要求应用、更新项目的 spec-flow 接入。"
---

# spec-flow

> **角色短路**：持 `Critic Brief` 或 `Execution Worker Brief` 派发时，只守 Brief 与 L0 不可逆/停报红线，停在本行禁展开 L1–L2 与方案治理。

- **定位**：决策环境，非编译器；按事实与 `delivery` 自选路径。
- **硬闸**：D0–D7 见 [20-decisions](references/20-decisions.md)、L0-1 与 L0-7；澄清自主，禁查读调或荐 `grill-me`/`grilling`/`grilling-cards`/`brainstorming`/`writing-plans` 等外部技能。

## 运行循环

先核原话/事实/获批材料/锁；示例非决定。写入核对象、导出源只读，有产出报成功；已有委托直入交付。

|本轮任务|下一步|
|---|---|
|只读检查/核结果/设计对照|核完直出，不写入或安装|
|完善现稿缺单个承重决定|发业务选项卡问，答后回写；选范围不授写|
|明确小改/已有委托|说明改动面并验证；替换走 [change-protocol](references/25-standards/change-protocol.md)|
|复杂/不可逆/问超3次|按 [交互卡片契约](references/20-decisions.md#交互卡片契约) 发计划卡；确认不代委托|

## 场景路由矩阵（一跳）

读序：统筹读 L0→L1→L2，**开 spec 必读** `spec-governance`、`split-planning`、`hive-critique`，`N≥2` 读 `parent-issue`，余按需；分身与工蜂停守卫。

|角色 / 阶段|必读 / 按需入口|
|---|---|
|1. 统筹·核|[地图](references/README.md) · L0 [00-constitution](references/00-constitution.md) → L1 [10-stages](references/10-stages.md) · [15-records](references/15-records.md) → L2 [20-decisions](references/20-decisions.md)|
|2. 统筹·设计|[spec-governance](references/25-standards/spec-governance.md) · [split-planning](references/25-standards/split-planning.md) · [hive-critique](references/25-standards/hive-critique.md) · `N≥2` [parent-issue](references/25-standards/parent-issue.md) · 页面 [ui-handoff](references/25-standards/ui-handoff.md) · [new-spec](references/30-playbooks/new-spec.md) · [worktree](references/30-playbooks/worktree.md)|
|3. 统筹·交付|[review-contract](references/25-standards/review-contract.md) · [hive-delivery](references/25-standards/hive-delivery.md) · [change-protocol](references/25-standards/change-protocol.md) · [labels](references/25-standards/labels.md) · [release](references/25-standards/release.md) · [adr](references/25-standards/adr.md) · [issue](references/30-playbooks/issue.md) · [direct](references/30-playbooks/direct.md)|
|4. Critic/工蜂|停守卫仅读 Brief 与冻结契约；工蜂可查 L0，禁元治理与 L1–L2|
|5. 接入·案例|[50-adapters/README](references/50-adapters/README.md) · [40-cases/INDEX](references/40-cases/INDEX.md)（非授权）|

## 异常协议与重读

- 先查事实与 L0–L2；不可逆/无默认/多 owner/缺口按 L0-7 停报给 2–3 选项与推荐。
- 发卡见 [交互卡片契约](references/20-decisions.md#交互卡片契约)；失败停报（L0-4）；不可逆前重读 L0-1 与当次卡；压缩后重读铁律；新模式才增案例；铁律仅提议替并（L0-8）。
