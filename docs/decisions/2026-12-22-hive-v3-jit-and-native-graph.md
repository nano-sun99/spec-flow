# ADR-20261222-hive-v3-jit-and-native-graph · Hive Mind v3 二次大减法：JIT 指针裁决、GitHub 原生任务图、单内自治与风险分层审核

- **ID**：`ADR-20261222-hive-v3-jit-and-native-graph`
- **状态**：生效中（部分取代；2026-12-22 经用户逐项拍板并松绑 6 类架构决定 `1A–6A` 与 D1–D3 冻结，随 `#269` 同组件 3 manifest 原子生效，并已完成下方 4 份既有 ADR 顶部部分取代互链及 [README](README.md) 登记；`JN-4` 审核选档/纯文档表格式/审前打包条款及 `JN-6` `wave-ready.py` 并发槽位与行数上限条款已由 [ADR-20261225-unified-review-engine-and-slim-delivery](2026-12-25-unified-review-engine-and-slim-delivery.md) 部分取代，本文件历史正文零改写）
- **日期**：2026-12-22
- **关联规格**：[2026-12-22-hive-v3-jit-and-native-graph.md](../specs/archive/2026-12-22-hive-v3-jit-and-native-graph.md)
- **决策人**：用户（2026-12-22 逐条复盘 `taoxi-oa #112` 6 类实战问题，依次拍板 `1A–1E`、`2A–2D`、`3A–3B`、`4A–4C`、`5A–5B`、`6A`，同意 2 处松绑并点选 D1「确认计划」）
- **适用范围**：`spec-flow` 交付期 Hive Mind 裁决官对接协议与纯 Markdown 直答、GitHub 原生 `subIssues`/`blockedBy` 任务图与 PR 元数据真相源、工蜂单内自治与主控禁入工地、三轴风险选档与 1 审 1 新分身审核收敛
- **取代关系**：部分取代以下 4 份现行 ADR（旧 ADR 历史正文均保持零改写）：
  - 部分取代 [ADR-20261221-hive-v3-streamline](2026-12-21-hive-v3-streamline-and-wave-dag.md) 中：
    - `SL-1.2`（强制《1 页原设计意图备忘录》与 `--memo-file`）；
    - `SL-1.3`（工具机检 `exit 3` 与单轮 `≤ 2` 次硬数字，改为纯 Markdown 直答 + 默认 1 轮终裁/连续追问无解熔断大原则）；
    - `SL-2.1`（主控「①按 `wave-dag` 并发发车」改为原生 `subIssues`/`blockedBy` 并发发车）与 `SL-2.4`（原「资金/权限/安全/迁移四高危域管 R1、R2/R3 跨多模块返修升 `heavy`」升级为三轴风险选档且 R2/R3 仅复核一律默认 `light`、仅 `epoch >= 1 R1` 按三轴重评）；
    - `SL-3`（父单内嵌 `# wave-dag` YAML、`mode: real|contract_mock|integration` 枚举与 200+ 行手写 YAML 解析器，改为 GitHub 原生 `subIssues` + `blockedBy` GraphQL 查询）。
    - **继续保留**：`L0-7` 宪章内裁决官按治本最优解拍板例外、工蜂直连裁决官、极轻主控、Park-and-Drain 不熄火、父/单单宪章统一、R2/R3 仅复核恒默认 `light`、并行子单凭冻结契约+Mock 先行防假停工。
  - 部分取代 [ADR-20261221-stateless-hive-delivery](2026-12-21-stateless-hive-delivery.md) 中：
    - `SH-2.2` / `SH-3.1` / `SH-3.4` 与关联归档规格 `SH-4` 中残留的 `--json-schema` 假机检套娃（含 `recommends_waive_review` / `requires_spec_change_or_adr` 自勾布尔、`exit 3` 退出码、`[红线拦截·已阻断]` 机检标记与嵌套拆包）、搬家车式 20KB diff / 评论预装及 `codex exec resume`（升级为原生 `codex exec fork --ephemeral`）；
    - `SH-3.3` 中对 `codex --session` 加 `/tmp` 文件锁条款（`/tmp` 锁集合收敛为仅原地续接非分叉会话：`agy` 传 `--session`/`--resume-session` 或 `claude`/`codex` 传 `--resume-session`，`codex --session` 改 `fork --ephemeral` 零锁并发）。
    - **继续保留**：`SH-1` 零本地状态机与 Git + GitHub 唯一真相源、裁决官三条硬禁令与原文必回评、重画新基线全量重新独立审核与 `[hive-rewrite]` 跨 PR 去重计数、以及合前只读 5 核。
  - 部分取代 [ADR-20261221](2026-12-21-hive-delivery-and-thin-control-plane.md) 中：
    - `HD-1.3` 中「双向挂载、单写者黑板」表述与 `HD-3.3` 中机检红线拦截标记表述（改按本 ADR `JN-1`/`JN-2`/`JN-3` 归口；`L0-5` 宪章例外与核心骨头持续有效）。
  - 部分取代 [ADR-20261218](2026-12-18-hive-mind-and-role-context-isolation.md) 中：
    - `HM-3.2` 中 `Execution Worker Brief` 第 4/5 要素「单写者」与「停等统筹者完成双向挂载」条款（改为单内自治与停等 D4）；
    - `HM-4.1` 中 `§三` 标题「PR 双向挂载」措辞（改为「PR 原生关联」，连续 4 节结构继续保留）；
    - `HM-4.2` 中「子单交接区全部由 `Orchestrator` 单写者回写、运行期手改子单 PR 表与父单分拣表及 `D4 ①a` 前双向挂载」条款，以及 `HM-4.3` 中对应 `OWNER_CHECKS` 守卫词 `"双向挂载"` / `"单写者"`（改为单内自治/跨单隔离与原生 PR 关联；**继续保留** `HM-4.1` 连续 4 节结构、`HM-4.2` Wave 多选派工、`HM-4.3` `"Wave"` 守卫词、三角色上下文隔离及方案期蜂群盲审打靶）。

