# Playbook: 新需求开 spec（含成熟度与拆分）

> **示例非必须**：参考走法，不增格式闸或审批段；闸口见 L0–L2 与 [spec-governance](../25-standards/spec-governance.md)。

- **适用**：需先设计的新需求（多端/承重规则/外部契约/不可逆）或用户选开 spec，及按两段时机评估拆分；既有 issue 不从本页开场。

## 一、从澄清到终稿（同文件、同 PR）

骨架、打靶、终稿是同文件成熟度，非多道正式审批。

1. **澄清**：先核原话/事实/获批材料，已有或按 L0-7 可唯一推导直引；仅对承重缺口按 [20-decisions](../20-decisions.md#交互卡片契约) 发业务选项卡。
2. **D1 亮硬前提与定范围**：亮明改变代价极高的硬前提（如大致量级、核心契约、防腐边界，不提前塞优化细节），列目标/范围/非目标/验收/页面/拆分初态（仅初判，不豁免 D2 复核，见 [split-planning](../25-standards/split-planning.md)）/观察式例外/承重未知与**反熵增三问初稿**（[10-stages](../10-stages.md)）；跨切面附 seed 与口径（[spec-governance](../25-standards/spec-governance.md) §二）。
3. **主笔单目标初稿**：按 [worktree](worktree.md) 开 `spec/<slug>` 独立工作区（或承接 `design/<slug>`），先画通业务闭环、4 列决定表、异常路径与最少正文；仅触发组件 1/2/3 时补齐（中途按 `spec-governance` §五原位升格，不重编 ID）。跨切面先 seed 后视图。
4. **对照与自动蜂群盲审打靶**：
   - 有页面等设计稿入分支/PR 留 SHA（[ui-handoff](../25-standards/ui-handoff.md)）沿行为核角色/状态/权限/接口；无页面用最便宜可判材料；均用 1 个可推翻方案的具体业务例子沿真实读写路径核对。
   - 初稿完后按 [hive-critique](../25-standards/hive-critique.md) 自动动态启动零历史上下文只读蜂群盲审打靶（无固定清单），Arbiter 将发现全收束为「本期改 / 砍简 / 暂不做+阈值」并附追踪表；**打靶 0 占 R1–R3 且绝不冒充或跳过 D2 选审**。
5. **终稿与送审（D2→D3→D0）**：回写三问终稿、异常/迁移/回滚、必过 D2 体量复核（补冻结契约与并行切分表，或写明 `N=1` 免拆举证，见 [split-planning](../25-standards/split-planning.md)）及触发组件（组件 3 走 [change-protocol](../25-standards/change-protocol.md)）→ 文档检查 → D2 选审 → D3 合并一步建单（多单建父子单，见 [parent-issue](../25-standards/parent-issue.md)）→ **停等 D0 委托**。

## 二、拆分与 DoR

- **拆分与父单**：开 spec 过 D1/D2 必读 [split-planning](../25-standards/split-planning.md) §一–§三（两段时机、D2 体量复核与免拆举证、四项阻断、Wave 0 与 One-Shot 唯一正文）；产出 `N≥2` 单必读 [parent-issue](../25-standards/parent-issue.md) §一–§四；改冻结正文回 D3/D2。
- **DoR 与坑**：形式不限，须无悬空承重项、来源可核、验收可执行、治理合规。**坑**：未答推荐当范围；方案确认或打靶通过当 D2 选审/合并/委托（L0-5）；CLI/报表误判页面；盘点留实施展开；直改冻结 spec；漏三问或单文档强套覆盖图；把业务「一起做完」错译为工程不拆单、借 D1 初判跳过 D2 体量复核（拆单细则坑见 `split-planning`）。

## 三、关联闸口（指针）

- 硬闸与阶段：D1/D2/D3/D0（[20-decisions](../20-decisions.md)）、[10-stages](../10-stages.md) 澄清/设计/§三、[worktree](worktree.md)、[15-records](../15-records.md) §一–§二、[spec-governance](../25-standards/spec-governance.md)、[hive-critique](../25-standards/hive-critique.md)、[review-contract](../25-standards/review-contract.md)。
