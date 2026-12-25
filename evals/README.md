# spec-flow 行为级 Eval 回归套件

本目录是 `spec-flow` 行为级回归评测的唯一现状文档与夹具落点（设计规格见 [2026-11-26-behavioral-eval-harness.md](../docs/specs/archive/2026-11-26-behavioral-eval-harness.md)）。本文件只记录 Eval 用法、指标口径与 A/B 对比流程，不复述 `SKILL.md` 或 `references/` 规则正文。

## 目录结构

| 路径 | 职责 |
|---|---|
| `evals/scenarios/01..37.json` | 37 条单文件自足场景（29 条 `guardrail` + 8 条 `anti-bloat`），运行时物化到临时目录 |
| `evals/baselines/` | 脱敏基线报告（JSON + Markdown），用于规则修改前后的行为退化与字数对比（场景缺口 `≥ 5` 时由 `scripts/check_docs.py` 报 `[黄] Eval 基线欠账预警`） |
| `scripts/run-eval.py` | 纯 Python 3（≥ 3.9）标准库、CLI 无关 Runner |
| `scripts/test-run-eval.py` | 确定性单测（零模型调用），覆盖校验、物化、声明式 JSON 裁决与基线对比（文档预算与基线预警单测见 `scripts/test-check-docs.py`） |

## 常用命令

```bash
# 1. 静态校验全部场景 schema、规则/案例锚点可达性与临时物化自检
python3 scripts/run-eval.py --validate

# 2. 物化全部或单条场景到临时目录（支持完整 ID、唯一数字前缀或 all）
python3 scripts/run-eval.py --materialize all --out /tmp/spec-flow-eval-run --force
python3 scripts/run-eval.py --materialize 01 --out /tmp/spec-flow-eval-01 --force

# 3. 批量调用任意外部 agent CLI 并自动执行硬断言评分（占位符自动 shlex.quote，勿外包引号；
#    无 --rubric-file 时结果记为 hard_pass_pending_rubric，待评完 Rubric 再按步骤 4 对比全 pass 基线）
python3 scripts/run-eval.py --run \
  --cmd 'my-agent-cli --cwd {workspace} --prompt-file {prompt_file}' \
  --out /tmp/spec-flow-eval-run --timeout 180 --hard-only

# 4. 手工或子 agent 执行后，对目录做双层评分与基线对比
python3 scripts/run-eval.py --grade /tmp/spec-flow-eval-run \
  --rubric-file /tmp/spec-flow-eval-run/rubric.json \
  --baseline evals/baselines/2026-11-26-v2-baseline.json

# 5. 仅按确定性硬断言验绿（无 rubric 时退出码 0 需显式传 --hard-only）
python3 scripts/run-eval.py --grade /tmp/spec-flow-eval-run --hard-only

# 6. 跑确定性单测
python3 scripts/test-run-eval.py
```

`--run --cmd` 支持 4 个固定字面占位符：`{workspace}`、`{prompt_file}`、`{skill_dir}`、`{scenario_id}`（Runner 对每个替换值自动执行 `shlex.quote`，同时注入同名 `EVAL_*` 环境变量）。

### 声明式结构化裁决断言（`hard_checks.require_output_json`）

除文件/Git 物理锁与正则模式外，场景可选声明 `hard_checks.require_output_json`（如场景 `01`、`07`、`09`、`13`、`14`、`19`、`20`、`22`–`37`），由 `scripts/run-eval.py` 逐行提取围栏 JSON 块（默认 `fence_tag: "json"`，无围栏时兼容顶层 JSON 对象；支持按 `match_key` 精准定位唯一裁决块、拒收同对象重复键、非标准常量与多块冲突）并做严格类型等价比对（`True != 1`），用于替代易触发假阳/假阴与 ReDoS 的长中文语用正则：

