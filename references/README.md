# spec-flow 目录导航

- **唯一入口**：[SKILL.md](../SKILL.md)（启动、运行循环、5 场景路由矩阵、异常协议）。
- **读序**：L0 → L1 → L2 每次必读；`25-standards/` 与 `30-playbooks/` 按场景必读或按需读；L4 异常时查。

## 文件地图

| 层 | 文件 / 目录 | 唯一职责 | 何时读 |
|---|---|---|---|
| 入口 | [SKILL.md](../SKILL.md) | 启动、运行循环、路由矩阵与异常协议 | 每次先读 |
| L0 | [00-constitution.md](00-constitution.md) | 8 条铁律（用户按 L0-8 改，最高优先） | 每次先读；不可逆重读 L0-1 |
| L1 | [10-stages.md](10-stages.md) | 4 段完成、工作区/交付前置与 `delivery` 路由 | 每次先读；出段核对 |
| L1 | [15-records.md](15-records.md) | 15 类记录、PR 双向挂载、4 载体、关单与例外 | 每次先读；开/合 PR 与关单 |
| L2 | [20-decisions.md](20-decisions.md) | D0–D7 硬闸、卡片契约与标签确认 | 每次先读；硬闸对照 |
| 领域规范 | [25-standards/](25-standards/) | 9 份领域硬规范唯一正文（全量内置） | 开 spec/派审/替换/多单/发版/UI/ADR |
| 操作走法 | [30-playbooks/](30-playbooks/) | 4 份纯参考走法（示例非必须） | 开 spec/直接干/续 issue/建 worktree |
| L4 | [40-cases/INDEX.md](40-cases/INDEX.md) | 27 条案例（只叙述提议，非授权） | 异常或无落点 |
| 接入 | [50-adapters/README.md](50-adapters/README.md) | 只指向式接入、单块 9 行档案与 `adopt.py` 用法 | 接入或升级 |

## 每层边界

- **L0 铁律**上限 8 条且最高优先；**L1** 定完成与留证（除 manifest 外不新建台账）；**L2** 定 D0–D7 硬闸（自判细节不进目录）。
- **`25-standards/`（9 份）**：`spec-governance`、`review-contract`、`adr`、`labels`、`release`（含原应急与发布术语/三判据）、`split-planning`、`parent-issue`、`ui-handoff`、`change-protocol`，各为其领域规范唯一正文。
- **`30-playbooks/`（4 份）**：`new-spec`、`direct`、`issue`、`worktree`，全部标「示例非必须」，走法非定序、不增 D。
- **L4 案例**只叙述与提议、非授权；v1 历史文档已归档 `docs/archive/v1/`。