---

## 背景

2026-12-21 对 `taoxi-project/taoxi-oa#112`（7 张子单、2 小时 51 分钟、1,560 次主控命令、5 次主控压缩、2.93 亿 Token、合入 3/7）完整会话及 14 个子 Agent 日志做全量取证后，对照已合入的 PR #265 核出 6 层尚未根治的摩擦与假折衷：

1. **裁决官对接存在搬家车预装、假机检套娃与工作目录错位**：PR #265 引入了强制《1 页设计意图备忘录》（文档税与双份设计漂移风险），保留了旧版 `--json-schema` 两个自勾违规布尔与 70+ 行跨 CLI 嵌套拆包，且从主仓调用未自动定位目标分支 worktree 导致裁决官看错旧 `main` 代码；`agy` 遇瞬时 `503` 无退避重试且缺少发车前探活。
2. **双账本残留于 Markdown 表格与 `# wave-dag` YAML**：`parent-issue.md`、`15-records.md` 与 `release.md` 仍依赖运行期 `gh issue edit` 手改父单「PR 分拣表」与子单「PR 表」，并在父单块 ② 双写自然语言依赖表与 `# wave-dag` YAML（养了 479 行 `wave-ready.py` 中的 200+ 行手写解析器）；而本机实测 `gh api graphql` 已无需额外 header 即原生支持 GitHub `subIssues` + `blockedBy`。
3. **主控被「子单代写」与「长回传/入工地微操」拖垮**：旧规禁止工蜂写自己子单（全推给主控代写），且未约束工蜂/审核回传主控体量与主控钻工蜂 worktree 翻码微操（单次会话 148 次）。
4. **审核全开 `heavy` 且跨轮复用分身直接引爆上下文**：旧规「唤醒旧分身亦属新派审」误导主控跨轮复用 9 个审核分身（`turns=2`），直接诱发全部 5 次审核压缩；普通子单 R1 缺默认档位致无脑双路 `heavy`；`[代码]` PR 强套 Lane A 文档治理四段大表；R2 修不动仍傻撞 R3。
5. **僵化微条款违背 V3 初衷**：人工调度顺滑的核心是「极轻大脑 + 把 AI 当可信任的好同事」，继续叠死数字与机械套娃只会重蹈补丁跑步机覆辙。

