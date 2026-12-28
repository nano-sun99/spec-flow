# 阶段合同（L1）

> 「什么算完成」唯一正文，不规定步骤。澄清+设计=方案期，交付+发布=实施期；口径见本页、L0–L2 与 `25-standards/`。

## 一、核心术语

| 术语 | 定义 |
|---|---|
| 四类 | spec、实现/测试、配套文档、必要依赖 |
| 页面 | 仅交互 GUI；CLI/报表/接口不算，见 [ui-handoff](25-standards/ui-handoff.md) |
| `delivery` | `none`/`mainline`/`three-tier`/`staging`，定基线、标签与 D5/D6，见 [50-adapters](50-adapters/README.md) |
| 交接区 | issue「spec-flow 交接」区或等价字段；无单由任务 PR 承接 |
| 授权方式 | `issue-direct` 点名 `#N`、`wave-dispatch` Wave 卡逐单勾选、`takeover` 接管 |
| 反熵增三问 | 开 spec 必填：① 重叠盘点；② 减法清单；③ 现状真身落点，无写因 |
| 竣工回写 | 出口按实装同步唯一现状并核销减法，未清转遗留须确认 |

## 二、四段合同

### 澄清

- **目标**：将需求转为可判范围、验收与约束。
- **完成（全真）**
  - 改法可否决；范围、非目标与可判验收齐；承重未知闭合。
  - 开 spec 定页面、拆分初态见 [split-planning](25-standards/split-planning.md)、例外与三问初稿；跨切面按 [spec-governance](25-standards/spec-governance.md) 交 seed 与口径。
  - 未明示形态问直接开工/开 Spec，明示小改直入 [direct](30-playbooks/direct.md)（免 D1/盘点/三问）。
- **证据**：摘要、验收、决定及来源见 [15-records](15-records.md) §一；开 spec 含三问初稿与 seed 口径，有追问记问答。
- **出口**：开 spec 经 D1 进设计；直接干说明改动面进交付。

### 设计

- **目标**：将方案定为可执行 spec。
- **完成（全真）**
  - 方案/备选/代价、三问终稿、正常/异常/边界/回归验收、依赖与 DB 齐；行为含触发/响应/失败/空态。
  - 承重一致且经例子核过，未核标明；迁移/回滚/兼容与 [adr](25-standards/adr.md) 取代链一致；按 [hive-critique](25-standards/hive-critique.md) 走「D1 前提 → 初稿 → 方案寻优 → D2 选审」，0 占 R1–R3；`N≥2` 过 `split-planning` 拆单三问与四阻断。
  - 治理按 `spec-governance` 触发组件 1–3，组件 3 走 [change-protocol](25-standards/change-protocol.md)；按 D2 与 [review-contract](25-standards/review-contract.md) 审修且前置检查绿。
- **证据**：含三问终稿与寻优表的 spec、决定表、盘点对账、`N≥2` 切分表、例子、manifest、审修与前置检查。
- **出口**：D3 合并、建单（`N≥2` 按 [parent-issue](25-standards/parent-issue.md) 建父单）停等 D0 委托。

### 交付

- **目标**：将实现交为可验收 PR 或分支。
- **完成（按形态全真）**
  - 有单：分支验收与四类齐，不适用写因；`staging` 另须合入预演绿且无未合 PR。
  - 直接干：可判验收通过，有测试环境先部署验收，无写因。
  - 冻结盘点表仅交表内行；表外新增按 `spec-governance` 路由。
  - **竣工回写·开 spec**：出口同步现状并核销减法，中间子 PR 只核本 PR；页面/归档/总核销见 `ui-handoff`、[15-records](15-records.md) §四、`parent-issue`。
  - **竣工回写·直接干**：内部小改免文书税；改对外行为/命令/架构/接口/README 于 D4 ② 前同步现状 owner，无需更新写说明。
  - `delivery ≠ none` 须候选就绪且四类齐，`none` 验收回写完关单；文档改跑检查，替换走 `change-protocol`。
- **证据**：PR、验收、四类、回写、`staging` 预演、锁、审修、检查、表行/manifest。
- **出口**：合 staging（D5）、PR 合并（D4）或无发布义务关单。

### 发布

- **目标**：候选变可复现生产版；`delivery = none` 跳过但守 `release` 5 不变式。
- **完成与出口**：依 `delivery` 按 `release` 过批次/rc/D6/监控/快照，验证分拣后关单；异常按 L0-4 或 D7 停报。

## 三、工作区与交付前置

- **独立 worktree**：写入在独立 worktree 完成，禁改主检出或脏区叠改；用户明示直改豁免记因，锁仍执行。
- **工作树根（`<wt根>`）**：默认 `<项目根>/.worktrees/`，禁在项目同级散建 `<仓库>-wt-*`；优先级为宿主强制目录 > 项目 `AGENTS.md` 9 行块外可选行声明 > 默认，细则见 [worktree](30-playbooks/worktree.md)。
- **锁与命名**：`issue/<N>`（目录 `issue-<N>`）撞锁停；设计 `design/<slug>` 或 `design/<N>-<slug>` 不占 `issue/<N>`；spec `spec/<slug>`；直接干 `task/<slug>`；修 `fix/<N>-<slug>`/`fix/<slug>`；hotfix `hotfix/<tag>-<slug>`。
- **起点与目标**：依 `delivery` 取远端基线并回目标，不明按 L0-7 问：
  - `none`/`mainline` 自 `origin/<main>` 回 `<main>`；`three-tier` 自 `origin/<集成>` 回 `<集成>`；`staging` 自 `origin/staging` 开 `issue/<N>`，PR 回 `issue/<N>` 后 D5 合 `staging`，直接干直回 `staging`。
- **发布不变式**：全拓扑永久守 [release](25-standards/release.md#一发布安全不变式永久生效全拓扑无例外)，违者属 L0-1。

## 四、入口与跳过

- 新需求进澄清；获批 spec 单进交付；直接干进澄清或跳设计直进交付；hotfix 进交付按 D4 合回。
- 未明示形态问直接开工/开 Spec，明示小改直入 `direct`；跳过不免目标段完成条件，段间无定序，返修标准不降。
