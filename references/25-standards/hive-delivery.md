# 规范：交付期 Hive Mind 真托管与裁决工具

> 交付期 Hive Mind、《交付宪章》、接力与 `scripts/consult-arbiter.py` **唯一正文**；仅 `Orchestrator` 开启时读，**`Worker`/`Critic` 禁加载**。

## 一、显式开启、《交付宪章》与红线熔断（规范性）

- **默认逐闸**：仅显式签《交付宪章》（`L0-5` 例外）启用；撤权回逐闸。
- **单卡成章**：提「用 Hive Mind 推进 `#P`」禁拆碎卡或口头当签。读 `#P` 预填父单 1 条宪章评论字段（`scope_issues`、`allowed_base_branches`、`arbiter`、`design_session_id`、`max_rewrites=1`、`max_wall_minutes`、`forbidden_redlines`）：
  - **仅摆 1 卡**（签并开工 / 改参数 / 回逐闸）。签后发父单评论为唯一授权源，自主选档返修合入，**免弹常规 D4 ①a/①b/② 卡**（每 PR 仍独立过审）；子单 D0 评注 `wave-dispatch（依《交付宪章》）` 链宪章 URL。
- **永不代理红线**：D6/D7、force push、保护分支直推、删库/不可逆迁移、权限降级、未批依赖、改冻结 spec/砍需求、越界他仓。
- **撤权/停机/恢复**：聊天撤权停机即时生效，同轮追加 `[hive-revoke]`/`[hive-halt]`/`[hive-resume]` 评论（摘原话与范围）；跨 `/compact` 或接管必先读最新状态评论。恢复须明确点名对象（禁「继续吧」）且无未解 `L0-4`。
- **单单停摆 vs 全局 `L0-4`**：单单受阻、超重画或单次裁决失败**仅停该单**；`gh` 鉴权、持续 `502`、宿主崩溃按 `L0-4` 停全父单写 `[hive-halt]`。
- **3 类停报底线**：① 红线（工具仅对免审/改 spec 机检 `exit 3`，余 6 项靠规则）；② 单单超 `max_rewrites` 再撞 R3 或超 `max_wall_minutes`；③ `L0-4`、CLI 不可用、未指裁决官或缺外部事实。

## 二、灵活调度、上下文工程与测试收口（规范性）

实施守 `git worktree` 认领/挂载/单写者；调度锁 5 底线：

1. **流式推进**：独立子单先完先审先合；后置单等前置合入解锁。
2. **1 单 1 热工蜂 + 上下文工程师**：复用至合关；失忆/连错/越水位用 `git diff --stat` 与最新 PR 评论组装接力换新蜂。
3. **测试灵活、证据过硬**：测法自选可并行 R1；附命令、输出与未测项回写 Issue。
4. **共享 spec 归档锁末波**：晚于全子单及 `fix/*` PR 复测通过。
5. **动态风险选档**：R1 按风险定档；**R2/R3 仅复核默认 `light`**（多模块或资金/权限/安全/迁移升 `heavy`）；严重度见 [review-contract](review-contract.md)。

- **派审减堵**：同仓在飞审 `≤ 2` 路；写 `/tmp/review-pr<N>-lane<A|B>.md` 调 `gh pr comment --body-file` 一次贴评；Lane B 限跑定向单测。
- **震荡与重画**：R2+ 返修新引入非存量高/阻断 `≥ 2` 先走 §三。决定重画须在 PR 与子单贴行首标记 `[hive-rewrite] issue=#<N> epoch=<E> base=<SHA> reason=<...>`（按 `(issue, epoch)` 去重跨 PR 累计，双贴计 1 次，**禁重开 PR 清零**）。
  - `epoch>=1 R1` **全量 diff 独立审核**（局部默认 `light`，大改/多模块/资金·权限·安全·迁移升 `heavy`）；**禁复用 `base` 及更早 SHA 报告**。

## 三、裁决官绑定与无状态裁决工具（规范性）

- **内部闭环优先**：已启裁决官且未超 `max_rewrites` 时，分歧、口径疑义、R2 震荡或 **R3 撞停**等当轮审齐先调 `scripts/consult-arbiter.py`，**禁跳过直弹人类**。
- **三硬禁令**：① 只读（无目录快照）；② 禁免审；③ 禁评论区改冻结 spec。**全原文（含 `[红线拦截·已阻断]`）必回评**。
- **工具契约**：零依赖无状态（Git + GitHub 唯一真相源）；必填 `--cli {agy,claude,codex} --pr <N> --question-file <f>`，`--session` 随时换新 ID。
  - 续接 `agy`/`codex` 用 `/tmp/spec-flow-arbiter-<uid>/` 临时锁仅包裁决进程（`O_NOFOLLOW`/不 `unlink`）；退出 `0` 正常 / `2` 参数错 / `3` 红线已评 / `4` 外部·锁·回评错。
- **CLI 只读边界**（详见源码）：`claude`（plan+fork+strict-mcp+禁写工具）、`codex`（read-only+ephemeral）、`agy`（plan+sandbox+deny+双向 stream-json，禁 `--disable-slash-commands`）。
- **合前只读 5 核与合入**：查 `gh pr view` 核：① `OPEN && !isDraft` 且分支合法；② 当前 `headRefOid` 过审 0 阻断/0 高、非旧 `base` 报告；③ 正文含 `关联 issue：#N` 且**禁 `Closes/Fixes/Resolves`**；④ 工作树干净且无 `>1MB` 未声明二进制；⑤ `scope_issues` 或白名单 `fix/*`。核过执行：
  - `gh pr merge <N> --merge --match-head-commit <SHA>`（可 `--squash`；共 token 规矩层禁改旧评）。
