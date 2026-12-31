# 规格草案：极简 PR 驱动发版流（解耦研发进度与发布队列、无 Issue 直接干零附属操作）

- **日期**：2026-12-31
- **状态**：**草案（Draft）** — 记录 2026-12-31 讨论与 4 路行业调研沉淀，**尚未过 D1 范围确认、未进方案寻优、未进 D2 选审、禁止合并**
- **目标分支**：`main`（基线 `20c2b5d`）
- **形态**：**无页面**（规范文档瘦身 + 接入工具同步 + 单测 / Eval 同步）；**默认 `N=1`**（待 D1 / D2 复核是否需拆分）；**观察式例外**：无
- **关联长期 ADR**：待定（待 D1 拍板后按 [adr.md](../../references/25-standards/adr.md) 决定是否新建正式 ADR 并部分取代旧发布/标签条款；未拍板前不建生效 ADR）
- **治理组件预判**（按 [spec-governance.md](../../references/25-standards/spec-governance.md)）：
  - **精简底座**：已启用（`§三` 4 列决定表、`§四` 反熵增三问初稿、`§六` 可推翻业务例子、`§七` 验收初稿与待拍板清单）。
  - **组件 1（跨切面范围盘点表）**：不触发（非跨业务 CRUD 入口或租户/角色分层权控）。
  - **组件 2（多文档 / ADR / 派生视图治理）**：待 D1 拍板确定新建正式 ADR 时原位升格（底座 ID `RL-1`–`RL-7` 零重编）。
  - **组件 3（替换式变更 manifest）**：本 Draft 设计 PR 不触发（仅纯新增本草案文件，未改动 `main` 既有文件）；未来实施 PR 修改既有 `release.md` / `labels.md` / `10-stages.md` / `15-records.md` / `20-decisions.md` / `50-adapters/` / `scripts/adopt.py` / Eval 时必触发组件 3。

---

## 一、背景、目标与非目标

> 本节仅作背景与目标说明，不含规范性条款，不作为规则权威来源。

### 背景与真实痛点

在高频使用 AI Coding Agent 交付的日常实践中，大量需求属于边界清晰、无须开 Spec / 建 Issue 的「直接干（Direct）」PR，与有 Issue 的多 PR 需求并行推进。现行 `spec-flow` 发布体系（[release.md](../../references/25-standards/release.md)、[labels.md](../../references/25-standards/labels.md)、[direct.md](../../references/30-playbooks/direct.md)）暴露出三类根源性摩擦：

1. **Issue 绑死发布，无 Issue 直接干没有位置**：现行发版队列以 Issue 的 `待上线` 标签为输入源，无 Issue 直接干只能靠「在发布记录手工列入」，漏记或漏摘即与实际提交脱节。
2. **长命 `dev` / `staging` / `three-tier` 分支把「测试环境」与「发版队列」混在同一条分支**：当多个 PR 同在 `dev`/`staging` 上联调时，只要其中 1 个 PR（如 PR C）测挂或被临时喊停，就形成「队头阻塞（Poisoned `dev`）」——要么拖死已测通的 PR A/B，要么被迫做 `revert` 或跨分支 `cherry-pick` 拆弹；且经由 `dev → main` 晋级 PR 发版会吞掉 GitHub 原生 Release Notes 里的单个直接干 PR 明细。
3. **附属操作过重**：维护长命 `staging` / `three-tier` 衍生出 D5 合入闸、合入预演树、双父生产快照、手工 `release: v...` 账本，以及上线后逐单摘 `待上线` / 转 `待验证` 的人工分拣税。

### 目标

- **回归原点**：实现「发版丝滑、附属操作趋近于零、无 Issue 直接干与有单需求 100% 平等纳入发版」。
- **职责一刀切开**：
  - 保留 **Issue 研发阶段标签**（`未开始` / `进行中` / `待测试` + `等拍板` / `受阻`），仅用于看研发进度；**测通合并进 `main` 即关单**，不再承担「待发布队列」职责。
  - 以 **PR + 单主干 `main` + GitHub 原生 Releases / Draft Release** 承担发布真相源，1 秒区分「🔴 不能发（Open PRs） / 🟢 可以发待打 Tag（Draft Release 或 `compare <last-tag>..main`） / ✅ 已上线（Published Releases）」。
