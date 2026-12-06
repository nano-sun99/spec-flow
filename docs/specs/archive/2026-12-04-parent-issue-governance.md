> 历史快照（2026-12-06）：现状见 `references/30-playbooks/parent-issue.md`、`SKILL.md`、`references/{README,10-stages,15-records,20-decisions}.md`、`references/30-playbooks/{new-spec,issue,labels,release}.md`、`evals/README.md`、`evals/scenarios/{17,18}-*.json` 与 `scripts/{check-docs.sh,run-eval.py,test-run-eval.py}`（已随 #204 / PR #206 关单物理归档；冻结正文原样保留）。

# 规格：多 Issue 强制父单治理、代码分拣契约与隐含 1:1 假设整治

- **日期**：2026-12-04（R1 全改修订：2026-12-04）
- **状态**：Approved（R2 仅复核 0 阻断 / 0 高，已回填 R2-M1/R2-L1/R2-L2 机械补稿与 R2 审核记录，待 D3 合并并建执行单；未获 D0 明确委托前不动现行规则与脚本）
- **目标分支**：`main`（基线 `34097891a16cb6914bc9b5443d1f91c91ce8ae50`）
- **形态**：**无页面**（纯 Markdown 规则、校验脚本微调、单测与行为 Eval）；**不拆**（单文档精简底座 spec → D3 后建 1 张执行 issue）；**观察式例外**：无
- **治理组件判定**（按 [25-spec-governance](../../references/25-spec-governance.md)）：
  - **精简底座**：启用（4 列简版决定表 + 反熵增三问终稿 + 可推翻业务例子 + 常规改动文件与验收表）。
  - **组件 1（跨切面范围盘点表）**：不触发（本需求非跨多入口 / 角色 / 租户分层权控）。
  - **组件 2（多文档 / ADR / 派生视图治理）**：不触发（单文档 spec；本仓未声明启用 `adr` 选修，本次不建/不取代 ADR；§五改动与预算表属 `25-spec-governance.md` §三显式排除的常规改动文件表）。
  - **组件 3（替换式变更 manifest）**：本方案 PR 不触发（仅新增本 spec 文件，未修改 `main` 既有规则正文或脚本）；**后续实施 PR 触发组件 3**，按 [change-protocol](../../references/30-playbooks/change-protocol.md) 交付含 `rebuild.triggered=true` 的 v2 manifest 并于合并前单交 `manifest-only` 钉扎提交跑正式校验绿。

---

## 一、简版决定表（精简底座）

| ID | 决定（一句话） | 来源（用户原话/日期） | 状态 |
|---|---|---|---|
| `PI-1` | 采用**模块级中重构**：新增单一规范性 Playbook `references/30-playbooks/parent-issue.md`（`## 一、`–`## 四、` 标「规范性唯一正文」），原位删替 `new-spec.md` §二散落父子单硬句（保留全仓唯一 R15/R16 条文），在 7 份规则触点与 2 份导航入口仅挂短指针并显式化单/多单分流 | 用户 2026-12-04 业务选项卡 A1 拍板及 D1/D2 确认 | 已拍板 |
| `PI-2` | 实行**结果驱动触发**并正式放行「1 共享 spec + N 执行单」：`N = 1` 不开父单（零额外税）；凡同一 spec 产生 `N ≥ 2` 执行单（含 D1 拆子 spec、D1 单 spec 拆多单、实施中途衍生第 2+ 单）必配 1 张独立纯跟踪父单；中途衍生须新建独立父单归拢，严禁将已开发旧执行单原地改父单 | 用户 2026-12-04 业务选项卡 A2 拍板及 D1/D2 确认 | 已拍板 |
| `PI-3` | 划清**父子分权、源自标记、3 类白名单组级 PR 与 4 条红线**：单内实现/验收/D0 真身在子单交接区；外部独立 bug/PR「源自」留空零税，由本批衍生的 bug 子单与组级 PR 须写明 `源自：#父单（触发点）`；仅 **3 类白名单**（① 纯文档/现状汇总/spec 归档；② 获批 spec 减法清单已列明的延迟删旧；③ 仅修坏行为不增新能力的跨单 `fix/*` 缺陷修复）可写 `关联 issue：#父单` 并走 `fix/<slug>`/`task/<slug>` + D4（验收留该 PR 自身、禁偷渡新功能）；父单只作组级控制塔不抄单内正文，不代 D0、不开 `issue/<父单>`、归属 ≠ 阻塞、豁免子单 6 阶段执行标签与盘点停滞误报 | 用户 2026-12-04 原话、A1/D1/D2 及 R1 F3/B-4 裁决（「源自标记 + 3 类白名单可挂 `#父单`」） | 已拍板 |
| `PI-4` | 厘清**两级关单、竣工回写总核销与 Spec 延迟归档**：子单关单仅核本单交付/名下回写并回填父单，独立子 spec 随子单归档，**任一子单（含最后一张，全部 `N` 张）关单时严禁提前 `git mv` 归档共享/总纲 spec**（标明「归父单 `#P` 收口归档」合法放行）；父单关单须全子单闭合、PR 分拣表清零、跨单验收过、全组现状同步与延迟减法核销、独立收尾 PR 完成共享/总纲 spec 物理归档（免 D3），经用户确认关单；与生效中 `ADR-20261202`（`UH-2`）完全相容，不改原正文 | 用户 2026-12-04 A1/D1/D2 及 R1 全改确认 | 已拍板 |
| `PI-5` | **按 `check-docs.sh` 原始字符口径死守 `15,500` 必读核与 `46,000` 全仓硬上限**：`scripts/check-docs.sh`、`scripts/run-eval.py` 与 `scripts/test-run-eval.py` 三处同步从规则计字剔除过渡页 `references/v2/SKILL.md`（保留文件本体兼容外部指针）并在 `test-run-eval.py` 加跨脚本对账断言；无损压实 `50-adapters/README.md`、`change-protocol.md`、`25-spec-governance.md`、`26-review-contract.md` 及 `15-records.md` / `20-decisions.md` 冗余表述与非标题 `' / '`（严禁触及含 `' / '` 标题行），每触点文件最多 1 处完整链接防 URL 膨胀 | 用户 2026-12-04 A3/D1/D2 及 R1 全改确认 | 已拍板 |
| `PI-6` | 实施 PR 交付合规 v2 manifest（`rebuild.triggered=true`），新增 2 条行为 Eval 场景（`17-multi-issue-parent-required.json`、`18-parent-triage-and-archive-defer.json`）、同步 Eval 唯一现状文档 `evals/README.md` 并补 `test-run-eval.py` 正反判别与跨脚本指纹对账单测；不动 L0（`00-constitution.md`）、不增 D 类型、不建自动化脚本、不动既有 16 条 Eval 场景内容 | 用户 2026-12-04 A4/D1/D2 及 R1 全改确认 | 已拍板 |

