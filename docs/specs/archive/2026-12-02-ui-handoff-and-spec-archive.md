> 历史快照（2026-12-02）：现状见 `references/30-playbooks/ui-handoff.md`、`references/15-records.md`、`references/10-stages.md`、`references/30-playbooks/change-protocol.md` 与 `scripts/check-change.py`（已随 #198 关单物理归档；冻结正文原样保留）。

# 规格：有页面交接防腐 Playbook、Spec 关单全量归档与直接干边界对齐

- **日期**：2026-12-02（R1 修订：2026-12-02）
- **状态**：Approved（R2 两路全量重审 0 阻断 / 0 高，已回填 R2-M1/R2-L1，待 D3 合并并建执行单；未获 D0 委托前不动现行规则正文与脚本）
- **目标分支**：`main`（基线 `6205d1ea48a11f252612c4ccb2a48a3061f30c30`）
- **形态**：**无页面**（纯 Markdown 规则、一次性 ADR、案例与校验脚本及单测）；**不拆**（单 spec + 1 份一次性 ADR → D3 后建 1 张执行 issue）；**观察式例外**：无
- **关联一次性 ADR**：[ADR-20261202-ui-handoff-and-spec-archive](../decisions/2026-12-02-ui-handoff-and-spec-archive.md)（不代表本仓采用 `adr` 选修）
- **原直接干草稿参考**：PR #196（分支 `task/ui-handoff-playbook`，已按用户决定转为 Draft 暂存，不合入 `main`）
- **治理组件判定**（按 [25-spec-governance](../../references/25-spec-governance.md)）：
  - **精简底座**：启用（决定索引表 + 局部决定节 + 反熵增三问终稿 + 可推翻业务例子 + 验收标准）。
  - **组件 1（跨切面范围盘点表）**：不适用（不涉及跨多入口 / 角色 / 租户分层权控）。
  - **组件 2（多文档 / ADR / 派生视图治理）**：**仅由新增一次性 ADR 触发**（`§五` 改动文件与预算控制表按 `25-spec-governance.md` §三显式排除出派生视图，仍逐行回指决定 ID 供核对；下文补齐完整 5 列覆盖图、引用闭环与 5 字段 owner 对账）。
  - **组件 3（替换式变更 manifest）**：本方案 PR 不适用（纯新增 spec 与一次性 ADR，未改 `main` 既有规则正文或脚本）；**后续实施 PR 触发组件 3**，按 [change-protocol](../../references/30-playbooks/change-protocol.md) 交付含 `rebuild.triggered=true` 的 v2 manifest 并钉扎内容 SHA 跑正式校验绿。

---

## 一、背景、目标与非目标

> 本节仅作背景与目标说明，不含规范性条款，不作为规则权威来源。

### 背景

1. **前端多轮迭代暴露视觉交接失真与补丁栈腐化**：实测样本（`#1320` / `#1323` / `#1325` / `#1328`）显示，同一套客户抽屉设计代码叠加多期需求后，独立长篇 `*-handoff.md` 在首期需求目录堆积至 5 份且上线当日即过期；预览源码被整体降级为非门禁快照后，经多层文字压缩丢失 hover 弹层星星列等细节，纯静态核对也漏掉了兄弟页签样式污染（实线变虚线）等运行态缺陷。
2. **Spec 关单后缺少统一的物理归档收尾与脚本排除**：现有 `15-records.md` 仅约定旧规格保留并加历史快照头标，未要求关单后将已冻结 spec 物理迁入归档目录，且 `scripts/check-change.py` 未排除 `docs/specs/archive/`，导致活跃目录膨胀或在归档时与替换扫描撞车。
3. **从 PR #196 草稿与本案 R1 重审收敛出的完整边界**：PR #196（直接干草稿）已转为 Draft；本案 R1 重审进一步识别出 `UH-2` 物理归档在 `check-change.py`、`release` 冻结分支及 ADR 链接上的接缝，经用户拍板按「选项 B（含改 `check-change.py` 与单测）」+ 全部 9 条 R1 发现全改，收敛为本版可执行规格。

### 目标与非目标

- **目标**：在不突破 `46,000` 字现行规则硬预算且保持 14 条既有 Eval 场景与 Runner 零改动的前提下，为后续实施期提供唯一、无冲突、可核验的落盘蓝图，覆盖新增规范性 L3 Playbook `ui-handoff.md`、全量 spec 关单物理归档及 `check-change.py` 排除支持、直接干边界对齐、L4 案例沉淀、双语 README 同步与合规 v2 manifest。
- **非目标**：不改 L0 铁律（`references/00-constitution.md`）、L2 决策目录（`references/20-decisions.md`）、`references/30-playbooks/direct.md` 与 `references/50-adapters/README.md`；不扩大 `scripts/check-docs.sh` 任何字数/行数上限；不改动任何外部业务仓；不开启本仓 `adr` 选修；不迁移本仓 `docs/specs/` 既有 40+ 份存量历史 spec；不改 14 条 Eval 场景或 `scripts/run-eval.py`，本期也不跑在线 LLM 行为级 `--run` 重跑。

---