- **零重基建落地**：不依赖大厂 Feature Flag 平台、不依赖容器镜像 Digest 晋级、不要求 `.changesets/` 文件或严格 Conventional Commits 前缀，仅凭 Git + GitHub 原生能力即可兼容单套共享测试环境（含绑死 `dev` 分支的部署平台）。
- **堵死实战漏洞**：把测旧分支、抢测试环境、共享 DB 脏迁移、合入后临时反悔、多 PR 半成品、纯文档混入、紧急热修等 7 类真实工程坑全部给出极简机械防呆解法。

### 非目标

- 不修改 `references/00-constitution.md`（L0-1 至 L0-8 零改动；不可变 Tag、发布与回滚由用户明确确认的红线保持不变）。
- 不要求所有仓引入 Feature Flag 平台、`Release Please`（会静默吞掉非规范前缀的直接干 PR）或 `Changesets`（对单仓小改附加文件税）。
- 不向目标下游仓私建脚本或机器人（继续守 [50-adapters/README.md](../../references/50-adapters/README.md) §四「默认资产边界与可执行资产升级闸」）。
- 本 Draft PR 阶段不改动 `main` 任何现行规则、脚本、README 或 Eval。

---

## 二、行业与 AI 厂商调研证据摘要（2026-12-31 四路并行调研）

本草案综合调研了 16 家顶级工程团队与 AI 厂商的公开工程实践及 2024–2026 GitHub 生态工具实测，剥离需要重型平台团队的基础设施后，收敛出 3 条共同规律：

| 调研维度 | 关键代表与一手实践 | 对本方案的直接取舍 |
|---|---|---|
| **AI 厂商高频 PR 实践** | **OpenAI**（*Harness engineering*，1,500+ PR 零手写代码）、**Anthropic**（*Claude Ship* / *PR Steward* / *Scion*）、**Cursor**（*Rollouts* / *Bugbot*）、**Vercel**（*Agent responsibly*） | **全部以合入主干的 PR/Commit 为发布单位，不要求每条 PR 建 Issue**；低风险机械检查交确定性护栏，人类守高风险与发布拍板。重型开关平台与自定义 VCS 属于大厂基建，小团队不照搬。 |
| **高口碑低仪式产品团队** | **Linear**（`linear-release-action` 反向扫 Git 回写关联 Issue，无单 PR 零报错）、**37signals / Basecamp**（拒绝 Backlog；先部署未合并分支到 Beta/Rollout 验证再合 `main`）、**Shopify / Stripe / Sentry / PostHog** | 发版清单由 Git 历史自动推导而非人工翻看板；**无任何一家把「可随时污染的共享 `dev/staging` 分支」当成强制发版晋级队列**。 |
| **单套测试环境零污染解法** | **GitHub 自身**（2012 起 *Deploy before Merge*，2023 开源 `github/branch-deploy`）+ Martin Fowler（*Branching Patterns* 批评长命环境分支）+ Meta / Google 放弃手工 cherry-pick 队列 | **Deploy-before-Merge**：测试环境直接部署 PR 分支（加锁防撞车、测试前同步最新 `main`），测挂不污染 `main`、测通直接 Squash Merge 进 `main`。 |
| **零附属操作打 Tag 工具对比** | 横向对比 **GitHub Native `gh release create --generate-notes` + `.github/release.yml`** vs **Release Drafter v8** vs **Release Please v4** vs **Changesets** | **采纳前两者二选一**：每个 PR **0 附属操作**（免标签、免前缀、免 changeset 文件），发版 **1 次点击或 1 条命令**；叠加 **GitHub Immutable Releases** 原生锁死 Tag。避开会静默丢直接干的 `Release Please` 与多文件税的 `Changesets`。 |

### 主要参考出处

- OpenAI — *Harness engineering: leveraging Codex in an agent-first world*：https://openai.com/index/harness-engineering/
- Anthropic — *Introducing Claude Ship* & *Redesigning source control*：https://claude.com/resources/articles/introducing-claude-ship · https://www.anthropic.com/engineering/redesigning-source-control
- GitHub — *Branch Deployments through IssueOps (`github/branch-deploy`)*：https://github.blog/2023-02-02-enabling-branch-deployments-through-issueops-with-github-actions/ · https://github.com/github/branch-deploy
- GitHub Docs — *Automatically generated release notes (`.github/release.yml`)* & *Immutable Releases*：https://docs.github.com/en/repositories/releasing-projects-on-github/automatically-generated-release-notes · https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository/preventing-changes-to-your-releases
- Release Drafter (`@v8`)：https://github.com/release-drafter/release-drafter
- Linear — `linear-release-action`：https://github.com/linear/linear-release-action
- 37signals — *Beyond the default Rails environments*（Deploy before Merge）：https://signalvnoise.com/posts/3120-beyond-the-default-rails-environments
- Martin Fowler — *Patterns for Managing Source Code Branches*：https://martinfowler.com/articles/branching-patterns.html