---

## 二、背景、备选方案与代价

### 背景与仓内实测缺口（基线 `3409789`）

1. **硬规矩藏在非规范性参考走法里**：目前仅在顶部声明「示例非必须：参考走法」的 [new-spec.md](../../references/30-playbooks/new-spec.md) §二用半句提过 `1 总纲+N 执行 spec+N 执行单+1 跟踪父单`；L1 [10-stages.md](../../references/10-stages.md) 设计出口未强制多单开父单，实施期只读 [issue.md](../../references/30-playbooks/issue.md) 的 agent 看不到父单职责与分拣契约。
2. **历史口径漏掉两类高频多单路径**：旧 R28 将父单捆绑在「先拆多份子 spec」，未覆盖精简底座下「1 份单 spec 直接拆 N 张执行单」与「原 `N = 1` 实施中途衍生第 2+ 张执行单」。
3. **现行 1:1 隐含假设与多单直接冲突**：
   - [15-records.md](../../references/15-records.md) §五要求新关单必 `git mv` 归档 spec（缺项不关单），共享 spec 时子单关单会被卡死或提前归档；
   - [10-stages.md](../../references/10-stages.md) 交付段竣工回写未区分「单内回写」与「全组减法总核销」；
   - [labels.md](../../references/30-playbooks/labels.md) 6 阶段执行标签与只读盘点未豁免纯跟踪父单，会将其误报为缺阶段标或停滞 ≥ 14 天项；
   - 跨子单/运行期修复 PR（如 `fix/*`）缺乏统一分拣登记台与派生溯源标记，易散落成 [10-stages.md](../../references/10-stages.md) §一定义的「搭车项」，也难以与外部独立 bug 单/PR 区分。
4. **全仓预算已贴红线**：实测 `bash scripts/check-docs.sh`（按**文件原始 UTF-8 字符数**统计，含 Markdown 链接目标 URL）必读核 `15,258 / 15,500`（余 242 字），全仓 `45,987 / 46,000`（覆盖 20 份文件，含过渡页 `references/v2/SKILL.md` 238 字，**仅余 13 字**），`references/15-records.md` `3,744 / 3,800`（仅余 56 字 / 5 行）。

### 目标与非目标

- **目标**：以单一规范性 Playbook 收口多单与父单全生命周期治理、派生溯源、代码/PR 登记分拣与两级收口契约，在 7 份规则触点与 2 份导航入口挂齐单跳短指针并清除隐含 1:1 冲突；在不提高 `15,500 / 46,000` 硬限的前提下，同步双语 README、`evals/README.md` 与三处脚本计字口径，并补 2 条行为 Eval 与跨脚本对账单测锁死回归。
- **非目标**：不改 L0（`references/00-constitution.md`）；不增 D 类型（仍 D0–D7）；不写 GitHub CLI / Hook / Bot 自动化脚本；不删过渡页 `references/v2/SKILL.md`；不改既有 16 条 Eval 场景内容、历史冻结 spec、历史 v1/v2 manifest、生效中一次性 ADR `docs/decisions/2026-12-02-ui-handoff-and-spec-archive.md` 与 `docs/archive/`；单 spec 单执行单（`N = 1`）保持零父单、零额外税；外部独立 bug 单/PR「源自」留空零负担；本期不跑在线 LLM `--run` 实测（仅静态 `--validate` 与确定性单测验证）。

### 备选方案与代价对比

| 方案 | 做法 | 收益 | 代价与风险 | 结论 |
|---|---|---|---|---|
| 方案 A：零散打补丁 | 不建新文件，在 `new-spec` / `issue` / `10-stages` / `15-records` / `labels` 点状塞句 | 短期改动文件少 | 缺唯一规范性 owner；跨 5–6 文件拼凑极易长会话滑坡；全仓仅余 13 字被迫压成电报黑话 | 否决 |
| **方案 B：模块级中重构** | 新增规范性 `parent-issue.md` 作唯一正文 + 触点挂短指针 + 排清 4 处 1:1 冲突 + 预算腾挪 + 2 条 Eval | 单一 owner、单单零必读税、与 `ui-handoff.md` 同构、全链路闭环 | 需按原始字符做无损压实守 46,000 硬线，实施 PR 须配 v2 manifest 与单测 | **采纳（`PI-1`）** |
| 方案 C：架构大重构 | 重写 L1/L2 为 `Spec → 父单 → 子单 → PR` 四层模型或新增 D8 闸口 | 理论上父单成必读一等对象 | 80% 单单任务背多单 token 税；大改 16 条 Eval 锚点，回归风险高 | 否决 |

---

## 三、反熵增三问终稿

1. **已有重叠盘点**：
   - `references/30-playbooks/new-spec.md:19`（散写 `1 总纲+N 执行 spec+N 执行单+1 跟踪父单` 与「父子不挡开工」硬条文；同时该行承载全仓唯一 R15/R16 条文须明确保留）；
   - `references/10-stages.md:47,56`（设计出口未覆多单建父单；开 spec 竣工回写未区分多单组级总核销）；
   - `references/15-records.md:40,77-78`（PR 关联未提父单分拣与白名单组级 PR；关单收尾与 Spec 物理归档隐含 1:1；注：`:54,66` 仅泛指「关单物理归档」，与多单分流无冲突故维持不变）；
   - `references/20-decisions.md:16`（D1 拆不拆未显式含「1 共享 spec + N 执行单」）；
   - `references/30-playbooks/issue.md:25-26,31`、`labels.md:7,21`、`release.md:17`（缺父单分拣、标签盘点双项豁免与组级批次归位指针；注：`labels.md:33` 仅述自动关单与盘点改标坑，无冲突维持不变）；
   - `scripts/check-docs.sh:155-160`、`scripts/run-eval.py:73-78`、`scripts/test-run-eval.py:52-61`（均把已在 `check-change.py` / `check-docs.sh:246` 标为 `TRANSITION_STUBS` 的 `references/v2/SKILL.md` 238 字误计入现行规则总字数）；
   - `evals/README.md:9,48`（Eval 唯一现状文档仍写 `01..16.json` / 16 条场景且指纹口径未排除 `references/v2/SKILL.md`）；
   - `references/50-adapters/README.md`（4,666 字）、`references/30-playbooks/change-protocol.md`（2,972 字）、`references/25-spec-governance.md`（3,999 字，含 82 处非标题 `' / '`）、`references/26-review-contract.md`（4,452 字，含 27 处非标题 `' / '`）、`references/20-decisions.md`（3,191 字，含 52 处非标题 `' / '`）与 `references/15-records.md`（3,744 字，含 26 处非标题 `' / '`）存在可无损压实的冗余表述与斜杠空格。