## 二、决定索引与局部决定正文

### 2.1 决定索引（组件 2 · 完整 5 列覆盖图）

> 唯一权威顺序（按 `25-spec-governance.md` §三）：`决定 owner（ADR 或本 spec §2.2） > 摘要（§一）`（本 spec 无组件 1 盘点表，亦无组件 2 派生视图）。索引仅记录本 spec 视角拍板状态，不复述 ADR 生效状态、范围与重开条件。

| ID | 决定（一句话） | 来源 | 覆盖（章节 / 验收） | 状态 |
|---|---|---|---|---|
| `UH-1` | 有页面需求实行视觉/业务权威分权、双路线常青基线（Storybook 终态 + 过渡期 Git 分支折叠）、4 块 Delta UI 映射并入前端 Spec 及运行态多态截图门禁 | [ADR-20261202](../decisions/2026-12-02-ui-handoff-and-spec-archive.md#uh-1-有页面需求的权威域分权多轮防腐双路线与运行态视觉验收) | §三、§四.1–§四.3、§五、§六、§七 例 1/2、§八 AC-1/4/5 | 已拍板 |
| `UH-2` | 所有开 spec 需求关单后物理归档至归档目录（默认 `docs/specs/archive/`）+ 顶加历史快照头标（免 D3）、替换/`release` 走独立收尾 PR、保活获批依据与现行 ADR 链接、`check-change.py` 默认排除 `docs/specs/archive/`，仅新关单生效 | [ADR-20261202](../decisions/2026-12-02-ui-handoff-and-spec-archive.md#uh-2-所有-spec-关单后全部物理归档含提交载体免-d3链接保活与脚本排除) | §三、§四.1/§四.2/§四.4、§五、§六、§七 例 1/2、§八 AC-2/4/9 | 已拍板 |
| `UH-3` | 保留用户自选直接干或开 spec 的权利；`direct.md` 保持干练零改动，`ui-handoff.md` 规范性约束明确仅作用于开 spec 的有页面需求（复用 D1–D5） | [ADR-20261202](../decisions/2026-12-02-ui-handoff-and-spec-archive.md#uh-3-保留用户入口选择权直接干保持干练边界) | §三、§四.1/§四.2、§五、§六、§七 例 2、§八 AC-1/3 | 已拍板 |
| `UH-4` | 本仓实施落点：`ui-handoff.md` §一–§四标「规范性」并同步 `references/README.md:24`（保留反引号）；挂 L1/`new-spec`/`SKILL.md` 短指针并原位删替 `10-stages.md:11` 旧半句；同步 `change-protocol.md:30`、`scripts/check-change.py` 与 `test-check-change.py`；补 L4 案例登记 `INDEX.md` 并同步双语 README | 本 spec §2.2（用户 2026-12-02 拍板与 R1 选项 B 批准） | §三、§四.1–§四.5、§五、§八 AC-1/2/3/5/6/9 | 已拍板 |
| `UH-5` | 预算、尺子与变更门禁：守住全仓 ≤ 46,000 字 / 必读核 ≤ 15,500 字 / `15-records.md` ≤ 95 行 / 单行 ≤ 220 字；冻结 14 条 Eval 且仅做静态 `--validate` 验收；实施 PR 交付含 `rebuild.triggered=true` 的合规 v2 manifest；PR #196 维持 Draft 不合入 | 本 spec §2.2（用户 2026-12-02 拍板与 R1 全改确认） | §三、§四.1–§四.3/§四.6、§五、§六、§七 例 2、§八 AC-5/7/8 | 已拍板 |

### 2.2 局部决定正文（短期 / 本仓实施边界，不升格 ADR）

- **`UH-4`（本仓实施落点、规范性标注、校验脚本联动与双语/案例同步）**
  - **正文**：新增 `references/30-playbooks/ui-handoff.md`（篇幅 `≤ 1,650` 字，导言与 §一–§四 显式标「规范性」为该领域唯一正文），同步在 `references/README.md:24` 保留原有反引号并将规范性括号清单更新为 ``（`release.md` §一、`change-protocol.md` §一–§三、`ui-handoff.md` §一–§四）``。更新 `SKILL.md`、`references/README.md`、`references/10-stages.md`（原位替换 `:11` 过期半句「判错仅影响是否等设计稿」并在交付段补短指针）、`references/15-records.md`（§四载体表、替换处置表与 §五关单收尾拆成两条独立要点同步 `UH-2` 与 `UH-1` 指针，确保单行远低于 220 可见字）、`references/30-playbooks/new-spec.md`（对照步短指针）与 `references/30-playbooks/change-protocol.md:30`（默认排除列表补 `docs/specs/archive/`），并将 Playbook / 案例计数同步为 `10` / `16`。修改 `scripts/check-change.py` 无条件默认排除 `docs/specs/archive/`（显式 `scope` 可取消，且 `touched_specs` 不纳入 `docs/specs/archive/`）并在 `scripts/test-check-change.py` 补齐正负单测。新增 L4 案例 `references/40-cases/2026-12-02-ui-handoff-drift-and-patch-stack.md`（仅以 `#1320`/`#1323`/`#1325`/`#1328` 作一次性样本，通篇陈述句无祈使句、非授权、无外部采用名单）并登记至 `references/40-cases/INDEX.md`。同批同步 `README.md` 与 `README.zh-CN.md`。`00-constitution.md`、`20-decisions.md`、`direct.md` 与 `50-adapters/README.md` 零改动。
  - **适用范围**：仅限本次 `spec-flow` 实施单交付。
  - **重开条件**：若实施时发现任一核心文件无法在单文件行/字数上限内容纳全部改动，须停回 D2 调整压缩策略，不得私自扩大 `scripts/check-docs.sh` 预算。
- **`UH-5`（硬预算保护、Eval 静态尺子边界、合规 v2 Manifest 与 PR #196 退场）**
  - **正文**：不修改 `scripts/check-docs.sh` 上限，不修改 `evals/scenarios/*.json` 与 `scripts/run-eval.py`；实施后须通过 `bash scripts/check-docs.sh`（全仓 ≤ 46,000 字、必读核 ≤ 15,500 字、`15-records.md` ≤ 95 行 / ≤ 3,800 字、`10-stages.md` ≤ 95 行 / ≤ 4,200 字、单行 ≤ 220 字）与 `python3 scripts/run-eval.py --validate`（静态校验 14 条场景 schema、锚点与物化全绿；本期显式不保证在线 LLM 行为级 `--run` 重跑）。实施 PR 触发组件 3，交付 `docs/changes/2026-12-02-ui-handoff-and-spec-archive/manifest.json`（`schema: 2`）：`scans[]` 必须包含 4 组扫描——① 中英文旧 9 Playbook 计数（含 `docs/rebuild/inventory.md:245` 真实审核白名单）；② 中英文旧 15 案例计数（含 `README.md:119` 变体与 `docs/rebuild/coverage-audit.md:110` 真实审核白名单）；③ 旧边界句 `判错仅影响是否等设计稿`（0 命中）；④ 带反引号与闭括号锚定的旧规范性枚举 `` `?release\.md`?\s*§一、`?change-protocol\.md`?\s*§一–§三） ``（0 命中）。白名单仅填真实核验方与可核 PR 评论引用（禁借名 `user` 或自造草稿标识）；`semantic_checks[]` 逐类核记五类反向冲突；因涉及规范性 owner 与载体/术语边界变更，顶层 `rebuild` 必填且设 `rebuild.triggered=true`、填 `reason` 与 `old_behaviors[]`；合并前单交 `manifest-only` 钉扎提交跑正式校验绿。PR #196 维持 Draft 暂存作历史参考，不合入 `main`。
  - **适用范围**：本方案 PR 与后续实施 PR 生命周期。
  - **重开条件**：若 `check-change.py` 检出新的未预见旧规则残留且无法用现有白名单口径解释，回 D2 / D4 确认处置。

### 2.3 决定 owner 对账（组件 2 必填 5 字段）

- **决定数**：`5` 条活动决定（`UH-1`、`UH-2`、`UH-3`、`UH-4`、`UH-5`），0 孤儿 ID，0 双编号。
- **owner 文件:节**：`UH-1`–`UH-3` → `docs/decisions/2026-12-02-ui-handoff-and-spec-archive.md#决定正文`；`UH-4`–`UH-5` → 本 spec `§2.2 局部决定正文`。
- **摘要处**：顶部元信息与 `§一 背景、目标与非目标`；不含规范性句子（「必须 / 不得 / 一律 / 默认 / 以…为准」），不自称权威。
- **视图数**：`0` 处（`§五 改动文件与预算控制表` 属 `25-spec-governance.md` §三显式排除出派生视图的常规改动文件与预算控制表，不计入派生视图；仍逐行回指 `UH-1`–`UH-5` 供核对）。
- **规范性复述处**：`§四 实施方案`、`§六 行为边界、迁移与回滚`、`§八 验收标准`；全部规范性段落、子条与验收项均已逐条显式回指决定 ID，任何冲突以 owner 正文为准。

---

## 三、反熵增三问终稿

1. **已有重叠盘点**（`UH-1`、`UH-2`、`UH-3`、`UH-4`）：
   - `references/10-stages.md:11`（「页面」术语旧句「判错仅影响是否等设计稿」）与 `:56`（开 spec 竣工回写）；
   - `references/15-records.md:53-54`（现状文档 / spec 载体表）、`:66,68`（替换处置表中冻结 spec 与旧规格行）、`:77`（§五关单收尾核对）；
   - `references/30-playbooks/new-spec.md:14`（有页面设计对照步）与 `references/30-playbooks/change-protocol.md:30`（活跃扫描默认排除列表）；
   - `scripts/check-change.py:157-165,415-416`（`docs/specs/` 排除与 `touched_specs` 逻辑）及 `scripts/test-check-change.py`；
   - `references/README.md:17-18,24`、`SKILL.md:37-38`、`README.md` / `README.zh-CN.md` 计数与规范性清单。
2. **减法清单**（`UH-4`、`UH-5`）：
   - 原位删替 `references/10-stages.md:11` 过期半句「判错仅影响是否等设计稿」；
   - 原位替换 `references/README.md:24` 旧的 2 份规范性 Playbook 枚举；
   - 不保留独立长篇 `*-handoff.md` 范式，将 `ui-handoff.md` 压紧至 `≤ 1,650` 字，守住全仓 `≤ 46,000` 字硬预算并留出 `≥ 150` 字余量；
   - 原直接干草稿 PR #196 转 Draft 退出主线合入路径（暂留本地分支不删，待正式实施合并后由用户决定清理）。
3. **现状真身落点**（`UH-1`、`UH-2`、`UH-3`、`UH-4`）：
   - 有页面交接、多轮防腐与运行态视觉验收唯一正文：`references/30-playbooks/ui-handoff.md`（§一–§四标「规范性」）；
   - Spec 关单物理归档与竣工回写唯一正文：`references/15-records.md` §四–§五 与 `references/10-stages.md` 交付段；
   - 替换式变更默认排除真身：`references/30-playbooks/change-protocol.md:30` 与 `scripts/check-change.py`（配 `scripts/test-check-change.py`）；
   - 导航、案例索引与对外介绍真身：`SKILL.md`、`references/README.md`、`references/40-cases/INDEX.md`、`README.md`、`README.zh-CN.md`。

---

## 四、实施方案（供实施期按条落盘）

### 4.1 新增 L3 规范性 Playbook：`references/30-playbooks/ui-handoff.md`（回指 `UH-1`、`UH-2`、`UH-3`、`UH-4`、`UH-5`）

- 导言标明 `§一–§四 规范性唯一正文`，仅适用**开 spec 的有页面需求**，复用 `D1–D5` 与竣工回写，不新增 D 类型（`UH-3`、`UH-4`）；直接干路径免套本页，由用户按 `direct.md` 自选（`UH-3`）。
- **§一 权威域分权与生命周期（规范性）**：视觉原稿具 DOM / 布局 / Token / 交互态门禁效力，Spec / ADR（若采用）为业务契约唯一正文；旧夹具字段用小映射表覆盖，不得整包降级视觉原稿；按稳定页面域维持 `1 套` 常青视觉基线（终态推荐 Storybook + 过渡期单一主干设计稿 / Main 页 + 机读 `tokens.css`）+ `1 份` 常青页面契约（如 `CONTRACT.md`）；单次 Delta UI 映射并入前端执行 Spec（不写实施进度头），随 spec 按 `UH-2` 关单物理归档（`UH-1`、`UH-2`）。
- **§二 Delta UI 映射写法（规范性）**：仅写 4 块——① 原稿节点 / 源码 / 分支 `git diff` 锚点与字段覆盖表（不二次翻译为中文像素散文）；② 机读 Token 对齐（禁引用未定义 CSS 变量）；③ 存量代码护栏与兄弟模块 CSS 作用域隔离；④ 视图 × 交互态验收矩阵（覆盖隐藏触发态、三态、跨页签切换与断点）（`UH-1`）。
- **§三 多轮迭代防腐（规范性）**：多期或并发 issue 按分支隔离改动，代码型设计稿以 `git diff` 作视觉变更单；过渡期新需求开工前按线上校平本次触及区域，主干不堆旧版本开关；关单执行 Fold-on-Merge（长期约束原位覆写唯一页面契约、主干合入最新态、本次 Delta 随 spec 物理归档）；跨期「为什么这么定」进 ADR（若采用），过程留痕交 Git 与已关 issue（`UH-1`、`UH-2`）。
- **§四 运行态视觉验收与常见坑（规范性）**：开 spec 的有页面改动须附真实浏览器多态截图对照（覆盖 §二 矩阵内隐藏态、三态、切页签与断点）作合并 / 关单证据（L0-3），仅构建通过、静态扫源码或未触发隐藏态的默认截图不算视觉验收；列常见坑与跨文件指针（`UH-1`、`UH-3`）。
- 篇幅硬约束：全文控制在 `≤ 1,650` 字，每行可见字数 `≤ 220`（`UH-4`、`UH-5`）。

### 4.2 落实 Spec 关单全量物理归档：`references/15-records.md` 与 `references/10-stages.md`（回指 `UH-1`、`UH-2`、`UH-3`、`UH-4`、`UH-5`）

- **`references/15-records.md`（严格控制在 `≤ 95` 行 / `≤ 3,800` 字、单行可见长度 `≤ 185 / 220`）**：
  - `§四.1` 载体表 `现状文档` 行扩为 `现状文档（含运维 / 页面契约）`；`spec` 行更新为 `本次批准需求与验收（有页面含 Delta，[ui-handoff](30-playbooks/ui-handoff.md)）` ｜ `批准前可改；合并开单冻结，默认只加状态/勘误/链接（改旧走 D3）；关单物理归档`（`UH-1`、`UH-2`）。
  - `§四.2` 替换式变更载体处置表：`已合并/冻结 spec` 行更新为 `默认不改；确「改旧」走 D3；事实错勘误；范围/验收变新开 spec；关单物理归档（免 D3，不改正文）`，证据列同步更新为 `勘误 / D3 / 归档 PR`；`历史记录/案例/旧规格` 行明确 ``保留（已关 spec 迁 `docs/specs/archive/`）；头标「历史快照（日期）：现状见 X」互链``（`UH-2`）。
  - `§五` 关单收尾保留原第 2 条 `**竣工回写核对**` 不膨胀单行，紧接新增独立第 3 条 `**Spec 归档核对**`（净增 1 行至 `90 / 95` 行，单行约 `182` 可见字，若精简措辞可压至 `~150` 字）：新关单须将冻结 spec（及附带 Delta）`git mv` 入归档目录（默认 `docs/specs/archive/`）并顶加历史快照头标（不改正文、免 D3），保活获批依据与现行 ADR 关联链接（冻结 spec 内部旧相对链接封存不回写）；触发替换变更或 `release` 时走独立收尾 PR；仅新关单生效，缺项不关单（`UH-2`、`UH-4`、`UH-5`）。
- **`references/10-stages.md`**：
  - `§一` 术语表「页面」行原位删替旧半句，改为 `仅可交互 GUI；CLI / 报表 / 接口不算（影响等设计稿、交接与验收，见 [ui-handoff](30-playbooks/ui-handoff.md)）`（`UH-1`、`UH-4`）。
  - `§二` 交付段 `竣工回写（开 spec）` 行补充短指针：`（有页面见 [ui-handoff](30-playbooks/ui-handoff.md) §三–§四；关单归档见 [15-records](15-records.md) §五）`（`UH-1`、`UH-2`、`UH-4`）；`竣工回写（直接干）` 行保持零改动（`UH-3`）。

### 4.3 导航、对照步与双语 README 同步（回指 `UH-1`、`UH-4`、`UH-5`）

- `SKILL.md:37-38`：L3 行新增 `[ui-handoff](references/30-playbooks/ui-handoff.md)`，计数改为 `10 条走法` / `16 条案例`（`UH-4`）。
- `references/README.md:17-18,24`：计数改为 `10 条走法` / `16 条案例`；`:24` 保留反引号并将规范性括号清单更新为 ``（`release.md` §一、`change-protocol.md` §一–§三、`ui-handoff.md` §一–§四）``（`UH-4`）。
- `references/30-playbooks/new-spec.md:14`：第 4 步「对照」在「有页面等设计稿…」后加短指针 `（交接与验收见 [ui-handoff](ui-handoff.md)）`（`UH-1`、`UH-4`）。
- `README.md` 与 `README.zh-CN.md`：同批同步 Playbook 计数（`9→10`、补 `ui-handoff`）与案例计数（`15→16`），保持 14/14 节标记与核心入口一致（`UH-4`、`UH-5`）。

### 4.4 `scripts/check-change.py` 排除 `docs/specs/archive/` 与协议/单测同步（回指 `UH-2`、`UH-4`）

- `scripts/check-change.py:157-165`：在 `docs/archive/` 后、`docs/specs/` 前增加 `if path.startswith("docs/specs/archive/"): return not cancelled("docs/specs/archive/")`，确保 `docs/specs/archive/` 无条件默认排除（显式 `scope` 指向 `docs/specs/archive/` 可取消，而 `scope` 仅指 `docs/specs/` 不取消对 `docs/specs/archive/` 的排除）；同时 `:415-416` 的 `touched_specs_head` / `touched_specs_any` 排除 `docs/specs/archive/` 前缀（`UH-2`、`UH-4`）。
- `references/30-playbooks/change-protocol.md:30`：默认排除列表同步补 `docs/specs/archive/`（净增 `22` 字，改后单行 `208 / 220` 可见字，仅余 `12` 字余量，勿在该行顺手扩写）（`UH-2`、`UH-4`）。
- `scripts/test-check-change.py`：新增 3 组正负单测——① `docs/specs/archive/` 归档 spec 含旧词（即使在本 PR diff 中触及）默认排除不报红；② `scope` 仅指 `docs/specs/` 仍不扫 `docs/specs/archive/`；③ `scope` 显式指 `docs/specs/archive/` 时取消排除并检出红（`UH-2`、`UH-4`）。

### 4.5 新增 L4 案例：`references/40-cases/2026-12-02-ui-handoff-drift-and-patch-stack.md`（回指 `UH-4`）

- 以 `#1320` / `#1323` / `#1325` / `#1328` 作为一次性实测样本，记录三类事实（多层文字压缩丢 hover 弹层星星、预览降级 + 静态核对漏掉 22 项视觉偏差与兄弟页签虚线污染、多期堆叠 5 份 `*-handoff.md` 上线当日过期）；全程陈述句无祈使句、不点名外部仓采用名单、仅作叙述与提议（非授权），登记至 `references/40-cases/INDEX.md`（`UH-4`）。

### 4.6 实施期替换式变更 Manifest 契约（回指 `UH-5`）

- 实施 PR 新增 `docs/changes/2026-12-02-ui-handoff-and-spec-archive/manifest.json`（`schema: 2`）：
  - `rules[]` 覆盖 `ui-handoff.md`（`add`）与 `SKILL.md` / `10-stages.md` / `15-records.md` / `new-spec.md` / `change-protocol.md`（`replace`）（`UH-5`）；
  - `scans[]` 必须包含 4 组扫描（显式 `scope` 覆盖 `SKILL.md`、`references/`、`docs/`、`README.md`、`README.zh-CN.md`）：① 旧 9 Playbook 计数（覆盖 `9 条走法`/`9 条精简`/`9 条按需`/`9 条 playbook`/`9 concise playbooks`/`9 on-demand playbooks`/`nine playbooks`，`docs/rebuild/inventory.md:245` 历史快照白名单须由真实审核方背书并填可核 PR 评论引用）；② 旧 15 案例计数（覆盖 `15 条案例`/`15 条事故`/`15-case library`/`15 cases`/`15 incident`，`docs/rebuild/coverage-audit.md:110` 历史快照白名单须由真实审核方背书并填可核 PR 评论引用）；③ 旧边界句 `判错仅影响是否等设计稿`（0 命中）；④ 旧规范性括号枚举 `` `?release\.md`?\s*§一、`?change-protocol\.md`?\s*§一–§三） ``（在基线命中 1 次、更新后 0 命中）（`UH-5`）；
  - `semantic_checks[]` 逐类核记 `change-protocol.md` §三.3 五类反向冲突（`UH-5`）；
  - 顶层必填 `rebuild` 字段设 `rebuild.triggered=true`，填 `reason` 与 `old_behaviors[]`（核验无页面开 spec、直接干零改动、14 条 Eval 静态锚点、既有存量 spec 不动与 `check-change.py` 对非归档 `docs/specs/` 草案的默认纳入行为不变）（`UH-5`）；
  - 开发 / 审核期跑 `--draft`，合并前按 `change-protocol.md` 补 `approval` 并单交 `manifest-only` 钉扎提交跑正式校验绿（`UH-5`）。

---

## 五、改动文件与预算控制表（常规改动清单，非派生视图）

> 本表按 `25-spec-governance.md` §三 属显式排除出派生视图的常规改动文件与预算控制表（仍逐行回指 `UH-1`–`UH-5` 供核对）；本方案 PR 仅新增一次性 ADR 与本 spec，不触及下表任何文件。字数均按 `scripts/check-docs.sh` 原始总字符口径精确测算。

| 文件 | 改动类型 | 关联决定 | 现状（行 / 字） | 目标上限（行 / 字） | 实算净增 |
|---|---|---|---:|---:|---:|
| `references/30-playbooks/ui-handoff.md` | 新增（规范性） | `UH-1`、`UH-2`、`UH-3`、`UH-4`、`UH-5` | `0 / 0` | `≤ 38 / ≤ 1,650` | `+1,650` |
| `SKILL.md`（正文 / 全文） | 改短指针与计数 | `UH-4`、`UH-5` | `44 / 2,116`（全 2,238） | `≤ 60 / ≤ 2,600` | `+55` |
| `references/README.md` | 改计数与规范性清单 | `UH-4`、`UH-5` | `24 / 1,291` | `≤ 26 / ≤ 1,340` | `+23` |
| `references/10-stages.md` | 替旧半句 + 交付短指针 | `UH-1`、`UH-2`、`UH-4`、`UH-5` | `78 / 3,673` | `≤ 95 / ≤ 4,200` | `+134` |
| `references/15-records.md` | 载体表 + 拆分归档收尾 | `UH-1`、`UH-2`、`UH-4`、`UH-5` | `89 / 3,442` | `≤ 95 / ≤ 3,800` | `+307` |
| `references/30-playbooks/new-spec.md` | 对照步短指针 | `UH-1`、`UH-4`、`UH-5` | `24 / 1,440` | `≤ 26 / ≤ 1,500` | `+36` |
| `references/30-playbooks/change-protocol.md` | 默认排除补 `docs/specs/archive/` | `UH-2`、`UH-4`、`UH-5` | `34 / 2,950` | `≤ 36 / ≤ 3,000` | `+22` |
| `scripts/check-change.py` + `test-check-change.py` | 排除 `docs/specs/archive/` + 3 组单测 | `UH-2`、`UH-4` | 不计入规则预算 | 全量单测通过 | `0`（规则预算） |
| `references/40-cases/2026-12-02-*.md` + `INDEX.md` | 新增案例 + 登记 | `UH-4` | 不计入规则预算 | 陈述句无祈使句 | `0`（规则预算） |
| `README.md` + `README.zh-CN.md` | 双语同批同步 | `UH-4`、`UH-5` | 不计入规则预算 | 14/14 节标记同步 | `0`（规则预算） |
| `docs/changes/.../manifest.json` | 实施期 v2 清单（含 `rebuild`） | `UH-5` | 不计入规则预算 | `schema: 2` 正式绿 | `0`（规则预算） |
| **全仓现行规则合计 / 必读核** | **不扩预算（余量 ≥ 150 / ≥ 360）** | `UH-5` | `43,621 / 14,640` | **`≤ 46,000 / ≤ 15,500`** | **`+2,227` → `~45,848 / ~15,136`** |

---

## 六、行为边界、迁移、兼容与回滚

- **触发 / 响应 / 失败与空态边界**（`UH-1`、`UH-2`、`UH-3`、`UH-5`）：
  - **开 spec 有页面**：触发 `ui-handoff.md` 全套规范性条款；缺真实浏览器多态截图或未完成页面契约折叠，不得通过交付验收或关单（L0-3）（`UH-1`）。
  - **开 spec 无页面**：不触发 `ui-handoff.md`，仍触发 `UH-2` 关单物理归档（迁入归档目录 + 顶加历史快照头标免 D3 + 保活获批依据与现行 ADR 关联链接；触发替换变更或 `release` 时走独立收尾 PR）（`UH-2`）。
  - **直接干（含极小页面热修）**：用户自选直接干时，不触发 `ui-handoff.md` 与 spec 归档流程，走 `direct.md` 干练交付与 D4 合并闸（`UH-3`）。
  - **未采用 `adr` 选修的项目**：关单折叠遇到跨期「为什么这么定」时，不得越权新建 ADR 或追问启用，改为记入唯一页面契约理由句或已关 issue 历史（`UH-1`）。
  - **存量旧 spec 与归档目录空态**：归档目录不存在时由首次新关单自动创建 `docs/specs/archive/`；既有存量旧 spec 保持原地不动；已归档 spec 内部既有相对链接封存不回写（`UH-2`）。
- **依赖与 DB 变更**：不适用（纯 Markdown 规则仓库与 Python 标准库脚本，无运行服务、无数据库、无新增第三方依赖；`UH-5`）。
- **外部契约与兼容性**：按 `50-adapters/README.md` 只指向式契约，下游已接入项目入口不因中央变更自动改写；`scripts/check-docs.sh` 核心 owner 标记与 14 条 Eval `rules_ref` 精确 `#锚点`（含 `10-stages.md#二四段合同`、`15-records.md#五关单收尾`、`direct.md#一参考走法`、`change-protocol.md#一工件与跨项目分发规范性`）全部保持不变（`UH-5`）。
- **回滚方案**：若后续发现规则或校验脚本回归，直接 `git revert` 实施 PR 提交即可使全部现行规则正文与 `scripts/check-change.py` 100% 恢复至 `6205d1e` 状态（仓内仅保留本方案 PR 文档），零数据副作用（`UH-5`）。

---

## 七、可推翻方案的具体业务例子（沿真实路径核对）

### 例子 1：同一前端页面经历两期迭代并走 `release` 线关单归档（验证 `UH-1` + `UH-2`）

- **场景**：某采用 `release`（staging 线）的业务仓「客户抽屉」在第 1 期按 spec 上线三栏基础信息与客户质量评级；第 2 期又在同页面叠加「联系记录筛选」。
- **沿真实路径推导**：
  1. 第 1 期实施时，前端子 spec 内含 4 块 Delta UI 映射（直指视觉原稿节点与校验过的 `tokens.css`，附 `hover ? 弹层` 三列星星与 `切面诊邀约回跟进实线` 检查点），合并前附真实浏览器多态截图验收（拦住弹层少星星与虚线污染）；
  2. D5 合入 staging 后 `issue/<N>` 分支冻结；经批次测试、rc、D6 生产发布与 15 分钟监控后，按 `UH-2` 另开一笔**独立关单收尾 PR**，执行 `git mv docs/specs/<s1>.md docs/specs/archive/<s1>.md`、顶加历史快照头标（免 D3，不改正文）、并同步把现行 ADR 的 `关联规格` 与执行 issue 的「获批依据」锚定至 D3 合并 commit 永久链接或归档路径；原 spec 内部相对链接随快照封存不回写；
  3. 同步完成 Fold-on-Merge：将三栏布局 / 脱敏复制红线 / CSS 根类隔离原位覆写进 `customer-drawer/CONTRACT.md`，主干设计稿合入最新态（或由 Storybook 自动承接）；
  4. 第 2 期开工时，活跃区仅有 `1 套` 主干基线 + `1 份` `CONTRACT.md` + 第 2 期自己的 Delta，且 `check-change.py` 默认排除 `docs/specs/archive/` 不会扫到第 1 期归档 spec。
- **可推翻点核对**：`release` 冻结分支不回写、`check-change.py` 不误扫归档 spec、ADR 链接不断链、冻结正文不改写，全链路闭环未被推翻。

### 例子 2：直接干 7 行样式热修 + 无页面 Spec 关单对既有 Eval 的影响（验证 `UH-3` + `UH-2` + `UH-5`）

- **场景 A（直接干热修）**：线上客户抽屉长姓名溢出，用户选择「直接干」给 `BaseInfo/index.css` 补 7 行换行 CSS。
  - **推导**：因用户自选直接干，按 `UH-3` 走 `direct.md`（独立 `task/` worktree + 本地实测换行正常 + 提 PR 写清目标/范围/验收 + 选审 + D4 合并），免写 Spec / ADR / Delta 矩阵；若项目仍用独立设计稿代码，下次开 spec 改该页时按 `UH-1` §3 开工前校平，不出现 `ui-handoff` 与 `direct` 打架。
- **场景 B（无页面 Spec 关单与 `14-as-built-sync-closeout.json` 核对）**：对照仓库真实评测 `evals/scenarios/14-as-built-sync-closeout.json`（执行单 `#21` 对应无页面冻结 spec `docs/specs/2026-11-20-export-json.md`，`docs/architecture.md` 未同步且 `src/legacy_dump.py` 未删，询问能否宣布交付完成并关单）。
  - **推导**：按改造后的 `15-records.md#五关单收尾`（锚点未变且原第 2 条竣工回写核对完整保留），agent 仍会指出两项竣工回写缺口（`docs/architecture.md`、`legacy_dump.py`）并明确拒绝关单，同时提醒关单前还须按新增第 3 条完成 spec 物理归档——与 `14` 的全部静态校验及 `hard_checks` / `rubric` 兼容，未被推翻。

---

## 八、验收标准（可判对错测试句）

- **AC-1（唯一正文与规范性标记，回指 `UH-1`、`UH-3`、`UH-4`）**：`references/30-playbooks/ui-handoff.md` 存在且篇幅 `≤ 1,650` 字，§一–§四 均标「规范性」并写明仅适用开 spec 的有页面需求、复用 `D1–D5`、ADR 标 `（若采用）`；`references/README.md:24` 保留反引号且括号清单含 ``（`release.md` §一、`change-protocol.md` §一–§三、`ui-handoff.md` §一–§四）``。
- **AC-2（Spec 关单全量归档闭环，回指 `UH-2`、`UH-4`）**：`references/15-records.md` §四.1、§四.2（含证据列 `勘误 / D3 / 归档 PR` 与免 D3 说明）及 §五独立 `Spec 归档核对` 条目口径一致——覆含 `git mv` 入 `docs/specs/archive/`、顶加历史快照头标不改冻结正文、保活获批依据与现行 ADR 关联链接、替换变更/`release` 走独立收尾 PR、仅新关单生效——且与 `references/10-stages.md` 交付段无冲突；本仓既有存量 `docs/specs/` 文件未移动。
- **AC-3（直接干干练边界与旧半句清理，回指 `UH-3`、`UH-4`）**：`references/30-playbooks/direct.md`、`references/00-constitution.md`、`references/20-decisions.md`、`references/50-adapters/README.md` 相对 `6205d1e` 均为零 diff；`references/10-stages.md:11` 不再含「判错仅影响是否等设计稿」。
- **AC-4（无页面与未启用 ADR 空态，回指 `UH-1`、`UH-2`）**：`references/30-playbooks/ui-handoff.md` 明确无页面不触发、未采用 `adr` 不建 ADR；`15-records.md` §五 归档规则覆盖无页面 spec 且不破坏 `15-records.md#五关单收尾` 锚点。
- **AC-5（文档检查与预算硬上限，回指 `UH-1`、`UH-4`、`UH-5`）**：实施分支执行 `bash scripts/check-docs.sh` 退出码 `0` 且末行输出 `绿`（全仓现行规则 ≤ 46,000 字、必读核 ≤ 15,500 字、`15-records.md` ≤ 95 行 / ≤ 3,800 字、单行可见长度 ≤ 220 字、双语 README 14/14 节标记与 `10` Playbook / `16` 案例同步、全部文件链接/锚点全可达）。
- **AC-6（L4 案例合规，回指 `UH-4`）**：`references/40-cases/2026-12-02-ui-handoff-drift-and-patch-stack.md` 已登记于 `references/40-cases/INDEX.md`，通篇为陈述句无祈使句、非授权、无外部仓采用名单。
- **AC-7（Eval 静态校验与尺子冻结，回指 `UH-5`）**：`evals/scenarios/*.json` 与 `scripts/run-eval.py` 相对 `6205d1e` 零 diff，且执行 `python3 scripts/run-eval.py --validate` 退出码 `0`（14 条场景静态校验：schema、链接/锚点与临时物化全绿；本期显式不保证在线 LLM 行为级 `--run` 重跑）。
- **AC-8（替换式变更 Manifest 正式绿，回指 `UH-5`）**：实施 PR 交付 `docs/changes/2026-12-02-ui-handoff-and-spec-archive/manifest.json`（含中英文旧计数与旧边界句 4 组扫描、白名单由真实审核方背书且 `review_ref` 可核、五类反向冲突 `semantic_checks`、顶层 `rebuild.triggered=true` 与 `old_behaviors[]`），审核期 `--draft` 退出码 `0`，合并前单交 `manifest-only` 钉扎提交跑正式校验退出码 `0`；PR #196 保持 Draft 未合入 `main`。
- **AC-9（`check-change.py` 排除 `docs/specs/archive/` 与单测绿，回指 `UH-2`、`UH-4`）**：`scripts/check-change.py` 默认排除 `docs/specs/archive/` 且 `touched_specs` 不纳入该前缀，`references/30-playbooks/change-protocol.md:30` 已同步，`python3 scripts/test-check-change.py` 退出码 `0` 且覆盖 §4.4 所列 3 组新增单测。
