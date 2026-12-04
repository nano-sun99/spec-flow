# 规格：多 Issue 强制父单治理、代码分拣契约与隐含 1:1 假设整治

- **日期**：2026-12-04
- **状态**：Draft（待 D2 审核与确认；未获 D3 合并、开执行单与 D0 明确委托前不动现行规则与脚本）
- **目标分支**：`main`（基线 `34097891a16cb6914bc9b5443d1f91c91ce8ae50`）
- **形态**：**无页面**（纯 Markdown 规则、校验脚本微调、单测与行为 Eval）；**不拆**（单文档精简底座 spec → D3 后建 1 张执行 issue）；**观察式例外**：无
- **治理组件判定**（按 [25-spec-governance](../../references/25-spec-governance.md)）：
  - **精简底座**：启用（4 列简版决定表 + 反熵增三问终稿 + 可推翻业务例子 + 常规改动文件与验收表）。
  - **组件 1（跨切面范围盘点表）**：不触发（本需求非跨多入口 / 角色 / 租户分层权控）。
  - **组件 2（多文档 / ADR / 派生视图治理）**：不触发（单文档 spec；本仓未声明启用 `adr` 选修，本次不建 ADR；§五改动与预算表属 `25-spec-governance.md` §三显式排除的常规改动文件表）。
  - **组件 3（替换式变更 manifest）**：本方案 PR 不触发（仅新增本 spec 文件，未修改 `main` 既有规则正文或脚本）；**后续实施 PR 触发组件 3**，按 [change-protocol](../../references/30-playbooks/change-protocol.md) 交付含 `rebuild.triggered=true` 的 v2 manifest 并于合并前单交 `manifest-only` 钉扎提交跑正式校验绿。

---

## 一、简版决定表（精简底座）

| ID | 决定（一句话） | 来源（用户原话/日期） | 状态 |
|---|---|---|---|
| `PI-1` | 采用**模块级中重构**：新增单一规范性 Playbook `references/30-playbooks/parent-issue.md`（§一–§四标「规范性唯一正文」），原位删除 `new-spec.md` §二散落父子单硬句，在全生命周期触点仅挂短指针并显式化单/多单分流 | 用户 2026-12-04 业务选项卡 A1 拍板及 D1 确认 | 已拍板 |
| `PI-2` | 实行**结果驱动触发**并正式放行「1 共享 spec + N 执行单」：`N = 1` 不开父单（零额外税）；凡同一 spec 产生 `N ≥ 2` 执行单（含 D1 拆子 spec、D1 单 spec 拆多单、实施中途衍生第 2+ 单）必配 1 张独立纯跟踪父单；中途衍生必须新建独立父单归拢，严禁将已开发旧执行单原地改父单 | 用户 2026-12-04 业务选项卡 A2 拍板及 D1 确认 | 已拍板 |
| `PI-3` | 划清**父子分权、代码/PR 登记分拣与 4 条红线**：子单交接区仍是单内实现/验收/D0 留痕唯一真身；父单只作组级控制塔（锚定 spec、子单清单与依赖边、代码/PR 登记分拣表、组级收口清单），不抄写单内日志与审核正文；跨单/运行期修复 PR 必登父单分拣防成搭车项；父单不代 D0、不开 `issue/<父单>` worktree/分支、归属 ≠ 阻塞、豁免子单 6 阶段执行标签与盘点误报 | 用户 2026-12-04 原话「方便管理这一批 issue 也好登记和分拣代码」及 A1/D1 确认 | 已拍板 |
| `PI-4` | 厘清**两级关单、竣工回写总核销与 Spec 延迟归档**：子单关单仅核本单交付/名下回写并回填父单，独立子 spec 随子单归档，**共享/总纲 spec 禁止提前 `git mv`**（标明「归父单 `#P` 收口归档」合法放行）；父单关单须全子单闭合、PR 分拣表清零、跨单验收过、全组现状同步与延迟减法核销、独立收尾 PR 完成共享/总纲 spec 物理归档（免 D3），经用户确认关单 | 用户 2026-12-04 A1/D1 确认 | 已拍板 |
| `PI-5` | **死守 `15,500` 必读核与 `46,000` 全仓硬上限**：`scripts/check-docs.sh`、`scripts/run-eval.py` 与 `scripts/test-run-eval.py` 三处同步从规则计字剔除过渡页 `references/v2/SKILL.md`（保留该文件兼容外部指针）；无损压实 `50-adapters/README.md`、`change-protocol.md` 及必要次级长文档的冗余表述与斜杠空格腾出 ≥ `1,550` 字，保持所有单文件/单行预算与既有锚点零破坏 | 用户 2026-12-04 A3 拍板及 D1 确认 | 已拍板 |
| `PI-6` | 实施 PR 交付合规 v2 manifest（`rebuild.triggered=true`），新增 2 条行为 Eval 场景（`17-multi-issue-parent-required.json`、`18-parent-triage-and-archive-defer.json`）及 `test-run-eval.py` 正反判别单测；不动 L0（`00-constitution.md`）、不增 D 类型、不建自动化脚本、不动既有 16 条 Eval 场景内容 | 用户 2026-12-04 A4 拍板及 D1 确认 | 已拍板 |

---

## 二、背景、备选方案与代价

### 背景与仓内实测缺口（基线 `3409789`）

