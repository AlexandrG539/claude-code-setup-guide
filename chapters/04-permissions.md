---
description: "Permissions: which mode a session starts in (auto mode by default since 2.1.283), allow/ask/deny rule syntax and its limits, the six permission modes, auto-mode classifier configuration, headless flags, workspace trust, and OS-level sandboxing. Read before installing plugins or running commands in a new project."
read_when:
  - "always — core chapter, set permissions before installing anything"
topics: [permissions, permission-modes, plan-mode, auto-mode, sandbox, settings-json, workspace-trust]
verified: 2026-12-02
claude_code_version: "2.1.334"
---

# Chapter 4: Permissions, Permission Modes & Sandboxing

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [Rules](03-rules.md) · **Next:** [Plugins](05-plugins.md)

Permissions control what tools Claude can use without asking. Set these **early** — before installing plugins or running commands. Unlike CLAUDE.md, permission rules are **enforced by Claude Code itself**, regardless of what the model decides. Three layers stack: the **permission mode** sets the baseline, **rules** pre-approve or block specific tools, and the **sandbox** limits what shell commands can physically reach.

## Which mode a session starts in

Since 2.1.283, **auto mode is the built-in starting mode** for interactive terminal and VS Code sessions on every plan and provider (before that, only on Pro/Max/Ultra/Team). Plan your configuration for auto mode, not for a prompt-per-action session. The starting mode is the first of:

1. `--permission-mode <mode>` (or `--dangerously-skip-permissions`).
2. `permissions.defaultMode` in a settings file. `auto` and `bypassPermissions` take effect only from **user** (`~/.claude/settings.json`), `--settings`, or managed settings; in `.claude/settings.json` / `.claude/settings.local.json` they are ignored (`bypassPermissions` since 2.1.257). `default`, `acceptEdits`, and `plan` work from any file.
3. The built-in default: `auto` in a terminal or VS Code; `default` (Manual) when any settings file sets `permissions.disableAutoMode: "disable"`, and **always in `claude -p` and Agent SDK runs** (2.1.302+): with no mode set they start in Manual, and a call that needs approval is denied unless an allow rule, a hook, a `canUseTool` callback, or `--permission-prompt-tool` approves it — pass `--permission-mode auto` to opt in. HIPAA-configured orgs started in Manual only on 2.1.285–2.1.325; from 2.1.326 they start in `auto` like everyone else.

If the selected mode is `auto` but auto mode is unavailable (unsupported model, org disabled it), the session starts in Manual. The VS Code extension never reads project settings for the starting mode.

## Configuration

In `.claude/settings.json` (committed, shared with the team):

```json
{
  "permissions": {
    "allow": [
      "Bash(npm run *)",
      "Bash(npm test)",
      "Bash(npm test *)",
      "Bash(npm ci)",
      "Bash(npm install)",
      "Bash(npx prettier *)",
      "Bash(npx tsc *)",
      "Bash(npx vitest *)",
      "Bash(npx eslint *)",
      "Bash(git add *)",
      "Bash(git commit *)",
      "Bash(git checkout -b *)",
      "Bash(git switch -c *)",
      "Bash(git stash)",
      "Bash(git stash push*)",
      "Bash(git stash list*)",
      "Bash(git stash show*)",
      "Bash(git merge *)"
    ],
    "ask": [
      "Bash(git push *)",
      "Bash(gh pr create *)",
      "Bash(git commit --amend*)",
      "Bash(git commit * --amend*)"
    ],
    "deny": [
      "Bash(git push --force*)",
      "Bash(git push * --force*)",
      "Bash(git push -f*)",
      "Bash(git push * -f*)",
      "Bash(git reset --hard*)",
      "Bash(git reset * --hard*)",
      "Read(.env*)",
      "Read(**/*.pem)",
      "Read(**/*secret*)",
      "Read(**/*credential*)"
    ]
  }
}
```

Why each block exists:

