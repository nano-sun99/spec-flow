# 规格草案：极简 PR 驱动发版流（解耦研发进度与发布队列、先审后测、无 Issue 直接干零附属操作）

- **日期**：2026-12-31
- **状态**：**草案（Draft）** — 记录 2026-12-31 讨论、5 路行业调研（含审测返修闭环专项）、PR #287 评估评论修补与「先审后测」共识更新，**尚未过 D1 范围确认、未进方案寻优、未进 D2 选审、禁止合并**
- **目标分支**：`main`（基线 `20c2b5d`）
- **形态**：**无页面**（规范文档瘦身 + 接入工具同步 + 单测 / Eval 同步）；**默认 `N=1`**（待 D1 / D2 复核是否需拆分）；**观察式例外**：无
- **关联长期 ADR**：待定（待 D1 拍板后按 [adr.md](../../references/25-standards/adr.md) 决定是否新建正式 ADR 并部分取代旧发布/标签条款；未拍板前不建生效 ADR）
- **治理组件预判**（按 [spec-governance.md](../../references/25-standards/spec-governance.md)）：
  - **精简底座**：已启用（`§三` 4 列决定表、`§四` 反熵增三问初稿、`§六` 可推翻业务例子、`§七` 验收初稿与待拍板清单）。
  - **组件 1（跨切面范围盘点表）**：不触发（非跨业务 CRUD 入口或租户/角色分层权控）。
  - **组件 2（多文档 / ADR / 派生视图治理）**：待 D1 拍板确定新建正式 ADR 时原位升格（底座 ID `RL-1`–`RL-7` 零重编）。
  - **组件 3（替换式变更 manifest）**：本 Draft 设计 PR 不触发（仅纯新增本草案文件，未改动 `main` 既有文件）；未来实施 PR 修改既有 `release.md` / `labels.md` / `10-stages.md` / `15-records.md` / `20-decisions.md` / `50-adapters/` / `scripts/adopt.py` / Eval 时触发组件 3。

---

## 一、背景、目标与非目标

> 本节仅作背景与目标说明，不含规范性条款，不作为规则权威来源。

### 背景与真实痛点

在高频使用 AI Coding Agent 交付的日常实践中，大量需求属于边界清晰、无须开 Spec / 建 Issue 的「直接干（Direct）」PR，与有 Issue 的多 PR 需求并行推进。现行 `spec-flow` 发布体系（[release.md](../../references/25-standards/release.md)、[labels.md](../../references/25-standards/labels.md)、[direct.md](../../references/30-playbooks/direct.md)）暴露出三类根源性摩擦：

1. **Issue 绑死发布，无 Issue 直接干没有位置**：现行发版队列以 Issue 的 `待上线` 标签为输入源，无 Issue 直接干只能靠「在发布记录手工列入」，漏记或漏摘即与实际提交脱节。
2. **长命 `dev` / `staging` / `three-tier` 分支把「测试环境」与「发版队列」混在同一条分支**：当多个 PR 同在 `dev`/`staging` 上联调时，只要其中 1 个 PR（如 PR C）测挂或被临时喊停，就形成「队头阻塞（Poisoned `dev`）」——要么拖死已测通的 PR A/B，要么被迫做 `revert` 或跨分支 `cherry-pick` 拆弹；且经由 `dev → main` 晋级 PR 发版会吞掉 GitHub 原生 Release Notes 里的单个直接干 PR 明细。
3. **附属操作过重**：维护长命环境分支衍生出多层晋级仪式、手工 `release: v...` 账本，以及上线后逐单摘 `待上线` / 转 `待验证` 的人工分拣税。

### 核心原则与目标

- **立住核心三元分工原则**：**PR 说明改了什么，固定提交 SHA 说明批准发什么，生产验证说明实际跑什么——三者不能互相代替**。每个普通 PR 保持零额外发版登记，将核对集中在每次发版与少数异常。
- **首版范围聚焦**：首版聚焦 `mainline` 常规发版与热修例外；将 `train` 拓扑引入与旧 `staging` / `three-tier` 拓扑的彻底退役拆开另行决定，不一步硬切。
- **职责清晰拆开**：
  - 保留 **Issue 研发阶段标签**（`未开始` / `进行中` / `待测试` + `等拍板` / `受阻`），仅用于看研发进度；普通单测通合入 `main` 即关单，不再承担「待发布队列」职责（明确约定需线上验证的少数例外保留独立未结责任载体）。
  - 拆开「Open PRs（尚未就绪）」「相对生产真实运行基线的 `main` 候选预览（待核发）」「不可变 Tag / GitHub Release（制品快照）」与「生产真实运行基线（经部署与健康验证推进的线上实际版本）」，让有单与无 Issue 直接干 100% 平等纳入发版。
- **先审后测（审 → 测 → 合）**：主流程按「本地/CI 绿开 PR → D4 ① 审修定稿 → 同步最新 `origin/main` → 占锁上测试环境实测 → D4 ② 确认合入并关单释锁」组织，使审修阶段完全并行、不挤占共享测试环境。
- **零重基建落地并封堵实战漏洞**：不依赖大厂 Feature Flag 平台、镜像 Digest 晋级、`.changesets/` 文件或严格 Conventional Commits 前缀，仅凭 Git + GitHub 原生能力兼容单套共享测试环境，并针对候选漂移（批 A 发 A+B）、制品快照冒充线上版本、CI 触发断链、测旧分支、测试环境并发覆写、共享 DB 脏迁移、合后撤回净效果与丢责、半成品混入、无标 PR 漏记、紧急热修去重与老仓切轨在途对账等关键工程坑给出机械防呆解法。

### 非目标

- 不修改 `references/00-constitution.md`（L0-1 至 L0-8 零改动；不可变 Tag、发布与回滚由用户明确确认的红线保持不变）。
- 首版不一步硬切退役既有 `staging` / `three-tier` 拓扑，亦不废除 [20-decisions.md](../../references/20-decisions.md) 的 `D5` 及其对既有 `staging` 仓的现行约束；`train` 拓扑与旧拓扑彻底退役拆开另行决定。
- 不要求所有仓引入 Feature Flag 平台、`Release Please`（会静默吞掉非规范前缀的直接干 PR）或 `Changesets`（对单仓小改附加文件税）。
- 不向目标下游仓私建脚本或机器人（继续守 [50-adapters/README.md](../../references/50-adapters/README.md) §四「默认资产边界与可执行资产升级闸」）。
- 本 Draft PR 阶段不改动 `main` 任何现行规则、脚本、README 或 Eval。