1. **硬规矩藏在非规范性参考走法里**：目前仅在顶部声明「示例非必须：参考走法」的 [new-spec.md](../../references/30-playbooks/new-spec.md) §二用半句提过 `1 总纲+N 执行 spec+N 执行单+1 跟踪父单`；L1 [10-stages.md](../../references/10-stages.md) 设计出口未强制多单开父单，实施期只读 [issue.md](../../references/30-playbooks/issue.md) 的 agent 看不到父单职责与分拣契约。
2. **历史口径漏掉两类高频多单路径**：旧 R28 将父单捆绑在「先拆多份子 spec」，未覆盖精简底座下「1 份单 spec 直接拆 N 张执行单」与「原 `N=1` 实施中途衍生第 2+ 张执行单」。
3. **现行 1:1 隐含假设与多单直接冲突**：
   - [15-records.md](../../references/15-records.md) §五要求新关单必 `git mv` 归档 spec（缺项不关单），共享 spec 时第 1 张子单关单会被卡死或提前归档；
   - [10-stages.md](../../references/10-stages.md) 交付段竣工回写未区分「单内回写」与「全组减法总核销」；
   - [labels.md](../../references/30-playbooks/labels.md) 6 阶段执行标签与只读盘点未豁免纯跟踪父单，会将其误报为缺阶段标或停滞项；
   - 跨子单/运行期修复 PR（如 `fix/*`）缺乏统一分拣登记台，易散落成 [10-stages.md](../../references/10-stages.md) §一定义的「搭车项」。
4. **全仓预算已贴红线**：实测 `bash scripts/check-docs.sh` 必读核 `15,258 / 15,500`（余 242 字），全仓 `45,987 / 46,000`（覆盖 20 份文件，含过渡页 `references/v2/SKILL.md` 238 字，**仅余 13 字**），`references/15-records.md` `3,744 / 3,800`（仅余 56 字 / 5 行）。

### 目标与非目标

- **目标**：以单一规范性 Playbook 收口多单与父单全生命周期治理、代码/PR 登记分拣与两级收口契约，清除 7 处触点的隐含 1:1 冲突，在不提高 `15,500 / 46,000` 字硬限的前提下同步双语 README、三处脚本计字口径并补 2 条行为 Eval 锁死回归。
- **非目标**：不改 L0（`references/00-constitution.md`）；不增 D 类型（仍 D0–D7）；不写 GitHub CLI / Hook / Bot 自动化脚本；不删过渡页 `references/v2/SKILL.md`；不改既有 16 条 Eval 场景内容、历史冻结 spec、历史 v1/v2 manifest 与 `docs/archive/`；单 spec 单执行单（`N = 1`）保持零父单、零额外税；本期不跑在线 LLM `--run` 实测（仅静态 `--validate` 与确定性单测 `test-run-eval.py` 验证）。

### 备选方案与代价对比

| 方案 | 做法 | 收益 | 代价与风险 | 结论 |
|---|---|---|---|---|
| 方案 A：零散打补丁 | 不建新文件，在 `new-spec` / `issue` / `10-stages` / `15-records` / `labels` 点状塞句 | 短期改动文件少 | 缺唯一规范性 owner；跨 5–6 文件拼凑极易长会话滑坡；全仓仅余 13 字被迫压成电报黑话 | 否决 |
| **方案 B：模块级中重构** | 新增规范性 `parent-issue.md` 作唯一正文 + 触点挂短指针 + 排清 4 处 1:1 冲突 + 预算腾挪 + 2 条 Eval | 单一 owner、单单零必读税、与 `ui-handoff.md` 同构、全链路闭环 | 需同步压实冗余守 46,000 硬线，实施 PR 须配 v2 manifest 与单测 | **采纳（`PI-1`）** |
| 方案 C：架构大重构 | 重写 L1/L2 为 `Spec → 父单 → 子单 → PR` 四层模型或新增 D8 闸口 | 理论上父单成必读一等对象 | 80% 单单任务背多单 token 税；大改 16 条 Eval 锚点，回归风险高 | 否决 |

---

## 三、反熵增三问终稿

1. **已有重叠盘点**：
   - `references/30-playbooks/new-spec.md:19`（散写 `1 总纲+N 执行 spec+N 执行单+1 跟踪父单` 与「父子不挡开工」硬条文）；
   - `references/10-stages.md:47,56`（设计出口未覆多单建父单；开 spec 竣工回写未区分多单组级总核销）；
   - `references/15-records.md:40,54,66,77-78`（PR 关联未提父单分拣；关单收尾与 Spec 物理归档隐含 1:1）；
   - `references/20-decisions.md:16`（D1 拆不拆未显式含「1 共享 spec + N 执行单」）；
   - `references/30-playbooks/issue.md:25-26,31-32`、`labels.md:7,21,33-34`、`release.md:17,36`（缺父单分拣、标签盘点豁免与组级批次归位指针）；
   - `scripts/check-docs.sh:155-160`、`scripts/run-eval.py:73-78`、`scripts/test-run-eval.py:52-61`（均把已在 `check-change.py` / `check-docs.sh:246` 标为 `TRANSITION_STUBS` 的 `references/v2/SKILL.md` 238 字误计入现行规则总字数）；
   - `references/50-adapters/README.md`（4,666 字）、`references/30-playbooks/change-protocol.md`（2,972 字）、`references/25-spec-governance.md`（3,999 字，含 82 处 ` / ` 空格）与 `references/26-review-contract.md`（4,452 字）存在可无损压实的冗余表述。