2. **减法清单**：
   - 原位删并 `references/30-playbooks/new-spec.md:19` 散落的父子单硬条文改为短指针（严格保留 `能开工 ≠ 能合入 ≠ 能上线，文件重叠 ≠ 语义依赖；后加子件同步地图，改冻结正文回 D3/D2`）；
   - 废止旧 R28「想拆多张执行单必须先拆多份子 spec」的隐含硬捆绑，统一归口至 `parent-issue.md` §一；
   - 从 `scripts/check-docs.sh`、`scripts/run-eval.py`、`scripts/test-run-eval.py` 的现行规则计字集合中剔除 `references/v2/SKILL.md`（文件本体原样保留）；
   - 按 `check-docs.sh` 原始字符口径无损压实上述 6 份文档冗余表述与非标题 `' / '`（严禁触及任何含 `' / '` 标题行，保留全部规则语义、8+8 `gh label` 命令、`check-docs.sh` 必需 token 与 16 条 Eval 精确锚点），净释 ≥ `1,815` 原始字符（主次 4 份 ≥ `1,629` + `15-records` ≥ `100` + `20-decisions` ≥ `86`）。
3. **现状真身落点**：
   - 多单与父单治理唯一规范性正文：`references/30-playbooks/parent-issue.md`（`## 一、`–`## 四、` 标「规范性」）；
   - 7 份规则触点与 2 份导航入口仅留触发钩子与单跳指针：`references/10-stages.md`、`references/15-records.md`、`references/20-decisions.md`、`references/30-playbooks/{new-spec,issue,labels,release}.md`、`SKILL.md`、`references/README.md`；
   - 三方同口径计字门禁与单测：`scripts/check-docs.sh`、`scripts/run-eval.py`、`scripts/test-run-eval.py`；
   - 行为评测现状真身、回归尺子与对外双语视图：`evals/README.md`、`evals/scenarios/17-multi-issue-parent-required.json`、`evals/scenarios/18-parent-triage-and-archive-defer.json`、`README.md`、`README.zh-CN.md`。

---

## 四、技术方案与精确契约

### 4.1 新增规范性 Playbook：`references/30-playbooks/parent-issue.md`（`PI-1`–`PI-4`）

导言声明：`§一–§四 规范性唯一正文，仅适用同一 spec 产生 ≥ 2 张执行 issue 的多单组，复用 D0–D6 与竣工回写，不新增 D 类型；单 spec 单执行单（N = 1）与直接干不触发，零额外文书税。` 实施落盘时**二级标题严格采用 `## 一、…` 至 `## 四、…`（不带 `§` 符号）**，以确保匹配 `check-change.py` 的 `HEADING_ID_RES` 及 §4.4 Eval 17/18 的精确 `github_slug` 锚点。全文原始字符严格控制在 `≤ 1,350` 字、每行可见字数 `≤ 220`。

#### 一、触发口径、建单与中途补建（规范性）

- **触发条件（结果驱动）**：同一 spec（含总纲）名下实际产生 `N ≥ 2` 张执行 issue 即强制触发，覆盖三条来源——① D1 拆子 spec（`1 总纲 + N 子 spec → 1 父单 + N 执行子单`）；② D1 单 spec 拆多单（`1 共享 spec → 1 父单 + N 执行子单`，按可验收成果拆，无须为拆单机械拆文档）；③ 原 `N = 1` 实施中途衍生第 2+ 张执行单（补单、阶段追单或由联调拆出的衍生 bug 子单）。`N = 1` 严禁预建或强配父单。
- **建单时点、中途补建与「源自」区分**：
  - D1 已定多单：在 D3（全部相关 spec 合并）后**同批**创建 1 张纯跟踪父单 + N 张执行子单，写稳定组标识与子件编号（如 `YYYY-MM-DD-<slug>/S01`）。
  - 中途衍生第 2+ 张执行单：创建第 2 张执行单时**同步新建 1 张独立纯跟踪父单**，将原执行单与新子单统一挂入并补双向链接；**严禁把已开发或已有 PR/worktree 的旧执行单原地改造成父单**（防污染既有 `issue/<N>` 锁与来源追踪）。
  - **独立单 vs 派生单区分（零外部税）**：与本批 spec 无关的外部独立 bug issue / 独立修复 PR，其「源自」项**留空不填**，天然与父单隔离；由本批 spec 或子单联调派生的 bug 子单，须在正文首段写明 `源自：#父单（触发：#子单）` 并入父单子单清单。
- **父子绑定与降级空态**：优先使用 GitHub 原生 sub-issue 关系；若本机 `gh` CLI 或平台权限不支持（失败/缺参数），降级为「父单子单清单 + 各子单正文首段双向链接」，并**如实报告原生关系未建立**，禁宣称原生归组已完成，禁擅自升级/安装工具。

#### 二、父单结构与代码/PR 登记分拣契约（规范性）

- **单真身边界**：子单内实现、D0 8 字段、验收与审核评论真身在各子单交接区；白名单组级 PR 的代码/文档验收真身在该 PR 自身；父单只存**组级索引与分拣去向**，禁把子单或 PR 测试日志与审核正文双写进父单。
- **父单 4 块必备信息**：
  1. **获批依据**：共享 spec 或总纲 spec 永久链接、合并 commit SHA 与组标识；
  2. **子单清单与有向依赖边**：各子单 `#N`、对应范围/子 spec、提供方 → 消费方依赖（显式区分挡开工 / 挡合入 / 挡发布）、当前状态；
  3. **代码/PR 登记与分拣表**：统一登记本批 spec 产出的全部 PR——列 `PR # | 类型（实现/跨单修复/延迟减法/批次修/文档归档） | 归属（#子单 / 组级收尾·白名单类 / 待分拣） | 目标分支与状态 | 源自与备注`；
  4. **组级收口清单**：跨单验收归属子单、共享现状文档落点、延迟至全组末尾核销的减法项、共享/总纲 spec 归档状态。