---

## 二、行业与 AI 厂商调研证据摘要（2026-12-31 行业调研）

本草案综合调研了 16 家顶级工程团队与 AI 厂商的公开工程实践、2024–2026 GitHub 生态工具实测，以及「审完测出 bug 返修循环简化」专项调研，剥离需要重型平台团队的基础设施后，收敛出 5 条关键取舍：

| 调研维度 | 关键代表与一手实践 | 对本方案的直接取舍 |
|---|---|---|
| **AI 厂商高频 PR 实践** | **OpenAI**（*Harness engineering*，1,500+ PR 零手写代码）、**Anthropic**（*Claude Ship* / *PR Steward* / *Scion*）、**Cursor**（*Rollouts* / *Bugbot*）、**Vercel**（*Agent responsibly*） | **全部以合入主干的 PR/Commit 为发布单位，不要求每条 PR 建 Issue**；低风险机械检查交确定性护栏，人类守高风险与发布拍板。重型开关平台与自定义 VCS 属于大厂基建，小团队不照搬。 |
| **高口碑低仪式产品团队** | **Linear**（`linear-release-action` 反向扫 Git 回写关联 Issue，无单 PR 零报错；2026 年转向风险分层评审与增量快速通道）、**37signals / Basecamp**（拒绝 Backlog；先部署未合并分支到 Beta/Rollout 验证再合 `main`）、**Shopify / Stripe / Sentry / PostHog** | 发版清单由 Git 历史自动推导而非人工翻看板；**无任何一家把「可随时污染的共享 `dev/staging` 分支」当成强制发版晋级队列**。 |
| **单套测试环境零污染解法** | **GitHub 自身**（2012 起 *Deploy before Merge*，2023 开源 `github/branch-deploy`）+ Martin Fowler（*Branching Patterns* 批评长命环境分支）+ Meta / Google 放弃手工 cherry-pick 队列 | **Deploy-before-Merge 叠加先审后测**：先完成 D4 ① 审修再占锁部署 PR 分支实测，测挂不污染 `main`；注意 `github/branch-deploy` 默认锁仅覆部署过程，覆盖至合入自动解锁须另配 `unlock-on-merge`，全窗口验收锁与环境实际 SHA 校验须配套落地。 |
| **零附属操作打 Tag 工具对比** | 横向对比 **GitHub Native `gh release create --target <sha> --notes-start-tag <prod_tag> --generate-notes` + `.github/release.yml`** vs **Release Drafter v8.1.0** vs **Release Please v4** vs **Changesets** | **默认原生清单 + 固定 SHA 发布，Drafter 作可选只读预览面板**：每个 PR 0 附属操作，发版对 D6 批准 SHA 打不可变 Tag；区分 `.github/release.yml`（末尾 `labels: ["*"]` 兜底）与 Release Drafter v8.1.0（须配无 `when`/无标签条件兜底分类）；`Immutable Releases` 仅防发布后篡改，不防首次打错 SHA；工作流使用默认 `GITHUB_TOKEN` 发布 Release 同样不会触发第二条 `on: release: [published]` 工作流。避开会静默丢直接干的 `Release Please` 与多文件税的 `Changesets`。 |
| **审后测出 bug 返修循环简化** | **Google Critique / Gerrit**（Snapshot 增量对比 + `copyCondition` 声明式保留非代码变动审批）、**GitHub**（`Require approval of the most recent reviewable push` 避免盲清全部审批）、**GitLab**（`selective_code_owner_removals`、`resource_group`）、**Meta**（PTS 预测性定向测试）、**OpenAI / Stripe Minions / Anthropic `/verify` / Cursor**（Worktree 本地自验左移） | **绝不 0 审直合（防 Commit Smuggling 与 AI 吞错作弊）**，但通过三招压缩摩擦：① 复用本仓 `scripts/review-prep.py --round 2 --prev-head <approved_head>` 做**风险门控的增量 `light` 快审绿道**（不改历史、只审增量 diff）；② 共享测试环境设**有界原地热修租约（≤30 分钟 / ≤2 轮）+ 三明治定向复测**，原地测绿再过增量快审（0 修改免重测），超界立即退场防队头阻塞；③ **Worktree 本地左移自验**把 ~80% 运行时缺陷挡在进共享环境之前；以 `--match-head-commit <SHA>` 物理钉死 `Reviewed SHA == Tested SHA == Merged SHA`。 |

### 主要参考出处

- OpenAI — *Harness engineering: leveraging Codex in an agent-first world*：https://openai.com/index/harness-engineering/
- Anthropic — *Introducing Claude Ship*、*Redesigning source control* & *Claude Code Best Practices*：https://claude.com/resources/articles/introducing-claude-ship · https://www.anthropic.com/engineering/redesigning-source-control · https://code.claude.com/docs/best-practices
- Stripe — *Minions: Stripe's one-shot, end-to-end coding agents*：https://stripe.dev/blog/minions-stripes-one-shot-end-to-end-coding-agents
- Google / Gerrit — *SWE Book Ch.19 Critique* & *Gerrit `copyCondition`*：https://abseil.io/resources/swe-book/html/ch19.html · https://gerrit-review.googlesource.com/Documentation/config-labels.html
- GitHub — *Branch Deployments (`github/branch-deploy`)*、*Last Pusher Protection*、*Generated Release Notes* & *Immutable Releases*：https://github.com/github/branch-deploy/blob/main/docs/locks.md · https://github.blog/changelog/2022-10-20-new-branch-protections-last-pusher-and-locked-branch/ · https://docs.github.com/en/repositories/releasing-projects-on-github/automatically-generated-release-notes · https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository/preventing-changes-to-your-releases
- Release Drafter (`@v8`)：https://github.com/release-drafter/release-drafter
- Linear — `linear-release-action` & *Code review at Linear (2026)*：https://github.com/linear/linear-release-action · https://linear.app/blog/code-review-at-linear
- 37signals — *Beyond the default Rails environments*（Deploy before Merge）：https://signalvnoise.com/posts/3120-beyond-the-default-rails-environments
- Martin Fowler — *Patterns for Managing Source Code Branches*：https://martinfowler.com/articles/branching-patterns.html

---

