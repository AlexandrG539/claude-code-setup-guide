---
description: "Project documentation for AI agents: layered structure (CLAUDE.md → rules → skills → docs/ with a router index), on-demand navigation via read-when triggers, a machine-readable change→doc trigger map, and REVIEW.md review rules and where repeated feedback goes, and an AI maintenance workflow that keeps docs in sync with code — content rules, freshness stamps, validation and drift hooks, an /update-docs skill, and scheduled doc-sync agents. Read when project knowledge outgrows CLAUDE.md or docs drift from the code."
read_when:
  - "the project needs documentation that agents can find and load on demand"
  - "project knowledge outgrows CLAUDE.md (architecture, domain, status docs)"
  - "docs have drifted from the code or tech stack, or a doc-maintenance workflow is being set up"
topics: [documentation, docs-structure, progressive-disclosure, navigation, review-md, drift, doc-sync, freshness, maintenance]
verified: 2026-12-02
claude_code_version: "2.1.334"
---

# Chapter 16: Project Documentation for Agents

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [Reference](15-reference.md) · **Next:** [Cloud Sessions & Scheduled Tasks](17-cloud-sessions-routines.md)

Most projects need documentation beyond CLAUDE.md — architecture decisions, domain knowledge, development status — that agents must find on demand without loading it all into context. This chapter gives one default structure, one navigation pattern, and a maintenance workflow that keeps docs in sync with the code. The core failure mode it defends against is **drift**: a doc that contradicts the code is worse than no doc, because agents trust it.

Two principles drive everything below (both from official guidance):

1. **Split by relevance frequency, not by topic** (paraphrasing the memory docs). Always-relevant facts load every session; everything else loads on demand.
2. **Document only what the code can't say.** Anything Claude can re-derive from the codebase (directory layouts, dependency lists, code-level architecture) is a drift bomb — it duplicates a source of truth that will move without it.

## Where Each Kind of Knowledge Lives

| Knowledge | Home | Loaded | See |
|-----------|------|--------|-----|
| Facts every task needs (stack, commands, conventions) | Root `CLAUDE.md`, <200 lines | Every session | [Ch. 2](02-claude-md-memory.md) |
| Area-specific conventions | Subdirectory `CLAUDE.md` / path-scoped rules | When files in that area are read | [Ch. 3](03-rules.md), [Ch. 12](12-monorepo-parallel.md) |
| Procedures (deploy, release, review) | Skills | When invoked or matched | [Ch. 8](08-skills.md) |
| Long-form knowledge: architecture, domain, integrations, status | `docs/` with a router index | When the task matches a read-when trigger | This chapter |

**Default:** don't create `docs/` until you have knowledge that fails all three earlier homes — too long for CLAUDE.md, not tied to one directory, not a procedure. A small project is often fully served by CLAUDE.md plus one or two skills. **Escape hatch:** if the repo already has human-oriented docs, don't move them — add the router and frontmatter described below on top.

The official relocation signal for the CLAUDE.md → skill boundary: a CLAUDE.md section that has grown into a *procedure* rather than a *fact* becomes a skill. The CLAUDE.md → docs boundary: a *fact* that needs more than a few lines of explanation becomes a doc, with a one-line pointer left behind.

## What Belongs in Agent Docs — and What Never Does

Write down only what is **not derivable from the code**:

| Include | Exclude (agents re-derive these) |
|---------|----------------------------------|
| Why decisions were made (rationale, rejected alternatives) | Directory layouts, file listings |
| Pitfalls and non-obvious constraints ("X looks unused but the cron job needs it") | Dependency lists (manifests are the source of truth) |
| Domain knowledge not visible in code (business rules, external-system quirks) | Code-level architecture summaries readable from the code |
| Non-default conventions and their reasons | API signatures (generate or link instead) |
| Project stage, goals, roadmap — things only humans know | Anything that changes weekly without a maintenance mechanism |