---

## 三、草案决定表（精简底座 4 列，待 D1 逐条拍板）

| ID | 决定（一句话） | 来源（原话 / 日期） | 状态 |
|---|---|---|---|
| `RL-1` | **发布唯一原子单元为合入 `main` 的 PR**：无论是否有 Issue，所有已合 PR 平等进入发版区间，彻底废除「直接干手工列入发布记录」与手工 `release: v...` Issue 账本；无 Issue 直接干每个 PR 零额外发版附属操作 | 用户诉求「无 issue 直接干怎么打 tag、少附属操作」+ 2026-12-31 调研 | 待核 |
| `RL-2` | **研发进度与发布队列彻底解耦**：保留 Issue 研发标签（`未开始` / `进行中` / `待测试` + 卡点 `等拍板` / `受阻`），废除 `测试完成` 与 `待上线`；PR 测通合入 `main` 即关 Issue；通过「Open PRs（不能发） / Draft Release 或 `compare <last-tag>..main`（可以发待打 Tag） / Published Releases（已上线）」三态互斥视图一秒区分 | 用户原话「保留 issue label 看做到什么程度、做完测完就关单、要知道哪些能发哪些不能发」（2026-12-31） | 待核 |
| `RL-3` | **发布拓扑大瘦身**：废除长命 `staging`、长命 `three-tier`（`集成 → 候选`）、独立 D5 决策闸与生产分支双父快照提交；`delivery` 收敛为 `none`（无发布流）/ `mainline`（主力：单 `main` + Deploy-before-Merge + 不可变 Tag）/ `train`（仅需多天封板 QA 的版本化产品：单 `main` + 短命 `release/vX.Y` + 主干优先 cherry-pick） | 用户授权「接受发布标准与流程完全重构、追求丝滑与少附属操作」（2026-12-31） | 待核 |
| `RL-4` | **单套共享测试环境的 Deploy-before-Merge 闭环与兼容**：开发未完留独立 wt + Open PR 不进测试环境；提测前强制同步最新 `origin/main`（防测旧分支）；CI 支持分支部署用 `github/branch-deploy` 自动锁/解锁，部署平台写死只拉 `dev` 分支时将 `dev` 降格为纯部署指针（推待测 PR 到 `dev` 触发部署，测通仍直接 Merge PR 进 `main`，禁 `dev → main` 晋级 PR）；多 PR 强耦合大需求仍先收拢在 `issue/<N>` 整条提测后一次合 `main` | 用户原话「未开发完留 wt/PR 不进 dev；发布测试前要合并最新代码不能测旧分支」（2026-12-31） | 待核 |
| `RL-5` | **仓库 4 条原生防呆红线与零漏项发版清单**：开启 `Require PR before merging`、`Require branches to be up to date before merging`、`Squash and merge`（1 PR = 1 Commit）与 `Immutable releases`；发版清单与打 Tag 二选一：① 零 Action 原生 `gh release create <tag> --generate-notes`（配 `.github/release.yml` 保留 `labels: ["*"]` 兜底）；② `Release Drafter v8` 自动维护滚动 Draft Release，1-Click Publish，且生产部署触发器固定监听 `on: release: types: [published]`（规避 `GITHUB_TOKEN` 不触发 `push: tags` 陷阱） | 2026-12-31 调研实测 + 项目管理漏洞审查 | 待核 |
| `RL-6` | **7 大实战漏洞兜底纪律**：共享测试 DB 迁移坚持 Expand-and-Contract 向下兼容；测通但排期延后事前留 Open PR 挂 `等拍板` 不合 `main`，合后临时反悔 10 秒点 Squash PR 原生 `Revert` 干净撤出；纯文档/杂务经 `.github/release.yml` 分组与业务发布区分隔但未标 PR 默认落入业务兜底区防漏；热修仍从线上当前生产 Tag 切 `hotfix/` 验完打热修 Tag 并合回 `main`；上线后追溯以 Release Notes（及可选自动补评 `Released in <tag>`）为准，极少数需主动线上验项记入 Release 核对或 `待验证` | 2026-12-31 项目管理漏洞排查 | 待核 |
| `RL-7` | **老仓平滑兼容与本仓同步范围**：现有 `spec-flow` 受影响资产清单见 `§四` 减法清单与真身落点；老仓首次切入只需给线上当前代码补打 1 颗基线 Tag；`00-constitution.md`（L0-1 至 L0-8）零改动；未来实施时按组件 3 提交 v2 manifest 并同步 `adopt.py`、双语 README 与受影响 Eval | 现有规则约束（`AGENTS.md` 规矩 4–6） | 待核 |

