---
description: "Writing CLAUDE.md project memory: content rules, copy-paste templates (root, global, local), imports, AGENTS.md compatibility, auto memory, and /init. Read when creating or revising a project's CLAUDE.md."
read_when:
  - "always — core chapter, needed for every project's initial setup"
topics: [claude-md, memory, agents-md, auto-memory, templates, init]
verified: 2026-12-02
claude_code_version: "2.1.334"
---

# Chapter 2: CLAUDE.md & Memory

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [Architecture](01-architecture.md) · **Next:** [Rules](03-rules.md)

CLAUDE.md is loaded into every request. It defines what Claude always knows about your project. Alongside it, **auto memory** lets Claude accumulate its own notes per repository.

## Guidelines for CLAUDE.md

- **Target under 200 lines.** Official docs say "target under 200 lines per CLAUDE.md file" — longer files consume more context and reduce adherence. Claude Code warns at startup and in `/status` when one instruction file is over the recommended length, or when CLAUDE.md files, rules, and imports together exceed a combined limit; a file over 4 MiB is skipped entirely. A subdirectory CLAUDE.md or CLAUDE.local.md that loads on demand (with the files it imports) is truncated past a per-file limit (2.1.309+): 40,000 characters with a 200K context window, 150,000 with a 1M window (200,000 on Opus 4.6 / Sonnet 4.6) — Claude receives only the start plus a note to read the rest. Nested and path-scoped rules files have the same limit ([Ch. 3](03-rules.md)).
- **Only what Claude couldn't work out from the code** (official best-practices test): how to confirm work in this repo (the exact test, typecheck, and lint commands, and how to run one test file), places where the code is misleading, decisions that aren't in the repo, and anything you've had to correct twice already.
- **Spend the lines on gotchas, not on the obvious.** Official guidance for Claude 5-generation models (blog, July 2026): keep CLAUDE.md lightweight, say briefly what the repo is for, and spend most tokens on non-obvious constraints inside the codebase. Don't state what Claude can see by looking at the file system or the repo — Anthropic removed over 80% of Claude Code's own system prompt for these models with no measurable loss, and over-constrained instruction files give Claude overlapping, conflicting guidance it must think through before acting.
- Move procedures and reference material to [skills](08-skills.md) (on-demand loading) or [path-scoped rules](03-rules.md). If you have several unique instructions on how to verify work, create a verification skill and reference it from CLAUDE.md (official guidance, blog July 2026) — name it `verify` so Claude runs it right before each commit (2.1.286+; not for docs- or test-only changes; the skill must be a project, personal, or enterprise skill that Claude can invoke, and `includeGitInstructions` must stay on — [Ch. 18](18-verification-shipping.md)).
- Use imperative language: "Use X" and "Never do Y" — not "It would be nice if..."
- Write instructions concrete enough to verify: "Use 2-space indentation", not "Format code properly".
- **Give Claude a check, not a pep talk.** Name what "done" looks like and the command that proves it, and ask for evidence — the command Claude ran and its output — rather than a bare "all tests pass". Say when to stop and ask: before destructive actions, or when Claude can't continue without you. Keep permission prompts on for destructive commands.
- **Drop the advice current models no longer need** — see [What you can stop writing](#what-you-can-stop-writing) below. `/doctor prompt-audit` flags such lines.
- **CLAUDE.md is context, not enforcement.** If something must happen at a specific point (format after every edit, block commits to main), use a [hook](07-hooks.md) or a [permission rule](04-permissions.md) — Claude cannot "forget" a hook. Prohibitions belong in CLAUDE.md mainly when they can't be enforced mechanically; a rule that a hook or deny rule already enforces gets at most one line here (as in the template's `## Git` line), so Claude doesn't walk into the block and the auto-mode classifier, which reads CLAUDE.md, sees it too ([Ch. 4](04-permissions.md#permission-strategy)). The official test runs both ways: if you keep adding emphasis to a CLAUDE.md line and Claude still misses it, the line belongs in a hook; if a hook only expresses a preference, delete it and let Claude decide.
- Use `@path/to/file` import syntax to reference other files without duplicating content. Note: imports still load at launch, so they organize content but don't save context.
- **Block-level HTML comments are stripped** before CLAUDE.md is injected. Use `<!-- maintainer notes -->` for human-only annotations that don't cost tokens. Comments inside code blocks are preserved, and comments stay visible when Claude opens the file with the Read tool.
- **Compaction behavior:** the project-root CLAUDE.md is re-injected after `/compact`. Nested CLAUDE.md files and path-scoped rules reload on demand, when Claude next reads, writes, or edits a file in their scope. Conversation-only instructions do not survive compaction — promote important ones to CLAUDE.md.
- **Audit periodically.** `/doctor` proposes trimming checked-in CLAUDE.md content Claude can derive from the codebase (directory layouts, dependency lists, architecture overviews) while keeping pitfalls, rationale, and non-default conventions. `/doctor prompt-audit [path]` (2.1.283+) checks CLAUDE.md, CLAUDE.local.md, AGENTS.md, rules, skills, commands, subagents, and output styles for instructions written for older models, references to files or commands that no longer exist, and files that contradict each other; it reports findings with proposed edits and changes nothing until you ask.

