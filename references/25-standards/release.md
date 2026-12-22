# 规范：发布纪律、安全不变式与生产应急

> **规范性唯一正文**：§一「发布安全不变式」**对所有项目（含 `delivery: none`）永久生效**；§二–§六「发布流与生产应急」按项目档案 `delivery`（`mainline` / `three-tier` / `staging`）激活，`none` 跳过 D5/D6 与发布段。

## 一、发布安全不变式（永久生效，全拓扑无例外）

> 违反任一条均属 L0-1 不可逆 / 高风险动作，未经用户明确确认严禁执行（含 `delivery: none` 对 tag 的操作）：

1. **只从不可变 tag 构建**：禁从任何分支 HEAD 构建生产版本。
2. **生产分支树一致**：`three-tier` / `staging` 生产分支树须等于最近成功生产 tag 树，禁 `merge` / `reset` / `read-tree` 覆盖；`mainline` 要求 tag 不可变且构建自 tag。
3. **tag 不可变**：生产 tag 及已验临时 tag 不移动、不删除；打错原位保留并在发布记录标废弃。
4. **工作区与历史安全**：不在生产分支 revert 未上线内容；不在共享主仓切分支或做快照；不直改另一 worktree 已检出引用。
5. **保护分支边界**：保护分支直推不在普通授权内。

## 二、交付拓扑激活、发布术语与三判据（规范性）

- **拓扑激活**：`mainline`（单主线 + 不可变 tag → D6/D7）；`three-tier`（集成 → 候选 → tag + 生产祖先快照 → D6/D7）；`staging`（合入预演 + D5 合 staging → 批次/rc/D6/D7）；`none` 无发布流（仅永久守 §一）。

| 发布术语 | 定义 |
|---|---|
| 候选 | `three-tier` = 候选 HEAD；`staging` = staging HEAD；`mainline` = 生产主线 HEAD |
| 合入预演 | 仅 `staging`：合当前 staging 入 issue（或临时预演）分支在真实 merge 树构建验收；rebase/CI 须证树一致 |
| 批次测试 | 当前候选部署测试环境跑回归与跨单验收；候选新合即失效，最终 tag 须等于最近通过批次测试的候选 HEAD |
| rc 验收 | 自 rc 附注 tag 构建部署测试环境验收；不做 15 分钟监控 |
| 生产监控 | 自最终 tag 部署生产后监控 15 分钟（按手册）；异常停住上报，不自动回滚 |
| 生产分支快照 | `mainline` 快进并打 tag；`three-tier`/`staging` 生产树 = 最近成功 tag 树，禁 merge/reset/read-tree 覆盖 |
| 搭车项 | 候选内未列本批、来源未登记改动 |

- **发布与关单三判据（验收例）**：① `git fetch` 后 `git diff --quiet <tag> <生产分支>` = 0（三层/staging 树 = tag）；② 能答「线上带没带 `#N`」（tag 到 issue 全来源可追，直接干手工列入发布记录）；③ 出事有确定动作（回滚目标 tag/快照已列明，只按 D7 执行）。

## 三、常规发布（批次 → rc → 生产）

1. **映射与范围**：按项目档案与指令取真实分支、版本与监控手册；范围 = 上个生产 tag（含 hotfix）..当前候选，按「关联 issue：#N」归位（多单组按 GitHub 原生 `subIssues` 与 PR 元数据 `关联 issue：#子单` / `#父单` + `源自` 核齐，见 [parent-issue](parent-issue.md) §二），**直接干手工列入**，显式处置搭车项，排除已随 hotfix 上线提交。
2. **批次测试与 rc**：候选 HEAD 部署测试跑回归与跨单验收（新合即失效，最终 tag 前重跑）；通过提交打附注 `-rc.1` 构建验收（不做 15 分钟监控）。
3. **D6、部署与监控**：摆齐 [20-decisions](../20-decisions.md) D6；批准后同提交打最终附注 tag，只从该 tag 部署并监控 15 分钟（异常按 L0-4 停报，**不自动回滚**）；通过后按 §五做快照、按 [15-records](../15-records.md) §三回填本批全部 issue/父单发布链并摆上线分拣卡确认转「待验证」或摘标关单（未分拣不宣称闭合）。

## 四、批次测试失败修复（fix）

1. 失败按 L0-4 停并按 [15-records](../15-records.md) §二留证，凭真实日志 / 验收定位归属。
2. 从当前候选切 `fix/<N>-<slug>`（直接干 `fix/<slug>`），**不回冻结 issue / task 分支**；最小修复走 D4 合回候选，**「待上线」不回退**；合回后重跑批次（范围 / 回滚变则重摆 D6）。

## 五、生产分支快照（main 分叉处理）

1. `git fetch origin --tags`，核成功附注 tag（`git tag -a`）与生产分支提交。
2. **`mainline` 可快进**：快进生产分支至最终 tag 同一提交。
3. **`three-tier` / `staging` 分叉**：在独立 worktree 以成功 tag 树为内容、原生产 HEAD 与 tag 提交为双父建快照提交并推送（保 `git describe` 祖先链），不移 tag、不碰主仓。
4. **核树一致**：`git fetch` 后 `git diff --quiet <tag> origin/<prod>` 须退出码 0；后续提交进开发线，不倒灌 tag。

## 六、生产应急（热修 hotfix / 回滚 rollback）

### 1. 热修（hotfix，须已有至少 1 颗真实生产 tag）

1. **基线与最小修复**：从最近真实生产 tag 开独立 worktree `hotfix/<tag>-<slug>`（**不从 staging / 集成 / 生产 HEAD 切**），只修该缺陷不夹带下一批改动。
2. **临时 tag 验证**：修复提交打临时 tag（如 `v2026.11.03-hotfix.1`），仅从该 tag 构建验证并贴原发布记录。
3. **D4 合回与发版**：按 `delivery` 拓扑走 D4 合回开发线（列生产 tag / 修复提交 / 临时 tag / 验证）；不立即打生产 tag，跟下班车走 rc / 批次 / D6；`three-tier` 验过后补同口径成功快照再 merge 回集成与候选，禁 cherry-pick 断祖先链；持续回填原发布记录。

### 2. 回滚（rollback，生产崩溃、监控异常或验收失败）

1. **停住核证（L0-4）**：立即停受影响动作并报事实，**不自动回滚、不静默重试、不改写通过**；收集监控 / 日志 / 失败原文，核上一生产 tag / 快照真实可用且树一致（首次无上一 tag 核部署前快照或原恢复方案）。
2. **D7 确认与执行**：按 [20-decisions](../20-decisions.md) D7 获明确「回滚」后才从目标 tag / 产物重部署并验证身份与健康；**不删 / 不移失败 tag**，不推进成功快照。
3. **收口**：回滚结果与原因记原发布记录（保持 open 直到收口）；根因另开 bug 单或走 §六.1 hotfix。

## 七、常见坑与指针

- **坑**：`delivery: none` 误以为可随意删/移 tag；从 HEAD 构建或 rc ≠ 最终 tag；批次失败退「待上线」或在冻结分支续提；拿标签/tag 当已验证；异常自动回滚或无生产 tag 虚构「回滚上一 tag」；`three-tier` 用 cherry-pick 断链或用 merge/reset/read-tree 覆盖生产分支。
- **指针**：D4 / D6 / D7 / L0-1 / L0-4（[00-constitution](../00-constitution.md)、[20-decisions](../20-decisions.md)）、[10-stages](../10-stages.md) §三、[15-records](../15-records.md) §四、[labels](labels.md)。
