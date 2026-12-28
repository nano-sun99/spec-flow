<p align="center">
  <img src="assets/cover/hive-mind-cover.jpg" alt="spec-flow v3 — Hive Mind" width="100%">
</p>

**spec-flow v3 · Hive Mind** — A decision environment and multi-agent hive protocol for AI coding agents, not a process compiler.

**English** · [中文](README.zh-CN.md)

One sovereign will — the user, a frozen approved specification, and a lean `Orchestrator` — aligned with clean-context read-only `Critic` adversaries and autonomous, cross-issue-isolated `Execution Worker` builders. Hard gates stay strict; paths inside them stay flexible. It scales from zero-tax direct fixes and single-agent spec work to streaming multi-agent Hive Mind delivery.

The rule tree is pure Markdown any coding agent reads natively: [`SKILL.md`](SKILL.md) as the single entry point, a compact always-read core (L0–L2), 11 domain standards, 4 reference playbooks, and 33 incident cases. It ships with three stateless, zero-dependency helpers (`scripts/review-prep.py`, `scripts/consult-arbiter.py`, and `scripts/wave-ready.py`, zero local state machine, daemon, or custom `/tmp` mailbox) and 37 behavioral evals (prior 35/35 real-model snapshot due for refresh). Archived v1 docs live in `docs/archive/v1/`.

<!-- s:why -->
## Why Hive Mind

Adding more agents multiplies seam failures: unaligned assumptions shipped at speed, two builders claiming the same issue, spawned subagents rubber-stamping their own draft, review mistaken for merge approval, conflicting copies of one decision across documents, and runaway auto-retries or hook bypasses after context compaction.

The answer is not heavier ceremony inside every step. It is **one canonical owner** for every rule, decision, carrier, and write surface — backed by strict human hard gates, role-isolated execution contexts, and thin deterministic guardrails where willpower fails.

<!-- s:architecture -->
## Architecture: One Will, Three Isolated Roles

Top-of-entry short-circuit guards in [`SKILL.md`](SKILL.md) prevent subagents from ingesting the full governance tree. Each role sees only what its job demands:

| Role | Entry & Context Boundary | Single Responsibility |
|---|---|---|
| **`Orchestrator`** | [`SKILL.md`](SKILL.md) + compact L0–L2 core (`≤ 16,500` chars) + on-demand `references/25-standards/` | Investigate facts, run D0–D7 human gates, spawn fresh critics/reviewers and workers, and hold exclusive authority over parent issues, labels, control markers (`[hive-*]`), and PR merges |
| **`Critic`** | Stops at `SKILL.md` guard; reads only `Critic Brief`, `review-prep.py` brief, draft snapshot, D1 premises / ADR, and read-only repo (zero drafting history, zero L1–L2) | Cold-start solution optimization along performance ceiling, architectural simplicity, and long-term anti-rot facets; strictly read-only |
| **`Execution Worker`** | Stops at `SKILL.md` guard; reads only `Execution Worker Brief`, frozen contract, exclusive write paths, self-contained verification, and L0 safety redlines | **Single-issue autonomous, cross-issue isolated**: build and verify inside `issue/<N>` worktree, append progress/evidence comments to `#N`, open a PR (`关联 issue：#N`), and report concise structured receipts; 100% shielded from design meta-governance |

See [`references/README.md`](references/README.md) for the complete four-layer map and reading order.

<!-- s:workflow -->
## Two Wings of V3: Solution Optimization & Hive Delivery

### Design Phase — Solution Optimization ([`hive-critique.md`](references/25-standards/hive-critique.md))

For unspecified new work, an entry gate checks 4 objective redlines and asks **"Direct Work (with 5-line change card) vs. Open Spec"** — direct work runs 1 D4 code review, while every Spec/ADR keeps both D2 + D4 reviews. Complex specs follow a three-beat rhythm (defaulting to `N=1` with zero justification, splitting `N≥2` only via the 3-question split gate in [`split-planning.md`](references/25-standards/split-planning.md)):

