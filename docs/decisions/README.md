# 架构决策记录（ADR）索引

本目录存放 `spec-flow` 跨任务长期架构决策记录（ADR）与历史提案索引；以下列出全部 ADR 的当前状态与取代口径。

## ADR 清单

| 日期 | 文件 / ID | 状态 | 口径说明 |
|---|---|---|---|
| 2026-12-21 | [2026-12-21-hive-v3-streamline-and-wave-dag.md](2026-12-21-hive-v3-streamline-and-wave-dag.md)（`ADR-20261221-hive-v3-streamline`） | 生效中 | 交付期 Hive Mind 减法松绑：`L0-7` 宪章内裁决官按治本最优解拍板例外、1 页《原设计意图备忘录》+ 无状态干净裁决与工蜂直连、极轻主控 + Park-and-Drain + 父/单单统一、R2/R3 复核默认 `light`、父单 `wave-dag` + `scripts/wave-ready.py` 与 `contract_mock` 防假停工；部分取代 `ADR-20261221-stateless-hive-delivery` 对应条款 |
| 2026-12-21 | [2026-12-21-stateless-hive-delivery.md](2026-12-21-stateless-hive-delivery.md)（`ADR-20261221-stateless-hive-delivery`） | 生效中（部分取代） | 无状态真托管交付期 Hive Mind：废除本地黑板与 `scripts/hive.py`，唯一真相源回归 Git + GitHub，保留 `scripts/consult-arbiter.py`（≤450 行）与有界裁决官内部闭环；R2/R3 升重审边界、唯一脚本口径与默认 diff 喂料已由 `ADR-20261221-hive-v3-streamline` 部分取代 |
| 2026-12-21 | [2026-12-21-hive-delivery-and-thin-control-plane.md](2026-12-21-hive-delivery-and-thin-control-plane.md)（`ADR-20261221`） | 生效中（部分取代） | 交付期 Hive Mind 显式《交付宪章》、《L0-5》单一例外、5 根核心骨头与裁决官三硬禁令持续有效；`scripts/hive.py` 状态机、带外恢复、控制面锁与 R3 无条件叫人等条款已由 `ADR-20261221-stateless-hive-delivery` 部分取代 |
| 2026-12-18 | [2026-12-18-hive-mind-and-role-context-isolation.md](2026-12-18-hive-mind-and-role-context-isolation.md)（`ADR-20261218`） | 生效中（部分取代） | Hive Mind 方案期蜂群盲审打靶、三角色/两阶段上下文隔离与核心减负；部分取代 `ADR-20261217` 对应条款；`25-standards/` 固定构成、`00-constitution.md` 零改动与正式审核不动条款已由 `ADR-20261221` 部分取代 |
| 2026-12-17 | [2026-12-17-unified-full-standard-and-anti-rot.md](2026-12-17-unified-full-standard-and-anti-rot.md)（`ADR-20261217`） | 生效中（部分取代） | 废除 5 项选修开关、全量内置规范与 4 档交付拓扑；部分取代 `ADR-20261202`；`25-standards/` 构成、无角色隔离与补丁词门禁条款已由 `ADR-20261218` 部分取代 |
| 2026-12-02 | [2026-12-02-ui-handoff-and-spec-archive.md](2026-12-02-ui-handoff-and-spec-archive.md)（`ADR-20261202`） | 生效中（部分取代） | `UH-1`–`UH-3` 持续有效；选修边界与存量不归档条款已由 `ADR-20261217` 部分取代 |
| 2026-11-05 | [2026-11-05-delegate-spec-generation.md](2026-11-05-delegate-spec-generation.md)（`ADR-20261105`） | 已废止 / 未实施 | 已被 `2026-11-20` 取消外部澄清依赖方案替代；保留历史原正文零改写 |

## 新增指引

- **触发条件**：仅当用户明确拍板（未拍板候选须先发选项卡确认）且命中跨任务长期影响时新增 ADR：① 影响其他 issue、spec 或 worktree；② 改变对外接口、数据结构、组件边界、安全、部署或长期约束；③ 明确否决未来易再提的合理方案；④ 取代或修改既有 ADR。可实测事实、局部实现、普通重构、进度与临时排障不写 ADR。
- **基本规范**：文件命名为 `YYYY-MM-DD-<slug>.md`（ID 默认 `ADR-YYYYMMDD-<slug>`），必须包含背景、决定正文、备选方案与接受代价、重开条件及状态（`生效中` / `已被取代` / `已废止`）。发生取代时新建 ADR 并在两端互链，旧 ADR 历史原正文保持零改写（详细规范见 [ADR 规范](../../references/25-standards/adr.md)）。
