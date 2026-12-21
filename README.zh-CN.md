<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo/spec-flow-lockup-dark.svg">
    <img alt="spec-flow" src="assets/logo/spec-flow-lockup.svg" width="480">
  </picture>
</p>

**给 AI 编码 agent 用的决策环境——不是流程编译器。** 先谈清目标、范围和验收，再按明确委托实现与交付；硬闸严格，闸内路径灵活。

规则树仍是纯 Markdown，供 agent 直接读取，并配一份可选的本地极薄确定性控制面脚本（`scripts/hive.py`），无后台守护进程或常驻服务。开 spec 路径保留获批规格、执行 issue 与可追溯来源；直接干跳过方案期，但不免独立 worktree、验收与合并闸。代码地图默认停用，影响判断靠源码、真实 diff 与相关测试。

[`SKILL.md`](SKILL.md) 是唯一入口（正文 ≤ 2,600 字）并设角色短路守卫，背后是极简的必读内核（L0–L2，总上限 ≤ 16,500 字且 L0 严控）、`references/25-standards/` 下 11 份领域硬规范（单份 ≤ 5,000 字，含 `references/25-standards/hive-critique.md` 与 `references/25-standards/hive-delivery.md`）、4 份参考 Playbook（单份 ≤ 3,000 字）与 29 条案例库。[`scripts/check-docs.sh`](scripts/check-docs.sh) 守卫分层预算（含 90% 预警、Eval 基线欠账与活跃规格滞留预警）、单行长度上限、链接 / 锚点可达性与双语 README 同步。已废弃的 v1 文档归档于 `docs/archive/v1/`。

[English](README.md) · **中文**

<!-- s:shape -->
## 用起来是什么样

同一句“给个人资料页加头像上传”，没有共识时 agent 可能直接交来你没要的数据库表和自定上限。

`spec-flow` 先核现有事实，只把影响范围、验收或授权的缺口交给你选。边界清晰的小改一句话说明改动面后即可直接干；复杂需求先按项目事实澄清，记录决定与可核来源。

需要规格时，D1 先亮清硬前提，再主笔初稿并经零历史上下文盲审打靶收敛；骨架、设计对照和终稿沿用同一份文件与同一个 PR。有页面等你的设计稿，无页面用可判对错的输入输出与能推翻方案的业务例子核对。审核档位、修订范围、合并与实施委托各自独立确认。

<!-- s:problem -->
## 它解决什么

失误常在接缝：需求没对齐、多人撞车认领同号任务、审核被当成合并同意、同一决定在多份文档里互相打架，或代码刚合并就漏掉文档与部署宣称完成。

解法不是让每一步更啰嗦，而是让每条规则、决定、交付物与证据**各有唯一 owner**：查得清的事实先查，只在用户必须拍板的硬闸停下。

<!-- s:scars -->
## 这些规矩是从哪来的

真实事故保存在 [`references/40-cases/`](references/40-cases/)（只叙述与提议，本身不构成授权）：

- **判据漂移**：IDC 判据扩成 CIDR ∪ ASN，实现与父文档却停在旧口径 → 单一 owner 替换式变更与双扫描。
- **并发认领**：两个 agent 都把 `open` issue 当无人认领 → 真实认领锁是 Git 建出独立 `issue/<N>` worktree。
- **审核范围扩散**：连续六轮审核不断加规则导致互殴 → 成因分类、「能不能不修 / 砍路径」与 R1–R3 轮次上限。
- **改已合并 spec**：17 个提交反复改已合并规格正文 → 合并即冻结，范围变化走 D3 新开 spec。
- **无委托开工**：spec 刚合就自动动手写代码 → 明确的 D0 实施委托闸。

<!-- s:what -->
## 它怎么解决

对外仍是**两段主线**（方案期与实施期），对内按**四层清晰组织**：

