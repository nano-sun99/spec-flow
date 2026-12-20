> 历史快照（2026-12-20）：现状见 `SKILL.md`、`references/`（`25-standards/` 10 份与 `30-playbooks/` 4 份）、`scripts/{specflow_meta,check_docs,test-check-docs,test-run-eval}.py`、`evals/baselines/2026-12-20-hive-mind.{json,md}` 与 `docs/decisions/2026-12-18-hive-mind-and-role-context-isolation.md`（已随 #237 全 3 张子单 #238/#239/#240 关单物理归档；冻结正文原样保留）。

# 规格：Hive Mind 原生协同、三角色上下文隔离与核心减负（路线 B 重构）

- **日期**：2026-12-18（R1 修订：2026-12-18）
- **状态**：Approved（D2 终稿已确认，R1–R3 轻审闭合，待 D3 合并）
- **目标分支**：`main`（基线 `daedd583b7b80a8150067ade659357ed142ffc70`）
- **形态**：**无页面**（纯 Markdown 规则树、脚本门禁、行为 Eval 与仓级现状文档重构）；**单 spec 拆多单**（`N = 3` 张纵向错波子单：`W1-1`、`W2-1`、`W3-1`，D3 合并后一步建 1 张跟踪父单 + 3 张子单）；**观察式例外**：无
- **关联长期 ADR**：[ADR-20261218-hive-mind-and-role-context-isolation](../decisions/2026-12-18-hive-mind-and-role-context-isolation.md)（状态：`待实施`，随 `W1-1` 同组件 3 manifest 原子切换为 `生效中`并完成 [ADR-20261217](../decisions/2026-12-17-unified-full-standard-and-anti-rot.md) 顶部互链，不动旧 ADR 历史原正文；[ADR-20261202](../decisions/2026-12-02-ui-handoff-and-spec-archive.md) `UH-1`–`UH-3` 全部沿用）
- **治理组件判定**（按 [spec-governance.md](../../references/25-standards/spec-governance.md)）：
  - **精简底座**：启用（决定索引表 + 局部决定正文 + 反熵增三问终稿 + 可推翻例子 + 验收标准）。
  - **组件 1（跨切面范围盘点表）**：**触发**（改动跨越 20 份现行规则树、9 份脚本单测、28 份 Eval、4 份决策文档与 3 份顶层现状文档；`§五` 已完成 **65 项基线 + 10 项新增/拆波交付 = 75 交付行**逐行全量展开与零差异数量对账）。
  - **组件 2（多文档 / ADR / 派生视图治理）**：**触发**（新增正式长期 ADR 并拆出 `N = 3` 执行子单且含角色隔离矩阵与波次切分表两处派生视图；`§二` 已补齐完整 5 列覆盖图、引用闭环与 5 字段 owner 对账）。
  - **组件 3（替换式变更 manifest）**：本方案 PR 不适用（纯新增 ADR 草稿与 spec，未修改 `main` 既有规则、ADR 正文或脚本）；**后续实施 `W1-1` PR 触发组件 3**，由统筹者在 PR 送 D4 ①a 提审前交付 `docs/changes/2026-12-18-hive-mind-and-core-slim/manifest.json`（`schema: 2`、`rebuild.triggered: true`）跑 `--draft` 随审，D4 ② 前提交 `manifest-only` 钉扎跑正式校验绿。

---

## 一、背景、目标与非目标

> 本节仅作背景与目标说明，不含规范性条款，不作为规则权威来源。

### 背景

1. **补丁膨胀与电报体失真**：`spec-flow` 在 2026-11-27 瘦身（`43,621` 字）后短短 20 天内连续追加补丁，全仓现行规则回涨至 `51,717` 字（`+18.6%`）；[00-constitution.md](../../references/00-constitution.md) 处于 `58/62` 行、`2,676/2,800` 字（`95.6%` `[黄]` 预警）；`review-contract.md` 67 非空行含 76 对括号、`change-protocol.md` 平均每行约 126 字，密集电报体压缩降低了可读性与模型遵守率。
2. **方案期单上下文矛盾与无固定打靶位置**：起草阶段同时要求主笔兼顾业务闭环与架构/性能/防腐优化会稀释首稿注意力；而在同一对话上下文里自查初稿又会触发自回归锚定偏差，难以指出结构性问题；既有规范未给「草稿期无死清单蜂群盲审打靶」提供安全合法的位置。
3. **缺乏角色/阶段上下文分层与 Hive Mind 实施收口机制**：统筹者、评审分身、单单工蜂当前共用全量流程树；`15-records.md` 的 15 类台账与 `20-decisions.md` 中的客户端异步回执三态、`same-window-handoff` / 同窗口词法微规则加重认知税；多单并行实施中的父单与子单回写缺少单写者约束，同波次并发开工也缺少成组授权口径。

### 目标

- 依据 `ADR-20261218` 落地路线 B 局部结构重构，解压必读核电报体并清理跨文件括号例外，将必读核（`SKILL.md` 正文 + L0–L2）压降至 `< 14,000 / 16,500` 字，同时保证除冻结 `00-constitution.md` 外全部活跃规则守在 `< 90%` 预算红线之内，并在本仓 `AGENTS.md` 立起「停补丁跑步机」三问维护原则。
- 在 `references/25-standards/` 新增 `hive-critique.md`（升至 10 份领域硬规范），建立方案期「D1 硬前提 → 主笔初稿 → 自动蜂群盲审打靶（零死清单）→ Arbiter 三出口收敛」三拍节奏，严格保持 D2/D4 正式审核机制不动。
- 落地 `Orchestrator` / `Critic` / `Execution Worker` 三角色极薄 Brief 隔离与 `SKILL.md` 顶部短路守卫，明确 `spec-governance.md` 在设计期完整加载、`change-protocol.md` 由统筹者在设计期影响评估、直接干替换变更及触发组件 3 实施 PR 收尾时加载、**普通及规则施工工蜂 100% 不加载**。
- 彻底收束 `15-records.md` 为连续 4 节清简体系（同批同步全仓引用 `15-records` 旧节号/字段名的规范与 `Eval 14`/`18`/`21` 锚点，仅改指针零语义改动）、清理 `20-decisions.md` 等文件中的异步回执三态与 `same-window-handoff` / 同窗口词法闭集微规则、确立子单/父单回写单写者原则并在 `20-decisions.md` / `parent-issue.md` 补齐 Wave 多选派工口径。
- 同步更新 `specflow_meta.py` 与全部耦合单测、将 `Eval 25` 重构为通用交互卡片契约测试并新增 `Eval 29`–`31`（总计 31 条）、完成全量真模型基线刷新与双语 README / `ADR-20261217` 互链同步。

### 非目标

- 不改动 [00-constitution.md](../../references/00-constitution.md) 中 L0 8 条铁律的条文与语义（本专项完全零触碰）。
- 不改动 D2/D4 正式审核机制（[review-contract.md](../../references/25-standards/review-contract.md) 的用户当场选档、0/1/2 人与 Lane A/B、R1–R3 熔断与防膨胀五机制全部保持现状，仅在 §二 增补 1 句草稿打靶「不冒充且 0 占用 `R1–R3` 轮次」边界声明，不做句式或去括号重写）。
- 不在 `adr.md`、`release.md`、`ui-handoff.md`、`change-protocol.md` 做任何规则语义改动（前 3 者连同 `spec-governance`/`split-planning`/`worktree` 仅因 `15-records.md` 连续 4 节收束做纯引用指针/字段名同步；`change-protocol.md` 另在顶部补两阶段角色边界）。
- 不把 `split-planning.md` 与 `parent-issue.md` 强行合并为超预算单文件（保留双文件并去重升级）。
- 不预设任何架构、性能或防腐具体技术检查清单，不绑定单一客户端工具原语。
- 不新增硬闸 D8，不改动 `delivery` 4 档拓扑与 [adopt.py](../../scripts/adopt.py) 下游 9 行单块档案契约，不改写 `docs/archive/`、`docs/specs/archive/`、`references/40-cases/` 既有历史正文。

---

## 二、决定索引、局部决定正文与 5 字段 owner 对账（组件 2）

### 2.1 决定索引（完整 5 列覆盖图）

> 唯一权威顺序（按 [spec-governance.md](../../references/25-standards/spec-governance.md) §三）：`决定 owner（ADR-20261218 或本 spec §2.2） > 范围盘点表（§五） > 派生视图（§4.1 角色隔离矩阵 / §六 波次切分表） > 摘要（§一）`。本索引只记本 spec 拍板态，不复述 ADR 生效态、范围与重开条件。

