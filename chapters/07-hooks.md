---
description: "Hooks: all 34 lifecycle events, the five hook types, handler fields (if, timeout, onFailure, async), stdin/stdout contract, and a tested settings.json with auto-format, file protection, branch protection (worktree-safe), and notifications, plus how to roll out a new gate (observe, then enforce). Read when a rule must be enforced every time — hooks are deterministic; CLAUDE.md prose is advisory."
read_when:
  - "always — core chapter, must-hold rules belong in hooks, not prose"
topics: [hooks, lifecycle-events, automation, enforcement, settings-json]
verified: 2026-12-02
claude_code_version: "2.1.334"
---

# Chapter 7: Hooks — Deterministic Automation

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [MCP Servers](06-mcp.md) · **Next:** [Skills & Commands](08-skills.md)

Hooks execute at specific lifecycle events. They are NOT AI — they run deterministically every time. This is what makes them powerful: formatting will always happen, not just when Claude "remembers" to do it.

**Rule of thumb:** if it's a suggestion, use CLAUDE.md. If it's a requirement, use a hook (or a [permission rule](04-permissions.md)). The official best-practices page states both directions: "If you keep adding emphasis to a `CLAUDE.md` line and Claude still misses it, that's a sign the line belongs in a hook. The reverse holds too: if you have hooks for things that are only preferences, delete them and let Claude decide."

## Hook Types

Hooks support **five execution types**:

| Type | What It Does | Use Case |
|------|-------------|----------|
| `command` | Shell command (most common) | Formatting, linting, blocking, logging |
| `prompt` | Single-turn LLM evaluation; the model answers `{"ok": true|false, "reason": "…"}` | Judgment calls — "is this command safe?", "are all tasks done?" |
| `agent` | Multi-turn subagent with Read/Grep/Glob (experimental); same `{ok, reason}` answer, up to 50 turns | Complex verification — "do the tests actually pass?" |
| `http` | POST the event JSON to an endpoint; the response body uses the hook JSON output format | Your own validation/audit service |
| `mcp_tool` | Call a tool on a configured MCP server | Reuse existing MCP integrations as hook actions |

## Hook Events

The official event table as of December 2026 lists **34 events** (`PreSkillShellCommand` was added in 2.1.332):