`/doctor` applies exactly this split to a checked-in CLAUDE.md: it proposes trimming content Claude can derive from the codebase while keeping pitfalls, rationale, and non-default conventions. Use it after `/init` and periodically. `/doctor prompt-audit [path]` (2.1.283+) is the companion for staleness: it reports references to files or commands that no longer exist, files that contradict each other, and instructions written for older models across CLAUDE.md, AGENTS.md, rules, skills, commands, and subagents — proposing edits, changing nothing until you ask. Point it at `docs/` too (`/doctor prompt-audit docs`) when docs carry instructions.

**Review rules are a separate doc type — `REVIEW.md`.** See the next section.

**Time-sensitive content:** structure evolving topics as a `## Current method` section plus a collapsed `## Old patterns` section carrying deprecation dates (e.g. a `<details>` block labeled "Legacy v1 API (deprecated 2025-08)"). History survives without staling the main content, and an agent skimming the doc cannot mistake the old way for the current one.

## Review Rules and Repeated Feedback

Official guidance (blog, October 2026) is to add a `REVIEW.md` at the repository root and "move repeated review comments into it"; on a protected default branch, subdirectory `REVIEW.md` files add checks for changes under that path. When the same feedback keeps coming back, route it by who needs to read it (official table, blog November 2026):

| What keeps repeating | Put it in | Read by |
|----------------------|-----------|---------|
| A convention that code should follow | `CLAUDE.md` | Claude Code, local `/code-review`, Code Review, PR Steward |
| A rule about how PRs get reviewed | `REVIEW.md` | Code Review, PR Steward, and local `/code-review` (2.1.333+, see below) |
| How to start and exercise the app | `.claude/skills/verify/SKILL.md` | Claude Code when it verifies a change |
| How PRs here should be looked after | `.claude/skills/steward/SKILL.md` | `/ship`, `/steward`, PR Steward |

The last two rows and the shipping flow are covered in [Ch. 18](18-verification-shipping.md).

**What reads `REVIEW.md`:** the managed Code Review service reads `REVIEW.md` and `CLAUDE.md`. The local `/code-review` skill follows the root `REVIEW.md` on the repository's default branch since 2.1.333 and `REVIEW.md` files in folders above a committed change since 2.1.334 — per the changelog; the docs pages (and the November 2026 post, which this table adapts) still say it reads only CLAUDE.md, so on older versions put rules you need in local review into CLAUDE.md.

**A change must not be able to edit the check that judges it.** Code Review reads `REVIEW.md` from the pull request's base branch or the default branch, never from the pull request's own changes — merge a `REVIEW.md` change first, and protect the default branch (some instructions, such as excluding paths and capping nits, are honored only from a protected default branch).

### Template: `REVIEW.md`

```markdown
# Review instructions

## What Important means here
Wrong results, leaked data or anything that blocks a rollback.
Style and naming are Nit at most.

## Always check
- Database queries are scoped to the caller's tenant.
- New API routes have an integration test.

## Keep it quiet
- Report at most five Nits.
- Skip generated files and lockfiles.
- Behavior claims need a file and line.
```

(Official sample, blog November 2026 — replace the two "Always check" lines with your own.) Rules for maintaining it, from the Claude Code team's practice (blogs, November 2026):

