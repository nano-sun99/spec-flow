# 规范：替换式变更（v2 薄声明 + 自动扫 diff）

> §一–§三 为替换式变更**规范性唯一正文**；触发边界见 [spec-governance](spec-governance.md) §四，载体处置见 [15-records](../15-records.md) §三.2。
> **角色边界**：本页归责与验闸由 `Orchestrator`/单主控独占（设计期影响评估、直接干替换变更、组件 3 PR 送 `D4 ①a` 提审前 `--draft` 及 `D4 ②` 前 `manifest-only` 钉扎）；**`Execution Worker` 100% 禁作流程加载**（规则文件属本单写入目标时仅作编辑文本）。
> 面对大单写盘 manifest 时，主控应派一次性独立上下文子 Agent 在目标 worktree 落盘并跑绿 `check-change.py` 交短回执即毁，禁在主窗口翻全量 diff 亲写。

- **适用**：修改 PR `base` 既有判据、术语、范围、owner、边界或分类（含改行为新增、退役规则、取代旧 ADR）；纯错字修正或纯新增功能 / 新 ADR 豁免。

## 一、工件与跨项目分发（规范性）

1. **v2 manifest**：每次替换式变更在 `docs/changes/<slug>/manifest.json` 建 1 份清单（[模板](../../docs/changes/README.md)），必填整型 `"schema": 2`，PR 正文只放摘要；`2026-11-26` 及以前的 v1 清单保留为只读历史快照。
2. **校验器**（退出码 `0` 通过，不代替语义复核）：
   - `python3 scripts/check-change.py --manifest <path> --base <base> --head HEAD`（外部项目加 `--root <project>` 自建 `docs/changes/`，免复制脚本）
   - `--draft` 用于开发与审核期（允许未提交变更与字面 `"HEAD"`，跳过 `approval` 必填）；`--from-disk` 仅限本地预检，严禁作合并门禁。
3. **载体分流**：按 [15-records](../15-records.md) §三.2 逐载体处置旧 → 新条款。

## 二、v2 字段、合法枚举与钉扎（规范性）

- **顶层字段**：`schema: 2`、`change`、`title`、`base`、`head`、`classification`（`add` / `replace` / `retire`）；正式模式必填 `approval`（`user_quote`/`timestamp`/`scope`/`base`/`head`/`link`，其中 `base`/`head` 须为十六进制 SHA）。
- **规则范围（可选）**：`rule_paths`（默认 `["SKILL.md","references/"]`）、`rule_exclude`（默认排除 `references/40-cases/`、`references/README.md`），校验器恒排除 manifest 自身；末尾带 `/` 按目录前缀匹配，其余按精确路径匹配。
- **`rules[]`（非空）**：每条含 `id`、`type`、`files[]`（须命中本次 diff 且不含 manifest）、`summary`（≥6 字）、`status`（`done` / `whitelist` / `unresolved`，出现 `unresolved` 报红；`whitelist` 同对象必填白名单元数据）；
  - `disposition` 取值：`replace` / `delete` / `merge` / `alias` / `keep-history` / `keep-scoped` / `not-applicable`（`type="add"` 固定取 `not-applicable`）。
- **`scans[]`（非空）**：`query`（正则）、`scope`（默认 `rule_paths + ["docs/"]`，未全覆盖须填 `scope_reason`）、`allow[]`（`file`、`match` ≥4 字、白名单元数据与正整数 `count`，`count` 默认 1）。
- **`semantic_checks[]` / `rebuild` / 白名单元数据**：每条含 `item`、`conclusion`（`match` / `changed` / `whitelist` / `unresolved`，禁止 `unresolved`）、`evidence`（≥4 字）；`rebuild.triggered=true` 时必填 `reason` 与 `old_behaviors[]`。
  - 白名单元数据必填：`reason`、`reviewer`（`user`/`review-agent`）与 `review_ref`（`https?://...` / `PR #<N>...` / `review:...`）；按需配 `section_ref_whitelist[]`（`{ref,...}`）与 `path_ref_whitelist[]`（`{file,path,...}`，已失效条目报红）。
- **自动扫 diff 与钉扎时序**：识别 `A/M/T/D` 与 `R*/C*`；变更规则文件 100% 须归入 `rules[].files`，其余变动归 `aux_files`（免填 `view_files[]`）。审核期跑 `--draft`（中途触发按 `spec-governance` §五 当轮起草）；合并前钉扎内容 SHA，单交 `manifest-only` 尾提交跑正式校验通过免重选审档。

## 三、双扫描、自动反扫与指针（规范性）

1. **活跃残留扫描（`scans[]`）**：扫描 `content_head` 语料，默认排除 manifest、`docs/archive/`、`docs/specs/archive/`、`docs/changes/*/`、`references/40-cases/` 与未触及的冻结 `docs/specs/`（保留 `docs/changes/README.md` 与当前草案；显式设 `scope` 时取消默认排除）；
   - 0 命中且无 `allow` 直接通过；每处命中须被唯一 1 条 `allow`（按匹配片段包含关系）覆盖，且每条 `allow` 实际覆盖命中数等于其 `count`。
2. **三道自动反扫**（同语料，第 3 道额外覆盖 `README*.md`）：① 新增断链 `§` 引用（`R*` 重命名跳过代码块）；② 删除或改号章节（忽略代码块）；③ `D`/`R*` 旧路径引用与 Markdown 链接（忽略锚点与查询串并做 URL 解码）。
3. **反向冲突与重建核对**：逐项核五类反向冲突（同触发异行为 / 旧 owner 仍现行 / 多 owner / 验收范围默认不一致 / 权限载体错配）写入 `semantic_checks[]`；涉及 owner、边界或分类重构时设 `rebuild.triggered=true` 并核销 `old_behaviors[]`。
4. **指针**：[10-stages](../10-stages.md)、[20-decisions](../20-decisions.md) D2–D4、[review-contract](review-contract.md) §五。