| Event | When It Fires |
|-------|--------------|
| `SessionStart` | Session begins or resumes (matchers: `startup`, `resume`, `clear`, `compact`, `fork`) |
| `Setup` | `claude --init-only`, or `--init` / `--maintenance` in `-p` mode (matchers `init`, `maintenance`) — one-time preparation in CI |
| `UserPromptSubmit` | A prompt is submitted, before Claude processes it — also for `/loop` and scheduled-task turns, background-subagent reports, and cross-session messages. Since 2.1.299 it runs **before** a skill or slash command expands, so a block also stops the skill's embedded shell commands (to filter those commands one by one, use `PreSkillShellCommand`). Default timeout 30 s |
| `UserPromptExpansion` | A typed command/skill expands into a prompt (can block the expansion) |
| `PreSkillShellCommand` | Before a skill's or command's injected shell command (`` !`cmd` ``) runs while it loads — can block it (2.1.332+). **`PreToolUse` hooks do not fire for injected commands**; see [Skill shell commands](#skill-shell-commands-preskillshellcommand-21332) |
| `PreToolUse` | Before a tool executes — block, validate, rewrite input, extend permissions. A `Bash` matcher also runs on shell commands Claude starts with the Monitor tool (2.1.314+; deny/ask work there, `allow` and `updatedInput` have no effect) |
| `PermissionRequest` | When a tool call needs a permission decision — allow/deny via JSON (exit 2 is **not** honored here; an `agent` hook on this event is skipped and the permission flow proceeds unchanged) |
| `PermissionDenied` | After auto mode denies a tool call. `hookSpecificOutput.retry: true` tells the model it may retry the denied call; it is ignored when the classifier produced no verdict |
| `PostToolUse` | After a tool succeeds — format, typecheck (cannot block; exit 2 shows stderr to Claude). Since 2.1.319 it also runs, with up to 10 seconds to finish, on tool calls that finish after a new message interrupts the turn |
| `PostToolUseFailure` | After a tool fails |
| `PostToolBatch` | After a batch of parallel tool calls, before the next model call (can stop the loop) |
| `Notification` | Claude Code sends a notification (matchers: `permission_prompt`, `idle_prompt`, `auth_success`, `auth_storage_failure` (2.1.288+), `agent_needs_input`, `agent_completed`, `plugin_notification`, elicitation and quota types) |
| `MessageDisplay` | While assistant text is displayed |
| `SubagentStart` / `SubagentStop` | Subagent lifecycle (matcher = agent type) |
| `TaskCreated` / `TaskCompleted` | Shared task-list items (exit 2 blocks creation/completion) |
| `TeammateIdle` | Agent-team teammate about to go idle (exit 2 keeps it working) |
| `Stop` | Claude finishes responding — final verification. After stop hooks have continued the turn eight times in a row with no tool call in between, Claude Code overrides the next block and ends the turn; raise the cap with `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`. `/goal` is a built-in session-scoped prompt Stop hook |
| `StopFailure` | Turn ends on an API error (matcher = error type) |
| `InstructionsLoaded` | A CLAUDE.md or rules file is loaded — debug which instruction files load and why |
| `ConfigChange` | A settings file changes mid-session (can block, except `policy_settings`) |
| `CwdChanged` | Working directory changes (a shell `cd` in the main conversation) |
| `DirectoryAdded` | A working directory is added via `/add-dir` or the SDK (matchers `slash_command`, `register_repo_root`) |
| `FileChanged` | A watched file changes on disk (matcher = filenames) |
| `WorktreeCreate` / `WorktreeRemove` | Worktree lifecycle for `--worktree`, `isolation: worktree`, background sessions (replaces default git behavior) |
| `PreCompact` / `PostCompact` | Around context compaction (`PreCompact` can block) |
| `PreModelSwitch` / `PostModelSwitch` | Before a requested model switch (can block; matcher = canonical target model) / after any model change (2.1.251+) |
| `Elicitation` / `ElicitationResult` | MCP server requests user input / user responded |
| `SessionEnd` | Session terminates (matchers: `clear`, `resume`, `logout`, `prompt_input_exit`, `other` — `bypass_permissions_disabled` was removed in 2.1.234; all SessionEnd hooks share a 1.5 s budget, raised to match a longer per-hook `timeout`, up to 60 s) |

## Configuration

Hooks go in `settings.json` (project, local, or user), in a plugin, or in skill/subagent frontmatter; `/hooks` is a read-only browser showing each hook and where it came from.

```json
{
  "hooks": {
    "EventName": [
      {
        "matcher": "ToolPattern",
        "hooks": [
          { "type": "command", "command": "shell command here" }
        ]
      }
    ]
  }
}
```

**Matchers.** A matcher made only of letters, digits, `_`, `-`, spaces, `,` and `|` is an exact name or list (`Bash`, `Edit|Write`, `Edit, Write`). Anything else is an **unanchored JavaScript regex** (`mcp__memory__.*`, `^Edit$`). `"*"`, `""`, or omitting it matches all. Exception: `FileChanged` and `StopFailure` use a narrower exact-match set (letters, digits, `_`, `|`) — there only `|` separates alternatives, and a hyphen, space, or comma puts the matcher on the regex path. Use canonical tool names; `Bash|PowerShell` covers both shell tools (Windows routes shell commands through PowerShell where that tool is enabled).

**Handler fields** (all types unless noted):

| Field | Meaning |
|-------|---------|
| `if` | One permission rule (`"Bash(git *)"`, `"Edit(**/src/**)"`) that filters when the handler runs. Evaluated only on `PreToolUse`, `PostToolUse`, `PostToolUseFailure`, `PermissionRequest`, `PermissionDenied`, and `PreSkillShellCommand` — on any other event a handler with `if` set does not run at all. **Best-effort** — not a substitute for deny rules |
| `timeout` | Seconds; defaults 600 (`command`/`http`/`mcp_tool`, lowered to 30 on `UserPromptSubmit`/model-switch events and to 10 on `MessageDisplay`), 30 (`prompt`), 60 (`agent`). Not enforced on `async: true` command hooks |
| `onFailure` | `"block"` makes a hook that can't start, times out, or exits with an unexpected code **block the action** instead of letting it through (`command`/`http` 2.1.295+, `mcp_tool` 2.1.328+). Set it on policy hooks. No effect on `Stop`, `SubagentStop`, `TaskCompleted`, and `TeammateIdle` hooks, or on `async`/`asyncRewake` hooks |
| `async` / `asyncRewake` | `command` only: run in the background without blocking (`asyncRewake` wakes Claude on exit 2) |
| `args` | Exec form: `command` is the executable, `args` the argument vector, no shell — preferred when the command references `${CLAUDE_PROJECT_DIR}` |
| `shell` | `"bash"` or `"powershell"` for shell form. Shell form runs via `sh -c` on macOS/Linux — write POSIX sh, not bash (no `<<<`, no arrays) |
| `model` | `prompt` and `agent` hooks: the model that evaluates the hook; aliases such as `haiku` or `sonnet` are accepted (`agent` 2.1.300+, `prompt` 2.1.330+) |
| `once` | Remove after the first successful run — honored only in skill frontmatter |
| `statusMessage` | Custom spinner text while the hook runs |

**Input** arrives as JSON on stdin (or as the HTTP POST body): `session_id`, `transcript_path`, `cwd`, `scratchpad_dir` (2.1.257+), `permission_mode`, `hook_event_name`, `prompt_id` (once there is a user prompt), on tool and stop events `effort` (an object with `level`), inside a subagent `agent_id`/`agent_type`, plus event fields such as `tool_name`, `tool_input.file_path`, `tool_input.command`, and on `Stop` `stop_hook_active` and `last_assistant_message`.

**Output:**

- Exit 0 = success. Stdout that is a single JSON object is parsed for fields (`continue`, `decision: "block"`, `hookSpecificOutput.permissionDecision: allow|deny|ask|defer`, `updatedInput`, `additionalContext`, `terminalSequence`, …). Plain stdout goes to the debug log for most events but is **added to Claude's context** for `UserPromptSubmit`, `UserPromptExpansion`, `SessionStart`, and `PostModelSwitch`. Context strings and plain stdout are capped at 10,000 characters (overflow is written to a file).
- Exit 2 = block + feed stderr back to Claude (on blockable events: `PreToolUse`, `UserPromptSubmit`, `Stop`, `PreCompact`, `PreModelSwitch`, …; not `PostToolUse`, `Notification`, `SessionStart`, `PermissionRequest`).
- Any other exit code (including 1) is a **non-blocking error** — the action proceeds unless the handler has `onFailure: "block"`. Exception: when stdout is a JSON object that passes schema validation, Claude Code ignores such an exit code and the fields alone decide (with `onFailure: "block"` the run counts as a failure instead).
- `terminalSequence` (any event) asks Claude Code to emit a terminal escape sequence for you — a desktop notification, window title, or bell; restricted to OSC `0`/`1`/`2`/`9`/`99`/`777` and BEL. Use it instead of writing to `/dev/tty`, which is unavailable to hooks.
- `${CLAUDE_PROJECT_DIR}` is the project root where the session started and is exported to the hook. **Inside a worktree it stays at the original root**; read the `cwd` stdin field for the directory Claude is actually working in.
- `SessionStart`, `Setup`, `CwdChanged`, and `FileChanged` hooks can append `export VAR=…` lines to the file named by `$CLAUDE_ENV_FILE` to set variables for later Bash commands.

Hooks declared in a skill's frontmatter register when the skill is invoked and stay until you exit or leave the conversation with `/clear` or `/resume` (`once: true` removes one after its first success; since 2.1.304 the skills of one source can register at most 1,024 hooks and 16,384 matcher characters per session); hooks in a subagent's frontmatter run only while that subagent runs (`Stop` becomes `SubagentStop`). `"disableAllHooks": true` turns everything off; `allowedHttpHookUrls` allowlists `http` endpoints; `allowManagedHooksOnly` (managed settings) blocks user, project, local, and plugin hooks — managed hooks, Agent SDK hooks, and hooks from plugins force-enabled in managed `enabledPlugins` keep running.

## Recommended Hook Configuration

**Prerequisite: `jq`.** Every hook below parses its stdin with `jq`. Run `command -v jq` before installing them: the two policy hooks fail closed, so with `"onFailure": "block"` a machine without `jq` has **every** Bash, Edit, and Write call blocked until `jq` is installed or the hooks are removed.

Tested 2026-12-02 under `sh` (dash) with sample stdin in scratch repositories; the commands below are byte-identical to the tested scripts. File protection: 73 paths (project-relative, absolute, in a worktree, outside the project, and in projects checked out under a `build/`, `dist/`, `.next/` or `node_modules/` parent directory); `jq` missing and non-JSON stdin → exit 1. Branch protection: 367 commit, merge-family and push cases on `main`, `master`, `dev`, a fresh repo before its first commit, a worktree on `main`, a feature branch, a worktree on a feature branch, a detached HEAD, and outside a repository — every case behaved as described in the table and its Known gaps; `jq` missing and non-JSON stdin → exit 1. Stop scanner: repository root and a subdirectory as `cwd`, a file name with a space, clean tree, non-git directory, JSON output parsed, `jq` missing → silent exit 0. Prettier hook with a stubbed `npx` (called, skipped, and failing). The Notification hook was not executed.

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "jq -r '.tool_input.file_path' | { read fp; if echo \"$fp\" | grep -qE '\\.(ts|tsx|js|jsx|mjs|css|json|md)$'; then npx --no-install prettier --write \"$fp\" 2>/dev/null; fi; } || true"
          }
        ]
      }
    ],
    "PreToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "in=$(cat); fp=$(printf '%s' \"$in\" | jq -r '.tool_input.file_path // empty') || exit 1; d=$(printf '%s' \"$in\" | jq -r '.cwd // empty') || exit 1; rel=$fp; for r in \"$CLAUDE_PROJECT_DIR\" \"$d\"; do [ -n \"$r\" ] || continue; case \"$fp\" in \"$r\"/*) rel=${fp#\"$r\"/}; break;; esac; done; case \"/$rel\" in */.env|*/.env.*|*/package-lock.json|*/pnpm-lock.yaml|*/yarn.lock|*/.git/*|*/node_modules/*|*/dist/*|*/.next/*|*/build/*) echo \"BLOCKED: Writing to $fp is not allowed.\" >&2; exit 2;; esac",
            "onFailure": "block"
          }
        ]
      },
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "in=$(cat); cmd=$(printf '%s' \"$in\" | jq -r '.tool_input.command // empty') || exit 1; d=$(printf '%s' \"$in\" | jq -r '.cwd // empty') || exit 1; case \"$cmd\" in *git*) ;; *) exit 0;; esac; c=$(printf '%s' \"$cmd\" | tr -d \"\\\"'\"); branch=$(git -C \"${d:-.}\" symbolic-ref --short HEAD 2>/dev/null); onprot=false; case \"$branch\" in main|master|dev) onprot=true;; esac; G='(^|[;&|(){])[[:space:]]*((then|do|else|elif|if|while|until|!|time|nohup|command|exec|sudo|nice|env|timeout|-[^[:space:]]+|[0-9][^[:space:]]*|[A-Za-z_][A-Za-z0-9_]*=[^[:space:]]*)[[:space:]]+)*\\\\?([^[:space:];&|(){}]*/)?git([[:space:]]+-[^[:space:]]+([[:space:]]+[^-[:space:]][^[:space:]]*)?)*[[:space:]]+'; E='([[:space:];&|)}<>]|$)'; if $onprot && printf '%s\\n' \"$c\" | grep -qE \"${G}commit$E\"; then echo \"BLOCKED: Never commit directly on $branch. Create a feature branch first.\" >&2; exit 2; fi; if $onprot && printf '%s\\n' \"$c\" | tr ';&|' '\\n\\n\\n' | grep -E \"${G}(merge|cherry-pick|revert|am)$E\" | grep -qvE '[[:space:]]--(ff-only|abort|quit|skip)([[:space:]]|$)'; then echo \"BLOCKED: Never merge, cherry-pick, revert or apply patches directly on $branch. Create a feature branch first.\" >&2; exit 2; fi; segs=$(printf '%s\\n' \"$c\" | grep -oE \"${G}push([[:space:]<>][^;&|]*)?\" | sed -E 's/^.*[[:space:]]push/ /; s/[0-9]*[<>]+[[:space:]]*[^[:space:]]*/ /g; s/[[:space:]]*[)}][[:space:]]*$/ /'); [ -n \"$segs\" ] || exit 0; if printf '%s\\n' \"$segs\" | grep -qE '([[:space:]:+]|refs/heads/)(main|master|dev)([[:space:]]|$)|[[:space:]]--(all|mirror)([[:space:]]|$)'; then echo \"BLOCKED: Never push directly to main/master/dev. Merge via PR only.\" >&2; exit 2; fi; $onprot || exit 0; live=$(printf '%s\\n' \"$segs\" | grep -vE '[[:space:]]--?(help|h)([[:space:]]|$)'); [ -n \"$live\" ] || exit 0; if printf '%s\\n' \"$live\" | sed -E 's/[[:space:]]-[^[:space:]]+//g' | grep -qE '(^|[[:space:]])[+]?(HEAD|@)([[:space:]]|$)' || printf '%s\\n' \"$live\" | grep -vE '[[:space:]]--tags([[:space:]]|$)' | sed -E 's/[[:space:]]-[^[:space:]]+//g' | grep -qE '^[[:space:]]*[^[:space:]]*[[:space:]]*$'; then echo \"BLOCKED: This push would publish $branch. Create a feature branch first.\" >&2; exit 2; fi",
            "onFailure": "block"
          }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "d=$(jq -r '.cwd // empty' 2>/dev/null); cd \"${d:-.}\" 2>/dev/null || exit 0; files=$(git diff --name-only -z --relative 2>/dev/null | xargs -0 grep -lE 'console\\.(log|debug)' 2>/dev/null | head -10); [ -z \"$files\" ] || jq -nc --arg m \"Debug statements left in modified files: $files\" '{systemMessage: $m}' 2>/dev/null || true"
          }
        ]
      }
    ],
    "Notification": [
      {
        "matcher": "permission_prompt|idle_prompt",
        "hooks": [
          {
            "type": "command",
            "command": "notify-send 'Claude Code' 'Awaiting your input' 2>/dev/null || osascript -e 'display notification \"Awaiting your input\" with title \"Claude Code\"' 2>/dev/null || true"
          }
        ]
      }
    ]
  }
}
```

**What each hook does:**

| Hook | Trigger | Action |
|------|---------|--------|
| PostToolUse (prettier) | After any file edit | Auto-format (ts, tsx, js, jsx, mjs, css, json, md) — **include only if prettier is installed in the project** (`node_modules/.bin/prettier` exists); otherwise omit it or swap in your formatter. `npx --no-install` runs only an already-installed prettier and never downloads one, so on a fresh clone the hook does nothing until dependencies are installed (npm 7+ accepts the flag as a deprecated alias of `--no`) |
| PreToolUse (file protection) | Before any write | Block writes to `.env` and `.env.*` files, the three lockfiles, and anything under `.git/`, `node_modules/`, `dist/`, `.next/` or `build/` at any depth. Matching is by path component on the **project-relative** path (the `$CLAUDE_PROJECT_DIR` prefix, else the stdin `cwd`, is stripped first), so a checkout under `/home/u/build/proj` is not blocked wholesale and `rebuild/`, `src/config.environment.ts` and `.envrc` pass; a path outside the project is matched in full. `.env.example` **is** blocked, consistent with the `Read(.env*)` deny rule in [Chapter 4](04-permissions.md) — edit it by hand |
| PreToolUse (branch protection) | Before git commands | On a protected branch (`main`, `master`, `dev`), block `git commit` and the other commands that add commits in place — `merge`, `cherry-pick`, `revert`, `am` (their `--abort`/`--quit`/`--skip` forms and `git merge --ff-only` pass) — and block any push that would publish a protected branch. The branch is read from the stdin `cwd`, so the hook is correct inside `claude -w` worktrees (`$CLAUDE_PROJECT_DIR` stays at the original root there); `git symbolic-ref` also works before a new repository's first commit. Commands are matched anywhere in a compound command (`git add . && git commit`, `FOO=1 git commit`, `git -C . commit`), after `then`/`do`/`else`/`if`/`while`/`!` and a `case` pattern, inside `( … )` and `{ … }`, behind the wrappers `env`, `time`, `timeout`, `nice`, `nohup`, `command`, `exec` and `sudo` (with flag, numeric and `VAR=value` arguments), and when `git` is written with a path or a leading backslash (`/usr/bin/git`, `\git`). A push is blocked when its own segment names `main`, `master`, or `dev` as a whole ref (`origin main`, `HEAD:main`, `+main`, `refs/heads/main`) or uses `--all`/`--mirror`, and — when the current branch is protected — when it names no branch or names `HEAD` (bare `git push`, `git push > /dev/null`, `git push origin HEAD`, `git push origin +HEAD`, `git push origin HEAD --tags`). These pass: `fix-main`, `feature/dev`, `git push origin feature/x && git checkout main`, tag-only pushes (`git push --tags`, `git push origin --tags`) and `git push -h`. **Known gaps** — a pattern hook stops the usual spellings and honest mistakes, not a determined bypass; the enforcement boundary for protected branches is the hosting platform's branch rules. Not covered on a protected branch: `git pull` and `git rebase` (both are also the normal way to update the branch, so they are left alone — `git pull origin feature/x` does merge into it); a quoted `VAR=` or `-c key=` value that contains a space (`GIT_AUTHOR_NAME="A B" git commit`); a ref produced by command substitution or a variable (`git push origin $(git branch --show-current)`); a push option with a separate value followed by only a remote (`git push -o ci.skip origin` is not recognised as a bare push); a wrapper whose option takes a separate word value (`sudo -u bob git commit`, `timeout -s KILL 60 git commit`); commands hidden in `sh -c`, `eval`, `xargs`, an alias, or a script. The branch is always read from the session `cwd`, so `cd <other-repo> && git commit` or `git -C <other-repo> commit` is judged by the wrong repository. Three false positives fail closed: quotes are stripped before matching, so a commit message that itself contains `; git push origin main` (or `) git push origin main`) is read as a push, and a trailing `# main` comment on a push line is read as a ref |
| Stop (console.log scanner) | When Claude finishes | List **modified tracked files that contain** `console.log`/`console.debug` (unstaged changes under the session `cwd`, via `git diff --relative`; the whole file is searched, so a statement that was already there is reported too) and print a `systemMessage` — a warning shown to you, not to Claude, and never blocking (stderr from a hook that exits 0 is not shown to anyone, so the hook prints JSON instead). Staged and untracked files are skipped; to make Claude remove the statements, write the list to stderr and `exit 2` instead, minding the eight-block cap |
| Notification | Permission prompt waiting ~6 s or idle ~60 s | Desktop notification — `notify-send` needs a notification daemon (not SSH/containers); `osascript` needs macOS notification permission for the calling terminal (untested here); both fail silently when they can't notify. Terminal-native alternative: print JSON with a `terminalSequence` field (see Output) |

