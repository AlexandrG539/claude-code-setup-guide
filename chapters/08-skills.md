---
description: "Skills and slash commands: SKILL.md format, frontmatter reference, invocation control, arguments and dynamic context injection, bundled skills, and four ready-to-use skill templates. Read when a project has repeated procedures worth encoding as commands."
read_when:
  - "the same instructions or checklist keep being repeated in chat"
  - "a CLAUDE.md section has grown into a procedure rather than a fact"
  - "looking up bundled skills or SKILL.md frontmatter fields"
topics: [skills, slash-commands, skill-md, frontmatter, templates]
verified: 2026-12-02
claude_code_version: "2.1.334"
---

# Chapter 8: Skills & Slash Commands

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [Hooks](07-hooks.md) · **Next:** [Subagents](09-subagents.md)

Skills extend what Claude can do: a `SKILL.md` file with instructions that loads on demand. Claude uses skills when relevant, or you invoke one directly with `/skill-name`.

**Custom commands are merged into skills.** `.claude/commands/deploy.md` and `.claude/skills/deploy/SKILL.md` both create `/deploy` and work the same way. Existing `.claude/commands/` files keep working and support the same frontmatter (except `name` and `paths`), but skills are the recommended form (supporting files, invocation control, subagent execution).

Claude Code skills follow the [Agent Skills open standard](https://agentskills.io), which works across multiple AI tools.

**Before creating skills**, check what your installed [plugins](05-plugins.md) already provide.

## When to create a skill

Create one when you keep pasting the same instructions/checklist/procedure into chat, or when a section of CLAUDE.md has grown into a *procedure* rather than a *fact*. Unlike CLAUDE.md content, a skill's body loads only when used.

## Skill File Structure

```
.claude/skills/
└── my-skill/
    ├── SKILL.md           # Main skill file (required)
    ├── PATTERNS.md        # Supporting reference (optional)
    ├── EXAMPLES.md        # Examples (optional)
    └── scripts/
        └── validate.sh    # Supporting scripts (optional)
```

## Frontmatter Reference (verified December 2026)

```yaml
---
name: skill-name                    # Command name shown in the / menu; defaults to the directory name
description: |
  One-paragraph description of when this skill should be used.
  Claude matches tasks to this description — write it as a trigger,
  not a summary. Put the key use case first (listing cap: 1,536 chars).
# when_to_use: "trigger phrases or example requests"  # appended to description in the listing
# argument-hint: "[issue-number]"    # shown during autocomplete
# arguments: [issue, branch]         # Named arguments → $issue, $branch
allowed-tools: Read, Grep, Bash(git add *)   # PRE-APPROVES these tools for the turn that invokes the skill
# disallowed-tools: AskUserQuestion  # REMOVES tools from the pool until your next message
# model: sonnet                      # Model for the turn when YOU type /name (or the fork's model with context: fork); ignored when Claude invokes the skill
# effort: high                       # Effort for the rest of the current turn (or the fork's effort with context: fork): low | medium | high | xhigh | max
# context: fork                      # Run in a subagent of type `agent` (background by default since 2.1.218)
# background: false                  # Wait for the forked result in the invoking turn (2.1.218+)
# agent: code-reviewer               # Which subagent type to use with context: fork
# disable-model-invocation: true     # Only YOU can invoke (manual /name); description stays out of context
# user-invocable: false              # Only CLAUDE can invoke; hidden from the / menu
# paths: ["src/api/**"]              # Auto-load only when working with matching files (same globs as rules)
# hooks: {...}                       # Hooks registered on invocation, kept for the rest of the session (see Chapter 7)
# shell: bash                        # bash (default) or powershell for !`cmd` injection
---

# Skill Title

[Instructions for Claude when this skill activates]
```

Rules that bite (all documented): the opening `---` must be the file's **first line**, or the whole file is treated as content; a field name must match exactly, hyphens included — unrecognized fields are **ignored without an error**; if the YAML doesn't parse, the skill still loads with no fields set. Boolean fields accept `yes`/`no`/`on`/`off`/`1`/`0` (case-insensitive) alongside `true`/`false` since 2.1.218. `.claude/commands/*.md` files accept the same fields except `name` and `paths`.

Two commonly confused fields, exactly as documented:

- **`allowed-tools` grants permission, it does not restrict.** Listed tools run without prompting **during the turn that invokes the skill**; the grant clears when you send your next message even though the skill content stays in context. Every other tool remains callable under your normal permission rules. Workspace trust does **not** gate this field — a repository skill can grant itself broad tool access, so review `allowed-tools` in checked-in skills before running Claude Code there.
- **`disallowed-tools` restricts**: listed tools are removed from Claude's pool while the skill is active; the restriction clears on your next message.
- **`model` applies only when you type `/name`.** When Claude runs the skill on its own, the session keeps its model, and subagents, forks, compaction, and `/recap` stay on the session's model too (2.1.330+). `context: fork` skills are the exception: there the value is the forked subagent's model.
- **Unattended runs ask first (2.1.325+):** scheduled tasks and `/loop` ask before running a skill that declares `allowed-tools` or `hooks`. Add `Skill(<name>)` to `permissions.allow` ([Chapter 4](04-permissions.md)) for any skill a schedule must run without you.

Invocation control matrix:

| Setting | You can invoke | Claude can invoke | Context behavior |
|---------|----------------|-------------------|------------------|
| (default) | Yes | Yes | Description always in context; body loads when used |
| `disable-model-invocation: true` | Yes | Not on its own | Description NOT in context — saves tokens on every request |
| `user-invocable: false` | No | Yes | Description always in context |

Use `disable-model-invocation: true` for workflows with side effects you want to time yourself (`/deploy`, `/commit`). Use `user-invocable: false` for background knowledge that isn't a meaningful user action. Typing `/name` at the *start* of a message runs the skill directly; `/name` inside a sentence only permits Claude to run it.

**Skill content lifecycle:** once invoked, the rendered SKILL.md stays in the conversation across later turns (write standing instructions, not one-time steps). After auto-compaction the most recent invocation of each skill is re-attached — the first 5,000 tokens of each, 25,000 tokens combined, most recent first.

**Portability (Agent Skills spec):** Claude Code accepts every field above, but claude.ai skill uploads, the Skills API, and packaging with `package_skill.py` from anthropics/skills accept only the spec's six fields — `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools` — and fail with a hard error on anything else. Keep skills you intend to share across tools to those six; Claude Code-only body features such as dynamic context injection don't function in claude.ai chat or through the API.

## Arguments & Substitutions

| Variable | Description |
|----------|-------------|
| `$ARGUMENTS` | Everything typed after the command. If no placeholder receives them, arguments are appended as `ARGUMENTS: <value>` |
| `$ARGUMENTS[N]` / `$N` | Positional argument by 0-based index (`$0`, `$1`, …). Shell-style quoting: `/my-skill "hello world" second` |
| `$name` | Named argument declared in the `arguments` frontmatter list |
| `${CLAUDE_SKILL_DIR}` | Directory containing SKILL.md — reference bundled scripts regardless of cwd |
| `${CLAUDE_PROJECT_DIR}` | Project root (also works inside `allowed-tools` rules) |
| `${CLAUDE_SESSION_ID}` | Current session ID |
| `${CLAUDE_EFFORT}` | Current effort level (`low`…`max`) — adapt instructions to it |

### Dynamic context injection

A line like `` !`git diff HEAD` `` in the skill body is executed **before** Claude sees the content, and replaced with its output — the skill arrives with the current diff already inlined. For multi-line commands open a fenced block with ```` ```! ````. Three documented traps: the inline form is recognized only at the start of a line or after whitespace; a command that exits non-zero **aborts the whole invocation** — except exit code 1 from search and comparison commands (`grep`, `rg`, `find`, `diff`, `git diff`, and similar), which is injected as a normal result; append `|| true` to any other check that exits 1 on findings (exit codes of 2 or higher always fail); and commands are checked against your permission rules first — pre-approve them with `allowed-tools` or they abort outside auto mode. `PreToolUse` hooks do **not** fire for injected commands: to log or block them, register the policy script on the `PreSkillShellCommand` event as well (2.1.332+, [Chapter 7](07-hooks.md)). Injected commands in skills synced from claude.ai never run on your machine (they do run in cloud sessions).

### Skill stacking (v2.1.199+)

`/write-tests /fix-issue 123` loads both skills and passes `123` as `$ARGUMENTS` to each. Up to six skills can be chained at the start of one message in the terminal; `claude -p` and the SDK load only the first. Expansion stops at a forked skill such as `/code-review` (everything after it becomes arguments).

## Bundled Skills & Commands (built into Claude Code)

| Command | Kind | What It Does |
|---------|------|-------------|
| `/code-review [low\|medium\|high\|xhigh\|max\|ultra] [--fix] [--comment] [--max-findings n\|all\|default] [pr#\|branch\|path]` | Skill | Review a change for correctness bugs in a background subagent. With no target it reviews the **whole branch against the default branch** plus uncommitted changes (2.1.329+, most models). It reports bugs and CLAUDE.md violations only, each marked Important, Pre-existing, or Nit (2.1.328+, most models) — run `/simplify` for cleanups. It follows the root `REVIEW.md` on the default branch (2.1.333+) and `REVIEW.md` files in folders above a committed change (2.1.334+). These four behaviors come from the changelog; the docs page lags — it still describes upstream-branch scope, cleanup coverage, and not reading `REVIEW.md`. `--fix` applies findings, `--comment` posts them on the GitHub PR or GitLab MR, `--max-findings` (2.1.288+) widens or narrows the report, `ultra` runs a deep multi-agent cloud review (3 free runs on Pro, Max, and Ultra, then usage credits). With no level, the last level you typed is reused. **`/review` is an alias** (2.1.223+); `/ultrareview` is an alias of `/code-review ultra` |
| `/ship [level] [pr] [+bot]` / `/steward [pr] [+bot]` | Skill | `/ship` (2.1.330+) commits and pushes your work, opens a GitHub pull request if the branch has none, reviews the change, then watches the PR in this session and pushes fixes for review feedback and failing checks; `/steward` starts the watch without the review. `/ship stop` / `/steward stop` end it. Requirements, what it refuses to commit, and the hook conflict: [Chapter 18](18-verification-shipping.md) |
| `/simplify [target]` | Skill | Cleanup-only review (reuse, simplification, efficiency, abstraction level) that applies fixes — it does **not** hunt for bugs |
| `/security-review` | Built-in command | Security pass on the diff between your branch and origin's default branch (needs an `origin` remote). Outside auto and bypass modes, Claude asks before running it on its own (2.1.323+) |
| `/verify` | Skill | Build and **run your app** to confirm a change does what it should, without falling back to tests or type checks; manual-only. It records the launch recipe it discovers to `.claude/skills/verify/SKILL.md`, or in the touched package directory in a monorepo; at the repo root the recorded skill replaces the bundled one |
| `/run` / `/run-skill-generator` | Skill | Launch and drive the app to see a change working / teach `/run` and `/verify` how to build and launch this project (writes `.claude/skills/run-<name>/`) |
| `/doctor [prompt-audit [path]]` (alias `/checkup`) | Skill | Setup checkup that diagnoses and (after confirmation) fixes installs, settings, unused extensions vs. context cost, slow hooks, and derivable CLAUDE.md content; `prompt-audit` (2.1.283+) audits instruction files instead |
| `/skills` / `/skill-doctor` | Built-in | List skills and cycle each one's visibility (`Space`, saved to `skillOverrides`) / report what each skill costs in context and how often it's used (2.1.252+) |
| `/update-config [request]` | Skill | Describe a settings change (allow a command, set an env var, add a hook) and Claude edits the right `settings.json` |
| `/debug` | Skill | Enable debug logging and troubleshoot session issues |
| `/loop [interval] [prompt]` (alias `/proactive`) | Skill | Run a prompt repeatedly while the session stays open (self-paced if no interval) |
| `/goal [condition\|clear]` | Built-in | Keep working across turns until an evaluator confirms the condition (see [Chapter 11](11-context-management.md)) |
| `/deep-research <question>` | Bundled workflow | Multi-agent research workflow (see [Chapter 10](10-agent-teams-networks.md)) — manual invocation only since 2.1.218 |
| `/batch <instruction>` | Skill | Decompose a large change into 5–30 units, one background subagent per unit in its own worktree |
| `/fewer-permission-prompts` | Skill | Scan transcripts for common read-only Bash and MCP tool calls and add a prioritized allowlist to the project `.claude/settings.json` |
| `/init` / `/import [codex\|gemini\|cursor] [--dry-run] [--yes]` | Built-in | Initialize the project with a CLAUDE.md / bring another agent's configuration into Claude Code (2.1.213+) |
| `/output-style [name]` | Built-in | List or switch output styles (2.1.269+) |

(Not exhaustive — other bundled skills include `/dataviz`, `/claude-api`, `/workflow-authoring`, and `/claude-approvals`; `/plugin-authoring` comes from a built-in plugin you can turn off in `/plugin`; availability depends on plan/platform. Type `/` to see what you have; the [commands reference](https://code.claude.com/docs/en/commands) is the authoritative list. `disableBundledSkills` turns them off.)

Auto-invocation: Claude starts some bundled skills on its own when relevant — `/code-review` included (on Bedrock, Vertex AI, and Foundry too since 2.1.246) — while `/verify` and `/deep-research` run only when you invoke them. **Pre-commit check (2.1.286+):** if your project or user skills include one named `verify` or `simplify` that Claude is allowed to invoke, Claude Code's commit instructions tell Claude to run it right before each commit (except docs-only and tests-only commits). Turning off `includeGitInstructions` removes this along with the built-in commit guidance.

**Names that stop loading:** where `/ship` is available, your own skill or command named `ship`, `ship-local`, or `steward` is not loaded — the bundled one wins (rename yours; `CLAUDE_CODE_DISABLE_SHIP=1`, 2.1.331+, turns the bundled commands off). `anthropic-skills` (and anything starting with `anthropic-skills:`) is reserved for synced skills as a folder name, frontmatter `name`, command file, or saved workflow; `computer-use` is reserved on Macs with computer use on (2.1.332+).

**Review before you push:** run `/code-review` on the branch before pushing, and commit before `--fix` — edits made by `--fix` during a background review may not be caught by `/rewind` ([Chapter 18](18-verification-shipping.md)).

## Installing Community Skills

The `skills.sh` ecosystem installs skills from GitHub repos:

```bash
# Install all skills from a repository for Claude Code, without prompts
npx skills add <owner/repo> --skill '*' -a claude-code -y

# Install a specific skill
npx skills add <owner/repo> --skill <skill-name> -a claude-code -y
```

Notes that keep tripping people up:

- The CLI needs Node.js 22.20 or later. Without `--skill`, `-a` and `-y`, `skills add` opens an interactive picker for skills and target agents — an agent running it unattended stalls there.
- For Claude Code, the skills.sh CLI installs to `.claude/skills/` (project) or `~/.claude/skills/` (with `-g`), symlinked to a canonical copy; `.agents/skills/` is the install path for other agents (Cursor, Codex, Amp, "universal") — verify where files landed.
- Claude Code auto-discovers skills in `.claude/skills/`; check the repo's README for its intended install path.

Community skill sources worth knowing (all active as of December 2026): [anthropics/skills](https://github.com/anthropics/skills) (official skill repo — `frontend-design`, `skill-creator`, `mcp-builder`, document skills like `pdf`/`docx`/`xlsx`), [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) (React/Next.js best practices, `web-design-guidelines`), [skills.sh](https://skills.sh/) directory. Skills written to the [Agent Skills spec](https://agentskills.io/specification) (six frontmatter fields, see above) load in Claude Code without changes; agentskills.io lists the other clients that implement the spec.

**Skills synced from your claude.ai account:** in terminal sessions signed in with claude.ai (2.1.273+), Claude Code downloads the skills enabled for your account into `~/.claude/skills/synced/` and keeps them in sync while the session runs; they appear as `/anthropic-skills:<name>` (or `/<name>` while no other command uses it). Opt out with `"syncClaudeAiSkills": false` in user, local, or managed settings (a repository can't set it). Never name your own skill folder `synced`. The reverse also matters: cloud sessions and cloud scheduled tasks (formerly Routines) don't read `~/.claude/skills/` on your machine — commit a skill to the repo's `.claude/skills/` or enable it on your account to use it there.

**Skills from MCP servers (beta):** an MCP server can provide skills (docs: 2.1.331+; changelog entry under 2.1.332). They appear as `server:skill` in the `/` menu. Because the server supplies the content, Claude Code ignores the frontmatter fields `allowed-tools`, `disallowed-tools`, `hooks`, `model`, `effort`, `context`, `agent`, `background`, `shell`, `paths`, and `metadata`, and `!` commands in them don't run. Requirements and approvals: [Chapter 6](06-mcp.md).

## Essential Custom Skill: `verify`

Every project with something runnable gets one project skill named `verify` at `.claude/skills/verify/SKILL.md`: it starts the real app, exercises the changed behavior end to end, runs the cheap checks, and reports evidence. **The template lives in [Chapter 18](18-verification-shipping.md#verification-the-verify-skill) — use that one; this guide has no second copy.** It declares no `allowed-tools`, so its commands go through the project's normal permission rules.

Official guidance (blog, November 2026): "To codify how to start the simulator or run your app, create a skill called verify. Put it in a .claude/skills/ folder in your repo, as close to the relevant code as you can, and add as many as you need. Claude knows to use the verify skill before committing changes." That is why the skill is named `verify` and stays model-invocable: Claude Code's commit instructions run a project skill of that name before each commit (2.1.286+, see above), and at the repo root it replaces the bundled `/verify`. `/run-skill-generator` or one `/verify` run records the launch recipe for you. Reference the skill from the CLAUDE.md `## Verification` section ([Chapter 2](02-claude-md-memory.md)). Escape hatch: if a pre-commit run is too slow for your project, add `disable-model-invocation: true` and invoke `/verify` yourself.

## More Recommended Custom Skills

### `/plan-feature` (planning without implementing)

```yaml
---
description: Create a detailed implementation plan before coding
allowed-tools: Read, Grep, Glob
disable-model-invocation: true
---

Create a detailed implementation plan for: $ARGUMENTS

1. Explore the codebase to understand current architecture
2. Identify all files that need to change
3. List dependencies and risks
4. Produce a numbered step-by-step plan with exact file paths
5. Do NOT implement — only plan
```

(Also consider built-in **plan mode** — `Shift+Tab` or `/plan` — which blocks edits to your source until you approve the plan (except in interactive terminal sessions with bypass permissions available). See [Chapter 4](04-permissions.md#plan-mode--use-it-deliberately).)

**Spec interview (official best practice):** when you haven't thought a feature through, prompt "Interview me until you could write the spec, then write it to SPEC.md", build in a fresh session, then have a subagent review the diff against `SPEC.md` and "report only the gaps that affect correctness. Skip style." Keep the `skip style` part: a reviewer asked to find problems always finds something.

### `/tdd`

```yaml
---
description: Implement a feature using test-driven development
allowed-tools: Read, Write, Edit, Grep, Glob, Bash
disable-model-invocation: true
---

Implement using TDD: $ARGUMENTS

1. Write a failing test first
2. Run it — confirm it fails for the right reason
3. Write the minimal code to make it pass
4. Run it — confirm it passes
5. Refactor if needed (keep tests green)
6. Repeat for the next behavior
7. Run full test suite at the end
```

### `/new-feature`

```yaml
---
description: Create a feature branch and prepare for implementation
allowed-tools: Bash(git fetch*), Bash(git switch *), Bash(git pull*)
disable-model-invocation: true
---

Create a new feature branch for: $ARGUMENTS

1. Check that the working tree is clean — if dirty, stop and warn
2. Fetch latest from remote
3. Switch to the development branch (`git switch`) and pull latest changes
4. Create and switch to the feature branch: `git switch -c feature/<slugified-name>`
5. Do NOT start implementing — just set up the branch.
```

## Skills vs Other Features

| If you need... | Use... |
|----------------|--------|
| "Always do X" rules | CLAUDE.md or [rules](03-rules.md) |
| Reference material Claude needs sometimes | Skill |
| Workflow triggered with `/<name>` | Skill |
| Isolated worker with limited tools | [Subagent](09-subagents.md) |
| Orchestrating many agents from a script | [Dynamic workflow](10-agent-teams-networks.md) |
| External service connection | [MCP server](06-mcp.md) |
| Deterministic automation | [Hook](07-hooks.md) |
| Bundled set of skills + agents + hooks | [Plugin](05-plugins.md) |

## Context Efficiency

- **Startup cost:** only name + description (the Agent Skills spec budgets ~100 tokens per skill for this metadata). The whole listing is capped at **1% of the model's context window**; past that, Claude Code drops descriptions starting with the skills you invoke least, and each entry's `description` + `when_to_use` is cut at 1,536 characters regardless. Raise the budget with `skillListingBudgetFraction` (e.g. `0.02`) or the per-entry cap with `skillListingMaxDescChars`; `/context` shows the listing's real size.
- **On-demand:** full SKILL.md loads only when invoked or matched (and then stays in context — keep bodies concise).
- **Supporting files:** loaded only when needed.
- Set `disable-model-invocation: true` on manual-only skills — removes even the description from context. For skills you can't edit (checked-in by the team), use `skillOverrides` in settings: `"on"`, `"name-only"` (listed without description), `"user-invocable-only"`, `"off"`. The `/skills` menu writes it for you (`Space` cycles, `Esc` saves to `.claude/settings.local.json`).
- **Prune:** `/skill-doctor` (2.1.252+, needs feature-flag fetching) shows each skill's context cost and invocation count and names never-invoked skills — delete or turn off the dead weight; `/doctor` estimates the listing's cost and biggest contributors. The `skill-creator` skill ([anthropics/skills](https://github.com/anthropics/skills)) audits existing skills to trim and deduplicate them.
- **Nested skills:** `<subdir>/.claude/skills/` loads when Claude first reads or edits a file in that subdirectory (or earlier via `/add-dir <subdir>`); on a name clash the root skill answers `/name` and the nested one `/apps/web:name`. With the Bash sandbox on, nested skills load only if you start Claude Code in that folder or `/cd` there (2.1.319+).
- Changes to skills on disk (in `~/.claude/skills/`, project `.claude/skills/`, and `--add-dir` directories) are picked up **automatically within the session** (live change detection). If a new skill doesn't appear, run `/reload-skills`. Bare mode (`--bare`) doesn't watch skill directories.

---

**Sources (official):**
- [Skills](https://code.claude.com/docs/en/skills) — frontmatter reference, bundled skills, synced skills, MCP skills, listing budget
- [Commands reference (bundled skills)](https://code.claude.com/docs/en/commands)
- [vercel-labs/skills](https://github.com/vercel-labs/skills) — the `npx skills` CLI: [`docs/commands.md`](https://github.com/vercel-labs/skills/blob/main/docs/commands.md) (flags, symlink vs copy) and [`docs/agents.md`](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) (install paths per agent)
- [Review locally with /code-review](https://code.claude.com/docs/en/code-review-local) · [Get a pull request ready with `/ship`](https://code.claude.com/docs/en/ship-command) · [Best practices (spec interview)](https://code.claude.com/docs/en/best-practices)
- [Official changelog](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md) — `/code-review` and `REVIEW.md` (2.1.328–2.1.334), `Skill(name)` for scheduled runs (2.1.325)
- [Agent Skills specification](https://agentskills.io/specification)
- Official guidance (blog): [How the Claude Code team thinks about verification (November 2026)](https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/) · [The work after you open a PR (November 2026)](https://claude.dev/blog/the-work-after-you-open-a-pr/) · [The new rules of context engineering (July 2026)](https://claude.dev/blog/the-new-rules-of-context-engineering-for-claude-5-generation-models/)

**Next:** [Chapter 9: Subagents →](09-subagents.md)