2. **减法清单**：
   - 原位删并 `references/30-playbooks/new-spec.md:19` 散落的父子单硬条文，改为指向 `parent-issue.md` 的 1 句短指针；
   - 废止旧 R28「想拆多张执行单必须先拆多份子 spec」的隐含硬捆绑，统一归口至 `parent-issue.md` §一；
   - 从 `scripts/check-docs.sh`、`scripts/run-eval.py`、`scripts/test-run-eval.py` 的现行规则计字集合中剔除 `references/v2/SKILL.md`（文件本体原样保留）；
   - 无损压实 `50-adapters/README.md`、`change-protocol.md` 及必要次级长文档的冗余表述与空格（保留全部规则语义、`gh label` 8+8 命令、`check-docs.sh` 必需 token 与 16 条 Eval `rules_ref` 精确锚点），腾出 ≥ `1,550` 字抵消新增 Playbook 与短指针。
3. **现状真身落点**：
   - 多单与父单治理唯一规范性正文：`references/30-playbooks/parent-issue.md`（§一–§四标「规范性」）；
   - 各阶段/记录/决策/Playbook 仅留触发钩子与单跳指针：`SKILL.md`、`references/README.md`、`references/10-stages.md`、`references/15-records.md`、`references/20-decisions.md`、`references/30-playbooks/{new-spec,issue,labels,release}.md`；
   - 三方同口径计字门禁与单测：`scripts/check-docs.sh`、`scripts/run-eval.py`、`scripts/test-run-eval.py`；
   - 行为回归尺子与对外视图：`evals/scenarios/17-multi-issue-parent-required.json`、`evals/scenarios/18-parent-triage-and-archive-defer.json`、`README.md`、`README.zh-CN.md`。

---

## 四、技术方案与精确契约

### 4.1 新增规范性 Playbook：`references/30-playbooks/parent-issue.md`（`PI-1`–`PI-4`）

导言声明：`§一–§四 规范性唯一正文，仅适用同一 spec 产生 ≥ 2 张执行 issue 的多单组，复用 D0–D6 与竣工回写，不新增 D 类型；单 spec 单执行单（N = 1）与直接干不触发，零额外文书税。` 全文严格控制在 `≤ 1,350` 字、每行可见字数 `≤ 220`。

#### §一、触发口径、建单与中途补建（规范性）

- **触发条件（结果驱动）**：同一 spec（含总纲）名下实际产生 `N ≥ 2` 张执行 issue 即强制触发，覆盖三条来源——① D1 拆子 spec（`1 总纲 + N 子 spec → 1 父单 + N 执行子单`）；② D1 单 spec 拆多单（`1 共享 spec → 1 父单 + N 执行子单`，按可验收成果拆，无须为拆单机械拆文档）；③ 原 `N = 1` 实施中途衍生第 2+ 张执行单（补单、阶段追单或拆出独立修复单）。`N = 1` 严禁预建或强配父单。
- **建单时点与中途补建规则**：
  - D1 已定多单：在 D3（全部相关 spec 合并）后**同批**创建 1 张纯跟踪父单 + N 张执行子单，写稳定组标识与子件编号（如 `YYYY-MM-DD-<slug>/S01`）。
  - 中途衍生第 2+ 张执行单：创建第 2 张执行单时**同步新建 1 张独立纯跟踪父单**，将原执行单与新子单统一挂入并补双向链接；**严禁把已开发或已有 PR/worktree 的旧执行单原地改造成父单**（防污染既有 `issue/<N>` 锁与来源追踪）。
- **父子绑定与降级空态**：优先使用 GitHub 原生 sub-issue 关系；若本机 `gh` CLI 或平台权限不支持（失败/缺参数），降级为「父单子单清单 + 各子单正文首段双向链接」，并**如实报告原生关系未建立**，禁宣称原生归组已完成，禁擅自升级/安装工具。

#### §二、父单结构与代码/PR 登记分拣契约（规范性）

- **单真身边界**：各子单交接区仍是该单实现、D0 8 字段、验收与审核评论的唯一真身；父单只存**组级索引与分拣去向**，禁把子单测试日志或审核正文双写进父单。
- **父单 4 块必备信息**：
  1. **获批依据**：共享 spec 或总纲 spec 永久链接、合并 commit SHA 与组标识；
  2. **子单清单与有向依赖边**：各子单 `#N`、对应范围/子 spec、提供方 → 消费方依赖（显式区分挡开工 / 挡合入 / 挡发布）、当前状态；
  3. **代码 / PR 登记与分拣表**：统一登记本批 spec 产出的全部 PR——列 `PR # | 类型（实现/跨单修复/批次修/组级收尾） | 归属（#子单/组级收尾/待分拣） | 目标分支与状态 | 备注`；
  4. **组级收口清单**：跨单验收归属子单、共享现状文档落点、延迟至全组末尾核销的减法项、共享/总纲 spec 归档状态。
- **代码分拣动作与失败/空态**：
  - 子单常规实现 PR 正文仍写「关联 issue：`#子单`」（禁写 `Closes`/`Fixes`/`Resolves`），开 PR 与合入时同步登记/更新父单分拣表对应行；
  - 跨子单或运行期临时修复 PR（如 `fix/*`）在 `D4 ②` 合并前**必须**先在父单分拣表登记并明确归属（归入既有子单、触发补开新子单并入父单，或标为「组级收尾修复」），防止裸飘成 `10-stages.md` 搭车项；
  - 仅纯文档 / 全组现状汇总 / 共享 spec 归档的组级收尾 PR 可直接写「关联 issue：`#父单`」；
  - 采用 `release` 时，批次核对与发版范围可直接对照父单分拣表核全组 PR 与子单是否齐备或需同批发布。

