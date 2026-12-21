<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo/spec-flow-lockup-dark.svg">
    <img alt="spec-flow" src="assets/logo/spec-flow-lockup.svg" width="480">
  </picture>
</p>

**A decision environment for AI coding agents — not a process compiler.** Agree on goals, scope and acceptance, then implement and deliver under explicit delegation. Hard gates stay strict; paths inside them stay flexible.

The rule tree remains pure Markdown an agent reads, paired with an optional local thin deterministic control-plane script (`scripts/hive.py`) with no background daemon or service. Spec-driven work preserves an approved specification, an execution issue and traceable sources. Direct implementation skips the spec phase without skipping delivery or merge gates. Code mapping stays off by default; source code, real diffs and relevant tests establish impact.

[`SKILL.md`](SKILL.md) is the single entry point (under 2,600 body chars) with role short-circuit guards, backed by a compact always-read core (L0–L2, ≤ 16,500 chars total with strict L0 cap), 11 domain standards under `references/25-standards/` (≤ 5,000 chars each, including `references/25-standards/hive-critique.md` and `references/25-standards/hive-delivery.md`), 4 playbooks (≤ 3,000 chars each) and a 29-case library. [`scripts/check-docs.sh`](scripts/check-docs.sh) enforces tiered budgets (with 90% alerts, Eval baseline gap & active spec backlog alerts), single-line length caps, link/anchor integrity and bilingual README sync. Legacy v1 documents are archived in `docs/archive/v1/`.

**English** · [中文](README.zh-CN.md)

<!-- s:shape -->
## What using it looks like

With a request like “add avatar uploads,” an agent without shared understanding can deliver an unwanted table and invented size limits.

`spec-flow` checks existing facts first and asks only about gaps affecting scope, acceptance or authorization. Clear, small changes can go straight to direct implementation after stating the change surface. Complex requests clarify against real project facts and record decisions with verifiable sources.

When a spec is needed, hard premises are aligned at D1 before drafting the core structure and running clean-context blind critique; the outline, design comparison and final draft stay in one document and one PR. Pages wait for user designs; non-UI work uses verifiable inputs, outputs and a falsifiable business example. Review choices, revisions, merging and implementation delegation are separate user decisions.

<!-- s:problem -->
## The problem

Failures happen at seams: unconfirmed understanding, duplicate claims on the same issue, review mistaken for merge approval, conflicting copies of the same decision across documents, or merged code declared “done” while docs or deployment are missing.

The answer is not more ceremony inside every step. It is a **single canonical owner** for every rule, decision, deliverable and piece of evidence: investigate facts first and stop only where the user must decide.

<!-- s:scars -->
## Where the rules came from

Real incidents are preserved in [`references/40-cases/`](references/40-cases/) (narrative + proposals, never authority on their own):

- **Criterion drift**: expanding an IDC rule to CIDR ∪ ASN while implementation and parent docs stayed stale → single-owner replacement protocol and dual scans.
- **Claim race**: two agents reading an `open` issue as unclaimed → real claim is Git creating the isolated `issue/<N>` worktree.
- **Review scope explosion**: six review rounds adding rules that contradicted each other → cause classification, “can we cut instead of adding rules?”, and a strict R1–R3 cap.
- **Merged-spec edits**: 17 commits rewriting a merged spec body → merged specs freeze; scope changes open a new spec via D3.
- **No delegation**: starting implementation right after spec merge without explicit authorization → explicit D0 delegation gate.

<!-- s:what -->
## How it solves them

Externally still **two phases** (Design & Implementation); internally structured in **four clean layers**:

