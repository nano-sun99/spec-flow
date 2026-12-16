# Case: 2026-12-16 读序条件死锁与 D1 不拆初判绕过 D2 体量复核及 Lane A 审核

- **来源**：2026-12 某多主体业务工作台（Go 后端 + React/Jotai 前端）异步接入队列、大模型通信韧性与架构防熵增增量规格真实会话与两轮 Lane A 审核样本（一次性事实样本，非采用名单）

- **情况**：一项针对真实模型实测故障的全栈增量升级需求（涵盖后端协议层 SSE 流式/三桶重试/摘要压缩/宽容解码、MySQL 异步队列/DDL/心跳回收/单实例停机、对账锁账阻断、前端轮询/抽屉只读锁/重试 UI 与 Playwright E2E），用户在澄清前表示「想一把做完看效果」并要求按 `spec-flow` 产出一份规格书与一次性 ADR。终稿最终覆盖 24+ 处文件（含 7 个新增后端文件）与 15 行天然分成三块（`LLM` 4 行 / 后端状态 4 行 / 前端状态 7 行）的跨切面范围盘点表。
- **预期**：开 spec 过 D1/D2 即必读 `split-planning.md`；将用户口头的「一把做完」正确区分为业务范围同批交付而非工程单 PR 硬塞；即便 D1 曾暂标「不拆」或写入初态决定，终稿命中跨前后端、多正交模块与盘点表自然分块信号时，在 D2 送审前主动触发体量复核（产出可并行切分表，或给出实质性的 `N=1` 免拆举证）；若主 agent 漏做复核仅以「D1 已拍板不拆」送审，Lane A 在 R1 文档组织前置检查即予以阻断。
- **实际**：
  1. **开场话术错译叠加过早锚定单 PR**：主 agent 在正式进入 `spec-flow` 前将用户的「想一把做完看效果」直接翻译为选卡推荐项「单开独立专项分支/PR 一次做完」，未提供「单 spec 拆多单并行」选项；用户点选后即被固化为正式决定「本专项不拆多单」。
  2. **按结果选读形成「鸡生蛋死锁」**：正式进入 `spec-flow` 后主 agent 读完了 L0–L2、两份总纲与 5 份 Playbook（共 12 份文件），但因 `SKILL.md` 与 `references/README.md` 将 `split-planning.md` 标为「多单拆分读」，主 agent 自认不拆多单便合法跳过了该文件，进而错失其中「D1 选不拆仍须在 D2 命中客观信号时触发体量复核」的硬规则。
  3. **D1 扩容未重审、D2 跳过体量复核**：D1 阶段用户又追加了一轮架构防熵增专项（新增 7 个内部文件与多端状态收口），终稿盘点表天然分成 3 块共 15 行，仍按早先单单口径直接提交审稿。
  4. **两轮 Lane A 审核均放行**：派审材料未附 `split-planning.md` 且明示「已拍板不拆多单，不触发多单切分表」；因 `26-review-contract.md` §四.2 仅在「已触及切分表」时核四项阻断且派审模板要求「已拍板决定不复审」，R1 与 R2 两轮 Lane A 均将该决定记为 `N/A` 放行，直到 D3 合并卡被用户人工追问才返工补拆，且主 agent 首次被追问时仍未读 `split-planning.md` 而误推假串行 2 单，直至二次追问读完该文件才发现可借增量可选 DTO 切为 2 波 3 子单真并行。
- **意外**：D2 体量自动复核规则此前虽已落成规范正文，但规则同时卡在两个结构裂缝上——「必读入口写成了结果条件（多单才读）」与「审核门禁只核已拆坏、不核该复核未复核且被已拍板不复审覆盖」；此外，同一时期 `25-spec-governance`、`26-review-contract` 与 `new-spec` 对 `split-planning` 四项阻断反复整段复述，导致 `26-review-contract` 与 `split-planning` 双双逼近 95%–98% 预算上限，而最关键的 D2 免拆举证门禁反倒缺位。
- **学到什么**：
  - 规则读序应按**任务/阶段触发**而非**结果条件触发**：「开 spec 必读 `split-planning`」比「多单拆分读 `split-planning`」从源头消除自认不拆即跳过复核的死锁；
  - D1「不拆」仅作拆分初态，用户口头「一把做完 / 同批交付」只表达范围或同批发布，不得作为工程不拆并发单的终裁，也不得以「已拍板决定不复审」豁免 D2 体量复核；
  - 终稿命中客观大体量信号仍维持 `N=1` 时，须在 spec 写明具体免拆举证（极薄或强耦合不可解耦），并纳入 D2 / Lane A 文档组织前置阻断；开 spec 派审默认附 `split-planning`；
  - 同步清退 `25`/`26`/`new-spec`/`parent-issue` 中对 `split-planning` 细则的多份复述（恢复「触发条件 + 单指针」的真单一正文），为 `check-docs.sh` 增设 90% 预算黄灯预警并数据驱动化评测单测，防止规则与测试继续膨胀。
- **影响提议**：提议将 `SKILL.md` / `references/README.md` 读序改为「开 spec 必读 `split-planning`，产出 `N≥2` 必读 `parent-issue`」；在 `split-planning.md` §一补齐业务一体≠工程单单、D1 初态不豁免复核与 `N=1` 免拆举证 D2 阻断并收紧冗余表述；在 `10-stages.md`、`15-records.md`、`20-decisions.md`、`25-spec-governance.md`、`26-review-contract.md`、`new-spec.md` 与 `parent-issue.md` 清理跨文件复述并挂接 D2 免拆举证与派审材料指针；同步 `AGENTS.md`、双语 README、`evals/README.md`、`scripts/check-docs.sh`（含 90% 黄灯观测预警）、数据驱动化 `scripts/test-run-eval.py` 并增补 Eval `27`。本案例仅作事实叙述与提议，本身不构成规则或授权依据。
- **用户是否批准偏离**：是。用户于 2026-12-16 复盘该会话漏拆根因并完成防腐专项体检后，批准按方案 A 在独立 worktree 以 direct + `change-protocol` manifest 一次完成规则层去复述瘦身、D2 拆分与审核门禁修复、测试单文件数据驱动重构、90% 预算预警与 Case/Eval 27 沉淀。
- **被哪条规则覆盖 / superseded_by**：覆盖于 `SKILL.md`、`references/README.md`、`10-stages.md`、`20-decisions.md`（D1/D2）、`25-spec-governance.md`（§三）、`26-review-contract.md`（§四.2/§五.1/§六）、`30-playbooks/split-planning.md`（§一）与 `30-playbooks/new-spec.md`（§一–§二）；superseded_by：无。