---

## 四、反熵增三问初稿

1. **已有重叠盘点**：
   - `labels.md` 的 `测试完成` / `待上线` 与 Git 历史 `<last-tag>..main` 表达同一份「已测通待发」事实，造成双源漂移且遗漏无 Issue 直接干；
   - `release.md` 里的 `staging` 与 `three-tier` 两种长命分支拓扑都在用 Git 分支硬扛「测试拼装与防污染」，引入了 D5、合入预演树、双父快照与人工挑车厢等叠加复杂度；
   - `direct.md` 的「手工列入发布记录」与 GitHub 原生 PR-to-Release 汇总能力完全重叠。
2. **减法清单（本次重构拟删除 / 瘦身项）**：
   - 废除 `delivery: staging` 与 `delivery: three-tier` 两种长命分支拓扑，替换为 `mainline`（主力）与 `train`（短命封板分支）；
   - 废除 `20-decisions.md` 中的 **D5（整条 issue 合入 staging）**（或标注已退役/合并归位，待 D1 定是否保留编号空位防历史锚点断裂）；
   - 废除 `release.md` 中的「合入预演建临时 merge 树」「生产分支双父快照提交」「直接干手工列入发布记录」与手工 `release: v...` Issue 账本；
   - 废除 `labels.md` 中的 `测试完成` 与 `待上线` 阶段标签，以及发版后全员逐单「上线分拣摘标」仪式（保留 `待验证` 仅作极少数主动线上验项，或下沉到 Release 核对清单，待 D1 拍板）。
3. **现状真身落点（预计未来实施涉及文件）**：
   - 规范唯一正文：[references/25-standards/release.md](../../references/25-standards/release.md)、[references/25-standards/labels.md](../../references/25-standards/labels.md)
   - 核心协议同步：[references/10-stages.md](../../references/10-stages.md)、[references/15-records.md](../../references/15-records.md)、[references/20-decisions.md](../../references/20-decisions.md)
   - 走法与接入同步：[references/30-playbooks/direct.md](../../references/30-playbooks/direct.md)、[references/30-playbooks/issue.md](../../references/30-playbooks/issue.md)、[references/50-adapters/README.md](../../references/50-adapters/README.md)、`scripts/adopt.py`、`scripts/specflow_meta.py`
   - 衍生文档与守护：`README.md`、`README.zh-CN.md`、`references/README.md`、`docs/decisions/`（新 ADR + 索引）、`references/40-cases/`、受影响 Eval 与单测。

---

## 五、端到端主路与 7 大实战漏洞封堵矩阵

### 5.1 核心四态闭环（`mainline` 主力模式）

```text
[1. Open PR（开发中 / 延后）]       ── 未写完、测挂或排期延后，全部隔离在 Open PR，不进测试环境、不进 main
         │
         │ 动作 ①：先同步最新 origin/main → 部署该 PR 分支到测试环境实测（不合 main）
         ▼
[2. 测试环境验证通过]               ── 测挂原地修改重测，绝不污染 main 或卡死其他 PR
         │
         │ 动作 ②：D4 独立审核确认后 Squash Merge 进 main（有 Issue 则同轮关单摘研发标）
         ▼
[3. 已在 main 待发版]               ── 自动进入 GitHub 顶部 Draft Release（或 compare <last-tag>..main），有单+直接干全齐
         │
         │ 动作 ③：D6 确认清单 → 1-Click Publish Release（或 gh release create --generate-notes）
         ▼
[4. 不可变生产 Tag = 线上版本]       ── 自动触发生产部署（on: release: [published]），下一版 Draft 自动清零
```

### 5.2 研发进度 vs 发布状态三栏对照（解决「关单后怎么知道哪些能发、哪些不能发」）

