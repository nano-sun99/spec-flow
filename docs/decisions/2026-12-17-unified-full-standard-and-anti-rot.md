# ADR-20261217 · 全量内置规范、交付拓扑驱动、脚本元数据收束与防腐机械化

- **ID**：`ADR-20261217-unified-full-standard-and-anti-rot`
- **状态**：生效中（部分由 ADR-20261218 取代）
- **日期**：2026-12-17
- **关联规格**：[2026-12-17-unified-full-standard-and-anti-rot.md](../specs/archive/2026-12-17-unified-full-standard-and-anti-rot.md)
- **决策人**：用户（2026-12-17 两轮选项卡片裁决 `UF-1`–`UF-9` 与 D1 范围/结构确认）
- **适用范围**：`spec-flow` 全仓规则树、中央脚本与确定性单测、Eval 行为套件、仓库活跃文档目录及按只指向式契约接入的下游项目
- **取代关系**：部分取代 [ADR-20261202](2026-12-02-ui-handoff-and-spec-archive.md) 中「不代表本仓采用 `adr` 选修」「若采用 / 未采用」选修条件与「本仓存量旧 spec 维持原地不动」边界条款（`UH-1` / `UH-2` / `UH-3` 核心原则持续有效；`2026-12-02` 顶部部分取代互链与第 10/48 行迁移路径随实施单 `W1-1` 伴同新目录与组件 3 manifest 同提交生效，不动 `UH-1`–`UH-3` 历史原正文）；后续已由 [ADR-20261218](2026-12-18-hive-mind-and-role-context-isolation.md) 部分取代「`25-standards/` 10 份构成（取代原 9 份）」「三角色/两阶段上下文隔离」「`specflow_meta.py` 补丁词 `OWNER_CHECKS`」条款（`UF-1`–`UF-4` 其余核心原则持续有效，保留历史原正文）。

---

## 背景

`spec-flow` 早期为降低小项目接入负担，将 `adr`、`doc-lifecycle`、`issue-status`、`issue-type`、`release` 设为「默认关闭的 5 个选修模块」，并在近一月密集迭代中陆续新增多单并行、父单治理、UI 交接、Wave 0 供给与阅读门禁。当前系统暴露出四类结构性失衡：

1. **选修制名实分裂**：`doc-lifecycle` 的核心条款已进入 L1 必读核；`issue-status` / `issue-type` 已嵌入 L1 四节点同步与 L2 标签确认；`adr` 本身仅在跨任务长期决定时按客观条件触发，标成默认关闭反而迫使规则全文遍布 `（若采用）` 条件分支；`release` 将永不该关闭的「发布安全不变式」与因项目而异的「交付拓扑」捆绑开关，导致未启用选修的接入项目本身处于不规范状态。
2. **必读核预算告急与中层语义混装**：实测必读核已达 `16,458 / 16,500` 字（`99.7%` 红线预警），大量字数被选修条件句和仅发布期才用的术语消耗；同时 `references/30-playbooks/` 混装了规范性唯一正文与「示例非必须」操作路线图，`25-spec-governance.md` 与 `26-review-contract.md` 另挂顶层，且 `release.md` 与 `incident.md` 割裂。
3. **接入体验繁琐与脚本元数据多点漂移**：下游接入需贴 6 段样板与 16 条手工 `gh label` 命令；仓内 `TRANSITION_STUBS`、规则树发现与预算在 `check-docs.sh`、`run-eval.py`、`check-change.py`、`test-run-eval.py` 四处重复维护，`test-run-eval.py` 膨胀至 2,110 行单体文件，早期 Eval `07`/`13`/`14`/`19` 依赖数百字符脆弱正则，且已有 13 条新增 Eval 欠缺真模型基线覆盖。
4. **历史文档滞留与本仓未跑满规范**：活跃 `docs/specs/` 堆积 41 份历史 spec 与 `docs/specs/assets/`，`docs/rebuild/` 与 `docs/verification/` 未归档，`docs/decisions/` 缺索引页且 2026-11-05 已废提案未标废；本地保留 11 个非主 worktree（含 9 个已合并僵尸 worktree）与 16 条已合并远端分支，本仓 `AGENTS.md` 与 GitHub 标签亦未按全量标准落地。

---

## 决定正文

> 以下 `UF-1`、`UF-2`、`UF-3`、`UF-4` 为本 ADR 承载的 4 条跨任务长期架构决定**唯一正文**；关联规格只建索引并回指本节，不复述本节生效状态、范围与重开条件。