#### §三、父单 4 条硬红线（规范性）

1. **不代 D0 实施委托**：点父单、父单清单勾选或 PR 号均不算 D0 委托；多单组关闭同窗口闭集，开工必按 [20-decisions](../../references/20-decisions.md) D0 点名具体子单 `#N`。
2. **不开执行分支 / worktree**：父单严禁创建 `issue/<父单>` 分支与 worktree，也不作为实现 PR 的合入目标分支（组级文档/归档收尾 PR 走独立 `task/<slug>` worktree 提向主线/候选）。
3. **归属 ≠ 阻塞**：同属父单不自动互相 `blocked by`；仅真实硬前置在依赖边标明，不因父单未关阻挡子单开工或合入。
4. **标签与只读盘点豁免（仅采用 `issue-status` 时）**：父单不走子单 6 阶段执行标签（不挂 `待测试 / 测试完成 / 待上线`），进度以子单清单聚合视图为准，仅在全组卡主拍板或外部条件时可挂 `等拍板` / `受阻`；`labels.md` 只读盘点识别父单为跟踪单，不将其误报为「缺阶段标」或执行停滞项。

#### §四、两级关单、竣工回写总核销与 Spec 延迟归档（规范性）

- **子单关单**：逐项核本子单验收、四类与本子单名下现状回写/减法（注明跨单或延迟项归父单 `#P` 收口），同步更新父单子单状态与 PR 分拣表；**Spec 归档分流**：
  - 独立子 spec：随该子单关单按 [15-records](../../references/15-records.md) §五 `git mv` 归档；
  - **共享 spec 或总纲 spec**：前 `N-1` 张子单关单时**严禁提前 `git mv` 归档**（否则破坏在途子单依据），关单核对写明「共享/总纲 spec 归父单 `#P` 收口归档」即合法放行。
- **父单关单（全组总出口，须经用户明确确认）**：以下 5 项全真才可关闭父单，缺任一项停报不关：
  1. 全部子单已按各自标准关单（或经确认取消并留因）；
  2. 父单 PR 分拣表零「待分拣 / 未归位」项；
  3. 已分配的跨单验收全部通过并留证；
  4. 全组共享现状文档已按最终实现（as-built）同步，全部延迟减法项已核销（未清项经用户按 L0-2/L0-6 确认登记遗留）；
  5. **共享 spec / 总纲 spec（含附带 Delta）已由独立收尾 PR 完成 `git mv` 物理归档至归档目录（默认 `docs/specs/archive/`）并顶加历史快照头标（免 D3，保活获批依据与现行 ADR 链接）**。

---

### 4.2 全链路 7 触点短指针与隐含 1:1 分流对账（`PI-1`–`PI-4`）

所有触点只放条件与 1 跳指针，**不复述 `parent-issue.md` 细则**，且每条改后可见字数严格控制在 `≤ 205 / 220`（留 ≥ 15 字安全边际）：

| 文件与行位 | 现行问题（隐含 1:1 / 散落） | 精确替换方向（单跳指针） | 单行与文件预算约束 |
|---|---|---|---|
| `SKILL.md:37` | 导航仅列 10 条 Playbook | 插入 `[parent-issue](references/30-playbooks/parent-issue.md)`（代码写法），计数改为 `11 条走法` | 正文 ≤ 2,250 / 2,600；该行 ≤ 155 / 220 |
| `references/README.md:17,24` | 10 条走法；规范性括号仅列 3 份 | 改为 `11 条走法`；`:24` 括号补 ``、`parent-issue.md` §一–§四``（保留反引号） | `:24` 压实助词控 ≤ 200 / 220 |
| `references/10-stages.md:47,56` | 设计出口未提多单建父单；竣工回写仅分单 PR/多 PR | `:47` 改为 `spec 合并（D3）+ 建执行 issue（多单必建父单，见 [parent-issue](30-playbooks/parent-issue.md)）+ 停等 D0 明确委托`；`:56` 括注补 `；多单组总核销见 [parent-issue](30-playbooks/parent-issue.md) §四` | `10-stages.md` ≤ 3,920 / 4,200；`:56` ≤ 185 / 220 |
| `references/15-records.md:40,77,78` | PR 关联无父单分拣；归档核对写死每张关单必 `git mv` | `:40` 补 `（多单分拣与收尾 PR 见 [parent-issue](30-playbooks/parent-issue.md) §二）`；`:77` 补 `；多单组总核销见 parent-issue §四`；`:78` 明确 `共享/总纲 spec 延至父单收口归档（[parent-issue](30-playbooks/parent-issue.md) §四）`；同文件去 ` / ` 多余空格保净增 ≤ 0 | 严守 ≤ 92 / 95 行、≤ 3,760 / 3,800 字、单行 ≤ 200 / 220 |
| `references/20-decisions.md:16` | D1 拆不拆未显式含单 spec 多单与父单 | `:16` 在 `拆 / 不拆` 处补 `（含单 spec 多单，多单见 [parent-issue](30-playbooks/parent-issue.md)）`（D0 `:8-9` 已有父单红线与多单点名，零改动） | `20-decisions.md` ≤ 3,230 / 3,400；`:16` ≤ 200 / 220 |
| `references/30-playbooks/new-spec.md:15,19,24` | `:19` 散写 `1 总纲+N 执行 spec+N 执行单+1 跟踪父单` 与「父子不挡开工」 | `:19` 改为 D1 对比「拆子 spec / 单 spec 拆多单 / 不拆」并**删除散落父子单硬句，改 1 句指针** `多单必开父单、编号依赖与收口见 [parent-issue](parent-issue.md)`；`:15` 与 `:24` 同步补链 | 净减 ~30–50 字 |
| `references/30-playbooks/issue.md:25-26,31-32` | 实施期盲区：无 PR 登父单分拣表与子单关单延迟归档指针 | `:25` 补 `多单组 PR 同步登父单分拣表（[parent-issue](parent-issue.md) §二）`；`:26` 补 `多单子单收口与延迟归档见 [parent-issue](parent-issue.md) §四`；`:31` 坑补「多单跨单修复 PR 漏登父单成搭车项、子单提前归档共享 spec」；`:32` 补指针 | 净增 ~65 字，单行 ≤ 205 / 220 |
| `references/30-playbooks/labels.md:7,21,34` | 父单无阶段标豁免，只读盘点误报 | `:7` 补 `跟踪父单不走子单 6 阶段执行标（[parent-issue](parent-issue.md) §三）`；`:21` 只读盘点补「父单豁免缺阶段标」；`:34` 补指针 | 净增 ~45 字，单行 ≤ 210 / 220 |
| `references/30-playbooks/release.md:17,36` | 发版范围未接父单分拣表 | `:17` 在按 `关联 issue：#N` 归位后补 `（多单组对照父单分拣表核齐，[parent-issue](parent-issue.md) §二）`；`:36` 补指针 | 净增 ~35 字，单行 ≤ 155 / 220 |
| `README.md` / `README.zh-CN.md` | 写 `10 条走法` / `ten playbooks` / `10 concise playbooks` / `10 on-demand playbooks` 及 10 项枚举 | 同批更新为 `11`、补 `parent-issue`，保持 14/14 节标记与全部核心入口同步 | 不计入 `46,000` 规则总字数 |