Why branch protection still matters: in auto mode the classifier **allows pushes to any branch of the current repository, including the default branch, by default**. Pair this hook with `permissions.ask` rules for `Bash(git push *)` / `Bash(gh pr create *)` if you want a human checkpoint in ordinary sessions ([Chapter 4](04-permissions.md)).

**Trade-off with `/ship` and `/steward`:** a pull-request watch does not start "where a project's hook could approve commands" — the docs' example is a `PreToolUse` or `PermissionRequest` hook on shell commands in the checkout's `.claude/settings.json`, which is exactly where the branch-protection hook above lives. Claude says why the watch didn't start and still reviews the PR. Separately, `/ship`'s own commit and push are run by Claude Code itself: tool hooks such as `PreToolUse` and auto mode's check don't run for them, and an `ask` rule on `Bash(git push *)` is not consulted (during a watch it doesn't match either, because Claude writes pushes as `git -c core.hooksPath=/dev/null push`; only an `ask` rule on `Bash(git *)` matches that form, and a `deny` rule on `Bash(git push *)` makes `/ship` leave those steps to you and stops any watch). So for `/ship` and watches, protected branches must be enforced by GitHub branch rules, and checks that must hold belong in CI — the watch's commits also skip the repository's git hooks. Keep this hook for ordinary sessions either way; if the team wants watches, drop it from the project's `.claude/settings.json` — see [Ch. 18](18-verification-shipping.md).

**Blocking-hook shell pattern (important):** read stdin once (`in=$(cat)`) or with command substitution (`fp=$(jq -r …)`) and call `exit 2` at the top level, as above. Do **not** pipe stdin into a group — `jq … | { read fp; …; exit 2; } || true` exits only the pipeline's subshell, and the trailing `|| true` rewrites the status to 0, so the hook prints `BLOCKED` but never blocks. For policy hooks add `"onFailure": "block"` (2.1.295+) **and make the script itself fail**: `onFailure` triggers only when the hook can't start, times out, prints invalid output, or exits with a code other than 0 or 2 — a script that swallows a `jq` error and exits 0 still lets the call through. The samples above end each `jq` substitution with `|| exit 1`, so a missing `jq` or non-JSON stdin blocks the call.

### Skill shell commands (`PreSkillShellCommand`, 2.1.332+)

A skill or command can inject shell output while it loads (`` !`cmd` `` or a ` ```! ` block, [Ch. 8](08-skills.md)). `PreToolUse` hooks never see those commands. To apply the same policy script to them, register it on both events — in auto mode a command that needs approval is skipped during loading and may run later as a normal tool call, which fires `PreToolUse` instead:

```json
{
  "hooks": {
    "PreSkillShellCommand": [
      {
        "matcher": "Bash|PowerShell",
        "hooks": [
          { "type": "command", "command": "${CLAUDE_PROJECT_DIR}/.claude/hooks/policy.sh", "args": [], "onFailure": "block" }
        ]
      }
    ]
  }
}
```

- **Add this only when every teammate runs 2.1.332 or later.** On an older CLI a settings file naming the event opens each interactive session with a warning dialog (`Unknown hook event "PreSkillShellCommand" was ignored`) and injected commands run unchecked (organizations can refuse older versions with the `requiredMinimumVersion` setting). That is why it is not part of the block above.
- Use a `command`, `http`, or `mcp_tool` hook that is not `async`. A `prompt` or `agent` hook on this event can't run and blocks every command it matches.
- Define it in a settings file or a plugin: a skill's own frontmatter hooks do not cover its injected commands on first load.
- The hook receives commands that already passed the permission check, and it also runs in `bypassPermissions` mode.

### Rolling out a new gate

- **Observe before enforce.** Anthropic's Claude Code team runs its own commit gate with off, observe, and enforce modes: "Observe mode will log what would have been blocked", and in enforce mode "If commits have been blocked twice in the session, the next one will be allowed through so Claude doesn't get stuck". For a new blocking hook, ship it first logging to a file and exiting 0, read a few days of logs, then switch to `exit 2`.
- **Cheap checks before the PR.** "Claude runs the tests, build, and linter before opening a pull request. You can enforce this with a hook that runs the tests when Claude finishes, or a /goal of a passing test suite." A `Stop` hook such as `pnpm tsc --noEmit 1>&2 || exit 2` does this for a typecheck; keep it fast, and remember the eight-block cap above.
- **Keep the check out of reach of the change it judges** — a hook defined in the repository can be edited by the same change. Review rules and merge gates that read from the base branch are covered in [Ch. 18](18-verification-shipping.md).

## Advanced Hook Types

### LLM-Based Review (type: "prompt")

The model receives your prompt plus the hook input (`$ARGUMENTS`) and must answer `{"ok": true}` or `{"ok": false, "reason": "…"}`. Write the prompt as a rule or a condition, not as output instructions. On `PreToolUse`, `ok: false` denies the call and **ends the turn** unless `continueOnBlock: true` feeds the reason back to Claude instead:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "prompt",
            "prompt": "Block any Bash command that is destructive or irreversible (deletes data, force-pushes, drops tables, rewrites history). Command: $ARGUMENTS",
            "continueOnBlock": true
          }
        ]
      }
    ]
  }
}
```

On `Stop`, `ok: false` keeps Claude working with the reason as its next instruction — unless the model also returns `impossible: true`, which lets the turn end (`/goal <condition>` sets up exactly this without config). At most 12 prompt/agent hooks of one event run at a time (2.1.302+), and at most 24 at a time across the session, subagents included, plus up to 12 that have waited past their event's timeout (2.1.312+); a `timeout` under 1 second counts as 1 second.

### Agent-Based Verification (type: "agent")

Same answer schema, but the verifier can read files and run searches (up to 50 turns, 60 s default timeout — raise `timeout` for real test runs). On `ok: false` the reason is fed back and the turn continues:

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "agent",
            "prompt": "Verify the current git diff introduces no hardcoded secrets, SQL built by string concatenation, or unescaped HTML output. Context: $ARGUMENTS",
            "timeout": 180
          }
        ]
      }
    ]
  }
}
```

### Webhooks (type: "http") and chat notifications

An `http` hook POSTs the event JSON (same shape as stdin) to your endpoint and reads the response body as hook JSON output — right for a validation or audit service you control. Header values can interpolate env vars only if listed in `allowedEnvVars`; `allowedHttpHookUrls` in settings restricts which URLs may receive hooks:

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          { "type": "http", "url": "https://hooks.example.internal/claude/stop", "timeout": 10, "headers": { "Authorization": "Bearer $HOOK_TOKEN" }, "allowedEnvVars": ["HOOK_TOKEN"] }
        ]
      }
    ]
  }
}
```