## 三、草案决定表（精简底座 4 列，待 D1 逐条拍板）

| ID | 决定（一句话） | 来源（原话 / 日期） | 状态 |
|---|---|---|---|
| `RL-1` | **三元分工与发布唯一原子单元**：立住「**PR 说明改了什么，固定提交 SHA 说明批准发什么，生产验证说明实际跑什么——三者不能互相代替**」；合入 `main` 的 PR 为发布唯一原子单元，有单与无 Issue 直接干平等进入发版区间，每个普通 PR 零额外发版登记，核对集中在每次发版与少数异常；`mainline` 废除「直接干手工列入发布记录」与手工 `release: v...` Issue 账本 | 用户诉求 + 2026-12-31 调研 + PR #287 评估总论 | 待核 |
| `RL-2` | **研发进度、制品快照与线上真实基线彻底解耦**：保留 Issue 研发标签（`未开始` / `进行中` / `待测试` + 卡点 `等拍板` / `受阻`，`待测试` 于 D4 ① 审修定稿准备占锁提测时挂上），`mainline` 废除 `待上线`；普通单测通合入 `main` 即关单，明确约定须线上验项的例外保留独立未结责任载体（如 `待验证` 或未关跟踪项、标明负责人与期限，不塞进无人跟进的 Release Notes）；区分 Open PRs（不能发）、`<live_prod_tag>..main` 候选预览（待核发）、Published Releases（不可变制品快照）与**生产真实运行基线**（Deployments/Environment 最新 `success`） | 用户原话（2026-12-31）+ PR #287 P0-2 / Q2 评估修补 | 待核 |
| `RL-3` | **首版范围收窄为 `mainline` 常规发版 + 热修例外**：将 **`train` 拓扑** 引入与旧 **`staging` / `three-tier` 拓扑彻底退役** 拆开另行决定、不一步硬切；在旧路径清空退役前，既有 `staging` / `three-tier` 仓与 [20-decisions.md](../../references/20-decisions.md) 的 `D5` 编号及现行约束继续保留，待旧路径清空后再将 `D5` 标退役 | PR #287 范围收敛评审 + 用户共识（2026-12-31） | 待核 |
| `RL-4` | **默认「先审后测（审 → 测 → 合）」、全窗口验收锁与审后测挂最小返修闭环**：本地/CI 绿开 PR（`进行中`） → D4 ① 审修定稿（并行不占共享测试环境） → 同步最新 `origin/main` → 挂 `待测试` 并占全窗口互斥锁（覆盖「部署 → 人工/集成验收 → 合并或放弃」；`github/branch-deploy` 默认锁仅覆部署过程，合并解锁须另配 `unlock-on-merge`；`待测试` 标签不是互斥锁也管不到无单 PR）上测试环境实测并核对三元组（**环境实际运行 SHA、PR head SHA、同步基线**；环境被覆盖或同步产生新 SHA 时旧验收自动失效） → 实测通过后 D4 ② 确认合入并关单释锁；无跨验收窗口锁能力的仓只承诺**单人串行测试**；支持开发期联调/看 UI 例外（不视作最终验收，D4 ① 审修 0 修改且三元组未变免重测）；审后测挂按 `§5.4` 执行**有界原地热修租约（≤30 分钟 / ≤2 轮，超界立即退场释锁）+ 复用 `review-prep.py --round 2` 风险门控增量 `light` 快审绿道（不改历史、≤40 净行/≤3 文件/零高危）+ 三明治定向复测**，物理钉死 `Reviewed SHA == Tested SHA == Merged SHA`（`--match-head-commit`）；多 PR 强耦合大需求仍先收拢在 `issue/<N>` 以 1 张总 PR 提测合入；部署平台写死 `dev` 分支时不给 `dev` 设常设免确认 force-push 授权，仍守 L0-1 明确确认 | 用户最新共识「默认先审后测」+ PR #287 P1-2 / Q4 修补 + 2026-12-31 审测闭环专项调研 | 待核 |
| `RL-5` | **D6 固定 SHA 钉扎、制品快照与生产基线分离及 CI 触发防呆**：仓 Ruleset 开启 `Require PR before merging`、`Require branches to be up to date before merging`、`Squash and merge` 与 `Immutable releases`（注：仅防事后篡改，不防第一次打错 SHA）；D6 绑定 **4 要素（生产当前真实运行基线、已验固定候选 SHA、变更清单、回滚目标）**，沿用现行 D6 失效规则（候选前进即停重核重验）；打标/发 Release 只对获批 SHA 执行（如 `gh release create <tag> --target <approved_sha> --notes-start-tag <live_prod_tag> --generate-notes`），发前核实远端无指向 ≠ `<approved_sha>` 的同名 tag（有冲突立即停发）；默认原生预览清单（`.github/release.yml` 末尾 `labels: ["*"]` 兜底），可选 `Release Drafter v8.1.0`（须配无 `when`/无标签条件兜底分类）仅作**实时只读预览面板**、禁止盲点 Publish 替代 D6 固定 SHA；仅当**生产部署成功 + 健康验证通过**后才推进生产真实运行基线，失败/状态未知/按 D7 回滚时保留失败 tag 原位不删不移且绝不推进基线，下批清单起点与 `--notes-start-tag` 必取当前真实线上成功基线；明确 CI 触发口径——工作流用默认 `GITHUB_TOKEN` 发布 Release 同样不能触发第二条 `on: release: types: [published]` 工作流，自动串联生产部署须在同一工作流、`workflow_call` 或使用 GitHub App Token / PAT | PR #287 P0-1 / P0-2 / 技术勘误 1–2 / Q1 修补 | 待核 |
| `RL-6` | **实战漏洞兜底纪律（撤回净核实 + 撤回不丢责 + 热修例外）**：共享测试 DB 迁移坚持 Expand-and-Contract 向下兼容；事前延后留 Open PR 挂 `等拍板` 不合 `main`；合后撤回走原生 `Revert` 并保留完整合入/撤回流水，**禁止用 `git merge-base --is-ancestor` 证明已上线**（仅证历史出现过，如本仓 `#91` 被 `#92` 完整撤回时 `is-ancestor` 与净 diff 为 0 可同时成立），批次含 Revert / 部分撤回 / 依赖项须核对相对生产基线的净 diff（`git diff <live_prod_tag>..<candidate_sha>`）并**重测本批**（且 Drafter PR 去重不等于撤回抵消），仍承诺未来交付的被撤回需求撤回时必须重开原单或建后续跟踪单 / Draft PR 并标明负责人与目标日期；纯文档/杂务分组隔离且无标 PR 落入各自兜底分类；热修从**生产真实运行基线**切 `hotfix/` 验完打补丁 Tag 发生产并经验证推进生产基线后 D4 合回 `main`，在下批常规清单中按最新生产基线与热修提交去重排除 | PR #287 P1-1 / P1-3 修补 + 漏洞排查 | 待核 |
| `RL-7` | **老仓切轨在途对账与本仓同步范围**：不采用「老仓首次切入仅补打 1 颗基线 Tag」的简化做法，老仓切入 `mainline` 前须逐项对账**旧候选分支独有改动、未完 PR 与线上待验项**，保证旧在途不漏、未完不混、热修不重复计入，不能完成对账的仓继续保留旧路径；`references/00-constitution.md`（L0-1 至 L0-8）零改动；未来实施时按组件 3 提交 manifest 并同步 `adopt.py`、双语 README 与受影响 Eval | PR #287 P1-3 修补 + `AGENTS.md` 规矩 4–6 | 待核 |

