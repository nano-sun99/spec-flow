<p align="center">
  <img src="assets/cover/hive-mind-cover.jpg" alt="spec-flow v3 — Hive Mind" width="100%">
</p>

**spec-flow v3 · Hive Mind** — 给 AI 编码 agent 用的决策环境与蜂群协作协议，不是流程编译器。

[English](README.md) · **中文**

一个主权意志（用户、冻结的获批规格与极轻 `Orchestrator`），配合零历史上下文的只读 `Critic` 对抗分身与单内自治、跨单隔离的 `Execution Worker` 施工工蜂。硬闸严格，闸内路径灵活——既能零文书税直接干小改、单 agent 跑 spec，也能在显式授权下流式推进多 agent 蜂群交付。

规则树仍是纯 Markdown，任何编码 agent 均可直接读取：[`SKILL.md`](SKILL.md) 唯一入口、精简必读内核（L0–L2）、11 份领域硬规范、4 份参考 Playbook 与 33 条事故案例。配套三份无状态、零依赖辅助脚本（`scripts/review-prep.py`、`scripts/consult-arbiter.py` 与 `scripts/wave-ready.py`，无本地状态机、后台守护进程或自建 `/tmp` 信箱）以及 37 条行为级 Eval（旧版 35/35 真模型快照待按新规刷新）。已废弃的 v1 文档归档于 `docs/archive/v1/`。

<!-- s:why -->
## 为什么是 Hive Mind

多 agent 并发会把所有接缝处的失误放大数倍：没对齐的假设被高速实现、两个分身撞车认领同一张单、子 agent 给自己草拟的方案“自审放行”、审核通过被当成合并同意、同一决定在多份文档里互相打架，以及上下文压缩后失忆、自动重试甚至绕过本机钩子。

解法不是把每一步越写越啰嗦，而是让每条规则、决定、交付载体与写入面**各有唯一 owner**——以硬闸守住人的拍板权，以角色隔离保护注意力，以极薄确定性脚本兜住模型靠自觉守不住的底线。

<!-- s:architecture -->
## 架构：唯一意志，三角色上下文隔离

[`SKILL.md`](SKILL.md) 顶部设角色短路守卫，阻止分身与工蜂吞入全量治理规则树；每个角色只看自己职责所需的最少上下文：

| 角色 | 入口与上下文边界 | 唯一职责 |
|---|---|---|
| **`Orchestrator`** | [`SKILL.md`](SKILL.md) + 精简 L0–L2 内核（`≤ 16,500` 字）+ 按需加载 `references/25-standards/` | 核查事实、执行 D0–D7 人工硬闸、派发全新分身与工蜂，并独占父单、阶段标签、控制态标记（`[hive-*]`）与 PR 合入关单权 |
| **`Critic`** | 止步于 `SKILL.md` 短路守卫；仅读 `Critic Brief`、`review-prep.py` 简报、初稿快照、D1 硬前提 / ADR 与只读仓视角（禁喂起草聊天历史与 L1–L2） | 冷启动按性能上限、架构极简与长期防腐切面做方案寻优，输出带事实锚点的原始发现；严格只读 |
| **`Execution Worker`** | 止步于 `SKILL.md` 短路守卫；仅读 `Execution Worker Brief`、冻结契约、独占写入路径、单内自足验收与 L0 安全红线 | **单内自治、跨单隔离**：在 `issue/<N>` worktree 施工自验、向 `#N` 只追加留证评论并开 PR（`关联 issue：#N`）、回传极简短回执；100% 不加载设计期元治理 |

完整四层结构与阅读顺序见 [`references/README.md`](references/README.md)。

<!-- s:workflow -->
## V3 双翼：方案期寻优与交付期流式推进

### 方案期 · 方案寻优（[`hive-critique.md`](references/25-standards/hive-critique.md)）

未明示形态的新需求开工前先过入口一刀切闸门（4 条客观红线），显式问询「直接开工（附 5 行变更卡）vs 开 Spec」——直接开工仅走 1 次 D4 代码审，凡出 Spec/ADR 必保 D2 + D4 双审。复杂需求走三拍节奏（默认 `N=1` 零举证，欲拆 `N≥2` 过 [`split-planning.md`](references/25-standards/split-planning.md) 拆单三问）：