### `UF-1` 废除 5 选修开关、全量内置规范与 4 档交付拓扑及目录语义重组

1. **废除选修开关，全量内置生效**：彻底取消 `adr`、`doc-lifecycle`、`issue-status`、`issue-type`、`release` 5 个默认关闭的选修开关；清除全仓规则、Playbook 与交互模板中的「选修」「默认关闭」「若采用」「仅已采用」条件分支；保留 L0 铁律（`references/00-constitution.md`）8 条铁律条文与语义零改动，仅允许因目录迁入 `25-standards/` 对第 41 行相对路径指针做一般同步（不写铁律变更记录）。
2. **安全底线与客观触发分离**：
   - 发布安全 5 条不变式（只从不可变 tag 构建、生产分支树与 tag 一致、tag 不可变、工作区与历史安全、保护分支边界）升格为永久有效规范，永不因项目无发布流而关闭；
   - ADR、文档竣工回写、类型/状态标签与规格治理改为**按客观事实内置触发**：小改与纯内部重构零额外文书税，仅在命中跨任务长期影响、改变对外可见契约或开 spec 时激活对应产物。
3. **单一事实字段 `交付拓扑（delivery）` 4 档驱动**：由项目档案中的 `delivery` 字段（`none` / `mainline` / `three-tier` / `staging`）唯一推导分支起点与 PR 目标、激活的阶段标签子集、是否激活 D5（合 staging）与 D6/D7（发布/回滚）及发布段；未声明时按仓库分支事实推断并向用户确认，不可由 agent 静默猜定。
4. **`references/` 四层纯化重组**：
   - 保持顶层 `SKILL.md` 与 L0–L2 路径不变（`00-constitution.md`、`10-stages.md`、`15-records.md`、`20-decisions.md`），将纯发布期术语与发布三判据由 L1 下沉至 `references/25-standards/release.md` 并压缩核心层跨文件括号冗余，将必读核总字数压降至 `< 14,850` 字（真正退出 `16,500 × 90%` 预算预警线）；
   - 新建 `references/25-standards/` 目录统一承接 9 份按需领域硬规范唯一正文：`spec-governance.md`、`review-contract.md`、`adr.md`、`labels.md`、`release.md`（合并原 `release.md` 与 `incident.md`，删除 `incident.md`）、`split-planning.md`、`parent-issue.md`、`ui-handoff.md`、`change-protocol.md`；
   - `references/30-playbooks/` 纯化为 4 份纯操作路线图（`new-spec.md`、`direct.md`、`issue.md`、`worktree.md`），全部标「示例非必须」，彻底消除硬规范与参考走法的目录混装；
   - `references/40-cases/` 保持 L4 历史案例叙事与提议零改写，仅对因目录迁入 `25-standards/` 受影响的相对链接与 `#锚点` 指针做一般同步；`references/50-adapters/README.md` 瘦身为只指向式接入契约、单块 9 行项目档案与老 5 选修折叠迁移协议。
5. **退役兼容桩与过渡包袱**：不在中央仓保留任何旧选修子路径兼容桩，老项目 `AGENTS.md` 中的旧选修段落与旧路径通过显式接入升级一键折叠；物理删除 `references/v2/SKILL.md` 并清空全仓 `TRANSITION_STUBS` 白名单逻辑。

### `UF-2` 单块 9 行项目档案、中央便携工具与按拓扑精准建标

1. **单块 9 行项目档案（零额外配置文件）**：下游项目入口保持「仅写 `AGENTS.md` + `CLAUDE.md` 单行 `@AGENTS.md`」双工具单源模式，不向项目根目录引入 `.spec-flow.json` 等额外 dotfile；原先分散的 1 段指针 + 最多 5 段选修块合并为单块 9 行档案，只记录中央真身入口、`delivery` 拓扑、分支映射、现状文档落点、ADR 目录、测试与发布记录位置、文档检查命令，零规则正文复述、零脚本复制进下游仓。
2. **中央仓跨仓工具 `scripts/adopt.py`（配 `scripts/test-adopt.py`）**：遵循与 `scripts/check-change.py` 相同的「工具留中央、`--root <target>` 跨仓执行」资产边界，纯 Python 3 标准库实现，不向目标仓安装脚本、CI 或 Hook：
   - `--check` 模式：严格只读、零文件写入与零 Git 变更，完成仓外软链防误写校验、末行换行探测、旧副本与老 5 选修段落识别、Git 分支/tag 拓扑推断、`docs/decisions/` 检查及 `gh label list` 差异体检；
   - `--apply` 模式：在用户确认后幂等写入或折叠单块 9 行档案、按需初始化短索引 `docs/decisions/README.md`、按拓扑幂等创建缺失 GitHub 标签（同名已存在绝不覆盖颜色与描述）；
   - `--migrate-labels`（L0-1 隔离闸）：仅在用户显式批准后执行 `待验收 → 待验证` 改名及 `enhancement → feat`、`documentation → docs`、`type:fix → bug` 等旧类型标安全迁移，默认 `--apply` 绝不改名或删已有标签。
