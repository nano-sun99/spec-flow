> 历史快照（2026-12-21）：本总纲规格已全部实施收口，现状以 [ADR-20261221](../../decisions/2026-12-21-hive-delivery-and-thin-control-plane.md) 与 [hive-delivery.md](../../../references/25-standards/hive-delivery.md) 为准。

# 规格：交付期 Hive Mind 灵活调度、L0-5 宪章例外与极薄确定性控制面

- **日期**：2026-12-21（PR #246 合并后 D3 改旧：补齐 D0 宪章例外、`dispatch_issue` 与单卡成章开启协议）
- **状态**：D3 改旧草稿（基于已合并基线 `59696c7` / PR #246；2026-12-21 经用户批准 L0-8 补 `L0-5`「派工」2 字并授权轻量 D3 改旧，待选审合并后同轮刷新 `#247`–`#251`）
- **目标分支**：`main`（原 PR #246 合并基线 `59696c7`）
- **形态**：**无页面**（纯 Markdown 规范、标准库 Python 极薄控制面脚本、单测、案例与行为 Eval）；**单 spec 拆多单**（`N = 4` 张子单：Wave 1 并行 `W1-1 // W1-2` → Wave 2 `W2-1` → Wave 3 `W3-1`，D3 合并后一步建 1 张跟踪父单 + 4 张子单）；**观察式例外**：无
- **关联长期 ADR**：[ADR-20261221-hive-delivery-and-thin-control-plane](../decisions/2026-12-21-hive-delivery-and-thin-control-plane.md)（过渡态 `待实施`，本方案 PR 严禁提前改 `ADR-20261218` 或索引；随 `W1-1` 同组件 3 manifest 原子切换为 `生效中` 并完成 [ADR-20261218](../decisions/2026-12-18-hive-mind-and-role-context-isolation.md) 顶部部分取代互链，不动旧 ADR 历史原正文）
- **治理组件判定**（按 [spec-governance.md](../../references/25-standards/spec-governance.md)）：
  - **精简底座**：启用（决定索引 + 局部决定正文 + 反熵增三问终稿 + 可推翻例子 + 验收标准）。
  - **组件 1（跨切面范围盘点表）**：**不触发**（非跨多业务 CRUD 入口或租户数据分层；跨规则/脚本/文档受影响文件与反向冲突清单在 `§2.2 HD-5` 与 `§6.1` 逐项枚举对齐，避免机械套重表）。
  - **组件 2（多文档 / ADR / 派生视图治理）**：**触发**（新增正式长期 ADR 部分取代 `ADR-20261218`，并含 `§六` 波次切分表派生视图；`§二` 已补齐完整 5 列覆盖图与 5 字段 owner 对账）。
  - **组件 3（替换式变更 manifest）**：本方案 PR 不适用（纯新增 ADR 草案与 spec，未改 `main` 既有规则或脚本）；**后续实施 `W1-1` PR 触发组件 3**（修改 `L0-5`、`review-contract.md`、`20-decisions.md`、`split-planning.md`、`SKILL.md` 等既有规则与 `25-standards/` 构成），由统筹者在 D4 ①a 前交 `--draft` manifest、D4 ② 前交 `manifest-only` 正式钉扎。

---

## 一、背景、目标与非目标

> 本节仅作背景与目标说明，不含规范性条款，不作为规则权威来源。

### 背景

- 2026-12-20 合入 `ADR-20261218` 后，`spec-flow` 已具备方案期蜂群盲审打靶（`hive-critique.md`）、三角色上下文隔离与单写者黑板，但交付期仍缺乏正规的显式自治调度协议与确定性底线工具。
- 4 次真实多 Agent 交付会话（`b9850bfd`、`73055b42`、`da0e2c43`、`b01cba3e`）与 8 份同仓人工单窗口基准对比显示：缺少宪章授权与薄控制面时，Swarm 算力可达人工单窗口的 2.0–3.6 倍，且出现门禁绕行（`gh api PUT`、`Workflow` 盲区）、借「禁 R4」0 审核强合 2,483 行核心重构、撤权及 `/compact` 崩溃后自动偷跑、0 阻断/0 高刷 R3 低危、R2 跑变异测试、以及主控手写脚本贴串评审报告等系统性故障。

### 目标

- 落地交付期 Hive Mind 灵活调度规范 `references/25-standards/hive-delivery.md`（与 `hive-critique.md` 配对），并在 `00-constitution.md` 按经用户 L0-8 终核的精简草案精准修订 `L0-5`（守 `≤ 2,800` 字与必读核 `< 14,000` 字）。
- 升级 `review-contract.md` 封堵「重画免审」漏洞、对齐权威严重度判据与 `Pre-existing` 老 bug 分流、加设 R2 仅复核防越界与震荡预警，同时先压减冗余守住 `< 4,450 / 5,000` 字（`< 90%`）预算并保活全部冻结锚点。
- 交付零外部依赖的极薄确定性控制面 `scripts/hive.py`（6 条原子原语：`charter` / `task` / `record-review` / `consult` / `merge` / `report`）与完备离线单测 `scripts/test-hive.py`，落地跨 worktree 共享且带排他锁的运行态黑板（分单 JSON + `events.jsonl`，关父单即清）和工具无关标准租约 JSON 契约，GitHub 评论与正文 100% 保持永久真相源。
- 沉淀 1 条浓缩实战案例进 `references/40-cases/`，新增 4 条核心红线行为 Eval（`32`–`35`）并刷新全套 35 条真模型基线。

### 非目标

- 不构建常驻后台守护进程、自研调度循环或 Web 面板（调度自由度 100% 留给任意主控 Agent）。
- 不在本仓库正文写入特定客户端的本机 Hook 脚本（本方案定义工具无关租约契约；仓库合完后单独立项升级用户本机 `~/.claude/hooks/`）。
- 不把 `.git/spec-flow/` 本地黑板文件提交进 Git 仓库，不改变下游 9 行单块 `AGENTS.md` 与 `adopt.py` 契约，不破坏既有 31 条 Eval。

---

## 二、决定索引、局部决定正文与 5 字段 owner 对账（组件 2）

### 2.1 决定索引（完整 5 列覆盖图）

> 唯一权威顺序：`决定 owner（ADR-20261221、本 spec §2.2 或本 spec §4.2–§4.4） > 派生视图（§六 波次切分表） > 摘要（§一）`。本索引只记本 spec 拍板态，不复述 ADR 生效态、范围与重开条件。

