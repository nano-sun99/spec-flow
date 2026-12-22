# ADR-20261221-hive-v3-streamline · 交付期 Hive Mind 减法松绑、无状态干净裁决与 `wave-dag` 流式发车

- **ID**：`ADR-20261221-hive-v3-streamline`
- **状态**：生效中（部分取代：2026-12-21 随 `task/hive-v3-streamline` 生效并与 [ADR-20261221-stateless-hive-delivery](2026-12-21-stateless-hive-delivery.md) 双向互链；其中 `SL-1.2`、`SL-1.3`、`SL-2.1`、`SL-2.4` 与 `SL-3` 对应条款已由 [ADR-20261222-hive-v3-jit-and-native-graph](2026-12-22-hive-v3-jit-and-native-graph.md) 部分取代，本文件历史正文零改写）
- **日期**：2026-12-21
- **决策人**：用户（2026-12-21 四项承重选项拍板：批准 `L0-7` 宪章例外按治本最优解拍板、工蜂直连裁决官限 ≤2 次/轮、新项目 D2 顺手落 1 页《原设计意图备忘录》/老项目开 Hive 现造、父单与单单共用同一套极简宪章；确认计划卡并批准 `L0-8` 逐字修订）
- **适用范围**：`L0-7` 宪章内裁决官拍板边界、交付期 Hive Mind 极轻主控与 Park-and-Drain、工蜂直连无状态干净裁决（含 1 页备忘录）、R2/R3 审核减负、`wave-dag` 机器可读发车表与 `scripts/wave-ready.py`
- **取代关系**：部分取代 [ADR-20261221-stateless-hive-delivery](2026-12-21-stateless-hive-delivery.md) 中：
  - `SH-2.3` 中 R2/R3 仅复核遇资金/权限/安全/迁移升 `heavy` 条款（收敛为高危域仅管 R1 重审，R2/R3 仅复核一律默认 `light`，仅整段重画/跨多模块返修升 `heavy`）；
  - `SH-3.1`「唯一高杠杆脚本」表述及关联归档规格 `SH-4` 中默认打包 20KB 全量 diff / 最近 10 条评论与必填 `--pr` 契约（新增纯只读 `scripts/wave-ready.py`；`consult-arbiter.py` 支持无 PR 时 `--issue` 直贴、默认瘦身喂料 + `--memo-file`、无 `--session` 起全新无状态干净实例，仅显式 `--session` 才用 `/tmp` 单车道排队并拆分 `--lock-wait` 与 `--timeout`）。
  - **继续保留**：`SH-1` 零本地状态机与 Git + GitHub 唯一真相源、裁决官三条硬禁令与 `exit 3` 红线拦截、重画新基线全量重新独立审核与 `[hive-rewrite]` 跨 PR 去重计数、以及合前只读 5 项核对。

---

## 背景

复盘 `taoxi-project/taoxi-oa#112`（Codex `01a297e2` 完整 172 分钟会话，见 [2026-12-21-hive-arbiter-handoff-and-wave-dag-stall.md](../../references/40-cases/2026-12-21-hive-arbiter-handoff-and-wave-dag-stall.md)）发现，即便删除了 `scripts/hive.py` 状态机，仍有 5 个结构性卡点导致「反复停下来问人、根本 swarm 不起来」：

1. **L0-7 缺少《交付宪章》配套例外**：`L0-5` 已为宪章开例外，但 `L0-7` 未配套；主控与裁决官面对局部重画及非红线边角口径（如 `#115` 跨级手信、防刷细则）仍按 L0 惯性把问题踢回人类。
2. **单线程聊天窗口缺少 Park-and-Drain（搁置抽干）**：「单单停摆」未禁止主控结束当前回合，导致 `#115` 一遇缺口发问即熄火，正在施工的 `#118` 被迫白等 18 分钟。
3. **主控充当传话筒与微操保姆，且 R2/R3 仍被拉回双路重审**：主控执行 1,560 次 shell（含 678 次读文件/查日志）、压缩 5 次上下文；3 张已合单共跑 20 份独立审核报告。
4. **复用单个活 `agy --resume` 会话引发上下文污染与并发撞车**：`agy` 不支持 `--fork-session`，多单轮流灌入 20KB diff 与 10 条评论极易串台打懵。
5. **Wave 依赖藏在散文表格里且缺少并行 `contract_mock` 声明**：`#116` 与 `#118` 两只并行前端工蜂刚启动即因未见后端代码触发「缺底座停工」，把双轨并行硬拖成串行。

---

## 决定正文

### `SL-1` `L0-7` 宪章治本拍板例外、1 页备忘录与工蜂直连干净裁决

