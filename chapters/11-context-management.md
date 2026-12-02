---
description: "Context management: what each feature costs, keeping sessions focused and cheap, the 400K auto-compact default on 1M models and how to change it, what survives compaction, idle compaction, the prompt cache and model switches, /btw, /branch, and checkpoints/rewind. Read when sessions run long, usage climbs, or when configuring for a large codebase."
read_when:
  - "sessions run long, or usage and cost climb"
  - "configuring Claude Code for a large codebase"
topics: [context-management, compact, autocompact, idle-compaction, prompt-cache, checkpoints, rewind, optimization]
verified: 2026-12-02
claude_code_version: "2.1.334"
---

# Chapter 11: Context Management Strategy

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [Agent Teams & Networks](10-agent-teams-networks.md) · **Next:** [Monorepos & Parallel Workflows](12-monorepo-parallel.md)

Running out of context is rare on current models: Opus 5.5, Sonnet 5.5, Haiku 5.5, and the Fable models have a native 1M-token window and compact on their own. The official best-practices page now lists "the context window is your main constraint, manage it aggressively" under advice to stop following. What remains worth managing is **cost and focus**: every request re-sends the whole conversation, so a session that has collected three unrelated tasks pays for all three on every turn of the fourth, and a focused context gets better answers.

**Default auto-compact window (2.1.334+, rolling out; already on with third-party providers or telemetry off):** on current native-1M models the `auto` window is 400K, so a session compacts at about 367K tokens, not near 1M (the status line's `used_percentage` reads about 37% at that point, because it counts against the full 1M). To use the full window on the current model run `/autocompact 1M` (compaction then runs at about 967K); see rule 4. Sessions that stay above 400K by default: Desktop and cloud scheduled tasks, self-hosted environments, a resumed conversation that is already past 400K (1M until it compacts), and conversations that send more than about 180K tokens of system prompt, tools, and instruction files per request.

## Budget Awareness

| Feature | Context Cost |
|---------|-------------|
| CLAUDE.md (per 200 lines) | Loads in full every request |
| Rules without `paths` | Every request |
| Rules with `paths` | Only when matching files are read, written, or edited |
| Auto memory | First 200 lines / 25KB of MEMORY.md every request |
| Each MCP server | **Low by default** — tool search defers tool definitions; only names + server instructions load upfront (see [Chapter 6](06-mcp.md)) |
| Each active plugin | For plugins in Anthropic's official marketplace, shown as "Every turn" / "When invoked" estimates in the plugin's details when you open it by naming its marketplace or from the `/plugin` **Marketplaces** tab (the Discover list's details pane doesn't show them) |
| Skill description | Every request for every listed skill (zero if `disable-model-invocation: true`); `/skills` and `/skill-doctor` show the per-skill token cost |
| Skill full content (invoked) | One-time when used (re-injected after compaction, capped at 5,000 tokens per skill) |
| Subagent | ~Zero in your window (isolated; returns a summary) — but its own tokens are billed |
| Dynamic workflow | ~Zero in your window (returns one report) |
| Hook (`command`/`http` type) | Zero **unless the hook returns output** — `additionalContext` JSON (and, for a few events, stdout) enters Claude's context each firing |
| Hook (`prompt`/`agent` type) | Tokens when triggered |

## Context Optimization Rules

1. **Monitor:** `/context` visualizes usage as a grid with optimization suggestions and lists which CLAUDE.md and auto memory files loaded (`/context all` for the full per-item breakdown; in fullscreen mode plain `/context` collapses the Memory files list). `/usage` (alias `/cost`) is the first place to look: on Pro, Max, Ultra, Team, and Enterprise it breaks usage down by skill, subagent, plugin, and MCP server and flags patterns such as long context or frequent cache misses once one passes 10% of your usage; press `f` when the footer offers it to apply the recommended fixes (2.1.305+).
2. **Compact strategically:** run `/compact` at logical boundaries (after planning, after milestones, after a debugging session) — not mid-implementation. Optionally pass focus instructions. To compact only part of the conversation, use `/rewind` → **Summarize from here / up to here**.
3. **Know what survives compaction** (official table): the project-root CLAUDE.md and unscoped rules, auto memory, and the plan written in plan mode are re-injected from disk; a fresh git status snapshot is read if the session started with one; `SessionStart` hooks that match the `compact` source are run again and their output added; skill descriptions are rebuilt and re-injected (2.1.304+); invoked skill bodies are re-injected (capped at 5,000 tokens per skill, 25,000 total, oldest dropped first — put the most important instructions at the top of a `SKILL.md`); up to five files Claude read or edited are re-read, most recently modified first (a file over 5,000 tokens comes back as a path reference only). Uploaded files, downloads, and saved tool results are no longer re-attached (2.1.333+). Path-scoped rules and nested CLAUDE.md files reload only on demand, and conversation-only instructions are summarized away — promote anything that must persist to the root CLAUDE.md.
4. **Compact earlier or later on purpose:** `/autocompact 500k` sets how full the window gets before auto-compaction (saved per model; `/autocompact auto` restores the tuned default, 400K on current 1M models; `/autocompact 1M` opts out of it; `/autocompact` alone shows the current window; `--autocompact` for one launch; `CLAUDE_CODE_AUTO_COMPACT_WINDOW` for scripts and cloud environments; the **Auto-compact window** row in `/config`, 2.1.334+). To keep 1M for an organization (managed settings) or for cloud sessions on a repository (its `.claude/settings.json`), add a `modelSettings` entry per model version, such as `"claude-opus-5-5": { "autoCompactWindow": 1000000 }`. `CLAUDE_CODE_DISABLE_1M_CONTEXT=1` holds every model to a 200K window.
5. **Idle compaction (terminal 2.1.299+; VS Code chat panel and Desktop Code tab 2.1.314+):** a conversation over 200K tokens that sits idle for about an hour is compacted before its one-hour prompt cache expires, so your next message doesn't re-process everything. It applies only on the one-hour cache TTL (rule 6) with `autoCompactEnabled` on; in Desktop, only when the session runs on your machine or over SSH. It can compact below a window you set with `/autocompact`. Turn it off in `/config` → **Idle compaction** (2.1.302+) or with `"idleCompaction": false` (2.1.290+), or lower the threshold with `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS` (minimum 100000).
6. **Mind the prompt cache:** the cache lasts about an hour on a subscription and five minutes on an API key, cloud provider, or usage credits (subagents get five minutes unless you change it); the first message after a longer break re-processes the full context. `/usage` shows a `Prompt cache (main)` line with the request count, the cached share of input tokens, and misses. **Switch models at a natural break:** the cache belongs to the model that wrote it, so the first turn on a new model pays the cache-write price on the whole conversation — run `/compact` first or start a fresh session with a short written plan (official guidance, blog November 2026). `opusplan` switches models on every plan-mode toggle.
7. **Use subagents for the right reasons:** parallel work, keeping noisy output out of your way, and independent review — each costs extra tokens. "Use subagents to protect your context window" is retired advice, and handing the same task to a subagent doesn't make the answer better ([Ch. 9](09-subagents.md)).
8. **Use `/btw` for side questions:** the answer appears in an overlay and never enters conversation history; while the prompt cache is warm it costs little beyond the answer itself. Press `f` in the overlay (local sessions only) to fork the thread into a background subagent with full tool access if it grows.
9. **Clear between unrelated tasks:** `/clear [name]` starts fresh (the old conversation stays in `/resume`, labeled if you passed a name). Also clear after **two failed corrections** of the same thing: a third correction adds to a conversation that already holds two failed attempts — `/clear` plus one new prompt that folds in what you learned works better (official best practices).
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

`Esc Esc` (on an empty prompt) or `/rewind` (aliases `/checkpoint`, `/undo`) opens the rewind menu. Pick a prompt, then: restore the **code**, the **conversation**, or **both** to that checkpoint, or **Summarize from here** / **Summarize up to here** to compress part of the conversation (optionally with focus instructions). Claude Code keeps file snapshots for the 100 most recent checkpoints and saves them with the session, so `/rewind` works after a resume. Limits worth knowing: a file that only Bash commands changed isn't tracked (once Claude has edited a file with its file tools, later Bash changes to that file *are* undone); edits by subagents to files Claude hadn't already edited — including a background forked skill and a background `/code-review --fix` — are not restored; symlinked and hard-linked files are skipped with a warning. Use git for those — and commit before running `--fix` in the background. This makes aggressive experiments cheap — you can always roll back. Use it instead of nursing a polluted session.

---

**Sources (official):**
- [Context windows / what survives compaction](https://code.claude.com/docs/en/context-window)
- [Model configuration — auto-compact window, extended context](https://code.claude.com/docs/en/model-config)
- [Settings reference — `idleCompaction`](https://code.claude.com/docs/en/settings-reference)
- [Costs & /usage](https://code.claude.com/docs/en/costs) · [Prompt caching — model switches, what `/compact` costs](https://code.claude.com/docs/en/prompt-caching)
- [Best practices — keep cost and context down, what you can stop doing](https://code.claude.com/docs/en/best-practices)
- Official guidance (blog): [Which Claude model should you build with? (November 2026)](https://claude.dev/blog/which-claude-model-should-you-build-with/)
- [Checkpointing](https://code.claude.com/docs/en/checkpointing)
- [Interactive mode — /btw](https://code.claude.com/docs/en/interactive-mode)

**Next:** [Chapter 12: Monorepos & Parallel Workflows →](12-monorepo-parallel.md)