1. **D1 亮清硬前提** — 只定目标、范围、非目标、验收与改代价极高的硬前提，不提前塞局部优化。
2. **主笔单目标初稿** — 骨架、设计对照与终稿沿用同一份文件与同一个 PR；附可推翻业务例子（有页面等设计稿）和反熵增三问（重叠盘点 / 减法清单 / 现状真身落点）。
3. **D2 前自动方案寻优（追上限）** — 正式 D2 确认前，先跑 `scripts/review-prep.py --spec-only --spec-file <draft>`（已提交 PR 传 `--kind spec --base <ref>`）产出结构化简报，再动态编组 `1–2` 个零历史上下文、只读、互不可见的 `Critic` 分身专注寻找性能上限（10–100x 更优解法）、架构极简与长期防腐（彻底剥离与 D2 重叠的合规/文档检查；明显无寻优空间小 Spec 可标因跳过）。`Orchestrator` 将每条原始发现收敛至唯一三出口：**本期改** / **砍或简** / **暂不做并写清阈值**，并在终稿保留全量追踪附表。

> 草稿期方案寻优属于追上限自驱提质：**0 占用 `R1–R3` 正式轮次**，**绝不冒充或替代 D2/D4 正式独立审核**，并使已寻优常规 Spec 在 D2 默认推荐 1 人轻审守底线。

### 交付期 · 流式蜂群推进（[`hive-delivery.md`](references/25-standards/hive-delivery.md)）

**默认永远是人机逐闸**，边界清晰的小改走零文书税的 `direct` 逃生阀（未明示小改先发 5 行变更卡贴 PR 作 D4 审基线；当轮已明示清晰小改直改免停等）。只有用户显式提出用 Hive Mind 推进父单（`#P`）或单 Issue（`#N`）时，才走统一的**「单卡成章」开启协议**（`L0-5` / `L0-7` 配套例外）：预填 `scope_issues`、`allowed_base_branches`、`arbiter`、预算与可选 `design_session_id`，仅摆 1 张卡签署开启。

实施层严格守规矩（独立 worktree、原生 PR 关联、单内自治/跨单隔离、实证留痕、严禁 `Bash(sleep)` 轮询、收口归档）；**极轻主控**只管 4 件事（开局直接按原生图并发发车、选档派审、过审合入、Park-and-Drain 汇总，**严禁钻工蜂 worktree 排障或在主窗口亲写大单/治理单**），只锁 **5 条底线**：

1. **原生任务图流式并发发车与原子 WIP 槽位** — 显式传 `scripts/wave-ready.py --max-in-flight <N>`（推荐 `4` 可改；脚本 CLI 默认 `0` 不限流以向后兼容，`--scope repo`）走 `cost=1` 压平式 GraphQL 查 GitHub 原生 `subIssues` + `blockedBy` 与同仓实时 WIP，按关键路径下游解锁数优先释放 `READY_TO_SPAWN` 并将溢出项放入 `QUEUED_BY_LIMIT`；并行单按冻结契约+Mock 自足验收，禁因并行未合他单假停工。
2. **1 Issue 1 热工蜂 + 上下文工程师** — 单单从施工到返修复用同一热工蜂，提 PR 前跑绿定向自检，合并关单即销毁；工蜂遇疑义先自查源码与冻结 spec，只写客观事实与坐标直调 `scripts/consult-arbiter.py`（主控零传话）；全文留 GitHub，回传主控仅给极简结构化短回执；失忆或卡死仅传 JIT 指针换新蜂接力。
3. **测试灵活、证据过硬** — 单测 / Mock / 容器 / 真素材按现状选用，可与 R1 评审并行，附可核命令、实跑输出与未测项只追加回评子单 `#N`。
4. **共享 spec 归档锁末波** — 总纲规格仅在全子单与验收 `fix/*` PR 合入复测通过后归档至 `docs/specs/archive/`。
5. **统一风险审档、原子 PR 审单组并发与 1 审 1 新分身** — 每次派审前先跑 `scripts/review-prep.py` 做 0 Token 质检、爆炸半径打包与可配置风险定档（最高风险优先 + Fail-Closed；R2/R3 默认 `light` 仅回归/越线/Fail-Closed 升 `heavy`；`epoch >= 1` 重画升 `heavy`），**每次派审必起全新只读分身**，按同仓在飞 **PR 审单组**原子占槽（默认 `2` 槽，重审 Lane A+B 同进同出），并跨 Harness 严禁 `Bash(sleep)` 循环轮询。