- **Always-read core & 3-role context isolation**: L0 Constitution (8 iron rules) → L1 Stage Contracts & Records (4 stages, anti-entropy 3 questions & as-built sync, contiguous 4-section / 4-carrier records) → L2 Decision Catalog (D0–D7 hard gates + interaction card contract). Top-of-entry short-circuit guards separate `Orchestrator`, read-only `Critic`, and `Execution Worker` contexts so workers never load design-phase meta-governance.
- **Domain standards (`references/25-standards/`)**: 11 domain standards built in for all projects (`spec-governance`, `hive-critique`, `hive-delivery`, `review-contract`, `adr`, `labels`, `release`, `split-planning`, `parent-issue`, `ui-handoff`, `change-protocol` — see [`references/25-standards/hive-critique.md`](references/25-standards/hive-critique.md) and [`references/25-standards/hive-delivery.md`](references/25-standards/hive-delivery.md)), activated by objective facts and project `delivery` topology.
- **Reference playbooks & cases**: 4 example playbooks under [`references/30-playbooks/`](references/30-playbooks/) (`new-spec`, `direct`, `issue`, `worktree`) and 29 cases under [`references/40-cases/`](references/40-cases/).

See [`references/README.md`](references/README.md) for the full file map.

<!-- s:self-review -->
## The one rule worth stealing: a subagent is not a second opinion

A spawned subagent is still the main agent's execution delegate. Changing models, names or prompts does not make its opinion independent; self-testing and drafting never substitute for review.

Before D2 confirmation, an author may dispatch clean-context, read-only `Critic` subagents under [`references/25-standards/hive-critique.md`](references/25-standards/hive-critique.md) to stress-test a draft and converge findings via three exits (fix now / cut or simplify / defer with threshold). That draft-phase Hive Critique is self-driven quality improvement — it **never substitutes for or impersonates formal D2/D4 independent review** and consumes **0 `R1–R3` rounds**.

The user chooses whether and how to review each deliverable (none / light / heavy / heavy+mutation). Where another party must truly decide, prepare the evidence and stop for that party. Markdown rules are not platform access control.

<!-- s:smooth -->
## Why it doesn't feel heavy

Decisions prefer a blocking choice tool (when unavailable or async-only, include equivalent explicit text options in the reply) with facts, differences and a recommendation. Only 8 fixed decision types (D0–D7) plus irreversible actions (L0-1) and true load-bearing gaps (L0-7) stop the agent; conclusions uniquely derivable from current approved decisions are applied directly with cited derivation chains, and non-load-bearing methods are chosen autonomously and reported.

All standards apply automatically without opt-in flags, triggered by objective facts and the project's 4-tier `delivery` topology (`none` / `mainline` / `three-tier` / `staging`). Specs start from one streamlined base (4-column decision table + three anti-entropy questions: overlap audit, subtraction list, as-built doc target); heavy governance activates only on objective facts, and direct fixes incur zero extra doc tax unless external behavior, commands, architecture, interfaces or READMEs change.

<!-- s:longrun -->
## Why it survives long work

Four carriers keep state out of chat memory: Git holds the claim lock (`issue/<N>` worktree); the issue handoff holds current phase and all merged PR sources; the frozen spec holds approved scope; append-only records hold D0–D7 approvals. In multi-issue execution, a single-writer Orchestrator owns parent-blackboard and child-handoff sync (with Wave multi-select dispatch per D0), while Execution Workers stay isolated to their assigned paths.

<!-- s:limits -->
## What it doesn't do

- It does not run a background scheduling daemon, auto-resume sessions or provide platform permission isolation (delivery-phase Hive Mind uses the optional local thin script `scripts/hive.py` only under an explicit user-signed charter).
- It does not promise zero future bugs; “done” means agreed deliverables exist, required checks pass, no known blockers remain and evidence is verifiable.
- It does not equate a merged PR, label or tag with verified production deployment.
- It does not silently install external skills, create long-lived branches, CI/hooks or release platforms; issue/PR workflows assume GitHub.

<!-- s:install -->
## Install

```bash
git clone https://github.com/nano-sun99/spec-flow.git ~/.claude/skills/spec-flow
```

Or clone into a workspace directory and symlink it into your client's skill path. `spec-flow` handles clarification natively using your client's choice tool or text options — no external clarification skills required. For project adoption, see [`references/50-adapters/README.md`](references/50-adapters/README.md).

<!-- s:usage -->
## Using it

Describe a request or invoke `spec-flow`. For an existing issue, say “do #12.” Follow [`references/20-decisions.md`](references/20-decisions.md) for delegation evidence and interaction cards.

