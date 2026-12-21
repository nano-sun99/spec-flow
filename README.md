<p align="center">
  <img src="assets/cover/hive-mind-cover.jpg" alt="spec-flow v3 — Hive Mind" width="100%">
</p>

**spec-flow v3 · Hive Mind** — A decision environment and multi-agent hive protocol for AI coding agents, not a process compiler.

**English** · [中文](README.zh-CN.md)

One sovereign will — the user, a frozen approved specification, and a single-writer `Orchestrator` — aligned with clean-context read-only `Critic` adversaries and isolated `Execution Worker` builders. Hard gates stay strict; paths inside them stay flexible. It scales from zero-tax direct fixes and single-agent spec work to streaming multi-agent Hive Mind delivery.

The rule tree is pure Markdown any coding agent reads natively: [`SKILL.md`](SKILL.md) as the single entry point, a compact always-read core (L0–L2), 11 domain standards, 4 reference playbooks, and 31 incident cases. It ships with two stateless, zero-dependency helpers (`scripts/consult-arbiter.py` and read-only `scripts/wave-ready.py`, no local state machine or daemon) and 37 behavioral evals (prior 35/35 real-model snapshot due for refresh). Archived v1 docs live in `docs/archive/v1/`.

<!-- s:why -->
## Why Hive Mind

Adding more agents multiplies seam failures: unaligned assumptions shipped at speed, two builders claiming the same issue, spawned subagents rubber-stamping their own draft, review mistaken for merge approval, conflicting copies of one decision across documents, and runaway auto-retries or hook bypasses after context compaction.

The answer is not heavier ceremony inside every step. It is **one canonical owner** for every rule, decision, carrier, and write surface — backed by strict human hard gates, role-isolated execution contexts, and thin deterministic guardrails where willpower fails.

<!-- s:architecture -->
## Architecture: One Will, Three Isolated Roles

Top-of-entry short-circuit guards in [`SKILL.md`](SKILL.md) prevent subagents from ingesting the full governance tree. Each role sees only what its job demands:

| Role | Entry & Context Boundary | Single Responsibility |
|---|---|---|
| **`Orchestrator`** | [`SKILL.md`](SKILL.md) + compact L0–L2 core (`≤ 16,500` chars) + on-demand `references/25-standards/` | Investigate facts, run D0–D7 human gates, spawn clean critics and workers, and act as the **single writer** for parent blackboards, child handoffs, and bidirectional PR links |
| **`Critic`** | Stops at `SKILL.md` guard; reads only `Critic Brief`, draft snapshot, D1 premises / ADR, and read-only repo (zero drafting history, zero L1–L2) | Cold-start blind attack against a design draft along high-leverage risk axes; outputs raw findings with factual anchors; strictly read-only |
| **`Execution Worker`** | Stops at `SKILL.md` guard; reads only `Execution Worker Brief`, frozen contract, exclusive write paths, self-contained verification, and L0 safety redlines | Build and verify one isolated `issue/<N>` worktree and open a PR; 100% shielded from design-phase meta-governance |

See [`references/README.md`](references/README.md) for the complete four-layer map and reading order.

<!-- s:workflow -->
## Two Wings of V3: Blind Critique & Hive Delivery

### Design Phase — Blind Critique ([`hive-critique.md`](references/25-standards/hive-critique.md))

Complex specs follow a three-beat rhythm that protects first-draft focus while breaking self-anchoring bias:

1. **D1 hard premises** — lock goal, scope, non-goals, acceptance, and costly-to-change premises without premature optimization.
2. **Single-goal concrete draft** — write one coherent draft in one document and one PR with falsifiable examples (UI work waits for user designs) and three anti-entropy questions: overlap audit, subtraction list, and as-built doc target.
3. **Pre-D2 blind swarm critique** — before formal D2 confirmation, dispatch `1–N` clean-context, read-only, mutually invisible `Critic` subagents scoped dynamically to real risk axes (no rigid checklist). The `Orchestrator` converges every raw finding into one of three exits — **fix now**, **cut or simplify**, or **defer with an explicit threshold** — with a full finding-to-exit trace table kept in the final draft.