### What you can stop writing

The official best-practices page lists advice that current models have made unnecessary. Remove these from CLAUDE.md, rules, and saved prompts:

| Old habit | Do this instead |
|-----------|-----------------|
| `IMPORTANT`, ALL CAPS, or repeated emphasis on a line Claude keeps missing | Word it plainly; emphasis makes Claude over-apply the rule. If it can't bend, make it a hook or a deny rule; if it's getting lost, shorten the file |
| "think hard", "think step by step", "be thorough" | Set the effort level (`/effort`); `ultrathink` still asks for deeper reasoning on one turn |
| "keep going", "loop until done", "don't be lazy" | Give Claude a check to pass. If a run stops short, say `continue`; for unattended runs use `/goal` or a `Stop` hook ([Ch. 7](07-hooks.md)) |
| Architecture and file-layout descriptions | Claude reads the repo itself — write down only what isn't in it |

### When to add to CLAUDE.md

Add a line when you have corrected the same thing twice (official: "anything you've had to correct twice already"), or when a review catches something Claude should have known about this codebase. Route repeated feedback by who needs to read it: a convention goes in CLAUDE.md, a review-only rule in `REVIEW.md`, how to start and exercise the app in the `verify` skill ([Ch. 16](16-project-documentation.md), [Ch. 18](18-verification-shipping.md)).

## Template: Root CLAUDE.md

```markdown
# Project: [PROJECT NAME]

[One line: what this project is and who uses it.]

## Stack & commands

- [Framework/runtime version only where Claude can't read it from the manifest]
- `[build command]` — build
- `[test command path/to/file]` — run one test file (prefer this over the full suite)
- `[lint command]` / `[typecheck command]`
- Required env vars for local dev: [NAME], [NAME] — this list is the source Claude uses; people maintain `.env.example`

## Conventions that differ from defaults

- [e.g. "All shared types live in src/types.ts — never define them elsewhere"]
- [e.g. "Named exports only; no default exports"]
- [Error-handling pattern that isn't obvious from the code]

## Gotchas

- [e.g. "`scripts/legacy-sync.sh` looks unused — the nightly cron needs it"]
- [e.g. "Tests need a local Redis on 6379 — run `make redis` first"]

## Verification

- Done means: build passes, `[test command]` is green, lint is clean. Show the command you ran and its output as evidence.
- To start and exercise the app end to end, use the `verify` skill (.claude/skills/verify/).
- If a check still fails after three rounds of fixes, stop and ask me.
- Flaky tests: don't skip them, add sleeps, or retry until green. Find the root cause, or delete the test and write down why.

## When to stop and ask

- Before anything destructive: deleting data, force-pushing, changing anything outside this repository.
- End every run with three headings: Blocked on me, Changed, Found.

## Git

- [Commit format, e.g. conventional commits]
- Branch from `[main]`; never commit directly on `[main]`; never force-push
- Never commit `.env*`, credentials, or generated secrets

## Security

- [Only project-specific rules Claude can't read from the code, e.g. "tokens for [service] come from [secret store], never from `.env`"; delete this section if there are none]
```

What changed versus older templates, and why (all official):