| 业务问题 | 唯一查看入口（有单 + 直接干统一） | 内部状态说明 |
|---|---|---|
| **研发做到哪一步了？** | **Open Issues**（保留研发标签） | `未开始` → `进行中` → `待测试`（可叠 `等拍板` / `受阻`）；合入 `main` 即关单 |
| **🔴 哪些现在不能发布？** | **Open PRs** | 未开发完、测试中、测挂返修、测通但等排期（挂 `等拍板` 暂不合 `main`） |
| **🟢 哪些已经可以发布、正等打 Tag？** | **GitHub `/releases` 顶部 Draft Release**（或 `/compare/<上个tag>...main`） | 所有已合入 `main` 且在上个生产 Tag 之后的 PR（有 Issue + 无 Issue 直接干 100% 自动汇总） |
| **✅ 哪些已经发到线上？** | **GitHub `/releases` 已发布正式版本** | 每个不可变 Tag 对应永久发布记录；`git merge-base --is-ancestor <sha> <tag>` 可数学证明 |

### 5.3 7 大实战漏洞与机械封堵表

| # | 实战漏洞 | 失败后果 | 封堵机制（低附属操作） |
|---|---|---|---|
| 1 | **测旧分支（Merge Skew）** | PR B 基于旧 `main` 测绿后合并，与先合的 PR A 冲突或回归 | ① 提测前强制把最新 `origin/main` 同步进 PR 分支；② 仓 Ruleset 开启 `Require branches to be up to date before merging` |
| 2 | **1 套测试环境撞车覆盖** | 两人/两 Agent 同时推测试环境，后者静默顶掉前者 | CI 支持用 `github/branch-deploy` 自动加锁/合入自动解锁；手推 `dev` 时单人串行、多人靠 `待测试` 标占锁 |
| 3 | **共享测试 DB 脏 Schema** | 废弃 PR 留下破坏性迁移，污染后续所有 PR 测试 | 迁移守 Expand-and-Contract 向下兼容（先增后删），并保留测试库回滚/重刷兜底 |
| 4 | **合后临时反悔 / 运营排期延后** | A 已测通但下周一才能上，B 今天要急发 | **事前**：延后排期 PR 测通后留 Open + `等拍板` 不合 `main`；**事后**：因 Squash 1 PR = 1 Commit，10 秒点原生 `Revert` 撤出 A |
| 5 | **多 PR 强耦合大需求半成品** | 大需求拆 3 PR，先合 2 个会导致半成品被打包上线 | 多 PR 强耦合大需求照旧在 `issue/<N>` 集成分支收拢子 PR，整条开发完以 **1 张 `issue/<N> → main` 总 PR** 提测并一次性合 `main` |
| 6 | **纯文档 / 杂务误判为需发版** | 只改 README 却触发发版讨论 | `.github/release.yml` / `release-drafter.yml` 将 `docs`/`chore`/`test` 归入折叠杂项区；**无标直接干默认进业务兜底区 `labels: ["*"]` 防漏** |
| 7 | **线上紧急热修 / 上线后追溯** | 线上崩溃时 `main` 已有下班车新功能；事后查 `#12` 哪版上的 | 热修从当前生产 Tag 切 `hotfix/` 验过打补丁 Tag 发生产并合回 `main`；追溯查 GitHub Release Notes（可选发版自动给关联 `#N` 补评 `Released in <tag>`） |

---

## 六、可推翻的具体业务例子（端到端走查）

> **场景**：某 Web 业务仓仅 1 套共享测试环境（当前线上生产 Tag 为 `v1.2.0`），周二至周四并行发生 6 件事：
> - **A（有 Issue `#12`，拆 2 个子 PR）**：新审批流；
> - **B（无 Issue 直接干）**：紧急修登录报错；
> - **C（无 Issue 直接干）**：新筛选条件（测试环境测出严重 bug）；
> - **D（有 Issue `#15`）**：报表导出（还没写完）；
> - **E（无 Issue 直接干）**：补全 README；
> - **F（突发）**：周五上线 `v1.3.0` 前，老板突然要求把周三已合进 `main` 的 A 延到下周一配合运营发。