3. **按拓扑精准建标**：8 个类型标签（`feat`、`bug`、`docs`、`refactor`、`perf`、`test`、`chore`、`security`）全仓统一启用；`issue-status` 阶段与卡点标签按 `delivery` 精确建标——`none` 建 5 标（`未开始`、`进行中`、`待测试`、`等拍板`、`受阻`）、`mainline` 建 7 标（增 `待上线`、`待验证`）、`three-tier` 与 `staging` 建全 8 标（增 `测试完成`）；当项目升级拓扑时幂等补建新增阶段标。

### `UF-3` 脚本元数据单一事实源、场景路由矩阵与防腐机械化门禁

1. **脚本元数据单一事实源与测试解耦**：
   - 抽取 `scripts/specflow_meta.py` 作为全仓规则树发现、分层预算阈值、4 档交付拓扑真理表、标签集合与迁移映射、替换扫描默认路径的唯一共享模块；
   - `scripts/check-docs.sh` 瘦身为薄壳，转发执行 `scripts/check_docs.py`；`scripts/run-eval.py`、`scripts/check-change.py` 与 `scripts/adopt.py` 统一导入 `specflow_meta.py` 共享规则树发现与默认排除口径，严禁在多个脚本各自硬编码规则文件列表；
   - 将 2,110 行单体 `scripts/test-run-eval.py` 按领域拆分为 `scripts/test-run-eval.py`（Runner/Eval 评分）、`scripts/test-check-docs.py`（预算/owner/防腐预警）与 `scripts/test-adopt.py`（跨仓接入与安全迁标），继续保留 `scripts/test-check-change.py`。
2. **阅读防死锁与引用防耦合规则**：
   - `SKILL.md` 导航升级为「按任务场景的必读路由表」，将「直接干」「开 spec（D1–D3）」「续已有 issue」「接入手工/升级」各自必读 L0–L2 与 `25-standards/` 入口显式绑定；
   - 核心层（`SKILL.md` 及 L0–L2）引用 `references/25-standards/` 规范时只写「文件指针 + 总门禁名」，禁止复述下游子条目或括号例外，防止底层增补子项时被迫连环修改必读核（散弹耦合）。
3. **防腐机械化门禁（写入 `scripts/check_docs.py`）**：
   - **分层预算与 90% 预警**：守住必读核 `≤ 16,500` 字（L0 严控 `≤ 62 行 / 2,800 字`）、`25-standards/*.md ≤ 5,000` 字、`30-playbooks/*.md ≤ 3,000` 字、`50-adapters/README.md ≤ 3,500` 字、单行可见字数 `≤ 220`；任一指标达 `90%` 输出 `[黄] 预算预警`；
   - **Eval 基线欠账 `[黄]` 预警**：比对 `evals/scenarios/*.json` 总数与按文件名日期排序取最新一份 `evals/baselines/*.json` 的已覆盖场景数，当未覆盖差额 `≥ 5` 条时自动输出 `[黄]` 预警（不阻塞普通开发，督促按 `AGENTS.md` 第 5 条刷新真模型基线）；
   - **`docs/specs/` 滞留稿 `[黄]` 预警**：扫描 `docs/specs/` 顶层活跃 `.md` 文件（排除 `docs/specs/archive/`），超过 3 份或含无活跃 PR 说明的历史陈旧规格时输出 `[黄]` 预警；
   - **规则体量净增观测**：打印全仓现行规则文件数与总字数观测值（不设全仓硬上限，防止借总字数反推合并或截断）。

### `UF-4` 结构化 Eval 规范与活跃目录零滞留防腐标准