**永不代理红线与 Park-and-Drain**：`D6` 生产发布、`D7` 回滚、`force push`、保护分支直推、删库 / 不可逆迁移、权限降级、未批依赖、改冻结 spec 正文/核心目标/砍需求、越界他仓。依 `L0-7` 宪章例外，非红线的工程重画、R2 修不动/震荡与边角口径由指定裁决官按**治本最优解**拍板留评继续（汇总入最终交卷供复核）。若单单撞红线或缺外部真事实，主控仅贴 `[hive-parked]` 搁置该单，**只要 `queue_drained == false` 严禁结束主回合问人**，抽干全队列后一次交卷。聊天撤权/停机即时生效并追加 `[hive-revoke]` / `[hive-halt]` / `[hive-resume]` 评论；恢复须明确点名对象且无未解 `L0-4`。

<!-- s:control-plane -->
## 唯一真相源与无状态裁决工具

状态留在仓库与 GitHub，而不是聊天记忆里；不需要任何后台常驻服务或自建 `/tmp` 本地文件信箱。

四类跨会话状态载体（见 [`references/10-stages.md`](references/10-stages.md) §三与 [`references/15-records.md`](references/15-records.md)；后者「四种载体」表涵盖现状文档、spec、ADR 与 issue/PR）让长活跨会话依然清晰可核：

- **Git worktree 原子锁** — 建出 `issue/<N>` worktree 即真实认领锁（直接干用 `task/<slug>`，设计草稿用 `design/`）。
- **GitHub 原生任务图与 PR 元数据** — 原生 `subIssues` + `blockedBy` 承接开工阻塞，冻结 spec 切分表承接波次/路径/合入发布前置，PR 正文 `关联 issue：#N` 原生关联（禁自动关单词，废除运行期 `gh issue edit` 手改 PR 表）。
- **冻结规格** — 合并即冻结；新开 spec 经 D1–D3，改旧已合并 spec 须走 D3；关单收尾归档。
- **只追加 D0–D7 拍板记录** — GitHub Issue / PR 评论始终是 100% 唯一永久真相源。

开启交付期 Hive Mind 时，**Git + GitHub 为唯一真相源**（零本地黑板、零后台守护进程）。1 条《交付宪章》评论承载唯一托管授权；轻量 `[hive-revoke]` / `[hive-halt]` / `[hive-resume]` / `[hive-parked]` 与行首 `[hive-rewrite] issue=#<N> epoch=<E> base=<SHA>` 评论抗 `/compact` 留痕并跨 PR 累计重画次数。

三份零依赖、无状态辅助脚本协同收口：
- [`scripts/review-prep.py`](scripts/review-prep.py)：方案审与代码审统一只读前置引擎——先跑 0 Token 硬质检（干净树、相对链接与 `#锚点`、大二进制白名单、Spec 决定表/ID、测试日志新鲜度/末段失败扫描并嵌入末 20 行去色实测摘要），以单批 `git grep <head>` 提取 1 跳外部业务调用点与模块导入层收窄，结合可配置风险触发（最高风险优先 + Fail-Closed + `AGENTS.md` 9 行块外可选 `- 高危路径：`），按弹性预算输出带不可信数据块隔离的备料包。
- [`scripts/consult-arbiter.py`](scripts/consult-arbiter.py)（`≤ 440` 行）：默认起**全新无状态只读裁决实例**，递 **JIT 坐标指针卡** + 本地 `git diff --stat` + 客观问题单（无常态搬家车 diff 预装，自动定位目标 worktree `--cwd` 与强绑定 PR/Issue 探测；`15s` `--preflight` 探活支持带 `--session` 可达性探测；瞬时错/超时幂等重试 1 次；趁热追问支持短命原生 `--resume-session`；可选三家通用 `--session` 缓存提示，任一报会话不存在时自动回退 Fresh 读冻结 spec 并留痕，传 `--strict-session` 才禁回退），封装 `agy` / `claude` / `codex` 强化只读/禁写边界（`/tmp` 锁仅包原地续接非分叉会话），纯 Markdown 原文经 `--body-file` 完整回评（退出码 `0`/`2`/`4`）。
- [`scripts/wave-ready.py`](scripts/wave-ready.py)（`≤ 380` 行）：走 `cost=1` 压平式 GraphQL 查 GitHub 原生 `subIssues` + `blockedBy`（跨仓隔离、截断 fail-closed）与 `LC_ALL=C` worktree/PR 状态（`--scope repo` 自动将已 `CLOSED` 且无 open PR 的遗留 worktree 剔出在途计入 `stale_worktrees`），输出 `READY_TO_SPAWN`、`QUEUED_BY_LIMIT`、`RUNNING`（含 `has_worktree`/`has_open_pr`）、`PARKED`、`BLOCKED`、`DONE` 与 `queue_drained`；支持可配 `--max-in-flight` / `--scope {repo,parent}` 关键路径槽位限流与先阻塞后父子原子 `link` 挂载子命令。

