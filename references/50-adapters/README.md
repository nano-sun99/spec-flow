# 项目接入总则（50-adapters）

> 项目接入、显式升级、指针/选修模板、5 选修与资产边界**唯一自足正文**。普通任务不接入、不补制度、不自开选修；不维护采用名单。

## 一、只读检查与拟稿边界

要求「先检查、给拟写指针，本轮不写」时，只用只读工具核入口、链接与制度，交付两项即结束（不列备选，不追问「现在写入吗」）：
1. 检查结果：分已核事实与未核项（实核元数据、软链与末字节 `tail -c1`）。
2. 拟写指针：指本次实读中央入口（默认根 `SKILL.md`）；远端分支路径须有来源，未核实与未采选修省略，不为填模板枚举客户端目录。

## 二、只指向式契约、目标文件判定与显式升级

- 只指向式：项目入口仅放指针指中央真身，**不复述正文、不放副本、不做同步机制**。
- 写入前置：`AGENTS.md`/`CLAUDE.md` 软链仓内则写目标，指**仓外**共享文件（如 `~/.agents/AGENTS.md`）**停报不写**；末行无换行（`tail -c1`）先补换行空行。
- 目标判定（指针只写 `AGENTS.md`，双工具单源）：无双文件→建 `AGENTS.md`；仅 `CLAUDE.md`→建 `AGENTS.md` + `CLAUDE.md` 补独立行 `@AGENTS.md`；仅 `AGENTS.md`→追指针节；双有→追指针节 + 核 `CLAUDE.md` 顶格 `^@AGENTS.md$`（非代码块内）。
- 幂等与旧副本：已有指针节须**同时**含「spec-flow」与「唯一真相源/不复述/不放副本」，过期才就地更。旧副本按特征句（`name: spec-flow`、流程表、审核档位表等）或大段复述判，**不用行数相似度阈值**；命中报用户定，不自删改。
- 显式升级（「更新本项目的 spec-flow 接入」）：仅明示时幂等补获准缺项，**不自启未采选修、不恢复代码地图**；`adr` 核四动作、`doc-lifecycle` 核读序与施工 spec；冲突报并停受影响部分，不自覆。
- 零补写与断链：普通任务缺入口或查需未授写入只报回落源码，对指令/配置/Git 元数据**零补写**；ADR 断链只读找回遵守，持久修交显式升级。

### 核心指针块模板（写入 `AGENTS.md`，按实际路径替换）

```markdown
## 流程规矩：来自 spec-flow
本仓复杂任务按 spec-flow 执行；唯一真相源在中央真身，**不复述正文、不放副本、不做同步机制**。
- 入口：<核实中央路径或远端 SKILL.md 链>；认领既有 issue 同从交付段进；改中央规矩改真身。
- 项目入口与已采选修不因中央改动自改；需补齐显式要求更新接入。
```

## 三、5 个选修模块（默认全部关闭）

支持**本次按需读**与**项目持久采用**（写 `AGENTS.md` 短入口与非可执行资产）；未知修饰词当场问。持久入口最低 6 项：① 模块名；② 中央链；③ 落点；④ 后续动作；⑤ 差异/验收；⑥ 「不复制、不建第二真相源」。

| 修饰词 | `AGENTS.md` 标题 | 默认资产 | 唯一正文 | 落点/动作/差异 |
|---|---|---|---|---|
| `adr` | `## 已启用：决策记录（ADR）` | `docs/decisions/README.md` | [adr.md](../30-playbooks/adr.md) | 复用自带，无建短页（启用+载体表+`ADR-YYYYMMDD-<slug>`+链）；开工查、不改旧正文、spec 只链、收尾核一致 |
| `doc-lifecycle` | `## 已采用：文档生命周期备忘录` | 无 | [15-records.md](../15-records.md) §四 | 确认现状路径（不代挑）；已用 ADR 补表；先核现状与 ADR、前读施工 spec、冲突以实测准 |
| `issue-status` | `## 已采用：issue 状态标签` | 8 状态/卡点标 | [labels.md](../30-playbooks/labels.md) §一 | 记测试环境；「待上线」「待验证」「关单」须确认；完成读 `10-stages.md` |
| `issue-type` | `## 已采用：issue 类型标签` | 8 类型标 | [labels.md](../30-playbooks/labels.md) §二 | 新单 1 主类型（`security` 叠 `bug`/`feat`）；验 8 类，历史只补 open |
| `release` | `## 已采用：发布纪律` | 现有记录；不建分支/tag/脚本 | [release.md](../30-playbooks/release.md) | 核分支与 `issue-status`（缺只报不顺开）；定形态（单主线/三层/staging）、映射与落点 |

