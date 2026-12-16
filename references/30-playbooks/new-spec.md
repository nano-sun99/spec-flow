# Playbook: 新需求开 spec（含成熟度与拆分）

> **示例非必须**：参考走法，不增格式闸或审批段；闸口见 L0–L2 与 [25-spec-governance](../25-spec-governance.md)。

- **适用**：需先设计的新需求（多端/承重规则/外部契约/不可逆）或用户选开 spec，及按两段时机评估拆分；既有 issue 不从本页开场。

## 一、从澄清到终稿（同文件、同 PR）

骨架、对照、终稿是同文件成熟度，非三道审批或三次派审。

1. **澄清**：先核原话/事实/获批材料，已有或按 L0-7 可唯一推导直引；仅对承重缺口按 [20-decisions](../20-decisions.md#交互卡片契约) 发业务选项卡。
2. **定范围（D1）**：列目标/范围/非目标/验收/页面/拆分初态（不拆、拆子 spec 或单 spec 待 D2 定切分）/观察式例外/承重未知与**反熵增三问初稿**（[10-stages](../10-stages.md)）；跨切面附 seed 与枚举口径（[25-spec-governance](../25-spec-governance.md) §二）。
3. **骨架**：按 [worktree](worktree.md) 开 `spec/<slug>` 独立工作区（或承接 `design/<slug>`），按精简底座起草 4 列决定表与最少正文；仅触发组件 1/2/3 时补齐（中途按 `25-spec-governance` §五原位升格，不重编 ID）。跨切面先 seed 后视图。
4. **对照**：有页面等设计稿入分支/PR 留 SHA（[ui-handoff](ui-handoff.md)）沿行为核角色/状态/权限/接口；无页面用最便宜可判材料（命令/输入输出/退出码/决策表）；均用 1 个可推翻方案的具体业务例子沿真实读写路径核对。
5. **终稿与送审（D2→D3→D0）**：回写三问终稿、异常/迁移/回滚、命中大体量/多正交面信号时同 PR 补冻结共享契约与并行切分表（[split-planning](split-planning.md)）及触发组件（组件 3 走 [change-protocol](change-protocol.md)）→ 文档检查 → D2 选审 → D3 合并一步建单（多单建父子单，见 [parent-issue](parent-issue.md)）→ **停等 D0 委托**。

## 二、拆分与 DoR

- **按可验收成果拆**（不按行数、目录、会话长或机械 Phase 0→N 横切）；两段拆分时机、默认单 spec 拆多单、D3 后补拆与 D3 改旧全组刷新、1 项只归 1 单、粗桶拆细与巨文件三选一、同波写入面互斥、Wave 0 底座供给完备、大体量拆分与缺件熔断、One-Shot 验收自证、
  - 汇总文档单双轨与全串行举证唯一规范正文见 [split-planning](split-planning.md) §一–§三，父单治理见 [parent-issue](parent-issue.md) §一–§四；改冻结正文回 D3/D2。
- **DoR 与坑**：形式不限，须无悬空承重项、来源可核、验收可执行、治理合规。**坑**：未答推荐当范围；方案确认当送审/合并/委托（L0-5）；CLI/报表误判页面；盘点留实施展开；直改冻结 spec；漏三问或单文档强套覆盖图；D1 未齐盲拍不拆致 D3 后返工；盘点表写区间归属或双表打架；
  - 用虚拟业务词冒充写入路径致同波抢文件；在子单挂依赖同波他单的验收或把需验 as-built 的汇总文档单错放 Wave 1；Wave 0 只按自身最小页配齐缺下游组件/Token/DTO，或 Wave 1 在业务目录私造替代基础件，或把跨端重型 Wave 0 / 全仓机械脚手架硬塞 1 张巨单拖慢全组与稀释审核。

## 三、关联闸口（指针）

- 硬闸与阶段：D1/D2/D3/D0（[20-decisions](../20-decisions.md)）、[10-stages](../10-stages.md) 澄清/设计/§三、[worktree](worktree.md)、[15-records](../15-records.md) #2、[25-spec-governance](../25-spec-governance.md)、[26-review-contract](../26-review-contract.md)。