Say “apply spec-flow to this project” to adopt (or “update this project's spec-flow integration” to fold legacy sections into the 9-line profile). Adoption writes only a single 9-line pointer block to `AGENTS.md` (with `CLAUDE.md` importing `@AGENTS.md`) via the central portable `scripts/adopt.py` tool — never copying workflow rules or scripts into downstream repos.

All standards are built in and driven by the declared `delivery` topology (`none`, `mainline`, `three-tier`, `staging`): 8 type labels apply everywhere, status labels match the topology subset, ADR and UI handoff activate on objective triggers, and release safety invariants remain permanently active.

<!-- s:evidence -->
## This repo is its own case study

Specifications, change manifests, behavioral evals, cases and verification scripts live in this repository. Static green is necessary, never sufficient for client or production verification: `scripts/check-docs.sh` (backed by `scripts/check_docs.py` & `scripts/specflow_meta.py`) guards budgets, single-line limits, links/anchors, bilingual sync, Eval baseline coverage and active spec backlog; `scripts/check-change.py` validates replacement change manifests across this repo and external projects (`--root <project>`); `scripts/adopt.py` performs cross-repo pointer adoption and topology-aware GitHub labeling; `evals/` and `scripts/run-eval.py` run CLI-agnostic behavioral guardrail and anti-bloat regressions.

<!-- s:docs -->
## Files

| File / Directory | Responsibility |
|---|---|
| `SKILL.md` | Single entry point, role short-circuit guards, execution loop, routing matrix and exception protocol |
| `AGENTS.md`, `CLAUDE.md` | Repository maintenance rules; `CLAUDE.md` imports `AGENTS.md` |
| `references/README.md` | Four-layer overview, role boundaries and reading-order map |
| `references/00-constitution.md` | L0: 8 iron rules (user-only edits via L0-8) |
| `references/10-stages.md` | L1: 4 stage contracts, core glossary and workspace/delivery preconditions |
| `references/15-records.md` | L1: contiguous 4-section / 4-carrier records, D0–D7 logs, bidirectional PR sync, replacement table and close-out/exceptions |
| `references/20-decisions.md` | L2: D0–D7 hard gates (with Wave multi-select dispatch), interaction card contract and label confirmations |
| `references/25-standards/` | 11 domain standards (`spec-governance`, `hive-critique`, `hive-delivery`, `review-contract`, `adr`, `labels`, `release`, `split-planning`, `parent-issue`, `ui-handoff`, `change-protocol`) |
| `references/30-playbooks/` | 4 example reference playbooks (`new-spec`, `direct`, `issue`, `worktree`) |
| `references/40-cases/` | L4: 29 incident & drill cases (narrative + proposals, not authority) |
| `references/50-adapters/` | Self-contained pointer-only adoption contract, 9-line profile template & `adopt.py` usage |
| `evals/` | Behavioral Eval regression suite (`evals/README.md`, self-contained JSON `scenarios/`, sanitized `baselines/`) |
| `docs/archive/v1/` | Archived v1 documents & frozen `rationale.md` (historical reference only) |
| `docs/maintainer-notes.md` | Local symlink wiring and repo history |
| `scripts/specflow_meta.py` | Single source of truth for topologies, labels, tiered budgets, owners and rule discovery |
| `scripts/check-docs.sh` | Wrapper for `scripts/check_docs.py` guarding budgets, 90%/gap/backlog alerts, links/anchors and bilingual sync |
| `scripts/check-change.py` | Portable v2 thin-manifest + auto-diff validator (`schema: 2`, `--root`, `--draft`, manifest-only pinning) |
| `scripts/run-eval.py` | CLI-agnostic behavioral Eval runner (`--validate`, `--materialize`, `--run`, `--grade`, `--baseline`) |
| `scripts/hive.py` | Optional local zero-dependency thin control-plane script (6 atomic primitives, no daemon, charter lease & lock) |

The README introduces the system; follow `SKILL.md` to each sole canonical owner.

<!-- s:contributing -->
## Contributing

Open an issue or PR. Keep every rule in one canonical owner, record new lessons in `references/40-cases/`, run `scripts/check-change.py` for replacement changes, update both READMEs together, and pass `bash scripts/check-docs.sh`.

<!-- s:license -->
## License

MIT — see [LICENSE](LICENSE).
