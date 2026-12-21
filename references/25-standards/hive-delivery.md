# 规范：交付期 Hive Mind 真托管与裁决工具

> 交付期 Hive Mind、《交付宪章》、接力、`scripts/wave-ready.py` 与 `scripts/consult-arbiter.py` **唯一正文**；仅 `Orchestrator` 开启时读，**`Worker`/`Critic` 禁加载**。

## 一、显式开启、《交付宪章》与红线熔断（规范性）

- **默认逐闸**：仅显式签《交付宪章》（`L0-5`/`L0-7` 配套例外）启用；撤权回逐闸。
- **单卡成章（父单与单单统一）**：提「用 Hive Mind 推进 `#P`（父单）或 `#N`（单 Issue）」禁拆碎卡或口头当签。读目标预填 1 条宪章评论字段：
  - 字段：`scope_issues`、`allowed_base_branches`、`arbiter`、`memo_ref`、可选 `design_session_id`、`max_rewrites=1`、`max_wall_minutes`、`forbidden_redlines`。
  - **仅摆 1 卡**（签并开工 / 改参数 / 回逐闸）。签后发父单/单单评论为唯一授权源，自主选档返修合入，**免弹常规 D4 ①a/①b/② 卡**（每 PR 仍独立过审）；父单子单 D0 注 `wave-dispatch（依《交付宪章》）`，单单注 `issue-direct（依《交付宪章》）`，均链宪章 URL。
- **永不代理红线**：D6/D7、force push、保护分支直推、删库/不可逆迁移、权限降级、未批依赖、改冻结 spec 正文/核心目标/砍需求、越界他仓。
- **撤权/停机/恢复**：聊天撤权停机即时生效，同轮追加 `[hive-revoke]`/`[hive-halt]`/`[hive-resume]` 评论（摘原话与范围）；跨 `/compact` 或接管必先读最新状态评论。恢复须明确点名对象（禁「继续吧」）且无未解 `L0-4`。
- **搁置抽干（Park-and-Drain）与 3 类停报底线**：单单撞红线、超 `max_rewrites` 再撞 R3、缺外部真事实或单次裁决失败**仅搁置该单**（子单贴 `[hive-parked]` 附待决项与推荐）：
  - **只要队列尚有在飞或可解锁子单，严禁结束主回合问人**，待全队列抽干后一次性汇总交卷；仅全局 `L0-4`（`gh` 鉴权、持续 `502`、宿主崩溃）或超 `max_wall_minutes` 才停全父单写 `[hive-halt]`。
  - 工具仅对免审/改 spec 机检 `exit 3`，余 6 项红线靠规则契约；单单托管撞停直接停报该单。

## 二、灵活调度、上下文工程与测试收口（规范性）

- **极轻主控（4 职责禁微操）**：主控只做①按 `wave-dag` 并发发车、②选档派审、③过审合入、④搁置抽干汇总；**严禁主控亲自翻业务源码、查长测试日志或替工蜂写长契约排障**，保持上下文极轻。
- 实施守 `git worktree` 认领/挂载/单写者；调度锁 5 底线：
  1. **按 `wave-dag` 流式并发发车**：开局、每次 PR 合入或压缩恢复后，必跑只读 `scripts/wave-ready.py --parent <P>` 算 `READY_TO_SPAWN`，将上游 `blocked_by` 清零的子单同轮并发全派（流式解锁，不设整波陪跑）；`mode: contract_mock` 单在 Brief 写明按冻结契约/Mock 自足验收、**禁因并行后端未合入假停工**。
  2. **1 单 1 热工蜂 + 上下文工程师**：复用至合关；失忆/连错/越水位用 `git diff --stat` 与最新 PR 评论组装接力换新蜂。
  3. **测试灵活、证据过硬**：测法自选可并行 R1；附命令、输出与未测项回写 Issue。
  4. **共享 spec 归档锁末波**：晚于全子单及 `fix/*` PR 复测通过。
  5. **动态降档（R2/R3 彻底减负）**：高危域（资金/权限/安全/迁移）决定 **R1 走 `heavy`**；**R2/R3 仅复核一律默认 `light`（1 路）**，仅整段重画或跨多模块返修才升 `heavy`；严重度见 [review-contract](review-contract.md)。
