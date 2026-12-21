# 规范：交付期 Hive Mind 灵活调度与极薄控制面

> 交付期 Hive Mind、《交付宪章》、接力、裁决官与 `scripts/hive.py` 边界**唯一正文**；仅 `Orchestrator` 开启时读，**`Worker`/`Critic` 禁加载**。

## 一、显式开启、《交付宪章》与红线熔断（规范性）

- **默认逐闸**：默认人机逐闸，禁猜测开启；仅显式签《交付宪章》（`L0-5` 单一例外）启用，撤权即回逐闸。
- **「单卡成章」开启协议**：说「用 Hive Mind 推进 `#P`」或自行开工时，**禁拆波次碎问**或把口头当已签，读 `#P` 与档案预填：
  - `scope_issues`、`allowed_base_branches`、4 项 `allowed_actions`（含 `dispatch_issue`）、`arbiter`/`design_session_id`、`budget`、`forbidden_redlines`。
  - **仅摆 1 张卡**（`签署《交付宪章》并全波次流式开工` / `调整宪章参数` / `不开 Hive Mind，回标准逐闸`）。
  - 签署后，统筹者在宪章内自主按动态风险**选定审档**、推进常规返修并核验合入，**不再弹常规 D4 ①a/①b/② 确认卡**（每 PR 仍独立审留评）；子单写 8 字段 D0 评，注 `wave-dispatch（依《交付宪章》，不新增 D0 枚举免改 15-records/10-stages）` 并链宪章 URL。
  - 仅触红线、超预算/墙钟、R3 撞停/L0-4 熔断、`重画` 或承重缺口（改范围/岔路/新决定）时停报。
- **永不代理红线**：D6/D7、force push、保护分支直推、删库/不可逆迁移、权限降级、未批依赖、改冻结 spec、越界他仓；触及按 L0-1/L0-7 停报。
- **撤权、崩溃 L0-4 熔断与停报**：遇撤权、`502`/`ECONNRESET`/模型错、裁决官改仓、预算/墙钟超限、R3 撞停/`重画`/承重缺口即停报列 2–3 选项（前四类落 `charter halt` 锁）。
  - 跨 `/compact` 仍锁，**禁自动重试/静默续跑/`charter init` 洗白**；仅人类带外证明 `charter resume` 解锁。

## 二、灵活调度、上下文工程与测试收口（规范性）

实施层守 worktree/挂载/单写者/留痕纪律；调度层锁 5 底线：

1. **流式推进**：同波独立子单先完先审先合，不陪跑；后置单等显式前置合入即解锁。
2. **1 Issue 1 热工蜂 + 上下文工程师**：单单复用至合关销毁（禁跨单）。失忆/连错/越水位时跑 `report --relay-task KEY` 抽 `diff --stat`/`open_findings`/`tabu[]`/`verify_commands` 接力。
3. **测试灵活、证据过硬**：测法自选，可与 R1 并行；附可核命令、实跑输出与未测项回写 Issue。
4. **共享 spec 归档锁末波**：晚于全子单及验收 `fix/*` PR 复测通过后，禁与在途 `fix/*` 并行。
5. **动态风险选档**：按风险面与上轮结果动态定档（逐闸推荐、宪章内自主选定，禁死写 R1 重 R2 轻）；严重度、`Pre-existing`、R2 防越界与 `重画` 必重审见 [review-contract](review-contract.md)。

- **R2 震荡预警阈值**：`round >= 2` 且本轮 `introduced_by_rework == true` 的非存量高/阻断 **`>= 2` 条**，自动置 `oscillation_warning = true` 并记 `oscillation_warn`，停补丁评估 `重画`。

## 三、裁决官绑定与极薄控制面原语（规范性）

