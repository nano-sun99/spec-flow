# 规范：交付期 Hive Mind 真托管与裁决工具

> 交付期 Hive Mind、《交付宪章》、接力、`scripts/wave-ready.py` 与 `scripts/consult-arbiter.py` **唯一正文**；仅 `Orchestrator` 开启时读，**`Worker`/`Critic` 禁作流程加载**（规则文件属本单写入目标时仅按编辑文本处理）。

## 一、显式开启、《交付宪章》与红线熔断（规范性）

- **默认逐闸**：仅显式签《交付宪章》（`L0-5`/`L0-7` 配套例外）启用；撤权回逐闸。
- **单卡成章（父单与单单统一）**：提「用 Hive Mind 推进 `#P` 或 `#N`」禁拆碎卡或口头当签。预填 1 条宪章评论（`scope_issues`、`allowed_base_branches`、`arbiter`、可选缓存 `design_session_id`、`max_rewrites=1`、`max_wall_minutes`、`forbidden_redlines`）：
  - **仅摆 1 卡**（签并开工/改参数/回逐闸）。签评为唯一授权源，自主选档返修合入，**免常规 D4 ①a/①b/② 卡**（每 PR 仍独立审；`design_session_id` 不可达回退 Fresh 不属改宪章）；子单 D0 注 `wave-dispatch（依《交付宪章》）`，单单注 `issue-direct（依《交付宪章》）`，链宪章 URL。
- **永不代理红线**：D6/D7、force push、保护分支直推、删库/不可逆迁移、权限降级、未批依赖、改冻结 spec 正文/核心目标/砍需求、越界他仓。
- **撤权/停机/恢复**：聊天撤权停机即时生效，同轮追评 `[hive-revoke]`/`[hive-halt]`/`[hive-resume]`（摘原话与范围）；跨 `/compact` 先读最新状态评。点名恢复对象（禁「继续吧」）且无未解 `L0-4` 即时恢复，永不设快照锁或弹窗解锁。
- **搁置抽干（Park-and-Drain）与主控分诊**：仅撞红线、超 `max_rewrites` 再撞 R3、缺仓外事实或裁决官 CLI 本体（含 Fresh）不可用才贴 `[hive-parked]`（附待决与推荐）；
  - 工蜂因本地环境（如 `.gitignore` 依赖）或仓内约定误停时主控直令续跑、**禁写 `[hive-parked]`**；队列有在飞或可解锁子单禁停问人，抽干后一次交卷；仅全局 `L0-4`（`gh` 鉴权、持续 `502`、宿主崩溃）或超 `max_wall_minutes` 停全父单写 `[hive-halt]`；单单撞停直报。

## 二、灵活调度、上下文工程与测试收口（规范性）

- **极轻主控（4 职责禁入工地）**：仅做①开局直按原生图发车（禁先测本地库/翻环境）、②选档派审、③过审合入、④ Park-and-Drain 汇总；**严禁钻工蜂 worktree 翻源码/长日志或教改代码**，全文留 GitHub、回传仅短回执。
  - **主窗口禁亲写大单（含规则/治理大单）**：主体改动一律派独立 `Execution Worker` 落盘（目标规则文件仅作编辑文本、不授流程/控制面权）；统筹专责组件 3 `manifest.json`（`--draft`/钉扎）亦派一次性独立子 Agent 在 worktree 写完跑绿回短回执即毁，主控只验闸。
- 实施守 `git worktree` 认领、原生关联与单内自治（[parent-issue](parent-issue.md) §二）；调度锁 5 底线：
  1. **原生图发车与 WIP 槽位**：开局、合 PR 或恢复后跑 `scripts/wave-ready.py --parent <P> --max-in-flight <N>`（推荐 `4` 可改，CLI 默认 `0` 不限流；`--scope repo` 剔除已 `CLOSED` 无 open PR 目录报 `stale_worktrees`）；
     关键路径优先出 `READY_TO_SPAWN`/`QUEUED_BY_LIMIT` 槽内并发派发，并行单按契约+Mock 自验、**禁假停工**。
  2. **1 单 1 热工蜂 + 上下文工程师**：复用至合关；审评返修或 `需裁决` 仅转 URL 由热工蜂自修/合单自调 `consult-arbiter.py`（禁主控拉全评代写）；仅失忆/无热会话时主控兜底直调或换新蜂（只传 JIT 指针）。
  3. **测试灵活、证据过硬**：测法自选可并行 R1；附命令、实跑输出与未测项只追加回评 `#N`。
  4. **共享 spec 归档锁末波**：晚于全子单及 `fix/*` PR 复测通过。
  5. **统一风险审档与 1 审 1 新分身**：审前跑 `scripts/review-prep.py` 打包定档；风险触发、新分身、实锤报告与 R2 早熔断见 [review-contract](review-contract.md) §一–§二、§四–§六。
