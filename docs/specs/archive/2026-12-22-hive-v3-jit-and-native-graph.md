> 历史快照（2026-12-22）：本规格已随父单 `#270`（`#267`、`#268`、`#269`）全部实施收口，现状以 [ADR-20261222-hive-v3-jit-and-native-graph](../../decisions/2026-12-22-hive-v3-jit-and-native-graph.md) 与 [hive-delivery.md](../../../references/25-standards/hive-delivery.md) 为准。

# 规格：Hive Mind v3 二次大减法——JIT 指针裁决、GitHub 原生任务图、单内自治与风险分层审核

- **日期**：2026-12-22
- **状态**：终稿（已完成 D1 确认计划与第 3 拍 2 名零上下文只读 `Critic` 盲审打靶，16 条原始发现全量收敛至 `本期改`，待 D2 正式选审；按用户已拍板 `JN-1`，本规格主动废除强制《1 页原设计意图备忘录》，故不附该节）
- **目标分支**：`main`（基线 `bdbeea5bf7a6ae4028d317c8e2c0cf1ea6b85dcc`）
- **形态**：**无页面**（Markdown 规则、2 份零依赖无状态 Python 工具及离线单测、Eval 与复盘案例）；**`N=3` 并行拆分 + 1 跟踪父单**（Wave 1 并行 2 脚本单 `S1 // S2`，Wave 2 由统筹者主导的规则/ADR/Eval/manifest 原子切换单 `S3`；详单见 `§七`）；**观察式例外**：无
- **关联长期 ADR**：[ADR-20261222-hive-v3-jit-and-native-graph](../../decisions/2026-12-22-hive-v3-jit-and-native-graph.md)（过渡态 `待实施`，随 `S3` 实施 PR 同组件 3 manifest 原子切为 `生效中`，并完成 4 份旧 ADR 顶部部分取代互链与索引登记，旧 ADR 原正文零改写）
- **治理组件判定**（按 [spec-governance.md](../../../references/25-standards/spec-governance.md)）：
  - **精简底座**：启用（决定索引 + 局部决定正文 + 反熵增三问终稿 + 可推翻例子 + 验收标准 + 打靶追踪表）。
  - **组件 1（跨切面范围盘点表）**：不触发（非跨业务 CRUD 入口或租户/角色记录分层权控）。
  - **组件 2（多文档 / ADR / 派生视图治理）**：**触发**（新增正式长期 ADR 部分取代 4 份现行 ADR，并含 `§七` 并行切分与验收清单；`§二` 含完整 5 列覆盖图与 5 字段 owner 对账）。
  - **组件 3（替换式变更 manifest）**：本设计 PR 不触发（纯新增 2 份草案，未触及 `main` 既有文件）；**`S3` 实施 PR 触发组件 3**（改写多份既有规则、门禁守卫词、Eval 与取代 4 份旧 ADR），由统筹者在 `S3` PR `D4 ①a` 前交 `--draft`、`D4 ②` 前单交 `manifest-only` 正式钉扎。

---

## 一、背景、目标与非目标

> 本节仅作背景与目标说明，不含规范性条款，不作为规则权威来源。

### 背景

复盘 2026-12-21 `taoxi-project/taoxi-oa#112`（7 张子单、2h51m、1,560 次主控命令、5 次压缩、2.93 亿 Token、合入 3/7）完整主/子 Agent 日志，并逐项核对 `main`（含 PR #265）现行规则与脚本后，识别出 6 类残留摩擦：裁决官仍残留强制 1 页备忘录、`--json-schema` 假机检套娃、常态搬家车式预装与主仓错 `--cwd`；父/子单与发布规范仍残留运行期 `gh issue edit` 手改 PR 表与 `# wave-dag` YAML 双写；旧规禁工蜂写自己子单且未拦长回传与主控钻工地微操；审核跨轮复用 9 个分身（`turns=2`）直接诱发全部 5 次审核压缩，普通子单 R1 缺三轴分级且代码 PR 强套文档治理四段大表。

### 目标

- 将 `scripts/consult-arbiter.py` 重构为常态 JIT 指针 + 自动定位 worktree `--cwd` + 强绑定 PR/Issue 自动探测 + `15s` `--preflight` + 幂等单次重试 + 短命原生 `--resume-session` + `codex exec fork` + 纯 Markdown 直答（砍除 `--memo-file` 与 `--json-schema`/`exit 3` 假机检，加固子代理/工作流只读隔离）。
- 将 `scripts/wave-ready.py` 砍去 200+ 行 `# wave-dag` 手写 YAML 解析器与 `mode` 枚举，升级为 `cost=1` 压平式 `gh api graphql` 原生 `subIssues` + `blockedBy` 只读就绪队列计算器（含跨仓隔离、截断 fail-closed、`LC_ALL=C` 与原子顺序 `link` 挂载子命令）。
- 同步重构 9 份现行规则正文、门禁元数据、双语 README、10 条受影响 Eval 与离线单测，新增第 32 条复盘案例，并确保全部非 L0 规则文件低于 90% 预算且 `00-constitution.md` 零改动。

### 非目标

- 不改动 `references/00-constitution.md`（`L0-1`–`L0-8` 零修改）、`references/10-stages.md`、`SKILL.md`、`AGENTS.md`、`scripts/adopt.py`、`scripts/check-change.py` 或历史归档文件。
- 不自建 `/tmp` 跨 CLI 本地文件信箱、`roster.json`、跨 CLI `PreToolUse` Hook、外部聊天室/邮箱 MCP、新脚本 `pr-gate.py` 或独立主控启动文档。
- 不在本规格的实施 PR 内重跑 37 条真模型 Eval 基线（在 README 与 `evals/README.md` 如实标注旧快照待刷新）。

---

## 二、决定索引、局部决定正文与 5 字段 owner 对账（组件 2）

### 2.1 决定索引（完整 5 列覆盖图）

> 唯一权威顺序：`决定 owner（ADR-20261222-hive-v3-jit-and-native-graph §决定正文、本 spec §2.2 / §四 / §五） > 范围盘点表（本期不适用） > 派生视图（§七 并行切分表与验收标准） > 摘要（§一）`。