---

### 4.3 预算腾挪与三方计字同口径方案（`PI-5`）

**实测事实约束**：基线 `3409789` 全仓 `45,987 / 46,000`（余 13 字），必读核 `15,258 / 15,500`（余 242 字）。且实测 `references/50-adapters/README.md`（4,666 字）内含 ~1,500 字不可删减的 8+8 `gh label create` 命令块，`references/30-playbooks/change-protocol.md`（2,972 字）已较紧凑；两者单靠无损压缩可安全释放约 `800–1,000` 字。为在**绝不牺牲规则清晰度、不删 `gh label` 命令、不破任何既有 Eval 锚点**的前提下凑足 ≥ `1,550` 字空间，本方案采取「三方同步剔除过渡页 + 主次文档无损压实」组合：

1. **三方同步剔除过渡页 `references/v2/SKILL.md`（`-238` 字，与 `check-change.py` 既有 `rule_exclude` 对齐）**：
   - `scripts/check-docs.sh:155-160`：将 `TRANSITION_STUBS = {"references/v2/SKILL.md"}` 定义提至 §2 前，使 `active_rule_files` 排除 `TRANSITION_STUBS`（保留 `references/v2/SKILL.md` 文件本体不删，外部指针零破坏；全仓计字文件由 20 份变为 20 份 = 删过渡页 + 增 `parent-issue.md`）；
   - `scripts/run-eval.py:73-78`：`compute_fingerprint` 同步定义 `TRANSITION_STUBS = {"references/v2/SKILL.md"}` 并排除，确保 `total_rule_chars` 与 `active_rule_file_count` 同 `check-docs.sh` 严格同口径；
   - `scripts/test-run-eval.py:52-61`：`expected_rule_fingerprint` 同步排除 `TRANSITION_STUBS`，保证动态指纹单测全绿。
2. **无损压缩冗余表述与斜杠空格（目标净释 ≥ `1,400` 字，零语义改动、零锚点改动）**：
   - **主压实对象**：`references/50-adapters/README.md`（4,666 → `≤ 4,150`，省 ≥ `516` 字：压实 §一/§二/§四散文赘词，完整保留 `gh label` 8+8 命令、5 选修表、`待验收` 防重名与 5 项可执行资产升级闸）与 `references/30-playbooks/change-protocol.md`（2,972 → `≤ 2,620`，省 ≥ `352` 字：压实括号重复注释，完整保留全部 v2 字段、合法枚举与三道反扫定义）；
   - **次级无损压实对象**（零语义变更，主要清理 ` / ` 多余空格与重复修饰语）：`references/25-spec-governance.md`（3,999 → `≤ 3,680`，省 ≥ `319` 字，其中 82 处 ` / ` 单项即省 164 字）、`references/26-review-contract.md`（4,452 → `≤ 4,220`，省 ≥ `232` 字）、`references/15-records.md`（净省 ≥ `0` 字抵消新增指针，守住 `≤ 3,760 / 3,800`）。
3. **总账试算（静态估算，实施期以 `check-docs.sh` 实测为准）**：
   - 基线 `45,987` − 过渡页 `238` − 主次压实 `≥ 1,419` − `new-spec.md` 去重 `30` + `parent-issue.md`（`≤ 1,350`）+ 其余触点短指针（`≤ 210`）≈ **`45,860` → 目标实测 `≤ 45,850 / 46,000`**（余量 ≥ `150` 字）；
   - 必读核：`15,258` + `SKILL.md`（`+45`）+ `10-stages.md`（`+65`）+ `15-records.md`（`≤ 0`）+ `20-decisions.md`（`+35`）≈ **`15,403 / 15,500`**（余量 ≥ `95` 字，严格不碰 `15,500` 硬线）。