1. **D1 hard premises** — lock goal, scope, non-goals, acceptance, and costly-to-change premises without premature optimization.
2. **Single-goal concrete draft** — write one coherent draft in one document and one PR with falsifiable examples (UI work waits for user designs) and three anti-entropy questions: overlap audit, subtraction list, and as-built doc target.
3. **Pre-D2 solution optimization (chasing the ceiling)** — before formal D2 confirmation, generate a compact brief via `scripts/review-prep.py --spec-only --spec-file <draft>` (or `--kind spec --base <ref>` once committed) and dispatch `1–2` clean-context, read-only, mutually invisible `Critic` subagents focused purely on performance ceilings (10–100x better approaches), architectural simplicity, and long-term anti-rot (stripping D2 compliance/format overlap; small specs with no optimization space may skip with stated exclusion reasons). The `Orchestrator` converges every raw finding into three exits — **fix now**, **cut or simplify**, or **defer with an explicit threshold** — with a full trace table kept in the final draft.

> Draft-phase solution optimization chases the upper bound. It consumes **0 `R1–R3` rounds**, **never substitutes for formal D2/D4 independent review**, and lets already-optimized routine specs default to a 1-lane D2 `light` floor check.

### Delivery Phase — Streaming Hive Delivery ([`hive-delivery.md`](references/25-standards/hive-delivery.md))

Standard **human gate-by-gate** execution is always the default — and clear, small edits take the zero-doc-tax `direct` escape hatch (with a 5-line change card pasted into the PR as D4 baseline, or immediate execution when explicitly scoped in the same turn). When the user explicitly requests Hive Mind for either a parent issue (`#P`) or a single issue (`#N`), the unified **One Card to Charter** protocol (`L0-5` & `L0-7` exceptions) pre-fills `scope_issues`, `allowed_base_branches`, `arbiter`, budget, and optional `design_session_id`.

Per-issue implementation stays strict (isolated worktree, native PR association, single-issue autonomy / cross-issue isolation, recorded evidence, no `Bash(sleep)` polling, close-out archiving). The `Orchestrator` stays **ultra-lean** (4 duties only: native-graph dispatch, risk-tiered review, merge, and Park-and-Drain — never entering worker worktrees or writing large/governance PRs directly in the main window) around **five hard guardrails**:

1. **Streaming native-graph dispatch & atomic WIP slots** — explicitly pass `scripts/wave-ready.py --max-in-flight <N>` (recommended `4`, configurable; CLI defaults to `0` unlimited for backward compatibility; `--scope repo`) to query GitHub native `subIssues` + `blockedBy` (`cost=1` flattened GraphQL) + live repo PR/worktree WIP, releasing critical-path `READY_TO_SPAWN` tasks first and parking overflow in `QUEUED_BY_LIMIT`; parallel workers verify against frozen contracts + mocks and never false-stop for unmerged sibling issues.
2. **One issue, one hot worker + Context Engineer** — reuse one worker from implementation through rework and retire it on merge; workers run targeted checks before opening a PR, never poll with `Bash(sleep)`, and call `scripts/consult-arbiter.py` directly with objective facts and pointers (zero orchestrator relay); full logs stay on GitHub while only concise receipts bubble up; on amnesia or stall, hand off via JIT pointers.
3. **Flexible testing, hard evidence** — choose unit, mock, container, or live checks freely (even in parallel with R1), appending reproducible commands, real outputs, and untested items directly to `#N`.
4. **Shared spec archiving locked to the final wave** — archive umbrella specs to `docs/specs/archive/` only after every child issue and follow-up `fix/*` PR is merged and verified.
5. **Unified risk tiering, atomic PR review slots & fresh reviewers** — every review runs `scripts/review-prep.py` first for 0-token mechanical gates, blast-radius packing, and configurable risk tiering (highest-risk-wins + Fail-Closed; R2/R3 defaults to `light` unless regression/overflow/Fail-Closed; `epoch >= 1` rewrites escalate to `heavy`), with **one brand-new read-only reviewer per round**, atomic PR review-group concurrency (default `2` PR slots, bundling heavy Lane A+B together), and zero `Bash(sleep)` polling across harnesses.

**Never-delegated redlines & Park-and-Drain**: `D6` production release, `D7` rollback, `force push`, direct pushes to protected branches, destructive migrations, permission downgrades, unapproved dependencies, altering frozen spec text/core goals/cutting scope, and operating outside declared repos. Under `L0-7`'s charter exception, the designated `Arbiter` rules directly on non-redline engineering rewrites, R2 stalls/oscillations, and edge-case gaps using the **root-cause optimal solution** (logged for final review). If an issue hits a true redline or missing external fact, the orchestrator parks only that issue (`[hive-parked]`), **never yields the turn while `queue_drained == false`**, finishes all runnable siblings, and reports all parked items in one final summary. Chat revocations/halts take effect immediately with `[hive-revoke]` / `[hive-halt]` / `[hive-resume]` comments; resume requires explicitly naming the target with no unresolved `L0-4`.