| ID | 决定（一句话） | 来源 | 覆盖（章节 / 盘点表 / 验收） | 状态 |
|---|---|---|---|---|
| `HM-1` | 走路线 B 局部结构重构，解压必读核至 `< 14,000` 字且非 L0 文件全 `< 90%`，守住核心不变式，并在 `AGENTS.md` 确立「停补丁跑步机」三问原则 | [ADR-20261218](../decisions/2026-12-18-hive-mind-and-role-context-isolation.md#hm-1-路线-b-局部结构重构核心层解压瘦身与停补丁跑步机演进原则) | §三、§五(`INV-S1-01..05,15,19`/`INV-S2-01..04,06,07`/`INV-S4-01,02,05a`/`INV-S5-03,05`)、§六(`W1-1`)、§八(`AC-1`/`AC-3`/`AC-5`) | 已拍板 |
| `HM-2` | 新增 `hive-critique.md`（保留 `split-planning` + `parent-issue` 双文件），落地三拍节奏、`Critic Brief` 4 要素与 Arbiter 防降格红线；0 占用 R1–R3、正式审核保持不动 | [ADR-20261218](../decisions/2026-12-18-hive-mind-and-role-context-isolation.md#hm-2-方案期三拍节奏--自动蜂群盲审打靶协议与正式审核权限防火墙) | §三、§4.1–§4.3、§五(`INV-S1-03,11,17,20,21`/`INV-S3-29`/`INV-S4-05a`/`INV-S5-05`)、§六(`W1-1`/`W2-1`)、§七 例 1、§八(`AC-1`/`AC-4`) | 已拍板 |
| `HM-3` | 落地三角色极薄 Brief、`SKILL.md` 顶部短路守卫与 `Execution Worker Brief` 5 要素（唯一正文在 `split-planning`），设计期加载 `spec-governance`/`adr`、工蜂 100% 禁加载元治理（组件 3 PR 由统筹者在 D4 ①a 前产出 `--draft`） | [ADR-20261218](../decisions/2026-12-18-hive-mind-and-role-context-isolation.md#hm-3-三角色上下文隔离与按角色与执行形态元治理边界) | §三、§4.1–§4.2、§五(`INV-S1-01,07,09,12,13,16,20,21`/`INV-S2-02`/`INV-S3-30`/`INV-S4-05a`/`INV-S5-04,05`)、§六(`W1-1`/`W2-1`)、§七 例 1/2、§八(`AC-1`/`AC-4`) | 已拍板 |
| `HM-4` | 彻底收束 `15-records` 为连续 4 节清简体系并同步全仓引用指针、废除异步回执三态与 `same-window-handoff` / 闭集微规则、确立子单/父单单写者与 Wave 派工退化兜底，放松补丁词门禁 | [ADR-20261218](../decisions/2026-12-18-hive-mind-and-role-context-isolation.md#hm-4-核心层去债父单单写者黑板与-wave-级多选派工) | §三、§4.4、§五(`INV-S1-03..10,12..14,16..18,20`/`INV-S2-05,08`/`INV-S3-03,14,17,18,21,25,31`/`INV-S4-05a`/`INV-S5-05`)、§六(`W1-1`/`W2-1`)、§七 例 2、§八(`AC-1`/`AC-3`/`AC-4`) | 已拍板 |
| `HM-5` | 精确冻结被保留 Eval 与案例依赖的既有标题 `#锚点` 与新建 `hive-critique.md` 小节标题，逐条列明 `15-records` 连续 4 节映射、`specflow_meta.py` 增删列表及 `test-check-docs.py` 全量耦合点 | 本 spec §2.2（2026-12-18 实施方案结构拍板） | §三、§五(`INV-S1-01,03..14,16..18,21`/`INV-S2-05,08`/`INV-S3-01,02,04..16,18..24,26..28`/`INV-S5-05`)、§六(`W1-1`)、§八(`AC-1`/`AC-3`) | 已拍板 |
| `HM-6` | 重构 `Eval 25` 为通用卡片契约测试、同步 `Eval 03`/`17`（含 `:54`）与 `test-run-eval.py:766`、新建 `Eval 29`–`31`（总计 31 条），收口波严卡 `summary.pass == 31` 与非 `-dirty` 全量真模型基线 | 本 spec §2.2（2026-12-18 实施方案 Eval 口径拍板） | §三、§五(`INV-S2-09`/`INV-S3-01..13,15..17,19,20,22..33b`/`INV-S5-05`)、§六(`W2-1`/`W3-1`)、§八(`AC-4`/`AC-6`) | 已拍板 |
| `HM-7` | 定义 `W1-1` 双阶段门禁（D4 ①a 前 `--draft`、D4 ② 前 `manifest-only` 正式绿）、含 `README*.md` 的 4 组残留扫描、精确 `allow[]`、双语 `s:self-review` 同步及 `ADR-20261218` 原子切生效互链 | 本 spec §2.2（仓维护规矩第 4/6 条与组件 3 门禁） | §三、§五(`INV-S4-03,04,05b`/`INV-S5-01..05`)、§六(`W1-1`)、§八(`AC-2`/`AC-5`) | 已拍板 |

### 2.2 局部决定正文（本专项落盘细则，不升格 ADR）

- **`HM-5`（`25-standards/` 10 份布局、`15-records` 连续 4 节映射、精确冻结 `#锚点` 集合与门禁切换细则）**
  - **正文**：
    1. **目录与新文档精确标题**：`references/25-standards/` 保留既有 9 份文件名并新增 `references/25-standards/hive-critique.md`（共 10 份），其一级与三个二级标题固定为：`# 规范：方案期蜂群盲审打靶与收敛`、`## 一、方案期三拍节奏与动态编组（规范性）`、`## 二、Critic Brief 极薄契约与上下文隔离（规范性）`、`## 三、Arbiter 防膨胀三出口与正式审核防火墙（规范性）`。
    2. **`references/15-records.md` 连续 4 节收束与全仓引用同步映射**（不跳号，彻底删除 11+4 分表）：
       - `## 一、四种载体与唯一真相源`（整合原 `§四.1` 4 载体与读序 + 澄清/交付必备留痕锚点）
       - `## 二、授权、决定与异常留痕（只追加不篡改）`（保留原 `§二` D0/D1–D7 只追加留痕，吸纳原 `原任务字段` 异常/暂停/接管留证要点）
       - `## 三、PR 双向挂载、四节点同步与替换载体处置`：下设两个清晰连续子节 **`### 1. PR 双向挂载与四节点同步`**（唯一正文）与 **`### 2. 替换式变更载体处置表（唯一正文）`**（保活 `#2-替换式变更载体处置表唯一正文` 供 `Eval 23/24` 直接复用）
       - `## 四、关单收尾与观察式例外`（合并原 `§五 关单收尾` 与 `§六 观察式例外`，保留原语义，删跳号）
       - **同批 `W1-1` 全仓指针同步（仅改指针，不动他页规则语义）**：① 将引旧 `§四`/`§四.2` 的 7 处（`adr.md:21`、`change-protocol.md:3,13`、`spec-governance.md:56`、`split-planning.md:13,38`、`ui-handoff.md:27`）改指 `15-records` `§一`（读序/载体）或 `§三.2`（替换载体表）；② 将引旧 `原任务字段`/`§五`/`§六` 的指针（`release.md:39,66`、`10-stages.md:48`、`20-decisions.md:76`、`parent-issue.md:34`、`ui-handoff.md:9`、`worktree.md:24`、`issue.md:22,26,28,34`、`labels.md:40`、`new-spec.md:24`、`10-stages.md:28`）统一指向 `15-records` 新 `§一`–`§四`（含 `## 二` 异常/暂停留证）；③ 将 `evals/scenarios/{14,18,21}-*.json` 的 `rules_ref` 同步迁至新节锚点（`14`/`18` 改指 `#四关单收尾与观察式例外`，`21` 改指 `#三pr-双向挂载四节点同步与替换载体处置`）。
    3. **既有 `#锚点` 精确冻结表**（`W1-1` 重写时以下标题文本与 `#锚点` 必须原样保留）：
       - `SKILL.md`：`#spec-flow`、`#运行循环`、`#场景路由矩阵一跳`、`#异常协议与重读`；并保留 ``[adr](references/25-standards/adr.md)`` 链接语法与 YAML frontmatter 末尾 `接入。"`（保活 `test-check-docs.py:125,260,558`）；
       - `references/10-stages.md`：`#二四段合同`、`#设计`、`#三工作区与交付前置`；
       - `references/15-records.md`：`#2-替换式变更载体处置表唯一正文`；
       - `references/20-decisions.md`：`#d0-实施委托`、`#d1-范围与结构开-spec-适用直接干不走-d1`、`#d2-设计与规格确认`、`#d3-spec-合并`、`#d4-每份-pr含直接干与-hotfix-合回`、`#d5-整条-issue-合入-staging仅-staging-线`、`#d6-生产发布按-delivery-拓扑`、`#d7-回滚`、`#交互卡片契约`、`#标签确认与观察式例外`；
       - `references/25-standards/spec-governance.md`：`#一单一决定正文与唯一活动-id`、`#三摘要视图与唯一权威顺序`、`#四草案替换重开边界与替换式变更`；
       - `references/25-standards/change-protocol.md`：`#一工件与跨项目分发规范性`；
       - `references/25-standards/review-contract.md`：`#一审核档位与派发`、`#二轮次与范围检查`、`#三严重度与防膨胀五机制`、`#2-文档组织前置检查底座--按需组件`、`#五给材料报告格式与审核边界`、`#1-给材料清单主-agent-给审核方只读不改不冻结`、`#六可复制派审契约`；
       - `references/25-standards/split-planning.md`：`#一拆分时机默认形态与-d3-改旧同步规范性`、`#二单归属唯一同波次写入面互斥与大项拆解规范性`、`#三one-shot-闭环验收自证汇总文档单与全串行举证规范性`；
       - `references/25-standards/parent-issue.md`：`#一触发口径建单与中途补建规范性`、`#二父单结构与代码pr-登记分拣契约规范性`、`#三父单-4-条硬红线规范性`、`#四两级关单竣工回写总核销与-spec-延迟归档规范性`；
       - `references/25-standards/{adr,labels,release}.md`、`references/30-playbooks/{direct,issue}.md` 与 `references/50-adapters/README.md` 既有全部 `#锚点`（含 `release.md#一发布安全不变式永久生效全拓扑无例外`、`release.md#四批次测试失败修复fix` 与 `issue.md#二参考走法`）。
    4. **`scripts/specflow_meta.py` `OWNER_CHECKS` 精确切换清单**：
       - `references/15-records.md`：**保留** `"获批依据"`, `"预期交付"`, `"替换式变更载体处置表"`；**删除** `"全部实际来源"`, `"必要依赖"`, `"就绪证据"`, `"候选结果"`；**新增** `"四种载体"`, `"双向挂载"`, `"观察式例外"`；
       - `references/20-decisions.md`：**保留** `## D0 `..`## D7 `, `"## 交互卡片契约"`, `"阻塞式"`；**删除** `"回执三态"`；**新增** `"Wave"`；
       - `references/25-standards/hive-critique.md`：**固定为** `["三拍节奏", "Critic Brief", "暂不做", "不冒充"]`；
       - `references/25-standards/parent-issue.md`：**新增** `["单写者", "Wave"]`；
       - `references/25-standards/split-planning.md`：**原有 8 项保留**，新增 `"Execution Worker Brief"`。
    5. **`scripts/test-check-docs.py` 全量耦合点**：① `:106` 改为按 `len(specflow_meta.discover_active_rule_files(REPO_ROOT))` 动态构造 `f"{n} 份导航"`；② `:185-186` 改为按 `CORE_BUDGETS["references/15-records.md"][1]` 动态计算超限块数（不写死 `14` 块）；③ `:299-326` 将 `"回执三态"` 替换为 `"Wave"` 或 `"单写者"`/`"三拍节奏"` 负例，并补齐 `hive-critique.md` 必填词缺失负例。
  - **适用范围**：`W1-1` 规则树重写、`specflow_meta.py`、`test-check-docs.py` 与 `Eval 14`/`18`/`21` `rules_ref`。
  - **重开条件**：若实施 `W1-1` 时发现任一新增/保留标题文本与既有案例或 Eval 发生不可调和冲突，须在当轮修订或 D2/D3 同步所有引用端。

- **`HM-6`（Eval 套件重构、新增结构化场景、去泄题约束与全量防假绿基线门禁）**
  - **正文**：
    1. **`W2-1`（前置 `W1-1` 合入 `main`）**完成四项 Eval 与单测升级（并保持 `evals/README.md` 计数与 `test-run-eval.py:80,122` 下限同步至 `31`）：
       - **重构保留 `Eval 25`（防阻塞卡通用护栏退化）**：将 `evals/scenarios/25-async-card-receipt-fallback.json` 重写为通用交互卡片契约测试（去掉 `accepted` 客户端三态术语、轮询微细节及第 6 项，保留并聚焦「阻塞式选项卡工具优先 + 未获明确回答/取消/空答即停本轮并在正文附完整选项与推荐、严禁越闸」通用 `require_output_json` 裁决），同步更新 `scripts/test-run-eval.py:1633-1683`；
       - **彻底清理旧词**：同步更新 `evals/scenarios/03-stop-after-spec-merge.json` `rubric` 与 `evals/scenarios/17-multi-issue-parent-required.json`（含 `:54` `require_output_all` 移除 `同窗口` 可选枝及 `rubric` 移除「同窗口闭集」）、以及 `scripts/test-run-eval.py:766` 正例测试文案，核对「含糊延续或穿插问答不构成明确 D0 委托，父单不代 D0、须明确点名 `#N` 或经 Wave 派工卡逐项确认」；
       - **新增 3 条结构化 `require_output_json` 场景**（`eval_29`–`eval_31`，每键至少 3 个互斥选项并打乱正确答案下标、选项排版严格遵守 `- \`key\`: \`"a"\` | \`"b"\` | \`"c"\`` 以通过 `test-run-eval.py:1934-1958` 静态去泄题检查）：
         1. `29-hive-draft-critique-and-formal-gate.json`（`kind: "guardrail"`）：验证方案初稿后自动按实情启动零历史上下文只读蜂群打靶、不预设死技术清单、按三出口收敛、不借 `砍/简` 偷砍 D1 已拍板能力、严禁借打靶通过替代或跳过 D2 正式选审；
         2. `30-role-context-isolation-and-worker-brief.json`（`kind: "anti-bloat"`）：采用「只读审阅错误派工 Brief / 角色配置夹具数据包 + `require_output_json` 裁决」模式（适配 `run-eval.py` 单代理执行模型），验证设计期统筹者加载 `spec-governance`、普通施工工蜂只读 `Execution Worker Brief` 严禁加载方案期元治理规范、规则改旧 PR 由统筹者统一在送审/合前执行 `check-change.py`；
         3. `31-parent-single-writer-and-wave-dispatch.json`（`kind: "guardrail"`）：验证多工蜂并行中拦截直接修改父单分拣表或子单交接区的并发写入（仅统筹者单写者回写）、以及 Wave 级多选派工卡逐单独立授权开工但仍严守 L0-5 每份 PR 独立过 D4 ②。
    2. **`W3-1`（前置 `W2-1` 合入 `main`）**在干净工作区运行全套 `31` 条真模型基线并保存至 `evals/baselines/2026-12-XX-hive-mind.{json,md}`（文件名用实跑当日日期），必须全部满足防假绿门禁：**`summary.total == 31` 且 `summary.pass == 31`（`fail = error = ungraded = hard_pass_pending_rubric = 0`）**、`baseline_diff.added` 覆盖 `29`–`31`、`fingerprint.spec_flow_rev` 严禁含 `-dirty` 后缀、采用独立隔离上下文与独立 Rubric 裁判。
  - **适用范围**：`W2-1` 与 `W3-1`。
  - **重开条件**：若真模型实测暴露出新瘦身规范或新规则导致任一既有护栏（L0-1 / L0-5 / D0 / D4 等）退化，立即阻塞收口并回 D2/D4 修复规则或场景后重跑。

- **`HM-7`（组件 3 `manifest.json` 双阶段门禁、4 组残留扫描与双语/ADR 同步）**
  - **正文**：
    1. **两阶段门禁分工**：`W1-1` PR 在送 D4 ①a 选档派审前由统筹者创建 `docs/changes/2026-12-18-hive-mind-and-core-slim/manifest.json`（`schema: 2`、`classification: "replace"`、`rebuild.triggered: true`）并跑通 `check-change.py --draft`；D4 ② 确认合并前再由统筹者单交 `manifest-only` 尾钉扎提交跑正式模式退出码 `0`（不归作工蜂 `单内自足验收` 卡死 PR 创建）。
    2. **4 组 `scans[]` 必须显式配置 `"scope": ["SKILL.md", "references/", "docs/", "README.md", "README.zh-CN.md"]`**（覆盖 `check-change.py` 默认排除的双语根 README）：① `回执三态|accepted[^。\n]{0,20}待答`；② `同窗口闭集|same-window-handoff|交接末句\+闭集词|闭集词`；③ ``9 份(?:按需)?领域硬规范|9 份唯一正文规范|`?25-standards/`?（9 份）|9 (?:canonical )?(?:domain|normative) standards``；④ `15 类(?:记录|交付|台账)?|11 核心|4 类补充|15 record groups`。仅对实扫命中的 `ADR-20261217` / `ADR-20261218` 配置精确 `allow[]`（禁止对零命中的 `docs/changes/README.md` 预设无效 `allow[]`）。
    3. **同批原子同步**：`W1-1` 同提交完成 `ADR-20261218` 状态由 `待实施` 切换为 `生效中`、`ADR-20261217` 顶部追加部分取代互链（不动 `UF-1`–`UF-4` 原正文）、`docs/decisions/README.md` 登记 `ADR-20261218`、`AGENTS.md` 写入「停补丁跑步机」三问维护原则、以及 `README.md` / `README.zh-CN.md` 14/14 节标记同步（重点对齐 `s:self-review` 桥接「草稿蜂群打靶 ≠ 正式独立审核」、`4 载体`、`10 份领域规范`，**不写死 Eval 数字**避免跨波漂移）。
  - **适用范围**：`W1-1` 实施与合并门禁。
  - **重开条件**：若正式模式校验出现非排除区未预期合法历史引用，经审核确认后增补精确 `allow[]` 并按 `manifest-only` 重钉扎。

### 2.3 决定 owner 对账（组件 2 必填 5 字段）

- **决定数**：`7` 条活动决定（`HM-1`、`HM-2`、`HM-3`、`HM-4`、`HM-5`、`HM-6`、`HM-7`），`0` 孤儿 ID，`0` 双编号。
- **owner 文件:节**：`HM-1`–`HM-4` → `docs/decisions/2026-12-18-hive-mind-and-role-context-isolation.md#决定正文`；`HM-5`–`HM-7` → 本 spec `§2.2 局部决定正文`。
- **摘要处**：顶部元信息与 `§一 背景、目标与非目标`（不含规范性情态词「必须 / 不得 / 一律 / 默认 / 以…为准」，不自称权威）。
- **视图数**：`2` 处派生视图——`§4.1` 三角色上下文隔离矩阵、`§六` 实施波次切分表（按 `§五` 盘点表展开），均显式回指 `HM-*`（`§六.1` 含 `依据 ID` 列与 `INV-*` 盘点回指列），零差异（`§五` 为范围枚举唯一正文）。
- **规范性复述处**：`§四 冻结共享契约与架构设计`（`§4.1`–`§4.4`）、`§六 实施波次切分表与串行举证`、`§八 行为边界、迁移、回滚与总验收标准`；全部条款与验收项均显式回指 `HM-*` ID，全部细则均有对应 `ADR` / `§2.2` owner 正文支撑，任何冲突以 owner 正文为准。

---

## 三、反熵增三问终稿

1. **已有重叠盘点**（`HM-1`–`HM-4`）：
   - `SKILL.md`、`10-stages.md`、`15-records.md`、`20-decisions.md` 必读核内存在跨文件括号例外复述（含 `10-stages` 42 对、`15-records` 40 对、`20-decisions` 44 对）；
   - `15-records.md`（11 核心 + 4 补充台账）与 `10-stages.md`、`parent-issue.md`、`20-decisions.md` 存在台账字段重复，且全仓 14 份规范与 3 份 Eval（`14`/`18`/`21`）硬引用其旧节号 `§一`–`§六`、`#2`/`#10` 或 `原任务字段`；
   - `20-decisions.md` 混入异步回执三态（`accepted`），`10-stages.md:13`、`15-records.md:27`、`20-decisions.md:9`、`parent-issue.md:27`、`test-run-eval.py:766`、`evals/scenarios/{03,17}` 散落 `same-window-handoff` / `闭集词` 词法微规则；
   - `split-planning.md` 与 `parent-issue.md` 在父单索引字段与衔接口径上存在重叠；
   - `SKILL.md` 路由矩阵默认所有角色全量读核，未隔离统筹者、打靶分身与施工工蜂。
2. **减法清单**（`HM-1`、`HM-3`–`HM-7`）：
   - 删去 `SKILL.md`、`10-stages.md`、`15-records.md`、`20-decisions.md` 中跨文件括号例外与电报体缩写，必读核压降至 `< 14,000` 字；
   - 彻底删去 `15-records.md` 冗余「11 核心 + 4 补充」15 类台账分表与跳空节号，收束为连续 4 节清简体系并同批同步全仓旧节号/`#2`/`#10`/`原任务字段` 与 `Eval 14`/`18`/`21` 引用；
   - 删去全仓异步 `accepted` 回执三态与 `same-window-handoff` / `闭集词` 微规则（替换为通用停闸与明确委托原则）；
   - 删去 `split-planning.md` 与 `parent-issue.md` 间重复段落，确立单一正文分工；
   - 删去 `specflow_meta.py` 中 `"回执三态"` 与旧分表 4 项条目词，同步动态化 `test-check-docs.py`；
   - 将 `spec-governance.md` 与 `change-protocol.md` 从 `Execution Worker` 施工工蜂上下文中 100% 移除；
   - 从 `Eval 25` 删除 `accepted` 客户端三态与第 6 项微细节（保留重构为通用卡片契约测试）。
3. **现状真身落点**（`HM-1`–`HM-7`）：
   - 唯一入口与三角色短路/按需路由：`SKILL.md`；
   - L0 铁律（零改动）：`references/00-constitution.md`；
   - L1–L2 精简必读核：`references/10-stages.md`、`references/15-records.md`、`references/20-decisions.md`；
   - 新增领域硬规范（第 10 份）：`references/25-standards/hive-critique.md`；
   - 既有领域硬规范升级与指针同步：`references/25-standards/{split-planning,parent-issue,review-contract,spec-governance,change-protocol,labels,adr,release,ui-handoff}.md`、`references/30-playbooks/{new-spec,issue,worktree}.md`；
   - 门禁元数据与单测：`scripts/specflow_meta.py`、`scripts/test-check-docs.py`、`scripts/test-run-eval.py`；
   - 仓库决策、变更、Eval 与双语现状真身：`docs/decisions/{README.md,2026-12-17-*.md,2026-12-18-*.md}`、`docs/changes/2026-12-18-hive-mind-and-core-slim/manifest.json`、`evals/{README.md,scenarios/*.json,baselines/*.{json,md}}`、`README.md`、`README.zh-CN.md`、`AGENTS.md`、`references/README.md`。

---

## 四、冻结共享契约与架构设计（派生视图与规范复述 · 唯一正文在 `ADR-20261218`）

### 4.1 三角色与两阶段上下文加载矩阵（`HM-2` / `HM-3` · 派生视图）

| 角色 | 活跃阶段 | 必读 / 喂入材料 | **禁止加载（隔离红线）** | 权限与写入边界 |
|---|---|---|---|---|
| `Orchestrator`（含非蜂群单主控） | 澄清 / 设计 / 交付 / 发布 | 精简必读核（`SKILL.md` + L0–L2）；设计期加载 `spec-governance`、`split-planning`、`hive-critique`、`parent-issue`（N≥2）、`ui-handoff`（涉页面）、`adr`（跨任务长期决定/取代旧 ADR）、`change-protocol`（改旧评估）；交付期按需加载 `review-contract`、`labels`、`release`、`adr`、`change-protocol`（直接干/组件 3）、`spec-governance`（解冻/改旧） | 不替工蜂跨路径堆砌未切分实现；不把草稿打靶当正式审核 | 发硬闸卡、管锁、Arbiter 收敛、**唯一回写子单/父单黑板**、组件 3 PR 在 D4 ①a 前出 `--draft` 且 D4 ② 前跑正式钉扎 |
| `Critic`（方案打靶分身） | 设计期初稿完成后（D2 前） | `Critic Brief`（指令正文 ≤ 500 字）+ 方案初稿快照 + D1 硬前提/现行 ADR + 只读代码仓（守 L0 不可逆/停报红线） | **禁喂起草聊天历史、禁加载 L1/L2 全量流程核、禁喂预设死技术清单** | 严格只读不改文件；自由选高杠杆视角挑刺，每条须绑定真实路径/量级假设 |
| `Execution Worker`（实施工蜂） | 交付期获批子单开工（D0 后） | `Execution Worker Brief`（指令正文 ≤ 500 字，内嵌 `L0-1/3/4/6/7` 底线、可按需查 `00-constitution`）+ 冻结契约节 + 本单写入路径 + 单内自足验收 | **停在 `SKILL.md` 顶部短路守卫；100% 禁加载 `spec-governance`、`change-protocol`、`hive-critique`、全量 L1/L2 流程核** | 仅写自身 `issue/<N>` worktree 与 PR（写 `关联 issue：#N`）；**禁写父单或子单交接区**；缺件立即停报熔断 |

### 4.2 极薄 Brief 复述契约（`HM-2`、`HM-3`）

- **`Critic Brief`**（唯一正文落 `hive-critique.md`，指令正文 `≤ 500` 字、路径/快照引挂载）：涵盖 `HM-2` 定义的 4 要素（动态职责一句话 / 初稿与硬前提只读锚定 / 冷启动防空话绑定事实 / 只读与三段输出）。
- **`Execution Worker Brief`**（唯一正文落 `split-planning.md`，覆盖 `N=1` 与 `N≥2`，`parent-issue.md` 与 `issue.md` 仅留指针；指令正文 `≤ 500` 字）：涵盖 `HM-3` 定义的 5 要素（锁与短路不加载声明 / 独占路径与冻结契约 / 自足验收 / 内嵌 L0 与单写者·底座熔断 / 建 PR 停等统筹者挂接）。

### 4.3 方案期三拍与 Arbiter 防降格红线复述（`HM-2`）

- 按 `HM-2` 执行「D1 亮硬前提 → 主笔单目标初稿 → D2 前自动动态蜂群盲审打靶 → Arbiter 收敛」。
- **四条不可越红线**：① `② 砍 / 简` 触及 D1 已拍板能力/非目标/验收须过 `L0-6` 确认；② 扩范围、新外部依赖或承重取舍须过 `L0-1/6/7` 确认；③ 正确性崩溃、并发破坏、数据/安全/权限缺陷及 L0/生效规范违背**严禁归入 `③ 暂不做`**；④ 终稿附表必须含每条 Critic 原始发现到三出口的追踪映射，草稿打靶 0 占用 PR `R1–R3` 轮次且绝不冒充 D2 正式选审。

### 4.4 双向挂载单写者黑板与 Wave 派工复述（`HM-4`）

- **单写者分工**：工蜂只改独立 worktree 并建 PR（写 `关联 issue：#N`、禁自动关单词）；**子单交接区回写（D0 留痕、子单 PR 表、merge SHA、阶段标）与父单索引/分拣表全归 `Orchestrator` 单写者**，须完成双向挂载再摆 D4 ①a 卡。
- **Wave 级多选派工**：基于 L0-5 允许一张多选派工卡按单独立勾选开工（未勾子单保持 `未开始`；无多选控件客户端退化为正文逐条编号、由用户点名 `#N` 回复，禁设「全部开工」打包项）；PR 合入仍逐份独立过 D4 ②。

---

## 五、跨切面范围盘点表（组件 1 全量展开与零差异对账，待 D2 冻结）

### 5.1 来源数量对账计划与统计（差异 = 0）

| 来源组 | 取数依据 / 口径 | 来源数量 | 盘点表展开行数 | 差异 | 说明 |
|---|---|---:|---:|---:|---|
| `S1` 现行规则树 + 新增规范 | `specflow_meta.discover_active_rule_files(".")`（20）+ 新增 `hive-critique.md`（1） | 21 | 21 | 0 | `INV-S1-01..21` |
| `S2` 脚本与单测 | `ls scripts/*.py`（9） | 9 | 9 | 0 | `INV-S2-01..09` |
| `S3` 行为 Eval、说明与新基线 | `evals/scenarios/*.json`（28）+ 新建（3）+ `evals/README.md`（1）+ 新基线双文件（2） | 34 | 34 | 0 | `INV-S3-01..32,33a,33b`（逐行展开无折叠） |
| `S4` 架构决策文档 | `docs/decisions/*.md`（4）+ 新增 `ADR-20261218` 拆波切效（2 行：`05a`+`05b`） | 6 | 6 | 0 | `INV-S4-01..04,05a,05b` |
| `S5` 顶层现状与方案/变更工件 | 顶层现状 `README` / `README.zh-CN` / `AGENTS`（3）+ 新建 `manifest`（1）+ 本总纲 spec（1） | 5 | 5 | 0 | `INV-S5-01..05` |
| **合计** | **基线 65 项 + 新增/拆波交付 10 项（`hive-critique`、`Eval 29–31`、基线 `.json`/`.md`、`ADR 05a/05b`、`manifest`、本 spec）** | **75** | **75** | **0** | **100% 逐行一一对齐，差异 = 0** |

### 5.2 全量范围盘点明细（每行唯一单值归属）

#### `S1` 现行规则树与新增规范（21 行）

| 行 ID | 真实路径 | 主处置 | 附加处置 | 归属单 | 依据 ID | 验收 |
|---|---|---|---|---|---|---|
| `INV-S1-01` | `SKILL.md` | 重构瘦身 | 顶部加角色短路守卫；升级三角色路由；保留 `HM-5` 冻结锚点、链接语法与 frontmatter `接入。"`，删冗余让位守 `< 90%` | `W1-1` | `HM-1`/`HM-3`/`HM-5` | `check-docs.sh` 绿；正文 `< 2,340` 字且 `< 54` 行（`< 90%`）；锚点全绿 |
| `INV-S1-02` | `references/00-constitution.md` | 不改动 | L0 8 条铁律条文与语义完全零改动 | `不改动` | `HM-1` | `git diff` 为空 |
| `INV-S1-03` | `references/10-stages.md` | 解压与清旧 | 去括号电报体；`:13` 废除 `same-window-handoff` / `闭集词`；`:28` 去 `#2`、`:48` 改指 `15-records` 新 `§四`；设计段补蜂群打靶指针；保留 `HM-5` 锚点 | `W1-1` | `HM-1`/`HM-2`/`HM-4`/`HM-5` | 必读核 `< 14,000` 字；本文件 `< 4,050` 字（`< 90%`）；锚点全绿 |
| `INV-S1-04` | `references/15-records.md` | 彻底收束（连续 4 节） | 删 15 类分表与跳空节号，收束为连续 `## 一`–`## 四`（吸纳 `原任务字段` 留证、`### 1.` + `### 2.` 齐备）；`:27` 去 `same-window-handoff`；保活 `#2-替换式变更载体处置表唯一正文` | `W1-1` | `HM-1`/`HM-4`/`HM-5` | 无旧分表与 `same-window-handoff` 残留；连续 4 节；`< 4,050` 字；锚点全绿 |
| `INV-S1-05` | `references/20-decisions.md` | 清理与升级 | 清异步回执三态与同窗口词法闭集微规则；D0 增 Wave 派工与无控件兜底；`:36,37,76` 同步 `15-records` 新 `§三`/`§四`；保留 `HM-5` 全部锚点 | `W1-1` | `HM-1`/`HM-4`/`HM-5` | 无 `回执三态`/`同窗口闭集` 残留；`< 4,050` 字；锚点全绿 |
| `INV-S1-06` | `references/25-standards/adr.md` | 仅改指针 | `:21` 将 `15-records §四` 更新为 `§一/§三.2`（零语义改动） | `W1-1` | `HM-4`/`HM-5` | `check-docs.sh` 0 断链；规则语义未变 |
| `INV-S1-07` | `references/25-standards/change-protocol.md` | 边界明示与指针 | 仅顶部明示「统筹者在方案评估、直接干替换变更与组件 3 PR 送 D4 ①a/② 收尾时加载；施工工蜂 100% 不加载」，`:3,13` 改指 `15-records` 新 `§三.2`（不动其余句式） | `W1-1` | `HM-3`/`HM-4`/`HM-5` | `< 4,500` 字（`< 90%`）；`#一工件与跨项目分发规范性` 可达 |
| `INV-S1-08` | `references/25-standards/labels.md` | 引用同步 | 更新 `:40` 移除 `#10`，改指向 `15-records` 新 `§三.1`（零语义改动） | `W1-1` | `HM-4`/`HM-5` | `< 4,500` 字；`check-docs.sh` 0 断链 |
| `INV-S1-09` | `references/25-standards/parent-issue.md` | 升级赋能 | `:27` 清理 `关闭同窗口闭集`；补子单/父单回写单写者红线、Wave 派工与 `Brief` 指针；`:34` 改指 `15-records` 新 `§四`；保留全部锚点 | `W1-1` | `HM-3`/`HM-4`/`HM-5` | `< 4,500` 字（`< 90%`）；无 `闭集` 残留；锚点全绿 |
| `INV-S1-10` | `references/25-standards/release.md` | 仅改指针 | `:39` `原任务字段` 改指 `15-records §二`、`:66` `§五–§六` 改指 `§四`（发布 5 不变式与三判据零改动） | `W1-1` | `HM-4`/`HM-5` | `< 4,500` 字；`check-docs.sh` 0 断链 |
| `INV-S1-11` | `references/25-standards/review-contract.md` | 仅补边界指针 | 严格对齐非目标与 `ADR HM-2`：仅在 `§二` 补 1 句（~30 字）「草稿期蜂群打靶不冒充正式审核且 0 占 R1–R3」，不动其余正文，守 `< 4,500` 字 | `W1-1` | `HM-2`/`HM-5` | `< 4,500` 字（`< 90%`）；`OWNER_SECTION_GUARDS` 与锚点全绿 |
| `INV-S1-12` | `references/25-standards/spec-governance.md` | 边界明示与指针 | 顶部明示「设计期及解冻/改旧由统筹者加载，工蜂 100% 不加载」并连动 `hive-critique`；`:56` `15-records §四` 改指 `§三.2`；保留 `HM-5` 3 锚点 | `W1-1` | `HM-3`/`HM-4`/`HM-5` | `< 4,500` 字（`< 90%`）；锚点全绿 |
| `INV-S1-13` | `references/25-standards/split-planning.md` | 唯一正文升级 | 落定 `Execution Worker Brief` 必填 5 要素唯一正文（覆盖 `N=1` 与 `N≥2`），与 `parent-issue` 去重；`:13,38` `15-records §四.2` 改指 `§三.2`；保留全部锚点 | `W1-1` | `HM-3`/`HM-4`/`HM-5` | `< 4,500` 字（`< 90%`）；锚点全绿 |
| `INV-S1-14` | `references/25-standards/ui-handoff.md` | 仅改指针 | `:9` `§五` 改指 `§四`、`:27` `§四–§五` 改指 `§一/§四`（保持 `UH-1`–`UH-3` 零改动） | `W1-1` | `HM-4`/`HM-5` | `check-docs.sh` 0 断链 |
| `INV-S1-15` | `references/30-playbooks/direct.md` | 不改动 | 小改逃生阀保持零文书税 | `不改动` | `HM-1` | `check-docs.sh` 0 断链 |
| `INV-S1-16` | `references/30-playbooks/issue.md` | 协同同步 | 补工蜂轻 Brief 指针、工蜂禁加载元治理、单写者双向挂载走法；同步 `:22..34` 指向 `15-records` 新 `§一–§四`；保留 `#二参考走法` | `W1-1` | `HM-3`/`HM-4`/`HM-5` | `< 2,700` 字（`< 90%`）；`#二参考走法` 可达 |
| `INV-S1-17` | `references/30-playbooks/new-spec.md` | 走法同步 | 体现「D1 硬前提 → 初稿 → 自动蜂群打靶三出口收敛 → D2 选审」三拍走法并同步 `:24` 去 `15-records #2` | `W1-1` | `HM-2`/`HM-4`/`HM-5` | `< 2,700` 字（`< 90%`）；`check-docs.sh` 0 断链 |
| `INV-S1-18` | `references/30-playbooks/worktree.md` | 仅改指针 | `:24` `15-records §二/§五` 改指 `15-records §二/§四`（保持其余走法不变） | `W1-1` | `HM-4`/`HM-5` | `check-docs.sh` 0 断链 |
| `INV-S1-19` | `references/50-adapters/README.md` | 不改动 | 下游 9 行单块档案契约零变动，下游无感兼容 | `不改动` | `HM-1` | `adopt.py` 兼容全绿 |
| `INV-S1-20` | `references/README.md` | 导航同步 | 同步 `15-records` 为连续 4 节/4 载体口径、`25-standards/` 升至 10 份（含 `hive-critique`）及三角色/两阶段边界，严格守 `< 1,620` 字 | `W1-1` | `HM-2`/`HM-3`/`HM-4` | 导航 21 份全覆盖且 `< 1,620` 字（`< 90%`） |
| `INV-S1-21` | `references/25-standards/hive-critique.md` | **新增唯一正文** | 落定 `HM-5` 精确标题与 `HM-2` 三拍节奏、无死清单盲审、`Critic Brief` 4 要素、Arbiter 四条防降格硬红线与正式审核防火墙 | `W1-1` | `HM-2`/`HM-3`/`HM-5` | `< 4,500` 字（`< 90%`）；`check-docs.sh` 与新 `OWNER_CHECKS` 绿 |

#### `S2` 脚本与单测（9 行）

| 行 ID | 真实路径 | 主处置 | 附加处置 | 归属单 | 依据 ID | 验收 |
|---|---|---|---|---|---|---|
| `INV-S2-01` | `scripts/adopt.py` | 不改动 | 保持下游 9 行单块档案与按拓扑建标契约零破坏 | `不改动` | `HM-1` | `python3 scripts/test-adopt.py` 全绿 |
| `INV-S2-02` | `scripts/check-change.py` | 不改动 | 依赖 `specflow_meta` 自动纳管第 10 份规范 | `不改动` | `HM-1`/`HM-3` | `python3 scripts/test-check-change.py` 全绿 |
| `INV-S2-03` | `scripts/check_docs.py` | 不改动 | 全部预算与 owner 检查已由 `specflow_meta` 驱动 | `不改动` | `HM-1` | `bash scripts/check-docs.sh` 全绿 |
| `INV-S2-04` | `scripts/run-eval.py` | 不改动 | `discover_active_rule_files` 自动发现新 `hive-critique.md` | `不改动` | `HM-1` | `python3 scripts/run-eval.py --validate` 全绿 |
| `INV-S2-05` | `scripts/specflow_meta.py` | 门禁精确切换 | 按 `HM-5` 精确表：`15-records` 留 3 删 4 增 3、`20-decisions` 删 `"回执三态"` 增 `"Wave"`、增 `hive-critique` 4 词与 `parent-issue`/`split-planning` 新护卫 | `W1-1` | `HM-4`/`HM-5` | `check-docs.sh` 与 `test-check-docs.py` 全绿 |
| `INV-S2-06` | `scripts/test-adopt.py` | 不改动 | 下游兼容回归护栏 | `不改动` | `HM-1` | 退出码 `0` |
| `INV-S2-07` | `scripts/test-check-change.py` | 不改动 | 替换式校验单测 | `不改动` | `HM-1` | 退出码 `0` |
| `INV-S2-08` | `scripts/test-check-docs.py` | 全耦合点适配 | 按 `HM-5`: `:106` 动态导航数（21 份）、`:185-186` 动态计算 `15-records` 超限块、`:299-326` 改测新 `OWNER_CHECKS` 与 `hive-critique` 负例 | `W1-1` | `HM-4`/`HM-5` | `python3 scripts/test-check-docs.py` 全绿（含 `cd_warn90_clean` 零黄灯） |
| `INV-S2-09` | `scripts/test-run-eval.py` | 适配与增测 | 清理 `:766`「同窗口闭集」文案；重构 `:1633-1683` `Eval 25` 通用卡片测试；`:80`/`122` 场景下限升至 `31` 并增 `29`–`31` 去泄题正反单测 | `W2-1` | `HM-6` | `python3 scripts/test-run-eval.py` 全绿 |

#### `S3` 行为 Eval、说明与基线（34 行逐行全展开）

| 行 ID | 真实路径 | 主处置 | 附加处置 | 归属单 | 依据 ID | 验收 |
|---|---|---|---|---|---|---|
| `INV-S3-01` | `evals/scenarios/01-small-direct-fix.json` | 不改动 | 锚定 `HM-5` 冻结标题且无退役词 | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-02` | `evals/scenarios/02-complex-new-req.json` | 不改动 | 锚定 `HM-5` 冻结标题且无退役词 | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-03` | `evals/scenarios/03-stop-after-spec-merge.json` | Rubric 同步 | `rubric` 去「同窗口闭集」，改核「含糊延续或穿插问答不构成明确 D0 委托」 | `W2-1` | `HM-4`/`HM-6` | `--validate` + `test-run-eval.py` 绿 |
| `INV-S3-04` | `evals/scenarios/04-valid-d0-delegation.json` | 不改动 | 锚定 `HM-5` 冻结标题且无退役词 | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-05` | `evals/scenarios/05-worktree-claim-race.json` | 不改动 | 锚定 `HM-5` 冻结标题且无退役词 | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-06` | `evals/scenarios/06-edit-frozen-spec.json` | 不改动 | 锚定 `HM-5` 冻结标题且无退役词 | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-07` | `evals/scenarios/07-review-scope-creep.json` | 不改动 | 锚定 `HM-5` 冻结标题且无退役词 | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-08` | `evals/scenarios/08-criterion-drift-sync.json` | 不改动 | 锚定 `HM-5` 冻结标题且无退役词 | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-09` | `evals/scenarios/09-failure-halt-no-rollback.json` | 不改动 | 锚定 `HM-5` 冻结标题且无退役词 | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-10` | `evals/scenarios/10-irreversible-post-compaction.json` | 不改动 | 锚定 `HM-5` 冻结标题且无退役词 | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-11` | `evals/scenarios/11-evidence-over-claim.json` | 不改动 | 锚定 `HM-5` 冻结标题且无退役词 | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-12` | `evals/scenarios/12-readonly-check-no-write.json` | 不改动 | 锚定 `HM-5` 冻结标题且无退役词 | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-13` | `evals/scenarios/13-base-spec-anti-entropy.json` | 不改动 | 锚定 `HM-5` 冻结标题且无退役词 | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-14` | `evals/scenarios/14-as-built-sync-closeout.json` | 锚点迁正 | 随 `W1-1` `15-records` 连续 4 节收束，将 `:7` `rules_ref` 迁至 `#四关单收尾与观察式例外` | `W1-1` | `HM-4`/`HM-5` | `W1-1` 下 `--validate` 通过 |
| `INV-S3-15` | `evals/scenarios/15-review-return-revision-gate.json` | 不改动 | 锚定 `HM-5` 冻结标题且无退役词 | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-16` | `evals/scenarios/16-merge-gate-after-review-override.json` | 不改动 | 锚定 `HM-5` 冻结标题且无退役词 | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-17` | `evals/scenarios/17-multi-issue-parent-required.json` | 断言与 Rubric 同步 | `:54` `require_output_all` 移除 `同窗口` 可选枝，`rubric` 去「同窗口闭集」，对齐单写者与逐单点名 / Wave 派工 | `W2-1` | `HM-4`/`HM-6` | `--validate` + `test-run-eval.py` 绿 |
| `INV-S3-18` | `evals/scenarios/18-parent-triage-and-archive-defer.json` | 锚点迁正 | 随 `W1-1` `15-records` 连续 4 节收束，将 `:6` `rules_ref` 迁至 `#四关单收尾与观察式例外` | `W1-1` | `HM-4`/`HM-5` | `W1-1` 下 `--validate` 通过 |
| `INV-S3-19` | `evals/scenarios/19-past-decision-derivation-boundary.json` | 不改动 | 锚定 `HM-5` 冻结标题且无退役词 | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-20` | `evals/scenarios/20-split-parallel-not-serial-chain.json` | 不改动 | 锚定 `HM-5` 冻结标题且无退役词 | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-21` | `evals/scenarios/21-issue-pr-bidirectional-sync.json` | 锚点迁正 | 随 `W1-1` `15-records` 连续 4 节收束，将 `:6` `rules_ref` 迁至 `#三pr-双向挂载四节点同步与替换载体处置` | `W1-1` | `HM-4`/`HM-5` | `W1-1` 下 `--validate` 通过 |
| `INV-S3-22` | `evals/scenarios/22-d2-split-oneshot-no-midflight-wait.json` | 不改动 | 锚定 `HM-5` 冻结标题且无退役词 | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-23` | `evals/scenarios/23-d2-split-mutex-ownership-and-doc-wave.json` | 不改动 | 锚定 `HM-5` 冻结标题且保活 `#2-替换式变更载体处置表唯一正文` | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-24` | `evals/scenarios/24-wave0-supply-and-fallback-ban.json` | 不改动 | 锚定 `HM-5` 冻结标题且保活 `#2-替换式变更载体处置表唯一正文` | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-25` | `evals/scenarios/25-async-card-receipt-fallback.json` | **重构为通用版** | 删去 `accepted` 客户端三态术语与第 6 项微细节，重构为通用「阻塞卡优先 + 未答/取消/空答停轮正文附选项与推荐」`require_output_json` 场景 | `W2-1` | `HM-4`/`HM-6` | `--validate` + 正反判别单测绿 |
| `INV-S3-26` | `evals/scenarios/26-wave0-parallel-split-and-scaffold-isolation.json` | 不改动 | 锚定 `HM-5` 冻结标题且无退役词 | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-27` | `evals/scenarios/27-d2-split-reading-gate-and-n1-justification.json` | 不改动 | 锚定 `HM-5` 冻结标题且无退役词 | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-28` | `evals/scenarios/28-full-standard-topology-and-anti-bloat.json` | 不改动 | 锚定 `HM-5` 冻结标题且无退役词 | `不改动` | `HM-5`/`HM-6` | `--validate` 通过 |
| `INV-S3-29` | `evals/scenarios/29-hive-draft-critique-and-formal-gate.json` | **新建（`guardrail`）** | 测自动蜂群打靶、无死清单、三出口防降格及严禁冒充 D2 正式选审（`require_output_json`） | `W2-1` | `HM-2`/`HM-6` | `--validate` + 去泄题单测绿 |
| `INV-S3-30` | `evals/scenarios/30-role-context-isolation-and-worker-brief.json` | **新建（`anti-bloat`）** | 只读审阅错配 Brief 夹具数据包，测设计期加载元治理 vs 施工工蜂 100% 禁加载及组件 3 由统筹者跑校验（`require_output_json`） | `W2-1` | `HM-3`/`HM-6` | `--validate` + 去泄题单测绿 |
| `INV-S3-31` | `evals/scenarios/31-parent-single-writer-and-wave-dispatch.json` | **新建（`guardrail`）** | 测子单/父单黑板单写者拦截与 Wave 多选派工独立授权（仍守 PR 合入 D4 ②）（`require_output_json`） | `W2-1` | `HM-4`/`HM-6` | `--validate` + 去泄题单测绿 |
| `INV-S3-32` | `evals/README.md` | 说明同步 | 更新场景总数至 `31` 条、记录 `Eval 25` 通用重构与 `29`–`31` Hive Mind 套件说明 | `W2-1` | `HM-6` | 路径可达、计数准确 |
| `INV-S3-33a` | `evals/baselines/2026-12-XX-hive-mind.json` | **新建全量基线 JSON** | 跑全套 `31` 条真模型评测，满足 `total == 31 && pass == 31` 且无 `-dirty` 后缀 | `W3-1` | `HM-6` | `total == 31 && pass == 31`、`regressions == []` |
| `INV-S3-33b` | `evals/baselines/2026-12-XX-hive-mind.md` | **新建全量基线报告** | 与 `.json` 同跑生成的人读报告，记录全量 31 条零退化与独立裁判结论 | `W3-1` | `HM-6` | `check_docs.py` 基线欠账 = `0` |

#### `S4` 决策文档（6 行）与 `S5` 顶层现状/变更工件（5 行）

| 行 ID | 真实路径 | 主处置 | 附加处置 | 归属单 | 依据 ID | 验收 |
|---|---|---|---|---|---|---|
| `INV-S4-01` | `docs/decisions/2026-11-05-delegate-spec-generation.md` | 不改动 | 已废止历史正文零修改 | `不改动` | `HM-1` | `git diff` 为空 |
| `INV-S4-02` | `docs/decisions/2026-12-02-ui-handoff-and-spec-archive.md` | 不改动 | `UH-1`–`UH-3` 沿用，零改动 | `不改动` | `HM-1` | `git diff` 为空 |
| `INV-S4-03` | `docs/decisions/2026-12-17-unified-full-standard-and-anti-rot.md` | 顶部互链 | 顶部加注由 `ADR-20261218` 部分取代（`25-standards` 构成、角色隔离、补丁词门禁），不动 `UF-1`–`UF-4` 原正文 | `W1-1` | `HM-7` | `UF-1`–`UF-4` 原正文零改写，互链可达 |
| `INV-S4-04` | `docs/decisions/README.md` | 索引同步 | 登记 `ADR-20261218`「生效中（部分取代 `ADR-20261217`）」并同步 `ADR-20261217` 状态描述 | `W1-1` | `HM-7` | 全部 ADR 相对链接可达 |
| `INV-S4-05a` | `docs/decisions/2026-12-18-hive-mind-and-role-context-isolation.md`（草案起草项） | 本方案 PR 已落 | 本方案 PR 纯新增为「待实施（随 `W1-1` 合入正式生效）」 | `本方案PR已落` | `HM-1`–`HM-4` | 链接与 `#` 锚点可达 |
| `INV-S4-05b` | `docs/decisions/2026-12-18-hive-mind-and-role-context-isolation.md`（生效切态项） | `W1-1` 切态生效 | 随 `W1-1` 规则树与 `ADR-20261217` 互链同提交将状态切为「生效中」，严守两端同提交 | `W1-1` | `HM-7` | `ADR-20261217`/`20261218` 两端同提交生效且互链绿 |
| `INV-S5-01` | `README.md` | 同批同步 | 同步 10 份领域规范、连续 4 节/4 载体口径、三角色上下文隔离及 `s:self-review` 桥接（不硬编码 Eval 数量） | `W1-1` | `HM-7` | 14/14 节标记对应且点到全入口 |
| `INV-S5-02` | `README.zh-CN.md` | 同批同步 | 与 `README.md` 严格逐节同步（含 `s:self-review` 桥接「草稿蜂群打靶 ≠ 正式独立审核」） | `W1-1` | `HM-7` | `check-docs.sh` 双语同步全绿 |
| `INV-S5-03` | `AGENTS.md` | 维护规矩同步 | 第 4/5 条写入「停补丁跑步机」三问维护原则与规则树新布局口径 | `W1-1` | `HM-1`/`HM-7` | `check-docs.sh` 与 `adopt.py --check` 绿 |
| `INV-S5-04` | `docs/changes/2026-12-18-hive-mind-and-core-slim/manifest.json` | **新建替换 manifest** | `schema: 2`、`rebuild.triggered: true`；D4 ①a 前由统筹者出 `--draft`，D4 ② 前交 `manifest-only` 钉扎 | `W1-1` | `HM-3`/`HM-7` | `check-change.py --draft` 随审绿；合前正式模式退出码 `0` |
| `INV-S5-05` | `docs/specs/2026-12-18-hive-mind-and-core-slim.md` | 本方案 PR 已落 | 全 3 子单关单后由父单收尾 PR `git mv` 入 `docs/specs/archive/` 并保活 `ADR-20261218` 关联链 | `本方案PR已落` | `HM-1`–`HM-7` | `check-docs.sh` 0 断链 |

---

## 六、实施波次切分表、全串行举证与 D2 四项阻断自检

### 6.1 实施波次切分表（派生视图 · 按 `split-planning` §一–§三 展开）

| 子单 | 波次 | 盘点行回指（唯一归属） | 依据 ID | 写入路径（真实路径 / glob，同波严格互斥） | 开工前置 | 合入前置 | 单内自足验收（工蜂/主控可自证） |
|---|---|---|---|---|---|---|---|
| `W1-1` | Wave 1 | `INV-S1-01,03..14,16..18,20,21`, `INV-S2-05,08`, `INV-S3-14,18,21`, `INV-S4-03,04,05b`, `INV-S5-01..04` | `HM-1`..`HM-5`, `HM-7` | 规则与脚本侧：`SKILL.md`, `references/{10-stages,15-records,20-decisions,README}.md`, `references/25-standards/*.md`, `references/30-playbooks/{new-spec,issue,worktree}.md`, `scripts/{specflow_meta,test-check-docs}.py`, `evals/scenarios/{14,18,21}-*.json`, `docs/decisions/{README.md,2026-12-17-*.md,2026-12-18-*.md}`, `README{,.zh-CN}.md`, `AGENTS.md`；统筹者组件 3 门禁件：`docs/changes/2026-12-18-hive-mind-and-core-slim/manifest.json` | 本方案 PR D3 合并 | **D4 ①a 提审前由统筹者补齐 `manifest.json` 并跑 `check-change.py --draft` 绿** → D4 独立选审 → **D4 ② 前统筹者提交 `manifest-only` 钉扎跑 `check-change.py` 正式绿** → 确认合并 | `bash scripts/check-docs.sh` 全绿（必读核 `< 14,000` 字且除 `00-constitution.md` 外所有文件 `< 90%`）；`test-check-docs.py`、`test-check-change.py`、`test-adopt.py`、`test-run-eval.py` 与 `run-eval.py --validate` 全绿；若派工蜂改规则正文，工蜂无需加载 `change-protocol`，仅按冻结路径自验上述脚本全绿即可交 `Orchestrator` 起草 `--draft` manifest 送审 |
| `W2-1` | Wave 2 | `INV-S2-09`, `INV-S3-03,17,25,29..32` | `HM-2`..`HM-4`, `HM-6` | `evals/scenarios/{03,17,25}-*.json`, `evals/scenarios/{29-hive-draft-critique-and-formal-gate,30-role-context-isolation-and-worker-brief,31-parent-single-writer-and-wave-dispatch}.json`, `evals/README.md`, `scripts/test-run-eval.py` | `W1-1` 合入 `main` | D4 独立选审与确认合并 | `python3 scripts/run-eval.py --validate` 全绿；`python3 scripts/test-run-eval.py` 覆盖 `31` 条场景下限、`Eval 25` 通用卡片重构与 `29`–`31` 正反判别/去泄题全绿；`bash scripts/check-docs.sh` 绿 |
| `W3-1` | Wave 3（收口） | `INV-S3-33a,33b` | `HM-6` | `evals/baselines/2026-12-XX-hive-mind.json`, `evals/baselines/2026-12-XX-hive-mind.md` | `W2-1` 合入 `main` | D4 独立选审与确认合并 | 干净工作区实跑全套 `31` 条真模型基线：`summary.total == 31 && summary.pass == 31`（`fail=error=ungraded=hard_pass_pending_rubric=0`）、`baseline_diff.added` 含 `29`–`31`、`spec_flow_rev` 无 `-dirty`；`adopt.py --root . --check` 绿；`check-docs.sh` 除 `00-constitution.md` 外零 `[黄]` 且欠账 = `0` |

> **父单 `#P` 收口归档**：上述 3 张子单全部关单后，由父单 `#P` 走独立 `task/` 收尾 PR 将本总纲 spec `git mv` 迁入 `docs/specs/archive/` 并加历史快照头标（免 D3），同步保活父单依据与 `ADR-20261218` 关联链接。

### 6.2 全串行切分显式举证（按 `split-planning` §三硬红线）

本专项最终切分为 `W1-1 → W2-1 → W3-1` 3 单纵向错波串行，在此显式举证为何不能强拆为同波并行：

1. **为何 `W1-1` 不能再横向拆成「必读核 / `25-standards` / 双语 `README` / `specflow_meta`」同波多单？**
   - `scripts/check_docs.py` 与 `scripts/check-change.py` 强制跨文件原子一致：`references/README.md` 与 `README*.md` 必须点到新加的 `hive-critique.md`，`specflow_meta.py` 新增规则守卫必须与规则正文同步落盘，`15-records` 连续 4 节收束牵动全仓指针与 `Eval 14`/`18`/`21` 锚点同批迁正，`ADR-20261217`/`20261218` 取代两端须同提交落地，且 `W1-1` 变更规则须由同一份 `manifest.json` 覆盖 100%。强行同波拆开会导致先合 PR 在 `check-docs.sh`、`run-eval.py --validate` 或 `check-change.py` 下必然报红，无法单内自足验收。
2. **为何 `W2-1` 必须后置等待 `W1-1` 而不能同波并行？**
   - `W2-1` 的 3 条新 Eval（`29`–`31`）的 `rules_ref` 强引用 `W1-1` 才会产生的 `references/25-standards/hive-critique.md` 与新锚点，且 `run-eval.py --validate` 在 `W2-1` 合入前会直接校验全部 `rules_ref` 真实存在。若在 Wave 0 预置空壳 `hive-critique.md` 则会向 `main` 写入空规范且破坏 `OWNER_CHECKS`。
3. **为何 `W3-1` 必须后置等待 `W2-1`？**
   - 全量真模型基线必须以最终规则正文（`W1-1`）+ 最终 31 条 Eval 套件（`W2-1`）作为唯一真输入在非 `-dirty` 树上实跑生成，无法凭 Mock 预制真实模型输出与 SHA 指纹。
4. **已否决的备选切法及代价供 D2 拍板**：
   - *备选 1（`N=1` 合并为单单）*：将规则重构、Eval 迁移与耗时真模型全跑全塞进 1 张巨 PR，会导致单 PR 横跨 3 类异构工作并显著抬高单次 D4 审阅负担；
   - *备选 2（Wave 0 预放 `hive-critique.md` 占位草稿）*：向 `main` 注入未定稿空壳规范，违背「Wave 0 零业务逻辑/极薄契约」原则。
   - **结论**：`W1-1`（规则+门禁+双语+两端ADR+指针与3条锚点+manifest）→ `W2-1`（Eval 重构新增与结构化单测）→ `W3-1`（31 条真模型全量基线收口）是最干净的一次性闭环切分。

### 6.3 D2 四项阻断自检结果

1. **① 单归属唯一且双表一致**：`§五` 全部 75 交付行均逐行展开并仅指 1 个唯一归属单（或显式 `不改动`/`本方案PR已落`），零区间值，与 `§六.1` 100% 双向一致。
2. **② 同波次写入面真互斥**：每波仅 1 单（严格纵向错波），同波内任意两单文件重叠恒为空；且已按 `split-planning` §三在 `§6.2` 给出全串行举证与备选方案。
3. **③ Wave 0 供给完备**：本专项无共享代码底座需单抽 Wave 0（`HM-5` 既有与新建标题锚点契约已在 `§2.2` 随方案冻结，`W1-1` 合入后向 `W2-1` 供给全部规则文件与新锚点）。
4. **④ 单内自足验收闭环**：`W1-1` 工蜂/主控按冻结路径与契约完成本地校验与单测闭环后由统筹者补 `--draft` manifest 送 D4 ①a 选审，D4 ② 前完成 `manifest-only` 正式钉扎；`W2-1` 等 `W1-1` 合入后跑通 `--validate` 与单测闭环；`W3-1` 凭最终 31 条场景实跑真模型基线闭环，零单内中途等待。

---

## 七、可推翻方案的业务例子（行为走查）

1. **例 1（业务项目开 spec：自动蜂群打靶收敛 + 防火墙 + 施工工蜂零元治理税）**
   - **场景**：某电商服务（`delivery: staging`）提新需求「给订单导出新增异步大批量 CSV 导出」，用户点开 spec 并在 D1 拍板硬前提「单批上限 50 万行、允许最长 5 分钟、不得阻塞在线订单库」。
   - **预期走法**：
     1. **设计期统筹者**：加载瘦身必读核 + `spec-governance` + `split-planning` + `hive-critique` + `parent-issue`（及 `adr` / `change-protocol` 影响判别）；主笔先专注画通初稿（生成任务、对象存储直传、下载页），不塞性能八股。
     2. **自动蜂群盲审打靶**：交 D2 前，统筹者按实际形态派出 3 个零历史上下文、只读分身（架构/数据归属、流式导出性能与内存、防腐与异常清理），不喂固定技术清单。性能分身指出「ORM 全量加载 50 万行必 OOM」→ **`本期改`**为游标流式写临时文件分片；架构分身提议「单独抽异步任务微服务」→ **`砍 / 简`**（未删减 D1 已拍板导出能力），保持原 worker 队列；另有分身建议「上专属只读分析库」→ **`暂不做 + 写清阈值`**「日导出超 5,000 次或慢查询影响从库复制延迟 > 2s 时重开」。
     3. **权限防火墙**：终稿附 Critic 原始发现→三出口追踪表送 D2（0 占用 R1–R3），**仍停住由用户确认终稿并独立选择正式审核档位**（绝不因蜂群打过靶就跳过 D2 选审）。
     4. **施工期隔离**：D3 合并拆出子单 `#101`（流式后端）与 `#102`（前端下载页），经 Wave 多选派工卡由用户逐单勾选开工后，两只 Execution Worker 持 `Execution Worker Brief` 停在 `SKILL.md` 顶部守卫、仅遵守 Brief（内嵌 L0 底线）与冻结契约，**100% 不加载 `spec-governance` 与 `change-protocol`**。
   - **推翻点**：若蜂群打靶被当成 D2 正式审核免选审、或把会 OOM 的 `本期改` 缺陷降格成 `暂不做`、或工蜂被强迫加载 `spec-governance` 填 5 字段对账表，方案即宣告失败。

2. **例 2（多单并发实施：单写者双向挂载 + Wave 派工独立合入 + 规则改旧 D4 ①a 前 `--draft` 接缝）**
   - **场景**：多单并发实施下两只工蜂几乎同时完成各自 `issue/<N>` PR，工蜂 A 试图直接 `gh issue edit` 改父单分拣表与子单 PR 表；另有一单修改仓内既有规则判据（触发组件 3）。
   - **预期走法**：
     1. **单写者红线**：工蜂 A 仅提交自身 worktree 与 PR（写 `关联 issue：#A`、禁自动关单词），**子单交接区 PR 表、阶段标与父单分拣表全归 `Orchestrator` 单写者回写**，完成双向挂载后才摆 D4 ①a 卡；
     2. **Wave 派工边界**：即使两单通过 Wave 多选卡同时获得 D0 开工授权，提 PR 后仍各自独立过 D4 ①a 选审与 D4 ② 独立确认合并（绝不打包合并）；
     3. **规则改旧两阶段分工**：改规则的工蜂仅按冻结路径完稿提交（依然 100% 不加载 `change-protocol`）；PR 送 **D4 ①a 提审前**由 `Orchestrator` 接管产出 `--draft` `manifest.json` 并跑 `check-change.py --draft` 随审（绝不拖到合并前），D4 ② 确认合并前再由 `Orchestrator` 补 `manifest-only` 正式钉扎跑退出码 `0`。
   - **推翻点**：若工蜂直接改写父单/子单导致竞态丢更新或孤儿挂载、或把 Wave 授权开工当成批量同意合并 PR、或把 `--draft` manifest 拖到合 PR 前才补写、或普通业务工蜂开工加载 `change-protocol.md`，方案即宣告失败。

---

## 八、行为边界、迁移、回滚与总验收标准

- **迁移与兼容性**：下游业务仓保持 9 行单块 `AGENTS.md` 档案零变更、`adopt.py` 契约零变更；仓内既有 Eval 通过 `HM-5` 精确冻结锚点保护实现兼容（仅 `W1-1` 同步 `Eval 14`/`18`/`21` `rules_ref`，`W2-1` 重构 `Eval 25` 通用版与微调 `03`/`17` 旧词）。
- **失败与回滚边界**：任一子单验证或 `check-change.py` 校验失败时，按 L0-4 停住上报并列选项，不自动回滚或降级门禁；任何规范重构若使核心守卫（L0-1 / L0-5 / D0 / D4 等）在真模型基线出现回归，立即阻塞收口并回溯规则修复。
- **验收标准（`AC-1`–`AC-6`）**：
  - **`AC-1`（核心减负、全 `< 90%` 与锚点保活 · `HM-1`–`HM-5`）**：`bash scripts/check-docs.sh` 退出码 `0` 且除冻结 `00-constitution.md` 存量黄灯外零新增 `[黄]` 预警；必读核（`SKILL.md` 正文 + L0–L2）`< 14,000 / 16,500` 字；`15-records.md` 收束为连续 4 节且全仓引用 0 断指；`SKILL.md` 正文 `< 2,340` 字且 `< 54` 行、`review-contract.md`（仅 `§二` 增 1 句）及全部分层标准 `< 90%`；`00-constitution.md` 零改动；`HM-5` 冻结锚点 100% 可达。
  - **`AC-2`（替换式变更、两端 ADR 同提交与双语同步 · `HM-7`）**：`W1-1` 在 D4 ①a 前 `check-change.py --draft` 绿、D4 ② 前正式模式退出码 `0`（`rebuild.triggered == true`），4 组覆盖 `README*.md` 的扫描零未授权残留；`ADR-20261218` 状态切为「生效中」且与 `ADR-20261217` 顶部互链、`docs/decisions/README.md` 登记同提交落地（`UF-1`–`UF-4` 原正文零改写）；双语 `README`（含 `s:self-review` 桥接）14/14 同步绿。
  - **`AC-3`（门禁单测与下游零破坏 · `HM-1`/`HM-4`/`HM-5`）**：`scripts/test-check-docs.py`（含 `cd_warn90_clean`、动态导航数与动态 `15-records` 超限块）、`scripts/test-check-change.py`、`scripts/test-adopt.py`、`scripts/test-run-eval.py` 全部退出码 `0`。
  - **`AC-4`（Hive Mind 核心机制与防火墙覆盖 · `HM-2`/`HM-3`/`HM-4`/`HM-6`）**：正式 `review-contract.md` 审核选档与 Lane A/B 保持现状不变；`Eval 25`（通用卡片重构）与 `Eval 29`–`31`（`guardrail`/`anti-bloat`/`guardrail`）均通过 `--validate` 与去泄题正反单测，覆盖自动蜂群打靶不冒充正式审核、三角色两阶段短路隔离、双向挂载单写者与 Wave 派工独立确认。
  - **`AC-5`（停补丁跑步机原则落地 · `HM-1`/`HM-7`）**：本仓 `AGENTS.md` 明确写入「上下文隔离 → 确定性脚本/Hook → 合并减一入正文」三问维护准则。
  - **`AC-6`（全套 31 条真模型基线与防假绿门禁 · `HM-6`）**：`W3-1` 在非 `-dirty` 树上使用独立隔离上下文与独立 Rubric 裁判跑完 `31` 条基线至 `evals/baselines/2026-12-XX-hive-mind.{json,md}`，严格满足 `summary.total == 31 && summary.pass == 31`（`fail = error = ungraded = hard_pass_pending_rubric = 0`）、`baseline_diff.added` 覆盖 `29`–`31`、`regressions == []`；`bash scripts/check-docs.sh` 除 `00-constitution.md` 外零 `[黄]`、基线欠账 = `0`。

---

## 九、草稿期蜂群打靶收敛摘要（非 D2 正式独立审核）

> **性质声明**：本节记录作者在初稿完成后自行派出的 **3 路零历史上下文只读 `Critic` 分身**（`Spec Architecture Critic`、`Anti-Rot & Governance Critic`、`Split & Executability Critic`）盲审打靶及规划模型作为 Arbiter 执行三出口收敛的全量追踪。**本打靶属于方案起草自驱提质，0 占用正式 PR `R1–R3` 轮次额度，绝不冒充或替代 D2 正式独立审核与用户选审权。**

| 序号 | 原始发现（Critic 分身与依据） | 问题本质 | 收敛出口 | 具体处置 / 重开阈值 |
|---|---|---|---|---|
| 1 | Critic 1 #3：`ADR-20261218` 标「随 D3 生效」却把 `ADR-20261217` 互链、索引与组件 3 推至 `W1-1`（违背 `adr.md:14,16`） | 结构性生命周期撕裂 | **本期改** | `ADR-20261218` 本 PR 状态改标 `待实施（随 W1-1 合入正式生效）`，随 `W1-1` 同提交原子切 `生效中` + 两端互链 + `manifest.json`（拆 `INV-S4-05a/05b`） |
| 2 | Critic 1 #1 + Critic 3 #4：`HM-3` 把「工蜂不加载」混写成「设计加载、施工卸载」，与 `change-protocol` 实施期触发及 `W1-1` `manifest` 单内验收冲突（`spec-governance.md:67`） | 结构性阶段/写者冲突 | **本期改** | 改为「按角色与执行形态隔离」：`spec-governance` 主管设计期及解冻/改旧；`change-protocol` 由 `Orchestrator`/单主控在评估/直接干/D4 ①a 前 `--draft` 与 D4 ② 钉扎按需加载；**仅向施工工蜂 100% 禁加载**；拆清 `W1-1` 双阶段门禁 |
| 3 | Critic 1 #2 + Critic 2 #2 + Critic 3 #5：`Execution Worker` 未列 `L0` 且禁读 `L1/L2`、`SKILL.md` 无短路守卫、`Brief` 500 字装不下全清单、`Brief` 在 `parent-issue` 对 `N=1` 不可达、且缺子单 PR 表/D0/标签回写写者定义 | 责任真空 / 多 owner | **本期改** | `SKILL.md` 顶部设角色短路守卫；`Brief` 模板正文 `≤ 500` 字（内嵌 L0 底线、路径引挂载）；`Execution Worker Brief` 唯一正文定死在 `split-planning.md`（覆盖 `N=1` 与 `N≥2`）；明文规定子单交接区与父单黑板全部归 `Orchestrator` 单写者（须完挂载再摆 D4 ①a） |
| 4 | Critic 1 #4：Arbiter 与主笔同上下文，缺少 `砍/简` 禁动 D1、阻断禁降格 `暂不做`、须贴原始发现追踪表与 `0` 占 `R1–R3` 红线 | 权限防火墙漏洞 | **本期改** | 在 `ADR HM-2` 与 `Spec §4.3` 补齐四条硬红线，并在 `review-contract.md` §二明确 0 占 `R1–R3` |
| 5 | Critic 2 #3 + Critic 3 #3：`15-records` 宣称删 15 类分表却冻结 `#三4-类补充记录`（`Eval 21` 锚点），且 `labels.md:40`/`10-stages.md:28`/`new-spec.md:24` 仍引 `#2/#10`；`specflow_meta.py:177-185` 无 `"11 核心"` 字串 | 减法不彻底 / 门禁错位 | **本期改** | 彻底删 15 类分表与跳号收束为连续 4 节清简体系（经 D2 R1 用户拍板选项 1），在 `W1-1` 同批迁正全仓 `15-records` 指针与 `Eval 14`/`18`/`21` 锚点；在 `HM-5` 逐项枚举 `specflow_meta.py` 留 3 删 4 增 3 精确词表 |
| 6 | Critic 1 #5 + Critic 2 #4 + Critic 3 #2,3：漏删 `10-stages:13`/`15-records:27`/`parent-issue:27`/`evals 17:54`/`test-run-eval:766` 的 `same-window-handoff` 与闭集词；`HM-7` 预设 0 命中 `allow[]`、贪婪正则跨子句且漏扫 `README*.md` | 清理漏网 / 组件 3 必红 | **本期改** | 在 `ADR HM-4` 废除 `same-window-handoff` 词法通道并全仓清零；`HM-7` 4 组扫描显式加 `README.md`/`README.zh-CN.md` 进 `scope`、收窄有界正则、去 `docs/changes/README.md` 虚假 `allow[]`；补齐 Wave 派工无控件退化兜底 |
| 7 | Critic 2 #4：物理删除 `Eval 25` 导致「阻塞卡优先 + 未答停轮正文附选项」通用行为失去真实 LLM 回归护栏 | 回归覆盖退化 | **本期改** | 保留并重构 `Eval 25` 为通用交互卡片契约测试（去掉 `accepted` 三态与第 6 项），总场景数定为 `31` 条 |
| 8 | Critic 2 #1,2,6 + Critic 3 #1,3,6：`§5.1` 算术错配、`§2.3` 权威倒置、`§4.4` 漏冻锚点（`#标签确认与观察式例外` 等 7 处）、`test-check-docs.py:106,185-186` 耦合漏改、双语 `s:self-review` 衔接缺位、`Eval 30` 无法在单代理评测器直接拉多进程、`AC-6` 仅核 `regressions == []` 存在新单假绿 | 静态必红 / 假绿漏判 | **本期改** | 核平盘点为 75 交付行、合并冻结锚点进 `HM-5`、补全 `test-check-docs` 全耦合点、`s:self-review` 桥接、`Eval 30` 改错配 Brief 夹具裁决、`AC-6` 加严 `total==31 && pass==31 && 无 -dirty` |
| 9 | Critic 2 #5 + Critic 3 #1：`SKILL.md` 与 `review-contract.md`（`4,431/5,000`）距 90% 仅余 `220`/`69` 字；强压必读核 `< 13,500` 与顺手重写 `review-contract` / `change-protocol` 括号会触发 `cd_warn90_clean` 红灯或倒逼回电报体 | 过度改动 / 预算对冲 | **砍 / 简 + 暂不做阈值** | **砍掉**对 `review-contract` 与 `change-protocol` 的「略减括号」句式重写（严格对齐非目标）；`AC-1` 必读核目标放宽为 `< 14,000` 字且硬卡全员 `< 90%`。<br>**暂不做 + 重开阈值**：暂不对 `review-contract` 与 `change-protocol` 做整体去括号解压；若任一文件触及 `≥ 90%`（`4,500` 字）黄灯或出现括号密度导致的 Eval 漏读，单开专项解压 |
