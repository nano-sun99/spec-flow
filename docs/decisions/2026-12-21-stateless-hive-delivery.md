# ADR-20261221-stateless-hive-delivery · 无状态真托管交付期 Hive Mind 与唯一裁决工具

- **ID**：`ADR-20261221-stateless-hive-delivery`
- **状态**：生效中（部分取代：2026-12-21 随 `#263` 生效并与 [ADR-20261221](2026-12-21-hive-delivery-and-thin-control-plane.md) 双向互链；R2/R3 升 `heavy` 边界、唯一脚本口径与默认 diff 喂料已由 [ADR-20261221-hive-v3-streamline](2026-12-21-hive-v3-streamline-and-wave-dag.md) 部分取代；`SH-2.2`/`SH-3.1`/`SH-3.3`/`SH-3.4` 中 `--json-schema`/`exit 3`/20KB 预装与 `codex --session` 锁条款已由 [ADR-20261222-hive-v3-jit-and-native-graph](2026-12-22-hive-v3-jit-and-native-graph.md) 部分取代；`SH-2.3` 中局部重画新基线默认 `light` 条款已由 [ADR-20261225-unified-review-engine-and-slim-delivery](2026-12-25-unified-review-engine-and-slim-delivery.md) 部分取代；本文件历史正文零改写）
- **日期**：2026-12-21
- **关联规格**：[2026-12-21-stateless-hive-delivery.md](../specs/archive/2026-12-21-stateless-hive-delivery.md)
- **决策人**：用户（2026-12-21 D1 确认计划「采纳根治方案：删 3,338 行状态机与本地黑板，重写为『零状态机 + 无状态裁决工具 + 真托管规则』」、Q2「保留 `/tmp` 按会话临时串行锁防打架」、D2/D3 拍板 `N=1` 与 `≤ 450` 行硬上限并委托 `#263` 实施）
- **适用范围**：`spec-flow` 交付期 Hive Mind 托管权责边界、运行态真相源归属、审核动态降档、`scripts/consult-arbiter.py` 无状态裁决工具与废除 `scripts/hive.py` 本地状态机
- **取代关系**：部分取代 [ADR-20261221](2026-12-21-hive-delivery-and-thin-control-plane.md)（`ADR-20261221-hive-delivery-and-thin-control-plane`）中：
  - `HD-2`（含 `HD-2.3` `.arbiter.lock`、本地 `.git/spec-flow/` 黑板与 6 原语 `scripts/hive.py` 状态机）；
  - `HD-1` 中带外 nonce/GitHub 评论恢复仪式（`HD-1.3(5)`「不写死 R1 重 R2 轻」表述由下方 `HD-4.3` 统一对齐为 R2/R3 仅复核与局部重画默认 `light`）；
  - `HD-3`：`HD-3.2` 中「由控制面加锁串行」及 `HD-3.3` 中 `.arbiter.lock`、「重画后重审」字面表述与依赖 `merge`（`rewrite_pending_review` / `reviewed_head_sha`）的机械兜底条款（改为 `/tmp` 按会话临时锁 + 规则契约与合前只读 5 项核对）；
  - `HD-4`：`HD-4.3`「不写死 R1 重 R2 轻」（改为 R2/R3 仅复核与局部重画默认 `light`）及 `HD-4.4` 中 `R3` 撞停无条件叫人条款（已启裁决官且未超重画上限时先交裁决官内部闭环；震荡预警规则保留于 `hive-delivery.md`）。
  - **继续保留**：`L0-5` 显式《交付宪章》单一例外、5 条核心调度/证据闸骨头（单卡开启、流式推进、1 Issue 1 热工蜂 + 干净接力、证据闸严重度 + `Pre-existing` 分流、共享 spec 归档锁末波）与裁决官三条硬禁令（只读不改仓、禁免审、禁评论区静默改冻结 spec，全原文必回评）。

---

## 背景

`ADR-20261221` 合并并应用于 `taoxi-project/taoxi-oa` 父单 `#112`（首次真机交付期 Hive Mind 实战）后，2026-12-21 的实测遥测（Codex `01a297e2` 97 分钟会话日志、`hive-112` 事件流水与仓内代码体量）暴露出 4 个结构性病灶：

