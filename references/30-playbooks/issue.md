# Playbook: 续已有 issue（实施委托与整条交付）

> **示例非必须**：本页是参考走法；硬闸与记录以 L0–L2 为准。

- **适用**：点名执行 issue（「请做 `#N`」或 Wave 多选派工勾选）、请求落入某 open issue 获批范围且未合候选，或接管已认领工作。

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
2. **核 D0 并留痕（统筹者独占）**：按 [20-decisions](../20-decisions.md) D0 核逐单点名或 Wave 派工卡勾选授权，由统筹者将 [15-records](../15-records.md) §二 8 字段只追加写原 issue（D0 与阶段标签归统筹者独占，工蜂单内仅对 `#N` 只追加留证评论与开 PR）。
3. **派发隔离与 worktree**：按 [worktree](worktree.md) 开 `issue/<N>` 与 `issue-<N>`；开成=无人做，撞锁停。
   - 派发施工工蜂时，按 [split-planning](../25-standards/split-planning.md) 仅喂 `Execution Worker Brief` 与冻结契约/独占路径，工蜂停在 `SKILL.md` 短路守卫、**100% 禁作流程加载 `spec-governance`/`change-protocol`/`hive-critique`**（编辑规则目标不授流程权）；
   - 若改旧规则触发组件 3，由统筹者归责于 D4 ①a 前产出 `--draft` `manifest.json`、D4 ② 前做 `manifest-only` 钉扎（大单写盘派短命独立子 Agent 隔离执行）。
4. **影响分析**：用业务词/符号查源码、diff、测试（核调用方与分母）及同仓派生文档/契约产物（防漏改裂变 PR）。
5. **实现、原生关联与 D4**：按 `delivery` 拓扑定 PR 目标（`none`/`mainline` 回 `<main>`；`three-tier` 回 `<集成>`，单内多 PR 先合 `issue/<N>` 再 PR 回 `<集成>`；`staging` 先回 `issue/<N>` 后走 D5 合 `staging`），逐份走 D4 与 [review-contract](../25-standards/review-contract.md)；
   - 工蜂仅在自身 worktree 提交、向 `#N` 只追加验证评论并建 PR（写「关联 issue：#N」禁自动关单词）；废除运行期手改 PR 表与父单表，按 [15-records](../15-records.md) §三 核原生关联（[parent-issue](../25-standards/parent-issue.md) §二）后摆 D4 ①a 卡，合后由统筹者同轮追加 merge SHA 评论与阶段标；中间子 PR 回写口径见 [10-stages](../10-stages.md) 交付段。
   - **单单多 PR**：开工亮全单 PR 地图，同类前置文档合单 PR 不裂变，代码尽早建 PR；前置修订合入后代码须同步基线复核再进 D4（进度表与性质标注见 D4）。
6. **验收与回写**：在 `issue/<N>` 按获批 spec 验收贴证，核四类、竣工回写与归档（[10-stages](../10-stages.md)、[15-records](../15-records.md) §四；多单总核销与共享 spec 延迟归档见 `parent-issue` §四）；冻结盘点表仅交付表内行。
7. **预演与 D5（仅 `staging` 线）**：合当前 staging 入 issue 或预演分支真 merge 树验收；过后摆 D5，确认后**真 merge（不 squash）**，同轮按 `15-records` §三向子单追加分拣提交评论、确认换「待上线」并冻结分支。有发布流见 [release](../25-standards/release.md)。

## 三、常见坑与关联闸口

- **坑**：拿 `open` 当无人认领双写；spec 合后或 Wave 仅勾选部分子单时跨单开工；把父单/PR/锁/审过当委托；工蜂越界改父单/他单/标签/控制态或加载方案元治理；漏写「关联 issue」致孤儿 PR；PR 合进 issue 即报完漏四类/回写/预演/D5；squash 丢来源。
- **指针**：D0/D4/D5（[20-decisions](../20-decisions.md)）、[10-stages](../10-stages.md) §三、[15-records](../15-records.md) §一–§四、[split-planning](../25-standards/split-planning.md)、[release](../25-standards/release.md#一发布安全不变式永久生效全拓扑无例外)。