---

## 决定正文

> 以下 `JN-1`–`JN-4` 为本 ADR 承载的 4 条跨任务长期架构决定**唯一正文**；`scripts/consult-arbiter.py` 与 `scripts/wave-ready.py` 冻结工具契约唯一归属关联规格 `§四`（`JN-5`）与 `§五`（`JN-6`），仓内规则/门禁/Eval/案例同步与 `N=3` 并行切分归属关联规格 `§2.2`（`JN-7`）。

### `JN-1` JIT 指针裁决、纯 Markdown 直答与零本地信箱

1. **默认 Fresh + 彻底砍除强制 1 页备忘录**：默认每次咨询拉起干净无状态裁决实例，权威输入固定为「冻结 spec + 实时代码」；彻底废除 `spec-governance.md` 中强制 `## 原设计意图备忘录` 与 `--memo-file`。可选 `--session <design_id>` 仅作一次性只读分叉逃生口，`claude` 配 `--fork-session --no-session-persistence`、`codex` 改用原生 `codex exec fork --ephemeral`（不污染原设计会话，亦不产生跨目录不可续接的孤儿会话）。
2. **纯正 JIT Pointers + 自动切对 `--cwd`（严禁常态搬家车预装）**：常态（本机已有目标 worktree）彻底取消预塞 20KB diff、整份 spec 全文或历史评论全文——工蜂直调默认落自身 worktree，主控按同仓非 Fork 分支自动定位本机 worktree 切 `--cwd`（`--session` 跨目录逃生口以主仓根 `main_root` 启动并配只读目录挂载），起手只递极短坐标指针卡与工蜂客观问题单，由裁决官凭只读文件工具自主通盘查源码与冻结 spec；**仅本机无对应 worktree（或跨仓 Fork PR）这一罕见兜底情形**，为避免只读无 shell 沙箱内出现死命令指针，由脚本自行只读拉取过滤 lockfile 的受控 diff 摘要塞入不可信块，绝不向无 shell 裁决官递不可执行的 `gh pr diff` 命令。
3. **自动探测 PR/Issue、探活、幂等单次重试与纯 Markdown 直答**：
   - 未显式传 `--pr` 时仅在当前分支为 `issue/<N>` 或开放 PR 正文非围栏行含 `关联 issue：#N` 时自动锁定回评该 PR，否则直贴 `--issue`（消灭强推 WIP Draft PR 且防跨单误贴评）；
   - `agy` 统一双向 `stream-json`，开局发车前支持 1 次轻量 `--preflight` 探活（默认 `15s`，`claude`/`codex` 不落盘垃圾会话、`agy` 因无原生 ephemeral 标志除外），非原地写模式（Fresh / `fork` / `--preflight`）遇明确瞬时传输/限流错误或超时自动退避重试 1 次（鉴权/参数硬错立即报出，原地续接禁任何超时盲重放）；
   - **彻底砍除 `--json-schema` 假机检套娃**（删 `SCHEMA`、自勾布尔 `recommends_waive_review` / `requires_spec_change_or_adr`、`exit 3` 工具机检、`[红线拦截·已阻断]` 与嵌套拆包），回归三家 CLI 干净 Markdown 原文直答与 `--body-file` 完整回评；免审与改冻结 spec 红线由 `L0-5`、工蜂读评停工规则与合前只读 5 核守底（合前第 ② 核明确校验最新 `[hive-arbiter]` 评论无未走 D3/人工确认的冻结 spec 变更、免审建议或待决项）。
