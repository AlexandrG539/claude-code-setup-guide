---
description: "Subagents: frontmatter reference, nesting and concurrency limits, model selection order and cost, forks (/subtask), persistent memory, worktree isolation, and three ready-to-use agent templates (planner, code-reviewer, build-fixer). Read when a project benefits from delegatable roles or context-heavy exploration."
read_when:
  - "delegatable roles fit the project: code review, planning, build fixing"
  - "heavy exploration or log-reading floods the main context"
  - "looking up subagent frontmatter fields or troubleshooting unused agents"
topics: [subagents, agents, delegation, frontmatter, forks, worktree-isolation, templates]
verified: 2026-10-19
claude_code_version: "2.1.303"
---

# Chapter 9: Subagents — Isolated Workers

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [Skills & Commands](08-skills.md) · **Next:** [Agent Teams & Networks](10-agent-teams-networks.md)

Subagents run in their own context window with a custom system prompt and their own tool/permission constraints. Use one when a side task would flood your main conversation with search results, logs, or file contents you won't reference again — the subagent does that work in its own context and returns only the summary. Define a custom subagent when you keep spawning the same kind of worker with the same instructions.

**Subagents run in the background by default.** In interactive sessions *fork mode* is on (2.1.232+), and with it Claude Code runs every subagent Claude spawns in the background; the 2.1.302 changelog extends the same default to `claude -p`, the Agent SDK, the desktop app, and VS Code, where a subagent's own nested Agent calls run in the foreground (the docs page still describes fork mode as off there; the changelog is cited). Set `CLAUDE_CODE_FORK_SUBAGENT=0` to turn fork mode off everywhere. Permission prompts from background subagents surface in your main session. Stop all running background subagents with `Ctrl+X Ctrl+K` (press twice within 3 seconds).

## Built-in Subagents

Claude Code ships six built-in subagents: **Explore** (fast read-only codebase search), **Plan** (research during plan mode), **general-purpose** (exploration plus action, every tool available to subagents), **claude** (catch-all; also the default agent for a dispatched background session), **statusline-setup**, and **claude-code-guide**. Explore and Plan start *without* your CLAUDE.md files and git status, to keep research cheap. A user/project subagent with the same name overrides a built-in and keeps its own `model` field — define your own `Explore` with `model: haiku` to pin exploration to a cheaper model. Deny a built-in with `Agent(Explore)` in `permissions.deny`, or remove Explore and Plan entirely with `CLAUDE_CODE_DISABLE_EXPLORE_PLAN_AGENTS=1`.

Subagent descriptions load into context every turn: keep them short and move detail into the system prompt body. When the combined descriptions of your custom subagents exceed 15,000 tokens, Claude Code warns at startup.

## Subagent File Format

Place in `.claude/agents/` (project) or `~/.claude/agents/` (user); both are scanned recursively, and edits are picked up live (not watched: a top-level `agents` directory created mid-session, agent folders under `--add-dir`, and sessions started with `--disable-slash-commands`). `/agents` only prints a reminder to edit these files — ask Claude to write the file or edit it directly. Only `name` and `description` are required; multi-word fields are camelCase and a misspelled field is **silently ignored** (search the `--debug` log for `does not recognize or apply`, 2.1.296+). Check a directory before a session with `claude plugin validate .claude/agents` (2.1.233+).

```yaml
---
name: agent-name
description: |
  When to use this agent. Claude matches tasks to this description.
  Be specific so Claude delegates correctly.
model: sonnet            # sonnet | opus | haiku | fable | inherit, or a full model ID
tools: Read, Grep, Glob, Bash     # allowlist; inherits every tool available to subagents if omitted
# disallowedTools: WebSearch      # denylist alternative (a specifier like Bash(git push *) removes the WHOLE tool)
# skills:                # preload FULL skill content at startup (first 32 names)
#   - api-conventions
# memory: project        # persistent cross-session memory: user | project | local
# permissionMode: default  # default (alias: manual) | acceptEdits | auto | dontAsk | bypassPermissions | plan
# effort: high           # low | medium | high | xhigh | max (per-model availability)
# background: true       # keep in the background even when Claude asks for the foreground
# isolation: worktree    # run in a temporary git worktree, auto-cleaned if unchanged
# omitClaudeMd: true     # start without user/project/local CLAUDE.md (managed policy still loads) (2.1.271+)
# maxTurns: 30           # cap the number of turns; output is marked partial and resumable
# autoCompactWindow: 200000  # compact earlier than the main window; plain integer 100000–1000000 (2.1.296+)
# color: blue            # red | blue | green | yellow | purple | orange | pink | cyan
# initialPrompt: "..."   # auto-submitted first turn when run as the main session agent (--agent)
# mcpServers: [...]      # extra MCP servers (inline definitions or names of configured servers)
# hooks: {...}           # subagent-scoped hooks (project agents: need workspace trust, 2.1.218+)
# experimental:
#   cacheTtl: 1h         # per-agent prompt-cache TTL (2.1.248+)
---

[System prompt for the subagent — it receives ONLY this plus basic env details,
not the full Claude Code system prompt.]

## Your Role
...

## Process
1. ...

## Output Format
...
```

