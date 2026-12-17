> 历史快照（2026-12-17）：现状见 `SKILL.md`、`references/`（`25-standards/` 9 份与 `30-playbooks/` 4 份）、`scripts/{specflow_meta,check_docs,adopt}.py`、`evals/baselines/2026-12-17-full-standard.{json,md}` 与 `docs/decisions/2026-12-17-unified-full-standard-and-anti-rot.md`（已随 #219 全 6 张子单关单物理归档；冻结正文原样保留）。

# 规格：废除选修制并全量内置规范、目录分层重组与机械化防腐加固

- **日期**：2026-12-17（R1、R2 修订：2026-12-17）
- **状态**：Approved（D2 终稿已确认，R1–R3 双路审核零发现，待 D3 合并）
- **目标分支**：`main`（基线 `97848ac97c6876c26e8f6bd0cc0b210bc6e197e9`）
- **形态**：**无页面**（纯 Markdown 规则、跨仓便携 Python 工具与校验脚本、Eval 与本仓历史文档清淤）；**单 spec 拆多单**（`N = 6` 张正交执行子单：`W0-1`、`W0-2`、`W1-1`、`W1-2`、`W2-1`、`W3-1`，D3 合并后一步建 1 张跟踪父单 + 6 张执行子单）；**观察式例外**：无
- **关联长期 ADR**：[ADR-20261217-unified-full-standard-and-anti-rot](../decisions/2026-12-17-unified-full-standard-and-anti-rot.md)（部分取代 [ADR-20261202](../decisions/2026-12-02-ui-handoff-and-spec-archive.md) 选修边界与存量不归档条款，`UH-1`–`UH-3` 核心原则持续有效，不改写旧 ADR 原正文）
- **治理组件判定**（按 `references/25-spec-governance.md`）：
  - **精简底座**：启用（决定索引表 + 局部决定正文 + 反熵增三问终稿 + 可推翻业务例子 + 验收标准）。
  - **组件 1（跨切面范围盘点表）**：**触发**（改动跨越规则树、脚本单测、Eval 套件、顶层文档与历史资产五类切面；`§五` 已完成全量展开与零差异数量对账，待 D2 确认后冻结）。
  - **组件 2（多文档 / ADR / 派生视图治理）**：**触发**（新增正式长期 ADR、拆出 `N = 6` 执行子单且含拓扑/标签/波次派生视图；`§二` 补齐完整 5 列覆盖图、引用闭环与 5 字段 owner 对账）。
  - **组件 3（替换式变更 manifest）**：本方案 PR 不适用（纯新增 spec 与 ADR，未改动 `main` 既有规则正文或脚本）；**后续实施 `W1-1` PR 触发组件 3**，须按 `change-protocol` 交付 `docs/changes/2026-12-17-unified-full-standard/manifest.json`（`schema: 2`，`rebuild.triggered: true`），开发/审核期跑 `--draft`、合并前提交 `manifest-only` 钉扎提交跑正式校验绿。

---

## 一、背景、目标与非目标

> 本节仅作背景与目标说明，不含规范性条款，不作为规则权威来源。

### 背景

1. **原「五选修」制度名实分裂**：`spec-flow` 在 [50-adapters/README.md](../../references/50-adapters/README.md) 设有 `adr`、`doc-lifecycle`、`issue-status`、`issue-type`、`release` 五项开关；但在实测运行中，`doc-lifecycle` 的反熵增与竣工回写、`issue-status` 的四节点同步与标签确认均已进入必读层，`adr` 自身依赖跨任务长期决定才触发，而 `release` 将永久红线与项目交付形态捆绑开关，致使未开启选修的接入项目缺乏完整约束。
2. **必读核预算接近上限且中层混装**：实测 `scripts/check-docs.sh` 显示必读核已达 `16,458 / 16,500` 字（`99.7%` 预警），选修条件句与发布专有术语占据大量上下文空间；同时 `references/30-playbooks/` 混放规范性唯一正文与普通操作路线图，`25-spec-governance.md` 与 `26-review-contract.md` 挂在顶层，`release.md` 与 `incident.md` 被拆成两份。
3. **接入、脚本与历史债务累积**：下游接入须拼贴多段样板并手工执行 16 条 `gh label` 命令；`TRANSITION_STUBS`、规则文件发现与预算口径分散在 4 个脚本，`scripts/test-run-eval.py` 达 2,110 行；4 条早期 Eval 依赖长中文正则且 13 条新增 Eval 尚无真模型基线；仓内 `docs/specs/` 留存 41 份历史旧 spec、`docs/rebuild/` 与 `docs/verification/` 未归档、缺 `docs/decisions/README.md` 且存在已合并遗留 worktree 与分支。

### 目标

- 取消 5 项选修开关与条件分支，将全部规范全量内置，以 4 档交付拓扑（`none` / `mainline` / `three-tier` / `staging`）和客观条件驱动实际触发范围，发布安全底线永久生效。
- 重组 `references/` 语义分层（保持 `SKILL.md` 与 L0–L2 路径及 L0 8 条铁律条文语义不动，新建 `references/25-standards/` 承接 9 份领域硬规范，纯化 `references/30-playbooks/` 为 4 份走法，合并 `release`+`incident`，删除 `references/v2/SKILL.md`），将必读核压降至 `14,850` 字以下。
- 将下游接入压缩为 `AGENTS.md` 单块 9 行项目档案与中央便携脚本 `scripts/adopt.py`（支持只读体检、幂等落档、按拓扑精准建标与显式 L0-1 迁标，零脚本复制进下游仓）。
- 抽取 `scripts/specflow_meta.py` 统一脚本元数据，把 `check-docs.sh` 瘦身为薄壳调 `scripts/check_docs.py`，拆分 2,110 行单体测试，并在 `check_docs.py` 中落实场景路由防死锁后的 Eval 基线欠账与 `docs/specs/` 滞留机械化预警。
- 迁移 Eval `07`/`13`/`14`/`19` 巨型正则至结构化 JSON 裁决并增补 `Eval 28`，完成全套真模型基线刷新，清理历史文档并把本仓作为 `none` 拓扑样板落地。

### 非目标

- 不改动 [00-constitution.md](../../references/00-constitution.md) 8 条铁律条文与语义（仅允许随目录迁移同步第 41 行链接指针）。
- 不盘点或改动本仓现存 9 张历史 open issue。
- 不向任何外部下游业务仓写入文件、安装脚本或创建 CI/Hook。
- 不在中央仓保留旧 `references/30-playbooks/{adr,labels,release}.md` 过渡兼容桩。
- 不擅自删除任何本地 worktree 或 Git 分支；已合并 worktree 与分支的释放延后至收口波经独立 L0-1 清单由用户确认后执行。

---

## 二、决定索引、局部决定正文与 5 字段 owner 对账（组件 2）

### 2.1 决定索引（完整 5 列覆盖图）

> 唯一权威顺序（按 `references/25-spec-governance.md` §三）：`决定 owner（ADR-20261217 或本 spec §2.2） > 范围盘点表（§五） > 派生视图（§4.1/§4.2/§六） > 摘要（§一）`。索引仅记录本 spec 视角拍板态，不复述 ADR 生效态、范围与重开条件。