**走查路径与判定**：
1. **周二（开发中）**：D 未写完，留在独立 wt 与 Open PR（Issue `#15` 标 `进行中`），不进测试环境、不进 `main`。A 的 2 个子 PR 先合入 `issue/12` 分支（未提总 PR 到 `main`）。
2. **周三上午（B 提测与合入）**：B 在 `task/fix-login` 同步最新 `origin/main` → 推测试环境测通 → D4 过审 Squash Merge 进 `main`。此时 `/releases` 顶部 Draft Release 自动出现 `B`（无 Issue、无标签、零附属操作）。
3. **周三下午（A 与 C 提测）**：A 整条完结开总 PR `issue/12 → main`，同步最新 `origin/main`（已含 B）推测试环境验通 → Squash Merge 进 `main` 并**关闭 `#12`**（Draft Release 现含 `B + A`）。C 同步 `origin/main` 推测试环境测出严重 bug → **不合进 `main`**，留在 Open PR 原地修（零污染 `main`，零阻塞 B/A）。
4. **周四（纯文档 E）**：E 贴 `docs` 标过 D4 合进 `main` → Draft Release 将其自动归入「内部/文档」折叠区。
5. **周五上午（F 突发喊停 A）**：A 已在 `main` 上且为单条 Squash Commit → 在 PR A 页面点原生 `Revert` 生成撤销 PR 过审合进 `main`（10 秒将 A 干净撤出本班车；若事前已知下周一才发，周三测通后应留 Open 挂 `等拍板` 免这次 Revert）。
6. **周五发版 `v1.3.0`**：核对 Draft Release（仅含 `B` 业务修复 + `E` 随车文档 + A 已撤回声明）→ 过 D6 确认 → 点 1 下 **Publish release** 打出不可变 `v1.3.0` → 自动触发生产部署（`on: release: [published]`）→ Draft Release 自动清零！
7. **下周一**：重新合入 A 进 `main` → 自动进入 `v1.4.0` Draft Release。

---

## 七、初版验收标准与待 D1 拍板的开放问题

### 初版验收标准（草案，待 D1 / D2 细化）

1. **直接干零遗漏**：新建 1 条无 Issue、无阶段标签、自由标题的直接干 PR，经同步 `main` → 测试环境验证 → Squash Merge 后，无需任何人工台账动作即自动出现在待发清单（Draft Release / `gh release create --generate-notes`）。
2. **三态互斥无歧义**：任意时刻 Open PR 集合、`<last-tag>..main` 待发集合与已发布 Tag 集合两两互斥；未测通或延后排期的 PR 绝不进入待发集合。
3. **防测旧分支机械拦截**：`main` 前进后，未同步最新 `main` 的 PR 无法直接合并。
4. **Issue 标签回归纯研发**：`scripts/adopt.py --delivery mainline` 仅建研发阶段标（不再创建 `测试完成` / `待上线`），既有仓旧标按 L0-1 安全迁移闸处理、不静默覆写。
5. **文档与防腐全绿**：实施完成后 `bash scripts/check-docs.sh`、受影响单测与组件 3 `scripts/check-change.py` 全部通过，必读核严格 `< 14,000` 字、全仓净减复杂度。

### 待用户 D1 拍板的 4 个开放问题（留待下轮确认）

1. **Q1（发版清单默认推荐形态）**：在 `release.md` 里默认推荐 **① 零 Action 原生 `gh release create --generate-notes` + `.github/release.yml`**，还是 **② `Release Drafter v8` 实时草稿（1-Click Publish）**，还是 **两者并列按仓自选**？（注：后者需在目标仓放 1 份 ~20 行 workflow，命中 `50-adapters` §四可执行资产升级闸，须经用户确认才可装入目标仓。）
2. **Q2（`待验证` 标签去留）**：废除 `测试完成` 与 `待上线` 后，极少数「上线后仍需人工主动去生产环境点一下」的验证项，是 **保留 `待验证` 标签**，还是直接记在当次 **GitHub Release 核对清单** 里、让 Issue 标签彻底只剩 `未开始 / 进行中 / 待测试 / 等拍板 / 受阻`？
3. **Q3（D5 决策编号处置）**：废除 `staging` 拓扑后，[20-decisions.md](../../references/20-decisions.md) 里的 `D5` 是 **保留编号标「已退役（原 staging 合入闸）」**（避免历史上全部 `D6`/`D7` 引用重编），还是整体前移重编？*(强烈建议保留 `D6`/`D7` 原编号不变、`D5` 标退役或归并，改动面最小、零误伤旧记忆与案例。)*
4. **Q4（`dev` 分支写死平台的操作规范）**：针对部署平台写死只拉 `dev` 分支的旧项目，推待测 PR 到 `dev` 时通常需要 `git push --force-with-lease origin <pr-branch>:dev`（重置 `dev` 指针）——需要在 `release.md` 明确将「仅限显式声明为可重置测试指针的 `dev` 分支」与 L0-1 普通保护分支 force push 边界说清，确认是否接受？