Chat webhooks (Slack, Discord, …) expect their own payload shape, not the hook JSON — post from a `command` hook instead (untested against Slack; adapt the body to your service):

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          { "type": "command", "command": "curl -s -X POST -H 'Content-type: application/json' -d '{\"text\":\"Claude Code finished a task\"}' \"$SLACK_WEBHOOK_URL\" >/dev/null 2>&1 || true", "async": true }
        ]
      }
    ]
  }
}
```

## Hooks and Permissions

- Deny/ask permission rules are evaluated regardless of hook output — a hook cannot un-deny, and a hook `allow` cannot skip MCP `requiresUserInteraction` or plan-mode prompts.
- A hook exiting 2 blocks the call even when an allow rule matches; since 2.1.288, when evaluating a `PreToolUse` or `PermissionRequest` hook's matcher fails, or the tool input can't be serialized to JSON, the call is blocked rather than the hook being skipped.
- **Code Mode** (experimental opt-in, 2.1.323+; [Ch. 4](04-permissions.md)): tool calls made from Claude's JavaScript still reach `PreToolUse` hooks under the tool's usual name, but a compound form such as `cd 'app' && git push` can arrive, so check each part of a command. Since 2.1.329 a `PreToolUse` hook that errors no longer refuses a script's tool call unless it sets `onFailure: "block"`; a hook that times out after Claude has run code blocks by default. Since 2.1.328 `UserPromptSubmit` hooks no longer run on a script's output — to check or redact it, use a `PostToolUse` hook matching `REPL` that returns `updatedToolOutput`.
- The `if` filter is best-effort (subshells, `$()`, variables) — enforce hard allow/deny with permission rules, use hooks for the logic rules can't express.
- Auto mode (the default starting mode since 2.1.283) suspends broad allow rules such as `Bash(*)` — see [Chapter 4](04-permissions.md). Hooks keep working in every mode, which is why must-hold rules belong here.

## Hook Design Best Practices

1. **End non-policy shell hooks with `|| true`** (formatters, scanners, notifications — all three above do) so a tool failure never blocks work or errors on every turn. Policy hooks do the opposite: `exit 2` to block, and `|| exit 1` on each `jq` call plus `onFailure: "block"` to fail closed.
2. **Use `jq` for JSON parsing** of stdin; read stdin once if you need several fields.
3. **Keep `command` hooks fast** — they run synchronously unless `async: true`; `UserPromptSubmit` hooks stall every prompt.
4. **Use `prompt`/`agent` hooks sparingly** — they consume tokens and add latency; prefer `/goal` for a one-off completion condition.
5. **Delete hooks that only encode a preference.** A hook is for a rule that must hold every time; a style preference Claude can judge belongs in CLAUDE.md or nowhere.
6. **Test hooks before enabling them**, with the same shell Claude Code uses:
   ```bash
   jq -r '.hooks.PreToolUse[1].hooks[0].command' .claude/settings.json > /tmp/hook.sh   # extract (quoting survives)
   echo '{"tool_input":{"command":"git push origin main"},"cwd":"'"$PWD"'"}' | sh /tmp/hook.sh; echo "exit=$?"   # expect 2
   ```
7. **Debug:** `claude --debug` writes per-hook execution details (matched hooks, duration, exit code) to `~/.claude/debug/<session-id>.txt`; `/hooks` shows which settings file a hook came from.
8. **Enterprise:** `allowManagedHooksOnly` in managed settings blocks user, project, local, and plugin hooks (not Agent SDK hooks or hooks from plugins that managed settings force-enable); `disableAllHooks` at lower levels cannot disable managed hooks.

---

**Sources (official):**
- [Hooks guide](https://code.claude.com/docs/en/hooks-guide)
- [Hooks reference (all events, payloads, exit codes, prompt/agent/http hooks)](https://code.claude.com/docs/en/hooks)
- [Permission modes — what auto mode allows by default](https://code.claude.com/docs/en/permission-modes)
- [Best practices — deterministic vs. non-deterministic instructions, Stop-hook checks](https://code.claude.com/docs/en/best-practices) · [Code Mode — hooks](https://code.claude.com/docs/en/code-mode)
- [`/ship` and `/steward` — rules and hooks during a watch](https://code.claude.com/docs/en/ship-command) · [troubleshooting: a tool, rule, or hook blocks a watch](https://code.claude.com/docs/en/ship-command-troubleshooting)
- [Changelog](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md) (2.1.312 session cap, 2.1.319 PostToolUse after interrupt, 2.1.328–2.1.330 Code Mode hook changes and prompt-hook `model` aliases)
- Guidance (not behavior): [How the Claude Code team thinks about verification](https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/) (November 2026)

**Next:** [Chapter 8: Skills & Commands →](08-skills.md)