- **No generic security advice.** Lines like "never hardcode secrets" or "validate user input" state what Claude already does and fail the content rule above (only what isn't in the repo); `## Security` holds project-specific facts or is deleted.
- **Env vars: names in CLAUDE.md, values and `.env.example` with people.** Under the [Chapter 4](04-permissions.md) template `Read(.env*)` blocks reading `.env.example` and the [Chapter 7](07-hooks.md) file-protection hook blocks writing it, so Claude can neither read nor update that file. Keep the variable names in the Commands list above and update both when a variable is added.

- **No directory tree, no dependency list.** Both are derivable from the repo; the best-practices page says "Claude reads the repo itself. Only write down what isn't in there", and `/doctor` trims exactly this content. A `## Gotchas` section replaces them.
- **`## Verification`** follows the best-practices page ("the single most useful line in your `CLAUDE.md` is the command that runs" your check; ask for evidence) and the Claude Code team's own practice (blog, November 2026): the `verify` skill, a three-round cap before a human is brought in, and no skipping or retrying flaky tests. These are prose rules — to *enforce* a passing check, use a `Stop` hook ([Ch. 7](07-hooks.md)).
- **No "keep going" line.** The September 2026 Opus 5.5 post suggested one; the current best-practices page lists it under advice to drop, because it is "more likely to cause over-work than fix a stall". The stop-before-destructive rule and the end-of-run format from that post stay. Edit them to taste — for pair programming you may prefer "give a one-line plan before starting and a short recap at the end".
- **Git section only states your conventions.** Claude Code already injects built-in commit/PR instructions and a git status snapshot. If your project uses its own git workflow skills, set `"includeGitInstructions": false` in settings — this also removes the git status snapshot and the instruction to run a `verify` skill before each commit. To change or hide the `Co-Authored-By` trailer and PR attribution, set the `attribution` object or `"attribution": false` (2.1.281+; older versions skip a settings file containing the `false` form, so in shared files use `"attribution": {"commit": "", "pr": "", "sessionUrl": false}`).

## Template: Global ~/.claude/CLAUDE.md

```markdown
# Personal Preferences

## Communication
- Be direct and concise; lead with the result
- Mark anything you couldn't confirm, and say where you looked

## Code Style
- Write code that reads like the surrounding code: match its comment density, naming, and idiom
- Prefer early returns over deep nesting
- Don't add docstrings/comments to code you didn't change

## Safety
- Never run destructive commands without asking
- Never modify .env files without approval
- Show diffs before committing
```

## Template: CLAUDE.local.md (gitignored, personal)

```markdown
# Local Development Notes

## My Environment
- Database on localhost:[port]
- Staging URL: [url]

## Personal Reminders
- [Module X] is being refactored — check with [person] before changing
```

Add `CLAUDE.local.md` to `.gitignore`. If you work across multiple git worktrees, note that a gitignored `CLAUDE.local.md` exists only in the worktree where you created it — import a home-directory file instead: `@~/.claude/my-project-instructions.md`.

## Import Syntax

```markdown
See @README.md for project overview.
See @package.json for available commands.
- git workflow: @docs/git-instructions.md
```

- Relative paths resolve relative to the file containing the import.
- Imports can nest up to 4 hops deep.
- Paths inside backticks or code blocks are **not** imported — wrap a path in backticks to mention it literally. A path wrapped in quotes is never imported; escape spaces in a path with a backslash (`@Design\ Docs/api.md`).
- The first time Claude Code sees a *project* file importing paths outside the working directory, it shows an approval dialog. Imports in your own `~/.claude/CLAUDE.md` and `~/.claude/rules/` load without the dialog (except in Cowork desktop sessions).

## AGENTS.md — Cross-Tool Compatibility

**Claude Code reads `AGENTS.md` natively (2.1.277+; on Bedrock, Vertex AI, Foundry, LLM gateways, and telemetry-off sessions since 2.1.281).** The default rule is: if there is no `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` in the working directory or any directory above it, Claude reads every `AGENTS.md` and `.claude/AGENTS.md` on that path instead (an interactive session prints `no CLAUDE.md found; AGENTS.md loaded: …`). Your `~/.claude/CLAUDE.md`, managed CLAUDE.md, and `.claude/rules/` don't count and keep loading alongside it. A subdirectory's `AGENTS.md` loads when Claude opens a file there with the Read tool and that subdirectory has no CLAUDE.md of its own.

**Recommended default:** keep one shared `AGENTS.md` for every coding agent and add a `CLAUDE.md` only when you have Claude-specific content — in which case import the shared file:

```markdown
@AGENTS.md

## Claude Code

Claude-specific overrides go here.
```

With a `CLAUDE.md` present, Claude reads only CLAUDE.md files (plus whatever they import). To read both files always, read only CLAUDE.md, or read only managed instructions, change **Project instructions** in `/config`: `claude-md-or-agents-md` (default), `claude-md-and-agents-md` (each directory's CLAUDE.md first, then its AGENTS.md; an imported or symlinked AGENTS.md isn't read twice), `claude-md`, `managed-only`. The same value can be set in `~/.claude/settings.json`, a `--settings` file, or managed settings — never in project or local settings, where it's ignored (before 2.1.285 the plugin ID was `agents-md@builtin`):

```json
{
  "pluginConfigs": {
    "cc-plugin-agents-md@builtin": {
      "options": { "instructionFiles": "claude-md-and-agents-md" }
    }
  }
}
```

Limits of the native path (official): `AGENTS.local.md`, `AGENTS.override.md`, and anything under `.agents/` are not read; `InstructionsLoaded` hooks don't fire for an AGENTS.md read this way; AGENTS.md in `--add-dir` directories doesn't load even with `CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD`; and because `CLAUDE.local.md` counts as a CLAUDE.md, adding one to a repo that relies on `AGENTS.md` silently switches Claude to CLAUDE.md-only unless you set `claude-md-and-agents-md`.

**Escape hatch — symlink** (`ln -s AGENTS.md CLAUDE.md`) still works when nothing Claude-specific is needed, with two documented constraints: the Edit and Write tools refuse to write through a symlink (Claude is told to edit `AGENTS.md` instead), and on Windows a committed symlink checks out as a one-line text file unless `core.symlinks` is enabled — use the import there.

**Remove older workarounds:** a `SessionStart` hook that prints `AGENTS.md` now adds a second copy to context — delete it. A `CLAUDE.md` that merely says "read AGENTS.md" in prose should become `@AGENTS.md` or be deleted. Verify with `/context all` → **Memory files** or `/memory` (both list a directly-read AGENTS.md since 2.1.280).

**Migrating from other tools:** `/init` reads `.cursor/rules/` or `.cursorrules` and `.github/copilot-instructions.md` by default, and additionally `AGENTS.md`, `.devin/rules/`, `.windsurf/rules/` or `.windsurfrules`, and `.clinerules` when `CLAUDE_CODE_NEW_INIT=1` is set. `/import [codex|gemini|cursor] [--dry-run] [--yes]` (2.1.213+; Cursor 2.1.265+; not available on Bedrock, Agent Platform, Foundry, Claude Platform on AWS, or the Claude apps gateway, or when feature-flag fetching is turned off) carries over a whole configuration — instruction files appended to the matching CLAUDE.md, plus MCP servers, commands, subagents, and skills.

## `/init` — Project Setup

For a new or unfamiliar project, prefer `/init` over hand-writing CLAUDE.md. The interactive multi-phase flow (behind an env var you can also set in a settings file's `env` block) asks which artifacts to set up (CLAUDE.md files, skills, hooks, a personal gitignored `CLAUDE.local.md`), explores the codebase with a subagent, fills gaps with follow-up questions, and presents a reviewable proposal before writing anything:

```bash
CLAUDE_CODE_NEW_INIT=1 claude
> /init
```

If a `CLAUDE.md` already exists, `/init` suggests improvements rather than overwriting it. After `/init`, run `/doctor` once to trim what Claude could derive from the codebase.

## Auto Memory

Alongside the CLAUDE.md you write, Claude writes notes for itself across sessions (**on by default** in local sessions; off by default in self-hosted environments outside Claude Tag sessions, and it can be turned *off* but not back *on* from a background session or a session started by another Claude Code session).

- **Location:** machine-local at `~/.claude/projects/<project>/memory/`, where `<project>` is derived from the git repo — all worktrees and subdirectories of one repo share one memory directory. Outside a git repo, the project root is used instead. With `CLAUDE_CODE_PROJECT_DIR_NAME` set beside `CLAUDE_CONFIG_DIR` (2.1.234+), every project launched with that config directory shares one memory directory.
- **What's loaded at session start:** the first 200 lines / 25KB of `MEMORY.md` (an index Claude maintains); Claude Code reminds Claude to shorten it near the limit and errors past it. Topic files load on demand. The main conversation's auto memory is not loaded into subagents (forks excepted).
- **What Claude saves:** four kinds of notes, recorded as a `type` field in each file's frontmatter — `user` (your role and preferences), `feedback` (corrections and confirmed approaches), `project` (ongoing work and decisions not derivable from code or git history), `reference` (where to find things outside the project). It skips anything derivable from the codebase and anything your CLAUDE.md already says.
- **Audit:** run `/memory` to browse memory files, open them in your editor, or toggle the feature. Everything is plain markdown you can edit or delete (memory file frontmatter carries an ISO `modified` timestamp since 2.1.214).
- **Disable:** `"autoMemoryEnabled": false` in settings, or `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`.
- **Custom location:** `autoMemoryDirectory` setting (absolute or `~/` path). When set in project settings, it's honored only after you accept the workspace trust dialog, and not at all while `permissions.blockReadsOutsideWorkingDirectories` is on.

When you ask Claude to "remember" something mid-session, it saves to auto memory. To put it in CLAUDE.md instead, say "add this to CLAUDE.md".

CLAUDE.md is what *you* tell Claude. Auto memory is what *Claude tells itself*. Both load into every session.

**Subagent memory:** subagents can have their own persistent memory directories via the `memory:` frontmatter field — see [Chapter 9](09-subagents.md#persistent-memory).

## Managed / org-wide CLAUDE.md

Organizations can deploy a CLAUDE.md at the managed policy location (cannot be excluded by users), or inline it via the `claudeMd` key in `managed-settings.json`. Use managed *settings* for enforcement (deny rules, sandbox) and managed *CLAUDE.md* for behavioral guidance.

## Troubleshooting

- **Claude ignores instructions:** run `/context all` and check **Memory files** (in fullscreen mode plain `/context` collapses that list) — if the file isn't listed, Claude can't see it (`/memory` lists *locations*, including files that don't exist yet). A nested CLAUDE.md doesn't appear there; it prints a `Loaded` line when it loads on demand. Watch for an `Instruction file not loaded` notice at startup. A nested CLAUDE.md over the per-file limit above delivers only its start. Then: make instructions more specific; remove conflicts between files (Claude may pick one arbitrarily); if your rule competes with Claude Code's built-in commit/PR guidance, turn that off with `includeGitInstructions: false` (which also drops the git status snapshot and the run-`verify`-before-commit instruction); if it must always happen, make it a hook. CLAUDE.md is delivered as a user message after the system prompt — for system-prompt-level instructions in scripts, use `--append-system-prompt`.
- **File too long (>200 lines):** run `/doctor` for proposed trims; move topic content to path-scoped rules or skills.
- **Stale or contradictory instructions:** `/doctor prompt-audit` (2.1.283+).
- **Instruction "lost" after `/compact`:** it was conversation-only, in a nested CLAUDE.md, or in a path-scoped rule that hasn't matched a file since — see compaction note above.
- **AGENTS.md not loading:** a `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` on the path takes precedence; check `claude --version` ≥ 2.1.277 (2.1.281 on Bedrock/Vertex/Foundry) and the **Project instructions** value in `/config`.

---

**Sources (official):**
- [Memory (CLAUDE.md, AGENTS.md, rules, auto memory)](https://code.claude.com/docs/en/memory)
- [Best practices — keep CLAUDE.md short, evidence, deterministic vs non-deterministic instructions, what you can stop doing](https://code.claude.com/docs/en/best-practices)
- [Settings reference — `includeGitInstructions`, `attribution`, `pluginConfigs`](https://code.claude.com/docs/en/settings-reference)
- [Commands — `/init`, `/import`, `/doctor prompt-audit`](https://code.claude.com/docs/en/commands)
- Official guidance (blog): [The new rules of context engineering for Claude 5 generation models (July 2026)](https://claude.dev/blog/the-new-rules-of-context-engineering-for-claude-5-generation-models/) · [Getting the most out of Opus 5.5 (September 2026)](https://claude.dev/blog/getting-the-most-out-of-opus-5-5/) · [How the Claude Code team thinks about verification (November 2026)](https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/)

**Next:** [Chapter 3: Rules →](03-rules.md)