4. **零本地信箱 + 议题专属短命原生 `--resume-session` + 防锚定大原则**：
   - 严禁自建 `/tmp` 本地文件信箱、`roster.json` 或跨 CLI Hook 胶水（同构原生协作按宿主原生能力使用），一切结论回评 GitHub；
   - 脚本回吐当次短命原生会话标识（`claude` `session_id` / `codex` `thread_id` / `agy` `conversation_id`，绝不跨子单共享），仅极少数趁热追问传 `--resume-session` 只发新增事实（利用 Prompt Cache），放凉或大改则不传直接 Fresh；
   - **防锚定与三链路收敛大原则**：工蜂少说客观事实与入口坐标（禁替裁决官划检查边界或喂保守选项），裁决官通盘查冻结 spec 与上下游代码按**治本最优解**断案；默认 1 轮终裁，连续追问无解即熔断搁置该单；工蜂认为审核误报时直接附行号证据在 PR 评论回应，普通分歧留给下一轮全新审核员判断，设计/口径分歧交裁决官定音（不造额外同步复核小协议）；前后端按冻结契约并行，遇未写细边角找裁决官 1 轮定死贴评共享、禁私改冻结硬契约。
   - **锁大原则零加码**：`L0-7` 裁决官拍板授权与单单 `[hive-parked]` Park-and-Drain 沿用现行大原则，不在提示词里枚举死板红线法典，也不在规范里写死宿主工具名或话术禁令。

### `JN-2` GitHub 原生任务图（`subIssues` + `blockedBy`）与废除运行期手改 PR 表

1. **永不回归过度防御状态机**：永久锁死废除目录快照熔断锁与带外 nonce / `osascript` 弹窗解锁；用户聊天明确表态即时恢复单单 `[hive-parked]` 或整单 `[hive-halt]` 并追加 `[hive-resume]` 评论。
2. **废除运行期手改 Markdown PR 表**：运行期严禁主控 `gh issue edit` 手改父单「PR 分拣表」或子单「PR 表」；GitHub 原生 PR 元数据（分支 `issue/<N>` 与 PR 正文 `关联 issue：#N`，白名单 PR 附 `源自：#父单（触发点）`，仍禁自动关单词）为唯一运行时真相源；有发布流（`mainline`/`three-tier`/`staging`）的多单组发版照原生 `subIssues` + PR 元数据核齐防搭车。仅最终关父单收口或用户主动要求时，一次性追加 1 条汇总评论。
3. **废除依赖双写，回归 GitHub 原生 `subIssues` + `blockedBy`（三类依赖归属分清）**：彻底删除父单块 ② 自然语言依赖表、`# wave-dag` YAML、`mode: {real|contract_mock|integration}` 枚举及手写 YAML 解析器；**分工归属明确**：
   - **开工阻塞关系**唯一落入 GitHub 原生 `subIssues` + `blockedBy`（拆单时经 `gh api graphql` 或 `scripts/wave-ready.py link` 挂接；用户在网页改动依赖即时生效）；
   - **波次 / 独占写入路径 / 合入前置 / 发布前置 / 单内自足验收**唯一归属冻结 spec 切分表（与各子单正文），父单块 ② 只链冻结 spec 切分表不双写；
   - 主控经极薄只读 `scripts/wave-ready.py --parent <P>` 查原生 GraphQL 算出「open 且 `blockedBy` 全关」就绪队列流式并发派工（仅非 GitHub 或权限受限环境降级 Markdown 链接并如实报告）。
4. **并行工蜂 Brief 锚定原生 `blockedBy`**：6 行 `Execution Worker Brief` 模板移除废弃 `mode` 枚举与冲突残留（`禁写子单交接区`/`{memo_ref}`/`exit 3`），直接声明「仅缺已声明前置底座才熔断，并行未合他单按冻结契约 + Mock 自足验收」。

### `JN-3` 单内自治、跨单隔离与极轻主控

