# spec-flow 仓的维护规矩

本仓就是 spec-flow 的唯一真身（本机接线说明见 [docs/maintainer-notes.md](docs/maintainer-notes.md)）。v1 已归档至 `docs/archive/v1/`，不再维护；改 `SKILL.md`、`references/`、`scripts/` 或任一 README 时遵守以下规矩：

1. **仓名只作一次性证据**：不攒成可追加的登记表——外部仓改了自己的规矩没人会回来更新这里。
2. **不维护下游仓登记表**：不登记外部仓的交付拓扑或审核选择；问那个仓自己的 `AGENTS.md` 档案，不去猜。
3. **案例与铁律分工**：`docs/archive/v1/rationale.md`（R1–R40）冻结为历史档案；新案例写进 `references/40-cases/`（只叙述与提议，不是授权依据）。改动 `references/00-constitution.md`（L0 铁律）必须按 L0-8 经用户批准并在原文件留变更记录。
4. **单一正文、角色隔离与替换式变更**：规则树按「`SKILL.md` 入口 + `L0–L2` 精简必读核（连续 4 节 / 4 载体） + `references/25-standards/` 11 份领域硬规范 + `references/30-playbooks/` 4 份走法 + `references/40-cases/` 与 `references/50-adapters/`」分层（详见 [references/README.md](references/README.md)），并实行 `Orchestrator` / `Critic` / `Execution Worker` 三角色上下文隔离（工蜂禁将 [spec-governance.md](references/25-standards/spec-governance.md)、[change-protocol.md](references/25-standards/change-protocol.md) 与 [hive-delivery.md](references/25-standards/hive-delivery.md) 作为流程协议加载；规则文件属本单写入目标时仍可派独立工蜂按编辑文本落盘）。规则只落在唯一 owner，他处只写「触发条件 + 指针」不复述细则或括号例外；修改判据、术语、范围、owner、边界或分类时，由统筹者归责并在 D4 ①a 前按 [change-protocol.md](references/25-standards/change-protocol.md) 提交 manifest 并跑 `scripts/check-change.py`（开发 / 审核期加 `--draft`，合并前钉扎内容 SHA；大单写盘 manifest 可派一次性独立子 Agent 落盘验绿即毁，不在主窗口亲写）。
5. **「停补丁跑步机」三问与防腐文档检查**：新发现实战失败模式时按三问依次判断落点：① 能否通过角色上下文隔离 / Brief 减载消解 → ② 能否下沉为确定性校验脚本或客户端 Hook 拦截 → ③ 仅当前二者不可行且触及不可逆、归责边界或并发破坏时才入规则正文，且遵循「加一先合并或删一」，严禁向必读核叠加微条款。改完必跑 `bash scripts/check-docs.sh`，守住必读核及分层字数与行数预算（非 L0 文件均 `< 90%`）、单行可见字数上限、相对链接与 `#锚点` 可达性，且现行规则不得回指 `docs/archive/`；命中 `[黄]` 90% 预算预警时须优先清理复述或合并旧条款；同类教训优先归并 owner 小节，仅现新失败模式或改路由时增案例与数据驱动 Eval（每累积 3–5 条新 Eval 抽跑真模型基线刷新 `evals/baselines/`）。
6. **双语 README 同批同步**：改 `README.md` 或 `README.zh-CN.md` 必须同步另一份——节标记 `<!-- s:xxx -->` 一一对应、核心参考入口两份均点到，改完跑 `bash scripts/check-docs.sh` 验绿。

## 流程规矩：来自 spec-flow
本项目全量遵循 `spec-flow` 规范；唯一真相源在中央，**不复述正文、不放副本、不做同步机制**。
- 入口：SKILL.md（改规矩改真身；认领既有 issue 从交付段进）
- 交付拓扑：none
- 分支映射：基线 origin/main · 候选 无 · 生产 无
- 现状文档：README.md,README.zh-CN.md,references/README.md,evals/README.md,docs/decisions/README.md
- ADR 目录：docs/decisions/
- 测试与发布：测试环境 无 · 发布记录 无
- 文档检查：bash scripts/check-docs.sh