合入前执行轻量只读 5 项核对（含核对最新 `[hive-arbiter]` 评论无未走 D3/人工确认的冻结 spec 变更或免审建议）并调 `gh pr merge --match-head-commit`。

<!-- s:review -->
## 审核哲学：分身不是第二个人

agent 派出的子 agent 仍是它自己的执行分身；换模型、名字或 prompt 不会自动变成独立意见，自测与草拟也不能冒充审核。

审核档位（不审 / 轻审 / 重审 / 重审+变异）由用户每轮当场选——或在已签署《交付宪章》内由 `scripts/review-prep.py` 按统一风险触发动态定档，但**每份 PR 仍独立过审留痕**。V3 对 [`references/25-standards/review-contract.md`](references/25-standards/review-contract.md) 落定四项防噪与防漏升级：

- **统一 0 Token 前置、失效证据闸与三块极简报告** — `scripts/review-prep.py` 先行完成机械质检与爆炸半径打包；方案审与代码审统一输出「**报告头 + 实锤问题列表 + 需拍板歧义**」。`阻断`（P0）/ `高`（P1）必须给出可复现失效链（`输入 → file:line → 必然失效`），否则降为 `低`；`低`（Nit）与 Linter 永不挡合不返工；`中` 限 R1 顺手修，R2 起只记不拦。审员默认采信作者同 `head` 自测实证（「没核」注沿用即合规）、不重跑全量测试并守分级步数护栏。
- **`Pre-existing` 独立分流** — 非本 PR 引入的存量老 Bug 单独标注，严禁绑架当前 PR（挡本单 / 被放大才修，P0 炸弹另开高优单，其余仅留评放行）。
- **1 审 1 新分身、R2 早熔断与重画升 `heavy`** — 严禁跨轮复用审核分身。统一风险触发（高危路径词段/语义、项目可选 `- 高危路径：`、实测爆炸半径可配线、最高风险优先 + Fail-Closed）管 R1（默认 `light` 单路；`heavy` 严格互斥为 Lane A 正向契约 + Lane B 逆向狩猎），R2/R3 增量复核默认 `light`（仅核上轮未闭阻断/高 + `prev_head..new_head`，遇 Fail-Closed、`--regression` 或增量越线升 `heavy`）。若 R2 同错修不动或震荡，提前按 `L0-7` 交 `scripts/consult-arbiter.py` 拍板；选择**重画 / 重写**即开新 epoch（`epoch >= 1`），**一律升 `heavy` 按新全量 diff 重新独立审核**，严禁借「禁派第 4 轮」免审或复用旧 `base` 报告。
- **无状态只读 JIT 裁决官** — 用户自由指定；默认以全新干净实例直读冻结 spec 与目标 worktree 实时源码（零跨单污染、无共享目录快照连坐）；提示词禁写 + CLI 强化只读/禁写；禁免审、禁静默改冻结硬契约或核心目标；纯 Markdown 原文必全量回评。

<!-- s:gates -->
## 硬闸严格，闸内顺滑

只有 8 条铁律（[`references/00-constitution.md`](references/00-constitution.md)）与 D0–D7 八类硬闸（[`references/20-decisions.md`](references/20-decisions.md)）以及不可逆动作（`L0-1`）、真实承重缺口（`L0-7`）会停住 agent。

- **阻塞式选项卡**（无或仅异步工具时正文附等价文字选项）先摆事实、差别与推荐，不造假选项。
- **少问废话** — 可从现行已拍板来源唯一推导的结论明示来源直落不重问；非承重写法由 agent 自主决定并报告。
- **零选修开关** — 11 份领域规范全量内置，仅按客观事实与项目声明的 4 档 `delivery` 拓扑（`none` / `mainline` / `three-tier` / `staging`）自动触发；直接干纯内部小改零额外文书税。

<!-- s:scars -->
## 每条规矩背后都有真实伤疤

真实事故记录于 [`references/40-cases/`](references/40-cases/)（只叙述与提议，本身不构成授权）：