- **每次必读内核与三角色上下文隔离**：L0 铁律（8 条）→ L1 阶段合同与记录（4 段完成条件、反熵增三问与竣工回写、连续 4 节 / 4 种载体）→ L2 决策目录（D0–D7 硬闸 + 交互卡片契约）。顶部短路守卫隔离 `Orchestrator`、只读 `Critic` 与 `Execution Worker` 上下文，施工工蜂 100% 不加载设计期元治理。
- **领域硬规范（`references/25-standards/`）**：全量内置 11 份唯一正文规范（`spec-governance`、`hive-critique`、`hive-delivery`、`review-contract`、`adr`、`labels`、`release`、`split-planning`、`parent-issue`、`ui-handoff`、`change-protocol`，详见 [`references/25-standards/hive-critique.md`](references/25-standards/hive-critique.md) 与 [`references/25-standards/hive-delivery.md`](references/25-standards/hive-delivery.md)），按客观事实与项目 `delivery` 拓扑触发。
- **参考 Playbook 与案例**：[`references/30-playbooks/`](references/30-playbooks/) 下 4 份纯操作走法（`new-spec`、`direct`、`issue`、`worktree`）与 [`references/40-cases/`](references/40-cases/) 下 29 条案例。

完整文件地图见 [`references/README.md`](references/README.md)。

<!-- s:self-review -->
## 唯一值得直接拿走的一条：分身不是第二个人

agent 派出的子 agent 仍是它自己的执行分身。换模型、名字或 prompt 不会自动变成独立意见；自测和草拟也不能冒充审核。

D2 确认前，作者可按 [`references/25-standards/hive-critique.md`](references/25-standards/hive-critique.md) 派出零历史上下文、只读 `Critic` 分身对初稿进行盲审打靶，并收敛至三出口（本期改 / 砍或简 / 暂不做并写清阈值）。**草稿期蜂群打靶属于自驱提质，绝不冒充或替代 D2/D4 正式独立审核，且 0 占用 `R1–R3` 轮次**。

每份交付审不审、审哪档由用户当场选（不审 / 轻审 / 重审 / 重审+变异）。真正需要另一方裁决时，材料备好后停等指定方。Markdown 规则不等于平台权限隔离。

<!-- s:smooth -->
## 为什么它不累赘

必要决定优先用客户端阻塞式选项卡（无或仅异步工具时正文附等价文字选项），给出事实、差别与推荐。只有 D0–D7 八类固定决策加上 L0-1 不可逆动作与 L0-7 真实承重缺口会停住 agent；可从现行已拍板来源唯一推导的派生结论明示来源直落不重问，非承重写法由 agent 自主决定并报告。

全套规范全量内置生效，不再依赖零散开关，仅由客观事实与项目声明的 4 档 `delivery` 拓扑（`none` / `mainline` / `three-tier` / `staging`）驱动触发。开 spec 统一从单一精简底座起步（4 列简版决定表 + 反熵增三问），重型治理只按客观事实按需激活；直接干纯内部小改零额外文书税，仅改变对外可见行为、命令、架构、接口或 README 时同步现状文档。

<!-- s:longrun -->
## 它凭什么扛得住长活

四种明确载体把状态留在仓库而非聊天记忆里：Git 持有认领锁（`issue/<N>` worktree）；原 issue 交接区记录当前阶段与全部合入 PR 来源；冻结 spec 锁定获批范围；只追加记录保存 D0–D7 拍板。多单并行时由唯一统筹者（single-writer）同步父单黑板与子单交接区（支持 D0 Wave 级多选派工），实施工蜂仅在各自路径隔离施工。

<!-- s:limits -->
## 它不做什么

- 不运行后台调度守护进程、不自动续跑，也不提供平台级权限隔离（交付期 Hive Mind 仅在用户显式签署宪章后搭配可选本地极薄脚本 `scripts/hive.py` 使用）。
- 不保证永不出错；完成意味着约定交付存在、必要检查通过、无已知阻断且证据可核。
- 不把实现合并、标签或 tag 等同于线上部署验证成功。
- 不静默安装外部技能、建长期分支、造 CI/Hook 或发布平台；issue/PR 流程假定 GitHub。

<!-- s:install -->
## 装

```bash
git clone https://github.com/nano-sun99/spec-flow.git ~/.claude/skills/spec-flow
```

也可 clone 到工作目录再软链进客户端技能目录。`spec-flow` 用客户端自带选项卡或文字选项自主完成需求澄清，不依赖任何外部澄清技能。项目接入见 [`references/50-adapters/README.md`](references/50-adapters/README.md)。

<!-- s:usage -->
## 怎么用

描述需求或点名 `spec-flow`；实施既有单直接说“做 `#12`”。委托证据与交互卡片口径见 [`references/20-decisions.md`](references/20-decisions.md)。