1. **修订 `L0-7`（按 `L0-8` 经用户逐字批准，保持 8 条不变）**：在显式签署《交付宪章》并指定裁决官时，非 `L0-1` 不可逆红线的工程重画与边角口径缺口，由裁决官按**治本最优解**直接拍板留评继续并汇总入最终交卷供复核（`L0-1` 红线与改核心目标/砍需求禁代理）。
2. **1 页纸《原设计意图备忘录》+ 无状态干净裁决实例**：新 spec 在 D2 定稿末尾固定附 `## 原设计意图备忘录`（≤ 1 页，记录核心取舍、隐性意图与不可碰红线）；老项目冻结 spec 缺此节时在开 Hive 前现造 1 页评论兜底。默认不传 `--session`，每次调用 `scripts/consult-arbiter.py` 拉起全新无状态干净实例，仅喂「冻结 spec + 备忘录 + 问题单 + 文件摘要与最近 3 条评论」（显式 `--include-diff` 才附 diff），彻底隔离多单上下文污染与并发撞车；显式 `--session` 续活会话时拆分 `--lock-wait`（600s）与 `--timeout`（180s）单车道排队。
3. **工蜂直连发问与 `--issue` 出口**：主控在 Brief 附裁决命令与 `spec`/`memo` 路径；工蜂先通读攒成 1 份问题单直调 `scripts/consult-arbiter.py`（单轮 `≤ 2` 次，无 PR 时支持仅传 `--issue <N>` 直接贴 Issue 评论），主控零传话；命中 `exit 3` 或外部真事实缺口即停工交主控搁置。

### `SL-2` 极轻主控、Park-and-Drain 不熄火、父/单单统一与 R2/R3 减负

1. **极轻主控 4 职责禁微操**：主控仅负责①按 `wave-dag` 并发发车、②选审档、③过审合入、④搁置抽干汇总；严禁翻业务源码、读长测试日志或替工蜂写长契约排障。
2. **Park-and-Drain（搁置抽干）**：单单遇红线、超 `max_rewrites` 或外部真事实缺口时，仅在子单贴 `[hive-parked]` 搁置；只要 `scripts/wave-ready.py` 报告 `queue_drained == false`（尚有在飞或可解锁子单），**严禁结束主回合向用户提问**，待全队列抽干后再一次性汇总交卷。
3. **父单与单单托管统一**：同一套极简《交付宪章》同时覆盖父单 `#P` 多单流式并发与单 Issue `#N` 单窗口自治（物理零互扰）。
4. **R2/R3 彻底减负**：资金/权限/安全/迁移高危域仅决定 R1 走 `heavy`；**R2/R3 仅复核一律默认 `light`（1 路）**，仅整段重画或跨多模块返修才升 `heavy`。

### `SL-3` 机器可读 `wave-dag`、`scripts/wave-ready.py` 与 `contract_mock` 防假停工

1. **父单内嵌 10 行 `wave-dag` 围栏块**：挂在父单块 ② 内（`id / wave / blocked_by / mode / contract`），零新增台账文件；`mode` 取 `real | contract_mock | integration`。
2. **纯只读无状态 `scripts/wave-ready.py`**：零依赖读取父单 `wave-dag` + GitHub Issue/PR 状态 + `git worktree list`，确定性输出 `READY_TO_SPAWN`、`RUNNING`、`PARKED`、`BLOCKED`、`DONE`、`CANCELLED` 与 `queue_drained`；采用 `blocked_by` 流式解锁（上游一单合入即解锁下游，不陪跑同波慢腿）。
3. **`contract_mock` 显式写入 Worker Brief**：凡标 `mode: contract_mock` 的并行子单，Brief 写明按冻结契约+Mock 自足验收、**严禁因并行后端未合入假停工**；仅缺已声明 `blocked_by` 底座件才触发熔断。

---

## 备选方案与接受代价

| 主题 | 否决方案 | 否决理由 | 本方案接受的代价 |
|---|---|---|---|
| 防裁决官污染 | 所有 CLI 继续共用同一个活 `--resume` 会话仅加文件锁 | `agy` 无原生 fork，多单轮流追加写入仍致上下文串台滚雪球 | 新 spec 需在 D2 顺手多写 ≤ 1 页《原设计意图备忘录》（老项目开 Hive 现造 1 页评论）；不依赖未落盘的私聊记忆 |
| 谁发问裁决官 | 全部由主控代发 | 主控沦为传话筒并重复翻源码写提问，高频爆上下文 | 允许工蜂按单轮 ≤ 2 次直连裁决官，需依靠 `consult-arbiter.py` 原文必回评与 `exit 3` 红线机检防止私下绕审 |
| Wave 调度 | 仅在文档中口头要求主控按表格并行，或引入后台常驻调度守护进程 | 纯口头在压缩后易漏发车；守护进程过重且背离零 daemon 原则 | 仓内多维护 1 份 ~300 行纯只读无状态 `scripts/wave-ready.py` 与离线单测，且父单块 ② 需带 10 行 `wave-dag` 块 |

---

## 重开条件

1. 连续 `≥ 2` 次实战中，工蜂直连裁决官出现高频无效追问（消耗远超预期或规避 `exit 3` 停报），重评改为由主控集中代发；
2. `agy` CLI 原生支持 `--fork-session` / `--ephemeral` 且实测无串台退化时，可在保留备忘录同时放开原生无锁分叉续接；
3. 主控客户端普遍原生提供结构化 DAG 任务板（如统一 `blockedBy` 原语）替代 GitHub 父单解析时，评估退役 `scripts/wave-ready.py`。