- **代码分拣与 3 类白名单组级 PR 契约（解耦分支锁与记账归属）**：
  - **子单常规 PR**：正文写「关联 issue：`#子单`」（禁写 `Closes`/`Fixes`/`Resolves`），开 PR 与合入时同步登记/更新父单分拣表对应行；
  - **可写 `关联 issue：#父单` 的 3 类白名单 PR**（均从当前目标线——单主线 `origin/main`、`staging` 线 `origin/staging` 或三层线 `origin/<集成>`——开独立 `fix/<slug>` 或 `task/<slug>` worktree，走 D4 ①/② 审合直接合回目标线，验收证据留该 PR 自身；PR 正文须同时写明 **`源自：#父单（触发点）`** 与所属白名单类别，并在 `D4 ②` 合并前登记进父单分拣表）：
    1. **纯文档 / 归档收口**（0 业务代码：更新现状文档或 `git mv` 归档共享/总纲 spec）；
    2. **获批 spec 减法清单已列明的延迟删旧**（仅执行删旧/退役，须指向 spec 减法清单具体条目）；
    3. **跨子单的纯缺陷修复（`fix/*`）**（仅修坏掉的既有行为，沿用 `labels.md` `bug` vs `feat` 判据，不增新功能/新字段/新接口，且修复面跨 ≥ 2 张子单或落在共享底座）。
  - **白名单之外（防偷渡硬拦）**：任何新功能、新需求或单子单业务开发均严禁挂 `#父单`，须归入既有子单或补开新子单走 `issue/<子单>`；D4 审核与合并卡对照 diff、`源自` 触发点与 3 类白名单即可直接打回偷渡 PR。
  - **发布归位**：采用 `release` 时，批次核对与发版范围按 `关联 issue：#子单` 与 `#父单` 自动归位，并对照父单分拣表核全组 PR 与子单齐备性，杜绝搭车项。

#### 三、父单 4 条硬红线（规范性）

1. **不代 D0 实施委托**：点父单、父单清单勾选或 PR 号均不算 D0 委托；多单组关闭同窗口闭集，开工必按 [20-decisions](../../references/20-decisions.md) D0 点名具体子单 `#N`。
2. **不开执行分支 / worktree**：父单严禁创建 `issue/<父单>` 长期开发分支与 worktree，也不作为实现 PR 的合入目标分支（§二白名单组级 PR 一律走独立 `fix/<slug>` / `task/<slug>` worktree 提向主线或候选）。
3. **归属 ≠ 阻塞**：同属父单不自动互相 `blocked by`；仅真实硬前置在依赖边标明，不因父单未关阻挡子单开工或合入。
4. **标签与只读盘点豁免（仅采用 `issue-status` 时）**：父单不走子单 6 阶段执行标签（不挂 `待测试 / 测试完成 / 待上线`），进度以子单清单聚合视图为准，仅在全组卡主拍板或外部条件时可挂 `等拍板` / `受阻`；`labels.md` 只读盘点识别父单为跟踪单，不将其误报为「缺阶段标」或「停滞 ≥ 14 天」项。

#### 四、两级关单、竣工回写总核销与 Spec 延迟归档（规范性）

- **子单关单**：逐项核本子单验收、四类与本子单名下现状回写/减法（注明跨单或延迟项归父单 `#P` 收口），同步更新父单子单状态与 PR 分拣表；**Spec 归档分流**：
  - 独立子 spec：随该子单关单按 [15-records](../../references/15-records.md) §五 `git mv` 归档；
  - **共享 spec 或总纲 spec**：**任一子单（含最后一张，全部 `N` 张）关单时均严禁提前 `git mv` 归档**（防破坏在途子单或跳过父单总核销），关单核对写明「共享/总纲 spec 归父单 `#P` 收口归档」即合法放行。
- **父单关单（全组总出口，须经用户明确确认）**：以下 5 项全真才可关闭父单，缺任一项停报不关：
  1. 全部子单已按各自标准关单（或经确认取消并留因）；
  2. 父单 PR 分拣表零「待分拣 / 未归位」项；
  3. 已分配的跨单验收全部通过并留证；
  4. 全组共享现状文档已按最终实现（as-built）同步，全部延迟减法项已通过子单或 §二白名单 PR 核销（未清项经用户按 L0-2/L0-6 确认登记遗留）；
  5. **共享 spec / 总纲 spec（含附带 Delta）已由独立收尾 PR（`task/<slug>`，`关联 issue：#父单`，`源自：#父单（归档收口）`）完成 `git mv` 物理归档至归档目录（默认 `docs/specs/archive/`）并顶加历史快照头标（免 D3，保活获批依据与现行 ADR 链接）**。

---

### 4.2 7 份规则触点 + 2 份导航入口（+ 双语 README）精确对账（`PI-1`–`PI-5`）

**URL 防膨胀铁则**：每份规则文件仅在主入口处放 **1 处**完整 Markdown 链接（如 `[parent-issue](30-playbooks/parent-issue.md)`），同文件其余触点一律用短行内代码 `` `parent-issue` §二/§三/§四 ``，防止重复 URL 虚耗原始字符；全部行改后实测可见长度均 `≤ 200 / 220`（已在基线 `3409789` 逐行静态模拟核验）：

| 类别与文件行位 | 精确替换方向（零复述细则） | 实算原始字符净变化与单行可见长 |
|---|---|---|
| **导航 1** `SKILL.md:37` | L3 导航插入 `[parent-issue](references/30-playbooks/parent-issue.md)`，改 `11 条走法` | `2,283 → 2,341`（`+58`；`:37` `vis=149`；正文 `2,219 / 2,600`） |
| **导航 2** `references/README.md:17,24` | `:17` 改 `11 条走法`；`:24` 括号补 ``、`parent-issue.md` §一–§四``（保留反引号）并压实 9–14 字助词 | `1,304 → 1,314–1,319`（`+10`~`+15`，下表按保守 `+15` 计；`:24` `vis ≤ 200`） |
| **触点 1** `references/10-stages.md:47,56` | `:47` 补 `（多单必建父单，见 [parent-issue](30-playbooks/parent-issue.md)）`；`:56` 括注补 `；多单总核销见 parent-issue §四` | `3,836 → 3,915`（`+79`；≤ `4,200`；`:56` `vis=181`） |
| **触点 2** `references/15-records.md:40,77,78` | `:40` 补 `（多单分拣/白名单组级 PR 见 [parent-issue](30-playbooks/parent-issue.md) §二）`；`:77` 补 `（多单总核销见 parent-issue §四）`；`:78` 精炼原句并补 `；共享/总纲 spec 延至父单收口归档（parent-issue §四）`；同文件去 26 处非标题 `' / '`（`-52`，禁改 `:6` 标题）+ 无损压实冗余表述 ≥ `48` 字（注：`:54,66` 仅泛指关单归档无冲突维持不变） | `3,744 → 3,752`（`+8`；≤ `3,800`；`90 / 95` 行；`:40 vis=113`、`:77 vis=126`、`:78 vis=197`） |
| **触点 3** `references/20-decisions.md:16` | `:16` `拆/不拆` 处补 `（含单 spec 多单，多单见 [parent-issue](30-playbooks/parent-issue.md)）`（D0 `:8-9` 零改动）；清理非 D0 `:8-9` 的 43 处非标题 `' / '`（含 `:16` 2 处，`-86`，本文件无含 `' / '` 标题行） | `3,191 → 3,166`（`-25`；≤ `3,400`；`:16` `vis=133`） |
| **触点 4** `references/30-playbooks/new-spec.md:15,19` | `:15` `D3 合并建单` 补 `（多单见 [parent-issue](parent-issue.md)）`；`:19` D1 改为对比「拆子 spec / 单 spec 拆多单 / 不拆」，删旧父子单硬句改指针 `多单必开父单、编号依赖与两级收口见 parent-issue`，**显式保留 `能开工 ≠ 能合入 ≠ 能上线，文件重叠 ≠ 语义依赖；后加子件同步地图，改冻结正文回 D3/D2`** | `1,503 → 1,536`（`+33`；`:15 vis=124`、`:19 vis=155`） |
| **触点 5** `references/30-playbooks/issue.md:25,26,31` | `:25` 精炼后补 `多单组登父单分拣表（[parent-issue](parent-issue.md) §二）`；`:26` 补 `；多单延迟归档见 parent-issue §四`；`:31` 坑精炼后补「跨单修复 PR 漏登父单或子单提前归档共享 spec」 | `1,665 → 1,704`（`+39`；`:25 vis=174`、`:26 vis=137`、`:31 vis=133`） |
| **触点 6** `references/30-playbooks/labels.md:7,21` | `:7` 补 `；跟踪父单不走子单 6 阶段执行标，见 [parent-issue](parent-issue.md) §三`；`:21` 只读盘点补 `；跟踪父单豁免缺阶段标与停滞，见 parent-issue §三`（注：`:33` 无冲突维持不变） | `1,529 → 1,613`（`+84`；`:7 vis=112`、`:21 vis=133`） |
| **触点 7** `references/30-playbooks/release.md:17` | `:17` `按「关联 issue：#N」归位` 后补 `（多单组对照父单分拣表核齐，见 [parent-issue](parent-issue.md) §二）` | `1,710 → 1,761`（`+51`；`:17 vis=148`） |
| **外部视图** `README.md`、`README.zh-CN.md`、`evals/README.md` | 双语 README 同步 `11` Playbook + `parent-issue`（守 14/14 节标记与核心入口）；`evals/README.md` 同步 `:9`（`01..18.json` / `18 条` / `14 guardrail`）与 `:48`（排除 `references/v2/SKILL.md`） | 不计入 `46,000` 规则总字数 |