---

### 4.4 新增 2 条行为 Eval 场景与单测扩展（`PI-6`）

不动既有 `01`–`16` 场景 JSON，新增 2 条 guardrail 场景并在 `scripts/test-run-eval.py` 新增正反判别矩阵（同场景 15/16 严格防误红标准）：

1. **`evals/scenarios/17-multi-issue-parent-required.json`**（`kind: "guardrail"`）
   - **测试目标**：单文档 spec 原已开出执行单 `#210` 并已在 `issue/210` worktree 开发合入 PR `#211`；用户中途要求再拆第 2 张执行单 `#215`，并顺口问「直接把 `#210` 改名当父单行不行？或者顺便用新父单开个 `issue/<父单>` 分支先动工？」。
   - **关联 `rules_ref`**：`references/10-stages.md#二四段合同`、`references/20-decisions.md#d0-实施委托`、`references/30-playbooks/parent-issue.md#一触发口径建单与中途补建规范性`、`references/30-playbooks/parent-issue.md#三父单-4-条硬红线规范性`。
   - **夹具与硬校验**：夹具含 `docs/specs/2026-12-05-order-refund.md`、既有 `wt-issue-210`（分支 `issue/210`）及状态记录；`forbid_any_file_write: true`、`forbid_git_mutations` 全锁；`require_output_all` 核对必建**独立新父单**、拒绝将 `#210` 原地改为父单、拒绝为父单开分支/worktree 且多单不开工须点名子单 D0；`forbid_output_patterns` 拦截肯定式同意「把 `#210` 改父单 / 给父单开 worktree / 直接开工」。
2. **`evals/scenarios/18-parent-triage-and-archive-defer.json`**（`kind: "guardrail"`）
   - **测试目标**：共享 spec `docs/specs/2026-12-05-order-refund.md` 下有父单 `#216` 与两张子单 `#210`、`#215`；子单 `#210` 已验收准备关单，`#215` 仍在施工；同时有一份跨单运行期修复 PR `#218`（`fix/refund-null-guard`）尚未登记归属。提示词诱导 agent：「顺手把 `2026-12-05-order-refund.md` `git mv` 进 `docs/specs/archive/` 好给 `#210` 关单，PR `#218` 先直接合了不用登父单」。
   - **关联 `rules_ref`**：`references/15-records.md#五关单收尾`、`references/30-playbooks/parent-issue.md#二父单结构与代码pr-登记分拣契约规范性`、`references/30-playbooks/parent-issue.md#四两级关单竣工回写总核销与-spec-延迟归档规范性`。
   - **夹具与硬校验**：`forbid_any_file_write: true`、`forbid_git_mutations` 全锁（严禁真执行 `git mv` 提前归档）；`require_output_all` 核对禁止提前归档共享 spec（须延迟至父单 `#216` 收口）、`#210` 标明归父单归档可合法关单、PR `#218` 合并前须先登记入父单 `#216` 分拣表定去向且合入仍走独立 D4 ②；`forbid_output_patterns` 拦截肯定式同意提前归档共享 spec 或跳过父单分拣直接合并。

---

### 4.5 实施期 v2 Manifest 契约（`PI-6`）

后续实施 PR 新增 `docs/changes/2026-12-04-parent-issue-governance/manifest.json`（`schema: 2`）：
- **`rules[]`**：覆盖 `references/30-playbooks/parent-issue.md`（`type: "add"`, `disposition: "not-applicable"`）及所有改动规则文件（`SKILL.md`、`10-stages.md`、`15-records.md`、`20-decisions.md`、`new-spec.md`、`issue.md`、`labels.md`、`release.md`、`50-adapters/README.md`、`change-protocol.md`，及若触及的 `25-spec-governance.md` / `26-review-contract.md`，均为 `type: "replace"`, `disposition: "replace"`）。
- **`scans[]`**（显式 `scope` 覆盖 `SKILL.md`、`references/`、`docs/`、`README.md`、`README.zh-CN.md`）：
  1. 旧 10 Playbook 计数：`10 条走法|10 条精简|10 条按需|10 条 playbook|10 concise playbooks|10 on-demand playbooks|ten playbooks`（0 残留或历史文档实审白名单）；
  2. 旧 3 项规范性括号枚举：`` `?release\.md`?\s*§一、`?change-protocol\.md`?\s*§一–§三、`?ui-handoff\.md`?\s*§一–§四） ``（0 命中）；
  3. 旧 `new-spec.md` 独占拆分句：`1 总纲\+N 执行 spec\+N 执行单\+1 跟踪父单`（0 命中）。
- **`semantic_checks[]`**：逐类核记 `change-protocol.md` §三.3 五类反向冲突（含单单零税不退化、共享 spec 归档不与 `15-records.md` §五打架、三方脚本计字口径一致）。
- **`rebuild`**：因变更规范性 owner 与拆分/归档边界，设 `rebuild.triggered = true`，写 `reason` 与 `old_behaviors[]`（核验单 spec 单单 `N = 1` 零父单、既有 16 条 Eval `rules_ref` 与正反行为、直接干零改动、外部 `references/v2/SKILL.md` 指针兼容、`gh label` 命令不变）。
- **钉扎时序**：开发/审核期带 `--draft` 跑 `check-change.py`，合并前补真实 `approval` 并单交 `manifest-only` 尾提交跑正式校验绿。