- **Promote a comment to a rule only when the pattern recurred on at least two PRs and is identifiable from a diff;** a person approves the PR that adds the rule. Delete rules as needed — "test suites, verification steps and .md files only grow if you let them".
- **Give each check a trigger readable from the diff** when the list grows, so the reviewer checks only the items whose trigger matches the change (the team's reliability checklist has 39 such items; a typical diff matches 3 to 10).
- **Tune one reviewer instead of stacking a second one** on top of it.

## Structure: One Router, Flat Topic Files

```
docs/
├── README.md            # Router: what exists + read-when table (the only file agents read blind)
├── architecture.md      # One topic per file
├── domain-billing.md
├── integrations.md
└── status.md            # Project stage, current focus, known gaps
```

Rules, all from official skill-authoring guidance (skills are Anthropic's documented progressive-disclosure format; the same limits apply to any file an agent loads on demand):

- **One topic per file, under 500 lines.** Split before you exceed it.
- **One level deep.** Every doc is linked directly from the router. Agents may preview nested references with `head -100` and act on incomplete information — don't build chains of docs pointing at docs.
- **Table of contents at the top of any file over ~100 lines**, so a partial read still reveals the full scope.
- **Front-load triggers.** The first sentence of a description must say *when to read the doc*, not summarize it. (For skills this is enforced by budget: the listing truncates combined `description`/`when_to_use` text at 1,536 chars per skill and caps the whole listing at 1% of the context window, dropping the least-invoked skills' descriptions first — see [Chapter 8](08-skills.md#context-efficiency).)

### Template: `docs/README.md` router

```markdown
# Project Docs

Index for agents and humans. Read the matching doc before working in its area;
skip the rest. Keep this table in sync with the files (validated by hook).

| Doc | Covers | Read when |
|-----|--------|-----------|
| architecture.md | Service boundaries, data flow, why-not-X decisions | Changing cross-service behavior or adding a service |
| domain-billing.md | Billing rules, proration edge cases, tax quirks | Touching payments, invoices, or subscriptions |
| integrations.md | External APIs: auth, rate limits, sandbox gotchas | Calling or mocking a third-party service |
| status.md | Project stage, current focus, known gaps, non-goals | Planning work, or judging whether a gap is known |
```

### Scaling: section indexes (past ~15 docs)

One router table gets noisy past roughly 15 docs. Then — and only then — split into section indexes: `docs/INDEX.md` routes to `docs/<section>/INDEX.md`, which routes to docs. Rules that keep this cheap:

- **At most two hops, every hop an explicit table** with a one-line read-when description per entry — never a doc the agent must skim to find the next link.
- **Keep each index under ~40 lines**, so a hop costs a few hundred tokens.
- Add the navigation rule to the root router: *"Never browse docs file-by-file — route via the indexes."*
- The one-level-deep rule still governs *content*: docs never chain to other docs the reader must follow; only indexes point at docs.

### Template: doc frontmatter

```markdown
---
description: "Billing domain rules: proration, tax edge cases, refund constraints. Read when touching payments, invoices, or subscriptions."
read_when:
  - "touching payments, invoices, or subscriptions"
verified: 2026-07-15          # last date a human or agent checked this against the code
sources:                      # change→doc trigger map: what this doc makes claims about
  - "src/billing/**"
  - "package.json"            # stack claims
  - "Stripe API v2026-06"     # external contracts (not matchable, but tells the updater what to check)
---
```

The `verified` stamp is the freshness mechanism the maintenance workflow reads and updates. `sources` is the **change→doc trigger map** — glob paths (plus external contracts) the doc makes claims about. One field, three consumers: the drift hook (a changed path matching a doc's sources marks that doc suspect), the `/update-docs` skill (`git log` the sources since the stamp), and a human asking "what must I update when I change X". Keep globs narrow — `src/**` on every doc makes every change suspect and the map useless. Optionally render an aggregated "what changed → which doc" table in the router for humans, but *generate it from the frontmatter* — hand-maintaining the mapping in two places is itself doc drift.

## Navigation: Making Agents Use the Docs

Docs that agents don't load are dead weight; docs loaded wholesale are context bloat. The default wiring is two lines in CLAUDE.md plus the router:

```markdown
## Project Docs

Before working in an area, check the read-when table in `docs/README.md` and read
only the matching doc. Trust code over docs on conflict — and flag the mismatch.
```

That costs ~3 lines of always-loaded context; everything else is pay-per-use. The "trust code, flag mismatch" instruction turns every agent session into a passive drift detector.

**Escape hatch — path-scoped rule** instead of the CLAUDE.md section, when docs map cleanly to code areas ([Ch. 3](03-rules.md)):

```markdown
---
paths: ["src/billing/**"]
---
Read docs/domain-billing.md before modifying billing code.
```

A path-scoped rule loads when Claude uses Read, Write, or Edit on a matching file, or views one with a single-file Bash command such as `cat`. The rule-based wiring therefore also covers new files created under the globs. Keep the CLAUDE.md pointer when docs don't map to paths (status, roadmap, cross-cutting architecture).

Do **not** use `@docs/...` imports in CLAUDE.md for this: imports load at session launch (recursively, up to 4 hops), so they cost full context every session — the opposite of on-demand.

## The Maintenance Workflow

Five mechanisms, from structural prevention to scheduled repair. The first two make most drift impossible; the last three catch what remains. Adopt them in order — a validator hook on top of derivable-content docs just automates the auditing of drift bombs.

### 1. Prevention: content rules (above)

Non-derivable content only; `Current method` / `Old patterns` for evolving topics; every doc carries `verified` + `sources` frontmatter.

### 2. Docs-as-code review

Official guidance for CLAUDE.md (Steering article, June 2026: "give it an owner, and review changes to it like code") applies to all agent docs: give the docs an owner, check them into git, and review changes to them like code. Prune as well as add: the best-practices test is that a line you keep adding emphasis to belongs in a hook, and a hook that only expresses a preference should be deleted. `/ship` refuses to commit rule files (`CLAUDE.md`, `REVIEW.md`, anything under `.claude/` or `.github/`), so doc-rule changes are committed by a person ([Ch. 18](18-verification-shipping.md)).

### 3. Deterministic checks: hooks with properly set triggers

Prose rules are advisory; hooks are enforced ([Ch. 7](07-hooks.md)). "Update the docs when code changes" written in CLAUDE.md is a policy the model can forget under context pressure — automation means picking the right trigger for each check. The full trigger architecture:

| Trigger | Fires | Catches | Cost / failure mode |
|---------|-------|---------|---------------------|
| `PostToolUse` on `Edit\|Write` of `docs/**` | every doc edit | structural invariants (frontmatter, router links, size) | milliseconds; the edit has already happened, so exit 2 only feeds the error back to Claude |
| `Stop` running the drift check | end of every turn | code changed, mapped doc didn't | one `git diff` + glob match; warns the user (never blocks), noisy on WIP if globs are too broad |
| `PreToolUse` on `git commit` (gate) | per commit | enforces docs-in-same-PR, hard | blocks WIP commits — needs an override tag |
| `/update-docs` skill | on demand | accumulated drift, claim-level | agent tokens |
| Cloud scheduled task (formerly Routine) / CI on merge | per merge or weekly | drift that slipped past everything | PR review load |

The first two are the default; the commit gate is the strict escape hatch; 4–5 are mechanisms below. All hook checks are driven by the same `sources` trigger map from the frontmatter — one mapping, every cadence.

**Validator (PostToolUse)** — ask Claude to generate `scripts/validate_docs.py` enforcing: every `docs/**/*.md` has the frontmatter fields above with parseable `verified` date and `sources` globs, is linked from its index, stays under 500 lines, no broken relative links, and (with section indexes) every index row points at an existing file and vice versa. Give it a `--drift` mode: diff = `git diff --name-only HEAD` (or `--staged`); for each doc whose `sources` globs match a changed path while the doc itself is *not* in the diff, print `DRIFT: <changed path> → <doc> may be stale (verified <date>). Run /update-docs <doc>.` Then:

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "fp=$(jq -r '.tool_input.file_path // empty'); case \"$fp\" in *docs/*.md|*CLAUDE.md) cd \"$CLAUDE_PROJECT_DIR\" && python3 scripts/validate_docs.py 1>&2 || exit 2;; esac"
          }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "out=$(cd \"$CLAUDE_PROJECT_DIR\" && python3 scripts/validate_docs.py --drift 2>&1); [ -z \"$out\" ] || jq -n --arg m \"$out\" '{systemMessage: $m}'"
          }
        ]
      }
    ]
  }
}
```

How the two defaults report: a hook that exits 0 is silent — "Claude never sees stderr from a hook that exits 0" (hooks reference). So the validator sends its errors to stderr and **exits 2**, which on `PostToolUse` shows them to Claude after the edit (the edit itself is not undone), and the Stop check prints one JSON object with `systemMessage`, a warning shown to the user, and exits 0 so the turn still ends. `Stop` takes no matcher. Both need `jq` on `PATH`.

(This guide's own repo runs the validator pattern — `scripts/validate_guide.py` as a PostToolUse hook; it caught real errors while this chapter was being written.)

The Stop-hook drift check stays **non-blocking** by default (to have Claude act on drift itself rather than only warn you, return the text as `hookSpecificOutput.additionalContext` instead of `systemMessage`): most source changes legitimately need no doc update, and a blocking hook that cries wolf trains everyone to route around it. Precision comes from the trigger map, not from blocking — narrow `sources` globs make a drift warning mean something.

**Escape hatch — commit gate** for teams that want docs-in-same-PR enforced, not requested:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "if": "Bash(git *)",
            "command": "command -v jq >/dev/null || { echo 'docs gate: jq not found' >&2; exit 2; }; cmd=$(jq -r '.tool_input.command // empty'); if printf '%s' \"$cmd\" | grep -qE '(^|[;&|[:space:]])git[[:space:]]+([^;&|]*[[:space:]])?commit([[:space:]]|$)' && ! printf '%s' \"$cmd\" | grep -q 'skip-docs'; then cd \"$CLAUDE_PROJECT_DIR\" && python3 scripts/validate_docs.py --drift --staged >&2 || exit 2; fi",
            "onFailure": "block"
          }
        ]
      }
    ]
  }
}
```

