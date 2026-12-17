# 阶段合同（L1）

> 「什么算完成」唯一正文，不规定段内步骤。对外两段：澄清+设计=方案期，交付+发布=实施期。
> 口径以本页、[00-constitution](00-constitution.md)、[15-records](15-records.md)、[20-decisions](20-decisions.md) 及 `25-standards/` 规范为准。

## 一、核心术语

| 术语 | 定义 |
|---|---|
| 四类 | spec、实现/必要测试、配套文档、必要依赖 |
| 页面 | 仅可交互 GUI；CLI/报表/接口不算（见 [ui-handoff](25-standards/ui-handoff.md)） |
| `delivery` 拓扑 | 档案声明 `none`/`mainline`/`three-tier`/`staging`，定基线、阶段标与 D5/D6（[50-adapters](50-adapters/README.md)） |
| 交接区 | issue「spec-flow 交接」区或等价字段；无单由任务 PR 承接 |
| 授权方式 | `issue-direct`（点名 `#N`）；`same-window-handoff`（交接报告紧接闭集词）；`takeover`（接管） |
| 反熵增三问 | 开 spec 必填：① 重叠盘点；② 减法清单（无写因）；③ 现状真身落点（无写因） |
| 竣工回写 | 交付出口按实装同步唯一现状文档并核销减法（未清转遗留须用户确认） |

> 发布术语/三判据见 [release](25-standards/release.md)；治理与审核见 [spec-governance](25-standards/spec-governance.md)、[review-contract](25-standards/review-contract.md)。

## 二、四段合同

### 澄清

- **目标**：把需求变成可判范围、验收与约束。
- **完成（全真）**
  - 改法/能力具体到可否决；范围、非目标与可判验收齐备；承重未知闭合。
  - 开 spec：定页面/拆分初态（[split-planning](25-standards/split-planning.md)）/例外与反熵增三问初稿；跨切面按 [spec-governance](25-standards/spec-governance.md) §二 交 seed 与口径。
  - 入口已判报（可按 L0-6 否决）。直接干免 D1/盘点表/三问，说明改动面直进交付。
- **证据**：需求摘要、验收、决定及来源（[15-records](15-records.md) #2）；开 spec 含三问初稿与 seed/口径（有追问才记问答）。
- **出口**：开 spec 经 D1 进设计；直接干说明改动面进交付。

### 设计

- **目标**：把方案变成可执行 spec。
- **完成（全真）**
  - 方案/备选/代价、三问终稿、验收（正常/异常/边界/回归）、依赖与 DB 齐备；行为含触发/响应/失败/空态。
  - 承重一致且经可推翻例子核过（未核标明）；迁移/回滚/兼容/契约与 ADR 取代链（[adr](25-standards/adr.md)）一致；D2 过体量复核与切分/免拆举证（[split-planning](25-standards/split-planning.md)）。
  - 治理合规（[spec-governance](25-standards/spec-governance.md)）：守底座并按事实触发组件 1–3（组件 3 走 [change-protocol](25-standards/change-protocol.md)）。
  - 审修按 D2 与 [review-contract](25-standards/review-contract.md) 完成；文档检查跑绿（本 diff 红已修）。
- **证据**：spec（三问终稿）、决定表、盘点表对账、体量复核/免拆举证、例子、manifest（如触发）、审修、文档检查。
- **出口**：D3 合并 + 建单（`N≥2` 建父单，[parent-issue](25-standards/parent-issue.md)）+ 停等 D0 委托。

### 交付

- **目标**：把实现变成可验收 PR/分支。
- **完成（按形态全真）**
  - 有单：分支验收与四类齐（或不适用及因）；`staging` 另须合入预演绿且无未合 PR。
  - 无单（直接干）：可判验收通过（有测试环境先部署 PR 分支，无写因）。
  - 有冻结盘点表仅交付表内行；表外新增按 `spec-governance` §二路由。
  - **竣工回写（开 spec）**：整单出口前按实装同步现状与核销减法（中间子 PR 只核本 PR；页面/归档/多单核销分见 `ui-handoff`、`15-records` §五、`parent-issue` §四）。
  - **竣工回写（直接干）**：纯内部小改免文书税；改对外行为/命令/架构/接口/README 于 `D4 ②` 前同步现状 owner。
  - `delivery ≠ none` 须候选就绪且四类齐，`none` 验收回写完即关单；文档改跑文档检查，替换变更走 `change-protocol`。
- **证据**：PR、验收、四类、回写、预演（`staging`）、锁、审修、文档检查、表行/manifest。
- **出口**：合 staging（D5）/PR 合并（D4）/无发布义务关单。

### 发布

- **目标**：把候选变可复现生产版（`delivery = none` 跳过本段；仍永久守 [release](25-standards/release.md#一发布安全不变式永久生效全拓扑无例外) 5 不变式）。
- **完成与出口**：依 `delivery` 按 [release](25-standards/release.md) 过批次/rc/D6/监控/快照，生产验证+快照+分拣后关单；异常按 L0-4/D7 停报。

## 三、工作区与交付前置

- **独立 worktree**：仓内写入在独立 worktree 完成，禁改主检出或脏区叠改；仅用户当场明示「直接改/不开 worktree」豁免记因（并行锁仍执行）。
- **锁键与命名**：`issue/<N>`（`issue-<N>`）撞锁停不双写；设计 `design/<slug>`（带单号 `design/<N>-<slug>`，不占 `issue/<N>`）；spec `spec/<slug>`；直接干 `task/<slug>`；批次修 `fix/<N>-<slug>`/`fix/<slug>`；hotfix `hotfix/<tag>-<slug>`。
- **起点与目标**：依 `delivery` 取远端基线并 PR 回对应开发线（`none`/`mainline` → `origin/<main>`、`three-tier` → `origin/<集成>`、`staging` → `origin/staging`；不明按 L0-7 问）。
- **发布不变式**：全拓扑永久守 [release](25-standards/release.md#一发布安全不变式永久生效全拓扑无例外)，违者属 L0-1。

## 四、入口与跳过

- 新需求进澄清；获批 spec 单进交付；直接干进澄清或交付（跳设计）；hotfix 进交付按 D4 合回。
- 入口由 agent 判报，用户按 L0-6 否决；跳过不免目标段完成条件；段间无定序，返修标准不降。
