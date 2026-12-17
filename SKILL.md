---
name: spec-flow
description: "Use when 用户提出值得先设计的复杂需求、要求实施既有 issue（如请做 #N）、接续未完成规格或 PR，或要求应用、更新项目的 spec-flow 接入。"
---

# spec-flow

- **定位**：决策环境，非流程编译器。四层知识（必读核 → 领域硬规范 → 操作走法 → 案例）按事实与 `delivery` 拓扑自选路径。
- **硬闸**：D0–D7（[20-decisions](references/20-decisions.md)）+ L0-1 不可逆 + L0-7 承重缺口；澄清自主完成，禁查、读、调用或推荐安装 `grill-me`/`grilling`/`grilling-cards`/`brainstorming`/`writing-plans` 等外部技能。

## 运行循环

先核用户原话、项目事实、获批材料与分支/issue/锁；示例非本项目决定。执行前核写入对象（导出源只读），实际产出才报成功；已有委托直入交付段。

|本轮任务|下一步|
|---|---|
|只读检查/核既有结果/设计对照|核完直接交付结束，不写入或安装|
|完善现稿，仅缺单个承重决定|发业务选项卡问该项，答后回写；选范围不授权写入|
|明确小改或已有实施委托|一句说明改动面后执行验证；替换式变更走 [change-protocol](references/25-standards/change-protocol.md)|
|新需求不平凡、触不可逆或问超 3 次|按 [交互卡片契约](references/20-decisions.md#交互卡片契约) 发计划卡；确认不代实施委托|

## 场景路由矩阵（一跳）

读序：L0→L1→L2 必读；**开 spec 必读 `split-planning`（`N≥2` 必读 `parent-issue`）**；按场景加读对应规范与走法；异常查 L4。

| 任务场景 | 必读 / 按需入口 |
|---|---|
| 1. 每次必读核 | [地图](references/README.md) · L0 [00-constitution](references/00-constitution.md) → L1 [10-stages](references/10-stages.md) · [15-records](references/15-records.md) → L2 [20-decisions](references/20-decisions.md) |
| 2. 开 spec（D1–D3） | [spec-governance](references/25-standards/spec-governance.md) · [split-planning](references/25-standards/split-planning.md) · `N≥2` [parent-issue](references/25-standards/parent-issue.md) · 页面 [ui-handoff](references/25-standards/ui-handoff.md) · 走法 [new-spec](references/30-playbooks/new-spec.md) · [worktree](references/30-playbooks/worktree.md) |
| 3. 交付/审核/改旧/发布/ADR | [review-contract](references/25-standards/review-contract.md) · [change-protocol](references/25-standards/change-protocol.md) · [labels](references/25-standards/labels.md) · [release](references/25-standards/release.md)（按 `delivery`；安全不变式永生效）· [adr](references/25-standards/adr.md) · 走法 [issue](references/30-playbooks/issue.md) · [direct](references/30-playbooks/direct.md) |
| 4. 项目接入/升级 | [50-adapters/README](references/50-adapters/README.md)（单块 9 行档案与 `scripts/adopt.py`） |
| 5. 异常/缺落点 | [40-cases/INDEX](references/40-cases/INDEX.md)（27 条案例，只叙述提议，非授权） |

## 异常协议与重读

- 先查 L0–L2、领域规范、走法/案例与事实（`file:line`、diff、锁、证据）；可逆无决策用安全默认并报告；不可逆/无默认/多 owner/承重缺口按 L0-7 停并给 2–3 选项与推荐。
- 卡回执见 [交互卡片契约](references/20-decisions.md#交互卡片契约)；失败/崩溃按 L0-4 停报。不可逆前重读 L0-1 与当次卡；压缩后重读铁律。改行为或现新失败模式才写案例；铁律只提议替换或合并（L0-8）。