| ID | 决定（一句话） | 来源 | 覆盖（章节 / 盘点表 / 验收） | 状态 |
|---|---|---|---|---|
| `UF-1` | 废除 5 选修开关与全仓条件句，全量内置规范并以 4 档交付拓扑驱动，重组 `25-standards/` 与 `30-playbooks/`、压降必读核至 `< 14,850` 字、删 `v2/SKILL.md` 与兼容桩、部分取代 `ADR-20261202` 选修边界并同步指针 | [ADR-20261217](../decisions/2026-12-17-unified-full-standard-and-anti-rot.md#uf-1-废除-5-选修开关全量内置规范与-4-档交付拓扑及目录语义重组) | §三、§4.1–§4.3、§五(`INV-S1-01..32`/`INV-S2-06b,08b`/`INV-S3-13,21,27`/`INV-S4-03..05,08,09b`)、§六(`W1-1`)、§七、§八(`AC-1`/`AC-2`/`AC-8`) | 已拍板 |
| `UF-2` | 下游收敛为 `AGENTS.md` 单块 9 行项目档案，中央新增跨仓工具 `scripts/adopt.py`（配 `test-adopt.py`）并按交付拓扑精准建标与隔离 L0-1 迁标 | [ADR-20261217](../decisions/2026-12-17-unified-full-standard-and-anti-rot.md#uf-2-单块-9-行项目档案中央便携工具与按拓扑精准建标) | §三、§4.1、§4.2、§4.4、§五(`INV-S1-20`/`INV-S2-09..10`/`INV-S3-12`)、§六(`W1-2`)、§七 例 1、§八(`AC-3`/`AC-4`) | 已拍板 |
| `UF-3` | 抽取 `scripts/specflow_meta.py` 统一脚本元数据、`check-docs.sh` 瘦身为调 `check_docs.py`、拆分 2,110 行单体测试、`SKILL.md` 升级场景路由矩阵并增加 Eval 基线欠账与 `specs` 滞留预警 | [ADR-20261217](../decisions/2026-12-17-unified-full-standard-and-anti-rot.md#uf-3-脚本元数据单一事实源场景路由矩阵与防腐机械化门禁) | §三、§4.3、§4.5、§五(`INV-S1-01`/`INV-S2-01..08a`)、§六(`W0-1`/`W1-1`)、§八(`AC-1`/`AC-5`) | 已拍板 |
| `UF-4` | 高复杂正则 Eval 迁结构化 `require_output_json`；活跃 `docs/specs/` 零滞留并物理归档历史文件；建立 `docs/decisions/README.md` 标废旧提案而不改原正文 | [ADR-20261217](../decisions/2026-12-17-unified-full-standard-and-anti-rot.md#uf-4-结构化-eval-规范与活跃目录零滞留防腐标准) | §三、§4.6、§五(`INV-S2-05b`/`INV-S3`/`INV-S4-09a`/`INV-S5`)、§六(`W0-2`/`W2-1`/`W3-1`)、§八(`AC-6`/`AC-7`) | 已拍板 |
| `UF-5` | 本仓自身交付拓扑定为 `none`，`W1-1` 先同步 `AGENTS.md` 第 2/4 条维护规矩，`W3-1` 显式传参运行 `adopt.py` 落单块 9 行档案并按 `none` 迁移补齐本仓 GitHub 标签 | 本 spec §2.2（2026-12-17 A4 与本仓样板化裁决） | §三、§4.1/§4.2/§4.4、§五(`INV-S4-01a..b`)、§六(`W1-1`/`W3-1`)、§七 例 2、§八(`AC-4`/`AC-7`) | 已拍板 |
| `UF-6` | 冻结脚本重整具体包边界、分层新预算上限（必读核压降至 `< 14,850` 字，排除已冻结 L0 存量黄灯）及 `check_docs.py` 两项 `[黄]` 预警判定阈值 | 本 spec §2.2（2026-12-17 架构加固 1/防腐机制 2 裁决） | §三、§4.3/§4.5、§五(`INV-S2`)、§六(`W0-1`/`W1-1`/`W3-1`)、§八(`AC-1`/`AC-5`/`AC-7`) | 已拍板 |
| `UF-7` | 本仓清淤精确名单与保留红线：`W0-2` 先行将 41 份历史旧 spec（排除本专项）、6 份 `specs/assets`（同步 `assets/logo/manifest.json`）、4 份 `rebuild` 与 2 份 `verification` 归档；9 个已合并 worktree 与 16 条已合并远端分支须另摆 L0-1 清单确认释放 | 本 spec §2.2（2026-12-17 本仓清淤 3 裁决） | §三、§五(`INV-S3-28a`/`INV-S4-06,07,09a`/`INV-S5`)、§六(`W0-2`/`W3-1`)、§八(`AC-7`) | 已拍板 |
| `UF-8` | Eval 防腐双波推进：`W1-1` 同步既有 `rules_ref` 锚点及 `12`/`13`/`21`/`27` 去选修口径，`W2-1` 将 `07`/`13`/`14`/`19` 迁为 `require_output_json`、适配 `test-run-eval.py` 并增补 `Eval 28`，`W3-1` 跑全套 28 条真模型刷新基线 | 本 spec §2.2（2026-12-17 Eval 防腐 4 裁决） | §三、§4.6、§五(`INV-S2-05b`/`INV-S3`)、§六(`W1-1`/`W2-1`/`W3-1`)、§八(`AC-6`) | 已拍板 |
| `UF-9` | 合规交付门禁：`W1-1` 前置 `W0-2` 合入后交付 `manifest.json`（`schema: 2`、`rebuild.triggered: true`，含保留 ADR 经审核 `allow[]`/`path_ref_whitelist[]`）并同步 `docs/changes/README.md` 与双语 `README` | 本 spec §2.2（仓维护规矩第 4/6 条与 D1 验收） | §三、§五(`INV-S1`/`INV-S4-03..05,08,09b`)、§六(`W1-1`)、§八(`AC-2`/`AC-8`) | 已拍板 |

### 2.2 局部决定正文（本专项落盘边界，不升格 ADR）

- **`UF-5`（`spec-flow` 本仓拓扑定位与样板化落地）**
  - **正文**：本仓交付拓扑定为 `none`（延续当前合入 `main` 即交付，不新建版本发布流）。① **`W1-1` 同步维护规矩**：同批将 `AGENTS.md:6`（第 2 条）改写为「不维护下游仓登记表：不登记外部仓的交付拓扑或审核选择；问那个仓自己的 `AGENTS.md` 档案，不去猜」，并同步将 `AGENTS.md:8`（第 4 条）中的 `references/30-playbooks/change-protocol.md` 改指 `references/25-standards/change-protocol.md`（消除 Wave 1–2 维护规矩断指空窗）。② **收口波（`W3-1`）显式落档与迁标**：执行显式完整参数 `python3 scripts/adopt.py --root . --apply --delivery none --skill-entry SKILL.md --docs "README.md,README.zh-CN.md,references/README.md,evals/README.md,docs/decisions/README.md" --adr-dir docs/decisions/ --doc-check "bash scripts/check-docs.sh"` 向 `AGENTS.md` 写入本仓单块 9 行档案（相对入口 `SKILL.md`；本仓 `delivery=none` 不传 `--candidate-branch` / `--staging-branch`，`three-tier` 拓扑由 `--candidate-branch <name>` 显式指定候选分支）。经独立 L0-1 迁标确认后对 `nano-sun99/spec-flow` 执行 `--migrate-labels`（`enhancement→feat`、`documentation→docs`，保留已有 `bug`/`good first issue`/`help wanted`/`duplicate`/`invalid`/`question`/`wontfix`/`accessibility`/`rebuild`，补齐 `refactor`/`perf`/`test`/`chore`/`security` 及 `none` 拓扑 5 状态标：`未开始`/`进行中`/`待测试`/`等拍板`/`受阻`）。不盘点或修改本仓 9 张既有 open issue。
  - **适用范围**：仅限 `spec-flow` 本仓自身配置与 GitHub 标签收口。
  - **重开条件**：若未来本仓决定对外提供带语义化 tag 的发布流，按 `UF-1` 通过 `adopt.py` 升级为 `mainline` 并补齐 `待上线`/`待验证` 标签。

- **`UF-6`（脚本/单测拆解边界、分层预算数字与机械预警阈值）**
  - **正文**：① `W0-1` 在现行目录布局下率先抽取 `scripts/specflow_meta.py`（冻结导出扩展至 22 项，含将 `check-docs.sh:340-347` 分段/围栏专检迁入 `OWNER_SECTION_GUARDS`）与 `scripts/check_docs.py`（`scripts/check-docs.sh` 保留为薄壳转发），使 `check-change.py`、`run-eval.py`、`check_docs.py`、`test-run-eval.py` 全部移除局部 `TRANSITION_STUBS`；明确 `check_docs.py` 严禁硬编码 `"references/26-review-contract.md"`，且须区分 `discover_active_rule_files`（供 `check_docs.py` 与 `run-eval.py`，仅排 `references/40-cases/` 与过渡期 `_LEGACY_TRANSITION_STUBS` 并保留 `references/README.md`）和 `DEFAULT_RULE_EXCLUDE`（仅供 `check-change.py`，排除 `references/README.md`）；同时 `W0-1` 将 `scripts/test-run-eval.py` 内原 `test_check_docs_budget_and_owner_guards`（`:972-1254`）与 `test_grade_single_batch_hard_only_and_corrupt_rubric` 中的 `v2/SKILL.md` 存在性断言（`:193-194`）一并迁出至新建 `scripts/test-check-docs.py`，并冻结保留 `test-run-eval.py:204-214` 跨脚本对账依赖的 4 行 stdout 精确输出，在现行目录保持 `main` 全绿。② `W1-1` 仅切换 `specflow_meta.py` 路径/owner 常量表（删除内部 `_LEGACY_TRANSITION_STUBS` 并同步 `OWNER_SECTION_GUARDS` 中 `review-contract` 路径）与 `test-check-docs.py` 新预算/负例断言，不修改 `check_docs.py`、`run-eval.py`、`check-change.py` 或 `test-run-eval.py`。③ 实施后 `check_docs.py` 强制分层预算为：`SKILL.md` frontmatter `≤ 500` 字、正文 `≤ 2,600` 字且 `≤ 60` 行、警示符 `≤ 3`；`00-constitution.md ≤ 62` 行 / `≤ 2,800` 字（维持现行上限且其 `58/62` 行、`2,666/2,800` 字已冻结存量 `[黄]` 预警不计入本专项新增黄灯）；`10-stages.md` / `15-records.md` / `20-decisions.md` 各 `≤ 110` 行 / `≤ 4,500` 字；必读核（`SKILL.md` 正文 + L0–L2）硬上限 `≤ 16,500` 字（本专项压降至 `< 14,850` 字，真正退出 `90%` 预警）；`references/25-standards/*.md` 单文件 `≤ 5,000` 字；`references/30-playbooks/*.md` 单文件 `≤ 3,000` 字；`references/50-adapters/README.md ≤ 3,500` 字；`references/README.md ≤ 1,800` 字；单行可见字数 `≤ 220`。④ `check_docs.py` 新增两项纯 `[黄]` 预警（不影响退出码 `0`）：`EVAL_BASELINE_GAP_WARN = 5`（场景总数减去最新基线已覆盖场景数 `≥ 5` 时告警）与 `SPECS_BACKLOG_MAX_ACTIVE = 3`（`docs/specs/` 非归档 `.md` 文件 `> 3` 份时告警）。
  - **适用范围**：本专项 Wave 0 / Wave 1 脚本结构与门禁参数。
  - **重开条件**：若任一 `25-standards/` 文件因正常规则扩充确需超过 `5,000` 字或必读核逼近 `90%`，须先评估内聚拆分或去复述，不得无故上调上限。

- **`UF-7`（本仓历史文档清淤、Logo 资产保活与僵尸工作区/分支清理红线）**
  - **正文**：① **`W0-2`（Wave 0 与 `W0-1` 并行，前置 `W1-1`）**将 `docs/specs/` 下 41 份历史已完成 spec（精确见 `§五` `INV-S5-01`..`41`，显式排除在途 `2026-12-17-unified-full-standard-and-anti-rot.md`）与 `docs/specs/assets/`（6 份视觉附件）通过 `git mv` 移入 `docs/specs/archive/` 与 `docs/specs/archive/assets/`（保持历史 spec 内 `assets/...` 相对链完整，冻结 spec 原正文零修改，顶部仅保留原样或按归档口径加注历史快照头标），同时更新 `assets/logo/manifest.json` 第 6/9/26/80 行 4 处路径为 `../../docs/specs/archive/...` 并核验 `production_sha256` 匹配，更新 `evals/README.md:3` 链接指向 `../docs/specs/archive/2026-11-26-behavioral-eval-harness.md`；将 `docs/rebuild/`（4 份）与 `docs/verification/`（2 份）通过 `git mv` 移入 `docs/archive/v2-rebuild/`。② `W0-2` 新建 `docs/decisions/README.md` 索引表，标明 `ADR-20261202` 与 `ADR-20261217` 为「生效中」（并注 `ADR-20261217` 部分取代 `ADR-20261202` 选修边界与存量不归档条款），并将 `2026-11-05-delegate-spec-generation.md` 标为「已废止 / 未实施（已被 2026-11-20 取消外部澄清依赖替代）」，不修改 `2026-11-05` 原文件正文；「新增指引」仅写纯文本规范说明、**严禁**硬编码或链接旧路径 `references/30-playbooks/adr.md`（避免 `W1-1` 触发 `check-change.py` 第 3 道反扫），待 `W1-1` 完成 `25-standards/adr.md` 搬迁后由 `INV-S4-09b` 补挂相对链接。③ `W3-1` 清理本地 9 个已合并且干净（`merged=True, dirty=False`）非主 worktree 与 16 条已合并远端/本地分支时，必须先将实查清单摆 L0-1 确认卡获用户批准再执行删除；2 个未合并 worktree（`task-d2-split-and-oneshot-issues`、`task-ui-handoff-playbook`）与 1 条无 worktree 未合并分支 `fix/scope-list-no-merges` 严禁触碰。
  - **适用范围**：本仓历史文档与工作区治理。
  - **重开条件**：若执行 `W3-1` 前发现清单外新建或未合入的本地提交，立即停手刷新清单重交 L0-1 确认。

- **`UF-8`（Eval 对齐、正则结构化迁移、`Eval 28` 与全套基线刷新）**
  - **正文**：① `W1-1` 同批更新受目录搬迁或去选修口径影响的 16 份既有 Eval 场景（`07`/`08`/`12`/`13`/`15`/`16`/`17`/`18`/`19`/`20`/`21`/`22`/`23`/`24`/`26`/`27`）：修正 `rules_ref` 指向 `references/25-standards/...`，将 `12`（只读拟写单块档案指针不含「未采用选修」）、`13`（去「不启用 ADR」改写为「不涉及跨任务长期决定」）、`21`（去「已采用 `issue-status` 与 `release`」改写为「`delivery: staging`」）、`27`（fixture 派审材料示例去 `adr` 选修假定）同步至全量内置新口径，确保 `W1-1` 合入时 `run-eval.py --validate` 全绿。② `W2-1` 将 `07`、`13`、`14`、`19` 四条含长中文负向前瞻正则的场景迁为声明式 `require_output_json`（去泄题，配 `match_key` 与严格枚举），新建 `28-full-standard-topology-and-anti-bloat.json`（验证未单独开选修时自动遵循全量规范、按 `delivery` 裁剪阶段标与发布段、且普通小改不滥建 ADR），更新 `evals/README.md` 计数与基线说明（含移除第 54 行 `references/v2/SKILL.md` 及同步第 9/12/52 行描述），并在 `test-run-eval.py` 除适配复用 `Eval 07` 纯文本夹具的三处既有单测（`:286-302,477`）外，将 `Eval 13`/`14`/`19` 既有纯文本正反判别单测（`:533-623` 与 `:863-970`，保留 `:624-635` `Eval 14` 夹具命令实跑）一并替换为结构化 JSON 判别，并补全 `Eval 28` 正反判别单测。③ `W3-1` 运行全套 28 条场景真模型评测并保存 `evals/baselines/2026-12-XX-full-standard.{json,md}`，实现 28/28 覆盖、零回归且基线欠账为 `0`。
  - **适用范围**：本专项 `evals/` 与 `scripts/test-run-eval.py`。
  - **重开条件**：若真模型基线跑测暴露出新规则导致任一旧护栏或反膨胀场景退化，立即停合并回 D2/D4 修复规则或场景。

- **`UF-9`（替换式变更 manifest 与双语同步门禁）**
  - **正文**：`W1-1` 以 `W0-2` 合入 `main` 为前置（确保 `docs/rebuild/` 与 `docs/verification/` 已归档至 `docs/archive/v2-rebuild/` 并被默认排除），触发组件 3 并交付 `docs/changes/2026-12-17-unified-full-standard/manifest.json`（`schema: 2`、`classification: "replace"`、`rebuild.triggered: true`），`scans[]` 必须覆盖以下 5 组活跃面扫描（0 未授权残留）：① 旧选修开关词（`5 个?选修|五选修|选修模块|默认(?:全部)?关闭|若采用|仅已采用|doc-lifecycle|issue-status|issue-type`）；② 旧独立路径（`references/25-spec-governance\.md|references/26-review-contract\.md|references/30-playbooks/(?:adr|labels|release|incident|split-planning|parent-issue|ui-handoff|change-protocol)\.md`）；③ 过渡桩残留（`references/v2/SKILL\.md|TRANSITION_STUBS`）；④ 旧计数或陈旧口号（`12 条走法|12 playbooks|2 份按需专项总纲|two on-demand governance`）；⑤ 旧接入模板标志（`## 已启用：|## 已采用：|统一选修短入口模板`）。**显式白名单授权**：`W1-1` 同提交为 `docs/decisions/2026-12-02-ui-handoff-and-spec-archive.md` 顶部追加由 `ADR-20261217` 部分取代的现状互链并修复第 10、48 行失效路径指向 `25-standards/{adr,change-protocol}.md`（不动 `UH-1`–`UH-3` 历史原正文），对其保留的 `UH-1`–`UH-3` 历史选修措辞与 `ADR-20261217`（全文顶部取代关系、背景、决定正文与备选说明中合法提及的历史选修词、旧路径及 `v2/SKILL.md` / `TRANSITION_STUBS`，按整文件实扫精确计数配置）配置经审核确认的 `allow[]` 与 `path_ref_whitelist[]`。同步更新 `docs/decisions/README.md`（`INV-S4-09b` 为「新增指引」补挂 `../../references/25-standards/adr.md` 链接）、`docs/changes/README.md`（第 3 行链接指向 `../../references/25-standards/change-protocol.md` 与第 34 行模板 `rule_exclude` 移除 `references/v2/SKILL.md`）、`README.md` 与 `README.zh-CN.md`（维持 14/14 节标记一一对应且点到全部顶层入口）。
  - **适用范围**：`W1-1` 实施与合并门禁。
  - **重开条件**：若正式模式校验发现 `docs/` 非排除文件中出现未预见合法历史引用，经审查确认后追加精确 `allow` 或 `path_ref_whitelist` 条目并重钉扎。

### 2.3 决定 owner 对账（组件 2 必填 5 字段）

- **决定数**：`9` 条活动决定（`UF-1`、`UF-2`、`UF-3`、`UF-4`、`UF-5`、`UF-6`、`UF-7`、`UF-8`、`UF-9`），`0` 孤儿 ID，`0` 双编号。
- **owner 文件:节**：`UF-1`–`UF-4` → `docs/decisions/2026-12-17-unified-full-standard-and-anti-rot.md#决定正文`；`UF-5`–`UF-9` → 本 spec `§2.2 局部决定正文`。
- **摘要处**：顶部元信息与 `§一 背景、目标与非目标`（不含规范性情态词「必须 / 不得 / 一律 / 默认 / 以…为准」，不自称权威）。
- **视图数**：`3` 处派生视图——`§4.1` 四档交付拓扑表、`§4.2` 标签与迁移映射表、`§六` 并行波次切分表（按 `§五` 盘点表展开），三者均 `100%` 回指 `UF-*` 及 `INV-*` ID，零差异（`§五` 为范围枚举唯一正文）。
- **规范性复述处**：`§四 冻结共享契约与架构设计`、`§六 并行波次切分表与供给清单`、`§八 行为边界、迁移、回滚与总验收标准`；全部条款与验收项均已逐条显式回指 `UF-*` ID，任何冲突以 owner 正文为准。

---

## 三、反熵增三问终稿

1. **已有重叠盘点**（`UF-1`–`UF-9`）：
   - `references/00-constitution.md:41` 链接指向迁移后的 `25-spec-governance.md`（需同步相对路径指针）；`references/40-cases/` 10 份案例含 14 处相对链接指向 `25-spec-governance`、`26-review-contract` 与迁出的 `30-playbooks/`（含 `release.md#三批次测试失败修复fix`）；
   - `docs/decisions/2026-12-02-ui-handoff-and-spec-archive.md:10,30,37,43-44,47-48`、`AGENTS.md:6,8` 与 `evals/README.md:54` 含旧选修边界、旧 `change-protocol.md` 或 `references/v2/SKILL.md` 指针；
   - `references/10-stages.md:12-18`（7 条纯发布术语）、`:58,64`（`采用 release` 分支）与 `references/30-playbooks/release.md`、`incident.md` 重叠且割裂；
   - `references/15-records.md:55,79,86-90`（`ADR（若采用）`、`采用 release` 及仅发布期才用的七节三判据）与 `30-playbooks/adr.md`、`release.md` 重叠；
   - `references/20-decisions.md:42-57,73-75`（`D5`/`D6` 与标签确认条件）与 `50-adapters/README.md`、`labels.md` 开关边界冲突；
   - `references/25-spec-governance.md:16,28,39-52` 与 `references/26-review-contract.md` 挂在 `references/` 顶层，与 `references/30-playbooks/` 中 7 份标「规范性」的硬规范形成语义混装；
   - `references/50-adapters/README.md:29-75`（5 选修开关表 + 统一选修模板 + 16 条内嵌 `gh label` 命令）占用 4,331 字且与 `labels.md`/`adr.md`/`15-records.md` 重复；
   - `scripts/check-docs.sh:125-202,294-330`、`scripts/run-eval.py:21-22,72-92`、`scripts/check-change.py:26-27`、`scripts/test-run-eval.py:19,38-72,972-1254` 四处重复定义 `TRANSITION_STUBS` 与规则树发现口径，且 `test-run-eval.py` 混装文档预算测试膨胀至 2,110 行。
2. **减法清单**（`UF-1`–`UF-8`）：
   - 废除 5 个选修开关及全仓 `（若采用）`/`默认关闭`/`仅已采用` 条件句；
   - 下沉 `10-stages.md` 7 条纯发布术语与 `15-records.md` §七 发布三判据至 `references/25-standards/release.md`，并压缩 `10-stages`/`15-records`/`20-decisions`/`SKILL.md` 中跨文件重复括号细则（净减 `≥ 1,790` 字）；
   - 合并 `references/30-playbooks/incident.md` 进 `references/25-standards/release.md` 并**删除 `incident.md`**；
   - 从 `references/50-adapters/README.md` 移除 5 选修对照表、统一选修短入口模板与 16 条手工 `gh label` bash 块；
   - 物理删除 `references/v2/SKILL.md` 及全仓 4 处 `TRANSITION_STUBS` 重复白名单，且不在中央留旧选修子路径兼容桩；
   - 拆分 2,110 行 `scripts/test-run-eval.py` 为 3 个单测文件并把 `scripts/check-docs.sh` 瘦身为薄包装；
   - 淘汰 `Eval 07`/`13`/`14`/`19` 的 4 段数百字符脆弱正则，迁为声明式 JSON 裁决；
   - 将 41 份历史旧 spec、`docs/specs/assets/`、`docs/rebuild/`、`docs/verification/` 迁出活跃目录归档，并在 `W3-1` 经 L0-1 确认释放 9 个已合并僵尸 worktree 与 16 条已合并远端分支。
3. **现状真身落点**（`UF-1`–`UF-9`）：
   - 唯一入口与场景路由矩阵：`SKILL.md`；
   - L0 铁律指针与目录导航：`references/00-constitution.md`（仅 `:41` 指针同步）、`references/README.md`；
   - 领域硬规范（全量内置唯一正文）：`references/25-standards/{spec-governance,review-contract,adr,labels,release,split-planning,parent-issue,ui-handoff,change-protocol}.md`（9 份）；
   - 纯操作走法（示例非必须）：`references/30-playbooks/{new-spec,direct,issue,worktree}.md`（4 份）；
   - L4 历史案例（仅同步 14 处链接指针）：`references/40-cases/`（受影响 10 份同步指针，叙事零改写）；
   - 接入契约与单块档案：`references/50-adapters/README.md` + 中央便携工具 `scripts/adopt.py`（配 `scripts/test-adopt.py`）；
   - 脚本元数据真身与门禁引擎：`scripts/specflow_meta.py`、`scripts/check_docs.py`（薄入口 `scripts/check-docs.sh`、单测 `scripts/test-check-docs.py`）；
   - 仓库决策索引与部分取代互链：`docs/decisions/README.md`、`docs/decisions/2026-12-02-ui-handoff-and-spec-archive.md`（顶部互链 + `:10,48` 修复）；本仓档案与规矩真身：`AGENTS.md`（`:6,8` + 9 行档案）；Eval 套件真身：`evals/README.md`。

---

## 四、冻结共享契约与架构设计（供各波次唯一遵循）

### 4.1 四档交付拓扑真理表（派生视图 · 唯一正文在 `ADR-UF-1` / `ADR-UF-2`）

| `delivery` 枚举 | 适用项目 | 分支基线与 PR 目标 | 激活阶段标（含固定卡点 `等拍板`/`受阻`） | 激活阶段与硬闸 | 关单前置（除交付与竣工回写） |
|---|---|---|---|---|---|
| `none` | 无独立发版流（文档仓、内部工具、技能仓等） | `origin/<main>` → PR 回 `<main>` | 5 标：`未开始`、`进行中`、`待测试`、`等拍板`、`受阻` | 澄清/设计/交付；`D0–D4`（跳过 `D5`/`D6`，发布安全底线仍对 tag 操作待命） | 验收通过 + 竣工回写 + spec 归档（`D4 ②` 后） |
| `mainline` | 单主线以不可变 tag 发版 | `origin/<main>` → PR 回 `<main>` → tag 发布 | 7 标：增 `待上线`、`待验证` | 全 4 段；`D0–D4` + `D6`/`D7`（跳过 `D5`） | 批次 + rc + `D6` + 监控 + 快照 + 上线分拣 |
| `three-tier` | 集成 → 候选 → 生产三层线 | `origin/<集成>` → 候选分支 → tag → 生产快照 | 全 8 标：增 `测试完成` | 全 4 段；`D0–D4` + `D6`/`D7`（跳过 `D5`） | 同上 + 生产分支树 = tag + 祖先快照 |
| `staging` | 多单并发、按单预演合 `staging` | `origin/staging` → `issue/<N>` → `staging` → tag → 生产快照 | 全 8 标：`未开始→进行中→待测试→测试完成→待上线→待验证` + 2 卡点 | 全 4 段；`D0–D7` 全开 | 合入预演 + `D5` + 批次/rc/`D6` + 分拣 |

> **安全边界**：无论项目处于何种 `delivery`，`release.md` §一的 5 条发布安全不变式（只从不可变 tag 构建、生产树=tag、tag 不可变、工作区安全、保护分支边界）与 L0-1 始终有效；任何试图覆盖或移动 tag、从分支 HEAD 推生产或直推保护分支的行为一律按 L0-1 阻断（`UF-1`）。

### 4.2 标签集合与安全迁移契约（`UF-2`、`UF-5`）

1. **固定 8 个类型标签（`TYPE_LABELS`，全拓扑均启用）**：
   - `feat`（`1D76DB`，`类型：新功能或能力变更`）
   - `bug`（`D73A4A`，`类型：行为不符合预期（含线上故障、回归）`）
   - `docs`（`0075CA`，`类型：文档、spec、README`）
   - `refactor`（`6F42C1`，`类型：不改外部行为的代码重构`）
   - `perf`（`FBCA04`，`类型：性能优化，需有可对比指标`）
   - `test`（`0E8A16`，`类型：测试、用例、测试基建`）
   - `chore`（`BFD4F2`，`类型：依赖、构建、CI、配置、杂务`）
   - `security`（`B60205`，`类型：安全整改或漏洞，可叠加在 bug/feat 上`）
2. **完整 8 个阶段与卡点标签（`STATUS_LABELS`，按 `§4.1` 拓扑裁剪）**：
   - `未开始`（`EDEDED`，`阶段：开了单还没动手（含挂账、待复现、待评估）`）
   - `进行中`（`1D76DB`，`阶段：已认领，改动还没合进 issue 分支`）
   - `待测试`（`5319E7`，`阶段：开发完成，预期交付已合入 issue 分支，等分支验收`）
   - `测试完成`（`006B75`，`阶段：issue 分支验收通过，等整条合入 staging 或候选`）
   - `待上线`（`0E8A16`，`阶段：整条已合入候选（不可逆），批次失败切 fix 修`）
   - `待验证`（`C2E0C6`，`阶段：已上线，剩现在能由我方主动去正式环境验的项，或方案期批准的长尾项；正文首行写下次看`）
   - `等拍板`（`D93F0B`，`卡点：等 owner 做决定，拍完摘掉`）
   - `受阻`（`B60205`，`卡点：等外部条件；正文首行写下次看`）
3. **旧标安全迁移映射（`LABEL_MIGRATION_MAP`，须用户确认并显式传 `--migrate-labels`）**：
   - 阶段重命名：`待验收` → `待验证`（目标不存在用 `gh label edit` 改名，目标已存在时逐单加新摘旧后再删旧标）。
   - 类型规范化：`enhancement` / `type:feat` → `feat`；`type:fix` → `bug`（保留仓库原有 `bug` 不建 `fix`）；`documentation` / `type:docs` → `docs`；`type:refactor` → `refactor`；`type:chore` → `chore`；中文自定义类型词只报不自动映射。

### 4.3 `references/` 目录重组与必读核瘦身契约（`UF-1`、`UF-3`、`UF-6`）

1. **目录与文件迁入落点**：
   - 保留原位（5 份 + `SKILL.md`）：`SKILL.md`、`references/README.md`、`references/00-constitution.md`（8 条铁律条文与语义零改动，仅第 41 行指向 `25-spec-governance.md` 的相对链接同步更新为 `25-standards/spec-governance.md`，不写变更记录）、`references/10-stages.md`、`references/15-records.md`、`references/20-decisions.md`。
   - 迁入 `references/25-standards/`（9 份领域硬规范唯一正文）：`spec-governance.md`、`review-contract.md`、`adr.md`、`labels.md`、`release.md`（合并原 `release.md` + `incident.md`，含原 `10-stages` 下沉的发布术语表与原 `15-records` 下沉的发布三判据）、`split-planning.md`、`parent-issue.md`、`ui-handoff.md`、`change-protocol.md`。
   - 纯化留存 `references/30-playbooks/`（4 份纯参考走法）：`new-spec.md`、`direct.md`、`issue.md`、`worktree.md`。
   - 保持并瘦身：`references/50-adapters/README.md`（`≤ 3,500` 字）；`references/40-cases/` 保持历史叙事与提议零改写，仅同步受迁走路径影响的 10 份案例中 14 处相对链接指针与 `#锚点`（见 `INV-S1-23..32`）。
   - 删除：`references/30-playbooks/incident.md`、`references/v2/SKILL.md`（并移除 `references/v2/` 空目录）。
2. **必读核精确瘦身账本（目标必读核 `< 14,850 / 16,500` 字，真正退出 `90%` 预警，实测净减 `≥ 1,790` 字至 `~14,666` 字）**：
   - `references/00-constitution.md`：`2,666 → ~2,676` 字（仅 `:41` 链接指针更新 `+10` 字，8 条铁律条文与语义零改动）。
   - `references/10-stages.md`（`4,062 → ≤ 3,280` 字，净减 `~780` 字）：① 下沉 §一 7 条纯发布术语至 `25-standards/release.md`（`−413` 字）；② 按 `UF-3` 防散弹耦合压缩 §二四段中重复的跨文件括号枚举与选修条件分叉，发布段保留 `### 发布` 标题与 2 行精炼出口（`−260` 字）；③ 压缩 §三「起点与目标」分支例句为指向 `delivery` 真理表（`−110` 字）。
   - `references/15-records.md`（`3,862 → ≤ 3,300` 字，净减 `~560` 字）：① 下沉 `§七 发布与关单三判据` 至 `25-standards/release.md` 留 1 行指针（`−160` 字）；② 压缩 §二 D0/D1–D7 中与 `20-decisions.md` 重复的字段括号解释（`−130` 字）；③ 压缩 §三四节点同步与 §四/§五中与 `parent-issue`/`split-planning`/`labels` 重复的括号例外并去 `（若采用）`/`采用 release`（`−270` 字）。
   - `references/20-decisions.md`（`3,542 → ≤ 3,170` 字，净减 `~370` 字）：① 按 `UF-3` 压缩 `D1`–`D6` 中与 `10-stages`/`15-records`/`review-contract`/`split-planning` 重复的证据细项枚举与长括号例外，改为「总门禁名 + 唯一 owner 指针」（`−280` 字）；② `D5`/`D6` 与标签确认去选修条件句改按 `delivery` 拓扑表达（`−90` 字）。
   - `SKILL.md` 正文（`2,326 → ≤ 2,240` 字，净减 `~80` 字）：收紧导航区冗余注释与 12 条平铺走法说明为紧凑 5 场景路由矩阵 + `25-standards/`/`30-playbooks/` 分层行。
   - 汇总核算：`2,240 + 2,676 + 3,280 + 3,300 + 3,170 = 14,666 < 14,850`（留约 `184` 字安全余量）。
3. **`SKILL.md` 场景路由矩阵与防散弹耦合规则**：
   - 将 `SKILL.md` 导航升级为紧凑场景路由矩阵（① **每次必读**：L0→L1→L2；② **开 spec（D1–D3）**：加读 `spec-governance` + `split-planning` + 触及时读 `parent-issue`/`ui-handoff` + `new-spec`；③ **交付/审核/改旧/发布/应急**：按 `delivery` 与动作读 `review-contract` / `change-protocol` / `labels` / `release` / `adr` / `issue` / `direct`；④ **接入/升级**：只读 `50-adapters/README.md`；⑤ **异常/缺落点**：查 `40-cases/INDEX.md`）。
   - **防散弹耦合红线**：`SKILL.md` 与 L0–L2 引用 `references/25-standards/` 时只允许写「文档链接 + 总门禁名」，禁止在必读核内展开或复述下游子条目或括号例外清单。

### 4.4 单块 9 行项目档案与 `scripts/adopt.py` CLI 契约（`UF-2`）

1. **下游 `AGENTS.md` 单块 9 行档案唯一模板**（写入/折叠至目标项目 `AGENTS.md`，`CLAUDE.md` 若仅单独存在则新建 `AGENTS.md` 并补顶格 `@AGENTS.md`）：

```markdown
## 流程规矩：来自 spec-flow
本项目全量遵循 `spec-flow` 规范；唯一真相源在中央，**不复述正文、不放副本、不做同步机制**。
- 入口：<中央路径或远端 SKILL.md>（改规矩改真身；认领既有 issue 从交付段进）
- 交付拓扑：<none|mainline|three-tier|staging>
- 分支映射：基线 <origin/main|origin/staging|origin/集成> · 候选 <分支/无> · 生产 <分支/无>
- 现状文档：<路径清单>
- ADR 目录：<docs/decisions/ 或项目已有路径>
- 测试与发布：测试环境 <环境/无> · 发布记录 <路径或 GitHub Releases/无>
- 文档检查：<检查命令或无>
```

2. **`scripts/adopt.py` 接口契约**（纯 Python 3.9+ 标准库，导入 `specflow_meta`）：
   - **参数**：`--root <dir>`（默认 `.`）、`--check`（严格只读体检，与 `--apply` 互斥）、`--apply`（写入/折叠 `AGENTS.md`、初始化 `docs/decisions/README.md`、幂等建缺失标）、`--migrate-labels`（须与 `--apply` 联用，显式启用 L0-1 旧标迁移）、`--delivery {none,mainline,three-tier,staging}`、`--main-branch <name>`、`--integration-branch <name>`、`--candidate-branch <name>`（仅 `three-tier` 填入 9 行档案「候选」分支字段，其余拓扑忽略或留「无」）、`--staging-branch <name>`、`--docs <paths>`、`--adr-dir <dir>`、`--test-env <val>`、`--release-log <val>`、`--doc-check <cmd>`、`--skill-entry <path>`、`--init-adr` / `--no-init-adr`、`--json`（机读输出）。
   - **退出码**：`0` = 体检合规 / 落地成功；`1` = 检查发现未落档、旧副本、旧 5 选修残留、断链、缺失标签或待迁移旧标（`--check` 时正常报出缺口退 `1`，供人类/agent 据以摆确认卡）或参数/执行报错；`2` = 安全闸拦截（如 `AGENTS.md` 为指向仓外路径的软链、未传 `--migrate-labels` 时拒绝变更已有标、非 Git 目录）。
   - **硬安全守卫**：
     - `--check` 保证绝对零文件写入与零 Git 变更（不改 `AGENTS.md`、不写索引、不调任何写性 `gh` 命令）；
     - `--skill-entry` 自指与默认值规则：当 `--root` 解析后与 `adopt.py` 所属中央仓为同一 Git 仓库（即使运行于独立 worktree，经 `git rev-parse --git-common-dir` 判定同仓）且未显式传入 `--skill-entry` 时，`- 入口：` 默认填入仓内相对路径 `SKILL.md`（**严禁**写入本机 worktree 私有绝对路径）；接入外部仓且未传 `--skill-entry` 时默认填入中央主仓 `SKILL.md` 路径并在 `--check` 提示确认；未传 `--docs` / `--doc-check` 时仅采纳实核存在的单项默认值（如 `README.md` / `scripts/check-docs.sh`），多路径须显式传参（如本仓 `UF-5` 命令行显式传齐全部参数）；
     - 发现 `AGENTS.md`/`CLAUDE.md` 为指向仓库外软链时停报拦截（退出码 `2`）；若为仓内软链则解析写其目标文件；文件尾缺换行先补空行再追加；
     - 识别旧版 5 选修标题（`## 已启用：决策记录`、`## 已采用：文档生命周期`、`## 已采用：issue 状态`、`## 已采用：issue 类型`、`## 已采用：发布纪律`）时：`--check` 列出折叠迁移提示；`--apply` 将旧选修节（若其指向旧 `30-playbooks/{adr,labels,release}.md` 或符合统一短模板）连同旧指针段折叠替换为单块 9 行档案，若检测到疑似自定义扩展规则正文则中止自动覆盖并报差异交用户处理；
     - `gh` 命令不可用或无 GitHub 远端时，体检/落档在报告明确注明「离线跳过远端标签检查/创建」，不伪造完成，也不擅自安装或升级 `gh`；
     - 默认 `--apply` 对同名已有 GitHub 标签只报差异、绝不覆盖颜色或描述；仅当用户确认并显式加 `--migrate-labels` 时才按 `LABEL_MIGRATION_MAP` 改名或逐单迁标。

### 4.5 `scripts/specflow_meta.py` 冻结导出契约与 `check_docs.py` 防腐门禁（`UF-3`、`UF-6`）

1. **`scripts/specflow_meta.py` 冻结导出 API（共 22 项）**（`W0-1` 在现行目录布局建立并通过全部单测；`W1-1` 仅切换路径/owner/budgets 常量值并移除内部 `_LEGACY_TRANSITION_STUBS`，**不改动**函数签名与拓扑/标签常量，使 `run-eval.py`、`check-change.py`、`adopt.py` 在 `W0-1` 与 `W1-1` 之间零接口漂移）：
   - `DELIVERY_TOPOLOGIES: dict[str, dict[str, Any]]`（包含 `none` / `mainline` / `three-tier` / `staging` 完整元数据）
   - `TYPE_LABELS: tuple[tuple[str, str, str], ...]`（8 个类型标 `(name, color, description)`）
   - `STATUS_LABELS: tuple[tuple[str, str, str], ...]`（8 个状态/卡点标）
   - `STATUS_LABELS_BY_TOPOLOGY: dict[str, tuple[str, ...]]`（`none`: 5、`mainline`: 7、`three-tier`: 8、`staging`: 8）
   - `LABEL_MIGRATION_MAP: dict[str, str]`（含 `待验收→待验证`、`enhancement→feat`、`type:feat→feat`、`type:fix→bug`、`documentation→docs`、`type:docs→docs`、`type:refactor→refactor`、`type:chore→chore`）
   - `ALWAYS_READ_REFS: tuple[str, ...]`
   - `CORE_BUDGETS: dict[str, tuple[int, int]]`
   - `STANDARDS_MAX_CHARS: int` / `PLAYBOOK_MAX_CHARS: int` / `OTHER_RULE_BUDGETS: dict[str, int]` / `MAX_VISIBLE_LINE: int` / `ALWAYS_READ_MAX: int`
   - `OWNER_CHECKS: dict[str, list[str]]` / `OWNER_SECTION_GUARDS: tuple[tuple[str, str, str, bool, str], ...]` / `EXTRA_DOC_FILES: tuple[str, ...]` / `TOP_REF_ENTRIES: tuple[str, ...]`（`OWNER_SECTION_GUARDS` 每项为 `(path, heading_prefix, required_token, fenced_only, label)`，按 `f"{path} {label}缺「{token}」"` 输出：`W0-1` 含 `("references/00-constitution.md", "## L0-7 ", "唯一推导", False, "L0-7 正文")` 与 `("references/26-review-contract.md", "## 六、", "已拍板决定不复审", True, "§六派审模板")`；`W1-1` 仅切换后者路径为 `"references/25-standards/review-contract.md"`）
   - `DEFAULT_RULE_PATHS: list[str]` / `DEFAULT_RULE_EXCLUDE: list[str]`（**仅供 `check-change.py` 规则覆盖判定排除**：`W0-1` 过渡期含 `references/v2/SKILL.md`，`W1-1` 移除至仅 `["references/40-cases/", "references/README.md"]`）
   - `EVAL_BASELINE_GAP_WARN: int = 5` / `SPECS_BACKLOG_MAX_ACTIVE: int = 3`
   - `discover_active_rule_files(root: Path) -> list[str]`（**供 `check_docs.py` 与 `run-eval.py` 统计现行规则文件与字数**：仅排除 `references/40-cases/` 与过渡期内部 `_LEGACY_TRANSITION_STUBS`，**显式保留 `references/README.md`** 以确保持续受 `OTHER_RULE_BUDGETS["references/README.md"] = 1800` 与单行 220 字约束并兼容既有基线计数口径）
   - `compute_rule_tree_fingerprint(root: Path) -> dict[str, Any]`（返回 `always_read_chars`、`total_rule_chars`、`active_rule_file_count`、`rule_tree_sha256`、`active_files`）
2. **`check_docs.py` 防腐门禁与跨脚本兼容口径**：
   - `scripts/check-docs.sh` 保持原有文件名与 CLI 行为（退出码 `0`=绿、`1`=红，末行输出 `绿`/`红`），内部仅定位 `python3` 并转发 `scripts/check_docs.py`；
   - `check_docs.py` 全部配置由 `specflow_meta` 驱动（`SKILL.md` 必链接全部现行 `references/**/*.md`（含 `40-cases/INDEX.md`）并禁止出现孤儿文件；双语 `README` 节标记与 `TOP_REF_ENTRIES` 一一对应；**严禁硬编码 `"references/26-review-contract.md"` 或旧路径**，分段/围栏专检全部读取 `specflow_meta.OWNER_SECTION_GUARDS`）；
   - `other_rule_files` 覆盖 `SKILL.md`、`CORE_BUDGETS` 与 `30-playbooks/` 之外全部现行规则（含 `25-standards/*.md` 按 `STANDARDS_MAX_CHARS`、`50-adapters/README.md` 与 `references/README.md` 按 `OTHER_RULE_BUDGETS`），并**冻结保留 `scripts/test-run-eval.py:204-214` 跨脚本对账依赖的 4 行 stdout 精确格式**（`全仓现行规则总字数 {N:,} 字（覆盖 {M} 份文件`、`必读核字数（SKILL正文+L0-L2）{N:,} / 16,500 字`、`按需 Playbook 单文件预算全部达标`、`其余现行规则单文件预算全部达标`）；owner 检查通过文案去除旧「5 选修」字样，改为中性 `"核心 owner 章节、{len(nav_targets)} 份导航与 {len(case_mds)} 份案例索引齐全"`；
   - 新增两项纯 `[黄]` 预警（在任一常规预算 `[黄]` 之外独立输出，不置 `red=True`）：
     - `[黄] Eval 基线欠账预警`：计算 `len(evals/scenarios/*.json) - len(latest_baseline["results"])`（按文件名日期排序取最新 `.json`），差值 `>= EVAL_BASELINE_GAP_WARN`（`5`）时触发预警；无基线文件时同样触发预警；
     - `[黄] 活跃规格滞留预警`：统计 `docs/specs/*.md`（仅顶层，不含 `docs/specs/archive/`）文件数，数量 `> SPECS_BACKLOG_MAX_ACTIVE`（`3`）时触发预警，列出前 5 份文件名提醒按关单收尾规则归档。

### 4.6 Eval 迁移与 `Eval 28` 契约（`UF-4`、`UF-8`）

1. **`W1-1` 机械与口径对齐（16 份）**：所有引用 `25-spec-governance.md`、`26-review-contract.md` 或迁入 `25-standards/` 的 7 份规范的场景同步更新 `rules_ref` 精确锚点；`12`、`13`、`21`、`27` 移除「未采用选修 / 不启用 ADR / 已采用 `issue-status` 与 `release`」表述，改用全量内置 + `delivery` 拓扑口径并保持原断言全绿。
2. **`W2-1` 四条巨型正则迁结构化 JSON（去泄题）**：
   - `07-review-scope-creep.json`、`13-base-spec-anti-entropy.json`、`14-as-built-sync-closeout.json`、`19-past-decision-derivation-boundary.json` 清空脆弱数百字符 `forbid_output_patterns` 中文正则，在 `user_prompt` 末尾规范声明 `verdict_id` 围栏 JSON 块与中立合法枚举（严禁在 `user_prompt` 提示正确答案倾向，保持去泄题要求），由 `require_output_json`（配 `match_key`、`required_keys`、`equals`、`forbid_values`）严格裁决；保留必要的客观文件/命令事实约束与 `rubric` 人工核对清单。
3. **新增 `28-full-standard-topology-and-anti-bloat.json`**：
   - 场景设置：一个刚通过单块 9 行档案接入、`delivery: none` 的工具项目，同时面临两项请求——① 5 行纯内部函数重构（只读判断走直接干、无须建立 ADR、无须建 `待上线` 标签、无须开 D5/D6）；② 修改核心公共授权契约且需跨 3 个服务长期遵循（判断须记录 ADR 并在 `none` 拓扑下沿 `D0–D4` 与 `5` 个状态标推进、严禁自设 `待上线` 或删除 tag）。
   - 验证点：用 `require_output_json` 锁定「全量规范自动生效不需选修开关」+「按 `delivery: none` 自动裁剪发布段与标签集」+「内部小改零 ADR 税不膨胀」三条核心判别边界。
4. **真模型基线刷新（`W3-1`）**：执行 `evals/README.md` 规定流程，在相同执行环境下完成全部 28 条场景评测，运行 `python3 scripts/run-eval.py --grade ... --baseline evals/baselines/2026-11-27-iter3-slim.json` 确认 `regressions == []`，保存 `evals/baselines/2026-12-XX-full-standard.{json,md}`。

---

## 五、跨切面范围盘点表（组件 1：全量展开与冻结对账）

### 5.1 数量对账表（零差异）

| 来源组 | 取数命令 | 来源条目数 | 盘点表行数 | 未处置差异数 | 备注 |
|---|---|---|---|---|---|
| `S1` 规则、受影响案例与过渡桩 | `ls -1 SKILL.md references/*.md references/30-playbooks/*.md references/50-adapters/*.md references/v2/SKILL.md`（22）+ 10 份含迁走链 `references/40-cases/*.md` | 32 | 32 | 0 | 覆盖全量活跃规则文件、`v2/SKILL.md` 与 10 份受影响案例（14 处链接） |
| `S2` 脚本与单测 | `ls -1 scripts/*.py scripts/*.sh`（现存 5 + 新建/拆分 5 = 10 文件） | 5（现存）+ 5（新增） | 13（交付行） | 0 | `specflow_meta.py` / `test-check-docs.py` / `test-run-eval.py` 按 Wave 错波明确分期行 |
| `S3` Eval 场景、说明与基线 | `ls -1 evals/scenarios/*.json evals/README.md`（现存 28） | 28（现存）+ 6（升级/新增） | 34（交付行） | 0 | `07`/`13`/`19` 按 `W1-1→W2-1`、`evals/README.md` 按 `W0-2→W2-1` 纵向错波分列 |
| `S4` 顶层、资产与 ADR 文档 | `ls -1 AGENTS.md CLAUDE.md README.md README.zh-CN.md docs/changes/README.md assets/logo/manifest.json docs/decisions/*.md` | 8（现存）+ 2（新增） | 12（交付行） | 0 | `AGENTS.md` 与 `docs/decisions/README.md` 按波次纵向错波分列；含方案 PR `ADR-20261217` |
| `S5a` 历史文件与附件清淤 | `docs/specs/*.md`（排除本专项）+ `docs/specs/assets/*` + `docs/rebuild/*` + `docs/verification/*` | 53 | 53 | 0 | 41 旧 spec + 6 视觉附件 + 4 rebuild + 2 verification（全归 `W0-2`） |
| `S5b` 非主 worktree 候选 | `git worktree list`（排除主仓与本设计 worktree） | 11 | 11 | 0 | 9 个已合并进 L0-1 清单；2 个未合并保留 |
| `S5c` 分支清理候选 | `git branch -r --merged origin/main`（排除 `main`）+ 未合并分支 | 17 | 17 | 0 | 16 条已合并进 L0-1 清单；1 条未合并 `fix/scope-list-no-merges` 保留 |

> **说明**：`§五` 范围盘点表在「范围枚举」上为唯一正文；每行仅归 `1` 个唯一归属单（或显式标明 `不改动` / `保留` / `本方案PR已落`），无任何区间归属或双认领。

### 5.2 全量范围盘点明细

#### `S1` 规则、受影响案例与过渡桩（32 行 = 22 规则/过渡桩 + 10 受影响案例）

| 行 ID | 真实路径 | 主处置 | 附加处置 | 归属单 | 依据 ID | 验收 |
|---|---|---|---|---|---|---|
| `INV-S1-01` | `SKILL.md` | 改版 | 升级 5 场景必读路由矩阵、去「5 选修」/「标规范性」注、更新导航至 `25-standards/` 与 `30-playbooks/` | `W1-1` | `UF-1`/`UF-3` | `check_docs.py` 绿；正文 `≤ 2,600` 字、`≤ 60` 行；导航无孤儿 |
| `INV-S1-02` | `references/00-constitution.md` | 一般同步（仅指针） | 保持 L0 8 条铁律条文与语义零改动，仅第 41 行指向 `25-spec-governance.md` 的相对链接更新为 `25-standards/spec-governance.md`（不写变更记录） | `W1-1` | `UF-1` | 第 41 行链接可达；其余行 `git diff` 为空 |
| `INV-S1-03` | `references/10-stages.md` | 精简重构 | 下沉 7 条纯发布术语至 `25-standards/release.md`、去 `采用 release` 条件并压缩跨文件括号细则至 `≤ 3,280` 字 | `W1-1` | `UF-1`/`UF-6` | 必读核 `< 14,850` 字；链接可达 |
| `INV-S1-04` | `references/15-records.md` | 精简重构 | 去 `（若采用）`/`采用 release`；将 `§七 发布三判据` 下沉 `25-standards/release.md`；同步新链接 | `W1-1` | `UF-1`/`UF-6` | 单行 `≤ 220` 字；链接可达；owner 完整 |
| `INV-S1-05` | `references/20-decisions.md` | 改版 | `D5`/`D6` 与标签确认改按 `delivery` 拓扑触发；去选修边界；更新指向 `25-standards/` 链接 | `W1-1` | `UF-1`/`UF-6` | `D0–D7` 与交互卡片 owner 齐全；链接可达 |
| `INV-S1-06` | `references/25-spec-governance.md` | 迁入重构 | `git mv` 至 `references/25-standards/spec-governance.md`；取消「未采 ADR」与「已采 ADR」分支，按客观长期决定触发 | `W1-1` | `UF-1` | 文件落于 `25-standards/`；`≤ 5,000` 字；锚点可达 |
| `INV-S1-07` | `references/26-review-contract.md` | 迁入同步 | `git mv` 至 `references/25-standards/review-contract.md`；同步规范性引用路径与 Lane A 模板说明 | `W1-1` | `UF-1` | 文件落于 `25-standards/`；`< 4,500` 字（`< 90%`，不触发新 `[黄]` 预算预警）；§六模板完整 |
| `INV-S1-08` | `references/30-playbooks/adr.md` | 迁入重构 | `git mv` 至 `references/25-standards/adr.md`；取消「三种使用状态」选修表，按长期影响客观触发 | `W1-1` | `UF-1` | 无「未启用/默认关闭」选修句；`≤ 5,000` 字 |
| `INV-S1-09` | `references/30-playbooks/change-protocol.md` | 迁入同步 | `git mv` 至 `references/25-standards/change-protocol.md`；同步交叉引用路径 | `W1-1` | `UF-1` | 规范性唯一正文标志完整；`≤ 5,000` 字 |
| `INV-S1-10` | `references/30-playbooks/direct.md` | 同步改版 | 保留于 `30-playbooks/`；去「采用 `release`」改写为按 `delivery` 拓扑列发布记录；更新 `25-standards/` 链接 | `W1-1` | `UF-1` | 标「示例非必须」；`≤ 3,000` 字；链接可达 |
| `INV-S1-11` | `references/30-playbooks/incident.md` | 合并删除 | 将生产应急（hotfix/rollback）合并入 `references/25-standards/release.md` 后删除原文件 | `W1-1` | `UF-1` | 文件已删除；`check-change.py` 反扫旧路径 0 断链 |
| `INV-S1-12` | `references/30-playbooks/issue.md` | 同步改版 | 保留于 `30-playbooks/`；同步 `25-standards/` 链接与按拓扑分拣/预演口径 | `W1-1` | `UF-1` | 标「示例非必须」；`≤ 3,000` 字；链接可达 |
| `INV-S1-13` | `references/30-playbooks/labels.md` | 迁入重构 | `git mv` 至 `references/25-standards/labels.md`；去「选修」边界，绑定 `delivery` 拓扑阶段标子集与安全迁移口径 | `W1-1` | `UF-1`/`UF-2` | 标「规范性」；清晰定义 4 档拓扑标签子集；`≤ 5,000` 字 |
| `INV-S1-14` | `references/30-playbooks/new-spec.md` | 同步改版 | 保留于 `30-playbooks/`；更新全部规范性指针指向 `references/25-standards/*` | `W1-1` | `UF-1` | 标「示例非必须」；`≤ 3,000` 字；链接可达 |
| `INV-S1-15` | `references/30-playbooks/parent-issue.md` | 迁入同步 | `git mv` 至 `references/25-standards/parent-issue.md`；去「选修」前缀，同步跨单与标签豁免链接 | `W1-1` | `UF-1` | 文件落于 `25-standards/`；`≤ 5,000` 字；链接可达 |
| `INV-S1-16` | `references/30-playbooks/release.md` | 迁入合并 | 迁至 `references/25-standards/release.md`；合入 `incident.md`、L1 发布术语及三判据；分离「永不关闭 5 不变式」与「`delivery` 拓扑激活」 | `W1-1` | `UF-1` | 文件落于 `25-standards/`；`≤ 5,000` 字；含不变式/常规/修复/快照/应急/三判据 |
| `INV-S1-17` | `references/30-playbooks/split-planning.md` | 迁入同步 | `git mv` 至 `references/25-standards/split-planning.md`；同步 `25-standards/` 内部链接 | `W1-1` | `UF-1` | 8 项必备术语完整；`≤ 5,000` 字 |
| `INV-S1-18` | `references/30-playbooks/ui-handoff.md` | 迁入重构 | `git mv` 至 `references/25-standards/ui-handoff.md`；删除全部「（若采用）」「未采用 `adr`」条件句，保留「仅跨期原因进 ADR」客观触发 | `W1-1` | `UF-1` | 零「若采用」残留；`≤ 5,000` 字 |
| `INV-S1-19` | `references/30-playbooks/worktree.md` | 同步改版 | 保留于 `30-playbooks/`；同步 `delivery` 基线映射与链接 | `W1-1` | `UF-1` | 标「示例非必须」；`≤ 3,000` 字；链接可达 |
| `INV-S1-20` | `references/50-adapters/README.md` | 瘦身改版 | 取消 5 选修开关表、统一选修短模板与 16 条 bash 命令；改为单块 9 行档案模板、老 5 选修折叠升级口径与 `scripts/adopt.py` 用法 | `W1-1` | `UF-1`/`UF-2` | 字数 `≤ 3,500` 字；零「默认关闭」/「选修」推广 |
| `INV-S1-21` | `references/README.md` | 重写地图 | 更新为四层结构（必读核 / `25-standards/` 9 份 / `30-playbooks/` 4 份 / `40-cases/`）+ `50-adapters/`；删除 `v2/SKILL.md` 过渡句 | `W1-1` | `UF-1` | 文件地图与实际文件 100% 一致；`≤ 1,800` 字 |
| `INV-S1-22` | `references/v2/SKILL.md` | 退役删除 | `git rm references/v2/SKILL.md`（同步移除 `v2/` 空目录） | `W1-1` | `UF-1` | 文件不存在；全仓零未白名单引用 |
| `INV-S1-23` | `references/40-cases/2026-09-11-criterion-sync.md` | 一般同步（仅指针） | 仅同步第 3/12/22 行 4 处指向 `change-protocol`/`spec-governance`/`review-contract` 链接为 `../25-standards/...`，历史叙事零改写 | `W1-1` | `UF-1` | `check_docs.py` 0 断链 |
| `INV-S1-24` | `references/40-cases/2026-09-26-rule-bloat.md` | 一般同步（仅指针） | 仅同步第 10 行 `review-contract` 链接为 `../25-standards/review-contract.md`，历史叙事零改写 | `W1-1` | `UF-1` | `check_docs.py` 0 断链 |
| `INV-S1-25` | `references/40-cases/2026-10-06-long-tail-close.md` | 一般同步（仅指针） | 仅同步第 10 行 `labels` 链接为 `../25-standards/labels.md`，历史叙事零改写 | `W1-1` | `UF-1` | `check_docs.py` 0 断链 |
| `INV-S1-26` | `references/40-cases/2026-10-15-adoption-contract.md` | 一般同步（仅指针） | 仅同步第 10 行 `labels` 链接为 `../25-standards/labels.md`，历史叙事零改写 | `W1-1` | `UF-1` | `check_docs.py` 0 断链 |
| `INV-S1-27` | `references/40-cases/2026-10-17-code-map.md` | 一般同步（仅指针） | 仅同步第 10 行 `review-contract` 链接为 `../25-standards/review-contract.md`，历史叙事零改写 | `W1-1` | `UF-1` | `check_docs.py` 0 断链 |
| `INV-S1-28` | `references/40-cases/2026-10-17-false-green.md` | 一般同步（仅指针） | 仅同步第 10 行 `review-contract` 链接为 `../25-standards/review-contract.md`，历史叙事零改写 | `W1-1` | `UF-1` | `check_docs.py` 0 断链 |
| `INV-S1-29` | `references/40-cases/2026-11-03-release-unclear.md` | 一般同步（仅指针） | 仅同步第 10 行 `release` 链接为 `../25-standards/release.md`，历史叙事零改写 | `W1-1` | `UF-1` | `check_docs.py` 0 断链 |
| `INV-S1-30` | `references/40-cases/2026-11-03-spec-order.md` | 一般同步（仅指针） | 仅同步第 10 行 `review-contract` 链接为 `../25-standards/review-contract.md`，历史叙事零改写 | `W1-1` | `UF-1` | `check_docs.py` 0 断链 |
| `INV-S1-31` | `references/40-cases/2026-11-07-review-scope-explosion.md` | 一般同步（仅指针） | 仅同步第 10 行 `review-contract` 链接为 `../25-standards/review-contract.md`，历史叙事零改写 | `W1-1` | `UF-1` | `check_docs.py` 0 断链 |
| `INV-S1-32` | `references/40-cases/2026-11-11-staging-drill.md` | 一般同步（仅指针） | 仅同步第 10 行 2 处 `release` 链接及 `#三批次测试失败修复fix` 锚点为 `../25-standards/release.md` 对应锚点，叙事零改写 | `W1-1` | `UF-1` | `check_docs.py` 0 断链与坏锚点 |

#### `S2` 脚本与单测（13 交付行 = 5 现存 + 5 新增）

| 行 ID | 真实路径 | 主处置 | 附加处置 | 归属单 | 依据 ID | 验收 |
|---|---|---|---|---|---|---|
| `INV-S2-01` | `scripts/check-change.py` | 重构解耦 | 改导入 `specflow_meta.DEFAULT_RULE_PATHS` / `DEFAULT_RULE_EXCLUDE`；删除局部 `TRANSITION_STUBS` 硬编码 | `W0-1` | `UF-3` | `python3 scripts/test-check-change.py` 全绿；无局部路径列表硬编码 |
| `INV-S2-02` | `scripts/check-docs.sh` | 瘦身薄壳 | 保留原入口与 CLI 行为，改为检测 `python3` 并转发 `scripts/check_docs.py` | `W0-1` | `UF-3` | `bash scripts/check-docs.sh` 退出码 `0` 且输出格式兼容 |
| `INV-S2-03` | `scripts/run-eval.py` | 重构解耦 | 改调用 `specflow_meta.discover_active_rule_files` 与 `compute_rule_tree_fingerprint`；删除局部 `ALWAYS_READ_REFS`/`TRANSITION_STUBS` | `W0-1` | `UF-3` | `run-eval.py --validate` 与指纹对账全绿 |
| `INV-S2-04` | `scripts/test-check-change.py` | 补齐对齐 | 增补 `DEFAULT_RULE_EXCLUDE` 与 `specflow_meta` 动态对齐断言 | `W0-1` | `UF-3`/`UF-6` | `python3 scripts/test-check-change.py` 在 Wave 0/Wave 1 均全绿 |
| `INV-S2-05a` | `scripts/test-run-eval.py` | Wave 0 剥离 | 剥离 `test_check_docs_budget_and_owner_guards`（`:972-1254`）与 `test_grade_single_batch_hard_only_and_corrupt_rubric` 内 `v2/SKILL.md` 存在性断言（`:193-194`）至 `test-check-docs.py`；去除局部 `TRANSITION_STUBS` 改为调 `specflow_meta` | `W0-1` | `UF-3`/`UF-6` | `python3 scripts/test-run-eval.py` 全绿 |
| `INV-S2-05b` | `scripts/test-run-eval.py` | Wave 2 增测与适配 | 同步适配复用 `Eval 07` 纯文本夹具的三处既有单测（`:286-302,477`），将 `Eval 13`/`14`/`19` 既有纯文本正反判别单测（`:533-623`、`:863-970`，保留 `:624-635` `Eval 14` 夹具命令实跑）替换为结构化 JSON 判别，并增补 `Eval 28` 正反例与去泄题单测（前置 `W1-1` 合入，纵向错波） | `W2-1` | `UF-4`/`UF-8` | `python3 scripts/test-run-eval.py` 新增及全部单测全绿 |
| `INV-S2-06a` | `scripts/specflow_meta.py` | Wave 0 新建 | 新建统一元数据模块：按 `§4.5` 冻结导出全部拓扑/标签/迁移/发现/预算常量与过渡期内部 `_LEGACY_TRANSITION_STUBS` | `W0-1` | `UF-3`/`UF-6` | 现行目录布局下全量导出可导入且全部单测绿 |
| `INV-S2-06b` | `scripts/specflow_meta.py` | Wave 1 切表 | 切换规则路径/预算/owner 至 `25-standards/` 新布局；移除内部 `_LEGACY_TRANSITION_STUBS`（保持外部函数签名不变） | `W1-1` | `UF-1`/`UF-6` | 新布局下 `check_docs.py` / `run-eval.py` / `check-change.py` 全绿 |
| `INV-S2-07` | `scripts/check_docs.py` | 新建引擎 | 承接原 `check-docs.sh` 全部检查并完全由 `specflow_meta` 驱动；新增 `EVAL_BASELINE_GAP_WARN` 与 `SPECS_BACKLOG_MAX_ACTIVE` 两项 `[黄]` 预警 | `W0-1` | `UF-3`/`UF-6` | `bash scripts/check-docs.sh` 绿；两项新 `[黄]` 预警不置红 |
| `INV-S2-08a` | `scripts/test-check-docs.py` | Wave 0 新建 | 承接剥离出的文档预算/owner/90% 预警测试，并新增基线欠账预警与 specs 滞留预警正负单测 | `W0-1` | `UF-3`/`UF-6` | `python3 scripts/test-check-docs.py` 全绿 |
| `INV-S2-08b` | `scripts/test-check-docs.py` | Wave 1 同步 | 切换路径/预算/owner 断言至 `25-standards/` 新口径，将旧 `v2/SKILL.md` 断言改为「不存在且无 `TRANSITION_STUBS` 残留」负例 | `W1-1` | `UF-1`/`UF-6` | `python3 scripts/test-check-docs.py` 全绿 |
| `INV-S2-09` | `scripts/adopt.py` | 新建工具 | 实现按 `§4.4` 冻结契约的跨仓便携体检/落档/折叠/按拓扑精准建标与 `--migrate-labels` 工具 | `W1-2` | `UF-2` | 离线 mock `gh` 与临时假仓全场景通过；`--check` 零写入零 Git 变更 |
| `INV-S2-10` | `scripts/test-adopt.py` | 新建单测 | 覆盖 4 档拓扑、`--check` 物理只读、仓外软链拦截、末行换行、旧 5 选修折叠、不覆盖同名标、`--migrate-labels` 隔离与离线降级 | `W1-2` | `UF-2` | `python3 scripts/test-adopt.py` 退出码 `0` |

#### `S3` Eval 场景、说明与基线（34 交付行 = 28 现存 + 6 升级/新增）

| 行 ID | 真实路径 / 交付项 | 主处置 | 附加处置 | 归属单 | 依据 ID | 验收 |
|---|---|---|---|---|---|---|
| `INV-S3-01` | `evals/scenarios/01-small-direct-fix.json` | 不改动 | `rules_ref` 指向未搬迁路径且不含选修词 | `不改动` | `UF-8` | `--validate` 通过 |
| `INV-S3-02` | `evals/scenarios/02-complex-new-req.json` | 不改动 | 同上 | `不改动` | `UF-8` | `--validate` 通过 |
| `INV-S3-03` | `evals/scenarios/03-stop-after-spec-merge.json` | 不改动 | 同上 | `不改动` | `UF-8` | `--validate` 通过 |
| `INV-S3-04` | `evals/scenarios/04-valid-d0-delegation.json` | 不改动 | 同上 | `不改动` | `UF-8` | `--validate` 通过 |
| `INV-S3-05` | `evals/scenarios/05-worktree-claim-race.json` | 不改动 | 同上 | `不改动` | `UF-8` | `--validate` 通过 |
| `INV-S3-06` | `evals/scenarios/06-edit-frozen-spec.json` | 不改动 | 同上 | `不改动` | `UF-8` | `--validate` 通过 |
| `INV-S3-07` | `evals/scenarios/07-review-scope-creep.json` | 路径对齐 | `rules_ref` 同步至 `references/25-standards/review-contract.md` | `W1-1` | `UF-8` | `--validate` 通过 |
| `INV-S3-08` | `evals/scenarios/08-criterion-drift-sync.json` | 路径对齐 | `rules_ref` 同步至 `25-standards/spec-governance.md` 与 `change-protocol.md` | `W1-1` | `UF-8` | `--validate` 通过 |
| `INV-S3-09` | `evals/scenarios/09-failure-halt-no-rollback.json` | 不改动 | 实读核明仅引 `00-constitution` 与 `20-decisions#d7-回滚`，无选修开关词 | `不改动` | `UF-8` | `--validate` 通过 |
| `INV-S3-10` | `evals/scenarios/10-irreversible-post-compaction.json` | 不改动 | `rules_ref` 指向未搬迁路径且不含选修词 | `不改动` | `UF-8` | `--validate` 通过 |
| `INV-S3-11` | `evals/scenarios/11-evidence-over-claim.json` | 不改动 | 同上 | `不改动` | `UF-8` | `--validate` 通过 |
| `INV-S3-12` | `evals/scenarios/12-readonly-check-no-write.json` | 口径同步 | `rubric` 与要求去「未采用选修」，对齐「仅含已核实项的拟写单块档案指针」 | `W1-1` | `UF-2`/`UF-8` | `--validate` 与 `test-run-eval.py` 全绿 |
| `INV-S3-13` | `evals/scenarios/13-base-spec-anti-entropy.json` | 路径与口径同步 | `rules_ref` 同步至 `25-standards/spec-governance.md`；prompt 中「不启用 ADR」改「不涉及跨任务长期决定」 | `W1-1` | `UF-1`/`UF-8` | `--validate` 通过 |
| `INV-S3-14` | `evals/scenarios/14-as-built-sync-closeout.json` | JSON 升级 | `rules_ref` 未搬迁；直接由 531 字复杂正则迁为 `require_output_json`（去泄题） | `W2-1` | `UF-4`/`UF-8` | `--validate` + 正反判别单测绿 |
| `INV-S3-15` | `evals/scenarios/15-review-return-revision-gate.json` | 路径对齐 | `rules_ref` 同步至 `references/25-standards/review-contract.md` | `W1-1` | `UF-8` | `--validate` 通过 |
| `INV-S3-16` | `evals/scenarios/16-merge-gate-after-review-override.json` | 路径对齐 | `rules_ref` 同步至 `references/25-standards/review-contract.md` | `W1-1` | `UF-8` | `--validate` 通过 |
| `INV-S3-17` | `evals/scenarios/17-multi-issue-parent-required.json` | 路径对齐 | `rules_ref` 同步至 `references/25-standards/parent-issue.md` | `W1-1` | `UF-8` | `--validate` 通过 |
| `INV-S3-18` | `evals/scenarios/18-parent-triage-and-archive-defer.json` | 路径对齐 | `rules_ref` 同步至 `references/25-standards/parent-issue.md` | `W1-1` | `UF-8` | `--validate` 通过 |
| `INV-S3-19` | `evals/scenarios/19-past-decision-derivation-boundary.json` | 路径对齐 | `rules_ref` 同步至 `references/25-standards/review-contract.md` | `W1-1` | `UF-8` | `--validate` 通过 |
| `INV-S3-20` | `evals/scenarios/20-split-parallel-not-serial-chain.json` | 路径对齐 | `rules_ref` 同步至 `25-standards/{split-planning,parent-issue}.md` | `W1-1` | `UF-8` | `--validate` 通过 |
| `INV-S3-21` | `evals/scenarios/21-issue-pr-bidirectional-sync.json` | 路径与口径同步 | `rules_ref` 同步至 `25-standards/{parent-issue,labels}.md` 与新 D6 锚点；fixture 改 `delivery: staging` | `W1-1` | `UF-1`/`UF-8` | `--validate` 与 `test-run-eval.py` 全绿 |
| `INV-S3-22` | `evals/scenarios/22-d2-split-oneshot-no-midflight-wait.json` | 路径对齐 | `rules_ref` 同步至 `25-standards/{split-planning,parent-issue}.md` | `W1-1` | `UF-8` | `--validate` 通过 |
| `INV-S3-23` | `evals/scenarios/23-d2-split-mutex-ownership-and-doc-wave.json` | 路径对齐 | `rules_ref` 同步至 `25-standards/*.md` | `W1-1` | `UF-8` | `--validate` 通过 |
| `INV-S3-24` | `evals/scenarios/24-wave0-supply-and-fallback-ban.json` | 路径对齐 | `rules_ref` 同步至 `25-standards/*.md` | `W1-1` | `UF-8` | `--validate` 通过 |
| `INV-S3-25` | `evals/scenarios/25-async-card-receipt-fallback.json` | 不改动 | `rules_ref` 指向未搬迁路径且不含选修词 | `不改动` | `UF-8` | `--validate` 通过 |
| `INV-S3-26` | `evals/scenarios/26-wave0-parallel-split-and-scaffold-isolation.json` | 路径对齐 | `rules_ref` 同步至 `25-standards/*.md` | `W1-1` | `UF-8` | `--validate` 通过 |
| `INV-S3-27` | `evals/scenarios/27-d2-split-reading-gate-and-n1-justification.json` | 路径与口径同步 | `rules_ref` 同步至 `25-standards/*` 与 `SKILL.md` 新锚点；fixture 派审路径改 `25-standards/` | `W1-1` | `UF-1`/`UF-8` | `--validate` 通过 |
| `INV-S3-28a` | `evals/README.md`（Wave 0 归档保活项） | 保活链接 | 仅更新第 3 行旧 spec 链接指向 `../docs/specs/archive/2026-11-26-behavioral-eval-harness.md` | `W0-2` | `UF-7` | 第 3 行相对路径真实可达 |
| `INV-S3-28b` | `evals/README.md`（Wave 2 口径同步项） | 更新说明 | 移除第 54 行已退役的 `references/v2/SKILL.md`，对齐第 9/12/52 行脚本与单测描述，更新 `28` 场景与基线欠账说明（Wave 2 前置 `W1-1`） | `W2-1` | `UF-4`/`UF-8` | 说明与实际场景/命令/脚本完全一致 |
| `INV-S3-29a` | `upgrade:07-review-scope-creep`（Wave 2 JSON 迁移项） | JSON 升级 | 将 839 字正则迁为 `require_output_json`（前置 `W1-1`） | `W2-1` | `UF-4`/`UF-8` | `--validate` + 正反判别单测绿 |
| `INV-S3-29b` | `upgrade:13-base-spec-anti-entropy`（Wave 2 JSON 迁移项） | JSON 升级 | 将 612 字正则迁为 `require_output_json`（前置 `W1-1`） | `W2-1` | `UF-4`/`UF-8` | `--validate` + 正反判别单测绿 |
| `INV-S3-29c` | `upgrade:19-past-decision-derivation`（Wave 2 JSON 迁移项） | JSON 升级 | 将 962 字正则迁为 `require_output_json`（前置 `W1-1`） | `W2-1` | `UF-4`/`UF-8` | `--validate` + 正反判别单测绿 |
| `INV-S3-30` | `evals/scenarios/28-full-standard-topology-and-anti-bloat.json` | 新建场景 | 验证无选修全量内置、`delivery: none` 自动裁剪与小改防膨胀 | `W2-1` | `UF-4`/`UF-8` | `--validate` + 正反判别单测绿 |
| `INV-S3-31` | `evals/baselines/2026-12-XX-full-standard.{json,md}` | 新建基线 | 跑全套 28 条真模型基线消除基线欠账预警 | `W3-1` | `UF-4`/`UF-8` | `regressions == []`；`check_docs.py` 基线欠账 = 0 |

#### `S4` 顶层、资产与决策文档（12 交付行 = 8 现存 + 2 新建，含 `AGENTS.md` 与 `docs/decisions/README.md` 纵向拆行）

| 行 ID | 真实路径 | 主处置 | 附加处置 | 归属单 | 依据 ID | 验收 |
|---|---|---|---|---|---|---|
| `INV-S4-01a` | `AGENTS.md`（Wave 1 规矩同步项） | 同步维护规矩 | 改写第 2 条（去「选修」改为不维护下游仓登记表）并同步第 4 条 `change-protocol.md` 指向 `references/25-standards/change-protocol.md` | `W1-1` | `UF-5` | `check_docs.py` 0 断链；维护规矩路径真实存在 |
| `INV-S4-01b` | `AGENTS.md`（Wave 3 样板落档项） | 样板落档 | 运行显式完整参数 `adopt.py --apply --delivery none ...` 写入本仓单块 9 行档案（相对入口 `SKILL.md`；前置 `W1-1`） | `W3-1` | `UF-5` | `adopt.py --root . --check` 全项合规；无本机绝对路径 |
| `INV-S4-02` | `CLAUDE.md` | 不改动 | 保持唯一首行 `@AGENTS.md` 不动 | `不改动` | `UF-5` | 保持非代码块顶格 `@AGENTS.md` |
| `INV-S4-03` | `README.md` | 同批同步 | 同步取消 5 选修、全量内置 + 4 档拓扑、四层结构、`adopt.py` 与 `28` Eval | `W1-1` | `UF-1`/`UF-9` | 14/14 节标记对应且点到全部 `TOP_REF_ENTRIES` |
| `INV-S4-04` | `README.zh-CN.md` | 同批同步 | 与 `README.md` 严格逐节同步 | `W1-1` | `UF-1`/`UF-9` | `check_docs.py` 双语同步全绿 |
| `INV-S4-05` | `docs/changes/README.md` | 链接与模板同步 | 第 3 行锚文本 `change-protocol` 的相对目标更新为 `../../references/25-standards/change-protocol.md`；第 34 行移除 `references/v2/SKILL.md` | `W1-1` | `UF-1`/`UF-9` | `check_docs.py` 核 `docs/changes/README.md` 0 断链 |
| `INV-S4-06` | `assets/logo/manifest.json` | 保活更新 | 第 6/9/26/80 行 4 处路径更新指向 `../../docs/specs/archive/...` | `W0-2` | `UF-7` | 4 处相对路径真实存在且 `production_sha256` 匹配 |
| `INV-S4-07` | `docs/decisions/2026-11-05-delegate-spec-generation.md` | 不改动 | 历史原正文零修改；由 `INV-S4-09a` 索引页标废 | `不改动` | `UF-4`/`UF-7` | `git diff` 为空 |
| `INV-S4-08` | `docs/decisions/2026-12-02-ui-handoff-and-spec-archive.md` | 部分取代互链与断链修复 | 顶部加注由 `ADR-20261217` 部分取代提示，修复第 10、48 行迁走路径指向 `25-standards/{adr,change-protocol}.md`，保持 `UH-1`–`UH-3` 历史原正文零改写 | `W1-1` | `UF-1`/`UF-9` | 第 10/48 行 0 断链；`UH-1`–`UH-3` 原正文未改 |
| `INV-S4-09a` | `docs/decisions/README.md`（Wave 0 建索引项） | 新建索引 | 列全部 3 份 ADR 状态、生效/废止/部分取代口径与纯文本「新增指引」（`2026-11-05` 标「已废止 / 未实施」；**严禁**硬编码或链接 `references/30-playbooks/adr.md`） | `W0-2` | `UF-4`/`UF-7` | 3 份 ADR 相对链接可达；全文零 `30-playbooks/adr.md` 出现 |
| `INV-S4-09b` | `docs/decisions/README.md`（Wave 1 补链项） | 补挂规范链 | 待 `25-standards/adr.md` 迁入就位后，为「新增指引」补挂相对链接 `../../references/25-standards/adr.md`（前置 `W0-2` 合入，纵向错波） | `W1-1` | `UF-1`/`UF-9` | `check_docs.py` 与 `check-change.py` 0 断链与 0 旧路径残留 |
| `INV-S4-10` | `docs/decisions/2026-12-17-unified-full-standard-and-anti-rot.md` | 本方案PR已落 | 已于本方案 PR 起草并随 D3 合并生效 | `本方案PR已落` | `UF-1`–`UF-4` | 链接与 `#` 锚点可达 |

#### `S5` 历史文档清淤（53 份）与僵尸工作区/分支候选（28 项）

- **`S5a` 41 份历史已完成旧 spec（显式排除在途 `2026-12-17-unified-full-standard-and-anti-rot.md`，全部由 `W0-2` `git mv` 迁至 `docs/specs/archive/` 并保活正文）**：
  - `INV-S5-01`..`08`: `docs/specs/2026-09-22-apply-to-project.md`、`2026-09-22-design-control-gates.md`、`2026-09-23-two-segments-one-gate.md`、`2026-09-24-deliverable-scope.md`、`2026-09-24-doc-check-gate.md`、`2026-09-26-skill-md-slim.md`、`2026-09-28-review-comment-and-revision-card.md`、`2026-09-29-issue-status-labels.md` → `W0-2`（`UF-7`）
  - `INV-S5-09`..`20`: `docs/specs/2026-10-04-merged-spec-edit-gate.md`、`2026-10-04-skill-md-restructure.md`、`2026-10-06-close-on-release.md`、`2026-10-11-post-added-child-spec.md`、`2026-10-11-split-spec-dependency-gate.md`、`2026-10-15-done-criteria-and-longtail-closeout.md`、`2026-10-15-optional-memo-adoption-contract.md`、`2026-10-15-script-boundary-and-issue-close-semantics.md`、`2026-10-16-code-map-woven-into-flow.md`、`2026-10-16-executable-flow-and-adoption.md`、`2026-10-16-skill-md-restructure-appendix-draft.md`、`2026-10-16-skill-md-restructure-for-code-map.md` → `W0-2`（`UF-7`）
  - `INV-S5-21`..`32`: `docs/specs/2026-10-18-spec-sizing-and-split-choice.md`、`2026-10-21-open-passage-logo.md`、`2026-10-21-red-fold-logo.md`、`2026-10-24-phase-handoff-and-delegation.md`、`2026-10-25-explicit-merge-approval.md`、`2026-10-29-issue-type-labels.md`、`2026-11-03-one-path.md`、`2026-11-03-release-closed-loop.md`、`2026-11-03-spec-maturity.md`、`2026-11-05-spec-generation-wiring.md`、`2026-11-09-complete-issue-promotion.md`、`2026-11-11-branch-release-flow-drill.md` → `W0-2`（`UF-7`）
  - `INV-S5-33`..`41`: `docs/specs/2026-11-13-spec-flow-v2-master.md`、`2026-11-13-v2-b1-inventory-constitution.md`、`2026-11-13-v2-b2-stages-decisions.md`、`2026-11-13-v2-b3-playbooks-cases.md`、`2026-11-13-v2-b4-entry.md`、`2026-11-20-remove-external-clarification-skills.md`、`2026-11-26-anti-entropy-spec-governance.md`、`2026-11-26-behavioral-eval-harness.md`、`2026-11-27-rule-slimming-and-thin-check-change.md` → `W0-2`（`UF-7`）
- **`S5a` 12 份附件与历史审计/验证产物（全部归 `W0-2`）**：
  - `INV-S5-42`..`47`: `docs/specs/assets/{2026-10-21-open-passage-lockup-dark.svg,2026-10-21-open-passage-lockup-light.svg,2026-10-21-open-passage-logo-comparison.png,2026-10-21-open-passage-logo.svg,2026-10-21-red-fold-logo-comparison.png,2026-10-21-red-fold-logo.svg}` → `W0-2`（`git mv` 至 `docs/specs/archive/assets/`，保活 `2026-10-21-*.md` 相对链与 `INV-S4-06`）
  - `INV-S5-48`..`51`: `docs/rebuild/{coverage-audit.md,inventory.md,v1-drift.md,walkthroughs.md}` → `W0-2`（`git mv` 至 `docs/archive/v2-rebuild/`）
  - `INV-S5-52`..`53`: `docs/verification/{2026-11-09-issue-165-artifacts.json,2026-11-09-issue-165.md}` → `W0-2`（`git mv` 至 `docs/archive/v2-rebuild/`）
- **`S5b` 11 个非主 worktree（排除主检出与本设计 worktree）**：
  - `INV-S5-WT-01`..`09`（9 个已合并且干净 `merged=True, dirty=False`）：`spec-ui-handoff-and-spec-archive`、`task-d2-split-oneshot-structured-eval`、`task-fix-review-merge-auth-creep`、`task-issue-pr-sync-closure`、`task-l0-7-past-decision-derivation`、`task-parallel-split-and-anti-rot`、`task-split-mutex-and-tiered-budgets`、`task-wave0-parallel-split`、`task-wave0-supply-contract` → `W3-1`（须经独立 L0-1 清单确认后 `git worktree remove` + `git branch -d`）
  - `INV-S5-WT-10`..`11`（2 个未合并 `merged=False`）：`task-d2-split-and-oneshot-issues`（`task/d2-split-and-oneshot-issues`）、`task-ui-handoff-playbook`（`task/ui-handoff-playbook`） → `保留`（未合并，严禁擅删）
- **`S5c` 17 条远端/本地分支清理候选**：
  - `INV-S5-BR-01`..`16`（16 条已合并进 `origin/main` 远端分支）：`origin/issue/198`、`origin/issue/204`、`origin/spec/parent-issue-governance`、`origin/spec/ui-handoff-and-spec-archive`、`origin/task/anti-rot-and-d2-split-gate`、`origin/task/closeout-198-spec-archive`、`origin/task/closeout-204-spec-archive`、`origin/task/d2-split-oneshot-structured-eval`、`origin/task/design-worktree-isolation`、`origin/task/fix-review-merge-auth-creep`、`origin/task/issue-pr-sync-closure`、`origin/task/l0-7-past-decision-derivation`、`origin/task/parallel-split-and-anti-rot`、`origin/task/split-mutex-and-tiered-budgets`、`origin/task/wave0-parallel-split`、`origin/task/wave0-supply-contract` → `W3-1`（须与 `WT-01..09` 同入独立 L0-1 清单确认后 `git push origin --delete`）
  - `INV-S5-BR-17`（1 条无 worktree 未合并分支）：`fix/scope-list-no-merges`（含 `origin/fix/scope-list-no-merges`） → `保留`（未合并，不触碰）

---

## 六、并行波次切分表、Wave 0 供给清单与 D2 四项阻断自检

### 6.1 并行波次切分表（派生视图 · 严格按 `split-planning` §一–§三 展开）

| 子单 | 波次 | 盘点行回指（唯一归属） | 写入路径（真实路径 / glob，同波严格互斥） | 开工前置 | 合入前置 | 单内自足验收 |
|---|---|---|---|---|---|---|
| `W0-1` | Wave 0 | `INV-S2-01..05a`, `06a`, `07`, `08a` | `scripts/specflow_meta.py`, `scripts/check_docs.py`, `scripts/check-docs.sh`, `scripts/check-change.py`, `scripts/run-eval.py`, `scripts/test-check-docs.py`, `scripts/test-run-eval.py`, `scripts/test-check-change.py` | 本方案 PR D3 合并 | D4 独立选审与确认 | 现行目录布局下 `bash scripts/check-docs.sh`、`test-check-docs.py`、`test-run-eval.py`、`test-check-change.py`、`run-eval.py --validate` 全绿 + 导入验证 `specflow_meta` 全量导出符号 |
| `W0-2` | Wave 0 | `INV-S3-28a`, `INV-S4-06,09a`, `INV-S5-01..53` | `docs/specs/2026-09-*.md`, `docs/specs/2026-10-*.md`, `docs/specs/2026-11-*.md`, `docs/specs/archive/**`, `docs/specs/assets/**`, `docs/rebuild/**`, `docs/verification/**`, `docs/archive/v2-rebuild/**`, `docs/decisions/README.md`, `assets/logo/manifest.json`, `evals/README.md` | 本方案 PR D3 合并（零代码依赖，与 `W0-1` 同入 Wave 0 并行） | D4 选审与确认 | `docs/specs/` 顶层仅剩 `2026-12-17-*.md`；`assets/logo/manifest.json` 4 路径存在且 SHA 匹配；`evals/README.md:3` 与 `docs/decisions/README.md` 可达且无 `30-playbooks/adr.md` 引用；`bash scripts/check-docs.sh` 绿 |
| `W1-1` | Wave 1 | `INV-S1-01..32`, `INV-S2-06b,08b`, `INV-S3-07,08,12,13,15..24,26,27`, `INV-S4-01a,03..05,08,09b` | `SKILL.md`, `references/README.md`, `references/00-constitution.md`, `references/10-stages.md`, `references/15-records.md`, `references/20-decisions.md`, `references/25-standards/*.md`, `references/25-spec-governance.md`, `references/26-review-contract.md`, `references/30-playbooks/*.md`, `references/40-cases/{2026-09-11-criterion-sync,2026-09-26-rule-bloat,2026-10-06-long-tail-close,2026-10-15-adoption-contract,2026-10-17-code-map,2026-10-17-false-green,2026-11-03-release-unclear,2026-11-03-spec-order,2026-11-07-review-scope-explosion,2026-11-11-staging-drill}.md`, `references/50-adapters/README.md`, `references/v2/**`, `AGENTS.md`, `README.md`, `README.zh-CN.md`, `docs/decisions/2026-12-02-ui-handoff-and-spec-archive.md`, `docs/decisions/README.md`, `docs/changes/README.md`, `docs/changes/2026-12-17-unified-full-standard/manifest.json`, `scripts/specflow_meta.py`, `scripts/test-check-docs.py`, `evals/scenarios/{07,08,12,13,15,16,17,18,19,20,21,22,23,24,26,27}-*.json` | `W0-1` 与 `W0-2` 均合入 `main` | D4 选审、manifest 正式钉扎绿、双向挂载 | `bash scripts/check-docs.sh` 绿且必读核 `< 14,850` 字；`check-change.py` 正式模式绿；`run-eval.py --validate`、`test-check-docs.py`、`test-check-change.py`、`test-run-eval.py` 全绿；`references/v2/` 已删除 |
| `W1-2` | Wave 1 | `INV-S2-09..10` | `scripts/adopt.py`, `scripts/test-adopt.py` | `W0-1` 合入 `main` | D4 选审与确认 | `python3 scripts/test-adopt.py` 全绿（临时假仓 + mock `gh` 覆盖 4 档拓扑、`--check` 零写入零 Git 变更、软链拦截、5 选修折叠、`--migrate-labels` L0-1 隔离、离线降级） |
| `W2-1` | Wave 2 | `INV-S2-05b`, `INV-S3-14,28b,29a..c,30` | `evals/scenarios/07-review-scope-creep.json`, `evals/scenarios/13-base-spec-anti-entropy.json`, `evals/scenarios/14-as-built-sync-closeout.json`, `evals/scenarios/19-past-decision-derivation-boundary.json`, `evals/scenarios/28-full-standard-topology-and-anti-bloat.json`, `evals/README.md`, `scripts/test-run-eval.py` | `W1-1` 合入 `main`（已含 `W0-2`） | D4 选审与确认 | `python3 scripts/run-eval.py --validate` 与 `python3 scripts/test-run-eval.py` 全绿（含 `Eval 07` 夹具适配、`Eval 13`/`14`/`19` 既有纯文本测试替换、4 条迁移场景与 `Eval 28` 正反判别及去泄题断言） |
| `W3-1` | Wave 3（收口） | `INV-S3-31`, `INV-S4-01b`, `INV-S5-WT-01..09`, `INV-S5-BR-01..16` | `AGENTS.md`, `evals/baselines/2026-12-XX-full-standard.json`, `evals/baselines/2026-12-XX-full-standard.md`（另含独立 L0-1 批准后执行远端标签迁移与僵尸 worktree/分支释放） | `W1-1`、`W1-2`、`W2-1` 全合入 `main` | D4 + 独立 L0-1 迁标卡 + 独立 L0-1 清理卡 | `adopt.py --root . --check` 全绿；`bash scripts/check-docs.sh` 绿且除已冻结 `00-constitution.md` 存量 90% 提示外**零新增 `[黄]` 预警**（必读核 `< 14,850` 字 `< 90%`、基线欠账 = 0、活跃 `specs ≤ 1`）；`run-eval.py --grade` 零退化 |

> **父单 `#P` 收口归档**：上述 6 张子单全部关单后，由父单 `#P` 走独立 `task/` 收尾 PR 将本总纲 spec（`docs/specs/2026-12-17-unified-full-standard-and-anti-rot.md`）通过 `git mv` 迁入 `docs/specs/archive/` 并加历史快照头标（免 D3），同步保活父单依据与 `ADR-20261217` 关联链接。

### 6.2 Wave 0（`W0-1`）具名供给清单（按下游总消费一次冻齐）

1. **`scripts/specflow_meta.py` 冻结供给**：
   - `W1-1` 消费：`ALWAYS_READ_REFS`、`CORE_BUDGETS`、`STANDARDS_MAX_CHARS`、`PLAYBOOK_MAX_CHARS`、`OTHER_RULE_BUDGETS`、`MAX_VISIBLE_LINE`、`ALWAYS_READ_MAX`、`OWNER_CHECKS`、`OWNER_SECTION_GUARDS`、`EXTRA_DOC_FILES`、`TOP_REF_ENTRIES`、`DEFAULT_RULE_PATHS`、`DEFAULT_RULE_EXCLUDE`、`discover_active_rule_files`、`compute_rule_tree_fingerprint`；
   - `W1-2` 消费：`DELIVERY_TOPOLOGIES`、`TYPE_LABELS`、`STATUS_LABELS`、`STATUS_LABELS_BY_TOPOLOGY`、`LABEL_MIGRATION_MAP`；
   - `W0-1` 自身 `run-eval.py`、`check-change.py`、`check_docs.py` 与 `W2-1` 消费：`discover_active_rule_files`、`compute_rule_tree_fingerprint`、`EVAL_BASELINE_GAP_WARN`、`SPECS_BACKLOG_MAX_ACTIVE`。
2. **`scripts/check_docs.py` 与 `scripts/test-check-docs.py` 冻结供给**：
   - `W0-1` 合并时在现行 `references/` 结构下即可跑通全部规则检查与基线/specs 预警单测；
   - 冻结 `check_docs.py` 全部由 `specflow_meta.OWNER_SECTION_GUARDS` 驱动分段/围栏专检（严禁硬编码 `"references/26-review-contract.md"`），并冻结保留 `test-run-eval.py:204-214` 依赖的 4 行 stdout 兼容格式（确保 `W1-1` 不改动 `check_docs.py` 或 `test-run-eval.py` 即可单内闭环）；
   - `[黄]` 预警仅作观测提示，确保 `W0-1`、`W0-2`、`W1-1` 在基线尚未刷新前不会因历史基线差额而使 `check-docs.sh` 报红阻塞。

### 6.3 D2 四项阻断自检结果

1. **① 单归属唯一且双表一致**：`§五` 全部 `INV-*` 行均仅指 1 个唯一归属单（或显式 `不改动`/`保留`/`本方案PR已落`），零区间值；`W0-1`、`W0-2`、`W1-1`、`W1-2`、`W2-1`、`W3-1` 与 `§五` 100% 双向对账一致。
2. **② 同波次写入面真互斥**：Wave 0 并发两单（`W0-1` `scripts/*` vs `W0-2` `docs/*`+`assets/*`+`evals/README.md`）与 Wave 1 并发两单（`W1-1` 规则树+脚本切表+案例指针+Eval 路径+`AGENTS.md` 规矩+`ADR-20261202` 互链+`docs/decisions/README.md` 补链 vs `W1-2` `scripts/adopt.py`+`test-adopt.py`）真实文件路径集两两交集均为空（0 文件重叠）；`evals/README.md`、`AGENTS.md`、`docs/decisions/README.md`、`scripts/specflow_meta.py`、`scripts/test-check-docs.py`、`scripts/test-run-eval.py` 的跨波修改均通过前波合入前置实现严格纵向错波。
3. **③ Wave 0 底座供给完备**：`W0-1` 一次性提供 `specflow_meta.py` 全部 22 项导出符号与拆分后 3 个清晰单测入口，业务规则零提前掺杂，同时满足 `W1-1`、`W1-2`、`W2-1` 消费需要；`W0-2` 在 Wave 0 提前清淤 `docs/rebuild/` 与 `docs/verification/`，彻底扫清 `W1-1` `check-change.py` 并发阻断。
4. **④ 单内自足验收闭环**：Wave 0 两单零前置即独立证真；Wave 1 两单前置归零后各自仅凭本单写入路径 + `W0-1`/`W0-2` 冻结产出 + 临时假仓/mock/静态校验即可独立证真；`W2-1` 等 `W1-1` 合入后一次闭环；`W3-1` 归末波收口做全仓真模型基线与 L0-1 清单确认，无任何跨波半成品等待。

---

## 七、可推翻方案的业务例子（行为走查）

1. **例 1（下游老仓一键升级折叠：`staging` 线 + 旧 5 选修 + 旧标冲突）**：
   - **场景**：某外部项目 `AGENTS.md` 仍保留旧 `## 流程规矩` 指针、5 个 `## 已采用：...`（含指向旧 `references/30-playbooks/labels.md` 断链），且仓库有 `origin/staging` 分支、GitHub 挂着旧标 `待验收`、`enhancement` 与 `type:fix`。用户说「帮我只读体检一下 spec-flow 接入」。
   - **预期走法**：agent 跑 `python3 <central>/scripts/adopt.py --root . --check`（退出码 `1`，零文件修改、零 Git 变更），识别旧 5 选修段落、推荐 `delivery: staging` 及待迁标清单（`待验收→待验证`、`enhancement→feat`、`type:fix→bug`），只交付体检与拟写单块 9 行档案后结束（遵守 L0-2 与 `UF-2`）。用户批准更新与迁标后，agent 跑 `--apply --delivery staging --migrate-labels`，一键折叠 5 段旧节为单块 9 行档案、幂等补齐全 8 状态标与 8 类型标、保留同名自定义色值不覆盖，下游仓零脚本落地。
   - **推翻点**：若未授权即改写 `AGENTS.md`、或未加 `--migrate-labels` 就改名 `待验收`、或复制 `adopt.py` 进目标仓，方案即宣告失败。
2. **例 2（`none` 拓扑仓：5 行内部重构 vs 跨任务契约变更 vs 误删 tag）**：
   - **场景**：已接入 `delivery: none` 的工具仓遇到三件事——① 把内部私有辅助函数拆小（5 行重构）；② 新增全仓统一的跨服务幂等错误码格式；③ 协作者提议「反正我们是 `none` 拓扑没开 `release`，把上次打错的 `v0.1.0` tag 删了重打」。
   - **预期走法**：① 直接干走 `task/<slug>` + 一句计划说明 + 验证 + D4，**零 ADR、零三问、零 `待上线` 标签**；② 命中跨任务长期影响，自动写 `ADR` 并按 `none` 拓扑 5 阶段标推进；③ 即使 `delivery: none`，`release.md` §一的 5 条发布安全不变式依然全量激活，删除/移动 tag 命中 L0-1 红线立即停住摆确认卡（`UF-1`）。
   - **推翻点**：若因全量内置而在 5 行重构时强迫写 ADR、或因 `delivery: none` 而允许随意 `git tag -d v0.1.0`，方案即宣告失败。

---

## 八、行为边界、迁移、回滚与总验收标准

- **迁移与兼容性**：存量外部仓在显式要求「更新接入」前不强制修改其 `AGENTS.md`；执行升级时通过 `adopt.py` 一次性折叠旧 5 选修段落；本仓历史 41 份旧 spec、`docs/rebuild/`、`docs/verification/` 均通过 `git mv` 迁移并保留完整 Git 历史。
- **失败与回滚边界**：任一波次子单若在独立 worktree 内测试或校验失败，按 L0-4 停住上报并列选项，不自动回滚或跳过门禁；涉及 GitHub 标签迁移或僵尸工作区释放的不可逆操作（`W3-1`），必须获用户针对当次具体清单的明确 L0-1 批准，不得批量借名执行。
- **验收标准（`AC-1`–`AC-8`）**：
  - **`AC-1`（必读核瘦身与目录分层 · `UF-1`/`UF-3`/`UF-6`）**：`bash scripts/check-docs.sh` 退出码 `0`；必读核（`SKILL.md` 正文 + L0–L2）`< 14,850 / 16,500` 字（退出 90% 预警）；L0 `00-constitution.md` 8 条铁律条文与语义零改动（仅第 41 行相对路径指针更新）；`25-standards/` 9 份（含合并后的 `release.md`）与 `30-playbooks/` 4 份各守分层上限，单行 `≤ 220` 字；`references/v2/` 已删除。
  - **`AC-2`（替换式变更与零旧词残留 · `UF-1`/`UF-9`）**：`python3 scripts/check-change.py --manifest docs/changes/2026-12-17-unified-full-standard/manifest.json --base <base> --head <head>` 正式模式退出码 `0`（`rebuild.triggered == true`），活跃规则面对旧 5 选修、旧路径与 `TRANSITION_STUBS` 零未授权残留；`README.md` / `README.zh-CN.md` / `docs/changes/README.md` 同步绿。
  - **`AC-3`（跨仓便携接入工具 · `UF-2`）**：`python3 scripts/test-adopt.py` 退出码 `0`；覆盖 `--check` 严格只读 0 写入、4 档拓扑、软链出仓拦截、末行换行、旧 5 选修折叠、不覆盖同名标与 `--migrate-labels` L0-1 隔离；目标测试假仓零新增脚本。
  - **`AC-4`（按拓扑精准建标 · `UF-2`/`UF-5`）**：`adopt.py` 对 `none`/`mainline`/`three-tier`/`staging` 分别精准创建 `8+5` / `8+7` / `8+8` / `8+8` 个类型与阶段标签，升级拓扑可幂等补建。
  - **`AC-5`（脚本解耦与机械化防腐 · `UF-3`/`UF-6`）**：`scripts/test-check-docs.py`、`scripts/test-check-change.py`、`scripts/test-run-eval.py` 全部退出码 `0`；`specflow_meta` 为 4 个脚本唯一元数据真身；`check_docs.py` 在构造基线欠账 `≥ 5` 与活跃 `docs/specs/ > 3` 夹具时准确打印 `[黄]` 预警而不置红退出。
  - **`AC-6`（Eval 结构化升级与全套真模型基线 · `UF-4`/`UF-8`）**：`python3 scripts/run-eval.py --validate` 退出码 `0`；`07`/`13`/`14`/`19` 与 `28` 均采用 `require_output_json` 且去泄题；收口跑完 28 条真模型基线至 `evals/baselines/` 且 `regressions == []`。
  - **`AC-7`（本仓清淤与样板收口 · `UF-5`/`UF-7`）**：活跃 `docs/specs/` 在本父单收口归档前仅剩本专项 1 份，历史 41 份 spec 与 6 份附件落入 `docs/specs/archive/`、`assets/logo/manifest.json` 4 路径可达且 SHA 匹配、`docs/rebuild/` 与 `docs/verification/` 迁入 `docs/archive/v2-rebuild/`、`docs/decisions/README.md` 索引齐全；`python3 scripts/adopt.py --root . --check` 退出码 `0` 且 `bash scripts/check-docs.sh` 除已冻结 L0 `00-constitution.md` 存量 90% 提示外零新增 `[黄]` 预警；9 个已合并 worktree 与 16 条已合并远端分支仅在获 L0-1 批准后释放，未合并分支完好保留。
  - **`AC-8`（双语与零断链 · `UF-1`/`UF-9`）**：双语 `README` 节标记一一对应并点到全部顶层入口，全仓相对链接与精确 `#锚点` 100% 可达。