- **派审减堵**：同仓在飞审 `≤ 2` 路；写 `/tmp/review-pr<N>-lane<A|B>.md` 调 `gh pr comment --body-file` 一次贴评；Lane B 限跑定向单测。
- **震荡与重画**：R2+ 返修新引入非存量高/阻断 `≥ 2` 先交裁决官。决定重画须在 PR 与子单贴行首标记 `[hive-rewrite] issue=#<N> epoch=<E> base=<SHA> reason=<...>`（按 `(issue, epoch)` 去重跨 PR 累计，双贴计 1 次，**禁重开 PR 清零**）。
  - `epoch>=1 R1` **全量 diff 独立审核**（局部重画默认 `light`，大改/跨多模块/高危域升 `heavy`）；**禁复用 `base` 及更早 SHA 报告**。

## 三、裁决官绑定与无状态裁决工具（规范性）

- **治本最优解拍板与工蜂直连**：依 `L0-7` 宪章例外，已启裁决官且未超 `max_rewrites` 时，非不可逆红线的分歧、边角口径、R2 震荡与 **R3 撞停**由裁决官按**治本最优解**拍板留评继续（禁以保守敷衍或「技术建议≠授权」踢回人类；全部拍板链接汇总入最终交卷供复核）。
  - **工蜂直连发问**：主控在 Brief 附裁决命令与 `spec`/`memo` 路径；工蜂遇疑义先通读涉事代码与 spec 攒 1 份问题单**直调 `scripts/consult-arbiter.py`**（单轮 `≤ 2` 次，禁挤牙膏），主控零传话；
  - 命中 `exit 3` 或裁决官判缺外部真事实立即停工回报主控（按 Park-and-Drain 搁置该单）。
- **1 页备忘录 + 干净无状态裁决（防打懵、防撞车）**：新 spec 末尾自带 `## 原设计意图备忘录`（[spec-governance](spec-governance.md)）；老项目已冻结 spec 缺此节时，开 Hive 前现造 1 页备忘录贴父单/单单评论（不改冻结 spec）。
  - 默认不传 `--session`，每次拉起**全新无状态干净裁决实例**，只读「冻结 spec + 备忘录 + 问题单 + 文件摘要与最近 3 条评论」（按需自查涉事源码或 `--include-diff`），零污染、并发零撞车。
- **三硬禁令**：① 只读（无目录快照）；② 禁免审；③ 禁评论区静默改核心目标/砍需求或冻结硬契约。**全原文（含 `[红线拦截·已阻断]`）必回评**。
- **工具契约**：零依赖无状态（Git + GitHub 唯一真相源）；必填 `--cli {agy,claude,codex}`、`--question-file <f>` 与 `--pr <N>` / `--issue <N>`（无 PR 时直贴 Issue 评论），可选 `--spec-file` / `--memo-file` / `--include-diff` / `--session`。
  - 仅显式传 `--session` 续活 `agy`/`codex` 会话时，用 `/tmp/spec-flow-arbiter-<uid>/` 临时锁单车道排队（`--lock-wait` 默认 600s 与 `--timeout` 默认 180s 分计，`O_NOFOLLOW`/不 `unlink`）；退出 `0` 正常 / `2` 参数错 / `3` 红线已评 / `4` 外部·锁·回评错。
- **CLI 只读边界**（详见源码）：`claude`（plan+fork+strict-mcp+禁写工具）、`codex`（read-only+ephemeral）、`agy`（plan+sandbox+deny+双向 stream-json，禁 `--disable-slash-commands`）。
- **合前只读 5 核与合入**：查 `gh pr view` 核：① `OPEN && !isDraft` 且分支合法；② 当前 `headRefOid` 过审 0 阻断/0 高、非旧 `base` 报告且无未解 `[红线拦截·已阻断]`；③ 正文含 `关联 issue：#N` 且**禁 `Closes/Fixes/Resolves`**；
  - ④ 工作树干净且无 `>1MB` 未声明二进制；⑤ `scope_issues` 或白名单 `fix/*`。核过执行 `gh pr merge <N> --merge --match-head-commit <SHA>`（可 `--squash`；共 token 规矩层禁改旧评）。