`--drift --staged` checks staged changes and exits non-zero on drift, so `exit 2` blocks the commit and feeds the DRIFT lines back to Claude, which must update the mapped docs (or commit with `skip-docs` in the message for genuine WIP). Follow the blocking-hook shell pattern from [Ch. 7](07-hooks.md) exactly — stdin via command substitution, `exit 2` at top level, and `onFailure: "block"` (2.1.295+) so a hook that can't start, times out, or exits with another code doesn't let the commit through. The sample also exits 2 itself when `jq` is missing, because an empty parse would otherwise pass. The `if` filter (`Bash(git *)`) only keeps the script from starting on non-git commands — it is best-effort per the hooks reference, and a narrower `Bash(git commit *)` would skip `git -C <dir> commit` — so the script does the matching: it catches `git commit` anywhere in a compound command and with global options before `commit`, and errs toward running the check (a `git log --grep commit` is checked too).

Two costs to weigh: a `/ship` or `/steward` watch does not start in a repository whose `.claude/settings.json` has a `PreToolUse` or `PermissionRequest` hook on Bash, and the watch's own commits bypass git hooks — if you use them, enforce docs-in-same-PR in CI instead ([Ch. 18](18-verification-shipping.md)). Roll the gate out by logging what it would block before making it block (the Claude Code team's observe → enforce practice, blog November 2026).