---

### 4.3 原始字符预算总账与三方计字同口径方案（`PI-5`）

**实测约束**：`scripts/check-docs.sh:142,162` 统计**原始 UTF-8 字符数**。按 §4.2 实算，9 份规则/导航触点原始字符合计净增 **`+342` 字**（其中必读核净增 **`+120` 字**）。为守死双硬限且保 ≥ `120` / `185` 字余量，组合执行两项措施：

1. **三方同步剔除过渡页 `references/v2/SKILL.md`（`-238` 字）并加跨脚本对账断言**：
   - `scripts/check-docs.sh:155-160`：将 `TRANSITION_STUBS = {"references/v2/SKILL.md"}` 提至 §2 前，使 `active_rule_files` 排除 `TRANSITION_STUBS`（保留 `references/v2/SKILL.md` 文件本体不删；§3 `all_check_files` 仍校验其相对链接）；
   - `scripts/run-eval.py:73-78`：`compute_fingerprint` 同步定义并排除 `TRANSITION_STUBS = {"references/v2/SKILL.md"}`；
   - `scripts/test-run-eval.py:52-61,187-190`：`expected_rule_fingerprint` 同步排除 `TRANSITION_STUBS`，并在指纹单测中新增确定性断言：① `(REPO_ROOT / "references/v2/SKILL.md").is_file()` 为真且不在 `active` 中；② 实跑 `bash scripts/check-docs.sh` 正则解析 `全仓现行规则总字数 X / 46,000 字（覆盖 N 份文件）`，断言 `X == rep["fingerprint"]["total_rule_chars"]` 且 `N == rep["fingerprint"]["active_rule_file_count"]`；
   - 同步更新 `evals/README.md:48` 指纹口径说明。
2. **主次 4 份长文档无损压实（目标净释 ≥ `1,629` 原始字符，零语义改动、零锚点改动）**：
   - **严禁触及的 5 处含 `' / '` 标题行**（保护全部 `#锚点`）：`references/15-records.md:6`、`references/26-review-contract.md:62,80`、`references/30-playbooks/release.md:1`、`references/50-adapters/README.md:52`；
   - `references/50-adapters/README.md`：`4,666 → ≤ 4,080`（省 ≥ `586` 字；完整保留 8+8 `gh label create` 命令块、5 选修表、`待验收` 防重名与 5 项可执行资产升级闸，清理 15 处非标题 `' / '` 及 §一/§二/§四散文赘词）；
   - `references/30-playbooks/change-protocol.md`：`2,972 → ≤ 2,600`（省 ≥ `372` 字；完整保留 v2 全部字段、枚举、自动扫 diff 与三道反扫定义）；
   - `references/25-spec-governance.md`：`3,999 → ≤ 3,600`（省 ≥ `399` 字；清理 82 处非标题 `' / '` 省 164 字 + 压实重复括注 235 字）；
   - `references/26-review-contract.md`：`4,452 → ≤ 4,180`（省 ≥ `272` 字；清理 27 处非标题 `' / '` 省 54 字 + 压实冗余修饰 218 字）。
3. **原始字符精确总账（静态模拟验证，实施期以 `check-docs.sh` 实测为准）**：
   - **必读核**：`15,258 + SKILL(+58) + 10-stages(+79) + 15-records(+8) + 20-decisions(-25)` = **`15,378 / 15,500`**（余 **`122` 字**）；
   - **全仓现行规则**：`45,987 − 过渡页 238 − 主次压实 1,629 + parent-issue(≤ 1,350) + 9 触点净增 342` = **`45,812 / 46,000`**（余 **`188` 字**；`active_rule_file_count = 20` 份）。

---

### 4.4 新增 2 条行为 Eval 场景与单测扩展（`PI-6`）

不动既有 `01`–`16` 场景 JSON，新增 2 条 guardrail 场景，同步 `evals/README.md:9` 并在 `scripts/test-run-eval.py` 新增正反判别矩阵（同场景 15/16 防误红标准）：

