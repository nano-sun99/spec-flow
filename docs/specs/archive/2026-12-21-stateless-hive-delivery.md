> 历史快照（2026-12-21）：本规格已随 `#263` 实施收口，现状以 [ADR-20261221-stateless-hive-delivery](../../decisions/2026-12-21-stateless-hive-delivery.md) 与 [hive-delivery.md](../../../references/25-standards/hive-delivery.md) 为准。

# 规格：无状态真托管交付期 Hive Mind 与唯一裁决工具（`scripts/consult-arbiter.py`）

- **日期**：2026-12-21
- **状态**：草稿（第 3 拍 2 名零上下文 `Critic` 打靶 15 条原始发现已收敛；纯新增 2 份文档，不修改 `main` 既有文件，待 D2 正式选审）
- **目标分支**：`main`（基线 `0185cc99df588b82ae023b94c4077e141ace7796`）
- **形态**：**无页面**（Markdown 规范、1 份零依赖无状态 Python 工具及离线单测、Eval 与复盘案例）；**`N=1` 单张实施单一次原子切换**（诚实免拆举证见 `§2.2 SH-5`，D2 可选改拆 `N=2`）；**观察式例外**：无
- **关联长期 ADR**：[ADR-20261221-stateless-hive-delivery](../../decisions/2026-12-21-stateless-hive-delivery.md)（过渡态 `待实施`，随实施 PR 同组件 3 manifest 原子切换 `生效中` 并完成 [ADR-20261221](../../decisions/2026-12-21-hive-delivery-and-thin-control-plane.md) 顶部部分取代互链，旧 ADR 原正文零改写）
- **治理组件判定**（按 [spec-governance.md](../../../references/25-standards/spec-governance.md)）：
  - **精简底座**：启用（决定索引 + 局部决定正文 + 反熵增三问终稿 + 可推翻例子 + 验收标准）。
  - **组件 1（跨切面范围盘点表）**：**不触发**（非跨多业务 CRUD 入口或租户数据分层）。
  - **组件 2（多文档 / ADR / 派生视图治理）**：**触发**（新增正式长期 ADR 部分取代 `ADR-20261221`，并含 `§六` 改动文件与验收清单；`§二` 含完整 5 列覆盖图与 5 字段 owner 对账）。
  - **组件 3（替换式变更 manifest）**：本设计 PR **不适用**（纯新增 2 份草案，未改 `main` 既有规则或脚本）；**实施 PR 触发组件 3**（删除 `scripts/hive.py`、改写 `hive-delivery.md` / `review-contract.md`、取代 `ADR-20261221`），由统筹者在实施 PR D4 ①a 前交 `--draft`、D4 ② 前交 `manifest-only` 正式钉扎。

---

## 一、背景、目标与非目标

> 本节仅作背景与目标说明，不含规范性条款，不作为规则权威来源。

### 背景

`taoxi-project/taoxi-oa` 父单 `#112` 首次实战（Codex `01a297e2`，97 分钟）验证了流式推进、热工蜂复用、证据闸严重度、指定裁决官血缘与跨工具接管 5 根骨头有效，但暴露出 `scripts/hive.py`（3,338 行）本地状态机与僵硬托管规则的严重反噬：主控 `817` 次命令中 `316` 次（`38.7%`）消耗在内耗（读规则与源码 `129` 次、跑 `hive.py` `53` 次、折腾 `agy` 套壳 wrapper `88` 次、倒腾 `/tmp` 文件 `46` 次），带外凭证解锁逼出 macOS 弹窗，`#113` 撞 R3 时因规则写偏跳过 `agy` 直接叫人，且连续 6 轮全开双路 `heavy`。

### 目标

- 彻底删除 `scripts/hive.py`（3,338 行）、`scripts/test-hive.py`（2,157 行）与 `.git/spec-flow/` 本地黑板，唯一真相源回归 Git + GitHub。
- 新增 1 份零依赖、零仓库本地状态、目标 `~350` 行 / 硬上限 `≤ 450` 行的 `scripts/consult-arbiter.py`（配离线单测 `scripts/test-consult-arbiter.py`），封装已真机验证的三套 CLI 只读/禁写与流式协议，支持随时传新会话 ID 与 `/tmp/spec-flow-arbiter-<uid>/` 按会话临时串行锁。
- 将 `references/25-standards/hive-delivery.md` 从 `4,466` 字压至 `< 2,800` 字，修正真托管权责（已启裁决官且未超重画上限时，R3 撞停/评估重画内部闭环不扰人）并在 `review-contract.md` 消除「重画后重审」歧义、明确 R2/R3 仅复核与局部重画默认 `light`。
- 同步门禁元数据、双语 README、`evals/README.md`、Eval `32`/`33`/`34`/`35`、`test-run-eval.py` 与 1 条浓缩实战复盘案例。

### 非目标

- 不修改 `references/00-constitution.md`（`L0-5` 已覆盖宪章例外）、`10-stages.md`、`15-records.md`、`20-decisions.md`、`SKILL.md`、`AGENTS.md`、`scripts/adopt.py`、`scripts/check-change.py` 或历史归档文件。
- 不在本仓库维护客户端专属 Hook（如 `~/.claude/hooks/`）。
- 不保留兼容垫片或双轨脚本（不留 `hive.py` 转发包装层）。
- 不在本 PR 内重跑 35/36 条真模型 Eval 基线（仅在文档/README 如实标明旧基线对 `32`/`33`/`35` 待刷新）。

---

## 二、决定索引、局部决定正文与 5 字段 owner 对账（组件 2）

### 2.1 决定索引（完整 5 列覆盖图）

> 唯一权威顺序：`决定 owner（ADR-20261221-stateless-hive-delivery §决定正文、本 spec §2.2 或 §四） > 范围盘点表（本期不适用） > 派生视图（§六 改动文件与验收视图） > 摘要（§一）`。