1. **行为 Eval 结构化断言优先**：高复杂度语用判断与新增长尾规则校验优先采用 `scripts/run-eval.py` 的声明式 `require_output_json`（严格键名、枚举与 `match_key` 校验），持续淘汰易引发正则回溯与脆弱漏判的长中文负向前瞻模式；本期先将最复杂的 4 条正则场景（`Eval 07`、`13`、`14`、`19`）迁为 `require_output_json`，新增 `Eval 28` 验证全量内置规范与小改防膨胀边界，并在收口期跑全套 28 条真模型刷新 `evals/baselines/`（将基线欠账归零）。
2. **活跃目录零滞留与 ADR 索引真身**：
   - `docs/specs/` 仅保留当前在途规格，已关单或历史完成规格全部物理归档至 `docs/specs/archive/`（连同随附页面/视觉附件迁入 `docs/specs/archive/assets/` 并更新活跃资产清单引用）；
   - 一次性历史重建审计与验证产物（`docs/rebuild/` 与 `docs/verification/`）统一归档至 `docs/archive/v2-rebuild/`；
   - `docs/decisions/README.md` 作为全仓 ADR 唯一索引真身，标注各 ADR 生效状态（对历史未实施且已被替代的 `2026-11-05` 提案仅在索引页标为「已废止 / 未实施」，不篡改历史文件原正文）。

---

## 备选方案与接受代价

| 主题 | 否决方案 | 否决理由 | 本方案接受的代价 |
|---|---|---|---|
| 选修转内置力度（`UF-1`） | 方案 A：原地删「选修」字样，保留 `25/26` 与 `30-playbooks/` 现有目录与 `release`/`incident` 分立 | 必读核仅剩 42 字余量（99.7%），继续原地修补必然顶破 16,500 字上限；规范性文件与示例路线图混装及 `incident` 孤立问题仍未根治 | 本次须走一次带 `rebuild.triggered=true` manifest 的目录重整与锚点同步，并清理已失去存在的 `references/v2/SKILL.md` |
| 下游项目档案载体（`UF-2`） | 方案 C：在下游仓根新增 `.spec-flow.json`，`AGENTS.md` 只留 3 行纯指针 | 多出一个项目级 dotfile，agent 每次接手须多读 1 个文件，对习惯 `AGENTS.md` 单入口的下游项目侵入性更高 | `adopt.py` 须解析和幂等替换 `AGENTS.md` 中的 `## 流程规矩：来自 spec-flow` 单块 Markdown 档案 |
| GitHub 阶段标签策略（`UF-2`） | 无论项目是否有发布流，统一建齐全部 16 个标签 | 在 `none` 拓扑仓建出 `待上线` / `待验证` 死标签会误导协作者与盘点统计 | `adopt.py` 需维护 4 档拓扑到阶段标子集的映射，并在拓扑升级时幂等补齐新增标签 |
| 接入自动化形态（`UF-2`） | 不新增脚本，仅更新 Markdown 指南由 agent 人工敲 `gh` 命令 | 跨仓检查软链、末行换行、旧 5 选修识别与 16 条标签防冲突逻辑复杂，纯手工核对极易漏项或误覆盖已有标签 | 在中央仓多维护零依赖 `scripts/adopt.py` 与 `scripts/test-adopt.py`（下游仓仍零脚本） |
| 历史选修子路径兼容（`UF-1`） | 中央保留旧 `30-playbooks/{adr,labels,release}.md` 过渡跳转桩 | 长期背负旧路径白名单与 `TRANSITION_STUBS` 维护债务，与本次去包袱目标相悖 | 曾直链旧选修子路径的下游老项目，需运行一次显式「更新本项目的 spec-flow 接入」折叠为单块档案 |

---

## 重开条件

命中以下任一客观事实时，重开对应决定并按 `adr.md` 新建 ADR 取代本记录（不静默改写本文件正文）：

1. 下游多语言或多工具实践证明，单块 9 行 Markdown 档案因人工自由编辑导致 `scripts/adopt.py` 幂等解析频繁误判，必须引入独立机读配置文件（重开 `UF-2` 单块档案载体）；
2. 新增领域硬规范使 `references/25-standards/` 自身再次出现跨层职责混杂或单文件频繁触发 5,000 字上限，需进一步拆分领域子层（重开 `UF-1` 目录分层）；
3. `check_docs.py` 的 Eval 基线欠账或 `docs/specs/` 滞留 `[黄]` 预警阈值（`≥ 5` / `> 3`）在正常并行发版期造成持续噪音误报，需调整阈值或引入结构化豁免字段（重开 `UF-3` 预警参数）；
4. 仓库明确需要脱离 GitHub Issue / Label 机制适配多托管平台（重开 `UF-2` 标签标准）。
