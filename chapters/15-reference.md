---
description: "Lookup tables: keyboard shortcuts, built-in commands, CLI flags, model aliases and account-dependent defaults, effort and fast mode, and troubleshooting by symptom. Read when looking up a specific command, flag, shortcut, or model, or when diagnosing a problem."
read_when:
  - "looking up a command, CLI flag, keyboard shortcut, or model alias"
  - "troubleshooting: context pressure, ignored CLAUDE.md, hooks not firing, MCP or plugin failures, slow performance"
topics: [reference, commands, cli-flags, keyboard-shortcuts, models, effort, troubleshooting]
verified: 2026-10-19
claude_code_version: "2.1.303"
---

# Chapter 15: Reference — Shortcuts, Commands, CLI Flags, Models, Troubleshooting

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [Vercel Integration](14-vercel.md) · **Next:** [Project Documentation](16-project-documentation.md) · **Back to:** [README](../README.md)

## Keyboard Shortcuts

(Exact behavior verified against the official interactive-mode reference. macOS Option-key shortcuts require "Option as Meta" in your terminal, except `Option+T`.)

| Shortcut | Action |
|----------|--------|
| `Shift+Tab` | **Cycle permission modes**: `default` (labeled Manual) → `acceptEdits` → `plan` → `bypassPermissions` (when available) → `auto`; from `auto` the next press returns to `default`. The fastest way into plan mode |
| `Esc` | Interrupt Claude mid-turn (work done so far is kept); closes an open dialog; declines an open permission prompt |
| `Esc Esc` | Clear the input draft (saved to history, `Up` recalls it); on an **empty** prompt, opens the **rewind menu** (restore or summarize code/conversation) |
| `Ctrl+C` then `Up` | Recover a draft cleared with `Ctrl+C` (2.1.288+) |
| `Ctrl+Enter` or `Ctrl+X Ctrl+S` | Send queued messages (and your draft) now, interrupting the current turn (2.1.275+) |
| `←` on an empty prompt | Background the current session and open agent view (see [Chapter 12](12-monorepo-parallel.md)) |
| `Ctrl+O` | Toggle the transcript viewer (detailed tool usage, expanded MCP calls, model per message) |
| `Ctrl+T` | Toggle Claude's task checklist (fills only on models that have the task-tracking tools by default — Opus 4.7, Sonnet 4.6, Haiku 4.5 and earlier; on 5.x models set `CLAUDE_CODE_ENABLE_TODO_TOOLS=1`) |
| `Ctrl+B` | Move a running Bash command/agent to the background (twice under tmux) |
| `Ctrl+X Ctrl+K` | Stop all running background subagents (press twice within 3 s to confirm) |
| `Ctrl+R` | Reverse-search prompt history across all projects; in fullscreen rendering it opens a dialog where `Ctrl+S` cycles the scope (session / project / all) |
| `Ctrl+S` | Stash the current prompt text; on an empty prompt, restore it |
| `Ctrl+G` or `Ctrl+X Ctrl+E` | Open your current prompt in your default text editor |
| `Ctrl+L` | Redraw the screen |
| `Ctrl+U` / `Ctrl+K` / `Ctrl+W` / `Ctrl+Y` | Delete to line start / to line end / back to previous **whitespace** (one press removes a whole path, 2.1.261+) / paste deleted text |
| `Ctrl+V` | Paste an image from the clipboard (`Alt+V` on Windows/WSL) |
| `Option+T` / `Alt+T` | Toggle extended thinking (no effect on Opus 5.5, Sonnet 5.5, Haiku 5.5, or Fable models — they always think) |
| `Option+P` / `Alt+P` | Switch model without clearing your prompt |
| `Option+O` / `Alt+O` | Toggle fast mode |
| `Shift+Enter` or `\`+`Enter` or `Ctrl+J` | Multiline input (run `/terminal-setup` for VS Code, Cursor, Devin Desktop, Alacritty, Zed bindings) |
| `!command` | Shell mode: run a command directly; output lands in context and Claude responds to it (disable the response via the `respondToBashCommands` setting) |
| `@path` | File path autocomplete; after a letter, also suggests your other live sessions for cross-session messaging (2.1.232+) |
| `/command` | Run a command or skill |
| `?` on an empty prompt | Toggle the shortcut help panel |
| Hold `Space` | Voice dictation (if enabled) |

## Useful Built-in Commands

| Command | What It Does |
|---------|-------------|
| `/help` | Show available commands |
| `/init` | Generate or refine CLAUDE.md (`CLAUDE_CODE_NEW_INIT=1` for the interactive flow); offers `/import` when it finds Codex or Gemini CLI config |
| `/import [codex\|gemini\|cursor] [--dry-run] [--yes]` | Bring instruction files, MCP servers, commands, subagents, and skills over from another coding agent (not on Bedrock / Agent Platform / Foundry) |
| `/memory` | Edit CLAUDE.md files; toggle and inspect auto memory (use `/context` to see which files actually loaded) |
| `/doctor [prompt-audit [path]]` (alias `/checkup`) | Setup checkup that diagnoses **and fixes** issues after confirmation; `prompt-audit` (2.1.283+) audits CLAUDE.md, rules, skills, agents, and commands for stale paths and prompting patterns written for older models |
| `/permissions` | Review and modify allow/ask/deny rules (shows source file per rule), working directories, recent auto-mode denials, and the **Auto mode** tab with classifier rules |
| `/hooks` | View hook configurations |
| `/mcp [reconnect (<server>\|all)\|enable\|disable [<server>\|all]]` | MCP server status, OAuth, per-server management; `reconnect all` retries every failed server (2.1.284+) |
| `/plugin [subcommand]` | Plugin manager (Discover, Installed, Marketplaces, Errors tabs); changes apply when you close the panel |
| `/reload-plugins [--force]` / `/reload-skills` | Apply plugin changes when a prompt-cache warning blocked them / re-scan skill directories |
| `/skills` | List skills with token cost; `Space`/`Enter` cycles a skill's visibility to Claude and the `/` menu |
| `/skill-doctor` | What each loaded skill costs in context and how often it is used — prune the rest (2.1.252+) |
| `/context [all]` | Context usage grid with optimization suggestions and the list of loaded CLAUDE.md / auto memory files |
| `/compact [instructions]` | Summarize the conversation to free space |
| `/autocompact [auto\|<tokens>]` | Set how full the context gets before auto-compaction, e.g. `/autocompact 500k` (2.1.221+; saved per model) |
| `/clear [name]` | New conversation (old one stays in `/resume`; aliases `/reset`, `/new`) |
| `/branch [name]` | Branch the conversation at this point in-session (original preserved) |
| `/fork [prompt]` | Copy the conversation into a new **background session**; both continue independently (2.1.212+) |
| `/subtask <task>` | Hand a side task to a forked background subagent whose result returns to this conversation (2.1.212+; was `/fork` before) |
| `/background [prompt]` (alias `/bg`) | Detach this session to run as a background agent and free the terminal |
| `/rewind` (aliases `/checkpoint`, `/undo`) | Restore code / conversation / both, or **Summarize from here / up to here** (also `Esc Esc`) |
| `/resume [session]` / `/rename [name]` | Resume a session by ID or name (attaches to a still-running background session, 2.1.285+) / name the current one |
| `/plan [description]` | Enter plan mode directly |
| `/goal [condition\|clear]` | Keep working across turns until the condition is met |
| `/model [alias\|id]` | Switch model and save as default; press `s` in the picker for session-only |
| `/effort [level\|auto\|status\|ultracode [on\|off]]` | Set reasoning effort (`low`…`xhigh`, `max`); `s` in the slider applies to this session only (2.1.257+); `ultracode on\|off` toggles automatic workflows without changing the level (2.1.284+) |
| `/fast [on\|off]` | Toggle fast mode (Opus with faster output) |
| `/output-style [style]` | List or switch output styles, e.g. `/output-style concise` (2.1.269+) |
| `/usage` (aliases `/cost`, `/stats`) | Session cost, plan limits, prompt-cache statistics, breakdown by skill/subagent/plugin/MCP, and flags for behaviors that account for 10%+ of recent usage (warnings about max effort, workflows, always-on context, and large tool results since 2.1.299) |
| `/btw [question]` | Ephemeral side question — never enters context; `f` forks it into a background subagent with tools |
| `/recap` | One-line session summary on demand |
| `/diff` | Review the working-tree changes, including Claude's edits so far (2.1.260+; a live panel in fullscreen rendering) |
| `/export [filename]` | Export the conversation as plain text |
| `/tasks` (alias `/bashes`) | View running background shells and subagents |
| `/workflows` | Watch/manage dynamic workflow runs |
| `/list-agents` (alias `/peers`) | Subagents, teammates, and other sessions Claude can message (2.1.224+) |
| `/schedule [description]` (alias `/routines`) | Create, update, list, or run cloud Routines (see [Chapter 17](17-cloud-sessions-routines.md)) |
| `/cd <path>` / `/add-dir <path>` | Move the session's working directory / add another directory for file access |
| `/sandbox` | Toggle OS-level filesystem/network sandboxing (supported platforms only) |
| `/statusline` / `/theme` / `/config [key=value]` | UI & configuration (`/config thinking=false`, `/config model=sonnet`) |
| `/status` | Version, model, account, connectivity, session kind, settings sources |
| `/insights` | HTML report on your recent sessions, including how many prompts auto mode would have handled |
| `/update-config [request]` | Describe a settings change and let Claude edit the right `settings.json` |
| `/install-github-app` | Set up GitHub Actions integration interactively (github.com only) |
| `/teleport` (`/tp`) / `/remote-control` (`/rc`) | Pull a cloud session into the terminal / control this session from another device |
| `/security-review` / `/review` / `/code-review` / `/simplify` / `/verify` / `/run` | Review & verification skills — see [Chapter 8](08-skills.md#bundled-skills--commands-built-into-claude-code); `/review` is an alias of `/code-review` (2.1.223+) |
| `/loop` / `/deep-research` / `/batch` | Recurring prompts / bundled research workflow / parallel changes across worktrees |

Removed or renamed: `/agents` wizard (edit `.claude/agents/` or ask Claude); `/ultraplan` (use plan mode); `/fork` has meant "copy into a background session" since 2.1.212, with `/subtask` as the subagent hand-off.

## CLI Flags Worth Knowing

| Flag | Purpose |
|------|---------|
| `claude --continue` / `--resume [id\|name]` | Resume conversations (`--fork-session` to resume under a new session ID); `--resume <id>` searches every project on the machine (2.1.223+) |
| `claude --from-pr 123` | Session picker filtered to sessions linked to a PR or GitLab MR |
| `claude -n <name>` / `--name` | Name the session at launch (resume with `--resume <name>`) |
| `claude -w <name>` / `--worktree` | Start in an isolated git worktree under `.claude/worktrees/` (add `--tmux` for panes); accepts `"#123"`, a GitHub PR URL, or a GitLab MR URL |
| `claude --bg "<prompt>"` / `--background` | Dispatch a background session and return immediately; `--exec` runs a shell command instead; `--agent` picks the main agent. Not combinable with `-p` |
| `claude --cloud "<task>"` | Create a cloud session (`--remote` is a deprecated alias) — see [Chapter 17](17-cloud-sessions-routines.md) |
| `claude --desktop` | Open the Claude Desktop app on the current directory (macOS, x64 Windows; 2.1.285+) |
| `claude --permission-mode <mode>` | `default` (alias `manual`), `acceptEdits`, `plan`, `auto`, `dontAsk`, `bypassPermissions` |
| `claude -p "<prompt>"` | Non-interactive mode for CI/scripts |
| `--output-format text\|json\|stream-json` / `--json-schema <schema>` | Output format in `-p` mode; validated structured output |
| `--permission-prompts none` | In `-p` mode, deny anything that would prompt instead of waiting for a host (2.1.259+) |
| `--max-turns N` / `--max-budget-usd X` | Bound unattended runs |
| `--bare` | Skip discovery of hooks, skills, commands, subagents, plugins, MCP servers, auto memory, and CLAUDE.md for fast scripted calls (see [Chapter 13](13-editors-cicd.md)) |
| `--restricted` | Evaluation-harness mode: no command-running tools or WebFetch, file tools confined to the working directories, only managed settings and `--settings` loaded, `bypassPermissions` refused (2.1.248+) |
| `--safe-mode` | Troubleshooting mode: all customizations off (CLAUDE.md, skills, plugins, hooks, MCP, agents, output styles), permissions and tools normal |
| `--tools "Bash,Edit,Read"` / `--allowedTools` / `--disallowedTools` | Restrict built-in tools / session allow and deny rules |
| `--model <alias\|id>` / `--effort <level>` / `--fallback-model a,b` | Model selection; fallback chains are capped at three models |
| `--agent <name>` / `--agents '<json>'` | Run a subagent definition as the main session agent (`--agents` also accepts a file path with `-p`, 2.1.281+) |
| `--append-system-prompt "..."` | System-prompt-level instruction (stronger than CLAUDE.md). The prompt is recorded on the first request and reused on resume until compaction; pass `--system-prompt-snapshot off` to rebuild it every request |
| `--add-dir <path>` | Add a directory for file access at launch (loads its skills and agents, not its CLAUDE.md unless `CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD=1`) |
| `--settings <file\|json>` / `--setting-sources user,project,local` / `--mcp-config <file>` / `--plugin-dir <path>` | Sideload or restrict configuration sources |
| `--autocompact <auto\|tokens>` | Auto-compact window for this launch only |
| `--teammate-mode in-process\|auto\|tmux\|iterm2` | Agent-team display mode (default `in-process`) |
| `--ax-screen-reader` | Screen-reader mode: flat text rendering (2.1.181+; also `CLAUDE_AX_SCREEN_READER=1` or `"axScreenReader": true`) |
| `claude agents [--json] [--all]` | Dashboard of background sessions / machine-readable list |
| `claude attach\|logs\|stop\|respawn\|rm <id\|name>` | Manage background sessions from the shell (names accepted since 2.1.290) |
| `claude auto-mode defaults\|config\|reset` | Print built-in classifier rules / your effective config / restore defaults |
| `claude mcp add\|list\|get\|remove\|login\|logout` | Manage MCP servers from the shell; `mcp login <name>` runs a server's OAuth flow without the `/mcp` panel (needed for headless runs) |
| `claude plugin install\|uninstall\|validate\|eval [--scope]` | Manage and validate plugins from the shell |
| `claude setup-token` | Long-lived OAuth token for CI (subscription accounts) |
| `claude doctor` | Read-only install and settings diagnostics without starting a session |

## Model Configuration

Current aliases on the Anthropic API (verified against the live account on 2026-10-19): `opus` → **Opus 5.5** (`claude-opus-5-5`, 2.1.280+), `sonnet` → **Sonnet 5.5** (`claude-sonnet-5-5`, 2.1.284+), `haiku` → **Haiku 5.5** (`claude-haiku-5-5`, 2.1.293+), `fable` → **Fable 5.1** (`claude-fable-5-1`, 2.1.257+; the most capable model, never the default — select with `/model fable`), `best` (Fable where your org has access, otherwise the same as `opus`), `opusplan` (Opus during plan mode, Sonnet for execution), `default` (clears any override). All current models run with a native **1M-token context window**, so `opus[1m]` / `sonnet[1m]` have no effect on them (they matter only for Opus 4.6 / Sonnet 4.6).

Aliases resolve lower on other providers: `opus` → Opus 5.5 on Claude Platform on AWS, Amazon Bedrock, and Google Cloud's Agent Platform, **Opus 4.6 on Microsoft Foundry**; `sonnet` → Sonnet 4.6 on Claude Platform on AWS, Sonnet 4.5 on Bedrock / Agent Platform / Foundry; `haiku` → Haiku 4.5 on all four. Pin a specific version with the full model name or `ANTHROPIC_DEFAULT_OPUS_MODEL` / `_SONNET_MODEL` / `_HAIKU_MODEL` / `_FABLE_MODEL`.

**The default model is Opus 5.5 on every plan and provider** (Pro, Max, Team, Enterprise, Anthropic API, Claude Platform on AWS, Bedrock, Agent Platform) since 2.1.280 — the only exception is Microsoft Foundry (Sonnet 4.5). Before 2.1.280 the default was Sonnet 5 on Pro/Team Standard and Opus 5 elsewhere. `ANTHROPIC_DEFAULT_MODEL=<alias|name>` (2.1.236+) changes the model new sessions start on; an org default set by an Enterprise admin takes precedence over the account-type default.

- `/model` switches and saves as your default; press `s` in the picker for session-only. `--model` applies to one session.
- **Effort** is the primary knob for reasoning depth (adaptive reasoning; the models decide per step how much to think). Defaults: `medium` on Opus 5.5, Sonnet 5.5, and Haiku 5.5; `xhigh` on Opus 4.7; `high` on every other model. Levels: `low` (quick, reviewed exchanges), `medium` (scoped feature work), `high` (verification matters, bug fixes), `xhigh`, `max` (session-only; prone to overthinking). `s` in the `/effort` slider applies to this session only (2.1.257+); otherwise the level is saved per model. `effort` in a skill's or subagent's frontmatter overrides the session level while it runs. Prompt phrases like "think hard" are plain text; only the `ultrathink` keyword requests deeper reasoning for one turn.
- **Ultracode** is a setting, not a level: `/effort ultracode on|off` (2.1.284+) makes Claude plan dynamic workflows for substantive tasks at the current effort — see [Chapter 10](10-agent-teams-networks.md).
- **Thinking** cannot be turned off on Opus 5.5, Sonnet 5.5, Haiku 5.5, or Fable models; `Option+T` and `MAX_THINKING_TOKENS=0` have no effect there.
- **Fast mode** (`/fast`, research preview): same model, up to 2.5× faster, higher price (`$8/$40` per MTok on Opus 5.5, `$10/$50` on Opus 5 / 4.8). Supported on Opus 5.5, Opus 5, and Opus 4.8 only; default Opus 5.5 (2.1.280+). Anthropic API and subscription plans only (subscriptions bill fast mode to usage credits; Team/Enterprise need an Owner to enable it); not available on Bedrock, Agent Platform, Foundry, or Claude Platform on AWS.
- **1M context** is on by default for Fable, Sonnet 5+, Haiku 5.5, and Opus 4.7+ on every provider (2.1.287+ for Bedrock / Agent Platform / Foundry); sessions auto-compact at about 967K tokens. `CLAUDE_CODE_DISABLE_1M_CONTEXT=1` holds models to 200K. Haiku 5.5 costs more per token on prompts over 100K tokens.
- **Subagent cost control:** `CLAUDE_CODE_SUBAGENT_MODEL=haiku` is now the *default* for subagents, teammates, and workflow agents (2.1.251+) — a definition's `model:` or a per-spawn choice takes precedence; `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` (2.1.257+) forces it onto every subagent. See [Chapter 9](09-subagents.md).
- **Enterprise:** `availableModels` + `enforceAvailableModels` restrict the picker; `deniedModels` and `availableModelsMatch: "exact"` block specific versions (2.1.283+); `maxEffortLevel` caps effort on every provider; `fallbackModel` (chain of up to three) covers overload.

## Troubleshooting

### Context filling up fast
- `/context` — see what's consuming space; follow its suggestions
- `/usage` — per-skill/plugin/MCP breakdown and behavior warnings; `/skill-doctor` for unused skills
- CLAUDE.md too large? Trim to <200 lines, move excess to skills/rules; `/doctor` proposes the trims
- Uninstall unused plugins (`/plugin` → Installed → "Not used recently")
- Use subagents for exploration; `/compact` at logical boundaries; `/autocompact` to compact earlier ([Chapter 11](11-context-management.md))

### Claude ignoring CLAUDE.md
- `/context` — verify the file is listed under Memory files; `/doctor prompt-audit` finds stale paths and contradictions
- Too long (>200 lines) → trim; conflicting rules → make unambiguous; soft wording → imperative
- Must-happen actions belong in hooks, not CLAUDE.md
- No CLAUDE.md but an `AGENTS.md`? Claude Code reads it natively (2.1.277+) — see [Chapter 2](02-claude-md-memory.md)

### Hooks not firing
- `matcher` must match the **canonical** tool name (`Edit|Write`, `Bash`); plain names are exact matches, anything else is a regex
- `/hooks` shows registered hooks grouped by event; the debug log (`claude --debug`, or `/debug` mid-session) records each hook's exit status and duration
- `InstructionsLoaded` hook or `claude --debug` to trace which instruction files load

### MCP server not working
- `/mcp` — connection status; `reconnect <server>` or `reconnect all`
- Remote (HTTP/SSE) servers auto-reconnect up to five times with exponential backoff from 1 s; stdio servers don't
- OAuth server in a headless run: `claude mcp login <name>` first
- Tools not visible? They're deferred by tool search — that's normal; Claude finds them on demand ([Chapter 6](06-mcp.md))

### Subagents not being used
- Make the `description` field specific; add an agent-delegation rule; invoke explicitly by name

### Plugins not working
- Use the unambiguous form `/plugin install name@marketplace-name`
- `/plugin` → Errors tab; changes apply when you close the panel; `/reload-plugins --force` when a prompt-cache warning skipped them
- LSP plugin errors usually mean the language-server binary is missing from the `PATH` of the shell that started `claude`
- "Plugin not cached": `claude plugin install <name>@<marketplace>` re-downloads a plugin whose install directory is missing

### Slow performance or high memory
- `claude --safe-mode` to check whether a plugin, MCP server, or hook is the cause; `/compact` and a restart with `claude --continue` free memory (a warning appears above 2.5 GB heap)
- Language servers (rust-analyzer, pyright) index the whole project — `/plugin disable <plugin>` if needed
- `claude --debug` + `/doctor` for diagnostics; `/heapdump` for a memory breakdown

---

**Sources (official):**
- [Interactive mode (shortcuts)](https://code.claude.com/docs/en/interactive-mode)
- [Commands reference](https://code.claude.com/docs/en/commands)
- [CLI reference](https://code.claude.com/docs/en/cli-reference)
- [Model configuration](https://code.claude.com/docs/en/model-config) · [Fast mode](https://code.claude.com/docs/en/fast-mode)
- [Troubleshooting](https://code.claude.com/docs/en/troubleshooting) · [Troubleshoot plugins](https://code.claude.com/docs/en/plugins/troubleshooting) · [MCP](https://code.claude.com/docs/en/mcp)

**Next:** [Chapter 16: Project Documentation →](16-project-documentation.md)