---

## 四、反熵增三问初稿

1. **已有重叠盘点**：
   - `labels.md` 中 `mainline` 路径的 `待上线` 与 Git 区间 `<live_prod_tag>..main` 表达同一份「已合待发」事实，造成双源漂移且遗漏无 Issue 直接干；
   - `direct.md` 的「直接干手工列入发布记录」及手工 `release: v...` Issue 账本，与 GitHub 原生 PR-to-Release 汇总及生产真实运行基线完全重叠；
   - 长命 `staging` / `three-tier` 分支用分支拓扑硬扛测试隔离与发版队列，带来 D5、合入预演树、双父快照与人工挑车厢等复杂度——但既有旧仓存在在途依赖，须拆开另行退役而非首版一步硬切。
2. **减法清单（严格区分「首版落地即删」与「拆开另行决定」）**：
   - **首版落地瘦身（`mainline` 路径）**：
     - 删减 `labels.md` 中 `mainline` 拓扑的 `待上线` 阶段标签与全员逐单「上线分拣摘标」仪式（仅对约定须线上验项的少数例外保留未结责任载体，见 Q2）；
     - 废除 `mainline` 下 `release.md` / `direct.md` 的「直接干手工列入发布记录」与手工 `release: v...` Issue 账本；
     - 调整 `mainline` 合入前节奏为「默认先审后测（审 → 测 → 合）」，削减审修返工导致的共享测试环境反复重部署与排队税。
   - **拆开另行决定（首版不硬切，保留现行约束）**：
     - 既有 `delivery: staging` / `three-tier` 拓扑及其配套的合入预演树、双父生产快照；
     - [20-decisions.md](../../references/20-decisions.md) 中的 **`D5`（整条 issue 合入 staging）** 保留编号与现行对既有 `staging` 仓的约束，待旧路径清空退役后再标「已退役」（不动 `D6`/`D7` 编号）；
     - 面向多天封板 QA 的 `train` 拓扑另案设计。
3. **现状真身落点（预计未来实施涉及文件）**：
   - 规范唯一正文：[references/25-standards/release.md](../../references/25-standards/release.md)、[references/25-standards/labels.md](../../references/25-standards/labels.md)
   - 核心协议同步：[references/10-stages.md](../../references/10-stages.md)、[references/15-records.md](../../references/15-records.md)、[references/20-decisions.md](../../references/20-decisions.md)（首版保留 `D5` 现行约束，更新 `D4` 先审后测与 `D6` 4 要素/固定 SHA/生产基线）
   - 走法与接入同步：[references/30-playbooks/direct.md](../../references/30-playbooks/direct.md)、[references/30-playbooks/issue.md](../../references/30-playbooks/issue.md)、[references/50-adapters/README.md](../../references/50-adapters/README.md)、`scripts/adopt.py`、`scripts/specflow_meta.py`
   - 衍生文档与守护：`README.md`、`README.zh-CN.md`、`references/README.md`、`docs/decisions/`（新 ADR + 索引）、`references/40-cases/`、受影响 Eval 与单测。

---

## 五、端到端主路与关键实战漏洞封堵矩阵

> **核心原则**：**PR 说明改了什么，固定提交 SHA 说明批准发什么，生产验证说明实际跑什么——三者不能互相代替**。每个普通 PR 零额外发版登记，核对集中在每次发版与少数异常。

### 5.1 核心闭环（`mainline` 主力模式：默认「先审后测（审 → 测 → 合）」）

```text
[1. 开发与 D4 ① 审修（Open PR，`进行中`）]
         ── 本地 / CI 绿开 PR，D4 ① 审修定稿全程并行，不占用共享测试环境、不进 main
         │
         │ 动作 ①：D4 ① 审修定稿 → 同步最新 origin/main → 挂 `待测试` 标、占测试环境全窗口独占锁
         │         （锁覆盖「部署 → 人工/集成验收 → 合并或放弃」），部署 PR 分支实测
         ▼
[2. 测试环境验收通过]
         ── 记录并核对三元组：环境实际运行 SHA / PR head SHA / 同步基线
         ── 环境被覆盖或同步产生新 SHA 时旧验收自动失效；测挂则释锁留在 Open PR 原地修（见 §5.4）
         │
         │ 动作 ②：实测通过 → D4 ② 确认后 Squash Merge 进 main（普通单同轮摘标关单，释放测试环境锁）
         ▼
[3. 已在 main 待核发候选]
         ── 自动进入 `<live_prod_tag>..main` 预览清单（或可选只读 Drafter 面板），有单 + 直接干 100% 汇总
         ── 仅作实时只读预览，不是批准快照，禁止盲点 Publish 替代固定 SHA
         │
         │ 动作 ③：D6 锁定 4 要素（生产真实运行基线 / 已验固定 <approved_sha> / 净清单 / 回滚目标）
         │         候选前进即失效重核重验；核实远端无指向 ≠ <approved_sha> 的同名 tag
         │         对批准 SHA 打不可变 Release：
         │         `gh release create <tag> --target <approved_sha> --notes-start-tag <live_prod_tag> --generate-notes`
         ▼
[4. 不可变制品快照（Tag / GitHub Release）]
         ── 仅代表已锁定不可篡改的构建制品，不等同线上实际运行版本
         ── 自动串联生产部署须走同工作流 / workflow_call / GitHub App Token（非默认 GITHUB_TOKEN 跨工作流）
         │
         │ 动作 ④：生产部署成功 + 健康验证通过 → 推进生产真实运行基线（Deployments/Environment 最新 success）
         │         部署失败 / 状态未知 / 按 D7 回滚 → 保留失败 tag 原位不删不移、绝不推进基线
         ▼
[5. 生产真实运行基线（<live_prod_tag> = 线上实际版本）]
         ── 下一批清单起点与 `--notes-start-tag` 严格取当前真实线上成功基线
```

