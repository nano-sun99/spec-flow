# 项目接入总则（50-adapters）

> 项目接入、显式升级、单块 9 行项目档案、历史分节折叠与可执行资产边界**唯一自足正文**。全量规范按 `delivery` 拓扑自动生效，不维护外部仓登记表。

## 一、只读检查与拟稿边界

要求「先查、给拟写指针、本轮不写」时，只读核入口/链接/档案现状，交两项即止（不列备选不追问写入）：
1. 检查结果：分已核事实与未核项（实核元数据、软链与末字节 `tail -c1`，可只读跑 `python3 <central>/scripts/adopt.py --root . --check`）。
2. 拟写指针：指实读中央入口（默认根 `SKILL.md`）按已核实项拟写的单块 9 行档案（未核项留空或标待核，不枚举客户端目录）。

## 二、只指向式契约、单块 9 行档案与写入边界

- **只指向式契约**：项目入口只放指针与环境参数指中央真身，**不复述正文、不放副本、不做同步机制**，禁向目标仓装脚本或 Hook。
- **写入前置**：`AGENTS.md`/`CLAUDE.md` 仓内软链写目标，指向**仓外**共享文件（如 `~/.agents/AGENTS.md`）**停报不写**；末无换行先补空行。
- **目标文件判定（仅写 `AGENTS.md`，双工具单源）**：皆无 → 新建 `AGENTS.md`；仅 `CLAUDE.md` → 新建 `AGENTS.md` 并补顶格 `@AGENTS.md`；皆有 → 更新 `AGENTS.md` 并核 `CLAUDE.md` 含非代码块顶格 `^@AGENTS.md$`。
- **幂等与旧副本识别**：已有接入节须**同时含**「spec-flow」与「唯一真相源/不复述/不放副本」。旧副本按特征句（`name: spec-flow` / 流程表 / 审核档位表）或大段正文复述判定，不用行数阈值；命中交用户定，禁擅删改。
- **零补写与断链边界**：普通任务遇缺入口或未授权写只报并回落源码，对配置与 Git 元数据**零补写**；ADR 断链只读找回并遵守，留给显式升级修。
- **可选项目高危路径**：下游仓为 `review-prep.py` 配 `- 高危路径：`（中英文逗号/顿号分隔 glob，仅追加不清空内置），写在 9 行块外独立普通节，不影响 `adopt.py`。
- **可选工作树根**：覆盖 `.worktrees/` 时于 9 行块外写 `- 工作树根：<路径>`，不动 `adopt.py`。

### 单块 9 行项目档案模板（写入 `AGENTS.md`）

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

## 三、全量规范、中央工具 `scripts/adopt.py` 与旧版折叠升级

- **全量内置与 `交付拓扑`（`delivery`）**：全量内置规范（发布 5 不变式永生效见 [release](../25-standards/release.md)；ADR 与 UI 按事实触发；8 类型标全仓用，阶段标依 `delivery` 取 `none` 5 / `mainline` 7 / `three-tier` 与 `staging` 8 标，见 [labels](../25-standards/labels.md)）。
- **中央便携工具 `scripts/adopt.py`（零复制进下游仓）**：
  - `python3 <central>/scripts/adopt.py --root <project> --check`：严格只读体检，输出拟写参数与标签差异。
  - `python3 <central>/scripts/adopt.py --root <project> --apply --delivery <none|mainline|three-tier|staging> [参数]`（迁标联用 `--migrate-labels`）：
    获确认后幂等写/折叠 9 行档案、建 `docs/decisions/README.md` 并建缺失标（**同名已有标不覆写颜色与描述**；`gh` 不可用或无远端报「离线跳过」，不装不升 `gh`）。
  - 退出码：`0` 合规/成功、`1` 缺口（未落档/旧副本/旧分节/断链/缺标）或执行错、`2` 安全闸拦截（`--check` 与 `--apply` 均适用：仓外软链、非 Git 目录及 `--apply` 遇待迁旧标未传 `--migrate-labels`）。
  - 显式参数：`--main-branch`、`--integration-branch`、`--candidate-branch`（仅 `three-tier` 填入「候选」分支，余拓扑忽略）、`--staging-branch`、
    `--docs`、`--adr-dir`、`--test-env`、`--release-log`、`--doc-check`、`--skill-entry`、`--init-adr`/`--no-init-adr`、`--json`。
- **历史分块接入折叠迁移**：旧版 5 段分节（ADR、文档生命周期、状态/类型标、发布纪律）已废止。显式「更新本项目的 spec-flow 接入」跑 `--apply` 将旧指针与标准分节折叠为 9 行档案（检出疑自定义正文则中止并报差异）。
- **L0-1 安全迁标闸**：`待验收 → 待验证` 与旧类型归并（`enhancement→feat`/`documentation→docs`/`type:fix→bug` 等）禁由默认 `--apply` 执行，须用户确认后加 `--migrate-labels`。
- **代码地图默认停用（唯一声明）**：接入与升级均不探测或配代码地图；临时试用不写持久声明、不含安装许可，`complete` 不证全覆盖；持久恢复须核分母、范围与授权。

## 四、默认资产边界与可执行资产升级闸

- **默认资产**：仅文档、单块档案与按需索引；脚本、CI、Hook、生成器或机器人严禁私建入目标仓。
- **可执行资产升级闸**：确需在目标仓新增须停在「材料备好」列齐 5 项（`路径与类型`、`解决的问题`、`触发方式`、`维护成本`、`Markdown-only 替代方案`），同意才建（限当次）；拒则回落纯文档并如实报无机械拦截。
- **收尾回报**：按入口、工具、配置、跳过项、旧物与末态验证分项报，禁冒充全项就绪；演练限假仓。
