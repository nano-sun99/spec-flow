# 规格：有页面交接防腐 Playbook、Spec 关单全量归档与直接干边界对齐

- **日期**：2026-12-02
- **状态**：Draft（待 D2 审核与确认；未获 D3 合并与 D0 委托前不动现行规则正文）
- **目标分支**：`main`（基线 `6205d1ea48a11f252612c4ccb2a48a3061f30c30`）
- **形态**：**无页面**（纯 Markdown 规则、一次性 ADR、案例与既有脚本校验）；**不拆**（单 spec + 1 份一次性 ADR → D3 后建 1 张执行 issue）；**观察式例外**：无
- **关联一次性 ADR**：[ADR-20261202-ui-handoff-and-spec-archive](../decisions/2026-12-02-ui-handoff-and-spec-archive.md)（不代表本仓采用 `adr` 选修）
- **原直接干草稿参考**：PR #196（分支 `task/ui-handoff-playbook`，已按用户决定转为 Draft 暂存，不合入 `main`）
- **治理组件判定**（按 [25-spec-governance](../../references/25-spec-governance.md)）：
  - **精简底座**：启用（决定索引表 + 局部决定节 + 反熵增三问终稿 + 可推翻业务例子 + 验收标准）。
  - **组件 1（跨切面范围盘点表）**：不适用（不涉及跨多入口 / 角色 / 租户分层权控）。
  - **组件 2（多文档 / ADR / 派生视图治理）**：**启用**（本次新增一次性 ADR `ADR-20261202-ui-handoff-and-spec-archive`，且含改动文件与预算控制表视图；下文补齐完整 5 列覆盖图、引用闭环与 5 字段 owner 对账）。
  - **组件 3（替换式变更 manifest）**：本方案 PR 不适用（纯新增 spec 与一次性 ADR，未改 `main` 既有规则正文）；**后续实施 PR 触发组件 3**，按 [change-protocol](../../references/30-playbooks/change-protocol.md) 交付 v2 manifest 并钉扎内容 SHA 跑正式校验绿。

---

## 一、背景、目标与非目标

> 本节仅作背景与目标说明，不含规范性条款，不作为规则权威来源。

### 背景

1. **前端多轮迭代暴露视觉交接失真与补丁栈腐化**：实测样本（`#1320` / `#1323` / `#1325` / `#1328`）显示，同一套客户抽屉设计代码叠加多期需求后，独立长篇 `*-handoff.md` 在首期需求目录堆积至 5 份且上线当日即过期；预览源码被整体降级为非门禁快照后，经多层文字压缩丢失 hover 弹层星星列等细节，纯静态核对也漏掉了兄弟页签样式污染（实线变虚线）等运行态缺陷。
2. **Spec 关单后缺少统一的物理归档收尾**：现有 `15-records.md` 仅约定旧规格保留并加历史快照头标，未要求关单后将已冻结 spec 物理迁入归档目录，导致活跃 `docs/specs/` 随迭代膨胀。
3. **前期直接干草稿 PR #196 的 R1 审出 7 处规则接缝**：包括 `manifest.json` 借名白名单、`ui-handoff.md` 缺「规范性」标记与 `references/README.md:24` 漏同步、`10-stages.md:11` 残留过期半句、全量 spec 归档越界未定义、直接干改页面边界悬空、`ADR（若采用）` 漏加、以及 `scans[]` / `semantic_checks[]` 漏检。经用户拍板，将 PR #196 转 Draft，改为通过本 spec + 一次性 ADR 按完整规范路径闭合上述全部问题。

### 目标与非目标

- **目标**：在不突破 `46,000` 字现行规则硬预算且不改动 14 条既有 Eval 尺子的前提下，为后续实施期提供唯一、无冲突、可核验的落盘蓝图，覆盖新增规范性 L3 Playbook `ui-handoff.md`、全量 spec 关单物理归档规则、直接干边界对齐、L4 案例沉淀、双语 README 同步与合规 v2 manifest。
- **非目标**：不改 L0 铁律（`references/00-constitution.md`）、L2 决策目录（`references/20-decisions.md`）、`references/30-playbooks/direct.md` 与 `references/50-adapters/README.md`；不扩大 `scripts/check-docs.sh` 任何字数/行数上限；不改动任何外部业务仓；不开启本仓 `adr` 选修；不迁移本仓 `docs/specs/` 既有 40+ 份存量历史 spec；不改 14 条 Eval 场景或 Runner。