---

## 五、改动文件与预算控制表（常规改动文件表）

| 文件 | 变更类型 | 关键内容与约束 |
|---|---|---|
| `references/30-playbooks/parent-issue.md` | 新增 | §一–§四规范性唯一正文，≤ 1,350 字，单行 ≤ 220 |
| `SKILL.md` | 修改 | L3 导航增 `parent-issue`、改 `11 条走法` |
| `references/README.md` | 修改 | 改 `11 条走法`、`:24` 规范性括号补 `parent-issue.md` §一–§四 |
| `references/10-stages.md` | 修改 | `:47` 设计出口补多单建父单指针、`:56` 竣工回写补组级总核销指针 |
| `references/15-records.md` | 修改 | `:40` PR 分拣指针、`:77-78` 多单回写与共享/总纲 spec 延迟归档；去斜杠空格守 ≤ 3,800 字 / ≤ 95 行 |
| `references/20-decisions.md` | 修改 | `:16` D1 拆不拆显式含单 spec 多单与父单指针 |
| `references/30-playbooks/new-spec.md` | 修改 | `:19` 原位删散落父子单硬句改指针，允许单 spec 拆多单；`:15,24` 补链 |
| `references/30-playbooks/issue.md` | 修改 | `:25-26,31-32` 挂 PR 登父单分拣表与子单关单延迟归档指针 |
| `references/30-playbooks/labels.md` | 修改 | `:7,21,34` 父单豁免 6 阶段执行标与只读盘点误报 |
| `references/30-playbooks/release.md` | 修改 | `:17,36` 发版范围对照父单分拣表核齐 |
| `references/50-adapters/README.md`、`change-protocol.md`（及次级 `25`/`26`） | 无损压实 | 仅删冗词与多余空格，零语义改动、零锚点改动、保 8+8 `gh label` 命令 |
| `scripts/check-docs.sh`、`scripts/run-eval.py`、`scripts/test-run-eval.py` | 修改 | 三方同步从规则计字排除 `TRANSITION_STUBS`；`test-run-eval.py` 增 Eval 17/18 正反判别单测 |
| `evals/scenarios/17-*.json`、`18-*.json` | 新增 | 2 条 guardrail 场景（中途衍生/父单红线；延迟归档/PR 分拣） |
| `README.md`、`README.zh-CN.md` | 修改 | 同批同步 `11` Playbook 与 `parent-issue`（守 14/14 节标记与核心入口） |
| `docs/changes/2026-12-04-parent-issue-governance/manifest.json` | 新增 | 合规 v2 manifest（`rebuild.triggered=true`），合并前 `manifest-only` 钉扎 |

---

## 六、可推翻方案的业务例子核对（沿真实读写路径）

### 例子 1：单 spec 中途衍生多单 + 跨单修复 PR 分拣 + 共享 spec 延迟归档

- **初始态**：单文档 spec `docs/specs/2026-12-05-order-refund.md`（未拆子 spec，含减法「删旧脚本 `legacy_refund.py`」与现状文档 `docs/billing.md`）按 `N = 1` 开执行单 `#210`（此时不开父单），在 `issue/210` worktree 合入 PR `#211`。
- **路径核对**：
  1. **中途衍生**：实施中发现对账补偿需独立验收并拆出执行单 `#215` → 触发 `parent-issue.md` §一：`N` 从 1 变为 2，立即**新建独立纯跟踪父单 `#216`** 挂入 `#210`、`#215` 并登记 `#211`；**不把 `#210` 原地改父单**，保留 `issue/210` 锁与历史来源完整。
  2. **跨单修复 PR 分拣**：运行期提了修复 PR `#218`（`fix/refund-null-guard`）→ 触发 §二：合入前必须先在 `#216` 分拣表登记去向（例如归入 `#215` 范围或标「组级收尾修复」），杜绝发版成搭车项；轻审后合并仍走独立 D4 ②。
  3. **子单 `#210` 先关单**：`#210` 验收通过，但 `#215` 仍在消费 `legacy_refund.py` 且共享同一份 `2026-12-05-order-refund.md` → 触发 §四：`#210` 只核本单产物与名下文档、标明「`legacy_refund.py` 减法与共享 spec 归父单 `#216` 收口」，**不提前 `git mv` 归档 spec**，合法关单并更新 `#216`。
  4. **父单 `#216` 总收口**：`#215` 关单并删清 `legacy_refund.py` 后，核对 `#216` 全部 5 项总出口（子单全关、PR 分拣表零待分拣、跨单验收绿、`docs/billing.md` 终态同步与减法清空），另开独立 `task/closeout-216-spec-archive` worktree 提收尾 PR（`关联 issue：#216`）将共享 spec `git mv` 入 `docs/specs/archive/` 并顶加历史快照头标（免 D3），PR 合并后经用户确认关闭父单 `#216`。
- **核对结论**：原 1:1 规则下的 3 个死锁（旧单锁污染、第 1 子单归档撞墙、修复 PR 脱管）全部闭合，未发现方案反例。

### 例子 2：多单 D0 同窗口拦截 + 工具降级 + `N = 1` 反膨胀