1. **松绑子单写入权（单内自治、跨单隔离，控制态仍锁归主控）**：废除「子单交接区全由统筹者单写者代写」。工蜂在自己获授权的子单 `#N` 内自治执行：自建 `issue/<N>` worktree、写码自测留证、向自身子单 `#N` **只追加进度与验收留证评论**并开 PR（写 `关联 issue：#N`，禁自动关单词）；跨单与控制态红线依然锁死——**严禁工蜂修改父单 `#P`、修改他单、执行 `gh issue edit` 改正文或阶段标签、写入 `[hive-parked]`/`[hive-resume]`/`[hive-rewrite]` 控制态标记，或自行合入 PR / 关单**（父单、D0/宪章记录、标签切换、控制态标记、派审、合入与关单归 `Orchestrator` 独占）。
2. **禁泄洪回传与禁入工地微操**：
   - 工蜂与审核员将完整日志、代码证据与全文报告全部落盘 GitHub 评论，回传主控仅给**极简结构化短回执**（单号 / PR / head SHA / 结论计数 / 评论 URL / 待主控动作），防多单多轮长文本灌爆主控上下文；
   - 主控开局直接按原生图并发派单（禁先自己测本地业务库/翻业务环境），**严禁钻进工蜂 worktree 翻业务源码、查长日志或 `send_input` 教改具体代码**；工蜂卡住或失忆时，主控仅走三路：① 让其直调 `consult-arbiter.py` 问裁决官；② 丢审评链接让其自修；③ 销毁并换 1 只新工蜂接力（只传 JIT 指针）。

### `JN-4` 三轴风险选档、1 审 1 新分身与 R2 早熔断收敛

1. **三轴风险选档（人机逐闸为默认推荐、宪章托管为自主默认选档）**：唯一正文归属 `review-contract.md`（`hive-delivery.md` 仅留指针）；摒弃按代码行数拍脑袋，按**爆炸半径 / 可逆性 / 逻辑复杂度**三轴判定（注：人机逐闸下未获用户点选仍守 `L0-5` 默认不审，三轴结果仅作 D4 ①a 卡上的默认推荐档位；已签《交付宪章》下作自主默认选档）：
   - **R1 默认 `light`（1 路）**：三轴均非高危（常规 UI/Mock、普通 CRUD、脚本/配置、局部小修）；且 **`[代码]` PR 的 `light` 单路兼查「子单验收/冻结契约符合 + 对抗找 bug」**，消除原单跑 Lane B 漏看验收项盲区；
   - **命中任一高危轴升 `heavy`（2 路）**：资金/积分/计费、权限/安全、不可逆数据迁移、Wave 0 公共底座、复杂并发/状态机或跨多模块核心大改；
   - **R2/R3 仅复核一律默认 `light`（1 路）**；仅推倒重画新基线（`epoch >= 1 R1`）按三轴重评。
2. **严禁跨轮复用审核分身（「1 审 1 新分身」）**：与「1 单 1 热工蜂」明确区隔——无论 R1/R2/R3，每次派审必起**全新干净只读分身**，审完贴评即销毁；彻底删除规则中「唤醒旧分身」复用口子。
3. **`[代码]` PR 去文档八股与只读边界**：`已拍板清单 / 关闭清单 / 写回清单` 与盘点表检查仅限 `[纯文档]` / D2 规格审；`[代码]` PR（无论 `light` 单路还是 `heavy` Lane A）一律只输出「报告头 + 发现列表（验收/契约缺口 + 可复现失效证据链）」，默认只读审 diff 与工蜂自测证据、不重跑全量 CI/测试套件（仅怀疑证据不实或复现具体边界时做极少量定向验证）。
4. **R2 增量边界与早熔断收敛**：R2/R3 严格只核「上轮未闭阻断/高清单 + `prev_head..new_head` 增量 diff」（禁重翻旧代码、挖无关存量或拿中/低 Nit 拦合）；常态 R1→修→R2 收工，若 R2 发现**同一核心缺陷修不动**或**返修引发明显回归震荡**，**不必硬等满 3 轮**，直接按 `JN-1` 提前交裁决官拍板；R3 仅作最后兜底并按 `L0-7` 直交裁决官。