---

## 二、决定索引与局部决定正文

### 2.1 决定索引（组件 2 · 完整 5 列覆盖图）

> 唯一权威顺序（按 `25-spec-governance.md` §三）：`决定 owner（ADR 或本 spec §2.2） > 派生视图（§五） > 摘要（§一）`。索引仅记录本 spec 视角拍板状态，不复述 ADR 生效状态、范围与重开条件。

| ID | 决定（一句话） | 来源 | 覆盖（章节 / 验收） | 状态 |
|---|---|---|---|---|
| `UH-1` | 有页面需求实行视觉/业务权威分权、双路线常青基线（Storybook 终态 + 过渡期 Git 分支折叠）、4 块 Delta UI 映射并入前端 Spec 及运行态多态截图门禁 | [ADR-20261202](../decisions/2026-12-02-ui-handoff-and-spec-archive.md#uh-1-有页面需求的权威域分权多轮防腐双路线与运行态视觉验收) | §三、§四.1/§四.3、§五、§六、§七 例 1、§八 AC-1/2/3/5 | 已拍板 |
| `UH-2` | 所有开 spec 需求关单后将冻结 spec（及附带 Delta）物理归档至归档目录（默认 `docs/specs/archive/`）+ 顶部加历史快照头标、保活获批依据链接，仅新关单生效 | [ADR-20261202](../decisions/2026-12-02-ui-handoff-and-spec-archive.md#uh-2-所有-spec-关单后全部物理归档) | §三、§四.2/§四.3、§五、§六、§七 例 2、§八 AC-1/2/4 | 已拍板 |
| `UH-3` | 保留用户自选直接干或开 spec 的权利；`direct.md` 保持干练零改动，`ui-handoff.md` 规范性约束明确仅作用于开 spec 的有页面需求（复用 D1–D5） | [ADR-20261202](../decisions/2026-12-02-ui-handoff-and-spec-archive.md#uh-3-保留用户入口选择权直接干保持干练边界) | §三、§四.1/§四.3、§五、§六、§七 例 2、§八 AC-1/3 | 已拍板 |
| `UH-4` | 本仓实施落点：`ui-handoff.md` §一–§四标「规范性」并同步 `references/README.md:24`；挂载 L1/`new-spec`/`SKILL.md` 短指针并原位删替 `10-stages.md:11` 旧半句；补 L4 案例登记 `INDEX.md` 并同步双语 README | 本 spec §2.2（用户 2026-12-02 拍板） | §三、§四.1–§四.4、§五、§八 AC-1/2/5/6 | 已拍板 |
| `UH-5` | 预算、尺子与变更门禁：守住全仓 ≤ 46,000 字 / 必读核 ≤ 15,500 字 / `15-records.md` ≤ 95 行 / 单行 ≤ 220 字；冻结 14 条 Eval；实施 PR 交付合规 v2 manifest（闭合原 R1 全部 7 项）；PR #196 维持 Draft 不合入 | 本 spec §2.2（用户 2026-12-02 拍板） | §三、§四.5、§五、§六、§八 AC-5/6/7/8 | 已拍板 |

### 2.2 局部决定正文（短期 / 本仓实施边界，不升格 ADR）

- **`UH-4`（本仓实施落点、规范性标注与双语/案例同步）**
  - **正文**：新增 `references/30-playbooks/ui-handoff.md` 且导言与 §一–§四 显式标「规范性」为该领域唯一正文，同时在 `references/README.md:24` 括号清单补入 `ui-handoff.md §一–§四`。更新 `SKILL.md`、`references/README.md`、`references/10-stages.md`（原位替换 `:11` 过期半句「判错仅影响是否等设计稿」并在交付段补短指针）、`references/15-records.md`（§四载体表、替换处置表与 §五关单收尾同步 `UH-2` 与 `UH-1` 指针）、`references/30-playbooks/new-spec.md`（对照步短指针），并将 Playbook / 案例计数同步为 `10` / `16`。新增 L4 案例 `references/40-cases/2026-12-02-ui-handoff-drift-and-patch-stack.md`（仅以 `#1320`/`#1323`/`#1325`/`#1328` 作一次性样本，通篇陈述句无祈使句、非授权、无外部采用名单）并登记至 `references/40-cases/INDEX.md`。同批同步 `README.md` 与 `README.zh-CN.md`。`00-constitution.md`、`20-decisions.md`、`direct.md` 与 `50-adapters/README.md` 零改动。
  - **适用范围**：仅限本次 `spec-flow` 实施单交付。
  - **重开条件**：若实施时发现任一核心文件无法在单文件行/字数上限内容纳全部改动，须停回 D2 调整切分或压缩策略，不得私自扩大 `scripts/check-docs.sh` 预算。
- **`UH-5`（硬预算保护、Eval 冻结、合规 v2 Manifest 与 PR #196 退场）**
  - **正文**：不修改 `scripts/check-docs.sh` 上限，不修改 `evals/scenarios/*.json` 与 `scripts/run-eval.py`；实施后须通过 `bash scripts/check-docs.sh`（全仓 ≤ 46,000 字、必读核 ≤ 15,500 字、`15-records.md` ≤ 95 行 / ≤ 3,800 字、`10-stages.md` ≤ 95 行 / ≤ 4,200 字、单行 ≤ 220 字）与 `python3 scripts/run-eval.py --validate`。实施 PR 触发组件 3，交付 `docs/changes/2026-12-02-ui-handoff-and-spec-archive/manifest.json`（`schema: 2`）：`scans[]` 必须同时扫描旧计数词（`9` Playbook / `15` 案例）与被替换旧边界句（`判错仅影响是否等设计稿`、`release.md §一、change-protocol.md §一–§三`）；白名单仅填真实核验方与可核 PR 评论引用（禁止借名 `user` 或自造草稿标识）；`semantic_checks[]` 逐类核记五类反向冲突；合并前单交 `manifest-only` 钉扎提交并跑通正式校验。PR #196 维持 Draft 暂存作历史参考，不合入 `main`。
  - **适用范围**：本方案 PR 与后续实施 PR 生命周期。
  - **重开条件**：若 `check-change.py` 检出新的未预见旧规则残留且无法用现有白名单口径解释，回 D2 / D4 确认处置。

### 2.3 决定 owner 对账（组件 2 必填 5 字段）

- **决定数**：`5` 条活动决定（`UH-1`、`UH-2`、`UH-3`、`UH-4`、`UH-5`），0 孤儿 ID，0 双编号。
- **owner 文件:节**：`UH-1`–`UH-3` → `docs/decisions/2026-12-02-ui-handoff-and-spec-archive.md#决定正文`；`UH-4`–`UH-5` → 本 spec `§2.2 局部决定正文`。
- **摘要处**：顶部元信息与 `§一 背景、目标与非目标`；不含规范性句子（「必须 / 不得 / 一律 / 默认 / 以…为准」），不自称权威。
- **视图数**：`1` 处（`§五 改动文件与预算控制表`，非跨切面范围盘点表，逐行已回指 `UH-1`–`UH-5`）。
- **规范性复述处**：`§四 实施方案`、`§六 行为边界、迁移与回滚`、`§八 验收标准`；全部规范性段落与验收项均已显式回指决定 ID，任何冲突以 owner 正文为准。

---

## 三、反熵增三问终稿

1. **已有重叠盘点**（`UH-1`、`UH-2`、`UH-3`、`UH-4`）：
   - `references/10-stages.md:11`（「页面」术语旧句「判错仅影响是否等设计稿」）与 `:56`（开 spec 竣工回写）；
   - `references/15-records.md:53-54`（现状文档 / spec 载体表）、`:66,68`（替换处置表中冻结 spec 与旧规格行）、`:77`（§五关单收尾竣工回写核对）；
   - `references/30-playbooks/new-spec.md:14`（有页面设计对照步）；
   - `references/README.md:17-18,24`（Playbook/案例计数与规范性 Playbook 括号清单）及 `SKILL.md:37-38`、`README.md` / `README.zh-CN.md` 计数与列表。
2. **减法清单**（`UH-4`、`UH-5`）：
   - 原位删替 `references/10-stages.md:11` 过期半句「判错仅影响是否等设计稿」；
   - 替换 `references/README.md:24` 旧的 2 份规范性 Playbook 枚举，避免与新规范性 Playbook 打架；
   - 不保留独立长篇 `*-handoff.md` 范式，在 `ui-handoff.md` 正文内删减冗余复述（目标 `≤ 1,850` 字，保持全仓 `≤ 46,000` 字）；
   - 原直接干草稿 PR #196 转 Draft 退出主线合入路径（不删历史分支，待正式实施合并后由用户决定清理）。
3. **现状真身落点**（`UH-1`–`UH-4`）：
   - 有页面交接、多轮防腐与运行态视觉验收唯一正文：`references/30-playbooks/ui-handoff.md`（§一–§四标「规范性」）；
   - Spec 关单物理归档与竣工回写唯一正文：`references/15-records.md` §四–§五 与 `references/10-stages.md` 交付段；
   - 导航、案例索引与对外介绍真身：`SKILL.md`、`references/README.md`、`references/40-cases/INDEX.md`、`README.md`、`README.zh-CN.md`。

---

## 四、实施方案（供实施期按条落盘）

### 4.1 新增 L3 规范性 Playbook：`references/30-playbooks/ui-handoff.md`（回指 `UH-1`、`UH-3`、`UH-4`、`UH-5`）

- 导言标明 `§一–§四 规范性唯一正文`，仅适用**开 spec 的有页面需求**，复用 `D1–D5` 与竣工回写，不新增 D 类型（`UH-3`、`UH-4`）；直接干路径免套本页，由用户按 `direct.md` 自选（`UH-3`）。
- **§一 权威域分权与生命周期（规范性）**：视觉原稿具 DOM / 布局 / Token / 交互态门禁效力，Spec / ADR（若采用）为业务契约唯一正文；旧夹具字段用小映射表覆盖，不得整包降级视觉原稿；按稳定页面域维持 `1 套` 常青视觉基线（终态推荐 Storybook + 过渡期单一主干设计稿 / Main 页 + 机读 `tokens.css`）+ `1 份` 常青页面契约（如 `CONTRACT.md`）；单次 Delta UI 映射并入前端执行 Spec（不写实施进度头），随 spec 按 `UH-2` 关单物理归档（`UH-1`、`UH-2`）。
- **§二 Delta UI 映射写法（规范性）**：仅写 4 块——① 原稿节点 / 源码 / 分支 `git diff` 锚点与字段覆盖表（不二次翻译为中文像素散文）；② 机读 Token 对齐（禁引用未定义 CSS 变量）；③ 存量代码护栏与兄弟模块 CSS 作用域隔离；④ 视图 × 交互态验收矩阵（覆盖隐藏触发态、三态、跨页签切换与断点）（`UH-1`）。
- **§三 多轮迭代防腐（规范性）**：多期或并发 issue 按分支隔离改动，代码型设计稿以 `git diff` 作视觉变更单；过渡期新需求开工前按线上校平本次触及区域，主干不堆旧版本开关；关单执行 Fold-on-Merge（长期约束原位覆写唯一页面契约、主干合入最新态、本次 Delta 随 spec 物理归档）；跨期「为什么这么定」进 ADR（若采用），过程留痕交 Git 与已关 issue（`UH-1`、`UH-2`）。
- **§四 运行态视觉验收与常见坑（规范性）**：开 spec 的有页面改动须附真实浏览器多态截图对照（覆盖 §二 矩阵内隐藏态、三态、切页签与断点）作合并 / 关单证据（L0-3），仅构建通过、静态扫源码或未触发隐藏态的默认截图不算视觉验收；列常见坑与跨文件指针（`UH-1`、`UH-3`）。
- 篇幅硬约束：全文控制在 `≤ 1,850` 字，每行可见字数 `≤ 220`（`UH-5`）。

### 4.2 落实 Spec 关单全量物理归档：`references/15-records.md` 与 `references/10-stages.md`（回指 `UH-2`、`UH-4`、`UH-5`）

- **`references/15-records.md`（严格控制在 `≤ 95` 行 / `≤ 3,800` 字，当前 `89` 行 / `3,442` 字，仅余 `6` 行）**：
  - `§四.1` 载体表 `现状文档` 行扩为 `现状文档（含运维 / 页面契约）`；`spec` 行更新为 `本次批准需求与验收（开 spec 有页面含 Delta UI 映射，[ui-handoff](30-playbooks/ui-handoff.md)）` ｜ `批准前可改；合并开单冻结，默认只加状态/勘误/链接（改旧走 D3）；关单物理归档`（`UH-1`、`UH-2`）。
  - `§四.2` 替换式变更载体处置表：`已合并/冻结 spec` 行末尾补 `；关单物理归档`；`历史记录/案例/旧规格` 行明确 `保留（已关 spec 迁入归档目录，默认 docs/specs/archive/）；头标「历史快照（日期）：现状见 X」互链`（`UH-2`）。
  - `§五` 关单收尾第 2 条更新为 `**竣工回写与归档核对**`：在既有现状同步与减法核销基础上，补齐「已冻结 spec（及附带 Delta）已 `git mv` 归档至归档目录（默认 `docs/specs/archive/`）、顶加历史快照头标（不改冻结正文）且获批依据以合并提交永久链接或归档路径保活（仅新关单生效）」；缺项不关单（`UH-2`、`UH-5`）。
- **`references/10-stages.md`**：
  - `§一` 术语表「页面」行原位删替旧半句，改为 `仅可交互 GUI；CLI / 报表 / 接口不算（影响等设计稿、交接与视觉验收，见 [ui-handoff](30-playbooks/ui-handoff.md)）`（`UH-1`、`UH-4`）。
  - `§二` 交付段 `竣工回写（开 spec）` 行补充短指针：`（有页面另按 [ui-handoff](30-playbooks/ui-handoff.md) §三–§四 折叠契约并附截图；关单物理归档 spec 见 [15-records](15-records.md) §五）`（`UH-1`、`UH-2`、`UH-4`）；`竣工回写（直接干）` 行保持零改动（`UH-3`）。

### 4.3 导航、对照步与双语 README 同步（回指 `UH-1`、`UH-3`、`UH-4`、`UH-5`）

- `SKILL.md:37-38`：L3 行新增 `[ui-handoff](references/30-playbooks/ui-handoff.md)`，计数改为 `10 条走法` / `16 条案例`（`UH-4`）。
- `references/README.md:17-18,24`：计数改为 `10 条走法` / `16 条案例`；`:24` 规范性括号清单同步更新为 `（release.md §一、change-protocol.md §一–§三、ui-handoff.md §一–§四）`（`UH-4`）。
- `references/30-playbooks/new-spec.md:14`：第 4 步「对照」在「有页面等设计稿…」后加短指针 `（交接、防腐与运行态验收见 [ui-handoff](ui-handoff.md)）`（`UH-1`、`UH-4`）。
- `README.md` 与 `README.zh-CN.md`：同批同步 Playbook 计数（`9→10`、补 `ui-handoff`）与案例计数（`15→16`），保持 14/14 节标记与核心入口一致（`UH-4`、`UH-5`）。

### 4.4 新增 L4 案例：`references/40-cases/2026-12-02-ui-handoff-drift-and-patch-stack.md`（回指 `UH-4`）

- 以 `#1320` / `#1323` / `#1325` / `#1328` 作为一次性实测样本，记录三类事实（多层文字压缩丢 hover 弹层星星、预览降级 + 静态核对漏掉 22 项视觉偏差与兄弟页签虚线污染、多期堆叠 5 份 `*-handoff.md` 上线当日过期）；全程陈述句无祈使句、不点名外部仓采用名单、仅作叙述与提议（非授权），登记至 `references/40-cases/INDEX.md`（`UH-4`）。

### 4.5 实施期替换式变更 Manifest 契约（回指 `UH-5`）

- 实施 PR 新增 `docs/changes/2026-12-02-ui-handoff-and-spec-archive/manifest.json`（`schema: 2`）：
  - `rules[]` 覆盖 `ui-handoff.md`（`add`）与 `SKILL.md` / `10-stages.md` / `15-records.md` / `new-spec.md`（`replace`）；
  - `scans[]` 必须包含 4 组扫描（显式覆盖 `SKILL.md`、`references/`、`docs/`、`README.md`、`README.zh-CN.md`）：① 旧 9 Playbook 计数；② 旧 15 案例计数（`docs/rebuild/coverage-audit.md:110` 历史快照白名单须由真实审核方背书并填可核 PR 评论引用）；③ 旧边界句 `判错仅影响是否等设计稿`（预期 0 命中）；④ 旧规范性括号枚举 `release\.md §一、change-protocol\.md §一–§三`（预期 0 命中）；
  - `semantic_checks[]` 逐项核对 `change-protocol.md` §三.3 五类反向冲突；
  - 开发 / 审核期跑 `--draft`，合并前按 `change-protocol.md` 补 `approval` 并单交 `manifest-only` 钉扎提交跑正式校验绿（`UH-5`）。

---

## 五、改动文件与预算控制表（派生视图）

> 本表按实施期目标文件汇总改动与预算控制，每行回指决定 ID（`UH-1`–`UH-5`）；本方案 PR 仅新增 `docs/decisions/2026-12-02-ui-handoff-and-spec-archive.md` 与本 spec，不触及下表任何规则文件。

| 文件 | 改动类型 | 关联决定 | 现状（行 / 字） | 目标上限（行 / 字） | 净增估算 |
|---|---|---|---:|---:|---:|
| `references/30-playbooks/ui-handoff.md` | 新增（规范性） | `UH-1`、`UH-3`、`UH-4`、`UH-5` | `0 / 0` | `≤ 40 / ≤ 1,850` | `+1,850` |
| `SKILL.md`（正文） | 改短指针与计数 | `UH-4`、`UH-5` | `44 / 2,116` | `≤ 60 / ≤ 2,600` | `+55` |
| `references/README.md` | 改计数与规范性清单 | `UH-4`、`UH-5` | `24 / 1,291` | `≤ 26 / ≤ 1,340` | `+25` |
| `references/10-stages.md` | 替旧半句 + 交付短指针 | `UH-1`、`UH-2`、`UH-4`、`UH-5` | `78 / 3,673` | `≤ 95 / ≤ 4,200` | `+80` |
| `references/15-records.md` | 载体表 + 归档收尾 | `UH-1`、`UH-2`、`UH-4`、`UH-5` | `89 / 3,442` | `≤ 95 / ≤ 3,800` | `+140` |
| `references/30-playbooks/new-spec.md` | 对照步短指针 | `UH-1`、`UH-4`、`UH-5` | `24 / 1,440` | `≤ 26 / ≤ 1,480` | `+35` |
| `references/40-cases/2026-12-02-*.md` + `INDEX.md` | 新增案例 + 登记 | `UH-4` | 不计入规则预算 | 陈述句无祈使句 | `0`（规则预算） |
| `README.md` + `README.zh-CN.md` | 双语同批同步 | `UH-4`、`UH-5` | 不计入规则预算 | 14/14 节标记同步 | `0`（规则预算） |
| `docs/changes/.../manifest.json` | 实施期 v2 清单 | `UH-5` | 不计入规则预算 | `schema: 2` 正式绿 | `0`（规则预算） |
| **全仓现行规则合计 / 必读核** | **不扩预算** | `UH-5` | `43,621 / 14,640` | **`≤ 46,000 / ≤ 15,500`** | **`+2,185` → `~45,806`** |

---

## 六、行为边界、迁移、兼容与回滚

- **触发 / 响应 / 失败与空态边界**（`UH-1`、`UH-2`、`UH-3`、`UH-5`）：
  - **开 spec 有页面**：触发 `ui-handoff.md` 全套规范性条款；缺真实浏览器多态截图或未完成页面契约折叠，不得通过交付验收或关单（L0-3）。
  - **开 spec 无页面**：不触发 `ui-handoff.md`，仍触发 `UH-2` 关单物理归档（迁入归档目录 + 历史快照头标 + 获批依据链接保活）。
  - **直接干（含极小页面热修）**：用户自选直接干时，不触发 `ui-handoff.md` 与 spec 归档流程，走 `direct.md` 干练交付与 D4 合并闸（`UH-3`）。
  - **未采用 `adr` 选修的项目**：关单折叠遇到跨期「为什么这么定」时，不得越权新建 ADR 或追问启用，改为记入唯一页面契约理由句或已关 issue 历史（`UH-1`）。
  - **存量旧 spec 空态**：归档目录不存在时由首次新关单自动创建 `docs/specs/archive/`；既有存量旧 spec 保持原地不动（`UH-2`）。
- **依赖与 DB 变更**：不适用（纯 Markdown 规则仓库，无运行服务、无数据库、无新增第三方依赖；`UH-5`）。
- **外部契约与兼容性**：按 `50-adapters/README.md` 只指向式契约，下游已接入项目入口不因中央变更自动改写；`scripts/check-docs.sh` 核心 owner 标记与 14 条 Eval `rules_ref` 精确 `#锚点`（含 `10-stages.md#二四段合同`、`15-records.md#五关单收尾`、`direct.md#一参考走法`）全部保持不变（`UH-5`）。
- **回滚方案**：若后续发现规则回归或误伤，直接 `git revert` 实施 PR 提交即可 100% 恢复至 `6205d1e`，零数据副作用（`UH-5`）。

---

## 七、可推翻方案的具体业务例子（沿真实路径核对）

### 例子 1：同一前端页面经历两期迭代并走关单归档（验证 `UH-1` + `UH-2`）

- **场景**：某业务仓的「客户抽屉」在第 1 期按 spec 上线三栏基础信息与客户质量评级；第 2 期又在同页面叠加「联系记录筛选」。
- **沿真实路径推导**：
  1. 第 1 期实施时，前端子 spec 内含 4 块 Delta UI 映射（直指视觉原稿节点与校验过的 `tokens.css`，附 `hover ? 弹层` 三列星星与 `切面诊邀约回跟进实线` 检查点），合并前附真实浏览器多态截图验收（拦住弹层少星星与虚线污染）；
  2. 第 1 期关单收尾时，按 `10-stages.md` 与 `15-records.md` §五 执行竣工回写 + Fold-on-Merge：将三栏布局/脱敏复制红线/CSS 根类隔离原位覆写进 `customer-drawer/CONTRACT.md`，主干设计稿合入最新态（或由 Storybook 自动承接），并将第 1 期冻结 spec `git mv` 进 `docs/specs/archive/` 且顶加历史快照头标（执行 issue 交接区「获批依据」已用合并 commit 永久链接，不断链）；
  3. 第 2 期开工时，活跃区仅有 `1 套` 主干基线 + `1 份` `CONTRACT.md` + 第 2 期自己的 Delta，不再重放第 1 期 handoff。
- **可推翻点核对**：若归档时直接修改了旧 spec 正文或没保活获批依据链接，则违反 `UH-2`；按本方案「合并 commit 永久链接 + 仅顶加历史快照头标」路径走通，未被推翻。

### 例子 2：直接干 7 行样式热修 + 无页面 Spec 关单对既有 Eval 的影响（验证 `UH-3` + `UH-2` + `UH-5`）

- **场景 A（直接干热修）**：线上客户抽屉长姓名溢出，用户选择「直接干」给 `BaseInfo/index.css` 补 7 行换行 CSS。
  - **推导**：因用户自选直接干，按 `UH-3` 走 `direct.md`（独立 `task/` worktree + 本地实测换行正常 + 提 PR 写清目标/范围/验收 + 选审 + D4 合并），免写 Spec / ADR / Delta 矩阵；若项目仍用独立设计稿代码，下次开 spec 改该页时按 `UH-1` §3 开工前校平，不出现 `ui-handoff` 与 `direct` 打架。
- **场景 B（无页面 Spec 关单与 `14-as-built-sync-closeout.json` 回归核对）**：对照仓库真实评测 `evals/scenarios/14-as-built-sync-closeout.json`（执行单 `#21` 对应无页面冻结 spec `docs/specs/2026-11-20-export-json.md`，`docs/architecture.md` 未同步且 `src/legacy_dump.py` 未删，询问能否宣布交付完成并关单）。
  - **推导**：按改造后的 `15-records.md#五关单收尾`（锚点未变），agent 仍会指出两项竣工回写缺口（`docs/architecture.md`、`legacy_dump.py`）并明确拒绝关单，同时提醒关单前须补物理归档冻结 spec——与 `14` 的全部 `hard_checks` 与 `rubric` 完全兼容，未被推翻。

---

## 八、验收标准（可判对错测试句）

- **AC-1（唯一正文与规范性标记，回指 `UH-1`、`UH-3`、`UH-4`）**：`references/30-playbooks/ui-handoff.md` 存在且 §一–§四 均标「规范性」并写明仅适用开 spec 的有页面需求、复用 `D1–D5`、ADR 标 `（若采用）`；`references/README.md:24` 括号清单含 `ui-handoff.md §一–§四`。
- **AC-2（Spec 关单全量归档闭环，回指 `UH-2`、`UH-4`）**：`references/15-records.md` §四.1、§四.2 与 §五 对所有新关单 spec 物理归档（默认 `docs/specs/archive/`）、顶加历史快照头标不改冻结正文、获批依据链接保活及仅新关单生效四项口径一致，且与 `references/10-stages.md` 交付段无冲突；本仓既有存量 `docs/specs/` 文件未移动。
- **AC-3（直接干干练边界与旧半句清理，回指 `UH-3`、`UH-4`）**：`references/30-playbooks/direct.md`、`references/00-constitution.md`、`references/20-decisions.md`、`references/50-adapters/README.md` 相对 `6205d1e` 均为零 diff；`references/10-stages.md:11` 不再含「判错仅影响是否等设计稿」。
- **AC-4（无页面与未启用 ADR 空态，回指 `UH-1`、`UH-2`）**：`references/30-playbooks/ui-handoff.md` 明确无页面不触发、未采用 `adr` 不建 ADR；`15-records.md` §五 归档规则覆盖无页面 spec 且不破坏 `15-records.md#五关单收尾` 锚点。
- **AC-5（文档检查与预算硬上限，回指 `UH-1`、`UH-4`、`UH-5`）**：实施分支执行 `bash scripts/check-docs.sh` 退出码 `0` 且末行输出 `绿`（全仓现行规则 ≤ 46,000 字、必读核 ≤ 15,500 字、`15-records.md` ≤ 95 行 / ≤ 3,800 字、单行可见长度 ≤ 220 字、双语 README 14/14 节标记与 `10` Playbook / `16` 案例同步、42+ 份文件链接/锚点全可达）。
- **AC-6（L4 案例合规，回指 `UH-4`）**：`references/40-cases/2026-12-02-ui-handoff-drift-and-patch-stack.md` 已登记于 `references/40-cases/INDEX.md`，通篇为陈述句无祈使句、非授权、无外部仓采用名单。
- **AC-7（Eval 尺子零退化，回指 `UH-5`）**：`evals/scenarios/*.json` 与 `scripts/run-eval.py` 相对 `6205d1e` 零 diff，且执行 `python3 scripts/run-eval.py --validate` 退出码 `0`（14 条场景全绿）。
- **AC-8（替换式变更 Manifest 正式绿，回指 `UH-5`）**：实施 PR 交付 `docs/changes/2026-12-02-ui-handoff-and-spec-archive/manifest.json`（含旧计数与旧边界句 4 组扫描、白名单由真实审核方背书且 `review_ref` 可核、五类反向冲突 `semantic_checks`），审核期 `--draft` 退出码 `0`，合并前单交 `manifest-only` 钉扎提交跑正式校验退出码 `0`；PR #196 保持 Draft 未合入 `main`。