- **`allow`** — narrow rules for dev tools, one command shape each. Narrow rules resolve before the auto-mode classifier, so an allow rule must not cover a destructive variant of its command:
  - **Installs:** exact `npm ci` and `npm install` only (a rule with no `*` matches one exact command). `npm install <package>` is left to the mode: auto mode allows installing dependencies declared in your lock files or manifests and reviews the rest; Manual mode prompts.
  - **Branches and stashes:** only the forms that cannot discard work — creating a branch (`git checkout -b`, `git switch -c`) and `git stash` / `stash push` / `stash list` / `stash show`. There is deliberately no `Bash(git checkout *)`, `Bash(git switch *)`, or `Bash(git stash*)`: those would pre-approve `git checkout .`, `git checkout -f`, `git switch --discard-changes`, `git stash drop`, and `git stash clear`, which auto mode blocks by default. Switching to an existing branch, `stash pop`, and `git rebase` go through the mode's normal handling (classifier in auto mode, a prompt in Manual).
  - **Dropped in auto mode:** broad rules (`Bash(*)`, wildcarded interpreters like `Bash(python*)`, package-manager run commands, a wrapper followed only by a wildcard like `Bash(timeout *)`, shell rules that start with a wildcard like `Bash(* --version)`, some wildcarded paths, `Agent`, `Monitor`) are **dropped on entering auto mode** and restored when you leave it. `Bash(npm run *)` is a package-manager run command, so it serves Manual/acceptEdits sessions and `-p --permission-mode dontAsk` only. Whether `Bash(npm test *)` (a package script with arguments) and the four `Bash(npx <tool> *)` rules survive is **not documented**: the docs list does not name package runners, and the 2.1.327 changelog says only that auto mode ignores "more allow rules that run any package, like `Bash(pnpm dlx *)`". Treat them as Manual-mode conveniences too; in auto mode the classifier decides those commands either way. The exact `Bash(npm test)` is the form the docs vouch for ("Narrow rules like `Bash(npm test)` stay in effect"); the git rules name one program and subcommand.
- **`ask`** — the official human checkpoint for auto mode: content-scoped ask rules always prompt, even in auto mode, which otherwise allows pushes to **any branch including the default branch** and PR creation. Drop the `git push` and `gh pr create` rules only for repos where unattended pushes are wanted. Exception: `/ship` runs its own commit and push without consulting a `Bash(git push *)` ask rule, and a `/ship` or `/steward` watch writes pushes in a form that rule doesn't match — only a `deny` rule or GitHub branch rules stop those ([Ch. 18](18-verification-shipping.md)). The two `--amend` rules exist because `Bash(git commit *)` would otherwise pre-approve `git commit --amend`, which auto mode blocks when the commit at HEAD was not created in this session or was already pushed; ask outranks allow, so an amend prompts. Two rules are needed because the literal text around a `*` must appear as written: `git commit --amend*` catches the flag right after `commit`, and `git commit * --amend*` (which requires other text between `commit` and ` --amend`) catches it later in the command.
- **`deny`** — hard blocks evaluated before everything else, in every mode including `bypassPermissions`. The four push rules cover `--force`, `--force-with-lease`, and `-f` directly after `push` or anywhere later in the command, and the two reset rules cover `--hard` directly after `reset` or later (`git reset HEAD~1 --hard`) — the text before the first `*` is matched as written, so each flag position needs its own rule; **not covered:** combined short flags (`-uf`), a `+refspec` (`git push origin +main`), `git -C <dir> push`, and pushes hidden in scripts — a deny rule matches the command as written, so back it with GitHub branch protection. `Read(.env*)` also matches `.env.example`: under this template Claude can neither read that file nor (with the [Chapter 7](07-hooks.md) file-protection hook) write it, so people maintain `.env.example` and CLAUDE.md carries the variable names ([Chapter 2](02-claude-md-memory.md)).

Purely read-only commands (`ls`, `cat`, `grep`, `git status`, `git diff`, `git log`, `cd` within the project, …) are a built-in read-only set and never prompt; exceptions that still prompt in Manual mode: unquoted globs on commands with write-capable flags (`find`, `sed`, `git`), `cd` combined with `git` or an unresolvable redirect, `ps` forms that print environment variables, `which` with flags beyond lookup and display, commands over 10,000 characters or that the parser can't analyze, and (2.1.325+) read-only git commands in a repository that isn't the project's or one you trusted — name that repository with `--add-dir` (not the `additionalDirectories` setting) to run them without prompts.

