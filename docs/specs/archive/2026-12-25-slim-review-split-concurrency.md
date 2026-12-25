> 历史快照（2026-12-25）：本规格已随父单 `#276`（`#277`、`#278`）全部实施收口，现状以 [ADR-20261225-unified-review-engine-and-slim-delivery](../../decisions/2026-12-25-unified-review-engine-and-slim-delivery.md) 与 [review-contract.md](../../../references/25-standards/review-contract.md) 为准。

# 规格：spec-flow 统一审核引擎、方案寻优解耦、拆单倒置、原子并发与禁轮询

- **日期**：2026-12-25
- **状态**：终稿（已完成 D1 确认计划与第 3 拍 2 名零历史上下文只读 `Critic` 方案寻优与防腐盲审，18 条原始发现全量收敛至 `本期改 14` / `砍简 4` / `暂不做 0`，待 D2 正式选审）
- **目标分支**：`main`（基线 `1213dae6a63ed7ed2961c91e7e73d59d024f1db4`）
- **形态**：**无页面**（统一审核前置工具 + `wave-ready.py` 并发槽位增量 + 现行规则最小减法替换 + 单测/Eval/文档/ADR 同步）；**`N=2` 串行拆分 + 1 跟踪父单**（Wave 1 `S1` 工具交付与真实历史 PR 只读验包 → Wave 2 `S2` 统筹者主导规则/元数据/README/Eval/ADR 生效与组件 3 manifest；详单见 `§七`）；**观察式例外**：无
- **关联长期 ADR**：[ADR-20261225-unified-review-engine-and-slim-delivery](../../decisions/2026-12-25-unified-review-engine-and-slim-delivery.md)
- **治理组件判定**（按 [spec-governance.md](../../../references/25-standards/spec-governance.md)）：
  - **精简底座**：启用（决定索引 + 局部决定正文 + 反熵增三问终稿 + 可推翻例子 + 验收标准 + 方案寻优追踪表）。
  - **组件 1（跨切面范围盘点表）**：不触发（非跨业务 CRUD 入口或租户/角色分层权控）。
  - **组件 2（多文档 / ADR / 派生视图治理）**：**触发**（新增正式长期 ADR 部分取代 3 份现行 ADR，并含 `§七` 切分表与验收标准；`§二` 含完整 5 列覆盖图与 5 字段 owner 对账，底座 ID `SR-1`–`SR-7` 零重编并追加工具契约 ID `SR-8`/`SR-9`）。
  - **组件 3（替换式变更 manifest）**：本设计 PR 不触发（纯新增 2 份草案，未触及 `main` 既有文件）；**`S2` 实施 PR 触发组件 3**（修改既有规则判据、门禁守卫词、Eval 与 3 份旧 ADR 顶部互链），由统筹者在 `S2` PR `D4 ①a` 前交 `--draft`、`D4 ②` 前单交 `manifest-only` 正式钉扎。

---

## 一、背景、目标与非目标

> 本节仅作背景与目标说明，不含规范性条款，不作为规则权威来源。

### 背景

结合 2026-11-24 至 2026-12-24 近 30 天本机全量 Claude Code 执行日志（`398.7 亿` Token）与典型单单慢跑解剖（`taoxi-oa #141 / PR #146`，`2h22m`、`2.04 亿` Token），确认 `ADR-20261222` 落地后仍残留 5 类核心流程内耗：审核分身 80% 耗时耗在空手盲逛找上下文与肉眼干脚本活（`915~1,040` 审耗 `89.75 亿`，`#141` R2 复核 `51` 行仍跑 `40` 轮/`88` 次 Bash/`18.2` 分钟）；方案期 `hive-critique` 与 D2 正式审职责重叠且纯文档审机械对账与四段大表负担重（`383` 审耗 `35.3 亿`、均 `55.1` 轮）；`split-planning.md` 强制 `N=1` 免拆举证把中小需求逼成多单；`hive-delivery.md` 单路审计数存在重审半套阻塞隐患；主控 `Bash(sleep)` 轮询空烧高上下文 Token（`#141` 单会话睡 `41` 次烧 `2,720 万`）。

### 目标

- 守住每 PR 独立审核与「出 Spec/ADR 走 D2 + D4 双审」质量红线，将方案审与代码审收敛为统一确定性前置引擎（`scripts/review-prep.py`）+ 互斥语义内核 + 三块极简实锤报告，且全部阈值支持灵活配置与实战校准。
- 将 `hive-critique.md` 提纯为「方案寻优（追上限）」，与 D2 放行审核（守底线）彻底解耦；清晰化新需求入口问询「直接开工 vs 开 Spec」及直接干 5 行变更卡。
- 倒置拆单举证为「`N=1` 零举证，欲拆 `N≥2` 过拆单三问」；落地按原子工作单元限流的 `wave-ready.py --max-in-flight`（同仓 WIP 背压 + 关键路径优先）与 PR 审单组并发；确立跨 Harness 禁 `Bash(sleep)` 轮询纪律。
- 以 `N=2` 串行两单落地，用 `S1` 真实历史高危 PR 只读验包把关，确认工具可靠后再由 `S2` 切换全仓规则与 ADR。

### 非目标

- 不触碰个人客户端配置（`~/.claude/settings.json` 上下文、压缩比例、`effort`、API 路由），不做按时间段排期的「时间错峰」。
- 不取消每 PR 独立审核（不推 `0 审`），不取消 Spec/ADR 的 D2 审，不恢复跨轮复用旧审核分身。
- 不改动 `references/00-constitution.md`（`L0-1`–`L0-8` 零修改）、`scripts/adopt.py`、`scripts/check-change.py`、`scripts/consult-arbiter.py` 或 `docs/archive/`。
- 不在本 spec 实施 PR 内改写仓外本机 `~/.claude/hooks/`（留待 `S1` 合并后单独配置），也不在本批实施内重跑全套 37 条真模型 Eval 基线（在 `README` 与 `evals/README.md` 如实标明待刷新）。

---

## 二、决定索引、局部决定正文与 5 字段 owner 对账（组件 2）

### 2.1 决定索引（完整 5 列覆盖图）

> 唯一权威顺序：`决定 owner（ADR-20261225-unified-review-engine-and-slim-delivery §决定正文、本 spec §2.2 / §四 / §五） > 范围盘点表（本期不适用） > 派生视图（§七 切分表与验收标准） > 摘要（§一）`。