Tested 2026-12-02 under `sh` with a stub `validate_docs.py`: validator — clean doc exits 0 silently, invalid doc or CLAUDE.md exits 2 with the error on stderr, non-doc files skipped; drift check — no drift is silent, drift prints valid JSON with `systemMessage` and exits 0; gate — plain, compound (`git add -A && git commit`), `git -C . commit` and leading-space commits block on drift and pass without it, `skip-docs` passes, `ls` / `git status` / `git push` / `git commit-tree` pass, and a missing `jq` or project directory blocks.

### 4. On-demand repair: the `/update-docs` skill

The workhorse. Install as `.claude/skills/update-docs/SKILL.md`; run it after merging significant changes, when the Stop hook flags drift, or when a doc's `verified` stamp looks old.

```yaml
---
name: update-docs
description: |
  Sync project docs with the current code and tech stack. Use after changes
  that touch architecture, public behavior, dependencies, or project status,
  or when a doc's verified stamp predates significant changes in its sources.
  Pass a doc name or changed area as an argument to narrow scope.
allowed-tools: Read, Grep, Glob, Bash(git diff *), Bash(git log *)
---

# Update Project Docs

Sync docs with reality. Scope: $ARGUMENTS (if empty, determine scope from git).

1. **Find what changed.** If no argument given: for each doc, run
   `git log --oneline --since=<its verified date> -- <its sources globs>`.
   Docs whose sources changed since their stamp are the work list — the
   same trigger map the drift hook uses, applied to history instead of
   the working tree.
2. **Map changes to docs** using the read-when table in docs/README.md.
   Changes matching no doc's scope may need a NEW doc — propose, don't
   auto-create, unless the router has a place for it.
3. **Verify each affected doc claim-by-claim** against the current code and
   manifests (package.json, pyproject.toml, lockfiles — the stack's source of
   truth). Fix what drifted. Delete claims that are now derivable from code.
4. **Supersede, don't overwrite**, behavior that changed: move the old way to
   an "Old patterns" section with a deprecation date; describe the new way
   under "Current method".
5. **Bump `verified:`** (today's date) only on docs actually re-verified.
6. **Run the validator** (scripts/validate_docs.py) and fix violations.
7. **Report** a table: doc → status (current / updated / needs human decision),
   with one line per change made. Never invent facts to fill gaps — mark
   unknowns as "needs human input".
```

