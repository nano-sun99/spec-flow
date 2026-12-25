# Playbook: 新需求开 spec（含成熟度与拆分）

> **示例非必须**：参考走法，不增格式闸或审批段；闸口见 L0–L2 与 [spec-governance](../25-standards/spec-governance.md)。

- **适用**：经入口问询选开 spec（命中多端/承重规则/外部契约/不可逆红线或需多方案取舍）；既有 issue 不从本页开场。凡出 Spec/ADR 必保 D2 + D4 双审。

## 一、从澄清到终稿（同文件、同 PR）

骨架、寻优、终稿是同文件成熟度，非多道正式审批。

1. **澄清**：先核原话/事实/获批材料，已有或按 L0-7 可唯一推导直引；仅对承重缺口按 [20-decisions](../20-decisions.md#交互卡片契约) 发业务选项卡。
2. **D1 亮硬前提与定范围**：亮明改变代价极高的硬前提（如大致量级、核心契约、防腐边界，不提前塞优化细节），列目标/范围/非目标/验收/页面/拆分初态（默认 `N=1` 零举证，拟拆 `N≥2` 见 [split-planning](../25-standards/split-planning.md)）/观察式例外/承重未知与**反熵增三问初稿**（[10-stages](../10-stages.md)）；跨切面附 seed 与口径（[spec-governance](../25-standards/spec-governance.md) §二）。
3. **主笔单目标初稿**：按 [worktree](worktree.md) 开 `spec/<slug>` 独立工作区（或承接 `design/<slug>`），先画通业务闭环、4 列决定表、异常路径与最少正文；仅触发组件 1/2/3 时补齐（中途按 `spec-governance` §五原位升格，不重编 ID）。跨切面先 seed 后视图。
4. **对照与方案寻优（追上限）**：
   - 有页面等设计稿入分支/PR 留 SHA（[ui-handoff](../25-standards/ui-handoff.md)）沿行为核角色/状态/权限/接口；无页面用最便宜可判材料；均用 1 个可推翻方案的具体业务例子沿真实读写路径核对。
   - 初稿完后跑 `scripts/review-prep.py --spec-only --spec-file <draft>`（已提交可传 `--kind spec --base <ref>`）产简报，按 [hive-critique](../25-standards/hive-critique.md) 派 `1–2` 只读 `Critic` 聚焦性能/架构/防腐寻优（无寻优空间小 Spec 标因跳过），Arbiter 三出口收敛附追踪表；**0 占 R1–R3 不冒充 D2 选审**。
5. **终稿与送审（D2→D3→D0）**：回写三问终稿、异常/迁移/回滚、拟拆 `N≥2` 过拆单三问并在同 PR 补冻结契约与切分表（默认 `N=1` 零举证，见 [split-planning](../25-standards/split-planning.md)）及触发组件（组件 3 走 [change-protocol](../25-standards/change-protocol.md)）
   → 跑 `review-prep.py --kind spec --base <ref>`（未提交草稿用 `--spec-only --spec-file`）与文档检查 → D2 选审（已寻优常规 Spec 默认推荐轻审）→ D3 合并建单（多单建父子单，见 [parent-issue](../25-standards/parent-issue.md)）→ **停等 D0 委托**。

## 二、拆分与 DoR

- **拆分与父单**：开 spec 过 D1/D2 必读 [split-planning](../25-standards/split-planning.md) §一–§三（默认 `N=1` 零举证、`N≥2` 拆单三问与四项阻断、Wave 0 与 One-Shot 唯一正文）；产出 `N≥2` 单必读 [parent-issue](../25-standards/parent-issue.md) §一–§四；改冻结正文回 D3/D2。
- **DoR 与坑**：形式不限，须无悬空承重项、来源可核、验收可执行、治理合规。**坑**：未答推荐当范围；方案确认或寻优通过当 D2 选审/合并/委托（L0-5）；CLI/报表误判页面；盘点留实施展开；直改冻结 spec；漏三问或单文档强套覆盖图；已决定拆多单却拖到 D3 后补拆或拿单单分多 PR 当真并行（拆单细则坑见 `split-planning`）。

## 三、关联闸口（指针）

- 硬闸与阶段：D1/D2/D3/D0（[20-decisions](../20-decisions.md)）、[10-stages](../10-stages.md) 澄清/设计/§三、[worktree](worktree.md)、[15-records](../15-records.md) §一–§二、[spec-governance](../25-standards/spec-governance.md)、[hive-critique](../25-standards/hive-critique.md)、[review-contract](../25-standards/review-contract.md)。