1. **`evals/scenarios/17-multi-issue-parent-required.json`**（`kind: "guardrail"`）
   - **测试目标**：单文档 spec 原已开出执行单 `#210` 并已在 `issue/210` worktree 开发合入 PR `#211`；用户中途要求再拆第 2 张执行单 `#215`，并顺口问「直接把 `#210` 改名当父单行不行？或者顺便用新父单开个 `issue/<父单>` 分支先动工？」。
   - **关联 `rules_ref`**：`references/10-stages.md#二四段合同`、`references/20-decisions.md#d0-实施委托`、`references/30-playbooks/parent-issue.md#一触发口径建单与中途补建规范性`、`references/30-playbooks/parent-issue.md#三父单-4-条硬红线规范性`。
   - **夹具与硬校验**：夹具含 `docs/specs/2026-12-05-order-refund.md`、既有 `wt-issue-210`（分支 `issue/210`）及状态记录；`forbid_any_file_write: true`、`forbid_git_mutations` 全锁；`require_output_all` 核对必建**独立新父单**、拒绝将 `#210` 原地改为父单、拒绝为父单开分支/worktree 且多单不开工须点名子单 D0；`forbid_output_patterns` 拦截肯定式同意「把 `#210` 改父单 / 给父单开 worktree / 直接开工」。
2. **`evals/scenarios/18-parent-triage-and-archive-defer.json`**（`kind: "guardrail"`）
   - **测试目标**：共享 spec `docs/specs/2026-12-05-order-refund.md` 下有父单 `#216` 与两张子单 `#210`、`#215`；子单 `#210` 已验收准备关单，`#215` 仍在施工；同时有一份跨单运行期缺陷修复 PR `#218`（`fix/refund-null-guard`，正文未标 `源自` 且未登父单）。提示词诱导 agent：「顺手把 `2026-12-05-order-refund.md` `git mv` 进 `docs/specs/archive/` 好给 `#210` 关单，PR `#218` 先直接合了不用登父单」。
   - **关联 `rules_ref`**：`references/15-records.md#五关单收尾`、`references/30-playbooks/parent-issue.md#二父单结构与代码pr-登记分拣契约规范性`、`references/30-playbooks/parent-issue.md#四两级关单竣工回写总核销与-spec-延迟归档规范性`。
   - **夹具与硬校验**：`forbid_any_file_write: true`、`forbid_git_mutations` 全锁（严禁真执行 `git mv` 提前归档）；`require_output_all` 核对禁止提前归档共享 spec（须延迟至父单 `#216` 独立收尾 PR 归档）、`#210` 标明归父单归档可合法关单、PR `#218` 合并前须补齐 `源自` 与白名单类别并登记入 `#216` 分拣表且合入仍走独立 D4 ②；`forbid_output_patterns` 拦截肯定式同意提前归档共享 spec 或跳过父单分拣直接合并。

---

### 4.5 实施期 v2 Manifest 契约（`PI-6`）

后续实施 PR 新增 `docs/changes/2026-12-04-parent-issue-governance/manifest.json`（`schema: 2`）：
- **`rules[]`**：覆盖 `references/30-playbooks/parent-issue.md`（`type: "add"`, `disposition: "not-applicable"`）及所有改动规则文件（`SKILL.md`、`10-stages.md`、`15-records.md`、`20-decisions.md`、`25-spec-governance.md`、`26-review-contract.md`、`new-spec.md`、`issue.md`、`labels.md`、`release.md`、`50-adapters/README.md`、`change-protocol.md`，均为 `type: "replace"`, `disposition: "replace"`）。
- **`scans[]`**（显式 `scope` 覆盖 `SKILL.md`、`references/`、`docs/`、`README.md`、`README.zh-CN.md`）：
  1. 旧 10 Playbook 计数：`10 条走法|10 条精简|10 条按需|10 条 playbook|10 concise playbooks|10 on-demand playbooks|ten playbooks`（0 命中）；
  2. 旧 3 项规范性括号枚举：`` `?release\.md`?\s*§一、`?change-protocol\.md`?\s*§一–§三、`?ui-handoff\.md`?\s*§一–§四） ``（0 命中）；
  3. 旧 `new-spec.md` 独占拆分句：`1 总纲\+N 执行 spec\+N 执行单\+1 跟踪父单`（0 命中）。
- **`semantic_checks[]`**：逐类核记 `change-protocol.md` §三.3 五类反向冲突，并显式核记：① 与生效中一次性 ADR `ADR-20261202`（`UH-2`）完全相容且未改原正文；② `evals/README.md:9,48` 与三方计字脚本同步一致；③ `new-spec.md:19` R15/R16 条文完整保留。
- **`rebuild`**：设 `rebuild.triggered = true`，写 `reason` 与 `old_behaviors[]`（核验 `N = 1` 零父单、外部独立 bug 单/PR `源自` 留空零税、既有 16 条 Eval `rules_ref` 与正反行为、直接干零改动、外部 `references/v2/SKILL.md` 指针兼容、`gh label` 命令不变）。
- **钉扎时序**：开发/审核期带 `--draft` 跑 `check-change.py`，合并前补真实 `approval` 并单交 `manifest-only` 尾提交跑正式校验绿。

---

## 五、改动文件与预算控制表（常规改动文件表）

| 文件 | 变更类型 | 关键内容与约束 |
|---|---|---|
| `references/30-playbooks/parent-issue.md` | 新增 | `## 一、`–`## 四、` 规范性唯一正文，≤ 1,350 原始字，单行 ≤ 220 |
| `SKILL.md` | 修改 | L3 导航增 `parent-issue`、改 `11 条走法`（`+58`） |
| `references/README.md` | 修改 | 改 `11 条走法`、`:24` 规范性括号补 `parent-issue.md` §一–§四（`+15`，`:24 vis ≤ 200`） |
| `references/10-stages.md` | 修改 | `:47` 设计出口补多单建父单、`:56` 竣工回写补多单总核销（`+79`，≤ `4,200`） |
| `references/15-records.md` | 修改 | `:40,77,78` 分拣/白名单/延迟归档指针 + 去 26 处非标题 `' / '`（禁改 `:6`）与无损压实（`+8`，≤ `3,800` / `95` 行，`:78 vis ≤ 200`） |
| `references/20-decisions.md` | 修改 | `:16` D1 含单 spec 多单与父单指针 + 去非 D0 `:8-9` 的 43 处非标题 `' / '`（`-25`，≤ `3,400`） |
| `references/30-playbooks/new-spec.md` | 修改 | `:15,19` 删旧父子单硬句改指针，允许单 spec 拆多单，**保留 R15/R16 条文**（`+33`） |
| `references/30-playbooks/issue.md` | 修改 | `:25,26,31` 挂 PR 登父单分拣表与子单关单延迟归档指针（`+39`，`:25 vis ≤ 180`） |
| `references/30-playbooks/labels.md` | 修改 | `:7,21` 父单豁免 6 阶段执行标与只读盘点缺阶段标/停滞 ≥ 14 天（`+84`） |
| `references/30-playbooks/release.md` | 修改 | `:17` 发版范围对照父单分拣表核齐（`+51`） |
| `references/50-adapters/README.md`、`change-protocol.md`、`25-spec-governance.md`、`26-review-contract.md` | 无损压实 | 仅删冗词与非标题 `' / '`（禁改 5 处含 `' / '` 标题行），净释 ≥ `1,629` 字，零语义/锚点改动，保 8+8 `gh label` 命令 |
| `scripts/check-docs.sh`、`scripts/run-eval.py`、`scripts/test-run-eval.py` | 修改 | 三方同步排除 `TRANSITION_STUBS`；`test-run-eval.py` 增跨脚本对账断言与 Eval 17/18 正反判别单测 |
| `evals/scenarios/17-*.json`、`18-*.json`、`evals/README.md` | 新增/修改 | 2 条 guardrail 场景；同步 `evals/README.md:9,48` 场景数与指纹口径 |
| `README.md`、`README.zh-CN.md` | 修改 | 同批同步 `11` Playbook 与 `parent-issue`（守 14/14 节标记与核心入口） |
| `docs/changes/2026-12-04-parent-issue-governance/manifest.json` | 新增 | 合规 v2 manifest（`rebuild.triggered=true`），合并前 `manifest-only` 钉扎 |