The `verified`-stamp-vs-git-log comparison in step 1 is what makes this cheap: an unchanged area costs one `git log`, not a re-read of the whole codebase.

For **creating** docs, no separate skill is needed — the rules are structural: new file under `docs/`, frontmatter filled in, row added to the router table, under 500 lines, one level deep. Put those five lines in the router's header comment (as in the template) and the validator enforces the rest.

### 5. Scheduled repair: doc-sync agents

Official docs name **"syncing docs after PRs merge"** as a scheduled-automation use case, and the cloud scheduled tasks page lists "Docs drift" as a worked example: *a schedule trigger runs weekly; the scheduled task scans merged PRs since the last run, flags documentation that references changed APIs, and opens update PRs against the docs repository for an editor to review.* Default: a weekly cloud scheduled task (formerly a Routine; the CLI says "cloud scheduled task" since 2.1.332), created conversationally with `/schedule` (alias `/routines`; see [Ch. 17](17-cloud-sessions-routines.md)):

```
/schedule weekly docs sync: run /update-docs across the repo, open a PR with the
doc changes and a table of what drifted, never push to main
```

Claude then asks about the schedule, repositories, and prompt before saving. Constraints to design around (all official): cloud scheduled tasks are a research preview on Pro, Max, Ultra, Team, and Enterprise, and `/schedule` requires a claude.ai subscription login (not an API key or Bedrock / Agent Platform / Foundry auth); a run is a fresh cloud session that **starts in auto mode** unless auto mode is unavailable (the organization turned it off or the model doesn't support it; the run then keeps the mode it launched in) — a classifier allows or blocks actions, and the run still stops and waits when an action matches an `ask` rule or blocks reach auto mode's repeated-block thresholds — so scope repositories, connectors, and network access to the minimum and don't put an `ask` rule on something the run must do; work is pushed to a `claude/`-prefixed branch unless your prompt says otherwise — keep branch protection on `main`; and the run uses the skills committed to the cloned repository, so `/update-docs` must be committed under `.claude/skills/`. Because `/update-docs` declares `allowed-tools`, also commit `Skill(update-docs)` in `permissions.allow`: since 2.1.325 scheduled tasks and `/loop` ask before running a skill that declares `allowed-tools` or hooks (changelog; it doesn't say whether cloud runs are covered, so add the rule either way). `/schedule list|update|run` manage existing tasks.

**Escape hatches:** `/loop` for a session-local cadence (recurring tasks expire 30 days after creation, 2.1.330+; it needs the same `Skill(update-docs)` allow rule to run unattended), a Desktop scheduled task for a local machine-bound schedule, or a CI job via `claude-code-action` ([Ch. 13](13-editors-cicd.md)) triggered on merge to main, running `/update-docs` headless — prefer this when doc updates must go through the same PR gate as code.

## Which Mechanism When