- **开发期联调 / 看 UI 例外**：开发阶段确需借共享测试环境联调或核对 UI 时，可临时上环境，但**不视作最终验收**；若后续 D4 ① 审修 **0 修改** 且三元组（环境实际运行 SHA、PR head SHA、同步基线）均未变化，可免重测；只要审修产生新提交、环境被覆盖或 `origin/main` 前进引起同步重演，必须按主路重新占锁实测。

### 5.2 研发进度 vs 制品快照 vs 线上真实运行状态对照表

| 业务问题 | 唯一查看入口（有单 + 直接干统一） | 内部状态与硬边界说明 |
|---|---|---|
| **研发做到哪一步了？** | **Open Issues**（保留研发标签） | `未开始` → `进行中`（开发与 D4 ① 审修） → `待测试`（审修定稿同步 `main` 占锁实测时挂上），可叠 `等拍板` / `受阻`；普通单测通合入即关单，约定须线上验项的例外保留未结责任载体（如 `待验证` + 负责人与期限） |
| **🔴 哪些现在不能发布？** | **Open PRs** | 未开发完、D4 ① 审修中、测试中/测挂返修、测通但排期延后（挂 `等拍板` 暂不合 `main`） |
| **🟢 哪些候选已进 `main`、待 D6 核发？** | **原生 `/compare/<live_prod_tag>...main`**（或可选只读 Drafter 预览面板） | 起点为**当前真实线上成功基线** `<live_prod_tag>`（非盲取最新 tag）；有单 + 直接干 100% 自动汇总；仅作实时只读预览，不是 D6 批准快照 |
| **📦 哪些已打出不可变制品快照？** | **GitHub `/releases` 已发布正式版本** | 每个不可变 Tag / Release 对应永久制品快照，**不等同于线上实际运行版本**；部署失败或回滚时原位保留不删不移 |
| **✅ 线上实际正在运行哪一版？** | **生产真实运行基线**（如 GitHub Deployments / Environment 最新 `success` 对应 Tag） | 仅在生产部署成功 + 健康验证通过后推进；含 Revert 批次以相对基线净 diff（`git diff <live_prod_tag>..<candidate_sha>`）与完整合入/撤回流水核实，**禁止**仅凭 `git merge-base --is-ancestor` 推定已上线 |

### 5.3 关键实战漏洞与机械封堵表

| # | 实战漏洞 | 失败后果 | 封堵机制（低附属操作） |
|---|---|---|---|
| 1 | **批 A 发 A+B（候选漂移 / 盲点草稿 / 同名 Tag 冲突）** | D6 批准后又有新 PR 合入 `main`，盲点 Draft Publish 或对分支名打标把未批改动夹带上线 | ① D6 绑定 4 要素（真实线上基线、已验固定 `<approved_sha>`、净清单、回滚目标），候选前进即失效重核重验；② 打标只对 `<approved_sha>` 执行（`gh release create <tag> --target <approved_sha> --notes-start-tag <live_prod_tag> --generate-notes`），发前核实远端无指向 ≠ `<approved_sha>` 的同名 tag；③ Release Drafter 草稿仅为只读预览面板、禁止盲点 Publish 替代固定 SHA；④ 明确 `Immutable Releases` 只防事后篡改，不防第一次打错 SHA |
| 2 | **Release 冒充线上真实版本 & `GITHUB_TOKEN` 触发断链** | 部署失败或回滚后误把失败 tag 当线上版本，下批漏算 `v1→v2`；或工作流用默认 `GITHUB_TOKEN` 发 Release 导致下游部署不触发 | ① 严格拆开不可变 Tag/Release（制品快照）与生产真实运行基线（Deployments/Environment 最新 `success`），仅部署成功 + 健康验证通过后推进基线；失败/未知/D7 回滚保留失败 tag 原位但绝不推进基线，下批起点与 `--notes-start-tag` 仍取真实线上基线（如回滚回 `v1` 后下次仍从 `v1` 起算）；② 区分人工点击 / PAT / App Token 与默认 `GITHUB_TOKEN`：默认 `GITHUB_TOKEN` 发 Release 同样不能触发第二条 `on: release: types: [published]` 工作流，自动串联须走同工作流、`workflow_call` 或 GitHub App Token / PAT |
| 3 | **测旧分支（Merge Skew）** | PR B 基于旧 `main` 测绿后合并，与先合的 PR A 冲突或回归；或同步后未重测即合 | ① 审修定稿、占锁提测前同步最新 `origin/main`；② 仓 Ruleset 开启 `Require branches to be up to date before merging`；③ 分支同步产生新 SHA 时旧验收自动失效（**分支已同步不等于新版已实测**），必须重测并刷新验收三元组 |
| 4 | **测试环境并发覆盖与验收失锚** | 两人/两 Agent（含同账号并发）同时推测试环境，后者静默顶掉前者，实际验的是错版 | ① 互斥锁必须覆盖**「部署 → 人工/集成验收 → 合并或放弃」全窗口**（注明 `github/branch-deploy` 默认锁仅覆部署过程，合并自动解锁须另配 `unlock-on-merge`，且失败/放弃须显式释锁）；② 明确 `待测试` Issue 标签**不是**互斥锁，也管不到无单 PR；③ 验收记录并核对三元组（**环境实际运行 SHA、PR head SHA、同步基线**），环境被覆盖即失效；④ 无跨验收窗口锁能力的仓，规范只承诺**单人串行测试**，不假装靠标签防并发覆盖 |
| 5 | **共享测试 DB 脏 Schema** | 废弃 PR 留下破坏性迁移，污染后续所有 PR 测试 | 迁移守 Expand-and-Contract 向下兼容（先增后删），并保留测试库回滚/重刷兜底 |
| 6 | **合后撤回净效果失真与撤回丢责** | 误信 `is-ancestor` 以为已撤回需求仍在线上；部分撤回/依赖残留未重测出事故；被撤回需求周末无人跟进丢失 | ① **禁止以 `git merge-base --is-ancestor` 推定已上线**（仅证历史出现过，如本仓 `#91` 被 `#92` 完整撤回时 `is-ancestor` 为真与净 diff 为 0 可同时成立）；② 事前延后留 Open PR 挂 `等拍板` 不合 `main`；事后撤回走原生 `Revert` 并保留完整合入/撤回流水；③ 批次含 Revert / 部分撤回 / 依赖项须核对 `git diff <live_prod_tag>..<candidate_sha>` 净 diff 并**重测本批**（且 Drafter PR 去重不等于撤回抵消）；④ 仍承诺未来交付的被撤回需求，撤回时必须重开原单或建后续跟踪单 / Draft PR，标明负责人与目标日期 |
| 7 | **多 PR 强耦合大需求半成品** | 大需求拆 3 PR，先合 2 个导致半成品被打包上线 | 多 PR 强耦合大需求照旧在 `issue/<N>` 集成分支收拢子 PR，整条完结后以 **1 张 `issue/<N> → main` 总 PR** 走「审 → 测 → 合」一次性合 `main` |
| 8 | **纯文档 / 杂务混入与无标 PR 漏记** | 只改 README 误触发发版讨论；或配置混写导致无标签直接干 PR 被静默漏掉 | 区分两条工具链的兜底写法：① GitHub 原生 `.github/release.yml` 将 `docs`/`chore`/`test` 归入折叠区，末尾配 `labels: ["*"]` 兜底接住无标 PR；② Release Drafter v8.1.0 带标签条件匹配不到无标签 PR，须配**无 `when` / 无标签条件的兜底分类**，禁止混写 |
| 9 | **线上紧急热修与下批重复计入** | 线上崩溃时 `main` 已有下班车新功能；热修合回 `main` 后下批常规清单重复列项 | 从**生产真实运行基线**（`<live_prod_tag>`）切 `hotfix/` → 验完打补丁 Tag 发生产并经部署+健康验证后推进生产基线 → D4 合回 `main`；下批常规清单以已推进的最新生产基线起算，并按热修补丁提交去重排除，同时核对相对最新生产基线的净 diff |
| 10 | **老仓切轨在途漏算 / 混入与上线后追溯** | 仅补打 1 颗基线 Tag 导致旧候选在途改动漏发、联调未完 PR 混入或热修重复计入；上线验项落进 Release Notes 无人跟进 | ① 老仓切轨前逐项对账**旧候选分支独有改动、未完 PR 与线上待验项**，确保旧在途不漏、未完不混、热修不重计；不能完成对账的仓继续保留旧路径；② 常规追溯查生产基线对应 Release + 完整流水（可选自动补评 `Released in <tag>`）；约定必须线上验证的少数例外保留未结责任载体（如 `待验证` 或未关跟踪项）、负责人与期限，不塞进无人跟进的 Release Notes |