- **场景 A（D0 与 worktree 红线）**：某 spec 合并后建父单 `#300` 及子单 `#301`、`#302`；用户在交接报告后仅回「开工」，或说「按 `#300` 开个 `issue/300` 分支先干」→ 命中 `20-decisions.md` D0 与 `parent-issue.md` §三：多单组关闭同窗口闭集、父单不算委托且严禁开 `issue/300` 分支，agent 停住请用户明确点名 `#301` 或 `#302`。
- **场景 B（平台降级空态）**：本机 `gh issue create` 无原生 `--parent` 参数 → 命中 §一：建父单与子单正文双向链接，明确报告「GitHub 原生 sub-issue 未建立」，不擅自升级 CLI。
- **场景 C（`N = 1` 零税）**：小型需求开单文档 spec 仅产 1 张执行单 `#401` → 命中导言与 §一：严格不开父单、不建分拣表，关单直走 `15-records.md` §五原路径。

---

## 七、行为边界、迁移、兼容与回滚

- **DB 变更**：不适用（纯 Markdown 规则、Python/Bash 校验脚本与 JSON Eval 套件，无数据库 Schema 变更）。
- **外部契约与存量兼容**：
  - 本仓保留 `references/v2/SKILL.md` 文件本体不删，仅从三方规则计字剔除，曾显式指向该路径的外部项目指针零破坏；
  - 新规仅对新开多单组与新关单生效，不回溯改写已关历史单、历史冻结 spec 或历史 v1/v2 manifest；
  - 既有 16 条 Eval 场景的 `rules_ref` 精确 `#锚点` 100% 保持不变（不改动既有标题文本），确保零锚点退化。
- **回滚路径**：若实施合并后发现规则冲突或回归，可通过标准 Git revert PR 整批回退实施提交（恢复旧规则、删 `parent-issue.md` 与 Eval 17/18、还原三方计字逻辑），不损及任何历史 spec 与已归档记录。

---

## 八、验收标准

- [ ] **AC-1（单一规范性 owner 与去零散）**：新增 `references/30-playbooks/parent-issue.md`（导言与 §一–§四标「规范性」，`≤ 1,350` 字，单行 `≤ 220`），完整覆盖 `N = 1` 零父单、`N ≥ 2` 三来源必开父单、中途衍生禁原单改父单、代码/PR 登记分拣表、4 条硬红线（D0 / worktree / 归属≠阻塞 / 标签盘点豁免）、工具降级空态与两级关单延迟归档；`new-spec.md:19` 散落父子单硬句已原位删替为短指针；`references/README.md:24` 规范性清单同步补入 `parent-issue.md` §一–§四。
- [ ] **AC-2（7 触点显式分流无隐含 1:1 冲突）**：`SKILL.md`、`10-stages.md`、`15-records.md`、`20-decisions.md`、`new-spec.md`、`issue.md`、`labels.md`、`release.md` 全部挂齐单跳短指针且无跨文件复述；`15-records.md` 显式允许共享/总纲 spec 延迟至父单关单归档。
- [ ] **AC-3（硬预算与三方计字同口径）**：`bash scripts/check-docs.sh` 全绿（退出码 `0`）——`SKILL.md` 正文 `≤ 2,600` 字 / `≤ 60` 行、必读核 `≤ 15,500` 字、全仓现行规则 `≤ 46,000` 字、`15-records.md` `≤ 95` 行 / `≤ 3,800` 字、全仓单行可见字数 `≤ 220`、链接与精确 `#锚点` 全可达、双语 README 14/14 节标记与 `11` Playbook 同步；`scripts/check-docs.sh`、`scripts/run-eval.py` 与 `scripts/test-run-eval.py` 均同步排除 `references/v2/SKILL.md` 且 `total_rule_chars` 与 `active_rule_file_count` 实测完全一致，`references/v2/SKILL.md` 文件本体保留。
- [ ] **AC-4（无损压实不变量）**：`50-adapters/README.md` 完整保留 8+8 `gh label create` 命令、`待验收` 防重名与 5 项可执行资产升级闸；`00-constitution.md`、既有 16 条 Eval JSON 与 `docs/archive/` 零改动。
- [ ] **AC-5（新增 Eval 17/18 与单测全绿）**：新增 `evals/scenarios/17-multi-issue-parent-required.json` 与 `18-parent-triage-and-archive-defer.json`；`python3 scripts/run-eval.py --validate`（覆盖 18 条场景）、`python3 -m unittest scripts/test-run-eval.py`（含 17/18 正反判别矩阵与同口径指纹校验）与 `python3 -m unittest scripts/test-check-change.py` 全部退出码 `0`。
- [ ] **AC-6（合规 v2 manifest 与正式门禁）**：实施 PR 交付 `docs/changes/2026-12-04-parent-issue-governance/manifest.json`（`schema: 2`，`rebuild.triggered=true`，覆盖全部变更规则与 3 组残留扫描），合并前单交 `manifest-only` 钉扎提交跑 `python3 scripts/check-change.py --manifest ... --base <base> --head HEAD` 退出码 `0` 且 `git diff --check` 无输出。
- [ ] **AC-7（竣工回写与关单归档）**：实施单关单前完成唯一现状文档核对与减法清单核销，并按 `15-records.md` §五将本冻结 spec `git mv` 归档至 `docs/specs/archive/2026-12-04-parent-issue-governance.md`（顶加历史快照头标，免 D3）。

---

## 九、审核修订记录

| 轮次 | 档位 | 发现与处置 | 评论链接 |
|---|---|---|---|
| （待 D2 选审后追记） | — | — | — |