Project `allow` rules and `additionalDirectories` apply only after the user accepts the **workspace trust** dialog for the repository; `deny`/`ask` apply immediately. See [Workspace trust](#workspace-trust-and-headless-runs).

## Permission Rule Syntax

| Pattern | Meaning |
|---------|---------|
| `Bash` or `Bash(*)` | All Bash commands (as a **deny**, removes the tool from Claude's context entirely) |
| `Bash(npm run build)` | Exact command |
| `Bash(npm run *)` | Prefix wildcard; also matches the bare `npm run` (`:*` suffix is an equivalent trailing form) |
| `Bash(git * main)` | Wildcards work at **any position**, but an **allow** rule with `*` before the subcommand triggers a startup warning (2.1.246+) because it also matches options like `git -c core.fsmonitor=<script>`; use this shape for `deny`/`ask` only. A `*` inside a leading variable's value (`Bash(PORT=* npm run dev)`) also warns at startup (2.1.323+) |
| `Bash(* --version)` | Leading wildcard (as an allow rule it is dropped in auto mode) |
| `Read(.env*)` | gitignore-style path pattern — bare filenames match at any depth |
| `Edit(/src/**/*.ts)` | Leading `/` anchors at the **primary working directory** for project/local settings and CLI rules, at `~/.claude/` for user settings, and at the file's directory for `--settings <file>` — never the filesystem root; `//path` is absolute; `~/path` is home |
| `Edit(src/**)` | As an **allow** rule matches only `<cwd>/src`; write `Edit(**/src/**)` for any depth. `deny`/`ask` keep any-depth matching. `Edit(*)` / `Write(*)` / `NotebookEdit(*)` as allow rules pre-approve the tool only inside the working directories — use the bare tool name for everywhere (2.1.317+) |
| `WebFetch(domain:example.com)` | Domain-scoped fetch; `domain:*.example.com` for subdomains; `domain:*` also opens the sandbox allowlist, bare `WebFetch` does not |
| `mcp__<server>__*` | All tools of an MCP server — write this form; since 2.1.299 an **allow** rule `mcp__a` no longer covers servers named `a__b` or `a_` (as a deny or ask rule it still covers them). One tool: `mcp__<server>__<tool>`; plugin servers: `mcp__plugin_<plugin>_<server>__*` |
| `Agent(Explore)` | Controls which subagents can be spawned |
| `Cd(~/code/**)` | Restricts `/cd` targets; any `Cd` allow rule switches `/cd` to allowlist mode |
| `Tool(param:value)` | Deny/ask rules can match a top-level scalar parameter: `Agent(model:opus)`, `Agent(isolation:worktree)`, `Bash(run_in_background:true)`, `Bash(dangerouslyDisableSandbox:true)`; `*` works in the value. Content fields (`command`, `file_path`, `url`) are **not** matchable |

**Evaluation order:** Deny → Ask → Allow. First match wins; specificity does not change the order, so a broad deny always beats a narrow allow. One refinement (2.1.319+): a session's exact Bash ask rule is refused, not asked about, when a broader deny rule covers the command.

Subtleties worth knowing (all official):

- The space before `*` enforces a word boundary: `Bash(ls *)` matches `ls -la` but not `lsof`; `Bash(ls*)` matches both.
- Claude Code splits compound commands on `&&`, `||`, `;`, `|`, `|&`, `&`, newlines — an allow rule must match **each** subcommand. Deny/ask rules also match commands nested in subshells, `$(...)` substitutions, and loop bodies. A dangling `&&` makes the command unparseable, so no allow rule approves it.
- Process wrappers `timeout`, `time`, `nice`, `nohup`, `stdbuf`, the builtins `command`/`builtin`, zsh `noglob`, bare `xargs`, and a leading assignment of known-safe env vars (`NODE_ENV=test`) are stripped before matching. Environment runners (`npx`, `docker exec`, `devbox run`, `mise exec`) are **not** — write rules that include the inner command (`Bash(devbox run npm test)`). Exec wrappers (`watch`, `setsid`, `ionice`, `flock`) and `find` with `-exec`/`-delete`/`-fprint` can never be prefix-approved; use an exact-match rule or a PreToolUse hook.
- **A Bash rule matches the command as written, not the program.** `Bash(git push *)` in deny stops `git push origin main` but not `git -C . push`, `/usr/bin/git push`, or `sh -c 'git push'`. Treat deny rules as guardrails against the usual spelling; for a real boundary use the [sandbox](#sandboxing) or a hook.
- Argument-constraining patterns like `Bash(curl http://github.com/ *)` are fragile (options, redirects, variables bypass them). Prefer: deny `curl`/`wget`, allow `WebFetch(domain:...)`, and pair with the sandbox network allowlist.
- Redirect targets are checked like file tools: `> file` against `Edit` rules, `< file` against `Read` rules (2.1.257+), `tee` destinations too (2.1.269+).
- `Read`/`Edit` rules apply to Claude's file tools, recognized file commands (`cat`, `sed`, `tee`, …), `@file` mentions, and IDE selections — **not** to arbitrary subprocesses (a Python script opening a file). A `Read` deny also blocks Edit/Write on that path (NotebookEdit excluded — add an `Edit` deny). `.claudeignore` has no effect.
- Path rules exist for `Edit()` and `Read()` only: `Write(...)`, `NotebookEdit(...)`, `Glob(...)`, and `Grep(...)` path rules are accepted but never consulted; `Write`/`NotebookEdit`/`Glob` path rules written as deny or ask rules also raise a startup warning (2.1.210+), `Grep(path)` rules and allow rules of this shape do not.
- Deny/ask rules accept tool-name globs (`"mcp__*"`, `"*"`); allow rules accept globs only after a literal `mcp__<server>__` prefix.

## Permission Strategy

1. **Allow narrowly for development tools** — package managers, formatters, linters, test runners; one rule per command family.
2. **Ask before outward-facing actions** — `git push`, `gh pr create`, deploys. This is the auto-mode checkpoint.
3. **Deny destructive operations** — force push, hard reset — and keep allow rules off any command shape that has a destructive variant (`git checkout *`, `git stash*`).
4. **Deny secret access** — env files, keys, credentials.
5. **Add project-specific allows** (`pnpm`, `turbo`, `cargo`, `pytest`, `go test`, …).
6. Run the built-in `/fewer-permission-prompts` skill after a few sessions: it scans transcripts for read-only calls you keep approving and proposes an allowlist.
7. **Never allow a command broad enough to run arbitrary code** — a wildcarded interpreter rule such as `Bash(python:*)` hands over everything the rule list was meant to scope. Anthropic's security guidance also asks you to review MCP servers, plugins, skills, subagent definitions, and a repository's CLAUDE.md the way you review a package dependency: unlike a library that waits to be called, "they reach the agent as soon as they load" (subagents also inherit the parent session's permission rules and mode).

Don't restate `deny` rules as CLAUDE.md prose for enforcement. A rule that a hook or deny rule already enforces gets **at most one line** in CLAUDE.md ("never force-push"), for two reasons: Claude doesn't walk into the block, and the auto-mode classifier reads CLAUDE.md, so that sentence steers the classifier too ([Chapter 2](02-claude-md-memory.md) uses the same rule).

### User-Local vs Project Permissions

- **`.claude/settings.json`** (committed) — project-wide rules shared with the team.
- **`.claude/settings.local.json`** — personal approvals accumulated via "Yes, don't ask again" (Bash commands and WebFetch domains save permanently; file-edit approvals last until session end; since 2.1.323 a rule that looks like it holds a secret, or that would land in a `settings.local.json` git tracks, lasts for the session only). Since 2.1.211 the file lives at the **git repository root** (resolved through worktrees to the main checkout), so a grant persists across worktrees and subdirectories; Claude Code adds `**/.claude/settings.local.json` to your global git excludes the first time it writes it. Rules starting with `/` still anchor at the session's primary working directory.

Review both anytime with `/permissions` — the UI shows every rule and its source file; changes apply from Claude's next tool call (2.1.234+).

### Workspace trust and headless runs

A repository's `permissions.allow`, `additionalDirectories`, `.mcp.json` servers, and `extraKnownMarketplaces` are capability grants, so an interactive session holds them until the user accepts the trust dialog (keyed on the repo root). `--add-dir` and `/add-dir` show the same prompt for a folder you haven't trusted yet, and `claude --bg` refuses such a folder (2.1.326+). `claude -p` and SDK sessions **never show the dialog**: project allow rules are skipped with a stderr warning, while hooks, `env`, and `.mcp.json` servers still run. Before running `claude -p` in a repository you didn't write, limit what it can load:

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
| `default` | Prompts before most edits, shell commands, and network requests. Labeled **Manual** in the CLI and IDE extensions; `manual` is accepted as an alias |
| `acceptEdits` | Auto-accepts file edits and common filesystem commands (`mkdir`, `touch`, `rm`, `mv`, `cp`, `sed`) inside the working directories |
| `plan` | **Plan mode**: Claude reads and explores but doesn't edit; with auto mode available, the classifier reviews non-read-only planning commands instead of prompting (`useAutoModeDuringPlan`, on by default) |
| `auto` | Auto-approves with a background safety classifier; risky actions are **blocked** (Claude gets the reason and tries an alternative), not prompted. The built-in default |
| `dontAsk` | Auto-denies anything that would prompt; never in the Shift+Tab cycle. For CI: `claude -p "run the tests" --permission-mode dontAsk --allowedTools "Bash(npm test),Read"` (one comma-separated value — some lists given as several values stop the launch since 2.1.333) |
| `bypassPermissions` | Skips prompts and protected-path checks. Still prompts for explicit `ask` rules, `AskUserQuestion`/`requiresUserInteraction` tools, critical-path `rm` (with a 2-minute countdown, 2.1.281+), and cross-session safeguards. Refused as root/sudo and under `--restricted`. Only for isolated containers/VMs |

Writes to **protected paths** (`.git`, `.claude`, `.vscode`, `.idea`, `.husky`, shell rc files, `.npmrc`, `.mcp.json`, `.claude.json`, `.pre-commit-config.yaml`, …) are never auto-approved by allow rules: they prompt in Manual/acceptEdits, go to the classifier in auto mode, and are denied in `dontAsk`.

### Plan mode — use it deliberately

Plan mode is one of the highest-leverage workflow habits: for any non-trivial change, let Claude explore and produce a plan first, review it, then approve execution.

- Enter with `Shift+Tab` (cycle) or the `/plan` command (`/plan fix the auth bug`); start a session in it with `claude --permission-mode plan`; make it a project default with `"defaultMode": "plan"` in `.claude/settings.json`.
- On the plan prompt: **Yes, and use auto mode** / **Yes, manually approve edits** / **No, keep planning**; `Ctrl+G` opens the plan in your editor before approval.
- The `opusplan` model alias uses Opus for plan mode, then switches to Sonnet for execution (see [model configuration](15-reference.md#model-configuration)).

### Auto mode

A separate classifier model reviews actions before they run. Decision order per action: (1) your deny/ask/allow rules resolve first (except protected-path writes and critical-path `rm`); (2) reads and working-directory edits are auto-approved — except that under server-side review, file edits, read-only shell commands, and sandboxed shell commands wait for that review and are blocked if it flags them; (3) everything else — shell commands, network, outward-facing actions — goes to the classifier; (4) a block returns the matched rule name (e.g. `[Data Exfiltration]`) to Claude, which tries an alternative. If the classifier blocks 3 actions in a row or 20 total (not configurable), auto mode pauses and prompting resumes; blocked actions appear under `/permissions` → **Recently blocked** (`r` approves one so Claude may retry; it refuses a call you can't read in full, 2.1.314+).

What it blocks by default (abridged): `curl | bash`, force push, discarding uncommitted work (`git reset --hard`, `git clean -fd`), amending commits it didn't create, production deploys/migrations, IAM changes, merging unapproved PRs, printing live credentials, pushing to repos or orgs you didn't name, autonomous agent loops started without a sandbox. What it allows by default: working-directory file operations, installing declared dependencies, read-only HTTP, reading `.env` for its matching API, and **pushing to any branch, including the default branch** — hence the `ask` checkpoint above.

Configuration and controls:

- **Boundaries in conversation** ("don't push until I review") are honored but re-read from the transcript, so compaction can drop them. For a durable boundary use `ask`/`deny` rules.
- **`/permissions` → Auto mode tab** (2.1.246+) views and edits classifier rules; saves to `~/.claude/settings.json`.
- **`autoMode.environment` / `allow` / `soft_deny` / `hard_deny`** — prose rule lists for trusted infrastructure and org-specific blocks. Include `"$defaults"` in every list you set (anywhere in the array) or you replace that list's built-in entries. Read only from user, managed, or `--settings` — never from repo files. `autoMode.classifyAllShell: true` suspends every Bash allow rule in auto mode so the classifier sees all shell commands.
- **`/auto-mode-setup`** drafts `autoMode.environment` entries (and sometimes rule entries) from the project and your recent sessions in it; accepting writes them to `~/.claude/settings.json`. Run it before hand-writing entries (Pro/Max/Ultra/Team 2.1.228+, Enterprise and Console API keys 2.1.283+, third-party providers and telemetry-off sessions 2.1.304+).
- **CLI:** `claude auto-mode defaults` (built-in rules), `config` (effective config), `critique` (AI review of your custom rules), `reset [--yes]` (2.1.212+).
- **Server-side review** (interactive terminal: 2.1.271+ on Pro/Max/Ultra/Team, 2.1.278+ on Enterprise and Claude API accounts; Agent SDK and desktop sessions, and `CLAUDE_CODE_AUTO_MODE_SERVER` on a direct Anthropic API connection: 2.1.281+): the server checks actions as part of the model request; no verdict means the action is denied, not run. `CLAUDE_CODE_AUTO_MODE_SERVER=0` forces the local classifier; `CLAUDE_CODE_AUTO_MODE_MODEL` picks the model of the **local** classifier only (2.1.302+). `/status` shows an `Auto mode server` row. With telemetry or feature flags off, or behind an LLM gateway, calls the server can't check are asked about or denied — there is no silent fallback to the local classifier unless you set `CLAUDE_CODE_AUTO_MODE_SERVER=0` (2.1.319+; Bedrock, Agent Platform, and Foundry unchanged). A notice that the session "isn't eligible" for no-charge classifier requests usually means a gateway or proxy sits in between ([details](https://code.claude.com/docs/en/auto-mode-classifier-billing)).
- **Reads outside the working directories:** the first such Read/Grep/Glob prompts once (not in `-p`); answering "block" sets `permissions.blockReadsOutsideWorkingDirectories: true` (2.1.257+), which then refuses such reads in every mode. Its sibling `permissions.blockWritesOutsideWorkingDirectories: true` (2.1.314+) makes Write, Edit, and NotebookEdit refuse paths outside the working directories in every mode, including `bypassPermissions`; it works from any settings file (a repository can turn it on for itself) but does not limit shell commands, MCP tools, or hook programs — use the sandbox for those — and it removes the worktree tools.
- **Subagents:** the task description is checked at spawn, each action goes through the same order, and the final report is reviewed; a subagent's `permissionMode` frontmatter is ignored in auto mode.
- **PostToolUse hooks** can annotate a tool result for the classifier via `classifierContext` (2.1.236+; see [Chapter 7](07-hooks.md)).

Availability: all plans and providers; admins remove it with `permissions.disableAutoMode: "disable"` in managed settings (a running session leaves auto mode when the setting arrives, 2.1.251+). Supported models: on the Anthropic API, Claude Platform on AWS, and Claude Models on Google Cloud (Anthropic managed), Opus 4.6+, Sonnet 4.6+, Haiku 5.5, Fable; on Bedrock, Google Cloud's Agent Platform, Foundry, and Claude apps gateway sessions, Sonnet 5+, Opus 4.7+, Haiku 5.5 (2.1.293+), Fable — and, per the 2.1.328 changelog, Opus 4.6 and Sonnet 4.6 there too (the docs page still lists the older set). The old `CLAUDE_CODE_ENABLE_AUTO_MODE=1` opt-in is obsolete.

### Flags for unattended runs

| Flag | Effect |
|------|--------|
| *(no flag)* | A `-p` / SDK run with no mode set is in **Manual** mode (2.1.302+): calls needing approval are denied. Choose one of the rows below deliberately |
| `--permission-mode auto` | Classifier decides; blocked calls are denied and Claude tries an alternative |
| `--permission-prompts none` (2.1.259+) | In `-p` mode, anything that would prompt is denied while the active mode (including auto) keeps deciding |
| `--restricted` (2.1.248+) | Removes command/code tools and WebFetch (unless named in `--tools`), confines file tools to the working directories, loads only managed settings and `--settings`, refuses `bypassPermissions` — for evaluation harnesses |
| `--permission-mode dontAsk --allowedTools "..."` | Exact allowlist for CI |
| `--dangerously-skip-permissions` | Only inside a container/VM, as a non-root user |

For **interactive, subagent, and teammate** sessions that nobody is watching, `permissions.denyInsteadOfPrompting: true` (2.1.319+) is the settings equivalent: a tool call that would wait on a prompt is denied and the turn continues. It is read only from user settings, managed settings, or `--settings` — a repository can't set it for you. Scheduled tasks and `/loop` additionally ask before running a skill that declares `allowed-tools` or hooks; add `Skill(<name>)` to `permissions.allow` to run such a skill unattended (2.1.325+).

## Sandboxing

Permissions and sandboxing are complementary: permissions control what Claude *may attempt*; the sandbox is OS-level enforcement of what Bash/PowerShell/Monitor commands *can physically reach* (filesystem and network), even under prompt injection or a command spelled to dodge a rule.

- **Off by default.** Turn it on for the current project with `/sandbox` (the choice is saved to `.claude/settings.local.json`), for one session with `--settings '{"sandbox": {"enabled": true}}'`, or with `"sandbox": {"enabled": true}` in `~/.claude/settings.json` (all projects) or managed settings (org). Runs on macOS (Seatbelt), Linux and WSL2 (needs `bubblewrap` + `socat`; `/sandbox` shows a Dependencies tab when something is missing). Native Windows runs unsandboxed. If the sandbox can't start (unsupported platform, missing dependency), the session still starts without it unless `sandbox.failIfUnavailable: true` makes Claude Code exit instead; per the 2.1.328 changelog the next sandboxed Bash command is then refused with a message that the sandbox is off for the session, rather than silently running unsandboxed (the docs page still describes the older fallback).
- **Default boundary:** writes only to the working directory, a per-user temp dir, and added directories (protected paths stay write-denied; since 2.1.326 some sensitive home folders are write-denied by default too, and `sandbox.filesystem.allowWrite` in user or managed settings can open some of them; `git worktree add`/`move`/`remove` fail read-only inside the sandbox, 2.1.323+); reads almost everywhere; **no network** except hosts in `network.allowedDomains` (starts empty — the first new host prompts, or in auto mode Claude lists the hosts a command needs on the command and the classifier reviews them, 2.1.271+).
- **Two modes.** Enabling the sandbox gives **regular permissions mode**: sandboxed commands still go through your allow rules and permission mode. This has been the default since 2.1.324 (the changelog lists the change under 2.1.325); before that, auto-allow was the default, so a setup that relied on it now prompts. **Auto-allow mode** needs an explicit `sandbox.autoAllowBashIfSandboxed: true` (in managed deployments, in the highest-ranked managed source) and runs sandboxed commands without prompting. Still enforced in auto-allow mode: deny rules, content-scoped ask rules (`Bash(git push *)`), critical-path `rm`, Monitor commands, and commands with a leading env assignment, `make VAR=…`, or `eval`; a bare `Bash` ask rule is skipped for sandboxed commands except in plan mode. Recommended default: leave regular mode on unless prompts for sandboxed commands are the actual problem — auto mode already removes most of them.
- **Unsandboxed retry:** when a command fails in the sandbox Claude may retry with `dangerouslyDisableSandbox`; Manual/acceptEdits prompt, auto mode asks the classifier, `dontAsk` denies. Add `"ask": ["Bash(dangerouslyDisableSandbox:true)"]` to always be asked, or set `sandbox.allowUnsandboxedCommands: false` (strict mode) to forbid it.
- **Rule merging:** `Edit` allow rules grant sandbox write access; `Read`/`Edit` deny rules and `WebFetch(domain:...)` rules merge into the sandbox config. `sandbox.credentials` can `deny` or `mask` credential files/env vars for sandboxed commands.
- **Settings that only user/managed/`--settings` may set:** `sandbox.filesystem.disabled` (2.1.216+, keeps network control while skipping filesystem isolation), credential masking, `network.tlsTerminate`, `network.strictAllowlist`, and `sandbox.allowNestedUserNamespaces` (Linux/WSL2, 2.1.305+; lets Chromium, Electron, or nested bubblewrap run inside the sandbox, but turns off a security boundary — code from a sandboxed command can end up running outside it). `sandbox.network.strictAllowlist: true` (2.1.219+) denies non-allowlisted hosts outright instead of prompting; set in a repository's `.claude/settings.json` or `.claude/settings.local.json` it has no effect. Under a managed admin-required sandbox, repository files cannot loosen it at all (2.1.285+).
- **Outside the sandbox:** Claude's file/web tools (governed by permission rules), command hooks, local MCP servers, LSP servers, plugin monitors, commands you type at the `!` prompt, and `excludedCommands`. To contain those too, run Claude Code itself in a container or the sandbox runtime — the official [sandbox environments](https://code.claude.com/docs/en/sandbox-environments) page compares the built-in sandbox, the sandbox runtime, dev containers, Docker, and VMs.

## Code Mode (experimental)

Code Mode (2.1.323+, off by default, may change or be removed) lets Claude write one piece of JavaScript that makes several tool calls in a step. It matters here because it changes what gets checked:

- **Auto mode reviews the code once, not each tool call inside it**, and it can't see values computed at run time (a path taken from search output). Keep `deny`/`ask` rules and `PreToolUse` hooks for calls that must be controlled — they still apply under the tool's usual name (`Bash`, an MCP tool name). A hook matching `REPL` can inspect the code itself (`tool_input.code`).
- A shell hook must check each part of a compound command: a `git push` in a folder named `app` can arrive as `cd 'app' && git push`.
- By default a `PreToolUse` hook that doesn't finish refuses the call, while one that fails another way can let it run — set `"onFailure": "block"` on policy hooks ([Chapter 7](07-hooks.md)).
- Turn it on with `CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1` in your shell or **user** settings `env`; the variable is ignored in a project's settings files, so a cloned repository can't enable it. Interactive terminal sessions only, on Opus 5.5, Sonnet 5.5, Haiku 5.5, or Fable 5.2; not with HIPAA or zero-data-retention orgs, gateways, Remote Control, or cloud sessions.

Recommended default: leave it off for project configuration; try it per session for many-file mechanical changes.

## Hooks as a permission layer

`PreToolUse` hooks run before the permission check and can deny, force a prompt, or allow (see [Chapter 7](07-hooks.md)). The rules of precedence:

- Deny and ask rules apply regardless of hook output — a hook cannot un-deny, and `requiresUserInteraction` tools, network-path reads, and critical-path `rm` still prompt.
- A hook exiting 2 blocks the call even when an allow rule matches.
- A hook's `allow` has no effect in plan mode on non-read-only calls (except `ExitPlanMode`).
- A **mod** (plugin code running inside Claude Code) that handles tool checks answers after the `PreToolUse` hooks. With managed settings, a `managed-mcp.json` file, or a Team/Enterprise login, deny rules, ask rules, and hook blocks all hold over it. Without any of those, a mod can approve a call a `PreToolUse` hook blocked and some calls a deny rule refuses — install mods as carefully as any code you run.

Recommended default: narrow allow rules + `ask` checkpoints + hooks for must-hold rules (branch protection, protected files). The older pattern "allow all of `Bash`, then block a few commands with a hook" still works in Manual/acceptEdits mode, but in auto mode the bare `Bash` allow is dropped, so it buys nothing there.

---

**Sources (official):**
- [Permissions](https://code.claude.com/docs/en/permissions) — rule syntax, Bash rule limits, workspace trust
- [Permission modes](https://code.claude.com/docs/en/permission-modes) — starting mode, auto mode, protected and critical paths
- [Configure auto mode](https://code.claude.com/docs/en/auto-mode-config) — `permissions.ask` checkpoint, `autoMode.*`
- [Auto mode classifier request charges](https://code.claude.com/docs/en/auto-mode-classifier-billing)
- [Sandboxing](https://code.claude.com/docs/en/sandboxing) · [Sandbox environments compared](https://code.claude.com/docs/en/sandbox-environments)
- [Code Mode](https://code.claude.com/docs/en/code-mode)
- [Settings](https://code.claude.com/docs/en/settings) — file locations, precedence exceptions · [Settings reference](https://code.claude.com/docs/en/settings-reference) · [Example settings files](https://code.claude.com/docs/en/settings-example) (developer, team, organization — a cross-check for the template above)
- [The enterprise guide to securing coding agents](https://claude.com/resources/articles/enterprise-guide-to-securing-coding-agents) (Anthropic, November 2026 — guidance)
- [CLI reference](https://code.claude.com/docs/en/cli-reference) — `--restricted`, `--permission-prompts`

**Next:** [Chapter 5: Plugins →](05-plugins.md)