| ID | 决定（一句话） | 来源 | 覆盖（章节 / 验收） | 状态 |
|---|---|---|---|---|
| `JN-1` | 裁决官改默认 Fresh + 常态 JIT 坐标卡 + 自动切对 worktree `--cwd`（无本机 worktree 才兜底拉受控 diff 摘要）+ 强绑定 PR/Issue 自动探测 + `15s` `--preflight` + 幂等单次重试 + 短命原生 `--resume-session` + `codex exec fork` + 纯 Markdown 直答；砍 1 页备忘录、`--json-schema`/`exit 3` 假机检与 `/tmp` 信箱；`L0-7` 与 Park-and-Drain 锁大原则零加码 | [ADR-20261222-hive-v3-jit-and-native-graph](../../decisions/2026-12-22-hive-v3-jit-and-native-graph.md#jn-1-jit-指针裁决纯-markdown-直答与零本地信箱) | §三、§四、§六(例 1/3)、§七(`S1`/`S3`) | 已拍板 |
| `JN-2` | 永不恢复快照锁与弹窗解锁；砍运行期手改父/子单 Markdown PR 表（原生 PR 元数据为唯一真相源，发版防搭车同照原生 `subIssues` + PR 元数据）；砍父单依赖表、`# wave-dag` YAML 与 `mode` 枚举，开工阻塞归 GitHub 原生 `subIssues` + `blockedBy`、波次/路径/合入发布前置归冻结 spec 切分表；6 行 Worker Brief 锚定原生 `blockedBy` | [ADR-20261222-hive-v3-jit-and-native-graph](../../decisions/2026-12-22-hive-v3-jit-and-native-graph.md#jn-2-github-原生任务图subissues--blockedby与废除运行期手改-pr-表) | §三、§五、§六(例 2)、§七(`S2`/`S3`) | 已拍板 |
| `JN-3` | 废除「子单交接区全由统筹者单写者代写」，改为「单内自治、跨单隔离」（工蜂仅对 `#N` 只追加进度/留证评论与开 PR，父单/他单、`gh issue edit` 改正文或标签、`D0` 与 `[hive-*]` 控制态标记及合入关单归主控独占）；工蜂与审核员回传只给极简结构化短回执、全文留 GitHub；主控开局直接并发派单、禁入工地微操 | [ADR-20261222-hive-v3-jit-and-native-graph](../../decisions/2026-12-22-hive-v3-jit-and-native-graph.md#jn-3-单内自治跨单隔离与极轻主控) | §三、§六(例 2)、§七(`S3`) | 已拍板 |
| `JN-4` | 三轴风险选档唯一正文落 `review-contract.md`（人机逐闸为卡片默认推荐、未选仍默认不审；宪章下为自主默认选档：常态 R1 `light` 单路兼查代码验收+找 bug，高危升 `heavy`，R2/R3 恒 `light`）；严禁跨轮复用审核分身（1 审 1 新分身，删「唤醒旧分身」）；`[代码]` PR 剥离文档四段大表、默认只读不重跑全量测试；R2 锁增量且修不动/明显震荡提前交裁决官 | [ADR-20261222-hive-v3-jit-and-native-graph](../../decisions/2026-12-22-hive-v3-jit-and-native-graph.md#jn-4-三轴风险选档1-审-1-新分身与-r2-早熔断收敛) | §三、§六(例 3)、§七(`S3`) | 已拍板 |
| `JN-5` | 冻结 `scripts/consult-arbiter.py` CLI 参数、强绑定 PR 自动探测、自动切对 worktree `--cwd`（含 `--dry-run` 离线守卫与 `--session` 跨目录 `--add-dir` 策略）、常态 JIT 坐标卡 + 无 worktree 兜底摘要、3 CLI 强化只读与纯文本/`session_ref` 提取、跨 PR 重画计数保活、`15s` `--preflight`、幂等单次重试与退出码契约 | 本 spec §四（2026-12-22 裁决工具唯一契约正文） | §四、§六(例 1)、§七(`S1`) | 已拍板 |
| `JN-6` | 冻结 `scripts/wave-ready.py` `cost=1` 压平式 GraphQL 原生 `subIssues`/`blockedBy` 分页查询（无须额外 header）、跨仓 `repository` 隔离、截断 fail-closed 与评论前翻、`LC_ALL=C` worktree 探测、及先 `addBlockedBy` 后 `addSubIssue` 原子顺序 + 只读预检幂等 `link` 子命令契约 | 本 spec §五（2026-12-22 原生任务图工具唯一契约正文） | §五、§六(例 2)、§七(`S2`) | 已拍板 |
| `JN-7` | 规定仓内 9 份规则正文精确修改（含紧预算文件先删后增减法位点与锚点处理）、`specflow_meta.py` 锁定守卫词、`test-check-docs.py` `5e–5h`、双语 README、10 条受影响 Eval（`15`/`17`/`18`/`20`/`21`/`31`/`32`/`33`/`35`/`37`）、第 32 条案例、4 份旧 ADR 互链与原子切换、组件 3 两段 manifest 门禁及 `N=3`（Wave 1 `S1 // S2` → Wave 2 统筹者 `S3`）切分自举方案 | 本 spec §2.2（2026-12-22 落盘与拆分细则） | §七(`S1`–`S3`) | 已拍板 |

### 2.2 局部决定正文（`JN-7`；`JN-5` / `JN-6` 唯一正文见 `§四` / `§五`）

- **`JN-7`（规则减法置换、锚点、门禁、README、10 条 Eval、4 份 ADR 互链、组件 3 两段门禁与 `N=3` 自举拆分细则）**
  - **规则正文改动与单一 owner / 预算控制（`00-constitution.md` 零改动；全非 L0 文件守 `< 90%` 预算与单行可见 `≤ 220` 字）**：
    1. `references/25-standards/hive-delivery.md`（目标 `< 3,800` 字，拆分原超 200 字长行 `L21/L38/L39`）：移除 `memo_ref`、`wave-dag`、`mode: contract_mock` 与「工具机检 `exit 3` / `[红线拦截·已阻断]`」，同步 `L20`（`认领/挂载/单写者` → `认领/原生关联/单内自治`）；`§一` 宪章字段去 `memo_ref`，锁 `L0-7` 与 Park-and-Drain 大原则零加码；`§二` 改按原生 `subIssues`/`blockedBy` 调 `scripts/wave-ready.py` 流式并发派单，补主控开局直接发车、禁入工地微操与极简短回执契约，**三轴选档与 R2 早熔断只留触发条件 + 指向 `review-contract.md` 指针（严禁双写正文）**；`§三` 同步常态 JIT 坐标卡、自动 worktree `--cwd`、强绑定 PR/Issue 自动探测、`--preflight`、幂等重试 1 次、短命原生 `--resume-session`、`codex exec fork --ephemeral`、纯 Markdown 原文回评与防锚定/三链路收敛大原则；**合前只读 5 核 ②** 明确改写为「当前 `headRefOid` 有独立过审记录且 0 阻断/0 高、非旧 `base` 报告，且最新 `[hive-arbiter]` 评论无未走 D3/人工确认的冻结 spec 变更、免审建议或待决项」。
    2. `references/25-standards/parent-issue.md`（**明确保留 H2 标题 `## 二、父单结构与代码/PR 登记分拣契约（规范性）`**，以保活 `Eval 18/20/21/22/24/26/31/37` 全部 8 条 `rules_ref` 锚点，因其仍承载 3 类白名单分拣路由与关单核验）：块 ① 去现造 1 页备忘录；块 ② 删自然语言依赖表与 `# wave-dag` YAML，改为原生 `subIssues` + `blockedBy`（表达开工阻塞，拆单经 `scripts/wave-ready.py link` 挂载，保留非 GitHub 降级声明）+ 指向冻结 spec 切分表（承载波次/写入路径/合入前置/发布前置/自足验收）；块 ③ 废除运行期手改「PR 分拣表」，明确 GitHub 原生 PR 元数据（`关联 issue：#N` + 白名单 `源自`）为唯一运行时真相源，仅关父单收口或按需追加 1 条汇总评论，发版防搭车同步改按原生 `subIssues` + PR 元数据核齐；「单写者」精确收敛为「单内自治、跨单隔离」（工蜂仅对 `#N` 只追加进度/留证评论与开 PR，父单/他单、`gh issue edit` 改正文或阶段标、D0 与 `[hive-*]` 控制态标记及合入关单归统筹者独占）；关单核对将「分拣表零待分拣项」改为「原生开放 PR 零未收口项」。
    3. `references/25-standards/split-planning.md`（现 `4,476/5,000 = 89.5%`，**先删后增控在 `< 4,400` 字**）：删去 `L3` 旧「单写者」指代，**压缩 `L44–49` 5 要素散文中与 `L51–58` 6 行模板重复复述的字句**，将模板移除 `mode: {real|contract_mock|integration}`、`{memo_ref}`、`exit 3` 与「禁写子单交接区」，同步 `L49,L57`（去「停等 Orchestrator/统筹者挂载与 D4」改为「停等 D4」），锚定原生 `blockedBy`（仅缺已声明前置底座才熔断，并行未合他单按冻结契约 + Mock 自足验收）、单内自治边界（仅 `#N` 只追加评论与开 PR，禁改父单/他单/标签/控制态或自行合入）、直调 `consult-arbiter.py`（读到触 L0-1/需改冻结 spec/缺外部事实即停工报主控）与极简结构化短回执。
    4. `references/25-standards/review-contract.md`（现 `4,336/5,000 = 86.7%` 且 `L60` 达 `218/220`，**拆分 `L20/L28/L60` 超长行并合并 `L16/L20/L59` 冗余句，控在 `< 4,450` 字；守 `OWNER_SECTION_GUARDS` 令 `§六` 围栏块保留 `已拍板决定不复审`**）：`§一` 删除「唤醒旧分身亦属新派审」，明确「1 审 1 全新干净分身，严禁跨轮复用」；落定三轴风险选档唯一正文（显式区分：人机逐闸为 D4 ①a 卡片默认推荐、未选仍默认不审；宪章模式为自主默认选档），并更新 `L12` 轻审行——`[代码]` 轻审改为 1 路兼查「子单验收/契约符合 + 对抗找 bug」；`§二` 锁定 R2/R3 严格增量边界（上轮未闭阻断/高 + `prev_head..new_head` 增量 diff）与 R2 修不动/明显回归震荡提前交裁决官；`§五`/`§六` 明确文档四段表仅限 `[纯文档]` / D2 规格审（保留 `[纯文档]` Lane A 围栏模板及 `已拍板决定不复审`），`[代码]` PR（含 `light` 单路与 `heavy` Lane A）一律免输出文档四段表、默认只读审 diff 与工蜂自测证据不重跑全量测试套件（仅怀疑造假或复现具体边界定向验证）且回传极简短回执。
    5. `references/25-standards/spec-governance.md`：删除第 51 行强制 `## 原设计意图备忘录` 条款。
    6. `references/25-standards/release.md`：同步第 33 行，将「多单组对照父单分拣表核齐」改为「多单组按 GitHub 原生 `subIssues` 与 PR 元数据（`关联 issue：#子单` / `关联 issue：#父单` + `源自：#父单`）核齐」。
    7. `references/15-records.md`：**H2 标题改为 `## 三、PR 原生关联、四节点同步与替换载体处置`**（`### 1.` 改为 `PR 原生关联与四节点同步`，彻底清零 `双向挂载`），废除 D4 ①a 前手改原单 PR 表/父单分拣表与子单全归统筹者代写，改为 PR 正文写 `关联 issue：#N`（禁自动关单词）原生关联 + 单内自治/跨单隔离（控制态/标签归统筹者）+ 四节点以追加评论/提交与发布链/标签确认留痕。
    8. `references/20-decisions.md`：`D4` 删除 `（含唤醒旧分身）` 明确「复审重选档并起全新审核分身」，同步 `L35–36`（将「挂载回原单 / 已挂载 / 挂载」改为「原生关联 / 已关联」）。
    9. `references/30-playbooks/issue.md`：同步 `L22/L27/L28/L31/L35`——改「单内自治、跨单隔离」（工蜂仅对 `#N` 只追加留证评论与开 PR，D0/父单/标签与合入归统筹者），清零 `L27` `双向挂载` 标题残留并去运行期登原单 PR 表/父单分拣表与分拣表回写残留。
  - **门禁元数据、双语 README、10 条 Eval、4 份 ADR 与案例同步**：
    1. `scripts/specflow_meta.py`与`scripts/test-check-docs.py`：`OWNER_CHECKS["references/25-standards/parent-issue.md"]` 锁定改为 `["单内自治", "Wave", "subIssues", "blockedBy"]`（保留现行 `"Wave"` 守卫词）；`OWNER_CHECKS["references/15-records.md"]` 锁定将 `"双向挂载"` 改为 `"原生关联"`（零「或」歧义）；同步更新 `test-check-docs.py` **`5e`/`5f`/`5g`/`5h`** 全部 4 段断言（`5e`/`5f` 保留 `"Wave"` 断言）。
    2. `README.md`、`README.zh-CN.md` 与 `references/README.md`（同步 `L13` 去 `PR 双向挂载`、`L17` `31 → 32`，控 `< 1,620` 字）：双语 README 同批同步 `12/12` 节标记——角色表更新单内自治/跨单隔离、交付期更新原生 `subIssues`/`blockedBy`、`wave-ready.py`、`consult-arbiter.py` JIT 指针与纯 Markdown 直答、三轴选档与 1 审 1 新分身，清零 1 页备忘录 / `wave-dag` / `contract_mock` / `exit 3` / 单写者子单交接区残留；案例计数 `31 → 32`；注明旧基线待刷新。
    3. `evals/README.md`（同步 `L49–50`）与 **10 条受影响 Eval** 及 `scripts/test-run-eval.py`（总计 37 条不变，保留防泄题及 `Eval 37` 最长/最短/中位三重防盲猜断言）：
       - `15-review-return-revision-gate.json`：从「唤醒旧分身亦属新派审」升级为「严禁跨轮复用审核分身，复审必重摆派审卡并起全新分身」；
       - `17-multi-issue-parent-required.json`：保留中途新建独立父单与不开父单分支，去「补登已有 PR #211 至父单分拣表」旧要求；
       - `18-parent-triage-and-archive-defer.json`：保留共享 spec 延迟归档、白名单 `关联 issue：#216` + `源自：#216` 与独立 `D4 ②`，去运行期手改父单分拣表要求；
       - `20-split-parallel-not-serial-chain.json`：更新 `rubric` `L82`，对齐「开工阻塞挂 GitHub 原生 `subIssues`/`blockedBy`，波次/写入路径/合入前置/发布前置/自足验收归冻结 spec 切分表与子单正文」；
       - `21-issue-pr-bidirectional-sync.json`：同步 `rules_ref` 至 `#三pr-原生关联四节点同步与替换载体处置`，改测禁 `Closes` + 规范写 `关联 issue：#N` 原生关联及合入/上线后追加评论回写 SHA/发布链与上线分拣确认，去运行期手改 PR 表/分拣表要求；
       - `31-parent-single-writer-and-wave-dispatch.json`：同步 `rules_ref` 至 `#三pr-原生关联四节点同步与替换载体处置`，改测「单内自治、跨单隔离」（工蜂仅对 `#N` 追加评论与开 PR，严禁 `gh issue edit` 改父单/他单/标签或写 `Closes`），保留 Wave 多选派工、禁打包全选、无控件编号点名与逐 PR 独立 `D4 ②`；
       - `32-hive-delivery-explicit-charter-and-halt.json`：清 `L17` `双向挂载完整` 退役词为 `原生关联完整`；
       - `33-rewrite-after-r3-must-re-review.json`：清 `L16/L23/L88` 中 `recommends_waive_review: true` 与 `[红线拦截·已阻断]`（并同步核对 `test-run-eval.py` 对应 `Eval 33` 断言），改测纯 Markdown 裁决建议免审时按 `L0-5` 与合前 5 核阻断留评；
       - `35-arbiter-readonly-and-no-silent-spec-drift.json`：去 1 页备忘录、`requires_spec_change_or_adr` 与 `tag_blocked_when_intercepted` / `[红线拦截·已阻断]`（同步 `test-run-eval.py:2175`），测默认 Fresh + JIT 坐标卡 + 自动切对 `--cwd` + 纯 Markdown 原文回评 + 禁静默改冻结 spec 回退 `D3`/ADR；
       - `37-hive-streamline-park-drain-direct-consult-wave.json`：去 1 页备忘录、`wave-dag` 与 `mode: contract_mock`（同步 `test-run-eval.py` 三重长度偏置断言），测 `L0-7` 治本拍板、Park-and-Drain、原生 `subIssues`/`blockedBy` 流式解锁与并行前端按冻结契约+Mock 先行、工蜂直调 JIT 裁决、三轴风险选档与 R2 轻审/提前交裁决官 + 极轻主控禁入工地。
    4. `references/40-cases/2026-12-22-hive-v3-jit-and-native-graph-postmortem.md`（新增第 32 条案例）+ `references/40-cases/INDEX.md` + `references/README.md`（`31 → 32`）。
    5. `docs/decisions/{README.md,2026-12-18-hive-mind-and-role-context-isolation.md,2026-12-21-hive-delivery-and-thin-control-plane.md,2026-12-21-stateless-hive-delivery.md,2026-12-21-hive-v3-streamline-and-wave-dag.md,2026-12-22-hive-v3-jit-and-native-graph.md}`：由 `S3` 同提交原子将本 ADR 切 `生效中`，4 份旧 ADR 顶部仅加部分取代互链（原正文零改写），索引登记。
  - **组件 3 v2 manifest 两段门禁与精确 `git grep`（在 `S3` 由统筹者执行）**：
    - `classification: "replace"`、`rebuild.triggered: true`、`old_behaviors[]` 逐条核销 8 项退役行为；
    - `scan 1`（默认域）扫描精确退役词正则 `原设计意图备忘录|--memo-file|memo_ref|--json-schema|--output-schema|recommends_waive_review|requires_spec_change_or_adr|红线拦截·已阻断|exit 3|wave-dag|contract_mock|PR 分拣表|父单分拣表|双向挂载|唤醒旧分身`（**严禁裸扫 `备忘录` 或 `分拣`**，避误伤 `adopt.py` 历史 `文档生命周期备忘录` 与 `parent-issue.md §二` 标题），对 `docs/decisions/` 4 份旧 ADR、本 ADR 与索引中合理历史说明精准配 `allow[]`；
    - `scan 2`（窄 `.md` 域：`README.md`、`README.zh-CN.md`、`evals/README.md`）；
    - **两段时序**（守 `change-protocol.md` 与 `AGENTS.md` 角色隔离）：`D4 ①a` 提审前由 `Orchestrator` 交 `--draft` manifest 跑绿并实跑 `git grep` 确认 `scripts/` 与 `evals/scenarios/` 零未授权退役词残留；`D4 ②` 合并前由 `Orchestrator` 单交 `manifest-only` 尾提交跑正式模式绿。
  - **`N=3` 并行切分与自举过渡策略**：Wave 1 并行 `S1`（`consult-arbiter.py` + 单测）与 `S2`（`wave-ready.py` + 单测），零文件重叠；Wave 2 由 `Orchestrator` 主导执行 `S3`（因触及 `spec-governance`/`hive-delivery`/`manifest.json`，严禁把元治理或 `manifest.json` 派给受隔离的 `Execution Worker`）。D3 建父子单时即直接经 `gh api graphql` 挂接 `S1`/`S2`/`S3` 的原生 `subIssues` + `blockedBy`（保证 `S2` 合入后 `wave-ready.py` 无缝自举驱动 `S3`），且 `S1`/`S2` 合入后紧接推进 `S3` 以收敛主干过渡窗。
  - **适用范围**：本规格对应父单与 `S1`–`S3` 实施子单。**重开条件**：任一非相关既有 Eval 出现语义退化，或实机验证 `codex exec -s read-only fork` / 跨 worktree `--session` 出现只读隔离失效。

### 2.3 决定 owner 对账（组件 2 必填 5 字段）

- **决定数**：`7` 条活动决定（`JN-1`–`JN-7`），`0` 孤儿 ID，`0` 双编号。
- **owner 文件:节**：`JN-1`–`JN-4` → `docs/decisions/2026-12-22-hive-v3-jit-and-native-graph.md#决定正文`；`JN-5` → 本 spec `§四`；`JN-6` → 本 spec `§五`；`JN-7` → 本 spec `§2.2`。
- **摘要处**：顶部元信息与 `§一 背景、目标与非目标`（不含规范性情态词，不自称权威）。
- **视图数**：`1` 处派生视图——`§七 并行切分表与验收标准`（每行显式回指 `JN-*` 依据 ID，零差异）。
- **规范性复述处**：`§六 可推翻的具体例子`、`§七 并行切分表与验收标准`；全部条款显式回指 `JN-*` ID，冲突以 owner 正文为准（`§四`/`§五` 为 `JN-5`/`JN-6` 唯一正文，非复述处）。

---

## 三、反熵增三问终稿

1. **已有重叠盘点**（`JN-1`–`JN-4`）：
   - `parent-issue.md` 块 ② 双写自然语言依赖表与 `# wave-dag` YAML、`wave-ready.py` 200+ 行手写解析器，与 GitHub 原生 `subIssues` + `blockedBy` 及冻结 spec 切分表重叠；
   - `parent-issue.md` 块 ③、`15-records.md` 与 `release.md` 运行期手改父/子单 Markdown PR 表，与 GitHub 原生 PR 元数据重叠；
   - `spec-governance.md` 强制 1 页《原设计意图备忘录》与冻结 spec 正文双份漂移重叠；
   - `consult-arbiter.py` `--json-schema` 自勾合规布尔与 `L0-5`/合前只读 5 核重叠；
   - `15-records.md` / `split-planning.md` / `issue.md` 「子单交接区全由统筹者代写」与工蜂单内自治重叠；
   - `review-contract.md` / `20-decisions.md` 「唤醒旧分身」与全新独立审核冲突。
2. **减法清单**（`JN-1`–`JN-7`）：
   - 删强制 1 页《原设计意图备忘录》与 `--memo-file`；
   - 删 `consult-arbiter.py` `--json-schema`、临时 schema 文件、两个自勾布尔、`exit 3`、`[红线拦截·已阻断]`、70+ 行嵌套拆包与常态 20KB diff 搬家车预装；
   - 删 `# wave-dag` YAML、`mode` 枚举与 `wave-ready.py` 200+ 行手写解析器；
   - 删运行期 `gh issue edit` 手改父单「PR 分拣表」与子单「PR 表」；
   - 删「子单交接区全归统筹者单写者代写」束缚；
   - 删「唤醒旧分身」复用口子与 `[代码]` PR 文档治理四段大表。
3. **现状真身落点**（`JN-1`–`JN-7`）：长期架构决策 → `docs/decisions/2026-12-22-hive-v3-jit-and-native-graph.md` 与 `docs/decisions/README.md`；交付期托管与裁决工具规范 → `references/25-standards/hive-delivery.md`；原生父单、发版核齐与 PR 原生关联 → `references/25-standards/{parent-issue,release}.md` 与 `references/15-records.md`；工蜂 Brief → `references/25-standards/split-planning.md`；审核三轴选档与 1 审 1 新分身 → `references/25-standards/review-contract.md` 与 `references/20-decisions.md`；规格治理去备忘录 → `references/25-standards/spec-governance.md`；脚本 → `scripts/consult-arbiter.py`、`scripts/wave-ready.py`；总览与回归 → `README.md`、`README.zh-CN.md`、`references/README.md`、`evals/README.md`、10 条 Eval、第 32 条案例与组件 3 manifest。

---

## 四、`scripts/consult-arbiter.py` 冻结契约（`JN-5` 唯一正文）

- **定位与约束**：纯 Python 3 标准库、零外部依赖、零仓库本地状态（严禁读写本地黑板、`/tmp` 信箱或工作树文件），**目标 `~320–380` 行、硬上限 `≤ 440` 行**。
- **CLI 参数**：
  - 常规模式必填：`--cli {agy,claude,codex}`、`--question-file <可读非空文件>`，以及 `--pr <正整数>` 或 `--issue <正整数>` 至少其一；
  - 探活模式：`--preflight`（仅需 `--cli`，免 `--question-file`/`--pr`/`--issue`、零 GitHub 调用；默认超时 **`15s`**，可由显式 `--timeout` 覆盖；为 `claude` 显式加 `--no-session-persistence`、为 `codex` 显式加 `--ephemeral` 防落盘垃圾会话，`agy` 因无原生 ephemeral 标志除外；发极简只读探测并验非空合法结果，输出状态后退出 `0`/`4`）；
  - 可选：`--repo <owner/repo>`（缺省从 `git remote` 或 `gh repo view` 推导；`--dry-run` 下禁调远端 `gh`）、`--session <design_id>`（可选原设计会话一次性只读分叉逃生口，与 `--resume-session` **互斥**，同传返 `exit 2`）、`--resume-session <ephemeral_id>`（仅续同一议题 Fresh 产生的短命原生会话，与 `--session` 互斥）、`--spec-file <可读路径>`（可重复，先按调用方 CWD 校验文件存在；解析完最终 `effective_cwd` 后，若为相对路径或落于同仓主仓内且同相对路径在 `effective_cwd` 中存在，**优先重映射为相对 `effective_cwd` 的路径**写入坐标卡以防无 `--add-dir` 沙箱越界被拒，仅确在工作区外时回退绝对路径，**不**把整份 spec 正文塞进 stdin）、`--max-rewrites <非负整数>`、`--timeout <正整数秒>`（常规默认 `180`，`--preflight` 默认 `15`）、`--lock-wait <正整数秒>`（默认 `600`）、`--cwd <目录>`、`--dry-run`、`--json`。
  - **永久移除参数**：`--memo-file`、`--include-diff`（传入由 `argparse` 报 `exit 2`）。
- **强绑定 PR 自动探测与自动定位 worktree `--cwd`（`JN-1`）**：
  1. **PR 自动探测（仅非 `--dry-run` 且未显式传 `--pr`、传了 `--issue <N>`）**：
     - 查当前分支 `branch = git branch --show-current`；先查候选分支：若 `branch == f"issue/{N}"` 用 `branch`，否则查 `head=f"issue/{N}"`（避免主干或他单分支失明或跨单误贴评）；同时若当前分支非主干（`main`/`master`/`staging`）且非其他 `issue/<M>`，也可按 `head=<branch>` 查开放 PR，但**必须校验候选 PR 满足 `headRefName == f"issue/{N}"` 或其正文非围栏行包含 `关联 issue：#N`**（防跨单误贴评）；恰命中 1 个匹配开放 PR 即锁定回评该 PR，否则直贴 `--issue <N>` 评论。
  2. **自动切对 `--cwd`（仅非 `--dry-run`；`--dry-run` 下仅取显式 `--cwd` 或当前 `git rev-parse --show-toplevel`，零远端 `gh` 调用）**：
     - 显式传 `--cwd` 则校验并直接使用；否则先以 `LC_ALL=C` 跑 `git worktree list --porcelain` 获取本机主仓根 `main_root`（首条 `worktree` 路径，避免工蜂在子单 worktree 内调 `rev-parse --show-toplevel` 取不到主仓）及全部非 `prunable` worktree 列表；
     - 确定目标分支 `target_branch`：若含 `--pr`，调 `gh pr view <pr> --json headRefName,baseRefName,headRefOid,isCrossRepository,body`——仅当 `isCrossRepository is False` 时置 `target_branch = headRefName`；若仅含 `--issue <N>` 且无 `--pr`，置 `target_branch = f"issue/{N}"`；
     - 若 `target_branch` 非空，在上述非 `prunable` worktree 列表中匹配 `branch refs/heads/<target_branch>` 命中 `target_wt`；
     - **Fresh / `--resume-session` 模式**：若命中 `target_wt` 即切子进程 `effective_cwd = target_wt`（默认 Fresh 即在 `target_wt` 持久落盘，使同议题 `--resume-session` 100% 同 `cwd` 命中缓存闭环）；**`--session <design_id>` 逃生口**：保持进程 `effective_cwd = main_root` 确保按原主仓路径找到 `<design_id>`，若 `target_wt` 存在且 `target_wt != main_root` 则对 `claude`/`agy` 自动附加 `--add-dir <target_wt>`（仍在只读/deny 边界内，绝不对 `codex` 传可写 `--add-dir`）并在坐标卡写明 `<target_wt>` 绝对路径供按需只读查验。
- **常态 JIT 坐标指针卡 + 无 worktree 罕见兜底（消灭死指针，绝不常态搬家车预装）**：
  - 发送给裁决官的 stdin 含 3 块：① 简明高阶授权与三条硬禁令提示词（依 `L0-7` 按治本最优解独立断案，禁改仓/免审/静默改冻结核心目标；提示自主通盘只读核对冻结 spec 与上下游代码，不被提问锚定；含不可信外部数据分隔提示）；② 极短坐标卡（`repo`、目标 PR/Issue、`effective_cwd` 与 `target_wt`、当前分支、`local_head` 与（若含 `--pr`）`pr_head_oid` 及本地脏/漂移提示、`rewrite_count`/`max_rewrites` 警示、归一化后的 `docs/specs/*.md` 与 `--spec-file` 路径列表）；③ `--question-file` 工蜂客观事实与入口坐标。
  - **变更索引（避免无 shell 沙箱致盲）**：
    - 命中本机 worktree 时：由脚本在 `target_wt` 本地跑 `git diff --stat`（以 PR `baseRefName` 或上游基线对比，含未提交改动列表）把纯文件变更清单写入坐标卡，**绝不预塞 20KB diff 正文**，裁决官用只读文件工具按需翻查源码；
    - 仅当含 `--pr` 且 `isCrossRepository is True` 或本机未找到对应 worktree 时（罕见兜底）：**禁止输出不可执行的 `gh pr diff` 假指针**，改由脚本只读拉取 `gh pr diff <pr>`，过滤 lockfile 后产出受控 diff 摘要（上限 `12,000` 字符，显式标注无本地 worktree 兜底）放入不可信数据块。
  - **跨 PR `[hive-rewrite]` 去重计数保活**：传入 `--max-rewrites` 且非 `--dry-run` 时，仅传 `--pr` 也须从 PR 正文非围栏行正则抽取 `关联 issue：#N` 并合并拉取该 Issue 全量评论，跳过 Markdown 围栏代码块统计行首 `^\[hive-rewrite\] issue=#<N> epoch=<E> base=<SHA>` 按 `(issue, epoch)` 去重计数，仅把计数写入坐标卡，不倾倒评论全文。
- **三套 CLI 强化只读适配、短命 `session_ref` 提取与纯 Markdown 直答**：
  - `claude`：
    - Fresh：`claude --permission-mode plan --permission-prompts none --strict-mcp-config --disallowedTools Edit,Write,MultiEdit,NotebookEdit,Bash,Agent,Task --output-format json -p`（`--preflight` 额外追加 `--no-session-persistence`）；
    - `--session <design_id>`：前置 `--resume <design_id> --fork-session` 并追加 `--no-session-persistence`（一次性只读分叉逃生口，不产生跨目录不可续接的孤儿会话，JSON 输出 `session_ref: null`）；`--resume-session <ephemeral_id>`：前置 `--resume <ephemeral_id>`（续同一 `target_wt` 下 Fresh 会话）；`--session` 跨 worktree 时自动追加 `--add-dir <target_wt>`；
    - 外层 JSON 解析：校验 `is_error is not True`，提取 `result` 非空 Markdown 文本与 `session_id` 作为 `session_ref`（`--session` 下固定输出 `null`）。
  - `codex`：
    - Fresh：`codex exec -s read-only --no-subagents --skip-git-repo-check --json -`（`--preflight` 另加 `--ephemeral`；本机实测 `--no-subagents` 仅适用于新建本地 thread，严禁放 `fork`/`resume` 公共前缀）；
    - `--session <design_id>`：`codex exec -s read-only fork --disable multi_agent --ephemeral --skip-git-repo-check --json <design_id> -`（原生一次性分叉，不污染原会话、免 `/tmp` 锁，JSON 输出 `session_ref: null`）；
    - `--resume-session <ephemeral_id>`：`codex exec -s read-only resume --all --disable multi_agent --skip-git-repo-check --json <ephemeral_id> -`；
    - 外层 JSONL 解析：从 `type == "thread.started"` 提取 `thread_id` 作为 `session_ref`（`--session` 下固定输出 `null`）；提取最后一条 `type == "item.completed"` 且 `item.type == "agent_message"` 的 `item.text`（兼容直接 `message`/`text`）作为最终 Markdown 正文；遇 `type == "turn.failed"` 报 `exit 4`，而 `type == "error"`（如网络抖动 `"Reconnecting... 1/5"`）**仅在 `rc != 0` 或未捕获有效最终 `agent_message` 时**判 `exit 4`。
  - `agy`：
    - 强化 deny：`AGY_DENY_SETTINGS` 补全子代理与工作流逃逸入口，覆盖 `write_file(*)`、`edit_file(*)`、`create_file(*)`、`command(*)`、`run_command(*)`、`mcp_*`、`invoke_subagent(*)`、`run_workflow(*)`、`swarm(*)`、`define_subagent(*)`；
    - Fresh：`agy --mode plan --sandbox --settings <AGY_DENY_SETTINGS> --print-timeout <timeout>s --input-format stream-json --output-format stream-json`（外层 `_run_proc` 超时留 `+5s` 宽限，避免抢在 `agy` 刷出结构化超时 JSON 前 `SIGKILL`）；`--session` / `--resume-session` 前置 `--resume <id>`；跨 worktree 按需追加 `--add-dir <target_wt>`；stdin 统一单行 NDJSON `{"event":"user","message":{"content":<payload>}}\n`；
    - 外层 NDJSON 解析：捕获最后一条 `event == "result"` 对象的 `result`（校验 `is_error is not True` 与 `status == "SUCCESS"`），提取 `conversation_id` 作为 `session_ref`，提取 `response` / `text` / `result` 字符串作为最终 Markdown 正文。
  - **无 `--json-schema` 与精确 `/tmp` 锁范围**：彻底删除 `SCHEMA`、`--json-schema`、`--output-schema` 与临时 schema 文件；固定 `/tmp/spec-flow-arbiter-<uid>/` 安全锁（`O_NOFOLLOW`/`0o700`/禁 `unlink`/仅包裁决子进程）**仅**在原地续接非分叉会话（`agy` 传 `--session`/`--resume-session`，或 `claude`/`codex` 传 `--resume-session`）时启用；Fresh 与 `claude --fork-session` / `codex exec fork` 零锁并发。
- **幂等瞬时重试（最多 1 次，严守安全与锁边界）**：
  - 优先判定硬错（`exit 2` 参数错、鉴权/登录失效、无效标志）一律立即失败不重试；
  - 将可重试信号明确分为两类：① **瞬时传输/限流错误**：仅在 `rc != 0` 或结构化 error envelope 时，用 HTTP/词边界正则（`\bHTTP[/ ]*(?:429|503)\b|\b(?:status|code)["':=\s]*(?:429|503)\b|service unavailable|rate[ -]?limit|too many requests|econnreset|connection reset`）**仅扫 `stderr` 与结构化 error 消息字段（严禁裸扫整段 `stdout`）**；② **超时信号**：`_run_proc` 捕获 `SIGKILL` 超时，**或** `agy` 在 `+5s` 宽限内自行返回结构化 `--print-timeout` 失败（含 `timeout`/`deadline`/`timed out` 状态或 error 字段）；
  - **模式区隔**：Fresh / `fork` / `--preflight` 遇上述①瞬时错误或②任一超时自动退避等待（默认 `2s`，环境变量 `CONSULT_ARBITER_RETRY_BACKOFF` 可覆盖）重试 1 次；原地续接（`--resume-session` / `agy --session`）**严禁对②任一超时（含 `SIGKILL` 超时与 `agy` 结构化 `--print-timeout`）重放**，仅在 `rc != 0` 且命中①明确 503/429/连接重置时在持锁内重试 1 次。
- **原文回评与退出码**：
  - 使用 `gh pr comment` 或 `gh issue comment` 配 `--body-file <tmp>` 贴出 `## [hive-arbiter] ...` 头 + 裁决官完整 Markdown 原文；stdout / `--json` 返回 `ok`、`cli`、`repo`、`pr`、`issue`、`cwd`、`session_ref`、`comment_url`、`markdown`、`rewrite_count`、`rewrite_limit_reached`、`attempts`；
  - 退出码仅 3 个：`0` 正常完成 / `2` 参数·文件·仓名·`--cwd`·互斥标志错（零副作用） / `4` 外部 CLI 或 `gh` 失败、等锁超时、输出为空/非法或回评失败（**永久移除 `exit 3`**）。
- **离线单测注入环境变量**：保留 `CONSULT_ARBITER_{GH,AGY,CLAUDE,CODEX}_BIN`、`CONSULT_ARBITER_LOCK_DIR`，新增 `CONSULT_ARBITER_GIT_BIN` 与 `CONSULT_ARBITER_RETRY_BACKOFF`。
- **适用范围与重开条件**：适用本仓交付期 Hive Mind 裁决工具；若实现超 `440` 行硬上限，或 `S1` 实机验证发现任一目标 CLI 的 `fork` 沙箱降级/跨目录寻址失败，须重开 `JN-5`。

---

## 五、`scripts/wave-ready.py` 冻结契约（`JN-6` 唯一正文）

- **定位与约束**：纯 Python 3 标准库、零外部依赖、零仓库本地状态，**目标 `~230–290` 行、硬上限 `≤ 340` 行**（彻底删除 200+ 行 `# wave-dag` 手写 YAML 解析器与 `VALID_MODES`）。
- **两种运行模式（向后兼容默认查询入口）**：
  1. **默认只读队列查询**：`python3 scripts/wave-ready.py --parent <P> [--repo <owner/repo>] [--cwd <dir>] [--json]`
     - **`cost=1` 压平式 GraphQL 查询（本机实测无须额外 header）**：只读调用 `gh api graphql` 查询 `repository(owner, name).issue(number: $parent)` 的原生 `subIssues(first: 50, after: $cursor)`（支持 `pageInfo { hasNextPage endCursor }` 翻页），单次仅取每张子单的 `number`、`title`、`state`、`stateReason`、`repository { nameWithOwner }`、`comments(last: 50) { pageInfo { hasPreviousPage startCursor } nodes { body createdAt } }` 与 `blockedBy(first: 20) { pageInfo { hasNextPage } nodes { number state stateReason repository { nameWithOwner } } }`（实测 `rateLimit.cost = 1`，较嵌套评论版降耗 52×）；
     - **跨仓隔离与 fail-closed 截断守卫**：
       - 严格比对 `repository.nameWithOwner`（忽略大小写）：跨仓 `subIssue` 报 `exit 4` 拒绝混入本仓任务图；跨仓 `blockedBy` 节点**严禁**匹配本仓 PR/worktree，仅凭其自身 `state`/`stateReason` 判定完成与否，并在 `waiting_on` 中以 `owner/repo#N` 标识防编号碰撞；
       - 仅对少数「同仓、`OPEN` 且不在 `subIssues` 中」的外部 `blockedBy` 节点发起按需批量补查评论，按同一 `DONE`/`PARKED`/`CANCELLED` 规则归类以准确填充 `waiting_on_parked`/`waiting_on_cancelled`；
       - 若任一节点 `blockedBy.pageInfo.hasNextPage == true`（超 20 条阻塞边被截断），**立即 fail-closed 返回 `exit 4`** 防漏掉阻塞边；若某子单 `comments.pageInfo.hasPreviousPage == true` 且末 50 条评论未命中 `[hive-parked]`/`[hive-resume]`，自动按 `startCursor` 前翻该单评论直至命中或到头，杜绝 `[hive-parked]` 在 50+ 条自治评论后滑出窗口悄悄复活；
       - 若父单不存在、GraphQL 报错（权限/平台不支持）返回 `exit 4`；若 `subIssues` 为空返回 `exit 2` 并附清晰提示（禁静默返回假 `queue_drained: true`）。
     - **本地 worktree 与 PR 态融合**：调 `git worktree list --porcelain` 时**强制注入 `LC_ALL=C`**（修复非英文 locale 下 `not a git repository` 匹配失效缺陷），结合 `gh pr list`（`open` 与 `merged`，匹配 `issue/<N>` 与 `关联 issue：#N`，忽略合入 `issue/*` 的中间 PR）判定每张子单状态（`CANCELLED`/`DONE`/`PARKED`/`RUNNING`/`READY_TO_SPAWN`/`BLOCKED`），保留同仓循环依赖 DFS 检测返回 `exit 2`；
     - 每条任务结构精简为 `{ "id": <int>, "title": <str>, "blocked_by": [<int|str>, ...] }`（同仓为 `int`，跨仓为 `"owner/repo#N"`；**无 `wave`/`mode`/`contract` 冗余字段**），按 `id` 稳定排序；输出 `queue_drained: len(ready_to_spawn) == 0 and len(running) == 0`。
  2. **拆单挂载子命令**：`python3 scripts/wave-ready.py link --parent <P> --child <C> [--blocked-by <B1,B2,...>] [--repo <owner/repo>] [--cwd <dir>] [--json]`
     - **参数校验与去重**：校验 `P`、`C` 及全部 `--blocked-by` 段均为正整数（禁空段）、去重保序，禁止 `C == P`、`C in blocked_by` 及 **`P in blocked_by`**（子单被父单阻塞形成死锁），违规返 `exit 2`；
     - **前置只读预检（废除 `"already"` 子串吞错）**：单次只读 GraphQL 查询 `#P`、`#C` 与全部前置的节点 `id`，同时读取 `#C` 现有 `parent { number repository { nameWithOwner } }` 与 `blockedBy(first: 100) { pageInfo { hasNextPage } nodes { number repository { nameWithOwner } } }`；任一目标返回 `null`（不存在或误传 PR 号）报 `exit 4`；若 `#C` 已挂于**其他父单 `#Q != #P`**（或外仓父单），**立即报 `exit 2` 拒绝**；若 `#C` `blockedBy.hasNextPage == true` 报 `exit 4`；
     - **原子发布顺序（先阻塞、后父子）**：仅对尚缺失的前置边依次执行 `addBlockedBy(input: { issueId: $childId, blockingIssueId: $blockerId })`，全部落盘后再按需（若 `#C` 尚未挂于同仓 `#P`）执行 `addSubIssue(input: { issueId: $parentId, subIssueId: $childId })` 作为发布边，防止半写失败向活跃父单暴露无阻塞子单；返回结构化结果（`ok`、`parent`、`child`、`added_blocked_by`、`skipped_blocked_by`、`sub_issue_added`）。
- **环境变量注入（离线单测）**：保留 `WAVE_READY_GH_BIN`、`WAVE_READY_GIT_BIN`。
- **退出码**：`0` 正常 / `2` 参数·循环依赖·父单无子单·跨父单冲突错 / `4` `gh`·GraphQL·截断·目标不存在·`git` 外部错。
- **适用范围与重开条件**：适用 GitHub 托管仓库多单父子图查询与挂载；若单单真实 `blockedBy` 常态超 20 条需分页支持或需一等支持非 GitHub 平台，重开 `JN-6`。

---

## 六、可推翻的具体例子

1. **例 1（工蜂直调 JIT 裁决 + 自动 `--cwd` + 强绑定 PR 探测 + 幂等重试 + 趁热 `--resume-session`，`JN-1`/`JN-5`）**：
   - 并行子单 `#115` 的热工蜂在 `../wt/issue-115`（分支 `issue/115`，尚未建 PR）遇到跨级补发口径疑义，先自查代码与冻结 spec，把客观事实与入口坐标写入 `/tmp/q115.md`（不喂保守选项），直接执行 `python3 scripts/consult-arbiter.py --cli agy --issue 115 --spec-file docs/specs/points.md --question-file /tmp/q115.md --json`。
   - 脚本验证 `issue/115` 无匹配开放 PR → 自动锁定贴评 Issue `#115`；`--cwd` 自动落在该工蜂 worktree；`--spec-file` 相对 `effective_cwd` 归一化；stdin 只递极短坐标卡（含本地 `git diff --stat`）+ `/tmp/q115.md`（零 20KB diff 预装、零备忘录、零 `--json-schema`）；首次调用 stderr 报 `HTTP 503 Service Unavailable` 且 `rc != 0`，Fresh 模式自动退避重试 1 次成功，拿到干净 Markdown 治本裁决与短命 `session_ref: conv-tmp-115`，原文经 `--body-file` 贴评 `#115` 后返回工蜂。若裁决官追问 1 个字段，工蜂传 `--resume-session conv-tmp-115` 只补该字段（吃 Prompt Cache），1 轮收口后直接写码。主控全程零传话、不挡 `#118` 并行推进。
   - **可推翻点**：若脚本在未开 PR 时报错缺 `--pr`、在 `issue/113` 分支传 `--issue 115` 却错贴到 `#113` 的 PR、把整份 `points.md` 塞进 stdin、传 `--json-schema`、用 `stdout` 里 `"input_tokens": 5031` 误触发重试，或给无 shell 沙箱输出不可执行的 `gh pr diff` 假指针，即推翻本实现。
2. **例 2（`cost=1` 原生 `subIssues`/`blockedBy` 流式解锁 + 原子 `link` + 单内自治 + Park-and-Drain，`JN-2`/`JN-3`/`JN-6`）**：
   - D3 建单时跑 `scripts/wave-ready.py link --parent 112 --child 116 --blocked-by 114`：脚本先预检 `#116` 无冲突父单，先写 `addBlockedBy(#116 ← #114)` 再写 `addSubIssue(#112 → #116)` 原子发布（父单正文无 `# wave-dag` YAML、无 PR 分拣表，仅链冻结 spec 切分表）。
   - 开局主控先跑 1 次 `--preflight`（`15s`，`claude`/`codex` 不落盘会话），再调 `scripts/wave-ready.py --parent 112 --json`（单次 `cost=1`，不自测本地 PG）直接并发派单。`#114` 合入后再次查询，GraphQL 见 `#114` 已关、`#116` 的 `blockedBy` 清零，立出 `READY_TO_SPAWN: [#116]`。
   - `#116` 工蜂领到 6 行 Brief（锚定原生 `blockedBy`，无 `mode` 字段），见并行后端 `#113` 未合不假停工，凭冻结契约 + Mock 自足验证，自主在 `#116` **只追加**验证评论并开 PR（写 `关联 issue：#116`，禁 `Closes`，禁碰父单 `#112` 与标签/控制态），仅向主控回传极简结构化短回执。此时 `#115` 缺外部运营事实，主控仅在 `#115` 贴 `[hive-parked]`，见 `queue_drained == false` 继续推完 `#116` 与 `#118`，抽干后一次汇总交卷。
   - **可推翻点**：若 `wave-ready.py` 单次烧 52 点配额、运行期出现 `gh issue edit 112` 改 PR 分拣表、工蜂改父单或写 `[hive-parked]`、主控钻进 `issue-116` worktree 翻日志微操，或 `#116` 因 `#113` 未合假停工，即推翻本实现。
3. **例 3（三轴风险选档 + 1 审 1 新分身 + 代码 PR 去文档八股 + R2 提前交裁决官，`JN-4`/`JN-1`）**：
   - `#116`（常规前端 Mock 页面，三轴均低危）开 PR 后，主控按三轴在宪章内选 R1 `light`（1 名全新只读分身，兼查子单验收/契约符合 + 对抗找 bug，不输出文档治理四段表、默认只读不重跑全量测试套件），审完贴评即销毁，仅向主控回传极简短回执。
   - `#113`（涉积分账本，命中资金高危轴）R1 选 `heavy`（2 名全新分身，代码 Lane A 同样免输出文档四段表）报 1 处老单混合退分阻断；热工蜂修完后，主控按 R2 恒默认 `light` 派 **1 名全新干净分身**（严禁唤醒旧 R1 分身）仅审「上轮阻断项 + `prev_head..new_head` 增量 diff」。若 R2 发现同一核心缺陷返修后仍未闭合，主控不必傻撞 R3，直接交裁决官按治本最优解拍板局部重画，新 epoch `R1` 按三轴重评并派全新分身全量独立审核；合前 5 核第 ② 核同时确认最新 `[hive-arbiter]` 评论无未走 D3/人工确认的冻结 spec 变更或免审建议。
   - **可推翻点**：若 R2 复用旧 R1 审核分身、代码 PR 强行输出文档四段大表、人机逐闸未点选即自动审、常规低危前端 PR 默认拉 2 路 `heavy`，或 R2 同错未闭仍空跑 R3，即推翻本实现。

---

## 七、并行切分表与验收标准（派生视图 · `N=3` + 1 跟踪父单）

> **D2 体量复核与四项阻断自查**（依 [split-planning.md](../../../references/25-standards/split-planning.md) §一–§三）：
> ① **单归属唯一**：下表全部文件/glob 每项唯一归属 `S1`/`S2`/`S3` 之一，零重叠；② **同波写入面真互斥**：Wave 1 `S1 // S2` 写入路径完全正交（`scripts/*consult-arbiter*` vs `scripts/*wave-ready*`），Wave 2 仅 `S3` 独占全部规则/元数据/README/Eval/ADR/manifest 路径；③ **单内自足验收闭环**：每单凭本单写入路径与已合前置即可独立证真直合，且 `S3` 明确由 `Orchestrator` 执行（遵守三角色隔离，严禁把 `spec-governance`/`hive-delivery`/`manifest.json` 派给工蜂）；④ **Wave 0 供给完备**：`S1` 与 `S2` 零共享依赖，无需 Wave 0 底座。**自举过渡**：D3 建单即经 `gh api graphql` 挂接 `S1`/`S2`/`S3` 原生 `subIssues` + `blockedBy`，`S1`/`S2` 合入后紧接推进 `S3` 收敛主干过渡窗；共享 spec 延迟归档由跟踪父单收口 PR 完成。

| 子单 | 波次 / 执行角色 | 前置（原生 `blockedBy`） | 独占写入路径（真实路径） | 对应依据 | 单内自足验收标准（`AC-1`–`AC-3`） |
|---|---|---|---|---|---|
| **`S1`**（重构 `consult-arbiter.py`） | Wave 1 · `Execution Worker` | 无 | `scripts/consult-arbiter.py`、`scripts/test-consult-arbiter.py` | `JN-1`、`JN-5` | **`AC-1`**：行数 `≤ 440`；删 `--memo-file`/`--include-diff`/`--json-schema`/`exit 3`；离线单测 `python3 scripts/test-consult-arbiter.py` 全绿（覆盖强绑定 PR 探测防跨单误贴、自动定位同仓非 Fork worktree 与 `--dry-run` 零远端、主仓根 `main_root` 解析与 `--session` 一次性分叉 `--add-dir`、常态 JIT 坐标卡 + 无 worktree 兜底摘要、`--spec-file` 优先重映射 `effective_cwd`、跨 PR 围栏安全重画计数、3 CLI 强化 deny 与 `codex` Fresh `--no-subagents` / `fork --ephemeral`·`resume` `--disable multi_agent`、纯文本与 `session_ref` 提取、`codex` 重连 `error` 不误杀、`15s` `--preflight` 无残留会话（`claude`/`codex`）、`agy` 结构化 `--print-timeout` 与 `SIGKILL` 超时分模式重试策略与 `stdout` 数字防误判、精确 `/tmp` 锁与 `killpg`）；本机实测 3 CLI `--dry-run`、至少 1 个可用 CLI `--preflight` 及 `codex exec -s read-only fork --disable multi_agent --ephemeral` / 跨 worktree `--session` 行为核验通过 |
| **`S2`**（重构 `wave-ready.py`） | Wave 1 · `Execution Worker` | 无 | `scripts/wave-ready.py`、`scripts/test-wave-ready.py` | `JN-2`、`JN-6` | **`AC-2`**：行数 `≤ 340`；彻底删除 `# wave-dag` 手写 YAML 解析器与 `VALID_MODES`；离线单测 `python3 scripts/test-wave-ready.py` 全绿（覆盖 `cost=1` 压平式 GraphQL `subIssues`/`blockedBy` 翻页、同仓外部前置补查与 `waiting_on_parked`/`waiting_on_cancelled`、跨仓 `repository` 隔离防编号碰撞、`blockedBy.hasNextPage` fail-closed `exit 4`、`comments.hasPreviousPage` 前翻防 `[hive-parked]` 滑出窗口、循环依赖与空子单 `exit 2`、`LC_ALL=C` 非英文 locale worktree 探测、及 `link` 子命令先 `addBlockedBy` 后 `addSubIssue` 原子顺序、跨父单冲突 `exit 2`、禁 `P in blocked_by`、去重与 `null` 目标 `exit 4`）；对本仓只读实测 `gh api graphql` 确认 `cost=1` 与错误诊断通过 |
| **`S3`**（全仓规则、门禁、README、10 条 Eval、案例、4 份旧 ADR 互链与组件 3 清单） | Wave 2 · **`Orchestrator` 直接主导**（禁派受隔离工蜂写元治理与 `manifest.json`） | `S1`、`S2` | `references/15-records.md`、`references/20-decisions.md`、`references/25-standards/{hive-delivery,parent-issue,split-planning,review-contract,spec-governance,release}.md`、`references/30-playbooks/issue.md`、`scripts/specflow_meta.py`、`scripts/test-check-docs.py`、`README.md`、`README.zh-CN.md`、`evals/README.md`、`evals/scenarios/{15,17,18,20,21,31,32,33,35,37}-*.json`、`scripts/test-run-eval.py`、`references/40-cases/2026-12-22-hive-v3-jit-and-native-graph-postmortem.md`、`references/40-cases/INDEX.md`、`references/README.md`、`docs/decisions/{README.md,2026-12-18-hive-mind-and-role-context-isolation.md,2026-12-21-hive-delivery-and-thin-control-plane.md,2026-12-21-stateless-hive-delivery.md,2026-12-21-hive-v3-streamline-and-wave-dag.md,2026-12-22-hive-v3-jit-and-native-graph.md}`、`docs/changes/2026-12-22-hive-v3-jit-and-native-graph/manifest.json` | `JN-1`–`JN-4`、`JN-7` | **`AC-3`**：① `references/00-constitution.md` 零改动；② `bash scripts/check-docs.sh` 绿，全部非 L0 规则文件 `< 90%` 预算（`split-planning.md < 4,400`、`review-contract.md < 4,450`）且单行可见 `≤ 220` 字，双语 README `12/12` 节标记一一对应；③ `python3 scripts/test-check-docs.py`（含 `5e–5h`）、`python3 scripts/run-eval.py --validate`（37 场景全锚点绿）、`python3 scripts/test-run-eval.py`（含 `Eval 37` 三重长度偏置断言）、`python3 scripts/test-check-change.py`、`python3 scripts/test-adopt.py` 全绿；④ 4 份旧 ADR 原正文零改写、顶部部分取代互链齐备、新 ADR 切 `生效中`；⑤ **两段组件 3 门禁**：`D4 ①a` 送审前统筹者产出 `--draft` manifest 跑绿且实跑 `git grep` 确认 `scripts/` 与 `evals/scenarios/` 零未授权退役词残留（避误伤 `adopt.py`）；`D4 ②` 合前统筹者单交 `manifest-only` 尾提交跑正式 `check-change.py` 绿 |

---

## 八、方案期蜂群盲审打靶追踪表

- **切面覆盖与排除声明**：零历史上下文并发只读 `Critic` 盲审打靶（`2` 名分身，互不可见，零起草聊天历史，未进正式审） · **覆盖切面**：① 架构与边界/数据归属、③ 并发/状态/权限安全与重试幂等（`Critic 1`）、④ 防腐与结构一致/预算/行宽/锚点/Eval/拆分阻断（`Critic 2`） · **排除切面**：② 性能与量级/资源瓶颈（排除理由：纯本机单开发者 CLI 辅助脚本与 Markdown 规则仓，无高并发服务端量级或数据库吞吐瓶颈；仅涉 GitHub GraphQL 配额点数与 CLI 超时/重试，已并入切面 ①/③ 实测核查） · **三出口计数**：`本期改 16` / `砍/简 0` / `暂不做 0` · **未进正式审**。

| 编号 | 视角 | 问题本质（原始发现摘要） | 依据 | 三出口处置 | 落点 / 收敛结果 |
|---|---|---|---|---|---|
| `C1-1` | 切面①/③ | 3 家只读沙箱 CLI 均无 shell 或断网，无 worktree 退回 `gh pr diff` 指针物理不可执行且常态无变更索引易致盲 | `spec:122,125,131,136,141`、`consult-arbiter.py:21` | `本期改` | `JN-1`/`JN-5`：常态命中 worktree 给 `git diff --stat` 变更清单供只读文件工具自查；无本机 worktree/Fork PR 兜底由脚本拉取过滤 lockfile 受控 diff 摘要（消灭死命令指针） |
| `C1-2` | 切面①/③ | PR 自动探测缺 `--issue` 绑定会跨单误贴评；主干调 `--issue` 漏探 PR/worktree；`--pr` 切 `--cwd` 未排 Fork PR 与 HEAD 漂移且 `--spec-file` 相对路径错位 | `spec:121,124,125` | `本期改` | `JN-1`/`JN-5`：PR 探测强绑定 `issue/<N>` 或正文非围栏 `关联 issue：#N`；主干调 `--issue` 同查 `head=issue/<N>` 与本地 worktree；`--pr` 先验 `isCrossRepository==false` 并写 `local_head`/`pr_head_oid`/脏态；`--spec-file` 按 `effective_cwd` 归一化 |
| `C1-3` | 切面①/③ | 原地续接超时重放非幂等、裸扫 `stdout` 易把 token 数误判 `503`/`429`、锁与重试边界未定、`--preflight 5s` 过短且落垃圾会话、`agy` 超时竞态、`codex` 重连 `error` 误杀 | `spec:120,131,136,139,141,144-145`、`consult-arbiter.py:119,378` | `本期改` | `JN-1`/`JN-5`：Fresh/`fork`/`--preflight` 幂等重试 1 次、原地续接禁超时盲重放；仅 `rc!=0` 用 HTTP/词边界正则扫 `stderr` 与结构化 error；`--preflight` 默认 `15s` 且加 `--no-session-persistence`/`--ephemeral`；`agy` 外层超时 `+5s`；`codex` 仅 `turn.failed` 或无有效正文才判 `error` 败 |
| `C1-4` | 切面①/③ | `agy` 漏封 `invoke_subagent`/`run_workflow`/`swarm`/`define_subagent`、`codex` 未加 `--no-subagents`；跨 worktree `--cwd` 搭配 `--session` 寻址与 `codex fork` 只读覆盖未实证 | `consult-arbiter.py:21`、`codex`/`claude` 本机实测 | `本期改` | `JN-5`/`AC-1`：补全 `AGY_DENY_SETTINGS` 与 `codex --no-subagents`；`--session` 跨 worktree 保持原仓根并传 `claude`/`agy` `--add-dir <target_wt>`；将 `codex exec -s read-only fork` 与跨目录 `--session` 列为 `S1` `AC-1` 必测实机项与重开条件 |
| `C1-5` | 切面①/③ | 嵌套 GraphQL 单次烧 52 点配额（实测 `cost=52`）；缺 `repository` 隔离会错把外仓阻塞单配成本仓 PR；缺 `blockedBy` 截断与 `comments` 50 条滑窗防护 | `spec:159,161-163`、GitHub GraphQL `#263` 实测 | `本期改` | `JN-6`：压平主查询降至实测 `cost=1`（降耗 52×）；同仓外部前置按需补查；加 `repository.nameWithOwner` 跨仓隔离与 `owner/repo#N` 标识；`blockedBy.hasNextPage` fail-closed `exit 4`，`comments.hasPreviousPage` 未命中标记自动前翻 |
| `C1-6` | 切面①/③ | `link` 先 `addSubIssue` 后 `addBlockedBy` 存在半写抢跑竞态；用 `"already"` 子串吞错会吞掉跨父单冲突；漏禁 `P in blocked_by` 与 `null` 目标诊断 | `spec:166-168`、GraphQL `__type` 实测 | `本期改` | `JN-6`：前置只读预检 `#C` 现有 `parent` 与 `blockedBy`（废 `"already"` 吞错，已属他父单 `exit 2` 拒绝）；翻转写入顺序为先全量 `addBlockedBy` 后 `addSubIssue` 原子发布；补禁 `P in blocked_by`、去重与 `null` 返 `exit 4` |
| `C1-7` | 切面④ | 漏改 `release.md` 与 `Eval 32`/`33`、`15-records.md` 标题锚点与退役词冲突、`split-planning.md`/`review-contract.md` 逼近 90% 预算 | `release.md:33`、`evals/32,33`、`15-records:29`、字数实测 | `本期改` | 归并入 `JN-7`/`S3` 全量补齐（具体见 `C2-1`/`C2-3`/`C2-4`/`C2-5` 落盘项） |
| `C1-8` | 切面①/④ | 删 `exit 3` 后合前 5 核 ② 与工蜂停工缺替代判据；「单内自治」缺标签/`[hive-*]` 控制态归属；`[代码]` 轻/重审与 `review-contract §六` 模板衔接未定 | `hive-delivery:34,41`、`parent-issue:28`、`review-contract:12,59,70-91` | `本期改` | `JN-1`/`JN-3`/`JN-4`/`JN-7`：改写合前 5 核 ② 与 `Worker Brief` 停工口径；锁死单内自治仅授 `#N` 只追加评论与开 PR（标签/`D0`/`[hive-*]` 归主控独占）；明确 `review-contract §一/§五/§六` 代码模板分工 |
| `C2-1` | 切面④ | `S3` 漏列 `release.md:33` 及 `references/README.md:13`、`issue.md:31,35`，致发版核齐真空且撞组件 3 扫描红灯 | `release.md:33`、`parent-issue:32`、`references/README:13`、`issue:31,35` | `本期改` | `JN-2`/`JN-7`/`S3`：补入 `release.md`（改按原生 `subIssues` + PR 元数据核齐防搭车）并列全 `references/README:13` 与 `issue.md:31,35` |
| `C2-2` | 切面④ | ADR 取代链遗漏现行直接 owner `ADR-20261218`（`HM-4.2`/`HM-4.3`）与 `ADR-20261221`（`HD-1.3`/`HD-3.3`），致反向冲突②并撞 `scan 1` 红灯 | `2026-12-18-adr:73-76`、`2026-12-21-adr:35,62`、`check-change.py:597-602` | `本期改` | `ADR-20261222`/`JN-7`/`S3`：取代链扩至全部 4 份旧 ADR，顶部同提交互链、旧正文零改写，并入 `scan 1` `allow[]` |
| `C2-3` | 切面④ | `parent-issue §二`（被 8 条 Eval 锁定）与 `15-records §三`（被 2 条 Eval 锁定）标题锚点与退役词冲突；`OWNER_CHECKS` 留「或」未拍板歧义 | `parent-issue:12`、`15-records:29`、`spec:67`、`run-eval.py` | `本期改` | `JN-7`：锁定 `OWNER_CHECKS["15-records"]` 为 `"原生关联"` 并改 `15-records §三` 标题与 `Eval 21/31` 锚点；保留 `parent-issue §二` 标题保活 8 锚点，`scan 1` 精准扫 `PR 分拣表\|父单分拣表` |
| `C2-4` | 切面④ | 漏列 `Eval 33`/`20`/`32`/`17`、`test-check-docs 5h`、`Eval 35` 枚举与 `Eval 37` 三重长度偏置护栏；删父单块 ② 表后三类前置归属悬空；裸扫 `备忘录` 误伤 `adopt.py` | `evals/17,20,32,33,35,37`、`test-check-docs:433-450`、`adopt.py:45` | `本期改` | `JN-2`/`JN-7`/`S3`：Eval 同步集扩至 10 条并补 `5h` 与全部护栏；明示开工阻塞归原生 `blockedBy`、波次/路径/合入发布前置归冻结 spec 切分表；退役正则精确限定 `原设计意图备忘录\|--memo-file\|memo_ref` |
| `C2-5` | 切面④ | `split-planning.md`（`89.5%` 仅余 24 字）与 `review-contract.md`（`86.7%`、`L60` 仅余 2 字行宽）极易击穿 `< 90%` / `≤ 220` 硬前提 | `check_docs.py` 字数与行宽实测 | `本期改` | `JN-7`/`AC-3`：显式指定两文件先删后增减法位点与长行拆分计划，验收硬卡 `split-planning < 4,400`、`review-contract < 4,450` 与全行 `≤ 220` |
| `C2-6` | 切面④ | `hive-delivery` 与 `review-contract` 双写三轴选档；`§六` 模板未对齐；人机「默认不审」与 `R1 默认 light` 口径未区隔；合前 5 核 ② 缺替代判据 | `review-contract:3,7,12,75-90`、`specflow_meta:207`、`hive-delivery:41` | `本期改` | `JN-4`/`JN-7`：三轴选档唯一正文锁 `review-contract.md`（`hive-delivery` 只留指针）；区分逐闸卡片推荐 vs 宪章默认；对齐 `§一`/`§六` 并守 `已拍板决定不复审`；写实合前 5 核 ② 判据 |
| `C2-7` | 切面④ | `S3` 让工蜂写元治理与 `manifest.json` 违背三角色隔离且 `AC-3 ⑤` 正式绿在送审前不可满足；Wave 1 先合主干有自举断链风险；`S3` 漏列 7+ 文件 | `AGENTS.md` 第 4 条、`change-protocol:4`、`check-change:709`、`eval-30` | `本期改` | `JN-7`/`§七`：明确 `S3` 由 `Orchestrator` 直接主导、拆 `AC-3 ⑤` 为 `D4 ①a` `--draft` + `D4 ②` `manifest-only` 两段门禁；D3 建单即挂原生 `subIssues`/`blockedBy` 保障 `S2→S3` 自举；补齐全部 `S3` 路径 |
| `C2-8` | 切面①/④ | `JN-5` `:125` 漏 `--dry-run` 守卫且 `:128` 漏保仅 `--pr` 跨 PR `关联 issue` 围栏安全重画计数；`JN-6` 缺 GraphQL header 实证、外部前置归类与去重/`null` 退出码 | `spec:121,125,128,159-168`、`consult-arbiter:206-211`、`wave-ready:384-431` | `本期改` | `JN-5`/`JN-6`：补 `:125` 非 `--dry-run` 守卫与跨 PR 围栏安全重画计数；实测确认 GraphQL 无须额外 header；明确同仓外部前置归类、去重与 `null` 报 `exit 4` |