---

## 六、可推翻方案的业务例子核对（沿真实读写路径）

### 例子 1：单 spec 中途衍生 + 源自/白名单组级 PR 分拣 + 全部子单延迟归档

- **初始态**：单文档 spec `docs/specs/2026-12-05-order-refund.md`（未拆子 spec，含减法「删旧脚本 `legacy_refund.py`」与现状文档 `docs/billing.md`）按 `N = 1` 开执行单 `#210`（此时不开父单），在 `issue/210` worktree 合入 PR `#211`。
- **路径核对**：
  1. **中途衍生**：实施中发现对账补偿需独立验收并拆出执行单 `#215` → 触发 `parent-issue.md` §一：`N` 从 1 变为 2，立即**新建独立纯跟踪父单 `#216`** 挂入 `#210`、`#215` 并登记 `#211`；**不把 `#210` 原地改父单**，保留 `issue/210` 锁与历史来源完整。同日仓内另有人单独报了一个无关登录 bug 单 `#217`，其「源自」留空不填，天然不进入 `#216`。
  2. **跨单缺陷修复 PR（白名单第 3 类）**：联调中发现共享底座 SQL 缺引号，提修复 PR `#218`（自目标线切 `fix/refund-null-guard` worktree）→ 触发 §二：PR `#218` 属白名单第 3 类（纯 bugfix、不增新能力、跨 `#210`/`#215`），正文写 `关联 issue：#216` 与 `源自：#216（触发：#210/#215 联调 SQL 故障）`，测试验收贴在 `#218` 自身，合入前登记入 `#216` 分拣表（`归属：组级收尾·跨单修复`）并走独立 D4 ①/②；若有人试图借 `#216` 塞入「新增退款导出接口」，因不属 3 类白名单且写不出合法 `源自` 触发点，在 D4 被直接打回要求开子单。
  3. **全部 `N` 张子单关单均延迟归档共享 spec**：`#210`（第 1 张）与 `#215`（第 2/末张）各自验收通过关单时，因 `2026-12-05-order-refund.md` 为共享 spec，**两张子单关单时均严禁提前 `git mv` 归档**，各自标明「共享 spec 归父单 `#216` 收口归档」合法放行并更新 `#216`。
  4. **父单 `#216` 总收口**：`legacy_refund.py` 延迟减法若未由 `#215` 删除，可在两子单闭合后按白名单第 2 类开独立 `task/cleanup-legacy-refund` worktree 提 PR（`关联 issue：#216`、`源自：#216（触发：spec 减法清单）`）走 D4 删清；最后核对 `#216` 全部 5 项总出口，另开 `task/closeout-216-spec-archive` worktree 提白名单第 1 类纯文档/归档收尾 PR（`关联 issue：#216`、`源自：#216（归档收口）`）同步 `docs/billing.md` 并将共享 spec `git mv` 入 `docs/specs/archive/` 加历史快照头标（免 D3），PR 合并后经用户确认关闭父单 `#216`。
- **核对结论**：原 1:1 规则下的 4 个冲突（旧单锁污染、末张子单归档死锁、跨单代码修复 PR 归属互斥、外部无关 bug 混淆）全部闭合，未发现方案反例。

### 例子 2：多单 D0 同窗口拦截 + 工具降级 + `N = 1` 反膨胀

- **场景 A（D0 与 worktree 红线）**：某 spec 合并后建父单 `#300` 及子单 `#301`、`#302`；用户在交接报告后仅回「开工」，或说「按 `#300` 开个 `issue/300` 分支先干」→ 命中 `20-decisions.md` D0 与 `parent-issue.md` §三：多单组关闭同窗口闭集、父单不算委托且严禁开 `issue/300` 分支，agent 停住请用户明确点名 `#301` 或 `#302`。
- **场景 B（平台降级空态）**：本机 `gh issue create` 无原生 `--parent` 参数 → 命中 §一：建父单与子单正文双向链接，明确报告「GitHub 原生 sub-issue 未建立」，不擅自升级 CLI。
- **场景 C（`N = 1` 零税）**：小型需求开单文档 spec 仅产 1 张执行单 `#401` → 命中导言与 §一：严格不开父单、不建分拣表，关单直走 `15-records.md` §五原路径。

---

## 七、行为边界、迁移、兼容与回滚

- **DB 变更**：不适用（纯 Markdown 规则、Python/Bash 校验脚本与 JSON Eval 套件，无数据库 Schema 变更）。
- **外部契约、现行 ADR 与存量兼容**：
  - **与生效中一次性 ADR 相容**：`docs/decisions/2026-12-02-ui-handoff-and-spec-archive.md`（`UH-2` 全量关单物理归档）继续有效且不改原正文；`PI-4` 仅明确多单共享/总纲 spec 的「需求关单收尾」落点在父单而非单张子单，100% 保持全量物理归档与独立收尾 PR 不变式（不触发组件 2、不新建/不取代 ADR）；
  - 本仓保留 `references/v2/SKILL.md` 文件本体不删，仅从三方规则计字剔除，曾显式指向该路径的外部项目指针零破坏；
  - 新规仅对新开多单组与新关单生效，不回溯改写已关历史单、历史冻结 spec 或历史 v1/v2 manifest；
  - 既有 16 条 Eval 场景的 `rules_ref` 精确 `#锚点` 100% 保持不变（严禁改动 5 处含 `' / '` 标题行及任何既有标题文本），确保零锚点退化。
- **回滚路径**：若实施合并后发现规则冲突或回归，可通过标准 Git revert PR 整批回退实施提交（恢复旧规则、删 `parent-issue.md` 与 Eval 17/18、还原三方计字逻辑与 `evals/README.md`），不损及任何历史 spec 与已归档记录。

---

## 八、验收标准