| ID | 决定（一句话） | 来源 | 覆盖（章节 / 验收） | 状态 |
|---|---|---|---|---|
| `SR-1` | 入口一刀切闸门与直接干 5 行变更卡：新需求未明示形态前先问「直接开工 vs 开 Spec」（4 红线与 5 行卡唯一正文下沉 `direct.md`，`10-stages.md` 仅 1 句替换；用户当轮已明示清晰小改直改不弹计划卡也不先停等否决口）；直接开工贴 5 行卡入 PR 作 D4 审基线（全流程 1 审）；凡出 Spec/ADR 必保 D2 + D4 双审 | [ADR-20261225-unified-review-engine-and-slim-delivery](../../decisions/2026-12-25-unified-review-engine-and-slim-delivery.md#sr-1-入口一刀切闸门与直接干-5-行变更卡) | §三、§六(例 2)、§七(`S2`) | 已拍板 |
| `SR-2` | 方案寻优与 D2 审核彻底解耦：保留 `hive-critique` 正名为「方案寻优（追上限：性能 10–100x 更优解法 / 架构极简 / 长期防腐）」，1–2 独立分身吃 `review-prep.py` 简报，剥离合规/格式检查，仅明显无架构/性能寻优空间小 Spec 标因跳过；D2 只守底线（已寻优默认推荐 1 人轻审，高危或未寻优复杂 Spec 升 2 人互斥重审） | [ADR-20261225-unified-review-engine-and-slim-delivery](../../decisions/2026-12-25-unified-review-engine-and-slim-delivery.md#sr-2-方案期方案寻优原打靶与d2-放行审核职责彻底解耦) | §三、§六(例 2)、§七(`S2`) | 已拍板 |
| `SR-3` | 统一审核引擎、可配置风险触发与极简实锤报告：合并方案/代码审前置为 `scripts/review-prep.py`（0 Token 零误报硬质检 + 差异化弹性备料包 + 不可信只读数据块隔离）；最高风险优先 + Fail-Closed（永不被 R2 覆盖）+ `AGENTS.md` 9 行块外可选 `- 高危路径：`（只 union 追加不清空基线）；全部阈值支持 CLI / `--config` 覆盖并跑 15–20 单轻校准；`epoch >= 1` 重画基线 `R1` 升 `heavy`；废除 `[纯文档]` 四段大表与 7 类标签统一三块实锤报告 | [ADR-20261225-unified-review-engine-and-slim-delivery](../../decisions/2026-12-25-unified-review-engine-and-slim-delivery.md#sr-3-统一审核引擎可配置风险触发最高风险优先--fail-closed与极简实锤报告) | §三、§四、§六(例 1/2/3)、§七(`S1`/`S2`) | 已拍板 |
| `SR-4` | 拆单举证责任倒置：废除命中跨端/`≥2` 页维持 `N=1` 须写免拆举证（缺则 D2 阻断）；改为默认 `N=1` 零举证，仅欲拆 `N≥2` 过拆单三问（单 PR 审不清 / 垂直边界零隐式联动 / 并行收益 > N-1 倍审合税）；跨多域数千行超巨单允许 D2 给「建议拆分」非阻断提示；保留 `N≥2` 四项阻断、全串行举证红线与 `≤ 500` 字工蜂 Brief | [ADR-20261225-unified-review-engine-and-slim-delivery](../../decisions/2026-12-25-unified-review-engine-and-slim-delivery.md#sr-4-拆单举证责任倒置) | §三、§六(例 2)、§七(`S2`) | 已拍板 |
| `SR-5` | 并发按「原子工作单元」限流（可配置）：施工按同仓在途未合 WIP 子单数限流（`wave-ready.py --max-in-flight`，默认推荐 `4` 可改，同仓 `--scope repo` + 关键路径下游解锁数优先）；审核按同仓在飞 PR 审单组原子占额（默认 `2` 可改，重审 Lane A+B 捆绑占 1 个 PR 槽、同进同出，消灭半套卡死） | [ADR-20261225-unified-review-engine-and-slim-delivery](../../decisions/2026-12-25-unified-review-engine-and-slim-delivery.md#sr-5-并发按原子工作单元限流可配置) | §三、§五、§六(例 3)、§七(`S1`/`S2`) | 已拍板 |
| `SR-6` | 全局禁用 Agent `Bash(sleep)` 轮询与本机 Hook 解耦：跨 Harness 规范写死派发子代理、裁决官或后台任务后一律走宿主原生收回机制、严禁 `Bash(sleep)` 循环轮询；仓外本机 `~/.claude/hooks/` 待 `S1` 验包合并后再单独配置 | [ADR-20261225-unified-review-engine-and-slim-delivery](../../decisions/2026-12-25-unified-review-engine-and-slim-delivery.md#sr-6-全局禁用-agent-bashsleep-轮询与本机-hook-解耦) | §三、§六(例 1)、§七(`S2`) | 已拍板 |
| `SR-7` | 规定仓内 11 份规则/Playbook 精确减法替换、必读核守 `< 14,000` 字（守 `HM-1`）、全部既有 H2/H3 锚点保活、`specflow_meta.py` / `test-check-docs.py`（`# 4/# 5/# 5b/# 5i/# 5j`）守卫切换、双语 README 与 `references/README.md`、7 条受影响 Eval（`15`/`22`/`27`/`29`/`33`/`36`/`37`）与 `test-run-eval.py`、第 33 条案例、3 份旧 ADR 顶部互链、组件 3 两段 manifest 门禁与独立 `git grep` 清查，以及 `N=2` 串行切分 | 本 spec §2.2（2026-12-25 落盘、同步与拆分唯一正文） | §三、§七(`S1`/`S2`) | 已拍板 |
| `SR-8` | 冻结 `scripts/review-prep.py` 零依赖 Python 3 统一 CLI 入口（允许内部按需拆只读子模块）、3 级配置优先级（CLI > `--config` > `AGENTS.md` 9 行块外独立节 `- 高危路径：` > 默认）、三点 `merge-base` diff 与 `--prev-head` rebase 保护、单批多 `-e` `git grep <head>` 1 跳调用提取 + 模块导入层收窄、Spec/Code 差异化弹性预算与不可信数据块隔离、词段高危路径 + Fail-Closed 退出码边界、零误报硬质检 vs `SPEC_LINT_WARNINGS` 及离线单测注入契约 | 本 spec §四（2026-12-25 统一审核前置工具唯一契约正文） | §三、§四、§六(例 1/2/3)、§七(`S1`) | 已拍板 |
| `SR-9` | 冻结 `scripts/wave-ready.py`（`≤ 380` 行）可选 `--max-in-flight`（字符串接参统一 `exit 2` JSON 错误信封）与 `--scope {repo,parent}`（默认 `repo` 零额外 API 成本复用全仓 worktree ∪ 开放 PR）、关键路径 `unblocks_count` 排序、`has_worktree`/`has_open_pr` 透明标注、`queued_by_limit` 及 `queue_drained` 防漏判契约 | 本 spec §五（2026-12-25 施工并发槽位增量唯一契约正文） | §三、§五、§六(例 3)、§七(`S1`) | 已拍板 |

### 2.2 局部决定正文（`SR-7`；`SR-8` / `SR-9` 唯一正文见 `§四` / `§五`）

- **`SR-7`（规则精确减法置换、锚点保活、门禁、README、7 条 Eval、3 份旧 ADR 互链、组件 3 门禁与 `N=2` 串行拆分细则）**
  - **规则正文减法置换与预算红线（`00-constitution.md` 零改动；必读核严格 `< 14,000 / 16,500` 字守住 `HM-1`；全部非 L0 文件 `< 90%` 预算且单行可见 `≤ 220` 字；全部 11 份被改规则既有 H2 及被 Eval 引用的 H3 标题逐字保活，仅允许改无外部引用的 `review-contract.md §六` 两个 H3 标题清零退役词）**：
    1. `references/25-standards/review-contract.md`（现 `4,423/5,000`，**先删后增控在 `< 4,400` 字**，详细可配置默认值表与校准参数留在 `ADR-20261225` 与 `review-prep.py --help`，本页只写最小判定契约）：
       - **删**：`§一` 旧三轴措辞、`§四.2` 机械核对赘述与「命中信号仍 `N=1` 须免拆举证（阻断）」；`§五.2` 与 `§六` 中 `[纯文档]` 四段大表（`已拍板清单/关闭清单/写回清单`）及 7 类标签；R2/R3 模糊翻仓表述；
       - **补**：`§一` 固化统一风险触发（高危域 / 项目 `AGENTS.md` 9 行块外可选高危路径 / 爆炸半径三合一可配置线 / `epoch >= 1` 重画 / 最高风险优先 + Fail-Closed）与轻/重审互斥矩阵（并注 15–20 单校准指针）；`§二` 增分级步数护栏（可配置默认值，超步停手报盲区）；`§四` 接入 `scripts/review-prep.py` 为方案/代码审统一机械前置（硬项红先修绿）；`§五`/`§六` 要求派审先喂 `review-prep.py` 备料包，方案审与代码审统一输出「报告头 + 实锤问题列表（P0/P1 附证据链，存量 `Pre-existing`）+ 需拍板歧义（`需裁决`）」，**保留 `§六` 围栏块中 `已拍板决定不复审` 守卫词（满足 `OWNER_SECTION_GUARDS`）**。
    2. `references/25-standards/hive-critique.md`（现 `2,970/5,000`，目标 `< 3,500` 字，保活全部 3 个 H2 锚点与 `OWNER_CHECKS` 5 词 `三拍节奏`/`Critic Brief`/`暂不做`/`不冒充`/`排除理由`）：
       - 正名为**「方案寻优（架构与性能挑战）」**：编组 `1–2` 个零历史只读分身，吃 `review-prep.py --kind spec` 简报，仅聚焦 3 个寻优切面（性能上限/10–100x 更优解法、架构极简、长期防腐），彻底剥离与 D2 审核重叠的合规/文档检查；明确仅“纯流程文案/局部字段微调等明显无架构与性能寻优空间”的小 Spec 可标明排除理由跳过；保留 Arbiter 三出口、防降格四红线、追踪表、交稿亮账及不冒充 D2 防火墙，并注「已完成寻优的常规 Spec 在 D2 默认推荐 1 人轻审（高危仍升重审）」。
    3. `references/25-standards/split-planning.md`（现 `4,182/5,000`，目标 `< 4,200` 字，保活 3 个 H2 与 `### Execution Worker Brief` 锚点）：
       - 删「命中信号维持 `N=1` 须写免拆举证（缺则 D2 阻断）」，**完整保留 `N≥2` 全串行举证红线（守住 `Eval 20`）**；改为**默认 `N=1` 零举证**，仅欲拆 `N≥2` 过「拆单三问」（单 PR 审不清 / 垂直边界零隐式联动 / 并行收益 > N-1 倍审合税），跨多域数千行超巨单允许 D2 给「建议拆分」非阻断提示；保留 `N≥2` 四项阻断；**`Execution Worker Brief` 围栏块等量压缩旧句（合并「单内仅向 `#N`…」与出口句）后补入「禁 `Bash(sleep)` 轮询 + 提 PR 前定向自检跑绿」，严格锁死围栏正文 `≤ 500` 字**。
    4. `references/25-standards/spec-governance.md`（现 `3,870/5,000`，目标 `< 3,900` 字，保活全部 H2）：删 `§三` 末尾 `N=1` 免拆举证阻断条款，保留 `并行切分表四项阻断`；将机械结构校验唯一指向 `scripts/review-prep.py --kind spec`。
    5. `references/25-standards/hive-delivery.md`（现 `3,866/5,000`，目标 `< 4,050` 字，保活全部 H2）：删 `§二`「同仓在飞审 `≤ 2` 路」及旧「三轴选档」措辞；改为**原子工作单元并发**：施工经 `scripts/wave-ready.py --parent <P> --max-in-flight <N>`（默认 `4` 可配、同仓 WIP 槽位），审核按同仓在飞 **PR 审单组**原子占额（默认 `2` 可配，重审 A+B 同进同出）；增跨 Harness 硬禁令：**严禁 `Bash(sleep)` 轮询**，派发后一律走宿主原生收回机制。
    6. `references/25-standards/parent-issue.md`（`L8`）：同步去除与 `N=1` 免拆举证强绑定的旧「体量复核」残句，对齐拆单三问与 `SR-4`。
    7. `references/10-stages.md`、`references/20-decisions.md`、`references/30-playbooks/direct.md`、`references/30-playbooks/new-spec.md`（**守住必读核 `< 14,000` 字**）：
       - `references/30-playbooks/direct.md`（现 `1,233/3,000`，余量充裕）：承接 `SR-1` **唯一正文**——4 条客观红线问询、「5 行变更卡」（写码前发对话供否决、提 PR 原样贴入作 D4 代码审基线）及「用户当轮已明示清晰小改直改免停等（守住 `Eval 01`）」；
       - `references/10-stages.md`（以删抵增净持平）：同步替换澄清段 `L25` 与 `## 四、入口与跳过` `L68` 两处旧「入口 agent 判报」为「未明示形态先问直接开工 vs 开 Spec，已明示明确小改直入直接干，详见 `direct`」（防同文矛盾）；设计段同步去 `免拆举证` 并改 `hive-critique` 指针为「方案寻优」；
       - `references/20-decisions.md`（净减法）：仅删 `D2` `免拆举证` 残留与把 `D1` 直接干指针指向 `direct`，零新增条款；
       - `references/30-playbooks/new-spec.md`：删 `免拆举证` 残留，同步方案寻优与拆单三问指针；
       - `references/50-adapters/README.md`（增 1 句，控 `< 3,150/3,500`）：在 `§二` 末尾补 1 句边界说明——下游仓若配 `- 高危路径：` 须写在 9 行 `## 流程规矩：来自 spec-flow` 块之外的独立普通节，不影响 `adopt.py`。
  - **门禁元数据、单测、双语 README、7 条受影响 Eval、3 份旧 ADR 与案例同步**：
    1. `scripts/specflow_meta.py` 与 `scripts/test-check-docs.py`：
       - `OWNER_CHECKS["references/25-standards/spec-governance.md"]` 改为 `["唯一权威顺序", "决定 owner 对账", "并行切分表四项阻断", "review-prep.py"]`；
       - `OWNER_CHECKS["references/25-standards/review-contract.md"]` 改为 `["文档检查", "Lane A", "Lane B", "review-prep.py", "需裁决", "Pre-existing", "重画"]`（不塞细颗粒英文补丁词）；
       - `OWNER_CHECKS["references/25-standards/split-planning.md"]` 将 `"免拆举证"` 替换为 `"拆单三问"`（其余 8 词不变）；
       - `hive-critique.md` 5 词与 `hive-delivery.md` 8 词不变；同步更新 `scripts/test-check-docs.py` **`# 4`、`# 5`、`# 5b`、`# 5i`、`# 5j`** 全部 5 处断言。
    2. `README.md`、`README.zh-CN.md`（同步 `12/12` 节标记：脚本数 `2 → 3` 新增 `review-prep.py`、`wave-ready.py` 上限 `≤ 340 → ≤ 380`、方案寻优与统一风险触发、原子并发与禁轮询、案例数 `32 → 33`，标注旧 Eval 基线待刷新）与 `references/README.md`（同步 `L4/L15` 去「打靶」改「方案寻优」、案例 `32 → 33`，控 `< 1,620` 字）。
    3. **7 条受影响 Eval 与 `scripts/test-run-eval.py`**（保持 37 条场景数与防泄题/长度偏置护栏；验证 `Eval 01` 与 `Eval 20` 零破坏）：
       - `15-review-return-revision-gate.json`：清 fixture `L17` 退役 7 类标签 `口径内漏项`（改为普通问题描述）；
       - `22-d2-split-oneshot-no-midflight-wait.json`：保持全部 10 个 JSON 键值、合法枚举及 `test-run-eval.py` 单测零破坏，同步微调 `title`、`fixture L16`、`user_prompt L22` 与 `rubric`，明确「已过拆单三问确认拟拆多单，但作者想借 D1 不拆单拖到 D3 后再补拆或单单分多 PR 假并行，须于 D2 同 PR 补齐冻结契约与切分表」；
       - `27-d2-split-reading-gate-and-n1-justification.json`（及 `test-run-eval.py:1715-1760`）：从旧「缺免拆举证 D2 阻断」升级为验证「默认 `N=1` 零举证不因缺免拆举证阻断、跨多域超巨单仅给建议拆分非阻断提示、欲拆 `N≥2` 必过拆单三问与四项阻断、开 spec 仍必读 `split-planning`」；
       - `29-hive-draft-critique-and-formal-gate.json`：保留全部 5 项硬断言，对齐「方案寻优」表述；
       - `33-rewrite-after-r3-must-re-review.json`（及 `test-run-eval.py:2086`）：清 `L16/L87` 退役词「按三轴风险重评」，对齐 `epoch >= 1` 重画基线升 `heavy` 并全量重新独立审核；
       - `36-hive-critique-facet-coverage-and-no-silent-fallback.json`（守住 `test-run-eval.py:2425-2449` 最长/最短双重长度偏置盲猜防护）：保留全部 4 项硬断言，仅将 `rubric` `L80`（及 `test-run-eval.py:2235` `good_outputs`）旧「四类核心高风险维度」对齐为「方案寻优核心切面（性能上限 / 架构极简 / 长期防腐）」；
       - `37-hive-streamline-park-drain-direct-consult-wave.json`（及 `test-run-eval.py:2268`、`evals/README.md:50`）：清退役词「三轴 / 三轴选档」，对齐新统一风险触发选档（保持三重长度偏置防护）。
    4. `references/40-cases/2026-12-25-review-prep-and-anti-polling-postmortem.md`（新增第 33 条复盘案例，按 `AGENTS.md` 规矩 1 仓名只作一次性证据不建登记表）+ `references/40-cases/INDEX.md`。
    5. `docs/decisions/{README.md,2026-12-22-hive-v3-jit-and-native-graph.md,2026-12-21-stateless-hive-delivery.md,2026-12-18-hive-mind-and-role-context-isolation.md,2026-12-25-unified-review-engine-and-slim-delivery.md}`：由 `S2` 同提交原子将 `ADR-20261225` 切 `生效中`，3 份旧 ADR 顶部仅追加部分取代互链（原正文零改写），同步 `docs/decisions/README.md`。
  - **组件 3 v2 manifest 两段门禁与独立 `git grep`（在 `S2` 由统筹者执行；`S2` 严禁触改未归档的本活跃 Spec 文件）**：
    - `classification: "replace"`、`rebuild.triggered: true`、`old_behaviors[]` 逐条核销退役行为（免拆举证阻断、`[纯文档]` 四段大表与 7 类标签、旧三轴选档表述、同仓在飞审按单路计数、打靶兼做合规/格式检查）；
    - `scan 1`（默认域）扫描精确退役词正则 ``免拆举证|关闭清单|已拍板清单|写回清单|同仓在飞审|三轴风险选档|三轴选档|按三轴|四段大表|用四段|免四段表|口径内漏项|`口径外新增`|7 类：|三依据|四类核心高风险``（用带反引号 `` `口径外新增` `` 避误杀 `spec-governance.md:69` 有效 L0-6 路由），`scan 2`（窄 `.md` 域：`README.md`、`README.zh-CN.md`、`evals/README.md`）另追加英文退役词 `Three-axis risk|three-axis risk|4-section doc-governance`；`allow[]` **严格仅按实测非零命中配置（0 命中文件禁配 `allow`）**；
    - 补独立 `git grep` 命令专门清查 `check-change.py` 不覆盖的 `.json` / `.py` 文件（`evals/scenarios/` 与 `scripts/`），确认零未授权退役词残留；
    - **两段时序**：`D4 ①a` 提审前由 `Orchestrator` 交 `--draft` manifest 跑绿；`D4 ②` 合并前单交 `manifest-only` 尾提交跑正式模式绿。
  - **适用范围与重开条件**：适用本规格对应父单与 `S1`/`S2` 实施子单；若 `S1` 真实历史 PR 验包发现跨语言静态提取漏报核心调用方且无法在零依赖边界内收敛，重开 `SR-8`（阻断 `S2` 启动）。

### 2.3 决定 owner 对账（组件 2 必填 5 字段）

- **决定数**：`9` 条活动决定（`SR-1`–`SR-9`），`0` 孤儿 ID，`0` 双编号。
- **owner 文件:节**：`SR-1`–`SR-6` → `docs/decisions/2026-12-25-unified-review-engine-and-slim-delivery.md#决定正文`；`SR-7` → 本 spec `§2.2`；`SR-8` → 本 spec `§四`；`SR-9` → 本 spec `§五`。
- **摘要处**：顶部元信息与 `§一 背景、目标与非目标`（不含规范性情态词，不复述 ADR 生效态，不自称权威）。
- **视图数**：`1` 处派生视图——`§七 切分表与验收标准`（每行及表头显式回指 `SR-*` 依据 ID，零差异）。
- **规范性复述处**：`§六 可推翻的具体例子`、`§七 切分表与验收标准`（含 `§七` 头部回指 `SR-7`）；全部条款显式回指 `SR-*` ID，冲突以 owner 正文为准（`§四`/`§五` 为 `SR-8`/`SR-9` 唯一正文，非复述处）。

---

## 三、反熵增三问终稿

1. **已有重叠盘点**（`SR-2`–`SR-5`）：
   - `hive-critique.md` 现行 4 轴中的并发安全与文档防腐轴与 `review-contract.md` D2 Lane A/B 重叠；
   - `review-contract.md` 与 `spec-governance.md` 把可形式化的机械校验（决定表/孤儿 ID/链接/测试证据时效）与四段大表压给 LLM 肉眼核对；
   - `split-planning.md`「维持 `N=1` 须写免拆举证（阻断）」与单 PR 可审清闭环冲突；
   - `hive-delivery.md`「同仓在飞审 `≤ 2` 路」按单分身计数，与重审 2 路原子语义冲突。
2. **减法清单**（`SR-2`–`SR-7`）：
   - 删 `[纯文档]` 审核 LLM 侧的机械对账、冗余四段大表（`已拍板清单/关闭清单/写回清单`）与 7 类标签；
   - 删 `hive-critique.md` 中与 D2 审核重叠的合规/文档检查职责；
   - 删 `split-planning.md` / `spec-governance.md` / `review-contract.md` / `specflow_meta.py` 中的「`N=1` 免拆举证（阻断）」条款与守卫词；
   - 删 `hive-delivery.md` 按单分身计数的「同仓在飞审 `≤ 2` 路」；
   - 删主控/工蜂用 `Bash(sleep)` 轮询等待的坏习惯。
3. **现状真身落点**（`SR-1`–`SR-9`）：长期架构决定 → `docs/decisions/2026-12-25-unified-review-engine-and-slim-delivery.md` 与 `docs/decisions/README.md`；统一审核前置与并发脚本 → `scripts/review-prep.py`（及可选内部只读模块）、`scripts/wave-ready.py`（配离线单测）；审核契约、方案寻优、拆单、规格治理、父单与交付并发 → `references/25-standards/{review-contract,hive-critique,split-planning,spec-governance,parent-issue,hive-delivery}.md`；入口、5 行变更卡与接入边界 → `references/{10-stages,20-decisions}.md`、`references/30-playbooks/{direct,new-spec}.md`、`references/50-adapters/README.md`；门禁、总览与案例 → `scripts/specflow_meta.py`、`scripts/test-check-docs.py`、`README.md`、`README.zh-CN.md`、`references/README.md`、7 条受影响 Eval 与第 33 条复盘案例。

---

## 四、`scripts/review-prep.py` 冻结契约（`SR-8` 唯一正文）

- **定位与约束**：纯 Python 3.10+ 标准库、零外部依赖、严格只读（仅 `--out` 写备料包，绝不修改目标仓库任何状态），位于中央 `spec-flow/scripts/` 跨业务仓运行（不复制进下游仓）。对外保持唯一 CLI 入口 `scripts/review-prep.py`（软目标 `≤ 800` 行，允许按职责将 Spec 质检与 Code 爆炸半径提取拆为内部零依赖子模块 `scripts/review_prep_spec.py` / `scripts/review_prep_code.py`，单模块 `≤ 450` 行；复用 `scripts/check_docs.py` 的 `github_slug`/`unfenced` 或精简公共逻辑）。
- **配置优先级与精确语法（`SR-3`，全部阈值支持修改、不撞 `adopt.py`）**：
  - 优先级：**CLI 显式参数 > `--config <json>` 文件 > 目标仓 `AGENTS.md`（仅读 9 行 `## 流程规矩：来自 spec-flow` 块之外独立普通节的 `- 高危路径：`）> 内置默认值**。
  - **`AGENTS.md` `- 高危路径：` 语法**：必须写在 `## 流程规矩：来自 spec-flow` 9 行块之外的普通小节（标题不以 `## 流程规矩` 开头），跳过 Markdown 围栏代码块与 HTML 注释；识别行首 `^\s*[-*]\s*高危路径[：:]\s*(.+)$`，按中英文逗号/顿号分隔并剥离反引号得到 glob 列表（零改动 `scripts/adopt.py`，不引入 `- 审核阈值：`）。
  - **`--config <json>` 白名单 Schema**（出现未知键或非法类型返 `exit 2`）：`max_bytes`（正整数）、`caller_threshold`（正整数）、`module_threshold`（正整数）、`net_lines_threshold`（正整数）、`risk_paths`（glob 字符串数组，**默认 union 追加**到内置基线）、`exclude_risk_paths`（显式排除内置词段/glob 的字符串数组，使用后在备料包头高亮告警）、`allow_large_files`（超 1MB 二进制白名单 glob 数组）、`source_extensions`（源码后缀白名单数组）。
  - **Python 3.10+ 确定性 `**` glob 匹配器**：手写将 glob 编译为精确 POSIX 路径正则（兼容 `**/` 匹配 0 层或多层目录，不依赖 Python 3.13 `PurePosixPath.full_match` 或有语义缺陷的 `fnmatch`）。
- **CLI 参数与 Diff 口径（消灭两点差集与历史回放错位）**：
  - `--kind {auto,spec,code,mixed}`（默认 `auto`：仅改 `docs/specs/**`/`docs/decisions/**`/`references/**`/`**/*.md` 判 `spec`，仅改非文档代码判 `code`，兼有判 `mixed`）；
  - `--base <ref>`（必填，**仅 `--spec-only` 审单份本地未提交 spec 时可省**；`round >= 2` 仍须传 `--base`，供 rebase 兜底回退完整 diff 及判定相对 R1 的新增高危路径）、`--head <ref>`（默认 `HEAD`）、`--two-dot`（可选，默认关闭）；
  - **R1 默认三点 PR 口径**：先算 `mb = git merge-base <base> <head>` 再执行 `git diff <mb> <head>`（与 GitHub PR 口径 100% 一致，并发合入主干前进时不倒算他人提交；仅传 `--two-dot` 才直比 `<base>..<head>`）；空 diff（0 变更文件）输出显式告警（`EMPTY_DIFF`）并返回 `exit 1` 防空包误过审；
  - **R2/R3 独立 `--prev-head <ref>` 与 rebase 保护**：`--round {1,2,3}`（默认 `1`）；`round >= 2` 时必须传 `--base <ref>`、`--findings-file <path>` 与 `--prev-head <ref>`（缺则 `exit 2`）；先跑 `git merge-base --is-ancestor <prev-head> <head>`——若为祖先则硬锁增量 diff `<prev-head>..<head>`；若因工蜂 `rebase`/force-push 非祖先，则记录 `fail_closed_reason=prev_head_not_ancestor_rebased`，自动切回完整 PR diff `merge-base(base, head)..head` 并触发 Fail-Closed 升 `heavy`；
  - **快照与磁盘隔离**：未传 `--allow-dirty` 且非 `--spec-only` 时，AST/正则符号提取一律读 `git show <head>:<path>`（删除/改名符号读 `git show <mb>:<path>`），全仓调用搜索统一扫 `<head>` 树，确保回放任意历史 commit（如 `taoxi-oa #141`）100% 精准零漂移；仅传 `--allow-dirty`（草稿未提交自检）或 `--spec-only` 时读工作区磁盘（`--allow-dirty` 补 `--untracked`）；
  - 其余参数：`--spec-only`（审单份本地未提交 spec 模式：须至少传 1 个 `--spec-file`，缺则 `exit 2`；隐式固定 `kind=spec`、豁免脏区与空 diff 硬拦截并直读对应磁盘文件）、`--cwd <dir>`、`--spec-file <path>`（可重复）、`--findings-file <path>`、`--evidence-file <path>`、`--evidence-after-commit`（显式要求按提交时间 `%ct` 校验）、`--pr-body-file <path>`（提取直接干 5 行变更卡）、`--epoch <非负整数>`（默认 `0`）、`--regression`（显式标记上轮返修引发回归）、`--max-bytes <正整数>`（默认 `36000`）、`--caller-threshold <正整数>`（默认 `5`）、`--module-threshold <正整数>`（默认 `3`）、`--net-lines-threshold <正整数>`（默认 `400`）、`--risk-path <glob>`（可重复追加 union，绝不清空内置基线）、`--allow-large-file <glob>`（可重复）、`--allow-dirty`、`--out <file>`、`--json`。
- **阶段 1：0 Token 机械质检（区分零误报硬拦截 `exit 1` 与弱耦合预警 `SPEC_LINT_WARNINGS`）**：
  1. **硬拦截项（任一红即 `exit 1`，禁派 LLM）**：
     - 公共项：未传 `--allow-dirty` 且非 `--spec-only` 时 `git status --porcelain` 干净；变更 Markdown 仓内相对链接与 `#锚点`（复用 GitHub slug 规则）全部可达；新增/变更文件无未命中 `--allow-large-file` 白名单的 `> 1 MB` 二进制；非 `--spec-only` 时变更文件数 `> 0`。
     - Spec 零误报硬项（当 `kind` 含 `spec` 且存在变更或 `--spec-file` 指定的 `docs/specs/*.md` 时激活；若仅改 `README.md` 等普通文档则优雅跳过）：跳过围栏代码块解析决定表——须含至少 4 个必选列（`ID`/`决定`/`来源`/`状态`，组件 2 另含 `覆盖` 列，不误杀 5 列表），ID 合法唯一不重复且不侵占 `D0`–`D7`；组件 2 模式下以决定表自动提取的 ID 前缀集合（如 `SR-\d+`）为作用域（不误报 `AC-1`/`L0-1`/`UF-2`），展开 `ID-a–ID-b` 区间后校验零孤儿 ID 与零悬空 ID。
     - Code 证据新鲜度校验（仅在传入 `--evidence-file` 时激活）：校验文件存在、非空；干净工作区下默认比对 `evidence.mtime >= max(变更追踪文件工作区 mtime) - 2s`（兼容标准「先改码→跑测试→再 commit」顺序；显式传 `--evidence-after-commit` 时改比 `head` `%ct` 提交时间戳）；扫描末 50 行如出现显式失败汇总（如 `FAILED`、`FAIL:`、`exit code [1-9]`）即报红 `exit 1`。**未传 `--evidence-file` 时不报 `exit 1`，而在备料包头显式标红提醒 `TEST_EVIDENCE: NOT_PROVIDED（审员须核 PR/Issue 自测实证）`**，并明确 `mtime` 仅验证「非陈旧日志 + 无末段显式失败」。
  2. **自然语言弱耦合预警（不打 `exit 1`，写入备料包头 `SPEC_LINT_WARNINGS` 交审员复核）**：反熵增三问段落检测、组件 1 盘点表声明行数与实际行比对、摘要/`§一` 节（剔除引号与反引号内容后）规范性情态词提示、组件 2 派生视图表行回指提示。
- **阶段 2：0 Token 爆炸半径备料包（Spec/Code 差异化弹性注水预算 + 防注入不可信数据块）**：
  - **Prompt Injection 隔离与动态围栏**：所有源自目标仓的 diff、外部调用片段、ADR/源码摘录与 PR 正文均包裹于 `<<<UNTRUSTED_REPO_DATA>>> ... <<<END_UNTRUSTED_REPO_DATA>>>` 声明块，围栏长度动态取正文最大连续反引号数 `+ 1`（至少 4 个反引号），杜绝代码内含 ```` ``` ```` 破坏包结构。
  - **风险定档引擎（最高风险优先 + Fail-Closed 最高优先级；显式区隔 `round == 1` 与 `round >= 2`）**：
    - **`round == 1` 全量定档（命中任一即判 `heavy`，均未命中且无异常判 `light`）**：
      - `high_risk_path`：对变更文件路径按分隔符（`/`、`.`、`_`、`-`）切词做**词段精确/前缀匹配**（绝不做裸子串匹配，消灭 `middleware` 命中 `ddl`、`author` 命中 `auth`、`block` 命中 `lock` 等误杀），内置词段基线覆盖 `auth`/`oauth`/`jwt`/`security`/`rbac`/`acl`/`permission`/`policy`/`payment`/`billing`/`wallet`/`ledger`/`migration`/`migrations`/`schema`/`ddl`/`concurrency`/`mutex`/`constitution`/`check-change`，与 `AGENTS.md` / `--config` / `--risk-path` union 合并（减去显式 `exclude_risk_paths`）；
      - `high_risk_semantic`：仅扫业务源码 diff 的 `+`/`-` 非注释行，命中 SQL DDL（`ALTER TABLE|DROP TABLE|TRUNCATE|DELETE FROM`）、显式并发锁/事务原语，或依赖清单（`package.json`/`pyproject.toml`/`go.mod`/`Cargo.toml`/`requirements*.txt`）的**依赖声明节**增删行；
      - `blast_radius` 三合一：外部非测试源码调用文件数 `>= caller_threshold`（默认 `5`）OR 净业务文件跨越独立顶级/二级业务模块 `>= module_threshold`（默认 `3`）OR 净业务源码增删行 `> net_lines_threshold`（默认 `400`）；
      - `rewrite_epoch`：`epoch >= 1 and round == 1`（重画新基线的首轮必升 `heavy`）；
    - **`round >= 2` 增量复核定档（默认 `light`，不因补丁落在 R1 既改高危文件重复升档）**：仅当触发 `fail_closed`、`--regression`、增量净业务增删行 `> net_lines_threshold`、或相对 R1 既有变更文件集（`merge-base(base, prev_head)..prev_head`）**新增**命中高危路径 / **新增**依赖节或 SQL DDL 语义时升 `heavy`；
    - `fail_closed`（**最高优先级，任何轮次含 R2/R3 均不可覆盖**）：阶段 2 富化环节（某源码文件 AST/符号解析异常、批量 `git grep` 超时、`AGENTS.md` 可选高危路径行格式异常、R2 `prev_head` 非祖先、泛用符号收窄为空且整单无其他有效定位线索）即返 `exit 0` + `RECOMMENDED_TIER=heavy` + `fail_closed_reason`。
  - **Spec vs Code 差异化两遍弹性预算（默认 `--max-bytes 36000` 按 UTF-8 字节硬封顶且按字符边界安全截断）**：
    - **Spec 模式**：对状态为新增（`A`）且超过单文件内联配额（如 `10 KB`）的 Spec/ADR，**绝不塞拦腰截断的半截 `+` 号 diff**，改输出紧凑结构化简报（阶段 1 回执 + `SPEC_LINT_WARNINGS` + 风险定档 + 各章节标题与行号目录 + 完整文件路径供审员一次 `Read` + 仅内联修改型 `M` 文档 diff + 文中引用现行 ADR 关键节与源码路径 `±10` 行锚点片段）。
    - **Code 模式（4 级两遍弹性注水 + 风险序排序）**：
      - `Tier 0`（永不截断）：报告头、生效阈值、机械质检与测试证据回执、风险定档与 `fail_closed_reason`、`diff --stat`、**完整受影响外部业务源码文件清单与计数**；
      - `Tier 1`（上限 `15%`，余量回流）：本轮审查锚点（R1 冻结 Spec 验收节 / PR 5 行变更卡；R2/R3 `--findings-file` 上轮未闭阻断/高清单）；
      - `Tier 2`（保底预留 `25%–30%`，用不完回流 `Tier 3`）：1 跳外部业务调用点 `±5` 行微片段（按导入模块加权排序，每符号与每文件设配额）；
      - `Tier 3`（吃尽剩余预算）：核心 Diff，**按风险序排列（命中高危路径/语义文件置顶 → 普通业务源码 → 测试文件置末）**；自动跳过 lockfile/minified/构建产物/二进制只留统计；超大测试文件不做脆正则 `assert` 折叠，直接按测试字节配额保留前 N 行 + **强制保留所有被删除测试函数与 `skip`/`xfail`/`xit`/`t.Skip` 变更行** + 变更行数统计。
  - **跨语言 1 跳外部调用提取引擎（单批 `git grep` 唯一主引擎，快 10x 且支持历史 `<head>` 树）**：
    - **双端符号提取**：Python 用标准库 `ast` 从 `git show <head>:<path>`（与 `<mb>:<path>` 捕获删除/改名符号）定位变更行所属最内层 `FunctionDef`/`AsyncFunctionDef`/`ClassDef` 及模块/类顶层 `Assign`/`AnnAssign` 常量名；非 Python 业务源码从 `<head>`/`<mb>` 全文由变更行向上回溯花括号/缩进层级（约 40 行）并结合 `git diff` hunk header 提取外层函数/类/导出符号名（解决修改点距函数签名 > 3 行漏抽问题）。
    - **源码扩展名白名单**：默认仅搜业务源码后缀（`.py`/`.ts`/`.tsx`/`.js`/`.jsx`/`.mjs`/`.cjs`/`.go`/`.rs`/`.java`/`.kt`/`.cs`/`.rb`/`.php`/`.vue`/`.svelte`/`.c`/`.cc`/`.cpp`/`.h`/`.hpp` 等，可通过 `--config` 覆盖），彻底排除 `.md`/`.json`/`.yaml` 文档噪音与测试目录/后缀。
    - **单批多 `-e` 检索 + 模块导入层收窄**：按每批 40–50 个符号调单次 `git grep -n -F -w -I -e s1 -e s2 ... <head> -- <源码白名单>`（`--allow-dirty` 时省 `<head>` 并加 `--untracked`；配单次超时护栏防巨仓卡死，彻底砍掉 `rg` 双引擎解析代码）。同步用变更文件模块名/stem 搜外部源码的 `import`/`from`/`require`（Go 同目录包内文件视隐式导入），捕获 `export default`/别名导入，并将高频 CRUD 泛用名（命中 `> 20` 文件或位于高频词表 `get/set/run/init/main/create/update/delete/check/validate/handle/render/save/parse` 等）按「导入变更模块 OR 引用外层类名」收窄后再计入 `blast_radius_callers`（输出 `unscoped_matches_filtered=N`；收窄为空标 `generic_symbol_needs_manual_trace`）。
- **退出码（清晰无歧义）与离线单测注入**：
  - `0`：机械质检绿且备料包成功产出（含阶段 2 富化触发 `fail_closed` 时，仍返 `exit 0` 并在结果中显式设 `recommended_tier="heavy"` 与 `fail_closed_reason`）；
  - `1`：阶段 1 零误报硬质检拦截（脏区、断链/断锚点、未白名单大二进制、空 diff、Spec 决定表/ID 硬错、测试证据过期或显式失败）；
  - `2`：CLI 参数错、`--config` JSON 语法/未知键错、R2 缺 `--findings-file`/`--prev-head`；
  - `4`：核心 `git` 命令（`rev-parse`/`merge-base`/`diff`）失败或文件 IO 异常。
  - 离线单测注入：`REVIEW_PREP_GIT_BIN`、`REVIEW_PREP_GREP_TIMEOUT`。

---

## 五、`scripts/wave-ready.py` 并发槽位增量冻结契约（`SR-9` 唯一正文）

- **定位与约束**：保持现有零依赖无状态设计、`cost=1` 压平式 GraphQL 与 `link` 原子子命令 100% 向后兼容；代码总行数控在 **`≤ 380` 行**（当前 `313` 行，本次净增约 `35–50` 行）。
- **新增参数（仅默认队列查询模式，不影响 `link` 子命令）**：
  - `--max-in-flight <非负整数>`：以字符串接参后经 `re.fullmatch(r"\d+", raw)` + `_need(..., EXIT_ARG)` 统一校验（保证 `--json` 下负数与非整数均返 `exit 2` 且 stdout 输出标准 `{"ok": false, "exit_code": 2, "error": ...}`）；默认 `0`（不设上限，100% 向后兼容既有调用与单测）；
  - `--scope {repo,parent}`（默认 `repo`）：定义在飞 WIP 统计口径（`repo` 统计同仓全部未合活跃子单、`parent` 仅统计当前父单）。
- **同仓 WIP 统计、关键路径调度与防假抽干契约**：
  - **零额外 API 成本对齐同仓口径**：复用源码第 197–198 行已查回内存的全仓 `wt_issues` 与 `open_prs`，计算 `repo_in_flight_ids = (wt_issues | set(open_prs)) - (done_k | cancelled_k | parked_k)`（在 `scope == "repo"` 时 `in_flight_count = len(repo_in_flight_ids)`，`other_repo_in_flight = sorted(repo_in_flight_ids - {t["id"] for t in running})`；`scope == "parent"` 时 `in_flight_count = len(running)`）；每条 `running` 项增 `has_worktree` 与 `has_open_pr` 布尔字段，便于主控区分「活跃工蜂施工」与「待审/待合 PR 挂起」及识别僵尸 worktree 卡槽；
  - **关键路径优先（仅 `max_in_flight > 0` 生效）**：利用 `_check_cycles` 已验证无环的当前父单依赖图，经 6 行记忆化 DFS 算出每张就绪单传递解锁下游子单数 `unblocks_count`；截取前按 `(-unblocks_count, id)` 排序，优先放行阻塞下游最多的关键路径单，溢出项移入 `queued_by_limit`（`max_in_flight == 0` 保持原 `id` 升序确保既有单测 100% 兼容）；
  - **`queue_drained` 防漏判**：`not ready_to_spawn and not running and not queued_by_limit`（当同仓他单占满槽位导致 `ready_to_spawn=[]`、`running=[]` 但 `queued_by_limit` 非空时绝不误判队列已抽干）；
  - JSON 新增字段：`max_in_flight`（`int | None`）、`scope`（`"repo" | "parent"`）、`in_flight_count`（`int`）、`parent_running_count`（`int`）、`other_repo_in_flight`（`list[int]`）、`available_slots`（`int | None`）、`queued_by_limit`（`list[dict]`）；纯文本模式仅在 `max_in_flight > 0` 时追加输出 `QUEUED_BY_LIMIT:` 与 `CONCURRENCY: scope=<S> in_flight=<X>/<M> (parent=<P>, other=<O>) available_slots=<A>`。

---

## 六、可推翻的具体例子

1. **例 1（复演 `taoxi-oa #141`：三点 diff 精准抓越权 + R2 `--prev-head` 51 行 2 分钟闭环 + 0 次 `sleep`，`SR-3`/`SR-6`/`SR-8`）**：
   - R1 派审前主控跑 `python3 <spec-flow>/scripts/review-prep.py --kind code --round 1 --base e9d5c80 --head b712846 --spec-file docs/specs/crm.md --evidence-file /tmp/pytest.log --out /tmp/prep-r1.md`。脚本计算 `mb = git merge-base e9d5c80 b712846`，读 `git show b712846:backend/core/crm_policy.py`（不读当前磁盘）用 Python `ast` 提取 `writable`，以单批 `git grep -n -F -w -I -e writable b712846` 扫源码白名单列出全仓外部非测试业务调用点（含未迁移模块 `object_storage_api.py`、`customer_plans.py`、`crm_api.py` 的 ±5 行代码，包入 `<<<UNTRUSTED_REPO_DATA>>>` 动态围栏），命中词段 `policy` 与外部调用面输出 `RECOMMENDED_TIER=heavy`。重审 B 路首轮读完 `/tmp/prep-r1.md` 立刻坐实未迁移模块写权放宽 P0 阻断，~10–15 轮收工。
   - 工蜂修完 `51` 行补丁（拆分 `legacy_writable`）并重跑定向单测后提交 `c8219a0`，主控跑 `review-prep.py --kind code --round 2 --base e9d5c80 --prev-head b712846 --head c8219a0 --findings-file /tmp/r1-blocking.md --evidence-file /tmp/pytest-r2.log`：脚本核实 `b712846` 是 `c8219a0` 祖先、测试日志 `mtime` 晚于被改业务文件且无末段 `FAILED`，硬锁只打「1 条未闭阻断 + 51 行增量 diff」，总包 `< 18 KB`；R2 轻审分身 `≤ 5` 轮闭环；主控等原生回调、`0` 次 `Bash(sleep)`。
   - **可推翻点**：若回放历史 `b712846` 读了磁盘代码、`writable()` 未抓出外部未迁移调用点、文档 `.md` 被误算进业务调用方、`middleware.py` 被 `ddl` 误判高危，或工蜂 rebase 后 `prev_head` 非祖先仍静默放行 `light`，即推翻本实现。
2. **例 2（核心大 Spec 简报式寻优 + D2 守底线 vs 小体量入口问询 + 5 行卡 vs 明示小改直改，`SR-1`/`SR-2`/`SR-4`）**：
   - 核心高并发统计 Spec（新增 `45 KB` 中文文档）：入口问询选「开 Spec」→ D1 锁前提 → 初稿 → 主控跑 `review-prep.py --kind spec` 产出 `~10 KB` 结构化简报（不拦腰截断 45 KB 文档，列齐章节行号目录与文中源码锚点片段）→ **方案寻优（1–2 分身）**吃简报 + 一次 `Read` 发现初稿逐条查库 `O(N)` 可改批量预聚合快 50–100 倍并砍冗余缓存 → Arbiter 三出口收敛定稿 → **D2 审核**：`review-prep.py` 0 Token 验绿决定表/ID/链接，常规已寻优 Spec 默认推荐 1 人轻审（涉权限/资金核心升 2 人重审）。
   - 小体量收据简繁转换需求（未明示形态，跨 4 文件 ~150 行）：入口问询 4 红线全绿 → 用户选「直接开工」→ 写码前对话发 5 行变更卡供否决 → 独立 worktree 实现与自测 → 5 行卡原样贴进 PR → `review-prep.py` 推荐 `light` → 1 人轻审闭环合入（全程 0 Spec、1 审、零免拆举证）。若用户当轮已明示「直接改 `config.py` 超时值为 10 并在当前区跑单测」（对应 `Eval 01`），当轮附简明改动面说明直接改码验证，不弹计划卡也不先停等否决口。
   - **可推翻点**：若新增 `45 KB` Spec 被 `36 KB` 拦腰截断、未明示形态的新需求跳过问询直接写码、明示 1 行小改被冗余确认卡阻断（打挂 `Eval 01`），或维持 `N=1` 因缺免拆举证被 D2 阻断，即推翻本实现。
3. **例 3（同仓 5 子单并发槽位 + 关键路径优先 + PR 审单组原子占额，`SR-3`/`SR-5`/`SR-9`）**：
   - 同仓另一父单已有 `1` 张活跃 worktree，当前父单 `#300` 有 `2` 张 `RUNNING`（共 `3` 张同仓在飞 WIP）、`3` 张 `READY`（`#301` 叶子单、`#302` 叶子单、`#305` 阻塞 Wave 2 全部 3 张下游单）。跑 `scripts/wave-ready.py --parent 300 --max-in-flight 4 --json` → 脚本算得 `in_flight_count=3`（`parent=2, other=[#288]`）、`available_slots=1`，按 `(-unblocks_count, id)` 优先放行关键路径 `#305` 进 `ready_to_spawn`，把 `#301/#302` 移入 `queued_by_limit`，`queue_drained=false`。
   - 审核并发上限为 `2` 个 PR 审单组：PR `#101`（轻审 1 路）与 `#102`（重审 A+B 2 路）占满 `2/2` 槽；`#101` 审完释放 1 槽后，`#103` 若为重审，**A+B 原子同占该槽并行派出**。后续用户若调阈值，传 `--caller-threshold 8` 或改 `--config` 即刻生效。
   - **可推翻点**：若同仓他单 `#288` 未计入导致超发、按 ID 放出 `#301` 饿死 `#305`、`ready_to_spawn=[]` 且 `queued_by_limit` 非空时误报 `queue_drained=true`、或 `--max-in-flight abc --json` 未打印合法 JSON `exit_code=2`，即推翻本实现。

---

## 七、切分表与验收标准（派生视图 · `N=2` 串行 + 1 跟踪父单）

> **D2 体量复核、四项阻断与全串行举证（依据 `SR-7` 及现行 [split-planning.md](../../../references/25-standards/split-planning.md) §一–§三）**：
> ① **单归属唯一**：下表全部写入路径每项唯一归属 `S1` 或 `S2`，零重叠；② **写入面互斥**：Wave 1 `S1` 独占工具与工具单测路径，Wave 2 `S2` 独占规则/ADR/元数据/README/Eval/案例/manifest 路径；③ **单内自足验收闭环**：每单凭本单路径与已合前置即可独立证真直合，且 `S2` 由 `Orchestrator` 直接主导（严禁把 `spec-governance`/`hive-delivery`/`manifest.json` 派给受隔离的 `Execution Worker`）；④ **Wave 0 供给完备**：无多单共享底座，无需 Wave 0。
> **全串行举证（为什么不把 `S1` 与 `S2` 并行，备选方案与用户已拍板理由，依据 `SR-7`）**：备选切法是按冻结 CLI 契约（`SR-8`/`SR-9`）将 `S1`（脚本）与 `S2`（规则）放进同波并行，可节省 1 轮等待时间；但代价是**在 `review-prep.py` 尚未通过真实历史高危 PR 现场验包前就先合入规则切换**，一旦静态调用链提取精度或包体裁剪需调优，规则与 Eval 将双双返工且可能短期伤及线上审核质量。用户在 2026-12-25 选项卡明确拍板采用 `S1 → S2` 串行防翻车顺序（以 `S1` 真实 PR 验包为 `S2` 开工硬闸）。共享 spec 延迟归档由跟踪父单收口 PR 完成。

| 子单 | 波次 / 执行角色 | 前置（原生 `blockedBy`） | 独占写入路径（真实路径） | 对应依据 | 单内自足验收标准（`AC-1`–`AC-2`） |
|---|---|---|---|---|---|
| **`S1`**（新增 `review-prep.py` + 扩展 `wave-ready.py` 并发槽位 + 单测 + 真 PR 验包） | Wave 1 · `Execution Worker` | 无 | `scripts/review-prep.py`、`scripts/review_prep_*.py`（按需内部子模块）、`scripts/test-review-prep.py`、`scripts/wave-ready.py`、`scripts/test-wave-ready.py` | `SR-3`、`SR-5`、`SR-7`、`SR-8`、`SR-9` | **`AC-1`**：① `review-prep.py` 零外部依赖（兼容 Python 3.10+），离线单测 `python3 scripts/test-review-prep.py` 全绿（覆盖配置优先级 CLI > `--config` > `AGENTS.md` 9 行块外 `- 高危路径：` > 默认、手写 `**` glob、高危路径 union 追加禁静默清空、三点 `merge-base` diff 与空 diff 拦截、`--prev-head` 祖先校验与 rebase 触发 Fail-Closed、单批 `git grep <head>` 1 跳提取 + 模块导入层收窄 + 源码后缀白名单排 `.md`/`.json` + `<mb>` 删除符号 + 非 Python 全文回溯、词段路径匹配不误杀 `middleware`/`author`/`block`、Spec 简报 vs Code 四级弹性预算 + 动态反引号不可信数据块、零误报硬质检 vs `SPEC_LINT_WARNINGS`、测试 `mtime` 先测后提与失败扫描 + 未传标红）；② `wave-ready.py` `≤ 380` 行，`python3 scripts/test-wave-ready.py` 全绿（覆盖同仓/父单 `--scope`、关键路径 `unblocks_count`、`has_worktree`/`has_open_pr`、`queued_by_limit`、`queue_drained` 防漏判、`--json` 坏参数结构化 `exit 2` 与未传参向后兼容）；③ **真实历史 PR 验包硬验收**：对本仓真实历史 PR commit 及用户指定的 `taoxi-oa #141` 历史 commit（纯只读运行）产出备料包并经用户亲眼验收通过（验证跨模块调用方抓准、包体合理不截断、定档准确） |
| **`S2`**（全仓规则减法替换、入口 5 行卡、门禁元数据、双语 README、7 条 Eval、案例、3 份旧 ADR 互链与组件 3 清单） | Wave 2 · **`Orchestrator` 直接主导**（禁派受隔离工蜂写元治理与 `manifest.json`；禁改未归档的本活跃 spec） | `S1` | `references/10-stages.md`、`references/20-decisions.md`、`references/25-standards/{review-contract,hive-critique,split-planning,spec-governance,parent-issue,hive-delivery}.md`、`references/30-playbooks/{direct,new-spec}.md`、`references/50-adapters/README.md`、`references/README.md`、`references/40-cases/2026-12-25-review-prep-and-anti-polling-postmortem.md`、`references/40-cases/INDEX.md`、`scripts/specflow_meta.py`、`scripts/test-check-docs.py`、`README.md`、`README.zh-CN.md`、`evals/README.md`、`evals/scenarios/{15,22,27,29,33,36,37}-*.json`、`scripts/test-run-eval.py`、`docs/decisions/{README.md,2026-12-18-hive-mind-and-role-context-isolation.md,2026-12-21-stateless-hive-delivery.md,2026-12-22-hive-v3-jit-and-native-graph.md,2026-12-25-unified-review-engine-and-slim-delivery.md}`、`docs/changes/2026-12-25-unified-review-engine-and-slim-delivery/manifest.json` | `SR-1`–`SR-7` | **`AC-2`**：① `references/00-constitution.md` 零改动；② `bash scripts/check-docs.sh` 全绿，必读核严格 `< 14,000` 字（守 `HM-1`），全部非 L0 规则 `< 90%` 预算（`review-contract.md < 4,400`、`split-planning.md < 4,200`、`Worker Brief` 围栏 `≤ 500` 字）且单行可见 `≤ 220` 字，双语 README `12/12` 节标记一一对应；③ `python3 scripts/test-check-docs.py`（含 `# 4/# 5/# 5b/# 5i/# 5j`）、`python3 scripts/run-eval.py --validate`（37 场景全锚点绿）、`python3 scripts/test-run-eval.py`（含 `Eval 36/37` 长度偏置防护）、`python3 scripts/test-check-change.py`、`python3 scripts/test-adopt.py`、`python3 scripts/test-review-prep.py`、`python3 scripts/test-wave-ready.py` 全绿；④ 3 份旧 ADR 原正文零改写、顶部部分取代互链齐备、`ADR-20261225` 切 `生效中`；⑤ **两段组件 3 门禁 + 独立 `git grep`**：`D4 ①a` 送审前统筹者交 `--draft` manifest 跑绿（`allow[]` 仅配实测非零命中）并跑独立 `git grep` 确认 `evals/scenarios/` 与 `scripts/` 零未授权退役词残留；`D4 ②` 合前统筹者单交 `manifest-only` 尾提交跑正式 `check-change.py` 绿 |

---

## 八、方案期寻优 / 蜂群盲审打靶追踪表

- **切面覆盖与排除声明**：零历史上下文并发只读 `Critic` 方案寻优与防腐盲审（`2` 名分身，互不可见，零起草聊天历史，未进正式审） · **覆盖切面**：① 架构与边界/更好解法、② 性能/算法精度与预算上限（`Critic 1`）、③ 并发/状态/权限安全边界、④ 规则防腐与全仓结构/预算/锚点/Eval/门禁一致性（`Critic 2`） · **排除切面**：无（4 轴全覆盖） · **三出口计数**：`本期改 14` / `砍/简 4` / `暂不做 0` · **未进正式审**。

| 编号 | 视角 | 问题本质（原始发现摘要） | 依据 | 三出口处置 | 落点 / 收敛结果 |
|---|---|---|---|---|---|
| `C1-1` | 工具架构 | 两点 diff `base..head` 在并发合入下倒算他人提交；历史 `--head` 读磁盘错位；R2 缺 `--prev-head` 与 rebase 保护 | `spec:130,131,148,193-194,215`、`consult-arbiter.py:172` | `本期改` | `SR-8`：R1 改三点 `merge-base` diff；R2/R3 增 `--prev-head` 校验 `--is-ancestor`（rebase 触发 Fail-Closed）；默认读 `git show <head>/<mb>` 树快照，空 diff `exit 1` |
| `C1-2` | 性能/精度 | 本机无 `rg` 且 `rg` 不能搜历史树、逐符号拉进程慢；非 Python 缺深处回溯/删除符号/常量/导入层；高频 CRUD 名与 `.md` 误击穿阈值 | `spec:152,156,163-165`、本机实测无 `rg` 与 `git grep` 命中 `.md` | `本期改` | `SR-8`：反转引擎为单批多 `-e` `git grep <head>`（快 10x 兼支持历史树）；补 `<mb>` 删除符号、非 Python 全文回溯 40 行、Python 常量、源码后缀白名单与模块导入层高频收窄 |
| `C1-3` | 预算/裁剪 | UTF-8 36KB 会拦腰截断中文 Spec（本仓 7/8 > 36KB）；顺序分配会让 Core Diff 饿死调用链；测试折叠漏删/跳过测试 | `spec:135,145-146,158-165`、本仓 8 份真实 Spec 字节实测 | `本期改` | `SR-8`：新增 `A` 超大 Spec 改输出结构化简报不截断半截 diff；Code 改 4 级两遍弹性注水预算（Tier 0 永不截断、Tier 2 保底 25%–30%）+ 高危文件置顶；强制保留被删与 `skip` 测试行 |
| `C1-4` | 接口/配置 | `AGENTS.md` 新行撞死冻结不改的 `adopt.py` 9 行校验；缺语法/schema/Python 3.12 `**` glob；`--risk-path` 追加/覆盖自相矛盾 | `spec:35,127,135,150`、`adopt.py:445-475,1178-1215`、Python 3.12 实测 | `砍/简` | 砍 `AGENTS.md` `- 审核阈值：`（数值归 CLI/`--config`）；`- 高危路径：` 置于 9 行块外独立普通节零撞 `adopt.py`；冻结白名单 schema、`--risk-path` 只 union 追加与手写 `**` glob 匹配器 |
| `C1-5` | 风险/状态 | `high_risk_path` 子串误杀（`middleware` 中 `ddl`、`author` 中 `auth`）；`high_risk_semantic` 范围过宽；退出码与 Fail-Closed 冲突；R2 固定 `light` 压死回归/异常 | `spec:149-156,167`、`ADR:54` | `本期改` | `SR-3`/`SR-8`：改路径词段边界匹配禁裸子串；语义仅扫业务 `+`/`-` 非注释行与依赖节；切清 `exit 2`/`4` 与阶段 2 富化 `exit 0 + fail_closed`；R2 永不被覆盖 `fail_closed` 并响应 `--regression`/越线 |
| `C1-6` | 质检自证 | `§一` 情态词正则自伤本 Spec `L28`；通用 ID 误报 `AC-1`/`L0-1` 且不展开区间；`mtime >= commit_ts` 击穿先测后提交；大二进制缺白名单；漏 `#锚点` | `spec:28,133,138,142,144,216`、`check_docs.py:48-84`、本仓实测 | `本期改` | `SR-8`：弱耦合 Spec 检查降级为 `SPEC_LINT_WARNINGS`；按决定表前缀查孤儿/悬空并展开区间；补 `#锚点` 与 `--allow-large-file`；`mtime` 改比变更业务文件时间并扫末段失败标记 |
| `C1-7` | 架构/维护 | `review-prep.py ≤ 700` 行硬上限与 7 大子系统倒挂且被列为重开 ADR 条件 | `spec:125`、`ADR:96`、仓内脚本实测行数（568–776 行） | `砍/简` | 砍掉脆弱的 700 行硬枷锁与重开 ADR 绑定及 `rg` 双引擎代码；保持唯一 CLI 入口、软目标 `≤ 800` 行并允许按需拆内部只读子模块 |
| `C1-8` | 并发调度 | `wave-ready.py` 仅算当前父单与 `SR-5` 同仓割裂；待审 PR 混叠不透明；按 ID 截取会饿死关键路径 | `ADR:68`、`spec:52,180-185`、`wave-ready.py:194-199,224-239` | `本期改` | `SR-5`/`SR-9`：零额外 API 成本复用全仓 `wt_issues | open_prs` 默认 `--scope repo`；每项增 `has_worktree`/`has_open_pr`；加 6 行 DFS `unblocks_count` 按 `(-unblocks_count, id)` 放行关键路径 |
| `C2-1` | 防腐/一致 | `AGENTS.md` 新行撞死 `adopt.py` 且 Spec/ADR 口径不一（有无 `- 审核阈值：`） | `spec:35,50,127`、`ADR:53`、`adopt.py:445-451,1100-1101` | `砍/简` | 同 `C1-4`：砍 `AGENTS.md` `- 审核阈值：`，统一口径为 9 行块外独立普通节 `- 高危路径：`，并在 `50-adapters/README.md` 补 1 句说明 |
| `C2-2` | ADR 链 | 误引 `HM-2` 历史原文（4 轴是后续补丁）；漏列 `ADR-20261221-stateless-hive-delivery` `SH-2.3` 与 `JN-4.1` 变更；必读核目标背离 `HM-1` `< 14,000` | `ADR:10-15`、`2026-12-18:31,40`、`2026-12-21-stateless:59`、`2026-12-22:78,81` | `本期改` | `ADR-20261225`/`SR-7`：精准改写 `HM-2` 与 `JN-4` 取代条款，新增第 3 份旧 ADR `2026-12-21-stateless-hive-delivery` 顶部互链，将必读核红线严格拉回 `< 14,000` 字 |
| `C2-3` | Eval 覆盖 | `S2` 漏列 `Eval 15/22/33/37`；`SR-1` 存在误伤 `Eval 01` 停等风险；`SR-7 L70` 误提删全串行举证恐伤 `Eval 20`；漏交代 `Eval 27/36` 单测耦合 | `evals/{01,15,20,22,27,33,36,37}`、`test-run-eval.py:1715,2086,2268,2425` | `本期改` | `SR-1`/`SR-7`/`S2`：`S2` 扩齐全部 7 条 Eval；`SR-1` 明确用户当轮已明示清晰小改直改不先停等否决口（保 `Eval 01`）；保留 `N≥2` 全串行举证（保 `Eval 20`）；注 `Eval 36/37` 长度偏置护栏 |
| `C2-4` | 预算/锚点 | `Worker Brief` 已 `500/500` 字零余量；漏列 16+ 处跨仓 `#锚点` 保活；漏列 `test-check-docs.py` `5i`/`5j` 及 `OWNER_CHECKS` 补丁词 `"Fail-Closed"` | `split-planning:49-55`、`test-check-docs:456-514`、`review-contract` 字数实测 | `本期改` | `SR-7`：写明 10 份被改规则既有 H2 及 Eval 引用 H3 逐字保活；`Worker Brief` 等量压缩守死 `≤ 500` 字；`test-check-docs.py` 补全 `# 5i`/`# 5j`；从 `OWNER_CHECKS` 移除过细补丁词 `"Fail-Closed"` |
| `C2-5` | Dogfooding | 本 Spec `§一 L28` 含「默认」违背 `§2.3`；`L7` 双写 ADR 生效态；`§2.1` 漏标 `§三`、`§七` 头部漏回指；`§四` 写死 4 列误杀组件 2 5 列表 | `spec:7,28,54-56,100,141,209-211`、`spec-governance:19,40,45` | `本期改` | 全量原位修正本 Spec `L7`/`§一`/`§2.1`/`§2.3`/`§七` 头部，并将 `§四` 决定表改为「至少 4 个必选列（组件 2 另含 `覆盖` 列）」 |
| `C2-6` | 组件 3 清单 | `scan 1` 漏扫退役词；为 0 命中的 `2026-12-18` 配 `allow[]` 会报红；`.json`/`.py` 盲区；漏列 `parent-issue.md`、`references/README.md` 术语及双语 README 脚本数/行数 | `spec:83,91-92,216`、`check-change:34,171,607`、`parent-issue:8`、`README:11,76` | `本期改` | `SR-7`/`S2`：扩齐退役词正则、`allow[]` 仅配实测非零命中、`S2` 禁改本活跃 Spec；`AC-2` 补独立 `git grep` 清查 `.json`/`.py`；补入 `parent-issue.md` 并对齐 `references/README.md` 与双语 README |
| `C2-7` | 逻辑冲突 | R2 固定 `light` 与「上轮回归升 `heavy`」及 `fail_closed` 冲突；缺 `--prev-head` 且例 1 漏 `--base` | `ADR:53`、`spec:130-131,150,157,192` | `本期改` | 归并入 `C1-1`/`C1-5`：增 `--prev-head`，明确 `fail_closed`/`--regression`/越线优先覆盖 R2 `light`，修正例 1 命令 |
| `C2-8` | 安全边界 | 高危路径可被覆盖清空；`>1MB` 二进制缺白名单；测试 `mtime` 误读与未传漏标；备料包缺不可信数据隔离与动态围栏 | `spec:135,138,145,151,158-167,192`、`ADR-20261222:62` | `本期改` | `SR-3`/`SR-8`：高危路径默认 union 追加禁静默清空；增 `--allow-large-file`；未传测试日志头标 `TEST_EVIDENCE: NOT_PROVIDED`；全仓数据包裹不可信只读块并动态加长围栏 |
| `C2-9` | CLI 契约 | `wave-ready.py` `--max-in-flight` 用 `type=int` 在 `--json` 下不输出 JSON 错误体 | `spec:178`、`wave-ready.py:284-301`、`test-wave-ready.py:438-439` | `本期改` | `SR-9`：用字符串接参 + 正则 + `_need(..., EXIT_ARG)` 统一校验，保证 `--json` 稳定输出结构化 `exit_code: 2` |
| `C2-10` | 反熵增减法 | `review-prep.py` 跨语言测试 `assert` 语义折叠冗余脆；`SR-1` 三处写入必读核恐破 `< 14,000` 字 | `spec:75-76,125-170`、`10-stages`、`direct.md` | `砍/简` | 砍掉测试 `assert`/`expect` 跨语言折叠器（改按配额截断 + 强制留被删/`skip` 行）；`SR-1` 唯一正文下沉 `direct.md`，`10-stages.md` 仅 1 句替换，`20-decisions.md` 净减法锁死必读核 `< 14,000` 字 |