### 5.4 审后测试环境测出缺陷的最小化闭环（3 招压缩「改 → 审 → 测」摩擦）

> **核心守恒定律**：绝不因怕麻烦而允许「0 审直合」（防 Commit Smuggling 与 AI 吞异常/删断言作弊修法），也绝不拿旧 SHA 测试结果冒充新提交。通过以下 **3 招** 压缩重审、重排与返工成本，并以 `gh pr merge --match-head-commit <SHA>` 物理钉死 **`Reviewed SHA == Tested SHA == Merged SHA`**。

1. **有界原地热修租约 + 三明治定向复测（不重排、不锁死、防回归）**：
   - **原地保锁宽限期（Bounded Sticky Lease）**：审过进测试环境测出明确小 bug（预估 ≤15 分钟可原地修完）时，**先不退队释锁**，在**硬上限 `TTL = 30 分钟`、原地重推最多 `2 轮`** 内于当前 PR 分支**只追加** `fix(test): ...` 提交（**严禁 rebase / force-push**，保住原过审提交 `<approved_head>` 祖先链）。
   - **强制退场熔断**：超过 30 分钟 TTL、原地重修 2 轮仍红，或缺陷涉及破坏性 DB Schema、改冻结 Spec、跨模块重构、需等外部协助时，**立即退场并将测试环境回滚至基线 `origin/main` 释锁**，严防单套环境队头阻塞。
   - **三明治定向复测**：原地重推测试环境后刷新验收三元组，只跑 **① 本 bug 最小自动化回归用例（先红后绿）+ 原失败场景复测** + **② 固定 3–5 分钟核心主链路冒烟（防修 A 炸 B）**；仅当命中下方红道时升格全量回归。
2. **复用 `review-prep.py --round 2` 的风险门控增量快审绿道（不重审全篇，0 修改免再测）**：
   - **绿道条件（5 条全真，机器自动分流）**：① `<approved_head>` 为 `<new_head>` 的严格祖先（无 rebase/force-push）；② 增量 `<approved_head>..<new_head>` 净业务代码 **`≤ 40 行`**（调用现成 `scripts/review-prep.py --round 2 --prev-head <approved_head> --net-lines-threshold 40 --evidence-file <log> --evidence-after-commit`）且改动文件 **`≤ 3 个`**；③ 改动文件未命中新增高危路径（`DEFAULT_RISK_SEGMENTS` + 仓 `AGENTS.md` 高危路径）；④ 增量 diff **零命中** SQL DDL、并发原语与依赖清单改动；⑤ 附晚于 `<new_head>` 提交时间的本地回归证据（自动拦截 `EVIDENCE_STALE`）。
   - **绿道动作**：仅派 1 个全新只读 `light` 分身，**只审 `<approved_head>..<new_head>` 增量 diff**，专查两点：① 是真修根因而非吞错/删断言/特判作弊；② 无与本 bug 无关的越界夹带。
   - **两种无重测顺风路径**：
     - 定位明确小修：`本地修完 + 回归绿 → 跑增量 light 快审 → 原地推测试环境做定向复测 + 冒烟 → 绿了直接 D4 ② 合入释锁`（只部署 1 次）；
     - 需在共享环境调通：`在 30 分钟原地租约内改完并原地推测试环境做定向复测 + 冒烟绿 → 锁定 final_head 跑增量 light 快审 → 审过 0 修改 → 三 SHA 合一直接 D4 ② 合入释锁`（**无需再部署重测**）。
   - **纯无冲突同步豁免**：若仅因 `origin/main` 前进做了无冲突纯同步（零业务语义变更），免重审代码逻辑，仅须确保同步后新 SHA 通过测试验证。
   - **红道 Fail-Closed 升格**：任一绿道阈值越线（`> 40` 净行、触及高危路径/DDL/并发/依赖、发生 rebase 断链或进入第 3 轮修复），自动 Fail-Closed 升格 `heavy` 双路复审并执行全量回归。