> Draft-phase critique is self-driven quality improvement. It consumes **0 `R1–R3` rounds** and **never substitutes for formal D2/D4 independent review**.

### Delivery Phase — Streaming Hive Delivery ([`hive-delivery.md`](references/25-standards/hive-delivery.md))

Standard **human gate-by-gate** execution is always the default — and clear, small edits take the zero-doc-tax `direct` escape hatch. When the user explicitly requests Hive Mind for either a parent issue (`#P`) or a single issue (`#N`), the unified **One Card to Charter** protocol (`L0-5` & `L0-7` exceptions) pre-fills `scope_issues`, `allowed_base_branches`, `arbiter`, `memo_ref`, budget, and optional `design_session_id`.

Per-issue implementation stays strict (isolated worktree, bidirectional PR links, single-writer blackboard, recorded evidence, close-out archiving). The `Orchestrator` stays **ultra-lean** (4 duties only: `wave-dag` dispatch, review tiering, merge, and Park-and-Drain — never digging into source code or long test logs) around **five hard guardrails**:

1. **Streaming `wave-dag` dispatch** — `scripts/wave-ready.py` reads the parent issue's 10-line `wave-dag` YAML + live GitHub/worktree state to emit `READY_TO_SPAWN` immediately when `blocked_by` clears; `mode: contract_mock` parallel workers verify against frozen contracts + mocks and never false-stop for unmerged sibling backends.
2. **One issue, one hot worker + Context Engineer** — reuse one worker from implementation through rework and retire it on merge; workers bundle questions and call `scripts/consult-arbiter.py` directly (`≤ 2`/round, zero orchestrator relay); on amnesia or overload, hand off via `diff --stat` + latest PR comments.
3. **Flexible testing, hard evidence** — choose unit, mock, container, or live checks freely (even in parallel with R1), but post reproducible commands, real outputs, and untested items back to the issue.
4. **Shared spec archiving locked to the final wave** — archive umbrella specs to `docs/specs/archive/` only after every child issue and follow-up `fix/*` PR is merged and verified.
5. **Dynamic review tiering (lean R2/R3)** — high-risk domains (money/auth/security/migrations) govern **R1 `heavy`**; **R2/R3 review-only checks always default to `light` (1 lane)**, escalating to `heavy` only on full rewrites or cross-module rework.

**Never-delegated redlines & Park-and-Drain**: `D6` production release, `D7` rollback, `force push`, direct pushes to protected branches, destructive migrations, permission downgrades, unapproved dependencies, altering frozen spec text/core goals/cutting scope, and operating outside declared repos. Under `L0-7`'s charter exception, the designated `Arbiter` rules directly on non-redline engineering rewrites and edge-case gaps using the **root-cause optimal solution** (logged for final review). If an issue hits a true redline or missing external fact, the orchestrator parks only that issue (`[hive-parked]`), **never yields the turn while `queue_drained == false`**, finishes all runnable siblings, and reports all parked items in one final summary. Chat revocations/halts take effect immediately with `[hive-revoke]` / `[hive-halt]` / `[hive-resume]` comments; resume requires explicitly naming the target with no unresolved `L0-4`.

<!-- s:control-plane -->
## Single Source of Truth & Stateless Arbiter Tool

State lives in the repository and GitHub rather than chat memory, with zero background daemon required.