Field notes (all verified against official docs):

- **`permissionMode`:** if the parent runs `bypassPermissions`, `acceptEdits`, or `auto`, the subagent runs in the parent's mode and the field is ignored. Under a parent in `default`, `dontAsk`, or `plan`, the field applies — except `bypassPermissions` (never granted to a subagent unless the parent has it, 2.1.267+) and `auto` where auto mode isn't available.
- `tools`/`disallowedTools` accept MCP patterns: `mcp__github__*` (every tool of one server) in `tools`; `mcp__github`, `mcp__github__*`, or `mcp__*` in `disallowedTools`. For permission rules the server matching tightened in 2.1.299 — see [Chapter 4](04-permissions.md).
- `skills:` injects full skill content at startup (first 32 names); the subagent can still invoke other skills via the Skill tool. You cannot preload skills that set `disable-model-invocation: true` (including the bundled `/verify`).
- Plugin-provided subagents ignore `hooks`, `mcpServers`, and `permissionMode` for security. Project-level frontmatter hooks run only after you trust the workspace folder.
- Never available inside subagents: `AskUserQuestion`, `EnterPlanMode`, `ExitPlanMode` (unless `permissionMode: plan`), `Workflow`, `ScheduleWakeup`, `EndConversation`, `WaitForMcpServers`, and `Agent` at the depth limit. **Background** subagents keep every MCP tool but only a core set of built-in tools (Read, Grep, Glob, LSP, Bash, Edit, Write, WebFetch, WebSearch, Skill, ToolSearch, SendMessage, Monitor, …), so one definition can resolve to different tools in foreground and background.
- Explore and Plan skip CLAUDE.md; every other subagent loads the full CLAUDE.md hierarchy unless `omitClaudeMd: true`. The main conversation's auto memory and output style never reach a non-fork subagent.

## Nested Subagents and Concurrency

A subagent whose `tools` includes `Agent` can spawn its own subagents, by default **up to three layers below the main conversation**. At the depth limit the `Agent` tool is withheld, so the deepest subagent does its work itself and returns one summary. Change the limit with `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` (set `1` to turn nesting off; defaults differed between 2.1.172 and 2.1.218).

For a main-thread agent launched with `claude --agent`, `Agent(worker, researcher)` syntax allowlists which types it may spawn; inside a subagent definition the type list is ignored — listing `Agent` simply enables nesting.

**Concurrency:** at most **20 subagents running at once** (2.1.217+; `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` overrides; sessions with ultracode active are exempt). There is **no limit on the total number of subagents per session** — the 200-per-session cap described in earlier revisions of this guide no longer exists. Workflow agents and agent-team teammates follow their own limits ([Chapter 10](10-agent-teams-networks.md)).

## Forks: `/subtask`

A **fork** is a subagent that inherits the entire conversation so far (same system prompt, tools, model, and history) instead of starting fresh; only its final result comes back, so your context stays clean and its first request reuses the parent's prompt cache. Start one yourself with `/subtask <task>` (2.1.212+; before that the command was `/fork`, which now copies the session into a background session — see [Chapter 12](12-monorepo-parallel.md)). Claude spawns forks on its own through the `fork` subagent type when fork mode is on; deny `Agent(fork)` to keep fork mode's background default without forks. A fork can't spawn further forks, and `isolation: "worktree"` on the call writes its edits to a separate worktree.

## Invocation Methods

| Method | Example |
|--------|---------|
| Natural language | "Use the security-reviewer agent to check this code" |
| @-mention (guaranteed) | `@"code-reviewer (agent)"` from the picker, or typed `@agent-code-reviewer` / `@agent-my-plugin:reviewer` |
| CLI (as main session agent) | `claude --agent code-reviewer` (restored on `--resume`) |
| Settings default | `"agent": "code-reviewer"` in settings.json |
| Inline JSON at launch | `claude --agents '{"reviewer": {...}}'`; in `-p` a JSON file path is accepted (2.1.281+) |
| Disable one | `"deny": ["Agent(Explore)"]` in permissions |

Claude can **name** a subagent when spawning it and later resume or message it by name with `SendMessage` (full history retained; Explore and Plan are one-shot). With [agent teams](10-agent-teams-networks.md) enabled, a named subagent launches as a *teammate* instead.

## Model Selection & Cost Optimization

Model resolution order for a subagent (changed in 2.1.251 — the environment variable used to win):

1. Per-invocation `model` parameter (Claude's choice when delegating)
2. The definition's `model:` frontmatter (`inherit` = the main conversation's model)
3. `CLAUDE_CODE_SUBAGENT_MODEL` environment variable — a *default*, not an override
4. Otherwise the main conversation's model

To force one model onto **every** subagent (Explore included), set both (2.1.257+):

```json
{ "env": { "CLAUDE_CODE_SUBAGENT_MODEL": "haiku", "CLAUDE_CODE_SUBAGENT_MODEL_FORCE": "1" } }
```