说“把 spec-flow 应用到本项目”接入，说“更新本项目的 spec-flow 接入”将旧分节一键折叠升级。接入通过中央便携工具 `scripts/adopt.py` 仅向 `AGENTS.md` 写入单块 9 行只指向式档案（`CLAUDE.md` 导入 `@AGENTS.md`），绝不向目标仓复制流程正文或脚本。

全仓规范按项目声明的 `delivery` 拓扑（`none` / `mainline` / `three-tier` / `staging`）统一生效：8 个类型标全仓通用，阶段标按拓扑精准匹配子集，ADR 与页面交接按客观条件自动触发，发布安全不变式永久有效。

<!-- s:evidence -->
## 本仓自己就是样板

规格、变更清单、行为评测、案例与校验脚本均留在本仓。静态绿是必要条件，不代替客户端或生产实测：`scripts/check-docs.sh`（由 `scripts/check_docs.py` 与 `scripts/specflow_meta.py` 驱动）守卫预算、单行长度、链接锚点、双语同步、Eval 基线欠账与活跃规格滞留；`scripts/check-change.py` 支持本仓与外部项目（`--root <project>`）的替换式变更校验；`scripts/adopt.py` 提供跨仓只指向式接入与按拓扑建标；`evals/` 与 `scripts/run-eval.py` 提供 CLI 无关的行为级护栏与反膨胀回归评测。

<!-- s:docs -->
## 文件

| 文件 / 目录 | 职责 |
|---|---|
| `SKILL.md` | 唯一入口、角色短路守卫、运行循环、路由矩阵与异常协议 |
| `AGENTS.md`、`CLAUDE.md` | 本仓维护规矩；`CLAUDE.md` 导入 `AGENTS.md` |
| `references/README.md` | 四层结构、角色边界与阅读顺序地图 |
| `references/00-constitution.md` | L0：8 条铁律（仅用户按 L0-8 修改） |
| `references/10-stages.md` | L1：4 段阶段合同、核心术语与工作区/交付前置 |
| `references/15-records.md` | L1：连续 4 节 / 4 种载体、D0–D7 留痕、PR 双向挂载、替换载体处置与关单/观察式例外 |
| `references/20-decisions.md` | L2：D0–D7 硬闸（含 Wave 多选派工）、交互卡片契约与标签确认 |
| `references/25-standards/` | 11 份领域硬规范唯一正文（`spec-governance`、`hive-critique`、`hive-delivery`、`review-contract`、`adr`、`labels`、`release`、`split-planning`、`parent-issue`、`ui-handoff`、`change-protocol`） |
| `references/30-playbooks/` | 4 份纯参考操作走法（`new-spec`、`direct`、`issue`、`worktree`） |
| `references/40-cases/` | L4：29 条事故与演练案例（叙述 + 提议，不是授权） |
| `references/50-adapters/` | 自足的只指向式项目接入契约、单块 9 行档案模板与 `adopt.py` 用法 |
| `evals/` | 行为级 Eval 回归套件（`evals/README.md`、自足 JSON `scenarios/` 与脱敏 `baselines/`） |
| `docs/archive/v1/` | 已废弃的 v1 文档与冻结的 `rationale.md`（历史档案） |
| `docs/maintainer-notes.md` | 本机软链接线与仓库历史 |
| `scripts/specflow_meta.py` | 交付拓扑、标签、分层预算、owner 与规则树发现单一事实源 |
| `scripts/check-docs.sh` | 转发 `scripts/check_docs.py` 守卫分层预算、90%/欠账/滞留预警、链接锚点与双语同步 |
| `scripts/check-change.py` | 跨项目 v2 薄声明 + 自动扫 diff 替换式变更校验器（`schema: 2`、`--root`、`--draft`、manifest-only 尾钉扎） |
| `scripts/run-eval.py` | CLI 无关行为级 Eval Runner（`--validate`、`--materialize`、`--run`、`--grade`、`--baseline`） |
| `scripts/hive.py` | 可选本地零依赖极薄控制面脚本（6 条原子原语、无守护进程、宪章租约与停机锁） |

README 是介绍，实际执行请从 `SKILL.md` 进入各唯一正文 owner。

<!-- s:contributing -->
## 参与

开 issue 或 PR。每条规则保持单一 owner，新教训记入 `references/40-cases/`，替换式变更跑 `scripts/check-change.py`，两份 README 同批同步并通过 `bash scripts/check-docs.sh`。

<!-- s:license -->
## 许可

MIT，见 [LICENSE](LICENSE)。