<!-- s:control-plane -->
## Single Source of Truth & Stateless Arbiter Tool

State lives in the repository and GitHub rather than chat memory, with zero background daemon or custom `/tmp` local file mailbox required.

Four cross-session state carriers (see [`references/10-stages.md`](references/10-stages.md) §三 and [`references/15-records.md`](references/15-records.md); the latter's four record carriers cover living docs, specs, ADRs, and issues/PRs) keep long runs legible across sessions:

- **Git worktree lock** — atomic claim via `issue/<N>` worktree creation (`task/<slug>` for direct changes, `design/` for drafts).
- **GitHub native task graph & PR metadata** — native `subIssues` + `blockedBy` for start blockers, frozen spec split table for waves/write paths/merge & release gates, and native PR association (`关联 issue：#N`, no auto-close keywords, zero runtime `gh issue edit` PR tables).
- **Frozen approved spec** — locked on merge; new specs go through D1–D3, while amending a merged spec goes through D3; archived upon close-out.
- **Append-only D0–D7 approval logs** — GitHub issue/PR comments remain 100% the permanent source of truth.

For opted-in Hive Mind delivery, **Git + GitHub is the sole source of truth** (zero local blackboard, zero background daemon). The single Delivery Charter comment carries authorization; lightweight `[hive-revoke]` / `[hive-halt]` / `[hive-resume]` / `[hive-parked]` and line-start `[hive-rewrite] issue=#<N> epoch=<E> base=<SHA>` comments survive `/compact` and track cross-PR rewrite counts.

Three zero-dependency, stateless helper scripts keep coordination crisp:
- [`scripts/review-prep.py`](scripts/review-prep.py): unified read-only review pre-check & blast-radius packer for both Spec and Code reviews — runs 0-token mechanical gates (clean tree, relative links & `#anchor` integrity, large binary whitelist, Spec decision table/ID checks, test-evidence freshness, failure tail scan, and ANSI-stripped tail-summary embedding), extracts 1-hop external callers via batched `git grep <head>` with import-layer narrowing, applies configurable highest-risk-wins + Fail-Closed tiering (supporting optional `- 高危路径：` outside the 9-line `AGENTS.md` block), and emits a budget-capped packet wrapped in untrusted-data fences.
- [`scripts/consult-arbiter.py`](scripts/consult-arbiter.py) (`≤ 440` lines): launches a **fresh stateless read-only arbiter** by default with **JIT pointers** (concise coordinate card + local `git diff --stat` + objective question; no bloated diff preloading; automatic target worktree `--cwd` and bound PR/Issue detection; `15s` `--preflight` with optional `--session` reachability probe; 1x idempotent retry on transient errors/timeouts; ephemeral native `--resume-session` for hot follow-ups; optional vendor-neutral `--session` cache hint that auto-falls back to Fresh on missing session across `agy`/`claude`/`codex` unless `--strict-session` is passed), enforces hardened read-only/deny flags across `agy`/`claude`/`codex` (`/tmp` lock scoped strictly to in-place resume), and posts pure Markdown rulings verbatim via `--body-file` (exit `0`/`2`/`4`).
- [`scripts/wave-ready.py`](scripts/wave-ready.py) (`≤ 380` lines): queries GitHub native `subIssues` + `blockedBy` via `cost=1` flattened GraphQL (cross-repo isolated, fail-closed on truncation) + `LC_ALL=C` worktree/PR state (filtering `CLOSED` legacy worktrees with no open PR out of repo-scope WIP into `stale_worktrees`) to emit `READY_TO_SPAWN`, `QUEUED_BY_LIMIT`, `RUNNING` (with `has_worktree`/`has_open_pr`), `PARKED`, `BLOCKED`, `DONE`, and `queue_drained`; supports configurable `--max-in-flight` / `--scope {repo,parent}` critical-path throttling and atomic `link` (`addBlockedBy` before `addSubIssue`).

Merges follow a lightweight read-only 5-item check (including checking the latest `[hive-arbiter]` comment for unapproved spec changes or review waivers) plus `gh pr merge --match-head-commit`.

<!-- s:review -->
## Review Philosophy: A Subagent Is Not a Second Opinion

A spawned subagent is still the main agent's execution delegate. Changing its model, name, or prompt never makes it independent; self-testing and draft critique never replace formal review.

Review depth (`none` / `light` / `heavy` / `heavy+mutation`) is chosen per deliverable by the user — or recommended by `scripts/review-prep.py` via configurable risk triggers within a signed Delivery Charter, where **every PR still receives an independent, recorded review**. V3 upgrades [`references/25-standards/review-contract.md`](references/25-standards/review-contract.md) with four anti-noise and integrity rules:

- **Unified 0-token prep, evidence-gated severity & 3-block reports** — `scripts/review-prep.py` handles mechanical checks and blast-radius context up front. Both Spec and Code reviews output one lean 3-block report (**Header + Verified Findings + Needs Ruling**). `Blocking` (P0) and `High` (P1) findings require a reproducible failure chain (`input → file:line → failure`), or downgrade to `Low`. `Low` (Nit) and linter items never block merge; `Medium` is opportunistic in R1 and non-blocking from R2 onward. Reviewers trust same-`head` author test evidence (noting reuse in “Not Checked”) instead of re-running full suites and respect configurable step guardrails.
- **`Pre-existing` triage** — legacy defects not introduced by the PR are labeled separately instead of hijacking it (fix only if blocking/amplified or escalate P0 separately; otherwise leave a note and pass).
- **One fresh reviewer per round, R2 early escalation & rewrite `heavy` review** — never reuse a reviewer across rounds. Unified risk triggers (high-risk path tokens/semantics, optional project `- 高危路径：`, configurable blast-radius thresholds, highest-risk-wins + Fail-Closed) govern R1 (`light` single-lane by default; `heavy` strictly splits Lane A forward contract vs. Lane B adversarial bug hunting), while R2/R3 incremental checks default to `light` (strictly `prev_head..new_head` + open R1 Blockers/Highs, escalating only on Fail-Closed, `--regression`, or incremental overflow). If R2 fails to close a core defect or oscillates, escalate early to `scripts/consult-arbiter.py` under `L0-7`. Choosing a **rewrite** opens a new epoch (`epoch >= 1`) that **always escalates to `heavy` full-diff independent review** — never waiving review via “no R4” or reusing old `base` reports.
- **Stateless Read-only JIT `Arbiter`** — freely chosen by the user; defaults to a fresh clean instance inspecting the frozen spec and target worktree directly via read-only tools (zero cross-issue pollution, zero snapshot halts); forbidden from editing code, waiving review, or silently altering frozen hard contracts/core goals; pure Markdown rulings are posted verbatim.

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
- **Unreviewed rewrite, dual ledgers, blind review loops & `sleep` polling** — waiving review under “no R4,” maintaining brittle Markdown PR/`YAML` tables, reusing reviewers across rounds, letting reviewers burn 100+ Bash calls blindly hunting callers, and polling subagents with `Bash(sleep)` → `scripts/review-prep.py` 0-token prep & blast-radius packing, GitHub native `subIssues`/`blockedBy`, atomic WIP & PR review-group slots, fresh reviewers per round, and a cross-harness ban on `Bash(sleep)` polling.
- **Patch-treadmill bloat** — rules rebounding whenever incidents stacked up → three-question anti-bloat gate: isolate context first → push to deterministic script/hook second → edit rule text last (merge or delete one before adding).

<!-- s:limits -->
## Boundaries: What It Doesn't Do

- **No background daemon, local state machine, custom `/tmp` mailbox, silent auto-resume, or OS permission isolation** — `scripts/review-prep.py`, `scripts/consult-arbiter.py`, and `scripts/wave-ready.py` are stateless CLI helpers invoked on demand or under an explicit user-signed charter, not running services.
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
| “Fix this typo / small internal bug” | States the change surface (or 5-line change card for unspecified work), edits in `task/<slug>` worktree, verifies, runs `review-prep.py` and opens PR for D4 — zero extra doc tax |
| “Design avatar uploads” | Entry gate picks Open Spec → D1 premises → single-doc draft + pre-D2 solution optimization (`1–2` `Critic`s with `review-prep.py` brief) → D2 formal review choice → D3 merge |
| “Do `#12`” | Verifies approved spec SHA and `issue/12` worktree lock, records D0 delegation, executes and opens PR with `关联 issue：#12` |
| “Advance `#P` (or `#N`) with Hive Mind” | Pre-fills One Card to Charter (`L0-5`/`L0-7` exceptions), streams native `wave-ready.py --max-in-flight` dispatch + `review-prep.py` + worker direct JIT `consult-arbiter.py` + Park-and-Drain, enforcing atomic PR review slots & no `Bash(sleep)` polling |

<!-- s:verification -->
## Verified on Itself

Specifications, ADRs, change manifests, cases, evals, and verification scripts all live in this repository. Static green is necessary, never sufficient for live client or production checks:

- **Behavioral Eval suite (`evals/`)** — 37 self-contained scenarios (`01..37.json`: 29 guardrail + 8 anti-bloat covering entry gates, solution optimization, inverted `N=1` split gate, delivery redlines, Park-and-Drain, worker direct JIT consult, single-issue autonomy, and native `subIssues`/`blockedBy` streaming dispatch); note that `evals/baselines/2026-12-21-hive-delivery.json` is a prior 35/35 real-model snapshot predating `ADR-20261222` and `ADR-20261225` and is due for refresh (see [`evals/README.md`](evals/README.md)).
- **Document & budget guard (`scripts/check-docs.sh`)** — enforces tiered budgets (with 90% alerts, Eval baseline gap & active spec backlog alerts), single-line length caps, relative link and exact `#anchor` integrity, and bilingual README sync.
- **Replacement manifest validator (`scripts/check-change.py`)** — portable `schema: 2` thin-manifest + auto-diff scanner (`--root <project>`, `--draft`, manifest-only SHA pinning).
- **Offline deterministic unit tests** — zero-model regression suites covering the unified review pre-check/packer, stateless JIT arbiter wrapper, native-graph wave queue calculator, doc checks, eval runner, adoption, and change validation (`test-review-prep.py`, `test-consult-arbiter.py`, `test-wave-ready.py`, `test-check-docs.py`, `test-run-eval.py`, `test-adopt.py`, `test-check-change.py`).

<!-- s:map -->
## Repository Map

| Path | Responsibility |
|---|---|
| `SKILL.md` | Single entry point, role short-circuit guards, run loop, routing matrix, and exception protocol |
| `AGENTS.md`, `CLAUDE.md` | Repository maintenance rules & 3-question anti-bloat gate; `CLAUDE.md` imports `AGENTS.md` |
| `references/README.md` | Four-layer architecture, role boundaries, and reading-order map |
| `references/00-constitution.md` | L0: 8 iron rules (`L0-1`–`L0-8`, user-only edits via `L0-8`) |
| `references/10-stages.md` | L1: 4 stage contracts, core glossary, and workspace/delivery preconditions |
| `references/15-records.md` | L1: 4 record carriers (living docs/specs/ADRs/issues-PRs), contiguous 4-section records, D0–D7 logs, native PR association, and close-out |
| `references/20-decisions.md` | L2: D0–D7 hard gates (incl. Wave dispatch & charter exception), interaction cards, and label confirmations |
| `references/25-standards/` | 11 built-in domain standards (`spec-governance`, `hive-critique`, `hive-delivery`, `review-contract`, `adr`, `labels`, `release`, `split-planning`, `parent-issue`, `ui-handoff`, `change-protocol`) |
| `references/30-playbooks/` | 4 non-binding reference playbooks (`new-spec`, `direct`, `issue`, `worktree`) |
| `references/40-cases/` | L4: 33 incident & drill cases (narrative + proposals, never authority on their own) |
| `references/50-adapters/` | Pointer-only adoption contract, 9-line profile template, and `scripts/adopt.py` guide |
| `assets/cover/`, `assets/logo/` | V3 Hive Mind cover banner (`hive-mind-cover.jpg`) + approved `A1 + D` logo kit, icon ladder, and `manifest.json` |
| `docs/decisions/` | Cross-task Architecture Decision Records (ADRs) and index |
| `docs/archive/v1/` | Archived v1 documents & frozen `rationale.md` (historical reference only) |
| `docs/maintainer-notes.md` | Local symlink wiring and repo history |
| `evals/` | 37 behavioral eval scenarios, sanitized baselines, and `evals/README.md` |
| `scripts/` | `specflow_meta.py`, `check-docs.sh` / `check_docs.py`, `check-change.py`, `adopt.py`, `run-eval.py`, `review-prep.py`, `consult-arbiter.py`, `wave-ready.py`, and offline unit tests |

The README introduces the system; follow `SKILL.md` to each sole canonical owner.

<!-- s:contributing -->
## Contributing & License

Open an issue or PR. Keep every rule in one canonical owner, apply the three-question anti-patch-treadmill check before adding text, record new failure modes in `references/40-cases/`, run `scripts/check-change.py` for replacement changes, update both READMEs together, and pass `bash scripts/check-docs.sh`.

MIT — see [LICENSE](LICENSE).