Four cross-session state carriers (see [`references/10-stages.md`](references/10-stages.md) §三 and [`references/15-records.md`](references/15-records.md); the latter's four record carriers cover living docs, specs, ADRs, and issues/PRs) keep long runs legible across sessions:

- **Git worktree lock** — atomic claim via `issue/<N>` worktree creation (`task/<slug>` for direct changes, `design/` for drafts).
- **Issue handoff & single-writer parent blackboard** — current stage, all merged PR sources, and bidirectional links (`关联 issue：#N`, no auto-close keywords).
- **Frozen approved spec** — locked on merge; new specs go through D1–D3, while amending a merged spec goes through D3; archived upon close-out.
- **Append-only D0–D7 approval logs** — GitHub issue/PR comments remain 100% the permanent source of truth.

For opted-in Hive Mind delivery, **Git + GitHub is the sole source of truth** (zero local blackboard, zero background daemon). The single Delivery Charter comment carries authorization; lightweight `[hive-revoke]` / `[hive-halt]` / `[hive-resume]` / `[hive-parked]` and line-start `[hive-rewrite] issue=#<N> epoch=<E> base=<SHA>` comments survive `/compact` and track cross-PR rewrite counts.

Two zero-dependency, stateless helper scripts keep coordination crisp:
- [`scripts/consult-arbiter.py`](scripts/consult-arbiter.py) (`≤ 450` lines): launches a **fresh stateless read-only arbiter** by default (fed frozen spec + 1-page `Design Intent Memo` via `--memo-file` + concise file summary + recent 3 comments; opt-in `--include-diff`, `--issue`-only without a PR, zero cross-issue session pollution), enforces native read-only/deny flags across `agy`/`claude`/`codex` (single-lane `--lock-wait` queue only when explicitly resuming a live `--session`), blocks redlines with `exit 3`, and posts verbatim responses via `--body-file`.
- [`scripts/wave-ready.py`](scripts/wave-ready.py) (pure read-only): parses the parent issue's `wave-dag` block + live GitHub/worktree state to output `READY_TO_SPAWN` (with `mode`/`contract`), `RUNNING`, `PARKED`, `BLOCKED`, `DONE`, and `queue_drained`.

Merges follow a lightweight read-only 5-item check plus `gh pr merge --match-head-commit`.

<!-- s:review -->
## Review Philosophy: A Subagent Is Not a Second Opinion

A spawned subagent is still the main agent's execution delegate. Changing its model, name, or prompt never makes it independent; self-testing and draft critique never replace formal review.

Review depth (`none` / `light` / `heavy` / `heavy+mutation`) is chosen per deliverable by the user — or selected dynamically within a signed Delivery Charter, where **every PR still receives an independent, recorded review**. V3 upgrades [`references/25-standards/review-contract.md`](references/25-standards/review-contract.md) with four anti-noise and integrity rules:

- **Evidence-gated severity** — `Blocking` and `High` findings require a reproducible failure chain (`input → file:line → failure`), or downgrade to `Low`. `Low` (Nit) and linter items never block merge or trigger churn; `Medium` is opportunistic in R1 and non-blocking from R2 onward.
- **`Pre-existing` triage** — legacy defects not introduced by the PR are labeled separately instead of hijacking it (fix only if blocking/amplified or escalate P0 separately; otherwise leave a note and pass).
- **R1–R3 cap + rewrite fresh independent review** — high-risk domains govern R1 `heavy`, while R2/R3 review-only checks default to `light` (no full historical doc re-audits or ad-hoc mutation testing; mutation runs only in `heavy+mutation`). When an arbiter is enabled and within `max_rewrites`, R2 oscillation and R3 stalls go to `scripts/consult-arbiter.py` for a root-cause optimal ruling (`L0-7` charter exception) before escalating to humans. Choosing a **rewrite** opens a new epoch that **must pass ≥ 1 fresh independent review of the full new diff** (local rewrites default to `light`) — never waiving review via “no R4” or reusing old `base` reports.
- **Stateless Read-only `Arbiter`** — freely chosen by the user; reads frozen spec + 1-page `Design Intent Memo` in a fresh clean instance by default (zero cross-issue pollution, zero snapshot halts); enforced via prompt mandate + native CLI read-only/deny flags; forbidden from waiving review or silently altering frozen hard contracts/core goals; full verbatim output (including redline blocks) is posted back.

<!-- s:gates -->
## Hard Gates, Smooth Flow

Only 8 iron rules ([`references/00-constitution.md`](references/00-constitution.md)) and 8 decision gates `D0–D7` ([`references/20-decisions.md`](references/20-decisions.md)) stop the agent, alongside irreversible actions (`L0-1`) and true load-bearing gaps (`L0-7`).

- **Blocking choice cards** (or equivalent explicit text options when unavailable) present facts, trade-offs, and a clear recommendation — never fake options.
- **No redundant questions** — conclusions uniquely derivable from current approved decisions apply directly with cited derivation chains; non-load-bearing choices are made autonomously and reported.
- **Zero opt-in flags** — all 11 domain standards activate automatically from objective facts and the repository's 4-tier `delivery` topology (`none` / `mainline` / `three-tier` / `staging`). Purely internal direct fixes pay zero extra doc tax.

<!-- s:scars -->
## Born from Real Scars

Every rule traces back to a real failure recorded in [`references/40-cases/`](references/40-cases/) (narrative + proposals, never authority on their own):

- **Criterion drift** — an IDC rule widened to CIDR ∪ ASN while implementation and parent docs drifted → single-owner replacement protocol and `scripts/check-change.py`.
- **Claim race** — two agents treated an `open` issue as unclaimed → atomic claim via Git creating the isolated `issue/<N>` worktree.
- **Review scope explosion** — six review rounds adding conflicting rules → cause classification, “can we cut instead?”, and a strict `R1–R3` cap.
- **Merged-spec edits** — 17 commits rewriting a merged spec body → merged specs freeze; new specs go through D1–D3, and amending a merged spec requires D3.
- **Unreviewed rewrite & stateful bureaucracy** — waiving review under “no R4,” burning 38.7% orchestrator commands on a local blackboard, and popping humans at R3 despite an enabled arbiter → stateless Git + GitHub truth, `scripts/consult-arbiter.py`, bounded arbiter-first R3 closure, and mandatory fresh review after rewrite.
- **Patch-treadmill bloat** — rules rebounding whenever incidents stacked up → three-question anti-bloat gate: isolate context first → push to deterministic script/hook second → edit rule text last (merge or delete one before adding).

<!-- s:limits -->
## Boundaries: What It Doesn't Do

- **No background daemon, local state machine, silent auto-resume, or OS permission isolation** — `scripts/consult-arbiter.py` and `scripts/wave-ready.py` are stateless CLI helpers invoked under an explicit user-signed charter, not running services.
- **No zero-bug promise** — “done” means agreed deliverables exist, required checks pass, no known blockers remain, and evidence is verifiable.
- **Never equates merge with production** — a merged PR, label, or tag is not verified production deployment.
- **No silent environment mutation** — never silently installs external skills, creates long-lived branches, edits CI/hooks, or provisions release platforms. Issue/PR workflows assume GitHub.

<!-- s:quickstart -->
## Install & Quick Start

Clone directly into your client's skill path (or clone once and symlink — no external clarification skill needed):

```bash
git clone https://github.com/nano-sun99/spec-flow.git ~/.claude/skills/spec-flow
```

**Adopt into a project** by saying *“apply spec-flow to this project”* (or *“update this project's spec-flow integration”* to fold legacy sections). The central portable `scripts/adopt.py` writes only a single 9-line pointer block to `AGENTS.md` (`CLAUDE.md` imports `@AGENTS.md`), initializes `docs/decisions/README.md` by default (unless `--no-init-adr`), and creates topology-matched GitHub labels — never copying rule text or scripts into downstream repos. See [`references/50-adapters/README.md`](references/50-adapters/README.md).

| What you say | What happens |
|---|---|
| “Fix this typo / small internal bug” | States the change surface, edits in `task/<slug>` worktree, verifies, opens PR for D4 — zero extra doc tax |
| “Design avatar uploads” | Clarifies gaps → D1 premises → single-doc draft + pre-D2 blind `Critic` swarm → D2 formal review choice → D3 merge |
| “Do `#12`” | Verifies approved spec SHA and `issue/12` worktree lock, records D0 delegation, executes and opens PR with `关联 issue：#12` |
| “Advance `#P` (or `#N`) with Hive Mind” | Pre-fills One Card to Charter (`L0-5`/`L0-7` exceptions), streams `wave-ready.py` dispatch + worker direct stateless `consult-arbiter.py` + Park-and-Drain, enforces per-PR review & redline limits |

<!-- s:verification -->
## Verified on Itself

Specifications, ADRs, change manifests, cases, evals, and verification scripts all live in this repository. Static green is necessary, never sufficient for live client or production checks:

- **Behavioral Eval suite (`evals/`)** — 37 self-contained scenarios (`01..37.json`: 29 guardrail + 8 anti-bloat covering Hive Mind design critique, delivery redlines, Park-and-Drain, worker direct consult, and `wave-dag` streaming dispatch); note that `evals/baselines/2026-12-21-hive-delivery.json` is a prior 35/35 real-model snapshot whose `32`/`33`/`35` entries predate the stateless Hive rewrite and are due for refresh (see [`evals/README.md`](evals/README.md)).
- **Document & budget guard (`scripts/check-docs.sh`)** — enforces tiered budgets (with 90% alerts, Eval baseline gap & active spec backlog alerts), single-line length caps, relative link and exact `#anchor` integrity, and bilingual README sync.
- **Replacement manifest validator (`scripts/check-change.py`)** — portable `schema: 2` thin-manifest + auto-diff scanner (`--root <project>`, `--draft`, manifest-only SHA pinning).
- **Offline deterministic unit tests** — zero-model regression suites covering the stateless arbiter wrapper, read-only wave queue calculator, doc checks, eval runner, adoption, and change validation (`test-consult-arbiter.py`, `test-wave-ready.py`, `test-check-docs.py`, `test-run-eval.py`, `test-adopt.py`, `test-check-change.py`).

<!-- s:map -->
## Repository Map

| Path | Responsibility |
|---|---|
| `SKILL.md` | Single entry point, role short-circuit guards, run loop, routing matrix, and exception protocol |
| `AGENTS.md`, `CLAUDE.md` | Repository maintenance rules & 3-question anti-bloat gate; `CLAUDE.md` imports `AGENTS.md` |
| `references/README.md` | Four-layer architecture, role boundaries, and reading-order map |
| `references/00-constitution.md` | L0: 8 iron rules (`L0-1`–`L0-8`, user-only edits via `L0-8`) |
| `references/10-stages.md` | L1: 4 stage contracts, core glossary, and workspace/delivery preconditions |
| `references/15-records.md` | L1: 4 record carriers (living docs/specs/ADRs/issues-PRs), contiguous 4-section records, D0–D7 logs, bidirectional PR sync, and close-out |
| `references/20-decisions.md` | L2: D0–D7 hard gates (incl. Wave dispatch & charter exception), interaction cards, and label confirmations |
| `references/25-standards/` | 11 built-in domain standards (`spec-governance`, `hive-critique`, `hive-delivery`, `review-contract`, `adr`, `labels`, `release`, `split-planning`, `parent-issue`, `ui-handoff`, `change-protocol`) |
| `references/30-playbooks/` | 4 non-binding reference playbooks (`new-spec`, `direct`, `issue`, `worktree`) |
| `references/40-cases/` | L4: 31 incident & drill cases (narrative + proposals, never authority on their own) |
| `references/50-adapters/` | Pointer-only adoption contract, 9-line profile template, and `scripts/adopt.py` guide |
| `assets/cover/`, `assets/logo/` | V3 Hive Mind cover banner (`hive-mind-cover.jpg`) + approved `A1 + D` logo kit, icon ladder, and `manifest.json` |
| `docs/decisions/` | Cross-task Architecture Decision Records (ADRs) and index |
| `docs/archive/v1/` | Archived v1 documents & frozen `rationale.md` (historical reference only) |
| `docs/maintainer-notes.md` | Local symlink wiring and repo history |
| `evals/` | 37 behavioral eval scenarios, sanitized baselines, and `evals/README.md` |
| `scripts/` | `specflow_meta.py`, `check-docs.sh` / `check_docs.py`, `check-change.py`, `adopt.py`, `run-eval.py`, `consult-arbiter.py`, `wave-ready.py`, and offline unit tests |

The README introduces the system; follow `SKILL.md` to each sole canonical owner.

<!-- s:contributing -->
## Contributing & License

Open an issue or PR. Keep every rule in one canonical owner, apply the three-question anti-patch-treadmill check before adding text, record new failure modes in `references/40-cases/`, run `scripts/check-change.py` for replacement changes, update both READMEs together, and pass `bash scripts/check-docs.sh`.

MIT — see [LICENSE](LICENSE).
