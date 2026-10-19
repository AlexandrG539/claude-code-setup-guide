---
description: "Permissions: which mode a session starts in (auto mode by default since 2.1.283), allow/ask/deny rule syntax and its limits, the six permission modes, auto-mode classifier configuration, headless flags, workspace trust, and OS-level sandboxing. Read before installing plugins or running commands in a new project."
read_when:
  - "always — core chapter, set permissions before installing anything"
topics: [permissions, permission-modes, plan-mode, auto-mode, sandbox, settings-json, workspace-trust]
verified: 2026-10-19
claude_code_version: "2.1.303"
---

# Chapter 4: Permissions, Permission Modes & Sandboxing

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [Rules](03-rules.md) · **Next:** [Plugins](05-plugins.md)

Permissions control what tools Claude can use without asking. Set these **early** — before installing plugins or running commands. Unlike CLAUDE.md, permission rules are **enforced by Claude Code itself**, regardless of what the model decides. Three layers stack: the **permission mode** sets the baseline, **rules** pre-approve or block specific tools, and the **sandbox** limits what shell commands can physically reach.

## Which mode a session starts in

Since 2.1.283, **auto mode is the built-in starting mode** for interactive terminal and VS Code sessions on every plan and provider (before that, only on Pro/Max/Team). Plan your configuration for auto mode, not for a prompt-per-action session. The starting mode is the first of:

1. `--permission-mode <mode>` (or `--dangerously-skip-permissions`).
2. `permissions.defaultMode` in a settings file. `auto` and `bypassPermissions` take effect only from **user** (`~/.claude/settings.json`), `--settings`, or managed settings; in `.claude/settings.json` / `.claude/settings.local.json` they are ignored (`bypassPermissions` since 2.1.257). `default`, `acceptEdits`, and `plan` work from any file.
3. The built-in default: `auto` in a terminal or VS Code; `default` when any settings file sets `permissions.disableAutoMode: "disable"`, in HIPAA-configured orgs (2.1.285+), and in `claude -p` / SDK sessions that fetch feature flags (sessions that don't — third-party providers, telemetry off — start in `auto` since 2.1.285).

If the selected mode is `auto` but auto mode is unavailable (unsupported model, org disabled it), the session starts in Manual. The VS Code extension never reads project settings for the starting mode.

## Configuration

In `.claude/settings.json` (committed, shared with the team):

```json
{
  "permissions": {
    "allow": [
      "Bash(npm run *)",
      "Bash(npm test*)",
      "Bash(npm install*)",
      "Bash(npx prettier *)",
      "Bash(npx tsc *)",
      "Bash(npx vitest *)",
      "Bash(npx eslint *)",
      "Bash(git add *)",
      "Bash(git commit *)",
      "Bash(git checkout *)",
      "Bash(git switch *)",
      "Bash(git stash*)",
      "Bash(git merge *)",
      "Bash(git rebase *)"
    ],
    "ask": [
      "Bash(git push *)",
      "Bash(gh pr create *)"
    ],
    "deny": [
      "Bash(git push --force*)",
      "Bash(git reset --hard*)",
      "Read(.env*)",
      "Read(**/*.pem)",
      "Read(**/*secret*)",
      "Read(**/*credential*)"
    ]
  }
}
```

Why each block exists:

- **`allow`** — narrow rules for dev tools. In auto mode these still resolve before the classifier; broad rules (`Bash(*)`, `Bash(python*)`, package-manager `run` commands, `Agent`, `Monitor`) are **dropped on entering auto mode** and restored when you leave it, so don't rely on them — the template's first rule, `Bash(npm run *)`, is one of those; it serves Manual/acceptEdits sessions and `-p --permission-mode dontAsk`.
- **`ask`** — the official human checkpoint for auto mode: content-scoped ask rules always prompt, even in auto mode, which otherwise allows pushes to **any branch including the default branch** and PR creation. Drop these two rules only for repos where unattended pushes are wanted.
- **`deny`** — hard blocks evaluated before everything else, in every mode including `bypassPermissions`. `Read(.env*)` also matches `.env.example`, so keep variable names in CLAUDE.md or the README instead of pointing Claude at that file.

Purely read-only commands (`ls`, `cat`, `grep`, `git status`, `git diff`, `git log`, `cd` within the project, …) are a built-in read-only set and never prompt; exceptions that still prompt in Manual mode: unquoted globs on commands with write-capable flags (`find`, `sed`, `git`), `cd` combined with `git` or an unresolvable redirect, `ps` forms that print environment variables, and commands over 10,000 characters or that the parser can't analyze.

Project `allow` rules and `additionalDirectories` apply only after the user accepts the **workspace trust** dialog for the repository; `deny`/`ask` apply immediately. See [Workspace trust](#workspace-trust-and-headless-runs).

## Permission Rule Syntax

| Pattern | Meaning |
|---------|---------|
| `Bash` or `Bash(*)` | All Bash commands (as a **deny**, removes the tool from Claude's context entirely) |
| `Bash(npm run build)` | Exact command |
| `Bash(npm run *)` | Prefix wildcard; also matches the bare `npm run` (`:*` suffix is an equivalent trailing form) |
| `Bash(git * main)` | Wildcards work at **any position**, but an **allow** rule with `*` before the subcommand triggers a startup warning (2.1.246+) because it also matches options like `git -c core.fsmonitor=<script>`; use this shape for `deny`/`ask` only |
| `Bash(* --version)` | Leading wildcard |
| `Read(.env*)` | gitignore-style path pattern — bare filenames match at any depth |
| `Edit(/src/**/*.ts)` | Leading `/` anchors at the **primary working directory** for project/local settings and CLI rules, at `~/.claude/` for user settings, and at the file's directory for `--settings <file>` — never the filesystem root; `//path` is absolute; `~/path` is home |
| `Edit(src/**)` | As an **allow** rule matches only `<cwd>/src`; write `Edit(**/src/**)` for any depth. `deny`/`ask` keep any-depth matching |
| `WebFetch(domain:example.com)` | Domain-scoped fetch; `domain:*.example.com` for subdomains; `domain:*` also opens the sandbox allowlist, bare `WebFetch` does not |
| `mcp__<server>__*` | All tools of an MCP server — write this form; since 2.1.299 `mcp__a` no longer matches servers named `a__b` or `a_`. One tool: `mcp__<server>__<tool>`; plugin servers: `mcp__plugin_<plugin>_<server>__*` |
| `Agent(Explore)` | Controls which subagents can be spawned |
| `Cd(~/code/**)` | Restricts `/cd` targets; any `Cd` allow rule switches `/cd` to allowlist mode |
| `Tool(param:value)` | Deny/ask rules can match a top-level scalar parameter: `Agent(model:opus)`, `Agent(isolation:worktree)`, `Bash(run_in_background:true)`, `Bash(dangerouslyDisableSandbox:true)`; `*` works in the value. Content fields (`command`, `file_path`, `url`) are **not** matchable |

**Evaluation order:** Deny → Ask → Allow. First match wins; specificity does not change the order, so a broad deny always beats a narrow allow.

Subtleties worth knowing (all official):

- The space before `*` enforces a word boundary: `Bash(ls *)` matches `ls -la` but not `lsof`; `Bash(ls*)` matches both.
- Claude Code splits compound commands on `&&`, `||`, `;`, `|`, `|&`, `&`, newlines — an allow rule must match **each** subcommand. Deny/ask rules also match commands nested in subshells, `$(...)` substitutions, and loop bodies. A dangling `&&` makes the command unparseable, so no allow rule approves it.
- Process wrappers `timeout`, `time`, `nice`, `nohup`, `stdbuf`, the builtins `command`/`builtin`, zsh `noglob`, bare `xargs`, and a leading assignment of known-safe env vars (`NODE_ENV=test`) are stripped before matching. Environment runners (`npx`, `docker exec`, `devbox run`, `mise exec`) are **not** — write rules that include the inner command (`Bash(devbox run npm test)`). Exec wrappers (`watch`, `setsid`, `ionice`, `flock`) and `find` with `-exec`/`-delete`/`-fprint` can never be prefix-approved; use an exact-match rule or a PreToolUse hook.
- **A Bash rule matches the command as written, not the program.** `Bash(git push *)` in deny stops `git push origin main` but not `git -C . push`, `/usr/bin/git push`, or `sh -c 'git push'`. Treat deny rules as guardrails against the usual spelling; for a real boundary use the [sandbox](#sandboxing) or a hook.
- Argument-constraining patterns like `Bash(curl http://github.com/ *)` are fragile (options, redirects, variables bypass them). Prefer: deny `curl`/`wget`, allow `WebFetch(domain:...)`, and pair with the sandbox network allowlist.
- Redirect targets are checked like file tools: `> file` against `Edit` rules, `< file` against `Read` rules (2.1.257+), `tee` destinations too (2.1.269+).
- `Read`/`Edit` rules apply to Claude's file tools, recognized file commands (`cat`, `sed`, `tee`, …), `@file` mentions, and IDE selections — **not** to arbitrary subprocesses (a Python script opening a file). A `Read` deny also blocks Edit/Write on that path (NotebookEdit excluded — add an `Edit` deny). `.claudeignore` has no effect.
- Path rules exist for `Edit()` and `Read()` only: `Write(...)`, `NotebookEdit(...)`, `Glob(...)` path rules are accepted but never consulted (startup warning, 2.1.210+).
- Deny/ask rules accept tool-name globs (`"mcp__*"`, `"*"`); allow rules accept globs only after a literal `mcp__<server>__` prefix.

## Permission Strategy

1. **Allow narrowly for development tools** — package managers, formatters, linters, test runners; one rule per command family.
2. **Ask before outward-facing actions** — `git push`, `gh pr create`, deploys. This is the auto-mode checkpoint.
3. **Deny destructive operations** — force push, hard reset.
4. **Deny secret access** — env files, keys, credentials.
5. **Add project-specific allows** (`pnpm`, `turbo`, `cargo`, `pytest`, `go test`, …).
6. Run the built-in `/fewer-permission-prompts` skill after a few sessions: it scans transcripts for read-only calls you keep approving and proposes an allowlist.

Don't duplicate `deny` rules as CLAUDE.md prose for enforcement — but do keep behavioral rules like "never force-push" in CLAUDE.md as well: the auto-mode classifier reads CLAUDE.md, so one sentence steers both Claude and the classifier.

### User-Local vs Project Permissions

- **`.claude/settings.json`** (committed) — project-wide rules shared with the team.
- **`.claude/settings.local.json`** — personal approvals accumulated via "Yes, don't ask again" (Bash commands and WebFetch domains save permanently; file-edit approvals last until session end). Since 2.1.211 the file lives at the **git repository root** (resolved through worktrees to the main checkout), so a grant persists across worktrees and subdirectories; Claude Code adds `**/.claude/settings.local.json` to your global git excludes the first time it writes it. Rules starting with `/` still anchor at the session's primary working directory.

Review both anytime with `/permissions` — the UI shows every rule and its source file; changes apply from Claude's next tool call (2.1.234+).

### Workspace trust and headless runs

A repository's `permissions.allow`, `additionalDirectories`, `.mcp.json` servers, and `extraKnownMarketplaces` are capability grants, so an interactive session holds them until the user accepts the trust dialog (keyed on the repo root). `claude -p` and SDK sessions **never show the dialog**: project allow rules are skipped with a stderr warning, while hooks, `env`, and `.mcp.json` servers still run. Before running `claude -p` in a repository you didn't write, limit what it can load:

```bash
claude -p "..." --setting-sources user      # ignore the project's settings files and .mcp.json
claude -p "..." --bare                      # no project hooks, skills, commands, subagents, plugins, .mcp.json
claude -p "..." --settings '{"disableAllHooks": true}'
```

A tracked (committed) `.claude/settings.local.json` is treated as repository-supplied and gated the same way.

## Permission Modes

Cycle modes with **Shift+Tab** (from `auto` the first press goes to `default`, then `default` → `acceptEdits` → `plan` → optional modes), start with `claude --permission-mode <mode>`, or set `defaultMode` in settings.

| Mode | Behavior |
|------|----------|
| `default` | Prompts on first use of each tool. Labeled **Manual** in the CLI and IDE extensions; `manual` is accepted as an alias |
| `acceptEdits` | Auto-accepts file edits and common filesystem commands (`mkdir`, `touch`, `rm`, `mv`, `cp`, `sed`) inside the working directories |
| `plan` | **Plan mode**: Claude reads and explores but doesn't edit; with auto mode available, the classifier reviews non-read-only planning commands instead of prompting (`useAutoModeDuringPlan`, on by default) |
| `auto` | Auto-approves with a background safety classifier; risky actions are **blocked** (Claude gets the reason and tries an alternative), not prompted. The built-in default |
| `dontAsk` | Auto-denies anything that would prompt; never in the Shift+Tab cycle. For CI: `claude -p "run the tests" --permission-mode dontAsk --allowedTools "Bash(npm test)" "Read"` |
| `bypassPermissions` | Skips prompts and protected-path checks. Still prompts for explicit `ask` rules, `AskUserQuestion`/`requiresUserInteraction` tools, critical-path `rm` (with a 2-minute countdown, 2.1.281+), and cross-session safeguards. Refused as root/sudo and under `--restricted`. Only for isolated containers/VMs |

Writes to **protected paths** (`.git`, `.claude`, `.vscode`, `.idea`, `.husky`, shell rc files, `.npmrc`, `.mcp.json`, `.claude.json`, `.pre-commit-config.yaml`, …) are never auto-approved by allow rules: they prompt in Manual/acceptEdits, go to the classifier in auto mode, and are denied in `dontAsk`.

### Plan mode — use it deliberately

Plan mode is one of the highest-leverage workflow habits: for any non-trivial change, let Claude explore and produce a plan first, review it, then approve execution.

- Enter with `Shift+Tab` (cycle) or the `/plan` command (`/plan fix the auth bug`); start a session in it with `claude --permission-mode plan`; make it a project default with `"defaultMode": "plan"` in `.claude/settings.json`.
- On the plan prompt: **Yes, and use auto mode** / **Yes, manually approve edits** / **No, keep planning**; `Ctrl+G` opens the plan in your editor before approval.
- The `opusplan` model alias uses Opus for plan mode, then switches to Sonnet for execution (see [model configuration](15-reference.md#model-configuration)).

### Auto mode

A separate classifier model reviews actions before they run. Decision order per action: (1) your deny/ask/allow rules resolve first (except protected-path writes and critical-path `rm`); (2) reads and working-directory edits are auto-approved; (3) everything else — shell commands, network, outward-facing actions — goes to the classifier; (4) a block returns the matched rule name (e.g. `[Data Exfiltration]`) to Claude, which tries an alternative. If the classifier blocks 3 actions in a row or 20 total (not configurable), auto mode pauses and prompting resumes; blocked actions appear under `/permissions` → **Recently denied** (`r` retries one).

What it blocks by default (abridged): `curl | bash`, force push, discarding uncommitted work (`git reset --hard`, `git clean -fd`), amending commits it didn't create, production deploys/migrations, IAM changes, merging unapproved PRs, printing live credentials, pushing to repos or orgs you didn't name, autonomous agent loops started without a sandbox. What it allows by default: working-directory file operations, installing declared dependencies, read-only HTTP, reading `.env` for its matching API, and **pushing to any branch, including the default branch** (2.1.211+) — hence the `ask` checkpoint above.

Configuration and controls:

- **Boundaries in conversation** ("don't push until I review") are honored but re-read from the transcript, so compaction can drop them. For a durable boundary use `ask`/`deny` rules.
- **`/permissions` → Auto mode tab** (2.1.246+) views and edits classifier rules; saves to `~/.claude/settings.json`.
- **`autoMode.environment` / `allow` / `soft_deny` / `hard_deny`** — prose rule lists for trusted infrastructure and org-specific blocks. Include `"$defaults"` in every list you set (anywhere in the array) or you replace that list's built-in entries. Read only from user, managed, or `--settings` — never from repo files. `autoMode.classifyAllShell: true` suspends every Bash allow rule in auto mode so the classifier sees all shell commands.
- **CLI:** `claude auto-mode defaults` (built-in rules), `config` (effective config), `critique` (AI review of your custom rules), `reset [--yes]` (2.1.212+).
- **Server-side review** (2.1.271+ Pro/Max/Team, 2.1.278+ Enterprise/API/cloud providers): the server checks actions as part of the model request; no verdict means the action is denied, not run. `CLAUDE_CODE_AUTO_MODE_SERVER=0` forces the local classifier; `CLAUDE_CODE_AUTO_MODE_MODEL` picks the model of the **local** classifier only (2.1.302+). `/status` shows an `Auto mode server` row.
- **Reads outside the working directories:** the first such Read/Grep/Glob prompts once (not in `-p`); answering "block" sets `permissions.blockReadsOutsideWorkingDirectories: true` (2.1.257+), which then refuses such reads in every mode.
- **Subagents:** the task description is checked at spawn, each action goes through the same order, and the final report is reviewed; a subagent's `permissionMode` frontmatter is ignored in auto mode.
- **PostToolUse hooks** can annotate a tool result for the classifier via `classifierContext` (2.1.236+; see [Chapter 7](07-hooks.md)).

Availability: all plans and providers; admins remove it with `permissions.disableAutoMode: "disable"` in managed settings (a running session leaves auto mode when the setting arrives, 2.1.251+). Supported models: on the Anthropic API and Claude Platform on AWS, Opus 4.6+, Sonnet 4.6+, Haiku 5.5, Fable; on Bedrock, Google Cloud's Agent Platform, Foundry, and gateway sessions, Sonnet 5+, Opus 4.7+, Haiku 5.5 (2.1.293+), Fable. The old `CLAUDE_CODE_ENABLE_AUTO_MODE=1` opt-in is obsolete.

### Flags for unattended runs

| Flag | Effect |
|------|--------|
| `--permission-prompts none` (2.1.259+) | In `-p` mode, anything that would prompt is denied while the active mode (including auto) keeps deciding |
| `--restricted` (2.1.248+) | Removes command/code tools and WebFetch (unless named in `--tools`), confines file tools to the working directories, loads only managed settings and `--settings`, refuses `bypassPermissions` — for harnesses on shared machines |
| `--permission-mode dontAsk --allowedTools "..."` | Exact allowlist for CI |
| `--dangerously-skip-permissions` | Only inside a container/VM, as a non-root user |

## Sandboxing

Permissions and sandboxing are complementary: permissions control what Claude *may attempt*; the sandbox is OS-level enforcement of what Bash/PowerShell/Monitor commands *can physically reach* (filesystem and network), even under prompt injection or a command spelled to dodge a rule.

- **Off by default.** Turn it on per session with `/sandbox`, or `"sandbox": {"enabled": true}` in `~/.claude/settings.json` (all projects) or managed settings (org). Runs on macOS (Seatbelt), Linux and WSL2 (needs `bubblewrap` + `socat`; `/sandbox` shows a Dependencies tab when something is missing). Native Windows runs unsandboxed. If the sandbox can't start, commands run unsandboxed unless `sandbox.failIfUnavailable: true`.
- **Default boundary:** writes only to the working directory, a per-user temp dir, and added directories (protected paths stay write-denied); reads almost everywhere; **no network** except hosts in `network.allowedDomains` (starts empty — the first new host prompts, or in auto mode Claude lists the hosts a command needs on the command and the classifier reviews them, 2.1.271+).
- **Auto-allow mode** (`autoAllowBashIfSandboxed: true`, the default) runs sandboxed commands without prompting, replacing the whole-tool Bash prompt. Still enforced: deny rules, content-scoped ask rules (`Bash(git push *)`), critical-path `rm`, Monitor commands, and commands with leading env assignments or `eval`. Not applied in plan mode (2.1.212+).
- **Unsandboxed retry:** when a command fails in the sandbox Claude may retry with `dangerouslyDisableSandbox`; Manual/acceptEdits prompt, auto mode asks the classifier, `dontAsk` denies. Add `"ask": ["Bash(dangerouslyDisableSandbox:true)"]` to always be asked, or set `sandbox.allowUnsandboxedCommands: false` (strict mode) to forbid it.
- **Rule merging:** `Edit` allow rules grant sandbox write access; `Read`/`Edit` deny rules and `WebFetch(domain:...)` rules merge into the sandbox config. `sandbox.credentials` can `deny` or `mask` credential files/env vars for sandboxed commands.
- **Settings that only user/managed/`--settings` may set:** `sandbox.filesystem.disabled` (2.1.216+, keeps network control while skipping filesystem isolation), credential masking, `network.tlsTerminate`. `sandbox.network.strictAllowlist: true` (2.1.219+) denies non-allowlisted hosts outright. Under a managed admin-required sandbox, repository files cannot loosen it at all (2.1.285+).
- **Outside the sandbox:** Claude's file/web tools (governed by permission rules), command hooks, local MCP servers, LSP servers, plugin monitors, commands you type at the `!` prompt, and `excludedCommands`. To contain those too, run Claude Code itself in a container or the sandbox runtime.

## Hooks as a permission layer

`PreToolUse` hooks run before the permission check and can deny, force a prompt, or allow (see [Chapter 7](07-hooks.md)). The rules of precedence:

- Deny and ask rules apply regardless of hook output — a hook cannot un-deny, and `requiresUserInteraction` tools, network-path reads, and critical-path `rm` still prompt.
- A hook exiting 2 blocks the call even when an allow rule matches.
- A hook's `allow` has no effect in plan mode on non-read-only calls (except `ExitPlanMode`).
- A **mod** (plugin code running inside Claude Code) can override a non-managed hook's block and an ask rule; deny rules hold over mods on managed or Team/Enterprise machines.

Recommended default: narrow allow rules + `ask` checkpoints + hooks for must-hold rules (branch protection, protected files). The older pattern "allow all of `Bash`, then block a few commands with a hook" still works in Manual/acceptEdits mode, but in auto mode the bare `Bash` allow is dropped, so it buys nothing there.

---

**Sources (official):**
- [Permissions](https://code.claude.com/docs/en/permissions) — rule syntax, Bash rule limits, workspace trust
- [Permission modes](https://code.claude.com/docs/en/permission-modes) — starting mode, auto mode, protected and critical paths
- [Configure auto mode](https://code.claude.com/docs/en/auto-mode-config) — `permissions.ask` checkpoint, `autoMode.*`
- [Sandboxing](https://code.claude.com/docs/en/sandboxing)
- [Settings](https://code.claude.com/docs/en/settings) — file locations, precedence exceptions
- [CLI reference](https://code.claude.com/docs/en/cli-reference) — `--restricted`, `--permission-prompts`

**Next:** [Chapter 5: Plugins →](05-plugins.md)