- **自由指定与血缘**：不强求异构，自选 `agy`/`claude`/`codex` 或关；宪章与父单块 ① 可绑 `<client>:<session_id>` 只读续接（无 fork 持 `.lock` 串行或 `--no-resume`）。
- **三条硬禁令**：① 只读禁写仓（前后 `git status`+`HEAD` 拦）；② 禁免审（含 `重画` 后重审）；③ 禁评论区静默改冻结 spec（须 D3/ADR+人批）。**全原文（含 `[红线拦截·已阻断]`）必回评**。
- **极薄控制面 `scripts/hive.py`**：零依赖无守护进程；黑板落绝对 `--git-common-dir` 下 `spec-flow/hive-<parent>/`（跨 worktree，单活动 `ACTIVE_CHARTER`，`flock`+原子写）；GitHub 为真相源，关父单即清。
- **全局与退出码**：`--repo`/`--parent`/`--json`；`0` 成功 / `2` 参数·Schema·定位 / `3` 红线·锁·未审·超限·脏二进制·越权 / `4` `gh`·CLI 错·远端冲突。
- **6 原语调用边界**：
  - **`charter`**：`init`（`--parent/--repo/--base-branches/--issues/--quote`）；
    - 可选 `--allowed-actions`（默认 `dispatch_issue,dispatch_review,consult_arbiter,merge_pr`，非法 exit `2`）、`--arbiter-cli/--design-session/--project-cwd`。
    - 禁覆写洗白；余项 `status`/`revoke`/`halt`/`resume`（`--proof-comment-url`/`--proof-nonce-file`）/`clear [--abandon]`（全单 `{merged,cancelled}`，`--abandon` 入 `archived/`）。
  - **`task`**：`upsert`（`--issue`/`--whitelist-pr`；超时 `halt` exit `3`；`child_issue` 核 `scope_issues`；`in_progress/rework/rewrite` 核 `dispatch_issue`）；
    - `mark-rewrite --base-sha --reason`：核 `< max_rewrites`，递增 epoch、拉黑旧 SHA、清审并置 `rewrite_pending_review=true`/`stage=rewrite`。
  - **`record-review`**：`--pr --lane A|B|single --tier light|heavy --round 1|2|3 --head-sha --report-json`（验远端/禁黑名单(exit 3)/高阻断非空 `evidence_path`(exit 2)/重算）。
    - 按 `(head_sha, rewrite_epoch, round)` 分桶（`heavy` 强制 `["A","B"]` 齐清 `rewrite_pending_review`），防串台贴评判震荡。
  - **`consult`**：`--pr --question-file [--timeout 180] [--no-resume] [--dry-run]`（上下文走 `stdin`，进程组 `killpg`；快照变 `halt` exit `3`）。
    - `claude`：`--resume --fork-session --permission-mode plan --permission-prompts none --no-session-persistence --disallowedTools Edit,Write,NotebookEdit,Bash --json-schema -p`；
    - `codex`：`exec -s read-only --skip-git-repo-check --output-schema <file>`（续接 `resume --all --ephemeral <id> -`）；`agy`：`--resume --mode plan --sandbox --print-timeout <sec>s --json-schema -p`。
    - 命中 `recommends_waive_review`/`requires_spec_change_or_adr` 标 `[红线拦截·已阻断]` 回评后 exit `3`。
  - **`merge`**：`--pr [--method merge|squash] [--cleanup-worktree] [--reconcile]`（两段屏障 + 7 强核：租约/`merge_pr`/墙钟/范围或白名单、`OPEN&&!isDraft`/目标分支、SHA 齐 lane/`!rewrite_pending_review`、0 阻断/高）。
    - 另核双向挂载禁关单词、无 `>1MB` 新二进制、worktree 干净且 `HEAD==reviewed_head_sha`；调 `gh pr merge --match-head-commit`（禁 `--admin/--auto/--delete-branch`），写 `merge_checkpoint` 按 `updated_at` 同步并支持 `--reconcile`。
  - **`report`**：`--parent N [--relay-task KEY]`（体检单或接力包并递增 `relay_count`）。
- **Hook fail-closed**：扫 `hive-*/charter.json`：① 覆盖目标任一 `revoked/halted` 拦；
  - ② 核 `schema==1`/未超时/`allowed_actions`（PR 核分支、`dispatch_issue` 核 `scope_issues`）；③ `merge_pr` 核 SHA/`!rewrite_pending_review`/齐 lane/0 阻断高。