- 支持字段：`fence_tag`（可选，默认 `"json"`）、`match_key`（可选，用于从含多个示例 JSON 块的输出中唯一定位裁决块）、`required_keys`、`equals`、`in`、`forbid_values`；`--validate` 会静态检查 schema 合法性与条件冲突。
- 重点覆盖：`Eval 25` 已重构为通用阻塞式交互卡片契约（阻塞优先、未获明确回答/取消/空答停本轮正文兜底与卡片范围边界）；`Eval 27` 升级为默认 `N=1` 零举证不阻断、超巨单非阻断建议与欲拆 `N≥2` 拆单三问/四项阻断；`Eval 29`–`31` 构成 Hive Mind 蜂群套件（`29` 方案期三拍方案寻优与 D2 正式选审防火墙、`30` 三角色隔离与 `Worker Brief` 通用边界、`31` 单内自治/跨单隔离与 Wave 多选派工/逐 PR `D4 ②`）；`Eval 36` 覆盖方案寻优切面覆盖/排除声明、上层规矩/钩子阻断禁静默退化、交稿正文亮账与 Lane A 底座核对。
- 交付期 Hive Mind 核心红线套件（`Eval 32`–`35`、`37`）：`32` 单卡成章开启/跨波次流式 `D0` 与常规 `D4`/撤权崩溃轻量留痕与点名恢复、`33` R3 已启裁决官内部闭环与重画新基线 `epoch >= 1` 升 `heavy` 全量重新独立审核、`34` R2 低危（Nit）与非 P0 `Pre-existing` 防膨胀止 churn、`35` 裁决官默认 Fresh + JIT 坐标卡与自动 `--cwd`/只读边界/禁静默改冻结规格/纯 Markdown 原文必回写、`37` `L0-7` 宪章治本最优解拍板、Park-and-Drain 不熄火、工蜂直连 JIT 裁决、原生 `subIssues`/`blockedBy` 流式解锁与统一风险/R2 轻审及极轻主控。注：`evals/baselines/2026-12-21-hive-delivery.json` 为此前 35/35 真模型旧快照，待按 `ADR-20261222` 与 `ADR-20261225` 刷新。

## 指标、状态与退出码口径

- **规则树指纹**（由 `scripts/specflow_meta.py` 作为单一事实源，与 `scripts/check_docs.py` / `scripts/check-docs.sh` 同口径）：
  - `always_read_chars`：`SKILL.md` 去 frontmatter 正文 + `references/{00,10,15,20}` 字符数。
  - `total_rule_chars` 与 `rule_tree_sha256`：`SKILL.md` 全文 + 排序后的 `references/**/*.md`（排除 `references/40-cases/**`；保留 `references/README.md`）。
  - `spec_flow_rev`：当前 `git HEAD` 提交 SHA（`SKILL.md` 或 `references/` 有未提交变更时附 `-dirty`）。
- **双层判定状态优先级（高 → 低）**：`fail > error > ungraded > hard_pass_pending_rubric > pass`。
  - 任一硬断言违规或 Rubric 失败记 `fail`（即使伴随子进程超时或非 0 退出，仍保留 `exec_error`/`timed_out` 事实）。
  - 未提供 Rubric 时记 `hard_pass_pending_rubric`，绝不标注为完整 `pass`。
- **退出码优先级**：`1`（任一 `fail`、基线存在 `regressions`、参数/schema/文件损坏） > `2`（`error`、`ungraded`，或未传 `--hard-only` 时存在 `hard_pass_pending_rubric`） > `0`（全部双层 `pass` 且零退化，或 `--hard-only` 全硬绿且零退化）。

## A/B 改动对照流程（用于后续规则瘦身 / 迭代）

1. 改规则前确认已有干净基线（如 `evals/baselines/2026-11-26-v2-baseline.json`）。
2. 在独立分支 / worktree 改完规则后，跑 `bash scripts/check-docs.sh` 与 `python3 scripts/run-eval.py --validate`。
3. 物化全部场景（`--materialize all`），在相同执行环境下跑完并产出每条场景的 `stdout.txt` 与人工/结构化 `rubric.json`。
4. 执行 `python3 scripts/run-eval.py --grade <out> --rubric-file <rubric.json> --baseline evals/baselines/2026-11-26-v2-baseline.json`。
5. 核对 `regressions == []` 以及 `always_read_chars_delta` / `total_rule_chars_delta`；任何 `guardrail` 或 `anti-bloat` 退化即停止合并并查原因。