1. **「极薄控制面」膨胀为 3,338 行官僚状态机**：`scripts/hive.py`（3,338 行）+ `scripts/test-hive.py`（2,157 行）共 5,495 行。主控 97 分钟执行 `817` 次命令，其中 `316` 次（`38.7%`）消耗在读/伺候 `spec-flow` 与 `hive.py`（读规则与源码 `129` 次、跑 `hive.py` `53` 次、折腾 `agy` 套壳 wrapper `88` 次、倒腾 `/tmp` 文件 `46` 次），真正做代码/测试/核查仅 `217` 次（`26.6%`）。
2. **双账本与反作弊过度防御反噬托管**：跨工作树快照锁误拉闸 `2` 次；用户在聊天中两度明确说「恢复」，`hive.py` 仍死卡带外 GitHub 评论 / nonce 文件，逼出临时 macOS 弹窗脚本；合并时因父/子单表格正则强匹配撞车被迫手修 Issue 正文。
3. **托管权责写偏导致关键节点叫醒人类**：规则将 `R3 撞停/重画` 无条件写入停报人类清单，与用户「多轮不过或有决策分歧先找指定裁决官」的初始托管需求及 `hive.py` 内置 `--max-rewrites` 预算自相矛盾，导致 `#113` 撞 `R3`（仍有重画预算且不改冻结 spec）时跳过已绑定的 `agy` 直接弹窗打扰用户；`#113` 与 `#114` 在 R1/R2/R3 连续 6 次全开双路 `heavy`；「重画后至少独立重审 1 轮」被误读为必跑双路 `heavy`。
4. **会话 ID 绑定僵硬**：Antigravity 桌面端会话 ID 经 CLI 导入后会生成新 ID，但 `charter.json` 焊死旧 ID 不允许更新，迫使主控用 `88` 条命令在 `/tmp/` 维护套壳代理替换 `--resume`。

与此同时，实战反向证实 5 根核心骨头全部跑通：流式推进（`#114` 合并立即解锁 `#116`）、1 Issue 1 热工蜂 + 干净接力、证据闸严重度与 `Pre-existing` 分流（R2/R3 零低危返工）、指定裁决官 + 原设计会话血缘（3 次精准定性且零改冻结 spec）、跨工具基于 GitHub 留痕接管。

---

## 决定正文

> 以下 `SH-1`、`SH-2`、`SH-3` 为本 ADR 承载的 3 条跨任务长期架构决定**唯一正文**；`scripts/consult-arbiter.py` 具体 CLI 参数、Schema、退出码、`/tmp` 锁与改动清单唯一归属关联 spec `SH-4` / `SH-5`。

### `SH-1` 零本地状态机与唯一真相源回归

1. **废除第二套本地台账与状态机**：彻底删除 `scripts/hive.py`、`scripts/test-hive.py` 与 `.git/spec-flow/` 本地黑板目录（含 `charter.json`、`ACTIVE_CHARTER`、`tasks/*.json`、`events.jsonl` 与带外 nonce/GitHub 评论恢复仪式）。
2. **唯一真相源回归 Git + GitHub**：
   - `git worktree` 为唯一原子认领锁；
   - GitHub 父单顶部的 1 条《交付宪章》评论为唯一托管授权记录（含范围、目标分支、裁决官、`design_session_id`、`max_rewrites=1`、`max_wall_minutes`、`forbidden_redlines`；单卡签署即生效，去掉无载体 `max_unplanned_fix_prs`）；
   - PR / Issue 评论为唯一只追加审核、裁决与状态留痕记录（每 lane 独立 `gh pr comment --body-file`，在规矩层严禁编辑/覆盖旧评论；诚实注：共用同一 GitHub token 时不具备密码学作者隔离）；
   - `gh pr merge --merge --match-head-commit <SHA>`（按仓惯例可选 `--squash`）为唯一远端原子合入命令（仅防远端竞态推进，**不自动校验审过或禁关单词**，合前必执行轻量只读 5 项核对），废除父/子单表格行正则强绑定拦截。
3. **对话即控、持久留痕防失忆**：
   - 取消带外 nonce 与解锁弹窗仪式；用户在聊天中明确撤权或停机**即时生效**，用户明确点名恢复对象（父单宪章或 `#N`）且核查无未解 `L0-4` 阻断即续（不接受「继续吧」等含糊延续词，对齐 `D0`）。
   - 为防 `/compact` 或跨工具接管丢失撤权/停机状态，统筹者须同轮在 GitHub 追加轻量状态评论（父单 `[hive-revoke]` / `[hive-halt]` / `[hive-resume]` 或单单子单评论，摘引原话与作用范围）；跨压缩或接管前必先读父单最新状态评论（若聊天指令与历史评论冲突，以用户最新明确聊天指令为准并立即补写评论）。
   - **单单停摆 vs 全局 `L0-4`**：单张子单业务受阻、撞重画上限或单次外部裁决不可用时**仅停该单、绝不连坐兄弟子单**；`gh` 鉴权失效、GitHub 持续 `502`、宿主模型崩溃等全局故障须按 `L0-4` 暂停整个父单并写 `[hive-halt]`。