3. **源头左移：Worktree 本地最小自验门禁（把 ~80% 运行时缺陷挡在共享环境门外）**：
   - 推荐各业务仓在已有独立 worktree 中渐进落盘低成本本地左移自验（不强求云端 Preview 预算、按 `50-adapters` §四不擅自向目标仓塞脚本）：按 worktree 隔离本地依赖（如 `docker compose -p wt-<N>` / Testcontainers 跑真实迁移与 DB）+ 轻量接口契约校验 +（有页面时）Playwright / CDP 关键路径无头冒烟，并通过 `--evidence-file <log> --evidence-after-commit` 机械绑定到 `review-prep.py`；本地自修硬封顶 **3 轮**，不把已知运行时坑带进唯一共享测试环境。

---

## 六、可推翻的具体业务例子（端到端走查）

> **场景**：某 Web 业务仓仅 1 套共享测试环境，当前**生产真实运行基线**为 `v1.2.0`（Deployments 最新 `success`），周二至周五并行发生 6 件事：
> - **A（有 Issue `#12`，拆 2 个子 PR）**：新审批流；
> - **B（无 Issue 直接干）**：紧急修登录报错；
> - **C（无 Issue 直接干）**：新筛选条件（过审后在测试环境测出严重 bug）；
> - **D（有 Issue `#15`）**：报表导出（还没写完）；
> - **E（无 Issue 直接干）**：补全 README；
> - **F（突发）**：周五上线 `v1.3.0` 前，老板突然要求把周三已合进 `main` 的 A 延到下周一配合运营发。

**按「默认先审后测（审 → 测 → 合）」的走查路径与判定**：

1. **周二（开发中，不占测试环境）**：D 未写完，留在独立 wt 与 Open PR（Issue `#15` 标 `进行中`），不进测试环境、不进 `main`。A 的 2 个子 PR 先合入 `issue/12` 分支（`#12` 仍为 `进行中`，未提总 PR 到 `main`）。
2. **周三上午（B：审 → 测 → 合）**：B 在 `task/fix-login` 本地/CI 绿开 PR → **先过 D4 ① 审修定稿**（全程不占测试环境） → 同步最新 `origin/main` → 占测试环境全窗口独占锁部署实测，记录并核对验收三元组（环境实际运行 SHA = PR head SHA，同步基线 = 当前 `origin/main`） → 实测通过 → **过 D4 ② 确认后 Squash Merge 进 `main` 并释锁**。此时 `compare v1.2.0...main`（及可选只读 Drafter 面板）自动出现 `B`（无 Issue、无标签、零额外登记）。
3. **周三下午（A 与 C 并行审修、串行占锁实测）**：
   - A 整条完结开总 PR `issue/12 → main`，与 C 并行推进 **D4 ① 审修定稿**（互不挤占测试环境）。
   - A 先定稿：同步最新 `origin/main`（已含 B） → `#12` 此时挂 `待测试` 标并占测试环境全窗口锁部署实测 → 核对三元组验通 → D4 ② 确认 Squash Merge 进 `main`、摘标**关闭 `#12`** 并释锁（候选预览现含 `B + A`）。
   - C 随后定稿：同步最新 `origin/main`（已含 `B + A`） → 占全窗口锁推测试环境实测，测出严重 bug。若为 15 分钟内可定位的局部小缺陷（≤40 净行、无高危/DDL），C 可按 `§5.4` 在 30 分钟/2 轮原地租约内追加 `fix(test):` 提交、原地重推跑定向回归+冒烟绿后走 `review-prep.py --round 2` 增量 `light` 快审（0 修改直接合入免重测）；本例中 C 为严重架构级缺陷、超过原地小修边界，故**立即触发熔断退场、恢复环境基线并释锁**（不合进 `main`，不占死测试环境，零污染 `main`、零阻塞 B/A），留在 Open PR 彻底返修后再走红道复审与重测。
4. **周四（纯文档 E）**：E 贴 `docs` 标过 D4 ①/② 合进 `main` → 原生 `.github/release.yml`（或 Drafter 分类）将其自动归入「内部/文档」折叠区，不与业务变更混淆。
5. **周五上午（F 突发喊停 A：撤回 + 净 diff 核实 + 重测 + 不丢责）**：
   - 若事前已知下周一才发，A 在周三测通后应留 Open PR 挂 `等拍板` 不合 `main`；现 A 已合入，遂在 PR A 页面发起原生 `Revert` 生成撤销 PR，经 D4 ①/② 合进 `main`（保留完整合入与撤回流水）。
   - **撤回不丢责**：撤回同轮**重开原单 `#12`**（或建后续跟踪单 / Draft PR），明确标出**负责人与目标日期（下周一）**，避免周末过后无人跟进。
   - **净效果核实与重测本批**：因批次含 Revert，核对相对生产基线的净 diff（`git diff v1.2.0..<candidate_sha>`）确认 A 的代码改动已净抵消且未误伤 B（不凭 `is-ancestor` 推定，也不指望 Drafter PR 去重自动抵消），并**对当前候选 `<candidate_sha>` 重测本批**。
