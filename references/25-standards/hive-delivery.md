# 规范：交付期 Hive Mind 灵活调度与极薄控制面

> 交付期 Hive Mind、《交付宪章》、接力、裁决官与 `scripts/hive.py` 边界**唯一正文**；仅 `Orchestrator` 开启时读，**`Worker`/`Critic` 禁加载**。

## 一、显式开启、《交付宪章》与红线熔断（规范性）

- **默认逐闸**：默认人机逐闸，禁猜测开启；仅显式签《交付宪章》（`L0-5` 单一例外）启用，撤权即回逐闸。
- **「单卡成章」开启协议**：说「用 Hive Mind 推进 `#P`」或自行开工时，**禁拆波次碎问**或把口头当已签，读 `#P` 与档案预填：
  - `scope_issues`、`allowed_base_branches`、4 项 `allowed_actions`（含 `dispatch_issue`）、`arbiter`/`design_session_id`、`budget`、`forbidden_redlines`。
  - **仅摆 1 张卡**（`签署《交付宪章》并全波次流式开工` / `调整宪章参数` / `不开 Hive Mind，回标准逐闸`）。
  - 签署后，统筹者在宪章内自主按动态风险**选定审档**、推进返修并核验合入，**免弹常规 D4 ①a/①b/② 卡**（每 PR 仍独立审留评）；子单写 8 字段 D0 评，注 `wave-dispatch（依《交付宪章》，不新增 D0 枚举）` 并链宪章 URL。
  - 仅永不代理红线、超预算/墙钟、L0-4 熔断、R3 撞停/`重画`、或（未启裁决官/`consult` 命中红线 exit `3`/需拍新决定或线上事实）时停报。
- **永不代理红线**：D6/D7、force push、保护分支直推、删库/不可逆迁移、权限降级、未批依赖、改冻结 spec、越界他仓；触及按 L0-1/L0-7 停报。
- **撤权、崩溃 L0-4 熔断与停报**：遇撤权、`502`/`ECONNRESET`/模型错、超限、R3 撞停/`重画`、或未闭环缺口即停报给 2–3 选项（前三类落 `charter halt`；已启裁决官见 §三 先咨询）。
  - 跨 `/compact` 仍锁，**禁自动重试/静默续跑/`charter init` 洗白**；仅人类带外证明 `charter resume` 解锁。

## 二、灵活调度、上下文工程与测试收口（规范性）

实施层守 worktree/挂载/单写者/留痕纪律；调度层锁 5 底线：

1. **流式推进**：同波独立子单先完先审先合，不陪跑；后置单等显式前置合入即解锁。
2. **1 Issue 1 热工蜂 + 上下文工程师**：单单复用至合关销毁（禁跨单）。失忆/连错/越水位时跑 `report --relay-task KEY` 抽 `diff --stat`/`open_findings`/`tabu[]`/`verify_commands` 接力。
3. **测试灵活、证据过硬**：测法自选，可与 R1 并行；附可核命令、实跑输出与未测项回写 Issue。
4. **共享 spec 归档锁末波**：晚于全子单及验收 `fix/*` PR 复测通过后，禁与在途 `fix/*` 并行。
5. **动态风险选档**：按风险面与上轮结果动态定档（禁死写 R1 重 R2 轻）；严重度、`Pre-existing` 与 `重画` 必重审见 [review-contract](review-contract.md)。

- **派审并发与减堵**：同仓在飞审核默认 `≤ 2` 路（先单 PR 收口再派下一单）；Prompt 内联 `record-review` JSON 模板并指定 `/tmp/review-pr<N>-lane<A|B>.{json,md}` 一次落盘（禁审员翻 `hive.py`、免二次唤醒）；Lane B 复现限跑定向单测，禁自写多套脚本轰炸远程库。
- **R2 震荡预警**：`round >= 2` 且本轮 `introduced_by_rework == true` 的非存量高/阻断 `>= 2` 条，置 `oscillation_warning = true` 记 `oscillation_warn`，先走 §三 裁决评估 `重画`。

## 三、裁决官绑定与极薄控制面原语（规范性）