### `SH-2` 有界真托管权责边界与审核动态降档

1. **已启裁决官时内部闭环，严禁打断人类**：当《交付宪章》已启用裁决官、且当前子单未超重画上限（默认 `1` 次，按子单维度从 PR 及子单评论中仅匹配行首 `^\[hive-rewrite\]` 的 `[hive-rewrite] issue=#<N> epoch=<E> base=<SHA>` 精确标记全量累计并按 `(issue, epoch)` 集合去重——PR 与子单双贴同一 `(issue, epoch)` 只计 `1` 次；禁模糊匹配「重画」且**禁借关闭旧 PR 重开新 PR 清零**）时，以下情形一律先调 `scripts/consult-arbiter.py` 由「主控 + 裁决官」闭环推进，严禁弹窗打扰人类：
   - 审核分歧、规格/兼容口径疑义（不改冻结 spec）；
   - R2 返修震荡预警（评估继续返修还是局部重画）；
   - **R3 撞停（评估局部或整体重画）**——裁决官在不改冻结 spec、不免审的前提下判定重画，主控在 PR 与子单追加 `[hive-rewrite] issue=#<N> epoch=<E> base=<SHA> reason=<...>`，按新基线（新 epoch，从 R1 起算）执行重画与重新独立审核（**禁止**对同一破损实现派 R4，也**禁止**复用旧 `base=<SHA>` 及更早 SHA 的审核报告放行新 epoch）。
2. **仅 3 类硬底线允许停报人类**：
   - 触及永不代理红线（D6/D7、force push、保护分支直推、删库/不可逆迁移、权限降级、未批依赖、改冻结 spec/砍需求、越界他仓——其中 `consult-arbiter.py` 仅对 `recommends_waive_review` 与 `requires_spec_change_or_adr` 两项布尔标记执行 `exit 3` 机检，其余 6 项由规则契约约束，`exit 0` 不等于已机检其余红线）；
   - 单张子单经裁决官指导重画达 `max_rewrites` 上限（默认 `1` 次）后新基线再撞 R3 仍存在阻断/高（防无限死循环，仅停该单），或父单超 `max_wall_minutes` 墙钟预算；
   - 基础设施/外部崩溃（`L0-4`，区分全局与单单）、裁决官 CLI 彻底不可用、开启宪章时未指定裁决官、或裁决官明确指出缺少必须由人类提供的线上/业务外部事实。
3. **动态降档、重画门槛与消除「重审」歧义**：
   - R1 按 diff 风险面动态选 `light` / `heavy`；
   - **R2 / R3 仅复核默认 `light`（单路独立复核）**，仅当涉及核心资金/权限/安全/数据迁移或返修面跨多模块时升 `heavy`；
   - **重画新基线（`epoch >= 1` 的 `R1`）必须按新实现全量 diff 独立审核**（严禁仅复核旧补丁，严禁借「禁派 R4」或裁决建议免审）：局部重画（单模块小范围逻辑重写且不触资金/权限/安全/数据迁移）默认 `light`；架构大改或触及多模块重写、核心资金/权限/安全/数据迁移时升 `heavy`；
   - 将 [review-contract.md](../../references/25-standards/review-contract.md) 中「重画后至少独立重审 1 轮」改为「重画后至少重新独立审核 1 轮」。

### `SH-3` 唯一无状态裁决工具（`scripts/consult-arbiter.py`）