- **PR 审单组并发与禁轮询**：按同仓在飞 **PR 审单组**原子占额（默认 `2` 可改：轻审占 1 槽，重审 A+B 捆绑占 1 槽同进同出，灭半套卡死）；审评经 `/tmp/review-pr<N>-lane<A|B>.md` 贴评。
  - **跨 Harness 禁令**：派发后走宿主原生回调/通知，**严禁 `Bash(sleep)` 轮询**。
- **重画留痕**：PR 与子单贴行首 `[hive-rewrite] issue=#<N> epoch=<E> base=<SHA> reason=<...>`（按 `(issue, epoch)` 跨 PR 去重，双贴计 1 次，**禁重开清零**）；`epoch>=1 R1` 升 `heavy` 全量审，**禁复用旧 `base` 报告**。

## 三、裁决官绑定与无状态裁决工具（规范性）

- **治本拍板与防锚定**：依 `L0-7` 宪章例外，已启裁决官且未超 `max_rewrites` 时，非红线分歧、边角口径、R2 修不动/震荡与 **R3 撞停**由裁决官按**治本最优解**拍板留评继续（禁保守敷衍踢回人类；拍板链汇入交卷）。
  - **工蜂直连与收敛**：工蜂自查源码与冻结 spec，只写客观事实与坐标（禁喂保守选项）直调 `scripts/consult-arbiter.py`，裁决官通盘自查断案；默认 1 轮终裁，连续追问无解即搁置；读评触 `L0-1`/改冻结 spec/缺外部事实即停报主控。
  - **三链路收敛**：审核误报附行号直评 PR，普通分歧留次轮新审员，设计/口径交裁决官；前后端按冻结契约并行，边角交裁决官定死共享、禁私改冻结契约。
- **JIT 指针 + 零本地信箱**：禁自建 `/tmp` 跨 CLI 信箱、`roster.json` 或跨 CLI Hook；默认 Fresh 干净实例，仅递坐标卡 + 本地 `git diff --stat` + 问题单（仅无本地 worktree/Fork PR 兜底拉过滤 lockfile 受控摘要），裁决官只读自查。
  - 趁热追问传 `--resume-session <id>` 续短命原生会话（不跨单）；可选 `--session <design_id>` 为三家通用缓存（互斥 `--resume-session`：`claude`/`codex` 只读分叉，`agy` 原地续接；会话不存在自动回退同 CLI Fresh 读冻结 spec 留痕返 `0`，`--strict-session` 禁回退）。
- **三硬禁令**：① 只读（无快照）；② 禁免审；③ 禁评论区静默改核心目标/砍需求或冻结契约。**纯 Markdown 原文全量回评**。
- **工具契约**：零依赖无状态（Git+GitHub 唯一真相源）；`--preflight` `15s` 探活（可带 `--session` 报可达性不拦开局）；必填 `--cli {agy,claude,codex}`、`--question-file` 与 `--pr`/`--issue`（自动探 PR/贴单并定位目标 worktree，默认免 `--cwd`）。
  - 可选 `--spec-file`/`--session`/`--resume-session`/`--strict-session`/`--max-rewrites`/`--timeout`/`--lock-wait`/`--cwd`（仅锁目录时传）；Fresh/`fork`/`--preflight` 瞬时错/超时重试 1 次。
  - 原地续接（`--resume-session` 或 `agy --session`）禁任一超时重放且由 `/tmp/spec-flow-arbiter-<uid>/` 锁（`O_NOFOLLOW`/禁 `unlink`）串行；退出码 `0`/`2` 参数错/`4` 外部错。
- **CLI 只读边界**：`claude`（`plan`+`--fork-session`+`--no-session-persistence`+`--add-dir`+禁写/子代理）；
  - `codex`（`read-only`+Fresh `--no-subagents`/`fork --disable multi_agent --ephemeral`/`resume --all --disable multi_agent`）；`agy`（`plan`+`sandbox`+`--add-dir`+deny 含子代理/工作流+双向 `stream-json`）。
- **合前只读 5 核与合入**：`gh pr view` 核① `OPEN && !isDraft` 且分支合法；② 当前 `headRefOid` 过审 0 阻断/0 高、非旧 `base`，最新 `[hive-arbiter]` 评无未走 D3/人工确认的冻结 spec 变更、免审或待决项；
  - ③ 含 `关联 issue：#N` 且**禁 `Closes/Fixes/Resolves`**；④ 树干净且无 `>1MB` 未声明二进制；⑤ `scope_issues` 或白名单 `fix/*`。核过执行 `gh pr merge <N> --merge --match-head-commit <SHA>`。