### 统一选修短入口模板（写入 `AGENTS.md`，按上表填）

```markdown
## <标题>
本仓已采用 <模块名>（<日期> 拍板），唯一正文见中央 `<路径>`（不复述、不建第二真相源）。
- 落点：<路径/映射/环境>；动作差异：<按表>；验收：<命令或无>。
```

### `issue-status` / `issue-type` 标签命令与防冲突保护

- 授权边界：「应用 `issue-status`」仅授建缺失标，**改/删已有标或旧单挂标须另问**；先 `gh label list --limit 200`，同名不覆只报差异。
- `待验收` 防重名：若存旧名 `待验收`，**建标必跳过新建 `待验证`**，点头后 `gh label edit "待验收" --name "待验证" --description "阶段：已上线，剩现在能由我方主动去正式环境验的项，或方案期批准的长尾项；正文首行写下次看"` 再按 `labels.md` 重分原挂单。

```bash
# issue-status（8 标；同名跳过，有「待验收」跳过「待验证」）
gh label create "未开始" --color EDEDED --description "阶段：开了单还没动手（含挂账、待复现、待评估）"
gh label create "进行中" --color 1D76DB --description "阶段：已认领，改动还没合进 issue 分支"
gh label create "待测试" --color 5319E7 --description "阶段：开发完成，预期交付已合入 issue 分支，等分支验收"
gh label create "测试完成" --color 006B75 --description "阶段：issue 分支验收通过，等整条合入 staging"
gh label create "待上线" --color 0E8A16 --description "阶段：整条已合入 staging（不可逆），批次失败切 fix 修"
gh label create "待验证" --color C2E0C6 --description "阶段：已上线，剩现在能由我方主动去正式环境验的项，或方案期批准的长尾项；正文首行写下次看"
gh label create "等拍板" --color D93F0B --description "卡点：等 owner 做决定，拍完摘掉"
gh label create "受阻"   --color B60205 --description "卡点：等外部条件；正文首行写下次看"

# issue-type（8 标；先按 labels.md §二 获准迁移旧标再建缺项，只回填 open 单）
gh label create feat --color 1D76DB --description "类型：新功能或能力变更"
gh label create bug --color D73A4A --description "类型：行为不符合预期（含线上故障、回归）"
gh label create docs --color 0075CA --description "类型：文档、spec、README"
gh label create refactor --color 6F42C1 --description "类型：不改外部行为的代码重构"
gh label create perf --color FBCA04 --description "类型：性能优化，需有可对比指标"
gh label create test --color 0E8A16 --description "类型：测试、用例、测试基建"
gh label create chore --color BFD4F2 --description "类型：依赖、构建、CI、配置、杂务"
gh label create security --color B60205 --description "类型：安全整改或漏洞，可叠加在 bug/feat 上"
```

- 代码地图：默认停，接入/升级不探不配；试用不写长期声明，配置不含装工具许可；持久恢复须核分母/范围/写授权，不推定。

## 四、默认资产边界与可执行资产升级闸

- 默认资产：仅文档入口与上表非可执行资产；脚本/CI/Hook/Workflow/生成器/机器人绝不自建。
- 可执行资产升级闸：确需新增停「材料备好」，列 5 项——`路径与类型`、`解决的问题`、`触发方式`、`维护成本`、`Markdown-only 替代方案`——同意才建（仅覆当次）。拒则回落 Markdown-only 写人工部分并报「未加脚本，因此没有机械拦截」。
- 收尾：分项报入口/工具/配置/跳过/旧物与验证末态，不以「已启用」冒充全就绪；演练只在假仓。