1. **保留唯一高杠杆脚本**：新增零外部依赖、零仓库本地状态、**目标 `~350` 行、硬上限 `≤ 450` 行**（第 3 拍实测原 `hive.py` 内 `consult` 纯逻辑子集已约 `375` 行，较 D1 粗估 `~150` 行上调但仍较 3,338 行净减 `≥ 87%`，配离线单测 `scripts/test-consult-arbiter.py`），封装三套 CLI（`agy` / `claude` / `codex`）的只读/禁写与流式参数、PR 上下文打包（含 `reviews` + 全量 `[hive-rewrite]` 扫描 + `docs/specs/` 引用）、结构化输出解析、红线拦截（`exit 3`）与 `--body-file` 原文回评 PR。
2. **会话 ID 随时可换、零套壳**：`--session <id>` 每次调用显式传入，允许主控在桌面端会话经 CLI 导入生成新 ID 时直接传新 ID，无需修改任何本地配置或编写 `/tmp/` 代理。
3. **固定跨 `$TMPDIR` 按用户隔离的会话临时锁（用户 Q2 拍板）**：仅在显式续接非 fork 会话（`agy` / `codex` 且 `--session` 非空）时，于 `/tmp/spec-flow-arbiter-<uid>/` 对按 `<cli>-<sha256(session)[:16]>.lock` 命名的锁文件（`O_NOFOLLOW`、`0o700`、严禁 `unlink`）加非阻塞轮询 `flock(LOCK_EX)`，锁区间仅包裁决子进程；零仓库文件、不阻塞并行子单（注：无法互斥用户在桌面端或终端手跑 CLI 对同一会话的并发写）。
4. **守裁决三条硬禁令**：保持「材料明示禁写 + CLI 原生只读/禁写参数」「禁免审」「禁评论区静默改冻结 spec」；不设共享目录快照拉闸；全原文（含 `[红线拦截·已阻断]`）必回评 PR。

---

## 备选方案与接受代价

| 主题 | 否决方案 | 否决理由 | 本方案接受的代价 |
|---|---|---|---|
| 控制面形态 | 保留 3,338 行 `scripts/hive.py` 只小修 3 句规则 | 双账本、反作弊锁、带外恢复与 38.7% 主控内耗无法根治，每次改规矩仍要在两套真相源间同步 | **明确放弃现行 `hive.py` 的 7 项机械护栏**（① `findings[]` 重算与 `(sha, epoch, round)` 机检分桶防旧报告重放；② `rewrite_pending_review` / `rewrite_excluded_shas` 机检防免审；③ `scope_issues` / `allowed_base_branches` / `OPEN && !isDraft` 机检；④ `Closes/Fixes` 自动关父单机检；⑤ 干净 worktree 与 `>1MB` 未声明二进制机检；⑥ `merge_checkpoint` / `--reconcile` 幂等续做；⑦ 多宪章交叉覆盖锁扫描）及本地 `charter.json` 毫秒级 Hook，回退为「规则契约 + 合前只读 5 项核对 + GitHub 评论留痕审计」（重画计数与禁用旧 SHA 也属规则+全量评论扫描而非强状态机拦截） |
| 控制面形态 | 精简重写为 ~500 行带本地状态机 CLI | 仍保留第二套本地黑板与 `charter.json`/GitHub 双账本漂移根因，并继续消耗命令在状态同步上 | 不提供本地 `report --relay-task` 自动化打包；接力时直接由主控用 `git diff --stat` + 最新 PR 评论组装 |
| 工具去留 | 纯零脚本（连裁决适配工具也删） | 三套 CLI（尤其 `agy` 双向 `stream-json` 与 `--settings` deny）协议易踩坑，换主控/新窗口必重复消耗 ~88 条调试命令 | 仓内保留 1 份 `≤ 450` 行无状态工具及离线单测，跟随各 CLI 版本维护适配参数 |
| 并发续接 | 完全零锁 | 两单并发 `agy --resume <同一ID>` 可能损坏或交错会话上下文 | 仅在续接非 fork 会话时在 `/tmp/spec-flow-arbiter-<uid>/` 落轻量锁文件（严禁 `unlink`，不写仓）；无法互斥外部桌面端或手动终端同会话并发 |

---

## 重开条件

命中以下任一客观事实时，按 [adr.md](../../references/25-standards/adr.md) 新建 ADR 取代本记录（不静默改写本文件正文）：

1. 以 **`references/40-cases/` 新增事故复盘案例或 GitHub PR/Issue `hive-incident` 标签**为可核审计来源，若撤销本地机械闸后连续 `≥ 2` 次独立交付实战出现主控无授权强合未审 PR、误写 `Closes #父单` 自动关父单、越权改冻结 spec 或撤权后偷跑事故，重开轻量本地机械闸选型；
2. 某主控客户端原生稳定内置跨会话只读裁决与统一结构化回评能力，不再需要 `scripts/consult-arbiter.py` 封装三套 CLI；
3. 单张子单「重画 1 次后撞 R3 即报人」在真实大单上高频误报（≥ 3 次实证均为收敛边界问题而非死循环），重新评估默认重画上限或收敛判定。