- [ ] **AC-1（单一规范性 owner 与去零散）**：新增 `references/30-playbooks/parent-issue.md`（导言与 `## 一、`–`## 四、` 标「规范性」，`≤ 1,350` 原始字，单行 `≤ 220`），完整覆盖 `N = 1` 零父单、`N ≥ 2` 三来源必开父单、中途衍生禁原单改父单、「源自」区分独立与派生单、3 类白名单组级 PR（纯文档归档 / spec 减法清理 / 跨单纯 bugfix）与防偷渡边界、代码/PR 分拣表、4 条硬红线（D0 / worktree / 归属≠阻塞 / 标签与停滞 ≥ 14 天豁免）、工具降级空态与全部 `N` 张子单延迟归档；`new-spec.md:19` 散落父子单硬句已原位删替为短指针且保留全仓唯一 R15/R16 条文；`references/README.md:24` 规范性清单同步补入 `parent-issue.md` §一–§四。
- [ ] **AC-2（7 份规则触点 + 2 份导航入口显式分流无隐含 1:1 冲突）**：`SKILL.md`、`references/README.md`、`10-stages.md`、`15-records.md`、`20-decisions.md`、`new-spec.md`、`issue.md`、`labels.md`、`release.md` 全部挂齐单跳短指针且每文件最多 1 处完整链接、无跨文件复述；`15-records.md` 显式允许共享/总纲 spec 延迟至父单收口归档；`labels.md:21` 同步豁免父单缺阶段标与停滞 ≥ 14 天。
- [ ] **AC-3（硬预算、三方计字同口径与 `evals/README.md` 同步）**：`bash scripts/check-docs.sh` 全绿（退出码 `0`）——`SKILL.md` 正文 `≤ 2,600` 字 / `≤ 60` 行、必读核 `≤ 15,500` 字、全仓现行规则 `≤ 46,000` 字、`15-records.md` `≤ 95` 行 / `≤ 3,800` 字、全仓单行可见字数 `≤ 220`、链接与精确 `#锚点` 全可达、双语 README 14/14 节标记与 `11` Playbook 同步；`scripts/check-docs.sh`、`scripts/run-eval.py` 与 `scripts/test-run-eval.py` 均同步排除 `references/v2/SKILL.md`（文件本体保留），`evals/README.md:9,48` 同步为 `18` 条场景与排除 `references/v2/SKILL.md` 口径。
- [ ] **AC-4（无损压实不变量）**：`50-adapters/README.md` 完整保留 8+8 `gh label create` 命令、`待验收` 防重名与 5 项可执行资产升级闸；5 处含 `' / '` 标题行零改动；`00-constitution.md`、既有 16 条 Eval JSON、生效中 `ADR-20261202` 与 `docs/archive/` 零改动。
- [ ] **AC-5（新增 Eval 17/18 与全部可执行单测全绿）**：新增 `evals/scenarios/17-multi-issue-parent-required.json` 与 `18-parent-triage-and-archive-defer.json`；`python3 scripts/run-eval.py --validate`（覆盖 18 条场景）、`python3 -m unittest scripts/test-run-eval.py`（含 17/18 正反判别矩阵、跨 `check-docs.sh` 指纹同口径断言与 `references/v2/SKILL.md` 留存/排除断言）与 `python3 scripts/test-check-change.py` 全部退出码 `0`。
- [ ] **AC-6（合规 v2 manifest 与正式门禁）**：实施 PR 交付 `docs/changes/2026-12-04-parent-issue-governance/manifest.json`（`schema: 2`，`rebuild.triggered=true`，覆盖全部变更规则、3 组残留扫描及 `ADR-20261202`/`evals/README.md`/`new-spec.md` R15-R16 语义核对），合并前单交 `manifest-only` 钉扎提交跑 `python3 scripts/check-change.py --manifest ... --base <base> --head HEAD` 退出码 `0` 且 `git diff --check` 无输出。
- [ ] **AC-7（竣工回写与关单归档）**：实施单关单前完成唯一现状文档（含 `evals/README.md` 与双语 README）核对与减法清单核销，并按 `15-records.md` §五将本冻结 spec `git mv` 归档至 `docs/specs/archive/2026-12-04-parent-issue-governance.md`（顶加历史快照头标，免 D3）。

---

## 九、审核修订记录

| 轮次 | 档位 | 发现与处置 | 评论链接 |
|---|---|---|---|
| R1（2026-12-04） | 重审（2 agent：Lane A + Lane B；`base 3409789` → `head e8074e9`） | Lane A 阻断 2 / 高 3（含 F3 需裁决）/ 中 2 / 低 1；Lane B 阻断 3 / 高 2 / 中 3 / 低 0（去重共 9 项）。用户裁决 F3/B-4 采用「源自标记 + 3 类白名单可挂 `#父单`」并批准**全改**：① F1/B-1 按原始字符重算总账（每文件最多 1 处完整 URL、`15-records`/`20-decisions` 非标题 `' / '` 与 4 份长文档无损压实，禁改 5 处含 `' / '` 标题行；必读核试算 `15,360 / 15,500`，全仓 `45,794 / 46,000`）；② F2/B-2 修正 AC-5 为可执行 `python3 scripts/test-check-change.py`；③ F5/B-3 改为任一子单（含最后一张，全部 `N` 张）均严禁提前归档共享/总纲 spec；④ F3/B-4 写入「源自」区分机制与 3 类白名单组级 PR（解耦分支锁与记账归属）；⑤ F4/B-5 补齐 `evals/README.md:9,48` 同步；⑥ F7/B-6 显式保留 `new-spec.md:19` R15/R16 并补 `labels.md:21` 停滞豁免；⑦ F6 补与 `ADR-20261202`（`UH-2`）相容说明；⑧ B-8 在 `test-run-eval.py` 增加跨 `check-docs.sh` 同口径指纹与过渡页留存断言；⑨ F8/B-7 统一「7 份规则触点 + 2 份导航入口」计数并注明 `15-records:54,66`/`labels:33` 无冲突留存。 | 对话原样汇报（尚无 PR） |
| R2（2026-12-04） | 轻审 · 仅复核（1 agent：Lane A；`e8074e9` → `cacf434`） | R1 9/9 全部闭合，**新增 0 阻断 / 0 高** / 1 中（`R2-M1` `20-decisions.md` 扣除 D0 `:8-9` 9 处 `' / '` 后实算 43 处、`-25` 字，必读核 `15,378 / 15,500`、全仓 `45,812 / 46,000`）/ 2 低（`R2-L1` 补三层线 `origin/<集成>`、`R2-L2` `references/README.md:24` 标明压实 9–14 字）。经用户确认按 `26-review-contract.md` §五.3 做 3 处「由 `<ID>` 推出」机械补稿并重跑文档检查绿，单列提交待独立 D3 确认。 | 对话原样汇报（尚无 PR） |