---

## 备选方案与接受代价

| 主题 | 否决方案 | 否决理由 | 本方案接受的代价 |
|---|---|---|---|
| 裁决官上下文 | 保留强制《1 页设计意图备忘录》、常态预塞 20KB diff，或无 worktree 时给无 shell 沙箱递 `gh pr diff` 死命令 | 备忘录造双份漂移文档税；常态预装引爆上下文；三家只读沙箱均无 shell/断网导致 `gh pr diff` 指针不可执行 | 常态切对本地 worktree 靠文件工具自查（略增 1–2 次只读调用）；仅无本机 worktree/Fork PR 兜底拉取过滤 lockfile 的受控 diff 摘要 |
| 裁决官红线拦截 | 保留 `--json-schema` 两个自勾布尔与 `exit 3` 机检，或在提示词写死红线法典 | 让模型自填合规布尔无实质安全保障、70+ 行拆包跨 CLI 易碎，死板法典剥夺裁决官灵活判断 | 去掉 `exit 3` 工具机检，免审与改冻结 spec 红线回归 `L0-5`、工蜂读评停工规则与合前只读 5 核守底 |
| 多 Agent 通信 | 自建 `/tmp` 跨 CLI 文件信箱、`roster.json`、Hook 胶水，或引入外部聊天室/邮箱 MCP | 重走本地重状态机老路、跨 CLI 升级易碎且制造本地双账本 | 同步直调 `consult-arbiter.py` + 短命原生 `--resume-session`，不提供跨 CLI 异步推送收件箱 |
| 依赖与 PR 台账 | 继续在父/子单正文维护 Markdown PR 分拣表与 `# wave-dag` YAML | 运行期并发 `gh issue edit` 正则极脆且制造第二本账，多养 200+ 行 YAML 解析器 | 强依赖 GitHub 原生 `subIssues`/`blockedBy` GraphQL（开工边）+ 冻结 spec 切分表（波次/路径/合入发布前置）+ PR 元数据；非 GitHub 仓需降级手工 Markdown 链接 |
| 主控防微操与合入 | 新写 `pr-gate.py`、跨 CLI `PreToolUse` Hook 或独立主控启动文档 | 频次极低多养脚本、跨客户端 Hook 脆弱易误拦、重复文档加重同步税 | 依靠单内自治、短回执契约与清晰分工边界自律，无物理 Hook 拦截主控读工作树 |
| 审核误报回应 | 新增「工蜂↔审核员 1 次同步复核（仅回撤回/维持）」子协议 | 与「1 审 1 新分身、审完即销毁」冲突且徒增僵化仪式 | 误报回应直接贴 PR 评论交下一轮全新审核员或裁决官定音，不再原地唤醒旧审核分身 |

---

## 重开条件

命中以下任一客观事实时，按 [adr.md](../../references/25-standards/adr.md) 新建 ADR 取代本记录（不静默改写本文件正文）：

1. GitHub 调整或废弃 GraphQL `subIssues`/`blockedBy` API 导致 `scripts/wave-ready.py` 无法读取原生任务图，或本工具需正式支持非 GitHub（如 GitLab/Linear）作为一等平台；
2. 连续 `≥ 2` 次多单实战中，因撤除运行期 PR 表或放开子单自治导致跨单越权写入父单/他单、污染控制态标记或孤儿 PR 漏合事故（以 `references/40-cases/` 或 `hive-incident` 标签为据）；
3. `agy` 原生支持 `--fork-session` / 非侵入式会话分叉时，可评估移除 `agy --session` 逃生口的 `/tmp` 会话锁；
4. 连续 `≥ 2` 次多单实战表明普通代码 PR R1 默认单路 `light`（兼查验收+找 bug）出现高危漏检率显著上升，重新评估三轴高危触发门槛。