| Situation | Mechanism |
|-----------|-----------|
| Doc describes something the code already states | Delete it (prevention beats sync) |
| Doc invariants (frontmatter, router links, size) | Validator hook — deterministic |
| Source changed, docs didn't | Stop-hook drift warning (trigger map) → `/update-docs` |
| Team requires docs updated in the same PR, always | Commit-gate hook (`--drift --staged`, exit 2) |
| Big merge / stack upgrade landed | `/update-docs` immediately |
| Nobody remembers to do any of this | Cloud scheduled task opening doc-sync PRs |
| Agent reports doc-vs-code mismatch mid-task | Fix the doc in the same PR as the code |
| The same review comment keeps coming back | `REVIEW.md` rule (after two PRs), or CLAUDE.md if code should follow it everywhere |

## Troubleshooting

- **Agents ignore the docs:** the router pointer is missing from CLAUDE.md, or read-when triggers describe topics instead of situations. Rewrite triggers as "touching X / changing Y".
- **Agents load too many docs:** topics overlap. Merge or re-split so any task matches at most one or two rows.
- **Drift warnings fire on nearly every turn:** `sources` globs are too broad — a doc claiming `src/**` claims everything. Narrow each doc's globs to the paths it actually makes claims about.
- **`/update-docs` rewrites too much:** its scope is the diff since the `verified` stamps — commit doc updates regularly so the window stays small, and keep `sources` paths narrow.
- **Docs keep drifting anyway:** they contain derivable content. Apply the include/exclude table and let `/doctor` demonstrate the technique on CLAUDE.md; run `/doctor prompt-audit` for stale paths and contradictions.
- **Skills nobody invokes:** `/skill-doctor` (2.1.252+) lists each skill's context cost and invocation count — turn off or merge the dead ones.

---

**Sources (official):**
- [Memory — CLAUDE.md content rules, subdirectory loading, imports, /doctor trim, prompt-audit](https://code.claude.com/docs/en/memory)
- [Best practices — keep CLAUDE.md short, hooks vs preferences](https://code.claude.com/docs/en/best-practices)
- [Skills — progressive disclosure, 500-line tip, listing budgets](https://code.claude.com/docs/en/skills)
- [Skill authoring best practices — one-level references, TOCs, time-sensitive content](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices)
- [Hooks reference — events, exit codes](https://code.claude.com/docs/en/hooks)
- [Overview — scheduled automation, "syncing docs after PRs merge"](https://code.claude.com/docs/en/overview)
- [Cloud scheduled tasks (formerly Routines) — "Docs drift" use case, `/schedule`, permission prompts during a run](https://code.claude.com/docs/en/routines) · [Run prompts on a schedule — `/loop`, 30-day expiry](https://code.claude.com/docs/en/scheduled-tasks)
- [Customize Code Review — `REVIEW.md`, which branch it is read from](https://code.claude.com/docs/en/code-review-customize) · [Review locally with /code-review](https://code.claude.com/docs/en/code-review-local) (page predates the 2.1.333/2.1.334 `REVIEW.md` support — see the [changelog](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md))
- [Steering Claude Code (Anthropic blog, June 2026) — CLAUDE.md ownership, skills/hooks/rules split](https://claude.com/resources/articles/steering-claude-code-skills-hooks-rules-subagents-and-more) · [How the Claude Code team does code review (blog, October 2026) — REVIEW.md](https://claude.dev/blog/solving-code-review-at-anthropic/) · [How the Claude Code team thinks about verification (blog, November 2026)](https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/) · [A practical guide to shipping with Claude Code (blog, November 2026) — four-file table, REVIEW.md sample](https://claude.dev/blog/the-work-after-you-open-a-pr/)

All claims verified against these live sources on 2026-12-02. Numeric limits (200/500 lines, 1,536 chars, 1% listing budget, 4 import hops) are official recommendations or configurable defaults, not standards.

**Next:** [Chapter 17: Cloud Sessions & Scheduled Tasks →](17-cloud-sessions-routines.md)
