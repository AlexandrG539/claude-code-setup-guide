---
description: "Context management: budget-awareness table, optimization rules, what survives compaction, /compact, /autocompact, idle compaction, /btw, /branch, and checkpoints/rewind with summarize. Read when sessions hit context pressure or when configuring for a large codebase."
read_when:
  - "sessions run long or hit context pressure"
  - "configuring Claude Code for a large codebase"
topics: [context-management, compact, autocompact, idle-compaction, checkpoints, rewind, optimization]
verified: 2026-10-19
claude_code_version: "2.1.303"
---

# Chapter 11: Context Management Strategy

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [Agent Teams & Networks](10-agent-teams-networks.md) · **Next:** [Monorepos & Parallel Workflows](12-monorepo-parallel.md)

Context window is your most precious resource. Manage it actively. (Note: every current model — Opus 5.5, Sonnet 5.5, Haiku 5.5, and the Fable models — runs with a native 1M-token context window and auto-compacts at about 967K tokens. That relaxes but does not eliminate this discipline: a lean context is still faster, cheaper, and improves adherence, and a one-line question in a long session still re-sends the whole conversation.)

## Budget Awareness

| Feature | Context Cost |
|---------|-------------|
| CLAUDE.md (per 200 lines) | Loads in full every request |
| Rules without `paths` | Every request |
| Rules with `paths` | Only when matching files are read, written, or edited |
| Auto memory | First 200 lines / 25KB of MEMORY.md every request |
| Each MCP server | **Low by default** — tool search defers tool definitions; only names + server instructions load upfront (see [Chapter 6](06-mcp.md)) |
| Each active plugin | Shown as "Every turn" / "When invoked" estimates in `/plugin` details before you install |
| Skill description | Every request for every listed skill (zero if `disable-model-invocation: true`); `/skills` and `/skill-doctor` show the per-skill token cost |
| Skill full content (invoked) | One-time when used (re-injected after compaction, capped at 5,000 tokens per skill) |
| Subagent | ~Zero in your window (isolated; returns a summary) |
| Dynamic workflow | ~Zero in your window (returns one report) |
| Hook (`command`/`http` type) | Zero **unless the hook returns output** — `additionalContext` JSON (and, for a few events, stdout) enters Claude's context each firing |
| Hook (`prompt`/`agent` type) | Tokens when triggered |

## Context Optimization Rules

1. **Monitor:** `/context` visualizes usage as a grid with optimization suggestions and lists which CLAUDE.md and auto memory files loaded (pass `all` for the full per-item breakdown). `/usage` shows cost, a per-skill/subagent/plugin/MCP breakdown, prompt-cache statistics, and flags behaviors that account for 10%+ of recent usage (plus warnings about max effort, workflows, always-on context, and large tool results since 2.1.299).
2. **Compact strategically:** run `/compact` at logical boundaries (after planning, after milestones, after a debugging session) — not mid-implementation. Optionally pass focus instructions. To compact only part of the conversation, use `/rewind` → **Summarize from here / up to here**.
3. **Know what survives compaction** (official table): the project-root CLAUDE.md and unscoped rules, auto memory, the plan written in plan mode, the git status snapshot, and the output of `SessionStart` hooks with the `compact` matcher are re-injected from disk; invoked skill bodies are re-injected (capped at 5,000 tokens per skill, 25,000 total, oldest dropped first — put the most important instructions at the top of a `SKILL.md`); up to five recently edited files are re-read. Path-scoped rules and nested CLAUDE.md files reload only on demand, and conversation-only instructions are summarized away — promote anything that must persist to the root CLAUDE.md.
4. **Compact earlier or later on purpose:** `/autocompact 500k` sets how full the window gets before auto-compaction (saved per model; `/autocompact auto` restores the tuned default; `--autocompact` for one launch; `CLAUDE_CODE_AUTO_COMPACT_WINDOW` for scripts). `CLAUDE_CODE_DISABLE_1M_CONTEXT=1` holds every model to a 200K window.
5. **Idle compaction (2.1.299+):** an interactive conversation over 200K tokens that sits idle for about 54 minutes is compacted before its one-hour prompt cache expires, so your next message doesn't re-process everything. Turn it off with `"idleCompaction": false` (2.1.290+) or lower the threshold with `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS` (minimum 100000).
6. **Mind the prompt cache:** the cache lifetime is one hour on a subscription and five minutes on an API key, cloud provider, or while drawing on usage credits; the first message after a longer break re-processes the full context. `/cost` shows the hit ratio and the likely cause of misses.
7. **Use subagents for exploration:** they burn their own context and return summaries.
8. **Use `/btw` for side questions:** the answer appears in an overlay and never enters conversation history; it reuses the prompt cache, so it's nearly free. Press `f` in the overlay to fork the thread into a background subagent with full tool access if it grows.
9. **Clear between unrelated tasks:** `/clear [name]` starts fresh (the old conversation stays in `/resume`, labeled if you passed a name).
10. **Branch instead of polluting:** `/branch` forks the conversation at this point for a different direction, preserving the original.
11. **Prefer skills over a bloated CLAUDE.md** and path-scoped rules over global ones; run `/doctor` to have Claude propose trims of content it can derive from the code.
12. **Set `disable-model-invocation: true`** on manual-only skills — removes their descriptions from every request; `/skill-doctor` (2.1.252+) lists skills you never invoke.
13. **Audit plugins:** `/plugin` → Installed surfaces plugins you haven't used recently — uninstall what you don't use.
14. **Name sessions:** `/rename` (or `claude -n <name>`) so you can `/resume` later without rebuilding context.

## Compaction Prompt Template

```
/compact Retain: [current task, key decisions made, files being modified].
Completed: [what's done]. Next: [immediate next step].
```

## Checkpoints & Rewind

`Esc Esc` (on an empty prompt) or `/rewind` (aliases `/checkpoint`, `/undo`) opens the rewind menu. Pick a prompt, then: restore the **code**, the **conversation**, or **both** to that checkpoint, or **Summarize from here** / **Summarize up to here** to compress part of the conversation (optionally with focus instructions). Claude Code keeps file snapshots for the 100 most recent checkpoints and saves them with the session, so `/rewind` works after a resume. Limits worth knowing: edits made by Bash commands and by background subagents (including a background `/code-review --fix`) are not restored — use git for those. This makes aggressive experiments cheap — you can always roll back. Use it instead of nursing a polluted session.

---

**Sources (official):**
- [Context windows / what survives compaction](https://code.claude.com/docs/en/context-window)
- [Model configuration — auto-compact window, extended context](https://code.claude.com/docs/en/model-config)
- [Settings reference — `idleCompaction`](https://code.claude.com/docs/en/settings-reference)
- [Costs & /usage](https://code.claude.com/docs/en/costs)
- [Checkpointing](https://code.claude.com/docs/en/checkpointing)
- [Interactive mode — /btw](https://code.claude.com/docs/en/interactive-mode)

**Next:** [Chapter 12: Monorepos & Parallel Workflows →](12-monorepo-parallel.md)