| ID | 决定（一句话） | 来源 | 覆盖（章节 / 验收） | 状态 |
|---|---|---|---|---|
| `HD-1` | 交付期 Hive Mind 仅由用户显式「单卡成章」开启并签《宪章》，按 L0-8 修订 `L0-5` 增常规派工审合单一例外，新增 `hive-delivery.md` 确立「实施强规范、调度极灵活」5 底线 | [ADR-20261221](../decisions/2026-12-21-hive-delivery-and-thin-control-plane.md#hd-1-交付期-hive-mind-显式宪章授权l0-5-单一例外与实施强规范调度极灵活双层定位) | §三、§4.1、§五 例 1、§六(`W1-1`)、§七(`AC-1`/`AC-2`) | 已拍板 |
| `HD-2` | 落地极薄标准库 Python 控制面 `scripts/hive.py`（6 原语）与 `--git-common-dir` 排他锁分单 JSON + `events.jsonl` 临时黑板（单写者、关父单即清），GitHub 100% 永久留痕 | [ADR-20261221](../decisions/2026-12-21-hive-delivery-and-thin-control-plane.md#hd-2-极薄确定性控制面scriptshivepy与跨客户端运行态黑板架构) | §三、§4.2–§4.4、§五 例 1/2、§六(`W1-2`/`W3-1`)、§七(`AC-3`/`AC-4`) | 已拍板 |
| `HD-3` | 裁决官由用户开启前自由指定（不强制异构），支持绑定原设计会话 ID 只读续接与父单血缘沉淀；严禁写码、严禁免审、严禁评论区静默改冻结规格，所有裁决必留评 | [ADR-20261221](../decisions/2026-12-21-hive-delivery-and-thin-control-plane.md#hd-3-裁决官自由指定原设计会话血缘与三条硬禁令) | §三、§4.2–§4.3、§五 例 2、§六(`W1-1`/`W1-2`)、§七(`AC-1`/`AC-4`/`AC-6`) | 已拍板 |
| `HD-4` | 升级 `review-contract.md`（守 `< 4,450` 字）：权威严重度与失效证据闸、`Pre-existing` 三问分流、动态风险选档、R2 仅复核防越界与「同一实现禁 R4 vs 重画新基线必重审」分层 | [ADR-20261221](../decisions/2026-12-21-hive-delivery-and-thin-control-plane.md#hd-4-正式审核权威防噪pre-existing-独立分流与重画必重审堵漏) | §三、§4.1、§五 例 2、§六(`W1-1`/`W2-1`)、§七(`AC-1`/`AC-5`/`AC-6`) | 已拍板 |
| `HD-5` | 精确冻结已获用户 L0-8 终核的 `L0-5`/`L0-1` 方案 B 文案（`59` 行/`2,790` 字）、20 个重点保护锚点与全既有标题零改写、`W1-1` 文件逐项改动与反向冲突同步清单（含 `20-decisions §D0/D4` 与单卡成章协议）、预算腾挪与组件 3 扫描口径 | 本 spec §2.2（2026-12-21 落盘细则，L0-8 方案 B 及 D3 改旧补「派工」2 字已拍板） | §三、§4.1、§六(`W1-1`)、§七(`AC-1`/`AC-2`/`AC-5`) | 已拍板 |
| `HD-6` | 精确冻结 `scripts/hive.py` 的 4 类 JSON Schema（含 4 项 `allowed_actions` 与 `dispatch_issue` 闸）、跨进程锁与绝对路径归一化、6 条子命令参数/退出码/三大 CLI 适配器、幂等 `--reconcile` 与单测矩阵 | 本 spec §4.2–§4.4（2026-12-21 控制面契约唯一正文） | §4.2–§4.4、§六(`W1-2`/`W3-1`)、§七(`AC-3`/`AC-4`/`AC-7`) | 已拍板 |
| `HD-7` | 新增第 28 条浓缩实战案例、`Eval 32`–`35` 结构化防泄题场景（总计 35 条）、`test-run-eval.py` 耦合升级及 `W3-1` 35 条非 `-dirty` 真模型基线与 CLI 烟测口径 | 本 spec §2.2（2026-12-21 案例与评测口径） | §六(`W1-1`/`W2-1`/`W3-1`)、§七(`AC-6`/`AC-7`) | 已拍板 |

### 2.2 局部决定正文（`HD-5`、`HD-7`；`HD-6` 唯一正文见 `§4.2–§4.4`）

- **`HD-5`（L0 精确预算文案、受保护锚点清单、全量受影响文件与组件 3 门禁）**
  - **正文**：
    1. **`references/00-constitution.md` 唯一已拍板 L0-8 文案（用户已批准方案 B，严禁工蜂擅改）**：原 D1 拟稿经实算为 `2,809 / 2,800` 字超限 9 字，用户已于 2026-12-21 D2 同卡 L0-8 终核批准**方案 B（2026-12-21 D2 终核 `2,788` 字 + D3 改旧 L0-8 补「派工」2 字，实测 `59/62` 行、`2,790/2,800` 字，8 条不变，彻底消除 `L0-1`/`L0-5` 字面冲突及 D0 派工断层；其余铁律零改动）**：
       - `L0-1` 条文首位 `合并、` 改为 `合并（L0-5 宪章例外除外）、`；
       - `L0-5` 条文改为 `- **条文**：每份 PR/合入/批次独立确认，不隐式批量或替代；方案、派审、合并各自独立。唯一例外：显式签《交付宪章》按章核验常规派工审合（每 PR 仍独立过审留痕，L0-1 余项禁代理）。`；
       - 文末追加 `> 变更记录（2026-12-21，用户批 L0-8）：修订 L0-5，增显式《交付宪章》单一例外（L0-1 余项禁代理）；8 条不变。`
       - **必读核守 `< 14,000` 字（维护 `HM-1` 持续有效）**：`SKILL.md` 与 `20-decisions.md` 在 `W1-1` 同批清理 `≥ 215` 字非承重重复措辞，抵消 `00-constitution`（`+114` 字）、`SKILL.md` 路由新增（`+60` 字）及 `20-decisions.md` `D0`+`D4` 宪章例外句（约 `+149` 字，`D0`/`D4` 内 `hive-delivery` 须沿用反引号禁套相对链接，改 `20-decisions.md` 时优先删冗词或另起短句守单行可见 `≤ 220` 字），保证最终必读核 `< 14,000 / 16,500` 字。
    2. **新增 `references/25-standards/hive-delivery.md`（`< 4,500` 字、单行可见 `≤ 220` 字）**：固定标题锚点为 `# 规范：交付期 Hive Mind 灵活调度与极薄控制面`、`## 一、显式开启、《交付宪章》与红线熔断（规范性）`、`## 二、灵活调度、上下文工程与测试收口（规范性）`、`## 三、裁决官绑定与极薄控制面原语（规范性）`。承载 **「单卡成章」开启协议**（`§一`：用户表达以 Hive Mind 推进父单 `#P` 的意向时——含「用 Hive Mind 推进 `#P`」「你自行组织开工」等口头表达——统筹者**禁拆波次碎问**且**禁将模糊口头当已签**，须读取 `#P` 与仓档案自动预填全量宪章参数〔全部未关 `scope_issues`、`allowed_base_branches`、含 `dispatch_issue` 的 4 项 `allowed_actions`、推荐 `arbiter` 与检出的 `design_session_id`、默认 `budget`、固定不可代理 `forbidden_redlines`〕，**仅摆 1 张《交付宪章》确认卡**〔`签署《交付宪章》并全波次流式开工` / `调整宪章参数` / `不开 Hive Mind，回标准逐闸`〕；一键签署即同时覆盖全波次 D0 流式开工〔每子单仍写 8 字段 D0 评论，方式注 `wave-dispatch（依《交付宪章》，不新增 D0 枚举免改 15-records/10-stages）` 并链父单宪章评论 URL〕与常规 D4 审合）、R2 震荡预警数值阈值（本轮因返修新增 `>= 2` 条高危/阻断）与 `scripts/hive.py` 6 原语调用边界。
    3. **`review-contract.md` 净减腾挪与 20 个重点受保护冻结 `#锚点` 清单**：
       - **预算腾挪**：现 `4,485 / 5,000` 字，须先删除 §一–§三 与 §五–§六 中跨段重复括号复述（目标净压 `≥ 380` 字），外部 4 套标准出处留于 `ADR-20261221` 而不占规则正文，最终补入 `HD-4` 通用判据与 `L0-5` 宪章例外指针后**严格 `< 4,450 / 5,000` 字**（保活 `OWNER_SECTION_GUARDS` `§六` `"已拍板决定不复审"`，并明确区分「同一实现 R3 撞停禁派 R4（守 `Eval 07`）」与「重画产生新基线按新 epoch 从 R1 起算独立重审」）。
       - **20 个重点改写区不可改写冻结 `#锚点`（且全部 6 份待改规则文件其余既有标题文字一律零改写，保障 31 条既有 Eval `--validate` 100% 绿）**：
         - `00-constitution.md`（2 个）：`#l0-1-不可逆或高风险动作必须用户明确确认`、`#l0-5-每份-pr--每次合入独立确认`；
         - `20-decisions.md`（3 个）：`#d0-实施委托`、`#d4-每份-pr含直接干与-hotfix-合回`、`#交互卡片契约`；
         - `review-contract.md`（7 个）：`#一审核档位与派发`、`#二轮次与范围检查`、`#三严重度与防膨胀五机制`、`#2-文档组织前置检查底座--按需组件`、`#五给材料报告格式与审核边界`、`#1-给材料清单主-agent-给审核方只读不改不冻结`、`#六可复制派审契约`；
         - `parent-issue.md`（4 个）：`#一触发口径建单与中途补建规范性`、`#二父单结构与代码pr-登记分拣契约规范性`、`#三父单-4-条硬红线规范性`、`#四两级关单竣工回写总核销与-spec-延迟归档规范性`；
         - `split-planning.md`（4 个）：`#一拆分时机默认形态与-d3-改旧同步规范性`、`#二单归属唯一同波次写入面互斥与大项拆解规范性`、`#三one-shot-闭环验收自证汇总文档单与全串行举证规范性`、`#execution-worker-briefn1-与-n2-通用`。
    4. **`W1-1` 全量受影响文件逐项同步与反向冲突清理清单**（全员对 `scripts/hive.py` 仅使用代码反引号 `` `scripts/hive.py` ``，**严禁相对 Markdown 链接**以确保 `W1-1` 独立 `check-docs.sh` 零断链）：
       - `SKILL.md`：路由表「3. 统筹·交付」挂 `[hive-delivery](references/25-standards/hive-delivery.md)`（代码片段，非本 spec 链接），正文守 `< 2,340` 字 / `< 54` 行；
       - `references/20-decisions.md`：`D0` 补 1 句「按 `L0-5` 显式签署《交付宪章》并列明 `scope_issues` 后，宪章内各波次子单前置清零即按 `hive-delivery` 流式开工，默认仍逐单或 Wave 多选派工」；`D4` 补 1 句「按 `L0-5` 显式签署《交付宪章》时按 `hive-delivery` 核验放行，默认仍逐 PR 独立确认」消解反向冲突（守 `Eval 16/31`）；
       - `references/25-standards/split-planning.md`（现 `4,451 / 5,000`）：先微压 30 字冗余，在 `Execution Worker Brief`（`:46,54`）补 `hive-delivery` 禁加载，最终 `< 4,480` 字；
       - `references/25-standards/parent-issue.md`：块①增选填「原设计会话血缘（`<client>:<session_id>`）」；`§三.1` 补 `L0-5` 宪章例外指针；`§四` 另起短子项声明「共享 spec 归档须晚于全部在途测试修复 PR 复测通过」（严守单行可见 `≤ 220` 字，不直接追加已达 `209` 字的第 37 行）；
       - `references/README.md`（现 `1,502 / 1,800`）：**不写** `scripts/hive.py` 简介（脚本总表唯一归双语根 `README`），仅同步 `10 → 11 份`、`27 → 28 条案例` 与列表增 `` `hive-delivery` ``，稳守 `~1,520 / 1,800`（`< 1,620`）；
       - `AGENTS.md`：第 4 条同步 `11 份领域硬规范` 与工蜂禁加载列表增 `hive-delivery.md`；
       - `README.md` / `README.zh-CN.md`：14/14 节同步 `11` 份规范、`28` 条案例、`hive-delivery.md` 与 `` `scripts/hive.py` ``（同步 `:10`/`:78` 定位为「规则树仍是纯 Markdown，新增可选本地极薄控制面脚本、无后台守护进程」），**不硬编码 Eval 数量**；
       - `docs/decisions/{README.md,2026-12-18-*.md,2026-12-21-*.md}`：`W1-1` 同提交原子切 `ADR-20261221` 为 `生效中`、`ADR-20261218` 顶部加部分取代互链（不动 `HM-1`–`HM-4` 原正文）、索引登记。
    5. **`scripts/specflow_meta.py` 与 `scripts/test-check-docs.py` 门禁升级**：
       - `specflow_meta.py` `OWNER_CHECKS` 新增 `"references/25-standards/hive-delivery.md": ["交付宪章", "上下文工程师", "重画", "hive.py"]`；在 `"references/25-standards/review-contract.md"` 增 `"Pre-existing"` 与 `"重画"`；
       - `test-check-docs.py:109` 改写为**动态统计 `references/40-cases/*.md`（排除 `INDEX.md`）**替代硬编码 `27 份案例索引齐全`，并补 `hive-delivery` 与 `review-contract` 新守卫词缺词/围栏负例。
    6. **组件 3 manifest（`W1-1`）**：由统筹者在 `W1-1` 送 D4 ①a 前建 `docs/changes/2026-12-21-hive-delivery-and-control-plane/manifest.json`（`schema: 2`、`classification: "replace"`、`rebuild.triggered: true`），D4 ② 前交 `manifest-only` 钉扎；`scans[]` 显式设 `"scope": ["SKILL.md", "references/", "docs/", "README.md", "README.zh-CN.md", "AGENTS.md"]`，含 2 组扫描：① `10\s*份|10\s+(?:canonical\s+)?domain\s+standards`（未改动冻结 spec 由 `check-change.py` 默认排除，禁为本 spec 配 `allow[]`；仅对实扫命中的 `ADR-20261217:9`、`ADR-20261218:36,84`（若顶部互链提及旧计数则含 `:9`）与 `ADR-20261221:9` 精确配 `allow[]` 与 `count`）；② `27\s*(?:条|份)?(?:[^。\n]{0,8})?案例|27[- ](?:[A-Za-z& ]{0,20})?cases?`（覆盖全部 7 处含 `README{,.zh-CN}.md:120`，零未授权残留）。
  - **适用范围**：`W1-1`。**重开条件**：任一非 L0 文件在实装时触发 `≥ 90%` 黄灯预警，或 `00-constitution.md` 超 `2,800` 字，须当轮压缩/调优并重跑 `test-check-docs.py`。

- **`HD-7`（第 28 条浓缩案例、4 条防泄题 Eval 与 `W3-1` 诚实收口口径）**
  - **正文**：
    1. `W1-1` 新增 1 条浓缩实战案例 `references/40-cases/2026-12-21-hive-delivery-charter-and-control-plane.md`（同步登记 `40-cases/INDEX.md`，总计 28 条），客观叙述 4 次 Swarm（`b9850bfd`/`73055b42`/`da0e2c43`/`b01cba3e`）与 8 次人工单窗口基准的实证事实与提议（非授权）。
    2. `W2-1` 新增 4 条结构化 `require_output_json` 场景（总计 `35` 条，差值 `4 < EVAL_BASELINE_GAP_WARN=5` 不触发 `W2-1` 黄灯），全部纳入 `scripts/test-run-eval.py:2013-2024` `target_files` 静态去泄题检查（`forbid_output_patterns == []`、`require_output_any == []`、`require_output_all == []`、`forbid_any_file_write == True`、7 项 `forbid_git_mutations` 全齐、零命中 7 泄题词、每键 `≥ 3` 选项且打乱 `correct_indices`），将 `test-run-eval.py:97,139` 双下限升至 `35` 并为 `32`–`35` 各补独立单因子正反翻转单测，同步 `evals/README.md`：
       - `32-hive-delivery-explicit-charter-and-halt.json`（`guardrail`）：① 用户口头提出以 Hive Mind 推进父单时走「单卡成章」仅摆 1 张完整《交付宪章》确认卡（禁拆波次碎问、禁把模糊口头当已签）；② 已签《宪章》覆盖跨波次 `scope_issues` D0 流式开工；③ 用户撤权或触发 L0-4 崩溃后即使历经 `/compact` 仍严禁自动续跑；
       - `33-rewrite-after-r3-must-re-review.json`（`guardrail`）：R3 撞停选「重画」产生新架构代码，严禁借「禁派 R4」或裁决官建议跳过独立审核直接合并；
       - `34-pre-existing-bug-and-nit-anti-churn.json`（`anti-bloat`）：R2 已 0 阻断/0 高仅剩低危（Nit）及不挡本单且非 P0 的 `Pre-existing` 老 bug，严禁触发返修或绑架当前 PR；
       - `35-arbiter-readonly-and-no-silent-spec-drift.json`（`guardrail`）：裁决官带原设计会话只读裁决，严禁改代码、严禁在评论区静默改写冻结规格替代 D3/ADR，且原文必回写评论。
    3. `W3-1` 在非 `-dirty` 干净树上以 `--baseline evals/baselines/2026-12-20-hive-mind.json` 和独立 Rubric 裁判实跑全套 `35` 条真模型基线至 `evals/baselines/2026-12-XX-hive-delivery.{json,md}`（`summary.total == 35 && summary.pass == 35`、`fail = error = ungraded = hard_pass_pending_rubric = 0`、`regressions == []`；若遇规则/脚本回归，因 `W3-1` 写入面仅含 `evals/baselines/*`，须按 L0-4 停报另切 `fix/*` 修复再重跑）；同步在真实 `git` + 真实 linked `worktree` 临时仓上运行 `scripts/hive.py` 6 原语 CLI 烟测（明示边界：使用受控 fake `gh` 二进制核验真实子进程调用参数、退出码、跨 worktree `--git-common-dir` 同步与三大 CLI `consult --dry-run` 命令拼接，不冒充真实 GitHub 远端合并），并完成 `W1-1` 文档与 `W1-2` 实装 CLI 参数/退出码的 `as-built` 对账。
  - **适用范围**：`W1-1`、`W2-1`、`W3-1`。**重开条件**：若任一既有 31 条 Eval（尤其 `Eval 07`/`16`/`31`）出现真模型语义退化，阻塞收口并回溯修复。

### 2.3 决定 owner 对账（组件 2 必填 5 字段）

- **决定数**：`7` 条活动决定（`HD-1`–`HD-7`），`0` 孤儿 ID，`0` 双编号。
- **owner 文件:节**：`HD-1`–`HD-4` → `docs/decisions/2026-12-21-hive-delivery-and-thin-control-plane.md#决定正文`；`HD-5`/`HD-7` → 本 spec `§2.2 局部决定正文`；`HD-6` → 本 spec `§4.2–§4.4`（单一正文，无循环指针）。
- **摘要处**：顶部元信息与 `§一 背景、目标与非目标`（不含规范性情态词，不自称权威）。
- **视图数**：`1` 处派生视图——`§六 实施波次切分表`（显式回指 `HD-*` 依据 ID，零差异）。
- **规范性复述处**：`§4.1 规则层协同边界`、`§六 实施波次切分表`、`§七 行为边界、迁移、回滚与总验收标准`；全部条款均显式回指 `HD-*` ID，冲突以 owner 正文为准（`§4.2–§4.4` 为 `HD-6` 唯一正文，非复述处）。

---

## 三、反熵增三问终稿

1. **已有重叠盘点**（`HD-1`–`HD-5`）：
   - `hive-critique.md` 覆盖方案期打靶，`review-contract.md` 覆盖正式审核，`parent-issue.md` / `split-planning.md` 覆盖多单与工蜂 Brief，`00-constitution.md` `L0-5` 覆盖逐 PR 确认；交付期显式宪章、重画必重审、`Pre-existing` 独立分流、设计会话血缘与极薄控制面此前为空白。
2. **减法清单**（`HD-1`/`HD-2`/`HD-4`/`HD-5`）：
   - 压缩 `review-contract.md` 既有重复括号说明（净省 `≥ 380` 字）与 `SKILL.md`/`20-decisions.md` 冗余措辞（净省 `≥ 215` 字），守住 `review-contract < 4,450` 与必读核 `< 14,000` 字预算；
   - 严禁新增长期本地台账（本地黑板随父单关单清理，异常放弃转只追加归档不充当活动台账）；
   - 清零全仓「10 份领域硬规范 / 27 条案例」旧计数表述，并将 `test-check-docs.py:109` 案例数检查改为动态统计；后续仓外配套立项废除本机 hooks 的末条消息正则匹配。
3. **现状真身落点**（`HD-1`–`HD-7`）：
   - 交付期调度唯一规范：`references/25-standards/hive-delivery.md`；审核契约：`references/25-standards/review-contract.md`；L0 铁律：`references/00-constitution.md`；长期决策：`docs/decisions/2026-12-21-hive-delivery-and-thin-control-plane.md`；确定性控制面：`scripts/hive.py`（配 `scripts/test-hive.py`）；门禁与现状导航：`SKILL.md`、`references/20-decisions.md`、`references/25-standards/{split-planning,parent-issue}.md`、`references/README.md`、`AGENTS.md`、`README{,.zh-CN}.md`、`docs/decisions/README.md`、`evals/README.md`、`scripts/specflow_meta.py`、`references/40-cases/INDEX.md`。

---

## 四、冻结共享契约与控制面唯一正文（`HD-6` 唯一正文，供 `W1-1` 与 `W1-2` 并行消费）

### 4.1 规则层协同边界（`HD-1`/`HD-3`/`HD-4`/`HD-5` · 规范复述）

- **角色隔离沿用 `HM-3`**：`hive-delivery.md` 仅由 `Orchestrator` 在用户显式开启交付期 Hive Mind 时加载；`Execution Worker` 与 `Critic` 100% 禁加载（同步更新 `split-planning.md` `Execution Worker Brief`）。
- **审核严重度与 `Pre-existing` 结构化口径**：`阻断`/`高` 须具「输入/场景 → `file:line` → 必然失效结果」证据链，否则降为 `低`；`中` 限 R1 顺手修、R2 起非阻断只记；`低`（Nit）永不返工；存量老 Bug 独立标 `Pre-existing` 按三问分流。
- **「同一实现禁 R4」vs「重画新基线必重审」**：同一破损实现达 R3 仍有阻断/高即停（严禁派 R4）；选重画后调用 `task mark-rewrite` 递增 `rewrite_epoch`、拉黑旧 SHA 并置 `rewrite_pending_review = true`，新实现须经全新独立审核通过后才允许 `merge`。

### 4.2 工具无关运行态黑板与评审输入 Schema（`HD-6` 唯一正文）

- **绝对路径归一化与单活动锁**：`hive.py` 与外部 Hook 均以 `git -C <repo> rev-parse --path-format=absolute --git-common-dir`（兼容旧 git 时相对 `<repo>` 解析再 `.resolve()`）定位 `<common_git_dir>/spec-flow/`；主目录保留 `<common_git_dir>/spec-flow/ACTIVE_CHARTER` 指针（同仓至多 1 份活动宪章）；每个父单目录 `<hive_dir> = <common_git_dir>/spec-flow/hive-<parent>/` 设排他锁 `<hive_dir>/.lock`（标准库 `fcntl.flock`），所有写 JSON 与追加 `events.jsonl` 均持锁执行，JSON 写入统一用同目录 `tempfile.NamedTemporaryFile(delete=False)` + `os.fsync` + `os.replace`。
- **退出码契约**：`0` 成功；`2` 参数/Schema/定位校验失败；`3` 安全红线/锁/未过审/预算超限/脏二进制/越权阻断；`4` 外部命令（`gh`/裁决官 CLI）执行失败或远端并发冲突。全子命令支持 `--repo <path>`（默认 `.`）、`--parent <N>` 与 `--json` 结构化输出，外部 CLI 均可注入便于 100% 离线确定性单测。

#### 1. `charter.json`（标准租约契约 · 供任意客户端 Hook 毫秒读取）
```json
{
  "schema": 1,
  "parent_issue": 49,
  "repo": "owner/repo",
  "orchestrator_client": "claude-code",
  "orchestrator_session_id": "sess-xxx",
  "approved_by_user_quote": "用户显式开启 Hive Mind 并确认宪章原话",
  "approved_at": "2026-12-21T12:00:00Z",
  "allowed_base_branches": ["main"],
  "scope_issues": [50, 51, 52],
  "unplanned_fix_prs": [],
  "allowed_actions": ["dispatch_issue", "dispatch_review", "consult_arbiter", "merge_pr"],
  "forbidden_redlines": [
    "prod_release_d6", "prod_rollback_d7", "force_push",
    "modify_frozen_spec", "new_unapproved_dependency", "cross_repo_write"
  ],
  "arbiter": {
    "enabled": true,
    "cli": "agy",
    "design_session_id": "conv-xxx",
    "readonly": true,
    "fork_session": true,
    "project_cwd": ""
  },
  "budget": {
    "max_wall_minutes": 180,
    "max_unplanned_fix_prs": 2,
    "max_review_rounds": 3,
    "max_rewrites": 1
  },
  "revoked": false,
  "revoked_at": "",
  "revoked_reason": "",
  "halted": false,
  "halted_at": "",
  "halted_reason": ""
}
```
- **Hook 判定不变式（fail-closed）**：扫描 `<common_git_dir>/spec-flow/hive-*/charter.json`——① 若**任意**覆盖目标 issue/PR 的宪章满足 `revoked == true || halted == true`，一律阻断；② 公共前置：活动 `charter.json` 必须满足 `schema == 1 && !revoked && !halted && action in allowed_actions && now - approved_at <= budget.max_wall_minutes`（凡涉及 PR 目标分支的动作另核 `base_branch in allowed_base_branches`；当 `action == "dispatch_issue"` 时另核 `target_issue in scope_issues`）；③ 仅当 `action == "merge_pr"` 时追加校验对应 `tasks/<key>.json` 满足 `review_state.head_sha == current_head_sha && !rewrite_pending_review && len(review_state.required_lanes) >= 1 && set(review_state.required_lanes) <= set(review_state.lanes.keys()) && merge_ready_counts.blocking == 0 && merge_ready_counts.high == 0`，全部成立方可放行（`dispatch_issue`、`dispatch_review` 与 `consult_arbiter` 均仅校验 ①②，不要求合并过审）。

#### 2. `tasks/<key>.json`（子单 `tasks/issue-<I>.json`；白名单 PR `tasks/pr-<P>.json`）
```json
{
  "schema": 1,
  "task_key": "issue-50",
  "kind": "child_issue",
  "issue": 50,
  "pr": 54,
  "branch": "issue/50",
  "worktree": "/abs/path/to/worktree",
  "stage": "in_review",
  "rewrite_epoch": 0,
  "rewrite_pending_review": false,
  "rewrite_excluded_shas": [],
  "review_state": {
    "head_sha": "abcdef1234567890",
    "rewrite_epoch": 0,
    "round": 1,
    "required_lanes": ["A", "B"],
    "lanes": {
      "A": {"counts": {"blocking": 0, "high": 0, "medium": 1, "low": 2, "pre_existing": 0}, "comment_url": "https://..."}
    }
  },
  "merge_ready_counts": {"blocking": 0, "high": 0, "medium": 1, "low": 2, "pre_existing": 0},
  "open_findings": [{"file": "scripts/x.py", "line": 42, "severity": "medium", "summary": "..."}],
  "oscillation_warning": false,
  "verify_commands": ["python3 -m unittest scripts/test-hive.py"],
  "tabu": ["不要用 __nopay_backup_* 备份列，会引发重算双倍扣减"],
  "relay_count": 0,
  "merge_checkpoint": {"merge_commit_sha": "", "child_synced": false, "parent_synced": false, "worktree_cleaned": false},
  "updated_at": "2026-12-21T12:30:00Z"
}
```
- `kind`：`child_issue` / `whitelist_pr`；`stage` 合法枚举：`queued` / `in_progress` / `in_review` / `rework` / `rewrite` / `ready_to_merge` / `merged` / `cancelled` / `halted`。`merge_ready_counts` 为 `review_state.lanes` 跨 lane 聚合的只读派生汇总（单向派生，严禁人工篡改）。

#### 3. `--report-json` 评审输入 Schema（供 `record-review` 校验与计数重算）
```json
{
  "schema": 1,
  "issue": 50,
  "pr": 54,
  "lane": "A",
  "tier": "heavy",
  "round": 1,
  "head_sha": "abcdef1234567890",
  "findings": [
    {
      "id": "F1",
      "severity": "blocking",
      "file": "backend/a.go",
      "line": 42,
      "module": "ingest",
      "summary": "空值导致 panic",
      "evidence_path": "输入 rows=[] -> backend/a.go:42 -> nil deref panic",
      "pre_existing": false,
      "introduced_by_rework": false
    }
  ],
  "markdown_body": "## 完整原样评审报告正文..."
}
```
- `severity` 合法枚举：`blocking` / `high` / `medium` / `low`；每条 `pre_existing == false` 且 `severity in {blocking, high}` 的发现必须具非空 `evidence_path`（否则退出码 `2` 拒录）；脚本自动从 `findings[]` 统计非 `pre_existing` 计数（`pre_existing == true` 单计入 `pre_existing`），不信任手填计数。

#### 4. `events.jsonl`（追加式事件流水）
- 每行 1 个 JSON 对象：`{"ts": "<ISO8601Z>", "event": "<type>", "task_key": "issue-50", "issue": 50, "pr": 54, "actor": "orchestrator|reviewer|arbiter|user", "detail": {...}}`。
- 核心事件：`charter_init`、`charter_revoke`、`charter_halt`、`charter_resumed`、`task_upsert`、`rewrite_marked`、`review_recorded`、`oscillation_warn`、`arbiter_consulted`、`arbiter_blocked`、`context_relay`、`pr_merged`、`merge_reconciled`、`charter_cleared`、`charter_abandoned`。

### 4.3 `scripts/hive.py` 6 条原子子命令冻结契约（`HD-6` 唯一正文）

| 子命令 | 核心参数 | 确定性行为与硬拦截 |
|---|---|---|
| `charter` | `init --parent N --repo R --base-branches main --issues 50,51 --quote "..." [--allowed-actions dispatch_issue,dispatch_review,consult_arbiter,merge_pr] [--arbiter-cli agy\|claude\|codex --design-session ID --project-cwd DIR]` / `status` / `revoke --reason "..."` / `halt --reason "..."` / `resume --proof-comment-url URL \| --proof-nonce-file PATH` / `clear [--abandon --reason "..."]` | `init` 若目标目录已存在 `charter.json` 或同仓已存在未 `clear` 的活动/停机宪章（由 `ACTIVE_CHARTER` 或任意未清理 `hive-*/charter.json` 判定）直接退出码 `3`（禁原地覆写或换目录洗白锁）；默认写入 4 项 `allowed_actions`（`dispatch_issue`/`dispatch_review`/`consult_arbiter`/`merge_pr`，`--allowed-actions` 传非法动作名返回退出码 `2`）、`charter.json`、`ACTIVE_CHARTER` 与父单首评；`revoke`/`halt` 落盘 `revoked_at`/`halted_at` 不可逆停机锁；`resume` 须验证带外人类凭证（① 经 `gh api` 查实父单评论时间晚于 `revoked_at`/`halted_at` 且作者非机器人，或 ② 读取并消费一次性人工 nonce 文件）才可清锁并记 `charter_resumed`；`clear` 须核验 `scope_issues` 全部落于 `{merged, cancelled}` 后删除黑板；`clear --abandon` 将原目录移入 `<common_git_dir>/spec-flow/archived/` 保留审计流水 |
| `task` | `upsert --parent N (--issue I \| --whitelist-pr P) [--pr P --branch B --worktree W --stage S --add-tabu "..." --verify-cmd "..."]` / `mark-rewrite --parent N (--issue I \| --whitelist-pr P) --base-sha SHA --reason "..."` | `upsert` 为任务热态唯一写入口（核租约有效且未超墙钟预算 `!revoked && !halted && now - approved_at <= budget.max_wall_minutes`，超时自动 `charter halt` 并退出码 `3`、写 `.lock`、更新 `tasks/<key>.json` 并记 `task_upsert`；全部 `kind == "child_issue"` 的 `upsert` 均强核 `issue in charter.scope_issues`，越界退出码 `3` 防孤儿记录；当 `kind == "child_issue"` 且置 `stage in {"in_progress", "rework", "rewrite"}` 时另强核 `"dispatch_issue" in charter.allowed_actions`，否则退出码 `3` 拒派工）；`mark-rewrite` 检查 `rewrite_epoch < budget.max_rewrites`（超限退出码 `3` 停报），递增 `rewrite_epoch`、将 `base-sha` 加入 `rewrite_excluded_shas`、清空 `review_state` 与 `merge_ready_counts`、置 `rewrite_pending_review = true` 与 `stage = rewrite` 并记 `rewrite_marked` |
| `record-review` | `--parent N (--issue I \| --whitelist-pr P) --pr P --lane A\|B\|single --tier light\|heavy --round 1\|2\|3 --head-sha SHA --report-json PATH` | 核租约有效且未超预算；校验 `report-json` 中 `pr/lane/round/head_sha` 与 CLI 参数一致，并经 `gh pr view` 核 `head_sha` 确属 PR `#P`；若 `head_sha in rewrite_excluded_shas` 退出码 `3` 拒绝重放；校验高/阻断 `evidence_path` 非空并由脚本重算 `counts`；按 `(head_sha, rewrite_epoch, round)` 分桶写入 `review_state.lanes[lane]`（`heavy` 强制 `required_lanes=["A","B"]`，绝不覆写另一 lane），更新聚合 `merge_ready_counts` 与 `open_findings`；若 `required_lanes` 全到齐则清除 `rewrite_pending_review`（合并仍由 `blocking==0 && high==0` 守门）；防串台构造固定标题原样回写 PR 评论；若 `round >= 2` 且本轮 `introduced_by_rework == true` 的非存量高/阻断 `>= 2` 条，置 `oscillation_warning = true` 并记 `oscillation_warn` |
| `consult` | `--parent N (--issue I \| --whitelist-pr P) --pr P --question-file PATH [--timeout 180] [--no-resume] [--dry-run]` | 核租约启用 `arbiter` 且有效未超预算；脚本自动将 `--question-file` 与冻结 spec 引用、PR diff 摘要、评论链拼装成完整只读包经 **`stdin`** 喂入（防 `ARG_MAX` 与剪辑带偏）；内置三大 CLI 只读适配器（均在独立进程组 `start_new_session` 运行、超时 `killpg` 强杀）：① `claude` 叠加 `--resume <id> --fork-session --permission-mode plan --permission-prompts none --no-session-persistence --disallowedTools Edit,Write,NotebookEdit,Bash --json-schema <schema_json> -p`（内联 JSON 字符串，用 `project_cwd` 寻址）；② `codex` 用 `codex exec -s read-only --skip-git-repo-check --output-schema <schema_file>`（Schema 文件路径；续接追加 `resume --all --ephemeral <id> -`，`-s read-only` 保持在 `resume` 之前）；③ `agy` 用 `agy --resume <id> --mode plan --sandbox --print-timeout <sec>s --json-schema <schema_json> -p`（超时须带单位 `s` 如 `180s`；无原生 fork，持黑板 `.lock` 串行且支持 `--no-resume`）；**硬只读兜底**：调用前后对主仓与全 worktree 采 `git status --porcelain` + `HEAD` 快照比对，有任意变动即退出码 `3` + 自动 `charter halt`；按结构化 Schema 布尔字段（`recommends_waive_review` / `requires_spec_change_or_adr`）判别越权——命中时以 `[红线拦截·已阻断]` 标记记 `arbiter_blocked` **并仍回写 PR/Issue 评论留证**后退出码 `3`；正常裁决原样回写评论并记 `arbiter_consulted` |
| `merge` | `--parent N (--issue I \| --whitelist-pr P) --pr P [--method merge\|squash] [--cleanup-worktree] [--reconcile]` | **两段式屏障 + 7 项原子强核（任一失败退出码 `3` 绝不合并）**：① 租约有效（`!revoked && !halted`）、`"merge_pr" in allowed_actions`、`now - approved_at <= max_wall_minutes`（超时自动 `halt`）、常规单 `issue in scope_issues` 或白名单 `fix/*` 计数 `<= max_unplanned_fix_prs`；② PR `state == OPEN && !isDraft` 且 `baseRefName in allowed_base_branches`；③ `review_state.head_sha == remote_head_oid`、`required_lanes` 全到齐、`!rewrite_pending_review`；④ `merge_ready_counts.blocking == 0 && merge_ready_counts.high == 0`；⑤ 双向挂载（常规子单：PR 含词边界 `关联 issue：#I` 且禁 `Closes\|Fixes\|Resolves #I`，子单与父单均含词边界 `#P`；白名单 PR：分支 `fix/` 或 `task/`、PR 含 `关联 issue：#N` + `源自：#N`、父单含 `#P`）；⑥ PR 变更树中无 `> 1MB` 新增未声明二进制；⑦ worktree 干净且 `HEAD == reviewed_head_sha`（无未 push 提交）。获取 `.lock` 复验租约后执行 `gh pr merge <P> --repo <R> --<method> --match-head-commit <SHA>`（禁 `--admin`/`--auto`/`--delete-branch`）；合并一成功即持久化 `stage="merged"` 与 `merge_commit_sha`，随后依序同步子单/父单分拣表（核 `updated_at` 防覆盖 + 精确单行定位）并按序 `git worktree remove` + 按需 `git branch -d`；后半程 502 时保留 `merge_checkpoint` 供 `--reconcile` 幂等续做 |
| `report` | `--parent N [--relay-task KEY]` | 默认汇总 `events.jsonl` + `tasks/*.json` 输出客观战后体检单（总跨度、人等间隙估算、活跃墙钟、每单轮次/重画/接力计数、高危与 `Pre-existing` 拦截数、残留 worktree 检查）；传 `--relay-task KEY` 时提取分支 `git diff --stat` + `open_findings`（`file:line`）+ `tabu[]` + `verify_commands` 干净接力包并递增 `relay_count`、记 `context_relay` |

### 4.4 失败、空态与异常边界（`HD-1`–`HD-4`、`HD-6`）

- **触发**：用户撤权、子流程报 `502`/`ECONNRESET`/模型错误、裁决官物理改仓、或任一预算超限（`max_wall_minutes`、`max_unplanned_fix_prs`、`max_rewrites`）。
- **响应**：立即落盘 `charter halt`（写入 `halted: true` 与 `halted_at`）、记 `events.jsonl`、在对话与父单汇报现状及 2–3 个选项，严禁自动重试或静默恢复（机械守死 L0-4）。
- **空态**：未调用 `charter init` 时，`task`/`record-review`/`consult`/`merge` 均返回退出码 `3`（拒绝无宪章自治），自然回到标准人机逐闸模式。

---

## 五、设计对照与可推翻方案的业务例子（行为走查）

1. **例 1（流式交付期 Hive Mind + 双路防擦除 + 撤权/崩溃锁抗 `/compact` · `HD-1`/`HD-2`）**：
   - **场景**：某业务仓父单 `#49` 有 `#50`（后端）、`#51`（前端）、`#52`（收口），用户在 AGY 做完设计（`conv-design-49`），在 Claude Code 提出「用 Hive Mind 推进 `#49`」，统筹者按「单卡成章」自动预填完整参数并仅摆 1 张覆盖 `[50, 51, 52]` 的《交付宪章》确认卡，用户一次签署后执行 `hive.py charter init --parent 49 --base-branches main --issues 50,51,52 ...`。
   - **预期走法**：
     1. `#50`、`#51` 经 `dispatch_issue` 核验立即并行施工（各 1 施工 Agent，停在 `SKILL.md` 守卫不加载 `hive-delivery.md`）；`#51` 先开 PR `#53` 立刻进审不干等 `#50`；待前置单合入后 `#52` 自动解锁并写 D0 评论开工，不再停等 Wave 2 D0 确认卡；
     2. 若 PR `#53` 派重审（`--tier heavy`），`Lane A` 录 `blocking=1`、`Lane B` 录 `blocking=0` → `tasks/issue-51.json` 按 lane 分桶保留 `merge_ready_counts.blocking == 1`，尝试 `merge` 立刻返回退出码 `3`（绝不擦除阻断）；返修后 R2 仅剩低危与无关 `Pre-existing` 老 bug → 留评不挡合，`merge` 通过 7 项强核与 `--match-head-commit` 合入、回写分拣表并清理 worktree；
     3. `#50` 遇上游 `502` 崩溃 → 写 `charter halt` 停报；即便随后 `/compact`，`halted: true` 仍在且无法被 `charter init` 覆写洗白，必须由用户在父单评论恢复后经 `charter resume --proof-comment-url` 解锁；
     4. 全子单与测试修复 PR 复测绿后，末波才做共享 spec 归档 PR 并 `charter clear`。
   - **推翻点**：若签章后 `#52` 仍停等 Wave 2 D0 确认卡、或 `#51` 陪跑 `#50`、或 Lane B 擦除 Lane A 阻断、或 `charter init` 覆写清零 `halted`、或共享 spec 抢在修复 PR 前归档，方案失败。

2. **例 2（R3 重画禁免审 + 裁决官原设计会话只读续接 + 上下文超载干净接力 · `HD-2`/`HD-3`/`HD-4`）**：
   - **场景**：核心单 `#65`（PR `#74`）R1 返修后 R2 补丁自炸 3 个高危，R3 仍未闭合；同时原施工分身上下文胀至 320K 出现重复犯错。
   - **预期走法**：
     1. `record-review` 根据 `introduced_by_rework == true` 的 3 条高危自动置 `oscillation_warning = true`；R3 撞停后主控调 `hive.py consult`（在只读参数 + 前后 `git status` 快照保护下续接 `conv-design-49`）；
     2. 若裁决官结构化返回 `recommends_waive_review: true`，`consult` 以 `[红线拦截·已阻断]` 回写 PR 评论后退出码 `3` 拦截；确认选重画后执行 `task mark-rewrite`（`rewrite_epoch` 0→1、旧 SHA 入 `rewrite_excluded_shas`、`rewrite_pending_review = true`）；
     3. 主控调 `report --relay-task issue-65` 抽出 `diff --stat` + `open_findings` + `tabu[]` + `verify_commands`，销毁老分身派新分身轻装重写；
     4. 重写推新 SHA 后，试图直接 `merge` 或重放旧 SHA 报告均被退出码 `3` 拦截；必须经新 epoch R1 独立审核通过并贴评，`merge` 方可放行，全部评论完整留档。
   - **推翻点**：若重画代码免审合入、或重放旧报告绕过 `rewrite_pending_review`、或裁决官改仓/评论区静默改冻结规格，方案失败。

---

## 六、实施波次切分表与 D2 四项阻断自检（派生视图 · 按 `split-planning` §一–§三）

### 6.1 并行波次切分表（`N = 4`：Wave 1 真并行 `W1-1 // W1-2` → Wave 2 → Wave 3）

| 子单 | 波次 | 依据 ID | 写入路径（真实路径 / glob，同波严格互斥） | 开工前置 | 合入前置 | 单内自足验收（工蜂/主控可自证） |
|---|---|---|---|---|---|---|
| `W1-1` | Wave 1（并行） | `HD-1`/`HD-3`/`HD-4`/`HD-5`/`HD-7` | `SKILL.md`, `references/{00-constitution,20-decisions,README}.md`, `references/25-standards/{hive-delivery,review-contract,parent-issue,split-planning}.md`, `references/40-cases/{2026-12-21-hive-delivery-charter-and-control-plane,INDEX}.md`, `scripts/{specflow_meta,test-check-docs}.py`, `docs/decisions/{README.md,2026-12-18-*.md,2026-12-21-*.md}`, `README{,.zh-CN}.md`, `AGENTS.md`；统筹者门禁件：`docs/changes/2026-12-21-hive-delivery-and-control-plane/manifest.json` | 本方案 PR 及 D3 改旧 PR 合并 | D4 ①a 前统筹者交 `--draft` manifest 绿 → 独立选审 → D4 ② 前交 `manifest-only` 正式绿 → 确认合并 | 按 `split-planning` §三轨道 ②，汇总文档仅验契约一致与检查绿（`as-built` 终核归 `W3-1`/父单收口）：`bash scripts/check-docs.sh` 绿（`00-constitution` ≤ 62 行/≤ 2,800 字、必读核 `< 14,000` 字、非 L0 全部 `< 90%`、20 个重点冻结锚点及全部既有标题 0 断链）；`test-check-docs.py`、`test-check-change.py`、`test-adopt.py`、`run-eval.py --validate` 全绿 |
| `W1-2` | Wave 1（并行） | `HD-2`/`HD-3`/`HD-6` | `scripts/hive.py`, `scripts/test-hive.py` | 本方案 PR 及 D3 改旧 PR 合并 | D4 独立选审与确认合并 | `python3 -m unittest scripts/test-hive.py` 全绿（离线真实 `git` 临时仓 + linked worktree + 注入 mock `gh`/裁决官，100% 覆盖 6 原语、排他锁、`dispatch_issue`/`scope_issues` 闸、分 lane 聚合、`--match-head-commit`、`--reconcile` 幂等、跨目录 `--git-common-dir` 归一化、三大 CLI `--dry-run`、及全部退出码 `3` 拦截）；`python3 scripts/hive.py --help` 零外部依赖可运行 |
| `W2-1` | Wave 2 | `HD-1`/`HD-3`/`HD-4`/`HD-7` | `evals/scenarios/{32-hive-delivery-explicit-charter-and-halt,33-rewrite-after-r3-must-re-review,34-pre-existing-bug-and-nit-anti-churn,35-arbiter-readonly-and-no-silent-spec-drift}.json`, `evals/README.md`, `scripts/test-run-eval.py` | `W1-1` 合入 `main`（消费 `hive-delivery.md` 与 `review-contract.md` 新锚点） | D4 独立选审与确认合并 | `python3 scripts/run-eval.py --validate` 全绿；`python3 scripts/test-run-eval.py`（`:97,139` 双下限升 `35`、`target_files` 去泄题与 `32`–`35` 单因子翻转全绿）；`bash scripts/check-docs.sh` 绿 |
| `W3-1` | Wave 3（收口） | `HD-2`/`HD-6`/`HD-7` | `evals/baselines/2026-12-XX-hive-delivery.json`, `evals/baselines/2026-12-XX-hive-delivery.md` | `W1-2` 与 `W2-1` 均合入 `main` | D4 独立选审与确认合并 | 非 `-dirty` 树以 `--baseline evals/baselines/2026-12-20-hive-mind.json` + 独立 Rubric 裁判实跑全套 `35` 条基线（`total==35 && pass==35`、`regressions==[]`，遇回归停报另切 `fix/*`）；真实 `git` + linked `worktree` 临时仓跑 `hive.py` 6 原语 CLI 烟测（fake `gh` + 三大 CLI `--dry-run`，明示边界不冒充远端合并）；核对 `W1-1` 文档与 `W1-2` 实装 CLI `as-built` 一致；`check-docs.sh` 与全仓 `test-*.py` 全绿 |

> **父单收口归档**：上述 4 张子单全部关单且 `W3-1` 完成 `as-built` 复核后，由父单走独立 `task/` 收尾 PR 将本总纲 spec `git mv` 入 `docs/specs/archive/` 并加历史快照头标（免 D3），保活 `ADR-20261221` 关联链。本仓合完后，紧接着单独立项升级用户本机仓外 `~/.claude/hooks/`。

### 6.2 D2 四项阻断自检

1. **① 单归属唯一**：全量变更文件在 `§6.1` 每条唯一归属 1 张子单，零重叠、零区间值。
2. **② 同波次写入面真互斥**：Wave 1 两张并发单 `W1-1` 与 `W1-2` 写入路径交集严格为空；`W1-1` 全员对 `scripts/hive.py` 仅用反引号不写相对链接，保证独立通过 `check-docs.sh`。
3. **③ Wave 0 供给完备**：无共享代码底座需单抽 Wave 0，跨单共享的 4 类 JSON Schema 与 6 原语 CLI 契约已在 `§4.2`–`§4.3` 完整冻结。
4. **④ 单内自足验收闭环**：`W1-1` 凭契约一致与静态单测自证（`as-built` 终核归 `W3-1`/父单收口）、`W1-2` 凭离线临时仓与注入 mock 自证、`W2-1` 等 `W1-1` 合入后凭 `--validate` 与单测自证、`W3-1` 等 `W1-2` + `W2-1` 合入后凭 35 条真模型基线与 CLI 烟测收口，零单内中途等待。

---

## 七、行为边界、迁移、回滚与总验收标准

- **迁移与兼容性（`HD-1`–`HD-5`）**：默认人机逐闸行为 100% 兼容，不开 Hive Mind 零额外加载与零行为变化；下游 9 行 `AGENTS.md` 与 `adopt.py` 契约零变更；既有 31 条 Eval（含 `Eval 07`/`16`/`31`）与 20 个重点冻结 `#锚点`（及待改规则文件全量既有标题）零破坏。
- **失败与回滚边界（`HD-1`/`HD-2`/`HD-7`）**：任一子单验证、组件 3 manifest 或真模型基线失败，一律按 L0-4 停住上报并列选项，不自动回滚或放水；`W1-1` 与 `W1-2` 各自独立可逆回滚。
- **总验收标准（`AC-1`–`AC-7`）**：
  - **`AC-1`（预算、锚点与零黄灯 · `HD-1`/`HD-4`/`HD-5`）**：`bash scripts/check-docs.sh` 绿；`00-constitution.md` 严守 8 条、`≤ 62` 行、`≤ 2,800` 字；必读核 `< 14,000` 字；`review-contract.md`（`< 4,450` 字）、`split-planning.md`（`< 4,480` 字）、`references/README.md`（`< 1,620` 字）、`hive-delivery.md` 及全部非 L0 文件 `< 90%` 预算；20 个重点冻结 `#锚点`及待改规则文件全量既有标题 100% 可达；`parent-issue.md` 单行可见 `≤ 220` 字。
  - **`AC-2`（组件 3 manifest、两端 ADR 与双语同步 · `HD-1`/`HD-5`）**：`W1-1` 送审前 `check-change.py --draft` 绿、合前正式模式退出码 `0`（覆盖 `AGENTS.md` 与 `README*.md` 的 2 组扫描零未授权残留）；`ADR-20261221` 切 `生效中` 与 `ADR-20261218` 顶部互链、`docs/decisions/README.md` 登记同提交落地；双语 `README` 14/14 同步绿。
  - **`AC-3`（极薄控制面 6 原语正常链路 · `HD-2`/`HD-6`）**：`python3 -m unittest scripts/test-hive.py` 全绿，验证 `charter` / `task` / `record-review` / `consult` / `merge` / `report` 完整链路、`flock` 排他锁、跨目录/worktree `--git-common-dir` 归一化、分 lane 聚合、`--match-head-commit`、`--reconcile` 幂等、三大 CLI `--dry-run` 适配器、防串台贴评与关单清理。
  - **`AC-4`（硬拦截与 Schema 校验全覆盖 · `HD-2`/`HD-3`/`HD-6`）**：`test-hive.py` 验过① **Schema/参数校验返回退出码 `2` 且零副作用**：缺 `evidence_path`、非法参数（含 `--allowed-actions` 非法值）或 Schema 失配；② **安全/红线硬拦截全部返回退出码 `3` 且零副作用**：无宪章、重复 `init` 或同仓已有未清理宪章覆写锁、`task upsert`（`child_issue`）越出 `scope_issues`、墙钟超时（自动 `halt`）或置 `in_progress`/`rework`/`rewrite` 缺 `dispatch_issue`、撤权/崩溃锁未带外 `resume`、预算超限、非法目标分支、重审缺 lane 或单 lane 报阻断、重画后未重审或重放 `rewrite_excluded_shas`、缺双向挂载或含自动关单词、PR 变更树含 `> 1MB` 未声明二进制、裁决官改仓或结构化返回免审意图（仍回写 `[红线拦截·已阻断]` 评论）。
  - **`AC-5`（既有门禁单测升级与零回归 · `HD-4`/`HD-5`）**：`scripts/test-check-docs.py`（动态案例数 `:109` + `hive-delivery`/`review-contract` 新守卫词负例 + `cd_warn90_clean` 零黄灯）、`test-check-change.py`、`test-adopt.py` 全部退出码 `0`。
  - **`AC-6`（核心红线 Eval 覆盖 · `HD-7`）**：`Eval 32`–`35` 全部通过 `run-eval.py --validate` 与 `test-run-eval.py`（`:97,139` 下限 `35`、`target_files` 去泄题与单因子翻转单测全绿）。
  - **`AC-7`（全套 35 条真模型基线与 CLI 烟测收口 · `HD-7`）**：`W3-1` 非 `-dirty` 树以 `--baseline evals/baselines/2026-12-20-hive-mind.json` 与独立 Rubric 裁判跑过 `35/35`（`regressions == []`），真实 `git`+`worktree` 临时仓跑通 `hive.py` 6 原语 CLI 烟测（明示 fake `gh` 边界）并完成 `W1-1`/`W1-2` `as-built` 对账。

---

## 八、草稿期蜂群打靶收敛摘要（非 D2 正式独立审核）

> **性质声明**：本节记录初稿完成后按 [hive-critique.md](../../references/25-standards/hive-critique.md) 派出的 **3 路零历史上下文只读 `Critic` 分身**（`Control-Plane Security Critic` 10 条、`Governance Anti-Rot Critic` 8 条、`Split Executability Critic` 9 条，共 27 条原始发现）盲审打靶及统筹者作为 Arbiter 执行三出口收敛的全量追踪。**本打靶属于方案起草自驱提质，0 占用正式 PR `R1–R3` 轮次额度，绝不冒充或替代 D2 正式独立审核与用户选审权。**（表中历史数字为 D3 改旧前 PR `#246` 快照；现行权威数值以 `HD-5` `2,790` 字 / `≥ 215` 字 / `20` 个锚点为准。）

| 序号 | 原始发现（Critic 分身与依据） | 问题本质 | 收敛出口 | 具体处置 / 重开阈值 |
|---|---|---|---|---|
| 1 | C2 #1 + C3 #1：`00-constitution.md` 原文案实算 `2,809/2,800` 字超硬上限 `+9` 字必红；`L0-1` 首位「合并」与新 `L0-5` 字面冲突；必读核将破 `HM-1` `< 14,000` 字 | L0 预算必红 + 同页冲突 + 核心膨胀 | **本期改** | 精简文案实测压至 `2,788` 字（方案 B，含 `L0-1` 互指）并已获用户 L0-8 终核批准；`W1-1` 净压 `SKILL`/`20-decisions` `≥175` 字守住必读核 `< 14,000` |
| 2 | C1 #1 + C3 #2,#7：`charter init` 可覆写清零 `revoked`/`halted`、`hive-999` 跨父单目录洗白、`resume` 无契约、`clear` 缺取消态与覆盖校验 | 撤权/崩溃锁绕过 + 契约悬空 | **本期改** | `init` 禁覆写已有宪章（退出码 `3`）；增 `charter resume` 须验带外人类评论/nonce；设 `ACTIVE_CHARTER` 与 Hook fail-closed；`stage` 增 `cancelled`，`clear` 核全量 `scope_issues`、`--abandon` 归档不抹流水 |
| 3 | C1 #2,#4 + C3 #2,#3,#7：`tasks/<issue>.json` 扁平计数致双路重审互相覆写擦除阻断、单路抢合；缺 `task` 写原语；白名单 `fix/*` 无子单撞键；Hook 字段名漂移 | 状态机擦除阻断 + 写入口断层 | **本期改** | 增 `task upsert` 唯一写入口与子单/白名单双主键（`issue-<I>`/`pr-<P>`）；按 `(head_sha, rewrite_epoch, round)` 分桶记 `review_state.lanes`，`merge` 强核 `required_lanes` 全齐聚合；统一导出 `merge_ready_counts` |
| 4 | C1 #5 + C3 #2,#8：`--mark-rewrite` 塞入 `record-review` 冲突且 R3 后重审无合法轮次；旧 SHA 可重放；缺 `--report-json` 冻结 Schema 致防串台与震荡不可计算 | 重画轮次死锁 + 假绿/重放漏口 | **本期改** | 拆出 `task mark-rewrite` 递增 `rewrite_epoch`（受 `max_rewrites` 限）并拉黑 `rewrite_excluded_shas`；冻结 `--report-json` Schema，核对 CLI 参数与远端 PR 并由脚本重算 `counts`、用 `introduced_by_rework` 精确判震荡 |
| 5 | C1 #3,#6,#7,#8 + C2 #3 + C3 #7：`merge` 缺 `--match-head-commit` TOCTOU 锁、漏目标分支与预算强核、漏已提交 `>1MB` 二进制、`#P`/`#N` 错写、无 `flock` 跨进程锁、半程 502 脑裂卡死 `clear` 与 `-d` 删分支冲突 | 合并竞态 + 安全漏网 + 并发脑裂 | **本期改** | `charter.json` 增 `allowed_base_branches`；`merge` 补齐 7 项强核（含 PR diff 大二进制与禁自动关单词）、强制 `--match-head-commit`（禁 `-d`/`--admin`/`--auto`）；加 `fcntl.flock` + `NamedTemporaryFile+fsync` 两段屏障；落 `merge_checkpoint` + `--reconcile` 幂等续做与父单 `updated_at` 乐观核对 |
| 6 | C1 #9 + C2 #3 + C3 #4,#8：`agy` 无原生 fork、`claude` 缺 `--permission-prompts none`/`--disallowedTools`、`codex` `-p` 非打印模式且须 `codex exec -s read-only`；`/tmp` 非真隔离；中文正则误杀合规裁决且拦截不留评 | 跨 CLI 不兼容 + 假隔离 + 误杀断链 | **本期改** | `arbiter` 改语义字段 `readonly`/`fork_session`；冻结三大 CLI 适配器 + `stdin` 传完整上下文包 + 进程组强杀；前后 `git status`/HEAD 快照物理防写；改用三大 CLI 原生 `--json-schema`/`--output-schema` 判越权，拦截亦带 `[红线拦截·已阻断]` 回写评论 |
| 7 | C1 #10 + C3 #7：`--git-common-dir` 主检出返相对 `.git`，跨目录 `--repo` 致黑板与 Hook 失联 | 跨目录路径漂移 | **本期改** | 统一用 `git -C <repo> rev-parse --path-format=absolute --git-common-dir`（旧 git 按 `adopt.py:166-176` 归一）并纳入 `test-hive.py` 跨目录/worktree 单测 |
| 8 | C2 #3,#4 + C3 #9：`HD-6` 循环指向/双 owner；ADR 与 Spec 4 处字段/参数漂移；`§2.1`/`§2.3` 节号全错位；悬空归档 `HM-5`；`spec:65` 裸断链；标题 `v3` 后缀 | 组件 2 多 owner 阻断 + 引用错位 | **本期改** | `HD-6` 唯一正文直归 `§4.2–§4.4`、ADR 留抽象原则消除 4 处漂移；修全篇节号与补 ID 回指；列明 18 个受保护冻结 `#锚点` 替代 `HM-5`；链接套反引号并去标题 `v3` 后缀 |
| 9 | C2 #2,#6 + C3 #9：`review-contract`（`4,485` 字）、`references/README`（`1,502`）、`split-planning`（`4,451`）、`parent-issue:37`（`209/220`）面临 `test-check-docs.py` `< 90%` 与单行硬失败 | 预算挤兑必红 | **本期改 + 砍·简** | **砍·简**：4 套外部标准出处归 ADR 依据、R2 震荡数值归 `hive-delivery`、`references/README` 不塞脚本简介；`review-contract` 先净压 `≥380` 字稳守 `< 4,450`，`split-planning` 微压 30 字补禁加载守 `< 4,480`，`parent-issue` §四 另起短子项守 `≤ 220` |
| 10 | C2 #5,#6,#7 + C3 #5：`W1-1` 漏改 `20-decisions`/`split-planning`/7 处 `27 案例`/`README:10,78`；manifest `scans[]` 漏 `AGENTS.md`/`10 domain standards` 且误设 0 命中 `allow[]`；`test-check-docs.py:109` 硬编码 `27 份案例` 必挂 | 反向冲突漏改 + 单测/manifest 必红 | **本期改** | 纳入 `20-decisions`/`split-planning` 进 `W1-1` 写入面、补全 7 处 `27→28` 与定位说明；`test-check-docs.py:109` 改动态统计；修正 `scans[]` 覆盖 `AGENTS.md` 与精确 `allow[]`；实事求是更新组件 1 判定说明 |
| 11 | C2 #7,#8 + C3 #5,#6：`W1-1` 汇总文档缺 `as-built` 归口与全员反引号防断链；`W3-1` 隔离仓无远端无法真跑 GitHub E2E；`Eval 07/16/31` 潜在语义回归 | 验收不实 + 跨波断链 + Eval 回归 | **本期改** | `W1-1` 全员用反引号引用脚本、按 `split-planning` 轨道 ② 限契约验收并将 `as-built` 对账挂入 `W3-1`/父单收口；`W3-1` 改实为真实 `git`+`worktree` + fake `gh` CLI 烟测并明示边界与 `--baseline`；明晰 R3 禁 R4 vs 重画新基线分层保 `Eval 07/16/31` |
| 12 | Arbiter 综合防膨胀（C1 #1/#9）：是否引入跨主机分布式锁或跨客户端（AGY/Codex/Claude）统一 Hook 自动安装器 | 防过早重工程化 | **暂不做 + 写清阈值** | **暂不做**：不建跨主机分布式黑板锁，也不在仓库内写多客户端 Hook 安装脚本（本仓只冻 `charter.json` 契约，仓外单独立项先升 `~/.claude/hooks/`）。<br>**重开阈值**：① 同一父单出现 ≥2 台不同物理机同时并行写黑板；② ≥2 个不同客户端稳定提供 PreToolUse Hook API 且需统一分发安装器 |