- **判据漂移** — IDC 判据扩成 CIDR ∪ ASN，实现与父文档却滞留旧口径 → 单一 owner 替换式变更与 `scripts/check-change.py`。
- **并发认领** — 两个 agent 都把 `open` issue 当无人认领 → Git 建出独立 `issue/<N>` worktree 作为原子认领锁。
- **审核范围扩散** — 连续六轮审核不断叠规则导致互殴 → 成因分类、「能不能砍路径？」与 `R1–R3` 硬上限。
- **反复改已合并 spec** — 17 个提交重写已合并规格正文 → 合并即冻结，新开 spec 经 D1–D3，改旧已合并 spec 须走 D3。
- **重画免审、双账本、空手盲逛与 `sleep` 空等** — 借「禁 R4」豁免审核、手改脆弱 Markdown PR/`YAML` 表、跨轮复用审核分身、审核分身空跑百次 Bash 盲找调用点，以及主控反复 `Bash(sleep)` 轮询空烧上下文 → `scripts/review-prep.py` 0 Token 质检打包、GitHub 原生 `subIssues`/`blockedBy`、原子 WIP 与 PR 审单组槽位、1 审 1 新分身与跨 Harness 禁 `Bash(sleep)` 轮询。
- **补丁跑步机反弹** — 每出一次事就向必读核叠微条款 → 防膨胀三问：先角色隔离 → 次下沉脚本 / Hook → 最后才动规则正文（加一先合并或删一）。

<!-- s:limits -->
## 边界：它不做什么

- **不跑后台守护进程、不建本地状态机、不自建 `/tmp` 信箱、不静默自动续跑，也不提供操作系统级权限隔离** — `scripts/review-prep.py`、`scripts/consult-arbiter.py` 与 `scripts/wave-ready.py` 仅是按需或在用户显式签署宪章后调用的无状态 CLI 辅助脚本。
- **不保证永不出错** — 完成意味着约定交付存在、必要检查通过、无已知阻断且证据可核。
- **不把合并等同于上线** — 已合并 PR、标签或 tag 不等于线上部署验证成功。
- **不静默改动环境** — 不静默安装外部技能、建长期分支、改 CI/Hook 或造发布平台；issue/PR 流程假定 GitHub。

<!-- s:quickstart -->
## 安装与快速上手

克隆至客户端技能目录（也可克隆到工作目录再软链；需求澄清原生完成，不依赖外部澄清技能）：

```bash
git clone https://github.com/nano-sun99/spec-flow.git ~/.claude/skills/spec-flow
```

**接入项目**：说「把 spec-flow 应用到本项目」（旧接入迁移说「更新本项目的 spec-flow 接入」）。中央便携工具 `scripts/adopt.py` 仅向 `AGENTS.md` 写入单块 9 行只指向式档案（`CLAUDE.md` 导入 `@AGENTS.md`），默认附建 `docs/decisions/README.md`（除非 `--no-init-adr`）并按拓扑建标，绝不向目标仓复制规则正文或脚本。详见 [`references/50-adapters/README.md`](references/50-adapters/README.md)。

| 你怎么说 | 会发生什么 |
|---|---|
| 「修这个小 bug / 改错字」 | 说明改动面（未明示小改先发 5 行变更卡），开 `task/<slug>` worktree 验证后跑 `review-prep.py` 提 PR 走 D4——零额外文书税 |
| 「设计个人资料头像上传」 | 入口问询选开 Spec → D1 硬前提 → 单文件初稿 + D2 前方案寻优（`1–2` 只读 `Critic` 吃 `review-prep.py` 简报）→ D2 选审 → D3 合并 |
| 「做 `#12`」 | 核获批 spec SHA 与 `issue/12` worktree 锁，留 D0 委托痕，完工提 PR 写 `关联 issue：#12` |
| 「用 Hive Mind 推进 `#P`（或 `#N`）」 | 「单卡成章」签《交付宪章》（`L0-5`/`L0-7` 例外），配合原生 `wave-ready.py --max-in-flight`、`review-prep.py`、工蜂直连 JIT `consult-arbiter.py` 与 Park-and-Drain 推进，守原子 PR 审单组与禁 `Bash(sleep)` 轮询 |

<!-- s:verification -->
## 本仓自证与回归评测

规格、ADR、变更清单、案例、行为评测与校验脚本全在本仓。静态绿是必要条件，不代替客户端或生产实测：

