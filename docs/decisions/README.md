# 架构决策记录（ADR）索引

本目录存放 `spec-flow` 跨任务长期架构决策记录（ADR）与历史提案索引；以下列出全部 ADR 的当前状态与取代口径。

## ADR 清单

| 日期 | 文件 / ID | 状态 | 口径说明 |
|---|---|---|---|
| 2026-12-25 | [2026-12-25-unified-review-engine-and-slim-delivery.md](2026-12-25-unified-review-engine-and-slim-delivery.md)（`ADR-20261225-unified-review-engine-and-slim-delivery`） | 生效中 | 统一审核前置引擎（`review-prep.py`）+ 可配置风险触发（最高风险优先 + Fail-Closed）+ 三块极简实锤报告、入口一刀切与直接干 5 行变更卡、方案寻优（`1–2` 分身追上限）与 D2 审核解耦、拆单举证倒置（默认 `N=1` 零举证、`N≥2` 过拆单三问）、原子工作单元并发（`wave-ready.py --max-in-flight` + PR 审单组）与跨 Harness 禁 `Bash(sleep)` 轮询；部分取代下方 3 份既有 ADR 对应条款 |
| 2026-12-22 | [2026-12-22-hive-v3-jit-and-native-graph.md](2026-12-22-hive-v3-jit-and-native-graph.md)（`ADR-20261222-hive-v3-jit-and-native-graph`） | 生效中（部分取代） | Hive Mind v3 二次大减法：JIT 指针裁决 + 自动 worktree `--cwd` + 纯 Markdown 直答 + 零本地信箱、GitHub 原生 `subIssues`/`blockedBy` 与 PR 元数据真相源、单内自治/跨单隔离、极轻主控、1 审 1 新分身与 R2 早熔断持续有效；`JN-4` 三轴风险选档/纯文档表格式/审前打包及 `JN-6` `wave-ready.py` 并发槽位与行数上限条款已由 `ADR-20261225-unified-review-engine-and-slim-delivery` 部分取代 |
| 2026-12-21 | [2026-12-21-hive-v3-streamline-and-wave-dag.md](2026-12-21-hive-v3-streamline-and-wave-dag.md)（`ADR-20261221-hive-v3-streamline`） | 生效中（部分取代） | 交付期 Hive Mind 减法松绑：`L0-7` 宪章内裁决官按治本最优解拍板例外、Park-and-Drain、工蜂直连裁决官与极轻主控持续有效；1 页备忘录、`wave-dag` YAML、`mode` 枚举与 `exit 3` 条款已由 `ADR-20261222-hive-v3-jit-and-native-graph` 部分取代 |
| 2026-12-21 | [2026-12-21-stateless-hive-delivery.md](2026-12-21-stateless-hive-delivery.md)（`ADR-20261221-stateless-hive-delivery`） | 生效中（部分取代） | 无状态真托管交付期 Hive Mind：零本地状态机与 Git + GitHub 唯一真相源持续有效；R2/R3 升重审与默认喂料已由 `ADR-20261221-hive-v3-streamline` 部分取代，`--json-schema`/`exit 3`/20KB 预装与 `codex --session` 锁条款已由 `ADR-20261222-hive-v3-jit-and-native-graph` 部分取代，`SH-2.3` 局部重画默认 `light` 条款已由 `ADR-20261225-unified-review-engine-and-slim-delivery` 部分取代 |
| 2026-12-21 | [2026-12-21-hive-delivery-and-thin-control-plane.md](2026-12-21-hive-delivery-and-thin-control-plane.md)（`ADR-20261221`） | 生效中（部分取代） | 交付期 Hive Mind 显式《交付宪章》、《L0-5》单一例外、5 根核心骨头与裁决官三硬禁令持续有效；状态机与带外恢复由 `ADR-20261221-stateless-hive-delivery` 部分取代，单写者黑板/机检红线标记由 `ADR-20261222-hive-v3-jit-and-native-graph` 部分取代 |
| 2026-12-18 | [2026-12-18-hive-mind-and-role-context-isolation.md](2026-12-18-hive-mind-and-role-context-isolation.md)（`ADR-20261218`） | 生效中（部分取代） | Hive Mind 方案期蜂群盲审打靶、三角色/两阶段上下文隔离与核心减负；`25-standards/` 构成与正式审核条款由 `ADR-20261221` 部分取代，`HM-3.2`/`HM-4.1`–`HM-4.3` 单写者与双向挂载守卫词已由 `ADR-20261222-hive-v3-jit-and-native-graph` 部分取代，`HM-2` 编组与合规检查重叠条款已由 `ADR-20261225-unified-review-engine-and-slim-delivery` 部分取代 |
| 2026-12-17 | [2026-12-17-unified-full-standard-and-anti-rot.md](2026-12-17-unified-full-standard-and-anti-rot.md)（`ADR-20261217`） | 生效中（部分取代） | 废除 5 项选修开关、全量内置规范与 4 档交付拓扑；部分取代 `ADR-20261202`；`25-standards/` 构成、无角色隔离与补丁词门禁条款已由 `ADR-20261218` 部分取代 |
| 2026-12-02 | [2026-12-02-ui-handoff-and-spec-archive.md](2026-12-02-ui-handoff-and-spec-archive.md)（`ADR-20261202`） | 生效中（部分取代） | `UH-1`–`UH-3` 持续有效；选修边界与存量不归档条款已由 `ADR-20261217` 部分取代 |
| 2026-11-05 | [2026-11-05-delegate-spec-generation.md](2026-11-05-delegate-spec-generation.md)（`ADR-20261105`） | 已废止 / 未实施 | 已被 `2026-11-20` 取消外部澄清依赖方案替代；保留历史原正文零改写 |

## 新增指引

- **触发条件**：仅当用户明确拍板（未拍板候选须先发选项卡确认）且命中跨任务长期影响时新增 ADR：① 影响其他 issue、spec 或 worktree；② 改变对外接口、数据结构、组件边界、安全、部署或长期约束；③ 明确否决未来易再提的合理方案；④ 取代或修改既有 ADR。可实测事实、局部实现、普通重构、进度与临时排障不写 ADR。
- **基本规范**：文件命名为 `YYYY-MM-DD-<slug>.md`（ID 默认 `ADR-YYYYMMDD-<slug>`），必须包含背景、决定正文、备选方案与接受代价、重开条件及状态（`生效中` / `已被取代` / `已废止`）。发生取代时新建 ADR 并在两端互链，旧 ADR 历史原正文保持零改写（详细规范见 [ADR 规范](../../references/25-standards/adr.md)）。
