---
description: "Lookup tables: keyboard shortcuts, built-in commands, CLI flags, model aliases and account-dependent defaults, effort and fast mode, and troubleshooting by symptom. Read when looking up a specific command, flag, shortcut, or model, or when diagnosing a problem."
read_when:
  - "looking up a command, CLI flag, keyboard shortcut, or model alias"
  - "troubleshooting: context pressure, ignored CLAUDE.md, hooks not firing, MCP or plugin failures, slow performance"
topics: [reference, commands, cli-flags, keyboard-shortcuts, models, effort, troubleshooting]
verified: 2026-12-02
claude_code_version: "2.1.334"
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
| `/import [codex\|gemini\|cursor] [--dry-run] [--yes]` | Bring instruction files, MCP servers, commands, subagents, and skills over from another coding agent (not on Bedrock / Agent Platform / Foundry / Claude Platform on AWS, through a Claude apps gateway, or with feature-flag fetching off) |
| `/memory` | Edit CLAUDE.md files; toggle and inspect auto memory (use `/context all` to see which files actually loaded) |
| `/doctor [prompt-audit [path]]` (alias `/checkup`) | Setup checkup that diagnoses **and fixes** issues after confirmation; `prompt-audit` (2.1.283+) audits CLAUDE.md, rules, skills, agents, and commands for stale paths and prompting patterns written for older models |
| `/permissions` | Review and modify allow/ask/deny rules (shows source file per rule), working directories, the **Recently blocked** tab (auto-mode blocks; `r` approves one so Claude may retry), and the **Auto mode** tab with classifier rules |
| `/hooks` | View hook configurations |
| `/mcp [reconnect (<server>\|all)\|enable\|disable [<server>\|all]]` | MCP server status, OAuth, per-server management; `reconnect all` retries every failed server (2.1.284+) |
| `/plugin [subcommand]` | Plugin manager (Discover, Installed, Marketplaces, Errors tabs; a Built-in tab lists built-in plugins since 2.1.333); changes apply when you close the panel |
| `/reload-plugins [--force]` / `/reload-skills` | Apply plugin changes when a prompt-cache warning blocked them / re-scan skill directories |
| `/skills` | List skills with token cost; `Space`/`Enter` cycles a skill's visibility to Claude and the `/` menu |
| `/skill-doctor` | What each loaded skill costs in context and how often it is used — prune the rest (2.1.252+) |
| `/context [all]` | Context usage grid with optimization suggestions and the list of loaded CLAUDE.md / auto memory files (fullscreen rendering collapses the per-item breakdown unless you pass `all`) |
| `/compact [instructions]` | Summarize the conversation to free space |
| `/autocompact [auto\|<tokens>]` | Set how full the context gets before auto-compaction, e.g. `/autocompact 500k` or `/autocompact 1M` (2.1.221+; saved per model; also an **Auto-compact window** row in `/config`, 2.1.334+) |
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
| `/fast [on\|off]` | Toggle fast mode (faster Opus and Fable output at a higher price) |
| `/advisor [model\|off]` | Enable or disable the advisor tool, which consults a second model (`fable`, `opus`, `sonnet`, or a model ID) at key moments of a task |
| `/output-style [style]` | List or switch output styles, e.g. `/output-style concise` (2.1.269+) |
| `/usage` (aliases `/cost`, `/stats`) | Session cost, plan limits, prompt-cache statistics, breakdown by skill/subagent/plugin/MCP, and flags for behaviors that account for 10%+ of recent usage (warnings about max effort, workflows, always-on context, and large tool results since 2.1.299) |
| `/btw [question]` | Ephemeral side question — never enters context; `f` forks it into a background subagent with tools |
| `/recap` | One-line session summary on demand |
| `/diff` | Review the working-tree changes, including Claude's edits so far — in fullscreen rendering a live diff panel beside the conversation (added 2.1.260; the docs require 2.1.287+, a git repository, and a terminal at least 110 columns wide), a dialog in the classic renderer |
| `/export [filename]` | Export the conversation as plain text; with a filename it refuses to overwrite an existing file (2.1.327+) |
| `/tasks` (alias `/bashes`) | View and manage this session's background work: shells, subagents (finished ones too), and — since 2.1.329 — scheduled tasks, `/loop` wakeups, the goal, and forks |
| `/workflows` | Watch/manage dynamic workflow runs |
| `/list-agents` (alias `/peers`) | Subagents, teammates, and other sessions Claude can message (2.1.224+) |
| `/schedule [description]` (alias `/routines`) | Create, update, list, or run cloud scheduled tasks (formerly Routines; renamed in 2.1.332) — see [Chapter 17](17-cloud-sessions-routines.md) |
| `/cd <path>` / `/add-dir <path>` | Move the session's working directory / add another directory for file access |
| `/sandbox` | Toggle OS-level filesystem/network sandboxing (supported platforms only) |
| `/statusline` / `/theme` / `/config [key=value]` | UI & configuration (`/config thinking=false`, `/config model=sonnet`) |
| `/tui [classic\|fullscreen]` | Set the terminal renderer and relaunch into it (`classic` accepted since 2.1.327; no argument prints the active one) |
| `/status` | Version, model, account, connectivity, session kind, settings sources |
| `/insights` | HTML report on your recent sessions, including how many prompts auto mode would have handled |
| `/update-config [request]` | Describe a settings change and let Claude edit the right `settings.json` |
| `/install-github-app` | Set up GitHub Actions integration interactively (github.com only) |
| `/ship [level] [pr] [+bot]` / `/steward [pr] [+bot]` | Commit, push, open a GitHub PR, review it, then watch it and push fixes for review feedback and failing checks / watch an already-open PR without the review (2.1.330+; `/ship stop` ends the watch) — see [Chapter 18](18-verification-shipping.md) |
| `/auto-mode-setup` | Draft `autoMode.environment` entries from the project and recent sessions, review, and save to user settings — see [Chapter 4](04-permissions.md#auto-mode) |
| `/teleport` (`/tp`) / `/remote-control` (`/rc`) | Pull a cloud session into the terminal / control this session from another device |
| `/security-review` / `/review` / `/code-review` / `/simplify` / `/verify` / `/run` | Review & verification skills — see [Chapter 8](08-skills.md#bundled-skills--commands-built-into-claude-code); `/review` is an alias of `/code-review` (2.1.223+), and `/ultrareview` of `/code-review ultra` |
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
| `claude --desktop` | Open the Claude Desktop app on the current directory (macOS, x64 Windows; 2.1.285+; Windows on Arm per the 2.1.334 changelog) |
| `claude --permission-mode <mode>` | `default` (alias `manual`), `acceptEdits`, `plan`, `auto`, `dontAsk`, `bypassPermissions` |
| `claude -p "<prompt>"` | Non-interactive mode for CI/scripts |
| `--output-format text\|json\|stream-json` / `--json-schema <schema>` | Output format in `-p` mode; validated structured output |
| `--permission-prompts none` | In `-p` mode, deny anything that would prompt instead of waiting for a host (2.1.259+) |
| `--max-turns N` / `--max-budget-usd X` | Bound unattended runs |
| `--bare` | Skip discovery of hooks, skills, commands, subagents, plugins, MCP servers, auto memory, and CLAUDE.md for fast scripted calls (see [Chapter 13](13-editors-cicd.md)) |
| `--restricted` | Evaluation-harness mode: no command-running tools or WebFetch, file tools confined to the working directories, only managed settings and `--settings` loaded, `bypassPermissions` refused (2.1.248+) |
| `--safe-mode` | Troubleshooting mode: all customizations off (CLAUDE.md, skills, plugins, hooks, MCP, agents, output styles), permissions and tools normal |
| `--tools "Bash,Edit,Read"` / `--allowedTools` / `--disallowedTools` | Restrict built-in tools / session allow and deny rules. Put a list in **one** comma-separated value (`--allowedTools "Read,Edit,Bash(npm test)"`): since 2.1.333 some lists given as several values stop the launch |
| `--model <alias\|id>` / `--effort <level>` / `--fallback-model a,b` | Model selection; fallback chains are capped at three models |
| `--agent <name>` / `--agents '<json>'` | Run a subagent definition as the main session agent (`--agents` also accepts a file path with `-p`, 2.1.281+) |
| `--append-system-prompt "..."` | System-prompt-level instruction (stronger than CLAUDE.md). The prompt is recorded on the first request and reused on resume until compaction; pass `--system-prompt-snapshot off` to rebuild it every request |
| `--add-dir <path>` | Add a directory for file access at launch (loads its skills and agents, not its CLAUDE.md unless `CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD=1`) |
| `--settings <file\|json>` / `--setting-sources user,project,local` / `--mcp-config <file>` / `--plugin-dir <path>` | Sideload or restrict configuration sources |
| `--autocompact <auto\|tokens>` | Auto-compact window for this launch only |
| `--teammate-mode in-process\|auto\|tmux\|iterm2` | Agent-team display mode (default `in-process`) |
| `--ax-screen-reader` | Screen-reader mode: flat text rendering without borders or animations; forces the classic renderer (also `CLAUDE_AX_SCREEN_READER=1` or `"axScreenReader": true`) |
| `claude agents [--json] [--all]` | Dashboard of background sessions / machine-readable list |
| `claude attach\|logs <id\|name>` | Open a background session or print its recent output (part of a session name accepted since 2.1.290; `attach` by name only while the session is running) |
| `claude stop\|respawn\|rm <id>` | Stop, restart, or remove a background session (ID only) |
| `claude auto-mode defaults\|config\|reset` | Print built-in classifier rules / your effective config / restore defaults |
| `claude mcp add\|list\|get\|remove\|login\|logout` | Manage MCP servers from the shell; `mcp login <name>` runs a server's OAuth flow without the `/mcp` panel (needed for headless runs); `mcp add --web <name> <url>` adds a remote server to your claude.ai account as a connector (2.1.330+; Team/Enterprise 2.1.332+) |
| `claude plugin install\|uninstall\|validate\|eval [--scope]` | Manage and validate plugins from the shell |
| `claude setup-token` | Long-lived OAuth token for CI (subscription accounts) |
| `claude doctor` | Read-only install and settings diagnostics without starting a session |

## Model Configuration

Current aliases on the Anthropic API (each alias checked on a live subscription account on 2026-12-02 with `claude -p --model <alias> --output-format json`): `opus` → **Opus 5.5** (`claude-opus-5-5`, 2.1.280+), `sonnet` → **Sonnet 5.5** (`claude-sonnet-5-5`, 2.1.284+), `haiku` → **Haiku 5.5** (`claude-haiku-5-5`, 2.1.293+), `fable` → **Fable 5.2** (`claude-fable-5-2`, 2.1.321+; Fable 5 in Claude apps gateway sessions; never the default — select with `/model fable`; Fable 5.1 is reachable only by its model ID), `best` (the same model as `opus` since 2.1.321; before that it followed `fable`), `opusplan` (Opus during plan mode, Sonnet for execution), `default` (clears any override). All current models run with a native **1M-token context window**, so `opus[1m]` / `sonnet[1m]` have no effect on them (they matter only for Opus 4.6 / Sonnet 4.6).

Aliases resolve lower on other providers (2.1.332+): `opus` → Opus 5.5 on every provider; `sonnet` → Sonnet 5.5 on Google Cloud's Agent Platform, Microsoft Foundry, and Claude Models on Google Cloud (Anthropic managed), Sonnet 4.6 on Claude Platform on AWS, Sonnet 4.5 on Amazon Bedrock (Sonnet 5 on the Mantle endpoint alone); `haiku` → Haiku 4.5 on all of them. Pin a specific version with the full model name or `ANTHROPIC_DEFAULT_OPUS_MODEL` / `_SONNET_MODEL` / `_HAIKU_MODEL` / `_FABLE_MODEL`.

**The default model is Opus 5.5 on every plan and provider** (Pro, Max, Ultra, Team, Enterprise, Anthropic API, Claude Platform on AWS, Claude Models on Google Cloud, Bedrock, Agent Platform) since 2.1.280 — the only exception is Microsoft Foundry, which defaults to **Sonnet 5.5** (2.1.332+; deploy `claude-sonnet-5-5` or set `ANTHROPIC_DEFAULT_SONNET_MODEL`). `ANTHROPIC_DEFAULT_MODEL=<alias|name>` (2.1.236+) changes the model new sessions start on; an org default set by an Enterprise admin takes precedence over the account-type default.

**Choosing a model and effort level** (Anthropic's November 2026 guidance — advice, not harness behavior):

| Work | Start with |
|------|-----------|
| Most coding and knowledge work | Opus 5.5 at its default `medium` |
| Well-scoped work: a bug fix, a feature built against a spec, repeated agent tasks | Sonnet 5.5 at `medium`, then `high` |
| High-volume simple work; subagents that search files, read logs, or summarize | Haiku 5.5 (or Sonnet 5.5) at the model's default |
| Major refactors and migrations, architecture planning, leading many subagents, long unattended runs | Fable 5.2 at `medium`, then `high` |

- **When quality falls short, escalate in this order:** (1) give the model a way to verify its own work (a test, a build, a script that calls the endpoint); (2) raise effort one level; (3) move to the next model up, starting at a *lower* effort than you used on the smaller one. Past `high`, test the next model up instead of `xhigh`/`max` — before raising Opus 5.5 past `high`, try Fable 5.2.
- **With an automatic outcome check** (tests, a schema), run everything at `low` and re-run only the failures at `high`.
- **Switch models at a natural break:** the prompt cache belongs to the model that wrote it, so the first turn on a new model pays the cache-write price for the whole conversation. Run `/compact` first, or start a fresh session with a short written plan.
- **Keep code edits and judgment calls on the main model;** give small models only work where a mistake is cheap to spot. `opusplan` does the reverse (edits on Sonnet) — measure it on your own tasks before making it a default.

- `/model` switches and saves as your default; press `s` in the picker for session-only. `--model` applies to one session.
- **Effort** is the primary knob for reasoning depth (adaptive reasoning; the models decide per step how much to think). Defaults: `medium` on Fable 5.2, Opus 5.5, Sonnet 5.5, and Haiku 5.5; `xhigh` on Opus 4.7; `high` on every other model. Levels: `low` (quick, reviewed exchanges), `medium` (scoped feature work), `high` (verification matters, bug fixes), `xhigh`, `max` (session-only; prone to overthinking). `s` in the `/effort` slider applies to this session only (2.1.257+); otherwise the level is saved per model. `effort` in a skill's or subagent's frontmatter overrides the session level while it runs. Prompt phrases like "think hard" are plain text; only the `ultrathink` keyword requests deeper reasoning for one turn (in the interactive terminal it runs that turn at `xhigh` on Opus/Sonnet/Haiku 5.5 and Fable 5.1/5.2 through the Anthropic API, 2.1.311+ — not where the keyword can't raise a turn, such as Bedrock, Agent Platform, or a Claude apps gateway, where you set the effort level instead; `CLAUDE_CODE_DISABLE_ULTRATHINK=1` turns the keyword off, 2.1.316+). Use `ultrathink` for one hard question in otherwise routine work instead of changing the level, and save `max` for a hard problem Claude works through without you.
- **Ultracode** is a setting, not a level: `/effort ultracode on|off` (2.1.284+) makes Claude plan dynamic workflows for substantive tasks at the current effort — see [Chapter 10](10-agent-teams-networks.md).
- **Thinking** cannot be turned off on Opus 5.5, Sonnet 5.5, Haiku 5.5, or Fable models; `Option+T` and `MAX_THINKING_TOKENS=0` have no effect there.
- **Fast mode** (`/fast`): same model, up to 2.5× faster, higher price (`$16/$80` per MTok on Fable 5.2, `$8/$40` on Opus 5.5, `$10/$50` on Opus 5). Generally available on Fable 5.2 and Opus 5.5; research preview on Opus 5; **removed for Opus 4.8 on 2026-11-30** (the API rejects such requests — switch to Opus 5.5 or turn fast mode off). Available through the Anthropic Console API, on subscription plans (billed to usage credits, which must be turned on; Team/Enterprise need an Owner to enable it), and on Google Cloud's Agent Platform for Fable 5.2 (2.1.322+, with conditions); not on Bedrock, Foundry, or Claude Platform on AWS.
- **1M context** is on by default for Fable, Sonnet 5+, Haiku 5.5, and Opus 4.7+ on every provider (2.1.287+ for Bedrock / Agent Platform / Foundry). **Auto-compaction no longer waits for the full window:** on these models the default `auto` window is 400K, so a session compacts at about 367K tokens (2.1.334+, rolling out; already on with third-party providers or telemetry off). `/autocompact 1M` restores the full window (compaction at about 967K) for that model; see [Chapter 11](11-context-management.md). `CLAUDE_CODE_DISABLE_1M_CONTEXT=1` holds models to 200K. Haiku 5.5 costs more per token on prompts over 100K tokens. A model ID Claude Code doesn't recognize (a gateway alias) is assumed to have a 1M window, not 200K (2.1.323+).
- **Subagent cost control:** `CLAUDE_CODE_SUBAGENT_MODEL=<alias>` sets the model for subagents, teammates, and workflow agents that don't name one — since 2.1.251 it is a *default*, ranked below a per-spawn choice and a definition's `model:` (unset, subagents inherit the conversation's model). It doesn't move the built-in Explore and Plan agents; `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` (2.1.257+) forces the model onto every subagent. `CLAUDE_CODE_SUBAGENT_EFFORT=<level>` (changelog 2.1.316; the docs page says 2.1.315+) is the matching default effort for subagents and workflow agents (not forks, forked skills, or teammates). See [Chapter 9](09-subagents.md).
- **Enterprise:** `availableModels` + `enforceAvailableModels` restrict the picker; `deniedModels` and `availableModelsMatch: "exact"` block specific versions (2.1.283+); `maxEffortLevel` caps effort on every provider; `fallbackModel` (chain of up to three) covers overload.

## Troubleshooting

For any "my CLAUDE.md / settings / hook / MCP server / skill isn't taking effect" symptom, the official [Debug your configuration](https://code.claude.com/docs/en/debug-your-config) page walks through `/context`, resolved settings (`/doctor`, `/status`), `/mcp`, then `/hooks`.

### Context filling up fast
- `/context all` — see what's consuming space; follow its suggestions
- `/usage` — per-skill/plugin/MCP breakdown and behavior warnings; `/skill-doctor` for unused skills
- CLAUDE.md too large? Trim to <200 lines, move excess to skills/rules; `/doctor` proposes the trims
- Uninstall unused plugins (`/plugin` → Installed → "Not used recently")
- `/clear` between unrelated tasks; `/compact` at logical boundaries; `/autocompact` to compact earlier or later ([Chapter 11](11-context-management.md))

### Claude ignoring CLAUDE.md
- `/context all` — verify the file is listed under Memory files; `/doctor prompt-audit` finds stale paths and contradictions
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
- [Model configuration](https://code.claude.com/docs/en/model-config) · [Fast mode](https://code.claude.com/docs/en/fast-mode) · [Advisor](https://code.claude.com/docs/en/advisor) · [Feature availability by plan and provider](https://code.claude.com/docs/en/feature-availability)
- [Which Claude model should you build with?](https://claude.dev/blog/which-claude-model-should-you-build-with/) (Anthropic, November 2026 — guidance) · [Best practices](https://code.claude.com/docs/en/best-practices)
- [Troubleshooting](https://code.claude.com/docs/en/troubleshooting) · [Debug your configuration](https://code.claude.com/docs/en/debug-your-config) · [Troubleshoot plugins](https://code.claude.com/docs/en/plugins/troubleshooting) · [MCP](https://code.claude.com/docs/en/mcp)

**Next:** [Chapter 16: Project Documentation →](16-project-documentation.md)