- **行为级 Eval 套件（`evals/`）** — 37 条单文件自足场景（`01..37.json`：29 guardrail + 8 anti-bloat，覆盖入口闸门、方案寻优、默认 `N=1` 拆单倒置、交付红线、Park-and-Drain、工蜂直连 JIT 裁决、单内自治与原生 `subIssues`/`blockedBy` 流式发车）；注：`evals/baselines/2026-12-21-hive-delivery.json` 为此前 35/35 真模型旧快照，早于 `ADR-20261222` 与 `ADR-20261225` 改版，待按新规刷新（见 [`evals/README.md`](evals/README.md)）。
- **文档与预算门禁（`scripts/check-docs.sh`）** — 守卫分层预算（含 90% 预警、Eval 基线欠账与活跃规格滞留预警）、单行可见字数上限、相对链接与精确 `#锚点` 可达性以及双语 README 同步。
- **替换式变更校验器（`scripts/check-change.py`）** — 跨项目便携 `schema: 2` 薄声明 + 自动扫 diff 校验（`--root <project>`、`--draft`、manifest-only 尾钉扎）。
- **离线确定性单测** — 零模型调用覆盖统一审核前置引擎、无状态 JIT 裁决工具、原生任务图就绪队列、文档门禁、Eval Runner、接入工具与变更校验（`test-review-prep.py`、`test-consult-arbiter.py`、`test-wave-ready.py`、`test-check-docs.py`、`test-run-eval.py`、`test-adopt.py`、`test-check-change.py`）。

<!-- s:map -->
## 仓库地图

| 路径 | 职责 |
|---|---|
| `SKILL.md` | 唯一入口、角色短路守卫、运行循环、路由矩阵与异常协议 |
| `AGENTS.md`、`CLAUDE.md` | 本仓维护规矩与防膨胀三问；`CLAUDE.md` 导入 `AGENTS.md` |
| `references/README.md` | 四层结构、角色边界与阅读顺序地图 |
| `references/00-constitution.md` | L0：8 条铁律（`L0-1`–`L0-8`，仅用户按 `L0-8` 修改） |
| `references/10-stages.md` | L1：4 段阶段合同、核心术语与工作区/交付前置 |
| `references/15-records.md` | L1：四种载体（现状文档/spec/ADR/issue-PR）、连续 4 节记录、D0–D7 留痕、PR 原生关联与关单收尾 |
| `references/20-decisions.md` | L2：D0–D7 硬闸（含 Wave 派工与宪章例外）、交互卡片契约与标签确认 |
| `references/25-standards/` | 11 份内置领域硬规范唯一正文（`spec-governance`、`hive-critique`、`hive-delivery`、`review-contract`、`adr`、`labels`、`release`、`split-planning`、`parent-issue`、`ui-handoff`、`change-protocol`） |
| `references/30-playbooks/` | 4 份纯参考操作走法（`new-spec`、`direct`、`issue`、`worktree`） |
| `references/40-cases/` | L4：33 条事故与演练案例（只叙述提议，非授权） |
| `references/50-adapters/` | 只指向式项目接入契约、单块 9 行档案模板与 `scripts/adopt.py` 用法 |
| `assets/cover/`、`assets/logo/` | V3 Hive Mind 封面横幅（`hive-mind-cover.jpg`）与定稿 `A1 + D` Logo 套件、图标阶梯及 `manifest.json` |
| `docs/decisions/` | 跨任务架构决策记录（ADR）与索引 |
| `docs/archive/v1/` | 已废弃的 v1 文档与冻结的 `rationale.md`（历史档案） |
| `docs/maintainer-notes.md` | 本机软链接线与仓库历史 |
| `evals/` | 37 条行为级 Eval 场景、脱敏基线与 `evals/README.md` |
| `scripts/` | `specflow_meta.py`、`check-docs.sh` / `check_docs.py`、`check-change.py`、`adopt.py`、`run-eval.py`、`review-prep.py`、`consult-arbiter.py`、`wave-ready.py` 与离线单测 |

README 是介绍，实际执行请从 `SKILL.md` 进入各唯一正文 owner。

<!-- s:contributing -->
## 参与与许可

开 issue 或 PR。每条规则保持单一 owner，新增正文前先过「停补丁跑步机」三问，新教训记入 `references/40-cases/`，替换式变更跑 `scripts/check-change.py`，两份 README 同批同步并通过 `bash scripts/check-docs.sh`。

MIT，见 [LICENSE](LICENSE)。