- **自由指定与血缘**：自选 `agy`/`claude`/`codex` 或关（不强求异构）；宪章可绑 `<client>:<session_id>` 只读续接（无 fork 持 `.arbiter.lock` 串行或 `--no-resume`）。
- **两级升级顺序**：已启裁决官时，遇审核分歧、规格/兼容口径疑义或 R2 震荡，**须等当轮审齐后先调 `hive.py consult`**（禁跳过直弹用户）；不改冻结 spec 即按裁决推进，仅触发红线（exit `3`）或仍需拍新决定/线上事实时带原文停报人类。
- **三条硬禁令**：① 只读不改仓（材料明示+CLI 原生只读参数，不设目录快照连坐）；② 禁免审（含 `重画` 后重审）；③ 禁评论区静默改冻结 spec（须 D3/ADR+人批）。**全原文（含 `[红线拦截·已阻断]`）必回评**。
- **控制面 `scripts/hive.py`**：零依赖无守护；黑板落绝对 `--git-common-dir/spec-flow/hive-<parent>/`（单活动 `ACTIVE_CHARTER`，`flock`+原子写）；GitHub 为真相源，关父单即清。
- **全局与退出码**：`--repo`/`--parent`/`--json`；`0` 成功 / `2` 参数·Schema / `3` 红线·锁·未审·超限·越权 / `4` `gh`·CLI 错·冲突。
- **6 原语边界**：
  - **`charter`**：`init`（`--parent/--repo/--base-branches/--issues/--quote`），可选 `--allowed-actions`/`--arbiter-cli`/`--design-session`/`--project-cwd`；
    - 禁洗白；余项 `status`/`revoke`/`halt`/`resume`（`--proof-comment-url`/`--proof-nonce-file`）/`clear [--abandon]`。
  - **`task`**：`upsert`（`--issue`/`--whitelist-pr`；核范围/`dispatch_issue`/超时 `halt`）；`mark-rewrite --base-sha --reason`（递增 epoch、拉黑旧 SHA、置 `rewrite_pending_review=true`）。
  - **`record-review`**：`--pr --lane A|B|single --tier light|heavy --round 1|2|3 --head-sha --report-json`（按 `(sha, epoch, round)` 分桶；`heavy` 须 `A+B` 齐）。
  - **`consult`**：`--pr --question-file [--timeout 180] [--no-resume] [--dry-run]`（独立 `.arbiter.lock` 不堵他单，进程组 `killpg`，不设目录快照拉闸；命中红线标记回评后 exit `3`）：
    - `claude`：`--resume --fork-session --permission-mode plan --permission-prompts none --no-session-persistence --disallowedTools Edit,Write,MultiEdit,NotebookEdit,Bash --output-format json --json-schema -p`；
    - `codex`：`exec -s read-only --skip-git-repo-check --output-schema <file>`（续接 `resume --all --ephemeral <id> -`，新开 `--ephemeral -`）；
    - `agy`：`[--resume <id>] --mode plan --sandbox --settings` deny `write_file(*)`/`command(*)`；
      - 均传 `--print-timeout <sec>s --input-format stream-json --output-format stream-json --json-schema`（`stdin` 单行 NDJSON，禁 `--disable-slash-commands`）。
  - **`merge`**：`--pr [--method merge|squash] [--cleanup-worktree] [--reconcile]`（两段屏障+7 核：租约/范围、`OPEN&&!isDraft`/分支、SHA 齐 lane/`!rewrite_pending_review`/0 阻断高）；
    - 另核挂载禁关单词、无 `>1MB` 新二进制、worktree 干净 `HEAD==reviewed`；调 `gh pr merge --match-head-commit`（禁 `--admin/--auto/--delete-branch`），支持 `--reconcile`。
  - **`report`**：`--parent N [--relay-task KEY]`（体检单或接力包并递增 `relay_count`）。
- **Hook fail-closed**：扫 `hive-*/charter.json`：① 覆盖目标任一 `revoked/halted` 拦；
  - ② 核 `schema==1`/未超时/`allowed_actions`（PR 核分支、`dispatch_issue` 核 `scope_issues`）；③ `merge_pr` 核 SHA/`!rewrite_pending_review`/齐 lane/0 阻断高。