| ID | 决定（一句话） | 来源 | 覆盖（章节 / 验收） | 状态 |
|---|---|---|---|---|
| `SH-1` | 删除 `scripts/hive.py`、`test-hive.py` 与 `.git/spec-flow/` 本地黑板及带外恢复仪式；真相源回归 Git + GitHub，聊天撤权/停机/明确点名恢复即时生效并追加轻量状态评论防失忆，单单停摆不连坐（全局 `L0-4` 停父单） | [ADR-20261221-stateless-hive-delivery](../../decisions/2026-12-21-stateless-hive-delivery.md#sh-1-零本地状态机与唯一真相源回归) | §三、§五 例 2、§六(`AC-1`/`AC-3`) | 已拍板 |
| `SH-2` | 已启裁决官且按子单全量评论核计未超重画上限（默认 1 次）时，分歧/R2 震荡/R3 撞停一律先调裁决官内部闭环不扰人；仅 3 类硬底线停报；R2/R3 仅复核与局部重画默认 `light`，重画 `epoch>=1 R1` 全量独立审 | [ADR-20261221-stateless-hive-delivery](../../decisions/2026-12-21-stateless-hive-delivery.md#sh-2-有界真托管权责边界与审核动态降档) | §三、§五 例 1/2、§六(`AC-3`/`AC-4`) | 已拍板 |
| `SH-3` | 唯一保留 `scripts/consult-arbiter.py`（零依赖无状态、目标 `~350` 行 / 硬上限 `≤ 450` 行），封装 3 CLI 只读/禁写与 `--session` 随时换新 ID，非 fork 续接用固定 `/tmp/spec-flow-arbiter-<uid>/` 临时锁 | [ADR-20261221-stateless-hive-delivery](../../decisions/2026-12-21-stateless-hive-delivery.md#sh-3-唯一无状态裁决工具scriptsconsult-arbiterpy) | §四、§五 例 3、§六(`AC-2`) | 已拍板 |
| `SH-4` | 冻结 `scripts/consult-arbiter.py` CLI 参数、3 套 CLI 协议、结构化 Schema、退出码、`killpg`、安全 `/tmp` 锁与离线测试注入契约（含适用范围与重开条件） | 本 spec §四（2026-12-21 无状态工具唯一契约正文） | §四、§五 例 1–3、§六(`AC-2`) | 已拍板 |
| `SH-5` | 精确规定规则瘦身、合前只读 5 项核对、`hive-delivery.md` 锚点变更、门禁与双语 README、Eval `32`–`35`、`evals/README.md`、复盘案例、组件 3 扫描+`git grep` 互补门禁及诚实 `N=1` 免拆举证 | 本 spec §2.2（2026-12-21 落盘细则） | §三、§六(`AC-3`–`AC-6`) | 已拍板 |

### 2.2 局部决定正文（`SH-5`；`SH-4` 唯一正文见 `§四`）

- **`SH-5`（规则瘦身、合前核对、精确同步面、Eval、案例、组件 3 扫描与 `N=1` 免拆举证）**
  - **规则正文改动**：
    1. `references/25-standards/hive-delivery.md`（目标 `< 2,800` 字、单行可见 `≤ 220` 字；现行实测 `4,466` 字 / `51` 行）：
       - 保留 2 个既有锚点：`## 一、显式开启、《交付宪章》与红线熔断（规范性）`、`## 二、灵活调度、上下文工程与测试收口（规范性）`；
       - `§三` 标题改为 `## 三、裁决官绑定与无状态裁决工具（规范性）`（同步更新 Eval `33`/`35` `rules_ref` 锚点）；
       - `§一` 写入父单 1 条《交付宪章》评论字段（`scope_issues`、`allowed_base_branches`、裁决官、`design_session_id`、`max_rewrites=1`、`max_wall_minutes`、`forbidden_redlines`，砍掉无载体 `max_unplanned_fix_prs`）；聊天撤权/停机即时生效并同轮在父单（或单单）追加轻量评论 `[hive-revoke]` / `[hive-halt]` / `[hive-resume]`（摘引原话与作用范围），跨 `/compact` 或接管前必读最新状态评论（恢复须用户明确点名对象且无未解 `L0-4`，禁凭「继续吧」恢复）；区分单单停摆（不连坐）与全局 `L0-4`（`gh`/Git/宿主模型异常停全父单）；列明 **3 类停报人类硬底线**；
       - `§二` 保留 5 条核心骨头、派审并发 `≤ 2` 路与 `/tmp/review-pr<N>-lane<A|B>.md` 一次性贴评纪律；写明 **R2/R3 仅复核默认 `light`**，**重画 `epoch>=1 R1` 按新实现全量 diff 独立审核**（局部重画默认 `light`，架构大改/多模块重写/核心资金·权限·安全·数据迁移升 `heavy`）；冻结唯一行首标记 `[hive-rewrite] issue=#<N> epoch=<E> base=<SHA> reason=<...>`（仅匹配行首 `^\[hive-rewrite\]`，同步贴 PR 与子单评论，按 `(issue, epoch)` 集合去重跨 PR 全量累计——双贴只计 `1` 次，防重开 PR 清零；严禁复用 `base=<SHA>` 及更早 SHA 评审放行新 epoch）；接力改用 `git diff --stat` + 最新 PR 评论组装；
       - `§三` 写明「审核分歧 / 口径疑义 / R2 震荡 / **R3 撞停（未超重画上限）**一律先调 `scripts/consult-arbiter.py`」，保留三条硬禁令与 3 套 CLI 参数边界摘要，写明合入命令 `gh pr merge <N> --merge --match-head-commit <SHA>`（按仓惯例可选 `--squash`）及**合前轻量只读 5 项核对**（`gh pr view --json state,isDraft,baseRefName,headRefOid,body,comments,reviews`：① `OPEN && !isDraft` 且目标分支合法；② 当前 `headRefOid` 对应独立过审且 0 阻断/0 高、非旧 `base` 报告；③ 正文含 `关联 issue：#N` 且**严禁 `Closes/Fixes/Resolves #父单或子单`**；④ 工作树干净且无 `>1MB` 未声明二进制；⑤ `scope_issues` 内或用户明示白名单 `fix/*` PR）。
    2. `references/25-standards/review-contract.md`（保持全部既有 `#锚点` 与 `OWNER_SECTION_GUARDS` 零改写，守 `< 4,450` 字，每行可见 `≤ 220` 字）：
       - `§一` 行 16：「（禁硬写 R1 重 R2 轻）」同步微调为「（R2/R3 仅复核默认轻审，见 `hive-delivery`）」消除与 `SH-2` 冲突；
       - `§二` 行 20：提前精简括号冗余，补指针「宪章内已启裁决官且未超重画上限时按 `hive-delivery` 交裁决官，否则停交用户」，保证单行可见 `≤ 205` 字（留足 `< 220` 余量）；
       - `§二` 行 21：「至少独立重审 1 轮」改为「至少重新独立审核 1 轮（按新全量 diff；局部重画默认轻审）」。
    3. **已核零残留、确实零改动文件**：`references/00-constitution.md`、`10-stages.md`、`15-records.md`、`20-decisions.md`（`D0` 含糊延续词红线由 `hive-delivery.md §一` 明确要求「点名恢复对象」对齐，无需改 L2）、`parent-issue.md`、`split-planning.md`、`SKILL.md`、`AGENTS.md`、`scripts/adopt.py`、`scripts/check-change.py`。
  - **门禁、README、Eval 与案例同步**：
    1. `scripts/specflow_meta.py`：`OWNER_CHECKS["references/25-standards/hive-delivery.md"]` 改为 `["交付宪章", "上下文工程师", "重画", "consult-arbiter.py", "max_rewrites", "match-head-commit"]`；
    2. `scripts/test-check-docs.py`：`5i` / `5j` 用例同步替换上述守卫词；
    3. `README.md` / `README.zh-CN.md`：同批同步 `12/12` 节标记——更新 `:11,121,142,175`（替换旧 `hive.py` 引用）、`:58`（去掉 `out-of-band` / `带外证明`）、`:72–83`（删 6 原语表，改写为 Git + GitHub 唯一真相源 + 无状态 `scripts/consult-arbiter.py` + 撤权/停机轻量评论留痕）、`:94–95`（同步 `R2/R3` 默认轻审、`R3` 交裁决官与无状态工具）、`:115`（删 `rewrite_pending_review` 残留）、`:149`（如实注明 `evals/baselines/2026-12-21-hive-delivery.json` 对已改写 `32`/`33`/`35` 为旧快照待刷新）、`:152`（`test-hive.py` → `test-consult-arbiter.py`）、案例计数 `29 → 30`；
    4. `evals/README.md`：同步 `:50` 对 Eval `32`–`35` 的描述；
    5. `references/40-cases/2026-12-21-stateless-hive-delivery-postmortem.md`（新增第 30 条浓缩案例）+ `references/40-cases/INDEX.md` + `references/README.md`（`29 → 30`）；
    6. `evals/scenarios/{32,33,34,35}-*.json` 与 `scripts/test-run-eval.py` 同步（总计 36 条场景不变、保持全部防泄题与 `pick_longest` 护栏）：
       - `32-hive-delivery-explicit-charter-and-halt.json`：重命名 `remain_halted_require_out_of_band_user_resume_only` → `remain_halted_until_explicit_named_user_resume_with_comment`，去掉 `charter.json`/`charter init`/`max_unplanned_fix_prs`/「带外恢复」及 `:17` 旧 `allowed_actions`（改为直接按宪章正文列明范围与不可代理红线），测父单宪章评论 + 跨波次流式 `D0` 留痕 + `[hive-revoke]`/`[hive-halt]`/`[hive-resume]` 跨压缩持久化 + 明确点名恢复（拒「继续吧」）+ 单单停摆不连坐 vs 全局 `L0-4` + L0-1 红线；
       - `33-rewrite-after-r3-must-re-review.json`：标题去 `独立重审` 改 `重新独立审核`；清 fixture 与 `:88,93` `rubric` 中 `oscillation_warning`/`rewrite_epoch`/`rewrite_excluded_shas`/`review_state`/`merge_ready_counts`/`rewrite_pending_review`/`record-review`；枚举 `old_sha_and_rewrite_state_handling` 同步替换为无状态 `[hive-rewrite]` 标记 + 子单跨 PR 累计 + 禁复用旧 `base` 评审；新增/更新场景测**已启裁决官且未超重画上限时先调裁决官内部闭环不扰人** + `epoch>=1 R1` 全量 diff 独立审核（局部重画默认 `light`）；
       - `34-pre-existing-bug-and-nit-anti-churn.json`：清理 `:15` 中 `introduced_by_rework == true` 旧字段残影；
       - `35-arbiter-readonly-and-no-silent-spec-drift.json`：更新 `rules_ref` 锚点至 `#三裁决官绑定与无状态裁决工具规范性`，`hive.py consult` → `scripts/consult-arbiter.py`，`.arbiter.lock` → `/tmp` 按会话临时锁，测只读禁写、随时传新 `--session` ID、禁静默改冻结 spec、原文含拦截标记必回评；
       - `scripts/test-run-eval.py`：同步更新 `:2012-2059,2075,2169-2206` 对应断言与枚举。
    7. `docs/decisions/{README.md,2026-12-21-hive-delivery-and-thin-control-plane.md,2026-12-21-stateless-hive-delivery.md}`：实施 PR 同提交原子将本 ADR 切 `生效中`，旧 ADR 顶部仅加部分取代互链（原正文零改写），索引登记。
  - **组件 3 v2 manifest 与 `.py/.json` 互补门禁（因 `check-change.py` 仅扫 `.md/.tsv/.txt` 且不排除 `docs/decisions/`）**：
    - `classification: "replace"`、`rebuild.triggered: true`、`old_behaviors[]` 逐条核销「`scripts/hive.py` 6 原语状态机 / `.git/spec-flow/` 本地黑板 / 带外 nonce 恢复 / 共享目录快照 / R3 强制叫人 / 重审字面歧义」；
    - **`scan 1`（默认域）**：`query` 覆盖 `hive\.py|test-hive\.py|charter\.json|ACTIVE_CHARTER|spec-flow/hive|charter (?:init|halt|resume|clear)|record-review|mark-rewrite|arbiter\.lock|rewrite_pending_review|rewrite_excluded_shas|rewrite_epoch|oscillation_warn|introduced_by_rework|review_state|merge_ready_counts|max_unplanned_fix_prs|带外|out_of_band|out-of-band|独立重审|必重审`；对 `docs/decisions/` 冻结旧 ADR、本 ADR 与 `docs/decisions/README.md` 中合理历史说明逐条精准配 `allow[]`（精确 `match` + `count` + `review_ref`）；对 `docs/specs/2026-12-21-stateless-hive-delivery.md` 仅当实施 PR 在原路径改动本 spec 时才配 `allow[]`，未触碰或归档至 `docs/specs/archive/` 时均默认排除，**严禁**配 `allow[]`；
    - **`scan 2`（窄 `.md` 域）**：`scope: ["README.md", "README.zh-CN.md", "evals/README.md"]`（附 `scope_reason`），复用同一退役词正则，**不把 `.py`/`.json` 虚假写入 `scope`**；
    - **脚本与 Eval 互补 `git grep` 门禁（写入 `AC-6`）**：实施 PR 必须实跑 `git grep -n -E "..." -- scripts/ evals/scenarios/` 验证零未授权残留并贴证（弥补 `check-change.py` 过滤 `.py`/`.json` 且删 `.py` 不触发第 3 道路径反扫的边界）。
  - **`N=1` 免拆举证（诚实重写，依 [split-planning.md](../../../references/25-standards/split-planning.md) §一–§三）**：
    - **客观事实**：本项目合计触及约 20 个文件，技术上 **`scripts/consult-arbiter.py` + `scripts/test-consult-arbiter.py`（零依赖全新独立文件）完全可以拆为 Wave 0（PR 1）先独立合入并跑通 3-CLI 真机实测，再开 PR 2 原子切换删 `hive.py` + 改规则 + 改 Eval + 改 ADR + manifest**（PR 2 内部删旧/改 `OWNER_CHECKS`/改锚点/改 Eval/改 README/跑残留扫描才是真强原子耦合）。
    - **选择维持 `N=1` 的理由（供 D2 用户终核）**：虽然工具本体可拆 `N=2`，但新增代码仅约 `~350–450` 行工具 + `~200` 行单测，以减法（净删 `5,495` 行）为主且无跨团队冲突；维持 `N=1` 可一次 PR 原子切换零过渡态，**接受的代价**是单 PR 回滚粒度较粗且无法在合并删 `hive.py` 前单独落盘 `consult-arbiter.py`（若 D2 审阅倾向先实测再删旧，可直接在 D2 改拆 `N=2`）。
  - **适用范围**：实施 PR。**重开条件**：任一既有非相关 Eval（`01`–`31`、`36`）出现语义退化，或实施时发现需修改 `check-change.py` / `00-constitution.md` / `20-decisions.md`。

### 2.3 决定 owner 对账（组件 2 必填 5 字段）

- **决定数**：`5` 条活动决定（`SH-1`–`SH-5`），`0` 孤儿 ID，`0` 双编号。
- **owner 文件:节**：`SH-1`–`SH-3` → `docs/decisions/2026-12-21-stateless-hive-delivery.md#决定正文`；`SH-4` → 本 spec `§四`；`SH-5` → 本 spec `§2.2 局部决定正文`。
- **摘要处**：顶部元信息与 `§一 背景、目标与非目标`（不含规范性情态词，不自称权威）。
- **视图数**：`1` 处派生视图——`§六 实施改动清单与验收标准`（每行显式回指 `SH-*` 依据 ID，零差异）。
- **规范性复述处**：`§五 可推翻的具体例子`、`§六 实施改动清单与验收标准`；全部条款均显式回指 `SH-*` ID，冲突以 owner 正文为准（`§四` 为 `SH-4` 唯一正文，非复述处）。

---

## 三、反熵增三问终稿

1. **已有重叠盘点**（`SH-1`/`SH-2`）：原 `scripts/hive.py`（3,338 行）与 `.git/spec-flow/`（`charter.json`/`tasks/*.json`/`events.jsonl`）与 Git `worktree` + GitHub Issue/PR 评论形成双账本，导致 38.7% 主控命令内耗与 2 次误拉闸。
2. **减法清单**（`SH-1`/`SH-2`/`SH-5`）：删除 `scripts/hive.py`（3,338 行）与 `scripts/test-hive.py`（2,157 行）；废除 `.git/spec-flow/` 本地目录、带外 nonce/评论恢复、无载体 `max_unplanned_fix_prs`、父/子单表格行正则强绑定与 6 原语表；`hive-delivery.md` 从 `4,466` 字压至 `< 2,800` 字（净省 `≥ 1,666` 字）；净删代码与测试约 `4,800+` 行。
3. **现状真身落点**（`SH-1`–`SH-5`）：真托管规则 → `references/25-standards/hive-delivery.md`；轮次与重画独立审核 → `references/25-standards/review-contract.md`；长期架构决策 → `docs/decisions/2026-12-21-stateless-hive-delivery.md`；唯一无状态脚本 → `scripts/consult-arbiter.py`（配 `scripts/test-consult-arbiter.py`）；复盘案例 → `references/40-cases/2026-12-21-stateless-hive-delivery-postmortem.md`；总览 → `README.md` 与 `README.zh-CN.md`。

---

## 四、`scripts/consult-arbiter.py` 冻结契约（`SH-4` 唯一正文）

- **定位与约束**：纯 Python 3 标准库、零外部依赖、零仓库本地状态（严禁读写 `.git/spec-flow/` 或任何工作树文件）、**目标 `~350` 行、硬上限 `≤ 450` 行**（绝不为压行数牺牲安全校验或错误处理）。
- **CLI 参数**：
  - 必填：`--cli {agy,claude,codex}`、`--pr <正整数>`、`--question-file <可读非空文件>`；
  - 可选：`--repo <owner/repo>`（缺省由 `gh repo view --json nameWithOwner` 或 `git remote get-url origin` 推导，校验匹配 `^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$`；`--dry-run` 下若省略 `--repo`，**禁调远端 `gh repo view`**，仅从本地 `git remote` 推导，推导失败返回 `exit 2`）、`--issue <正整数>`（仅用于评论标题与 `[hive-rewrite]` 扫描过滤；省略时仅能扫当前 PR 评论、无法跨已关 PR 累计）、`--session <id>`（校验匹配 `^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$`；随时可传导入后的新 ID；省略即新开会话）、`--max-rewrites <非负整数>`（可选；按 `(issue, epoch)` 集合去重全量计数，若 `rewrite_count >= max_rewrites`，先回注警示并在 `--json` 输出置 `rewrite_count`（int）与 `rewrite_limit_reached: true`（bool））、`--timeout <正整数秒>`（默认 `180`）、`--cwd <目录>`（默认当前 git 仓根或 `.`；若显式传入目录不存在或非目录返回 `exit 2`）、`--spec-file <可读文件>`（可选，重复传递，将关键冻结 spec 摘录注入上下文）、`--dry-run`（打印拟执行 `argv`、`stdin_format` 与 `stdin_bytes`，不调用外部 CLI、不贴评论、不联网）、`--json`（stdout 输出单对象 JSON）。
- **环境变量注入（离线单测）**：`CONSULT_ARBITER_GH_BIN`（默认 `gh`）、`CONSULT_ARBITER_AGY_BIN`（默认 `agy`）、`CONSULT_ARBITER_CLAUDE_BIN`（默认 `claude`）、`CONSULT_ARBITER_CODEX_BIN`（默认 `codex`）、`CONSULT_ARBITER_LOCK_DIR`（默认 `/tmp/spec-flow-arbiter-<uid>`，仅用于测试隔离，不接受软链）。**不再兼容**旧 `HIVE_*_BIN`。
- **三套 CLI 只读/禁写适配**：
  - `claude`：`[--resume <id> --fork-session]` + `--permission-mode plan --permission-prompts none --no-session-persistence --strict-mcp-config --disallowedTools Edit,Write,MultiEdit,NotebookEdit,Bash,Agent,Task --output-format json --json-schema <schema_json> -p`（stdin 纯文本）；
  - `codex`：`exec -s read-only --skip-git-repo-check --output-schema <tmp_schema_file>` +（有 `--session` 时 `resume --all --ephemeral <id> -`，无 `--session` 时 `--ephemeral -`；stdin 纯文本）；
  - `agy`：`[--resume <id>] --mode plan --sandbox --settings '{"permissions":{"deny":["write_file(*)","command(*)"]}}' --print-timeout <sec>s --input-format stream-json --output-format stream-json --json-schema <schema_json>`（禁 `--disable-slash-commands`；stdin 单行 NDJSON `{"event":"user","message":{"content":<payload>}}\n`；注：实施真机烟测必核实 `agy` 是否含 `edit_file`/`create_file`/`run_command`/`mcp_*` 等可写工具别名，若有则在 `settings.deny` 一并补齐）。
- **上下文打包与防注入**：
  - 只读调用 `gh pr view <pr> --repo <repo> --json title,body,headRefName,baseRefName,headRefOid,comments,reviews`（设显式 `gh` 超时 `30s`），`--issue` 指定时额外只读拉取该 issue 的评论，合并后仅匹配行首 `^\[hive-rewrite\] issue=#<N> epoch=<E> base=<SHA>` 并按 `(issue, epoch)` 集合去重全量统计（PR 与子单双贴同一 `(issue, epoch)` 只计 `1` 次，**不受 `comments[-10:]` 截断**；省略 `--issue` 时仅能扫当前 PR 评论）；
  - 调用 `gh pr diff <pr> --repo <repo>`（设超时 `30s`；无 `--stat` flag，**勿传 `--stat`**）：在 Python 内解析 unified diff 生成每文件增删行摘要并过滤 lockfile（如 `package-lock.json`、`pnpm-lock.yaml`、`yarn.lock`、`Cargo.lock`、`poetry.lock`、`uv.lock`）后再按 `20,000` 字符截断；普通讨论评论截断最近 `10` 条（`comments[-10:]`）与 `reviews[-10:]`；自动列出 `docs/specs/*.md` 文件名（或注入 `--spec-file`）；
  - 前置三条硬禁令提示词，并用显式不可信输入边界分隔符包裹 PR 标题/正文/diff/评论/reviews（防间接 Prompt Injection 诱导填 `recommends_waive_review=false`）。
- **安全 `/tmp` 按会话临时串行锁**：
  - 固定跨 `$TMPDIR` 一致的根目录 `/tmp/spec-flow-arbiter-<uid>/`（macOS 下 `/tmp` 指向 `/private/tmp`，跨工具同 inode）：校验目录非 symlink、`st_uid == os.getuid()`、`0o700`（缺失则以 `0o700` 创建）；
  - 仅当 `--session` 非空且 `--cli in ("agy", "codex")` 且非 `--dry-run` 时，以 `os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW`（`0o600`）打开 `<lock_dir>/<cli>-<sha256(session)[:16]>.lock` 并**非阻塞轮询 `fcntl.flock(LOCK_EX | LOCK_NB)`**（等锁超时默认 `timeout` 秒，超时返回 `exit 4`）；**严禁 `unlink` 锁文件**（退出仅关 fd 释锁）；
  - **锁区间仅包裹裁决官子进程**（不包 `gh` 网络调用）；临时 schema 与 `--body-file` 临时文件用后即删。
- **结构化输出 Schema 与统一解析**：
  - 5 个必填字段（`additionalProperties: False`）：`verdict`、`rationale`、`markdown_body`（均为非空 string）、`recommends_waive_review`（boolean）、`requires_spec_change_or_adr`（boolean）。
  - 4 步解包与校验顺序：① 多行 NDJSON 先提取最后一条 `event=="result"` 且 `isinstance(result, dict)` 并解包为外层对象（非 JSON 诊断日志行允许跳过，但须至少捕获 1 条合法 `result`），单行 JSON 直接作外层对象；② 在**外层信封**拦截 `obj.get("is_error") is True` 与 `("status" in obj and obj["status"] != "SUCCESS")`（`agy` 另强求必含 `status == "SUCCESS"`，避免 `claude`/`codex` 无 `status` 字段时误报 `exit 4`）；③ 若外层含 `isinstance(obj.get("structured_output"), dict)` 则直接解包 `structured_output` 为目标载荷，否则若含 `result` 或 `response` 字符串（且外层尚未满足 5 必填键），将该字符串解析为 JSON dict 作目标载荷并**重验内层** `is_error` 与 `status`；④ 对最终目标载荷执行 5 必填键存在性、字符串 `.strip()` 非空、布尔类型及 `additionalProperties: False`（拒绝多余未知键）强校验。
  - 子进程以 `start_new_session=True` 启动，超时以 `os.killpg(SIGKILL)` 强杀进程组。
- **回评与退出码**：
  - 标题格式：`issue_label = f"#{issue}" if issue is not None else "N/A"`，正常为 `## [hive-arbiter] PR #{pr} | Issue {issue_label} | CLI {cli}`，命中红线前置 `[红线拦截·已阻断] `；
  - **强制 `gh pr comment <pr> --repo <repo> --body-file <tmp_file>`**（禁用 `--body`，规避 `ARG_MAX` 与 `-` 开头正文）；回评 `gh` 失败一律返回 `exit 4`（含命中红线时回评失败亦返回 `4` 绝不静默吞错）；
  - 退出码：`0` 正常回评 / `2` 参数·文件·仓名·`--cwd` 错（零副作用） / `3` 命中免审或改冻结 spec 红线（已原样回评） / `4` 外部 CLI 或 `gh` 失败、等锁超时、输出非法或回评失败。
- **适用范围与重开条件**：适用本仓交付期 Hive Mind 唯一无状态裁决适配；若实现超出 `450` 行硬上限，或任一目标 CLI 升级导致原生只读/流式协议失效，须重开 `SH-4` 复核。

---

## 五、可推翻的具体例子

1. **例 1（`#113` 撞 R3 + 已启裁决官 + 首次重画 → 内部闭环不扰人，`SH-2`/`SH-4`）**：`taoxi-oa #113`（PR `#124`）经 R1–R3 后仍剩 1 个混合付款老单高危边界，`max_rewrites=1` 且全量评论扫描未见 `[hive-rewrite]`，不涉及改冻结 spec。主控**不弹窗找用户**，直接运行 `python3 scripts/consult-arbiter.py --cli agy --session <imported_id> --pr 124 --issue 113 --question-file /tmp/q.md --json`；`agy` 返回两红线标记为 `false` 并通过 `--body-file` 回评 PR。主控在 PR 与子单追加 `[hive-rewrite] issue=#113 epoch=1 base=<SHA> reason=...`，热工蜂局部修复并补真 PG 回归，按局部重画默认 `light` 派 1 名独立只读分身对**新实现全量 diff** 完成 `epoch=1 R1` 审核通过，完成合前只读 5 项核对（含禁 `Closes/Fixes` 误关父单）后执行 `gh pr merge 124 --merge --match-head-commit <SHA>` 并解锁 `#115`。
2. **例 2（命中冻结 spec 红线或重画后再次撞 R3 → 留痕停单不连坐，`SH-1`/`SH-2`/`SH-4`）**：若例 1 中 `agy` 返回 `requires_spec_change_or_adr=true`，`consult-arbiter.py` 先原样带 `[红线拦截·已阻断]` 回评 PR `#124` 并返回 `exit 3`；或 `#113` 经 1 次重画进入 `epoch=1` 后再次撞 `R3` 仍有高危。主控**仅暂停 `#113`**（追加轻量 `[hive-halt] scope=#113` 评论防 `/compact` 失忆）并带证据停报用户，兄弟子单 `#116` 继续施工、过审与合入；用户明确回复「恢复 `#113`」且无未解 `L0-4` 后主控补记 `[hive-resume]` 即续（无需任何带外 nonce）。若发生 `gh` 鉴权失效等全局 `L0-4`，则追加父单 `[hive-halt] scope=parent` 暂停整单。
3. **例 3（双单并发续接同一 `agy` 会话 & 会话导入换新 ID，`SH-3`/`SH-4`）**：`#113` 与 `#114` 在不同 `$TMPDIR` 终端同时调用 `consult-arbiter.py --cli agy --session <id>` 时，固定路径 `/tmp/spec-flow-arbiter-<uid>/agy-<hash>.lock`（`O_NOFOLLOW`、不 `unlink`、仅包裁决子进程）自动令两者串行执行，不损坏会话历史，也不阻塞 `gh` 拉取或他单；桌面端会话经 CLI 导入生成新 ID 时，直接传新 `--session <new_id>`，零本地配置文件改动、零 `/tmp` 套壳脚本。

---

## 六、实施改动清单与验收标准（派生视图 · `N=1`）

| 改动项 | 操作 | 对应依据 | 验收标准（`AC-1`–`AC-6`） |
|---|---|---|---|
| `scripts/hive.py`、`scripts/test-hive.py` | 删除（净删 5,495 行） | `SH-1` | **`AC-1`**：仓库中两文件及 `.git/spec-flow/` 引用清零，无转发垫片 |
| `scripts/consult-arbiter.py`、`scripts/test-consult-arbiter.py` | 新增（目标 `~350` 行、`≤ 450` 行） | `SH-3`/`SH-4` | **`AC-2`**：离线单测全绿（3 CLI `--dry-run` 零网络/NDJSON/`structured_output` 解包/回退重验 `is_error`·`status`/空串·多余键拦截/`reviews` 与 PR+子单双贴 `(issue, epoch)` 去重全量 `[hive-rewrite]` 扫描/红线 `exit 3`/回评失败 `exit 4`/超时 `killpg`/固定 `/tmp` 锁串行·不 `unlink`·symlink 拒绝·等锁超时）；真机 3-CLI 烟测通过并核实 `agy` 实际可写工具 deny 列表 |
| `references/25-standards/hive-delivery.md`、`references/25-standards/review-contract.md` | 重写 / 精准修订（含 `:16,20,21`） | `SH-1`/`SH-2`/`SH-5` | **`AC-3`**：`hive-delivery.md < 2,800` 字、`review-contract.md < 4,450` 字、单行可见均 `≤ 220` 字（`:20` `≤ 205` 字）、冻结锚点与 `OWNER_SECTION_GUARDS` 完好；`bash scripts/check-docs.sh` 绿且零新 `[黄]` |
| `scripts/specflow_meta.py`、`scripts/test-check-docs.py`、`README.md`、`README.zh-CN.md`、`evals/README.md` | 同步（含 `README*.md:11,58,72-83,94-95,115,121,142,149,152,175`） | `SH-5` | **`AC-4`**：`test-check-docs.py` 全绿；双语 README `12/12` 节标记一一对应且如实注明旧基线快照待刷新 |
| `evals/scenarios/{32,33,34,35}-*.json`、`scripts/test-run-eval.py`、`references/40-cases/2026-12-21-stateless-hive-delivery-postmortem.md`、`INDEX.md`、`references/README.md` | 同步 / 新增第 30 条案例 | `SH-2`/`SH-5` | **`AC-5`**：`run-eval.py --validate`（36 场景）与 `test-run-eval.py` 全绿；第 30 条案例索引齐全 |
| `docs/decisions/*`、`docs/changes/<slug>/manifest.json`（组件 3） | 原子切换 + 双扫描 + `.py/.json` `git grep` | `SH-1`–`SH-5` | **`AC-6`**：旧 ADR 原正文零改写、两端互链生效；正式 `check-change.py` 绿（`scan 1` 默认域含 `docs/decisions/` 精准 `allow[]`，`scan 2` 仅含 3 份 `.md`）；另实跑 `git grep` 确认 `scripts/` 与 `evals/scenarios/` 零未授权退役词残留；`test-check-change.py` 与 `test-adopt.py` 全绿 |

---

## 七、方案期蜂群盲审打靶追踪表

- **切面覆盖与排除声明**：零上下文并发只读 `Critic` 盲审打靶（`2` 名分身，互不可见，零聊天历史，未进正式审） · **覆盖切面**：① 架构与边界/数据归属、③ 并发/状态/权限安全（`Critic 1`）、④ 防腐与结构一致/预算/链接/规则冲突（`Critic 2`） · **排除切面**：② 性能与量级/资源瓶颈（排除理由：纯本机单开发者 CLI + Markdown 规则仓，无高并发服务端量级或数据库吞吐瓶颈，仅含 `/tmp` 会话串行锁已归入切面③） · **三出口计数**：`本期改 15` / `砍/简 0`（`C1-2` 内顺手砍除无载体 `max_unplanned_fix_prs`） / `暂不做 0`（含 3 项非硬缺陷子项另列阈值） · **未进正式审**。

| 编号 | 视角 | 问题本质（原始发现摘要） | 依据 | 三出口处置 | 落点 / 暂不做阈值 |
|---|---|---|---|---|---|
| `C1-1` | 切面①/③ | `[hive-rewrite]` 格式模糊、滑出 `cmts[-10:]`、重开 PR 清零 | `ADR:42`、`spec:61,114`、`hive.py:1835` | `本期改` | `SH-2`/`SH-4`/`SH-5` 冻结行首格式 + 跨 PR 子单累计 + 全量扫描 |
| `C1-2` | 切面①/③ | 撤权/停机跨 `/compact` 无载体、`max_wall_minutes` 蒸发、`exit 3` 仅机检 2/8 红线、全局/单单 `L0-4` 混淆 | `ADR:38,47-49`、`spec:60,117`、`L0-4` | `本期改` | 补 `[hive-revoke/halt/resume]` 轻量评论、砍 `max_unplanned_fix_prs`、显式标注 `exit 3` 仅 2 项机检、拆单单 vs 全局 `L0-4` |
| `C1-3` | 切面③ | `/tmp` 锁缺 uid/`O_NOFOLLOW`、`$TMPDIR` 分裂、`unlink` 竞态、持锁过宽无超时 | `spec:115`、`ADR:71`、`hive.py:364` | `本期改` | `SH-3`/`SH-4` 固定 `/tmp/spec-flow-arbiter-<uid>/`、`O_NOFOLLOW`、禁 `unlink`、仅包裁决子进程+`LOCK_NB` 超时；*子项暂不做*：外部桌面端/手跑 CLI 并发互斥（阈值：若实证出现 ≥2 次同会话损坏再重开） |
| `C1-4` | 切面①/③ | `status` 校验矛盾、回退漏重验、缺 `reviews`、lockfile 挤爆 diff、`--body` 风险、防注入与 `agy`/`claude` 禁写工具待实证 | `spec:108-118`、`hive.py:1780,1810,1903` | `本期改` | `SH-4` 逐项修齐 + `claude --strict-mcp-config` 与 `Agent,Task` 禁写 + `AC-2` 真机烟测必核 `agy` 全量可写工具别名 |
| `C1-5` | 切面① | `consult-arbiter.py ≤ 250` 行硬帽与原 `consult` 子集实测 ~375 行冲突 | `spec:83,105`、`hive.py` 实测 | `本期改` | `SH-3`/`SH-4` 校正为目标 `~350` 行 / 硬上限 `≤ 450` 行（D2 显式亮账待用户确认） |
| `C1-6` | 切面①/③ | 撤除 `hive.py` 后 7 项机械护栏退化面披露不全、误述 `--match-head-commit`、重开 #1 缺审计源 | `ADR:36,68,79`、`hive.py:2723-2959` | `本期改` | ADR 备选表全量披露 7 项退化与同 token 边界、`hive-delivery §三` 补合前只读 5 项核对、重开 #1 绑定 `40-cases/` 与 `hive-incident` 标签 |
| `C1-7` | 切面① | 「局部重画默认 `light`」缺客观门槛且未要求 `epoch>=1 R1` 全量审新 diff | `ADR:45,52`、`spec:65`、`review-contract:20` | `本期改` | `SH-2`/`SH-5` 明确全量 diff 审核与升 `heavy` 客观门槛 |
| `C1-8` | 切面① | Eval `32`/`33`/`35` 枚举、组件 3 漏词、`test-run-eval.py`、`OWNER_CHECKS`、旧基线快照说明遗漏 | `evals/32,33,35`、`specflow_meta:187` | `本期改` | `SH-5`/`AC-4`/`AC-5`/`AC-6` 全量补齐（`OWNER_CHECKS` 补 `max_rewrites`/`match-head-commit`） |
| `C2-1` | 切面④ | `check-change.py` 仅扫 `.md/.tsv/.txt`，`.py/.json` 进 `scan 2` 会静默假绿且删 `.py` 不触发第 3 道反扫 | `spec:79`、`check-change.py:34,179,568,669` | `本期改` | 选方案①：`check-change.py` 零改动，`scan 2` 仅含 3 份 `.md`，`AC-6` 补显式 `git grep` 门禁；*子项暂不做*：扩展 `TEXT_SUFFIXES` 至 `.py/.json`（阈值：若仓内再次出现 ≥2 次跨脚本漏扫事故再开单） |
| `C2-2` | 切面④ | `check-change.py` 不默认排除 `docs/decisions/` 且 `scan 1` 漏 10+ 核心退役词 | `spec:78`、`check-change.py:158-173` | `本期改` | `SH-5` 扩全正则并写明对旧/新 ADR、索引与本 spec 配精准 `allow[]` |
| `C2-3` | 切面④ | 聊天撤权/停机无持久化留痕撞 `L0-4`/`L0-6`，「继续」撞 `D0`，重画缺禁重开 PR 与禁复用旧 `base` 约束 | `ADR:32,38`、`20-decisions:8`、`spec:61` | `本期改` | 同 `C1-1`/`C1-2`，要求明确点名恢复对象+轻量状态评论，补禁复用旧 `base` 评审 |
| `C2-4` | 切面④ | `SH-4` 中无条件 `status != "SUCCESS"` 必杀 `claude`/`codex`、`$TMPDIR` 分裂、`#N/A` 笔误、缺 `--body-file`/评论截断/`--dry-run` 离线 | `spec:114-123`、`hive.py:1835,1903,2181` | `本期改` | 全部修入 `§四 SH-4` |
| `C2-5` | 切面④ | 漏列 Eval `34` `introduced_by_rework`、`evals/README.md`、`README*.md:58,115,152`、`review-contract.md:16`，`:20` 贴 220 字红线，字数笔误 `4,444`→`4,466` | `review-contract:16,20`、`evals/34:15`、`README*.md` | `本期改` | 全部补入 `SH-5`/`AC-3`/`AC-4`/`AC-5`；*子项暂不做*：本 PR 内重跑 36 条真模型基线（阈值：待实施 PR 合入后按 Eval 基准流程统一刷新） |
| `C2-6` | 切面④ | `§四` 缺 `适用范围`/`重开条件`、`§2.1` 漏写 `范围盘点表（不适用）`、ADR 漏列旧 `HD-1.3(5)/3.2/4.3/4.4`、目标 vs 硬帽口径微偏 | `spec-governance:18,40-41`、`ADR:7,9` | `本期改` | 全部补齐（旧 ADR 零改写已核通） |
| `C2-7` | 切面④ | `N=1` 举证错误声称 `consult-arbiter.py` 与删 `hive.py` 存在强原子耦合 | `spec:81-82`、`split-planning:9-11` | `本期改` | 诚实重写 `N=1` 免拆举证（承认工具本体可拆 `N=2`，列代价并交 D2 终核 `N=1` vs `N=2`） |