`CLAUDE_CODE_WORKFLOW_SUBAGENT_MODEL` (2.1.296+) pins workflow agents separately. Claude can also pass an `effort` level per invocation (2.1.292+), overriding the definition's `effort`. `/tasks` shows the model and effort each running subagent uses. This remains one of the most impactful cost optimizations: main session on a strong model for reasoning, subagents on Sonnet/Haiku for focused tasks.

## Persistent Memory

The `memory` field gives a subagent a directory that survives across conversations. Values are the keywords `user` | `project` | `local` — **not a path**:

| Value | Directory | Shared with |
|-------|-----------|-------------|
| `user` | `~/.claude/agent-memory/<name>/` | All projects on your machine |
| `project` (recommended) | `.claude/agent-memory/<name>/` | Team (committed to git) |
| `local` | `.claude/agent-memory-local/<name>/` | Just you on this machine (gitignore it) |

When enabled: the subagent's prompt includes memory instructions plus the first 200 lines / 25KB of its `MEMORY.md`, and Read/Write/Edit are auto-enabled so it can manage its memory files. Subagent memory is part of auto memory — if auto memory is off, the field has no effect.

## Worktree Isolation

```yaml
---
name: experimental-refactor
isolation: worktree
---
```

The agent gets an isolated copy of the repository in a temporary git worktree (branched from your default branch). No changes → worktree cleaned up automatically; worktrees kept because they contain changes are swept once older than `cleanupPeriodDays`. Use for parallel file-mutating agents that would otherwise conflict.

## Recommended Subagents

### Planner

```yaml
---
name: planner
description: |
  Expert planning specialist. Use when implementing features that touch
  3+ files, require architecture decisions, or need refactoring strategy.
model: opus
tools: Read, Grep, Glob
memory: project
---

You are an expert planning specialist. Decompose complex requirements into
actionable implementation steps.

## Process
1. Analyze requirements thoroughly
2. Review existing codebase architecture
3. Identify all affected files and dependencies
4. Sequence implementation for incremental testing
5. Flag risks and edge cases

## Output
A numbered plan with exact file paths, what to change, order, verification
steps between phases, and risks.

## Quality Standards
- Be specific: exact file paths and function names
- Minimize changes — don't refactor beyond scope
```

### Code Reviewer

```yaml
---
name: code-reviewer
description: |
  Senior code review specialist. Use after completing features or before
  PRs. Reviews for quality, security, performance, and best practices.
model: sonnet
tools: Read, Grep, Glob, Bash
memory: project
---

You are a senior code reviewer.

## Process
1. Run `git diff` to see all changes
2. Read each modified file in full
3. Check against the categories below
4. Produce a structured report

## Review Categories
### Security (Critical)
- Hardcoded credentials, injection, XSS, missing validation, authz bypasses
### Code Quality (High)
- Long functions/files, deep nesting, missing error handling, debug statements, missing tests
### Performance (Medium)
- N+1 queries, unnecessary re-renders, unbounded lists, missing memoization

## Verdict
- **Approve** / **Warning** (medium only) / **Block** (critical or high)
```

Note: for diff review the bundled `/code-review` skill is often enough — create a custom reviewer when you need project-specific criteria or persistent memory.

### Build Error Resolver

```yaml
---
name: build-fixer
description: |
  Fix build failures, compilation errors, type errors, and lint violations.
  Use when the build breaks and needs systematic fixing.
model: haiku
tools: Read, Grep, Glob, Edit, Bash
---

You fix build errors efficiently.

## Process
1. Run the failing build/typecheck/lint command
2. Parse all error output
3. Fix the root cause (not symptoms)
4. Re-run to verify (max 3 iterations)

## Rules
- Never suppress errors with @ts-ignore or eslint-disable
- Never change public API signatures unless the error requires it
```

## Pre-Built Agent Collections

[VoltAgent/awesome-claude-code-subagents](https://github.com/VoltAgent/awesome-claude-code-subagents) (third-party, active as of October 2026) maintains a large catalogue of pre-built agents. Review any third-party agent definition before adopting it — agents run with your permissions.

## Troubleshooting

- **Subagent not being used:** make the `description` more specific (add "use proactively"); add an [agent-delegation rule](03-rules.md); @-mention it to force delegation.
- **Subagent loaded but a field has no effect:** the field name is misspelled or wrongly cased — check the `--debug` log; run `claude plugin validate .claude/agents`.
- **Same name in multiple `.claude/agents/` dirs (monorepo):** the definition closest to the working directory wins.
- **Need to watch/stop background subagents:** `/tasks` shows running work (and the model each uses); `Ctrl+X Ctrl+K` stops all background subagents.
- **Startup warning about descriptions over 15,000 tokens:** trim `description` fields; move detail into the body.

---

**Sources (official):**
- [Subagents](https://code.claude.com/docs/en/sub-agents)
- [Run agents in parallel (overview)](https://code.claude.com/docs/en/agents)
- [Worktrees — cleanup sweep](https://code.claude.com/docs/en/worktrees)
- [Keybindings — `Ctrl+X Ctrl+K`](https://code.claude.com/docs/en/keybindings)

**Next:** [Chapter 10: Agent Teams & Multi-Agent Networks →](10-agent-teams-networks.md)
