# Playbook: 续已有 issue（实施委托与整条交付）

> **示例非必须**：本页是参考走法；硬闸与记录以 L0–L2 为准。

- **适用**：点名执行 issue（「请做 `#N`」）、请求落入某 open issue 获批范围且未合入候选，或接管已认领工作。

## 一、落点判定

先查分支名、PR「关联 issue：#N」、commit `(#N)`、交接区、worktree 锁与发布记录再推荐：

|事实|归属|
|---|---|
|落入某 open issue 获批范围且分支未合候选|续该 issue 分支|
|命中多单|列候选交用户选|
|无命中且边界清楚|直接干，开 `task/<slug>`|
|无命中且需独立验收/设计|开新 issue，必要时先开 spec|
|已合入候选或已关单|不续；走 `fix/<N>-<slug>`/`fix/<slug>` 或新单|

## 二、参考走法

1. **对表远端**：`git fetch`、`git status -sb`、`gh issue view N`；核 `open`、获批 spec 版本、范围、标签与锁。
2. **核 D0 并留痕**：按 [20-decisions](../20-decisions.md) D0 核授权，将 [15-records](../15-records.md) §二 8 字段只追加写原 issue。
3. **认领 worktree**：按 [worktree](worktree.md) 开 `issue/<N>` 与 `issue-<N>`；开成=无人做，撞锁停；与项目角色/worktree 规矩冲突先停报（L0-7），禁私建多份自创 worktree。
4. **影响分析**：用业务词/符号查源码、diff、测试（核调用方与分母）及同仓派生文档/契约产物（防漏改裂变 PR）。
5. **实现与 D4**：按 `delivery` 拓扑定 PR 目标（`none`/`mainline` 回 `<main>`；`three-tier` 回 `<集成>`，单内多 PR 先合 `issue/<N>` 再 PR 回 `<集成>`；`staging` 先回 `issue/<N>` 后走 D5 合 `staging`），逐份走 D4 与 [review-contract](../25-standards/review-contract.md)；
   - 按 [15-records](../15-records.md) §三执行 PR 双向挂载（写「关联 issue：#N」禁自动关单词，同步登原单 PR 表与父单表，见 [parent-issue](../25-standards/parent-issue.md) §二）与合后同轮回写 merge SHA/阶段标；中间子 PR 回写口径见 [10-stages](../10-stages.md) 交付段。
   - **单单多 PR**（如前置契约+代码）：开工亮全单 PR 地图，同类前置文档合单 PR 不裂变，代码尽早建 PR；前置修订合入后代码须同步基线复核再进 D4（进度表与性质标注见 D4）。
6. **验收与回写**：在 `issue/<N>` 按获批 spec 验收贴证，核四类、竣工回写与归档（[10-stages](../10-stages.md)、[15-records](../15-records.md) §五；多单总核销与共享 spec 延迟归档见 `parent-issue` §四）；冻结盘点表仅交付表内行。
7. **预演与 D5（仅 `staging` 线）**：合当前 staging 入 issue 或预演分支真 merge 树验收；过后摆 D5，确认后**真 merge（不 squash）**，同轮按 `15-records` §三回写分拣提交至子单/父单、确认换「待上线」并冻结分支。有发布流（`mainline`/`three-tier`/`staging`）见 [release](../25-standards/release.md)。

## 三、常见坑与关联闸口

- **坑**：拿 `open` 当无人认领双写；spec 合后未获 D0 开工；把父单/PR/锁/审过当委托；同类前置文档裂变多 PR 耗尽耐心致代码裸合；只写 PR 侧「关联 issue」漏挂回 issue/父单表致孤儿 PR，或合完 PR/上线漏回写 commit 与阶段标；PR 合进 issue 即报完漏四类/回写/预演/D5；跨单修复 PR 漏登父单或子单提前归档共享 spec；squash 丢来源；把标签当状态机盖冲突。
- **指针**：D0/D4/D5（[20-decisions](../20-decisions.md)）、[10-stages](../10-stages.md) §三、[15-records](../15-records.md) §一–§五、[release](../25-standards/release.md#一发布安全不变式永久生效全拓扑无例外)。