6. **周五发版 `v1.3.0`（D6 钉扎固定 SHA → 打快照 → 生产验证后推进基线）**：
   - 查看原生预览清单（仅含 `B` 业务修复 + `E` 随车文档 + A 合入与撤回流水；若开启 Drafter 仅作只读预览，绝不盲点 Publish）。
   - **过 D6 锁定 4 要素**：生产当前真实运行基线 `v1.2.0`、已验固定候选 `<approved_sha>`、净变更清单、回滚目标 `v1.2.0`（若此间 `main` 再合入新 PR，D6 立即失效重核重验）。
   - 核实远端不存在指向 ≠ `<approved_sha>` 的同名 `v1.3.0` tag → 执行 `gh release create v1.3.0 --target <approved_sha> --notes-start-tag v1.2.0 --generate-notes` 打出不可变制品快照 `v1.3.0`。
   - 经同工作流 / `workflow_call` / GitHub App Token 触发生产部署 → **部署成功 + 健康验证通过**后，推进生产真实运行基线至 `v1.3.0`。（若部署失败、状态未知或按 D7 回滚回 `v1.2.0`，则保留 `v1.3.0` 原位不删不移、**绝不推进生产基线**，下次发版 `--notes-start-tag` 仍取 `v1.2.0`。）
7. **下周一**：按已重开且挂明负责人与目标日期的 `#12` 跟踪项重新提交 A，走「审 → 测 → 合」进 `main`，基于最新生产真实运行基线 `v1.3.0` 自动进入 `v1.4.0` 候选预览。

---

## 七、初版验收标准与待 D1 拍板的开放问题

### 初版验收标准（草案，待 D1 / D2 细化）

1. **历史真实变更对照实跑**：选取真实历史发布区间对照实跑，核验 **无单 PR 漏记 0、未批准夹带 0、线上误报 0**，并量化对比改造前后**每批人工操作次数**与**提测等待时间**。
2. **并发双 PR 与异常释锁**：演练并发双 PR（**含同账号并发**）竞争同一套测试环境——全窗口互斥锁有效拦截并发覆盖，验收三元组（环境实际运行 SHA、PR head SHA、同步基线）在环境被覆写或同步新 SHA 时触发旧验收自动失效，且**测试失败 / 放弃**场景能干净释放锁；无跨验收窗口锁能力的仓明确退回**单人串行测试**承诺。
3. **无标签 PR 双路径精确归类**：分别验收 **GitHub 原生 `.github/release.yml`（末尾 `labels: ["*"]` 兜底）** 与 **Release Drafter v8.1.0（无 `when` / 无标签条件兜底分类）** 两条路径——无 Issue、无标签、自由标题的直接干 PR 在两条路径下均**恰好出现 1 次**（不漏记、不重复）。
4. **老仓切轨在途对账验收**：老仓切入 `mainline` 前完成在途逐项对账演练，验证**旧候选 A 不漏、联调未完 B 不混、热修不重计**；不能完成对账的仓继续保留既有拓扑路径。
5. **固定 SHA 钉扎、生产基线分离与撤回净核实**：
   - D6 批准后若 `main` 前进，打标不得夹带新提交（严格对 `<approved_sha>` 执行或按失效规则停发重核）；远端已存在同名冲突 tag 时立即停发；
   - 生产部署失败或按 D7 回滚后，保留失败 tag 原位、不推进生产基线，下批 `--notes-start-tag` 仍取当前真实线上成功基线；
   - 含 Revert 批次经 `git diff <live_prod_tag>..<candidate_sha>` 净 diff 核实并重测，且仍承诺交付的被撤回需求已重开原单或建跟踪项标明负责人与目标日期。
6. **审后测挂最小闭环与防绕过**：演练 PR 过 D4 ① 后测试环境测出小 bug——追加 `fix(test):` 提交（≤40 净行、≤3 文件、无高危/DDL/rebase）走 `review-prep.py --round 2 --prev-head <approved_head> --net-lines-threshold 40 --evidence-after-commit` 命中绿道增量 `light` 审，0 修改时三 SHA（`Reviewed == Tested == Merged`）合一直接合并免二次部署；另演练越界改法（>40 行、触 DDL 或 rebase 断链）准确触发 Fail-Closed 升格 `heavy`，以及超 30 分钟 / 2 轮触发原地租约熔断释锁。
7. **防测旧分支与标签回归**：`main` 前进后未同步最新 `origin/main` 的 PR 无法合并；`scripts/adopt.py --delivery mainline` 仅建研发阶段标（不再创建 `待上线`），既有仓旧标按 L0-1 安全迁移闸处理、不静默覆写。
8. **文档与防腐全绿**：实施完成后 `bash scripts/check-docs.sh`、受影响单测与组件 3 `scripts/check-change.py` 全部通过，必读核严格 `< 14,000` 字、全仓净减复杂度。

### 待用户 D1 拍板的 4 个收敛问题（采纳 PR #287 评论建议后的待确认口径）

1. **Q1（发版清单默认形态）**：收敛建议——**默认采用 GitHub 原生预览清单（`compare <live_prod_tag>..main` + `.github/release.yml` 末尾 `labels: ["*"]` 兜底）+ D6 批准后对固定 SHA 执行 `gh release create <tag> --target <approved_sha> --notes-start-tag <live_prod_tag> --generate-notes`**；`Release Drafter v8.1.0`（配无 `when`/无标签条件兜底分类）仅作为**可选只读实时预览面板**（不作批准快照、禁止盲点 Publish，且装入目标仓须按 `50-adapters` §四可执行资产升级闸获用户确认）。是否采纳此收敛口径？
2. **Q2（`待验证` 标签与上线后责任载体）**：收敛建议——**普通单测通合入即摘标关单**；对明确约定「必须线上验证」的极少数例外，**保留独立未结责任载体（如 `待验证` 标签配「下次看」行，或未关跟踪项）、明确负责人与验证期限**，绝不塞进无人跟进的 Release Notes 里敷衍闭环。是否确认沿用 `待验证` 作为该类例外的统一未结载体？
3. **Q3（`D5` 决策编号与旧拓扑处置）**：收敛建议——**保留 [20-decisions.md](../../references/20-decisions.md) 中 `D5` 编号不动 `D6`/`D7`**；且首版聚焦 `mainline`、不一步退役旧 `staging` / `three-tier`，故**首版保留 `D5` 对既有 `staging` 仓的现行约束作用**，待未来旧路径清空退役后再将其标注为「已退役」。是否确认？
4. **Q4（`dev` 分支写死平台与 L0-1 边界）**：收敛建议——**不给 `dev` 设常设免确认 force-push 授权**；在文档中将 `dev` 声明为「部署指针」仅说明其角色定位，**不能替代 L0-1 对强推/覆盖远端引用的明确确认**（优先改用分支部署或免强推方案；确需覆写 `dev` 指针时仍逐次按 L0-1 确认，且无跨验收窗口锁时只承诺单人串行测试）。是否确认？
