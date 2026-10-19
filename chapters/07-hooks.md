---
description: "Hooks: all 33 lifecycle events, the five hook types, handler fields (if, timeout, onFailure, async), stdin/stdout contract, and a tested settings.json with auto-format, file protection, branch protection (worktree-safe), and notifications. Read when a rule must be enforced every time — hooks are deterministic; CLAUDE.md prose is advisory."
read_when:
  - "always — core chapter, must-hold rules belong in hooks, not prose"
topics: [hooks, lifecycle-events, automation, enforcement, settings-json]
verified: 2026-10-19
claude_code_version: "2.1.303"
---

# Chapter 7: Hooks — Deterministic Automation

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [MCP Servers](06-mcp.md) · **Next:** [Skills & Commands](08-skills.md)

Hooks execute at specific lifecycle events. They are NOT AI — they run deterministically every time. This is what makes them powerful: formatting will always happen, not just when Claude "remembers" to do it.

**Rule of thumb:** if it's a suggestion, use CLAUDE.md. If it's a requirement, use a hook (or a [permission rule](04-permissions.md)).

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

The official event table as of October 2026 lists **33 events** (the guide's July 2026 revision said 30):

| Event | When It Fires |
|-------|--------------|
| `SessionStart` | Session begins or resumes (matchers: `startup`, `resume`, `clear`, `compact`, `fork`) |
| `Setup` | `claude --init-only`, or `--init` / `--maintenance` in `-p` mode (matchers `init`, `maintenance`) — one-time preparation in CI |
| `UserPromptSubmit` | A prompt is submitted, before Claude processes it — also for `/loop` and scheduled-task turns, background-subagent reports, and cross-session messages. Since 2.1.299 it runs **before** a skill or slash command expands, so a block also stops the skill's embedded shell commands. Default timeout 30 s |
| `UserPromptExpansion` | A typed command/skill expands into a prompt (can block the expansion) |
| `PreToolUse` | Before a tool executes — block, validate, rewrite input, extend permissions |
| `PermissionRequest` | When a tool call needs a permission decision — allow/deny via JSON (exit 2 is **not** honored here; `agent` hooks are rejected on this event since 2.1.280) |
| `PermissionDenied` | After auto mode denies a tool call (`hookSpecificOutput.retry: true` lets Claude retry) |
| `PostToolUse` | After a tool succeeds — format, typecheck (cannot block; exit 2 shows stderr to Claude) |
| `PostToolUseFailure` | After a tool fails |
| `PostToolBatch` | After a batch of parallel tool calls, before the next model call (can stop the loop) |
| `Notification` | Claude Code sends a notification (matchers: `permission_prompt`, `idle_prompt`, `auth_success`, `agent_needs_input`, `agent_completed`, elicitation and quota types) |
| `MessageDisplay` | While assistant text is displayed |
| `SubagentStart` / `SubagentStop` | Subagent lifecycle (matcher = agent type) |
| `TaskCreated` / `TaskCompleted` | Shared task-list items (exit 2 blocks creation/completion) |
| `TeammateIdle` | Agent-team teammate about to go idle (exit 2 keeps it working) |
| `Stop` | Claude finishes responding — final verification (8-continuation cap; `/goal` is a built-in session-scoped prompt Stop hook) |
| `StopFailure` | Turn ends on an API error (matcher = error type) |
| `InstructionsLoaded` | A CLAUDE.md or rules file is loaded — debug which instruction files load and why |
| `ConfigChange` | A settings file changes mid-session (can block, except `policy_settings`) |
| `CwdChanged` | Working directory changes (`cd`, `/cd`) |
| `DirectoryAdded` | A working directory is added via `/add-dir` or the SDK (matchers `slash_command`, `register_repo_root`) |
| `FileChanged` | A watched file changes on disk (matcher = filenames) |
| `WorktreeCreate` / `WorktreeRemove` | Worktree lifecycle for `--worktree`, `isolation: worktree`, background sessions (replaces default git behavior) |
| `PreCompact` / `PostCompact` | Around context compaction (`PreCompact` can block) |
| `PreModelSwitch` / `PostModelSwitch` | Before a requested model switch (can block; matcher = canonical target model) / after any model change (2.1.251+) |
| `Elicitation` / `ElicitationResult` | MCP server requests user input / user responded |
| `SessionEnd` | Session terminates (matchers: `clear`, `resume`, `logout`, `prompt_input_exit`, `other` — `bypass_permissions_disabled` was removed in 2.1.234; all SessionEnd hooks share a 1.5 s budget) |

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

**Matchers.** A matcher made only of letters, digits, `_`, `-`, spaces, `,` and `|` is an exact name or list (`Bash`, `Edit|Write`, `Edit, Write`). Anything else is an **unanchored JavaScript regex** (`mcp__memory__.*`, `^Edit$`). `"*"`, `""`, or omitting it matches all. Use canonical tool names; `Bash|PowerShell` covers both shell tools (Windows routes shell commands through PowerShell where that tool is enabled).

**Handler fields** (all types unless noted):

| Field | Meaning |
|-------|---------|
| `if` | One permission rule (`"Bash(git *)"`, `"Edit(**/src/**)"`) that filters when the handler runs; tool events only; **best-effort** — not a substitute for deny rules |
| `timeout` | Seconds; defaults 600 (`command`/`http`/`mcp_tool`, lowered to 30 on `UserPromptSubmit`/model-switch events), 30 (`prompt`), 60 (`agent`) |
| `onFailure` | `"block"` makes a hook that can't start, times out, or exits with an unexpected code **block the action** instead of letting it through (`command`/`http`, 2.1.295+). Set it on policy hooks |
| `async` / `asyncRewake` | `command` only: run in the background without blocking (`asyncRewake` wakes Claude on exit 2) |
| `args` | Exec form: `command` is the executable, `args` the argument vector, no shell — preferred when the command references `${CLAUDE_PROJECT_DIR}` |
| `shell` | `"bash"` or `"powershell"` for shell form. Shell form runs via `sh -c` on macOS/Linux — write POSIX sh, not bash (no `<<<`, no arrays) |
| `once` | Remove after the first successful run — honored only in skill frontmatter |
| `statusMessage` | Custom spinner text while the hook runs |

**Input** arrives as JSON on stdin (or as the HTTP POST body): `session_id`, `transcript_path`, `cwd`, `scratchpad_dir` (2.1.257+), `permission_mode`, `hook_event_name`, plus event fields such as `tool_name`, `tool_input.file_path`, `tool_input.command`, and on `Stop` `stop_hook_active` and `last_assistant_message`.

**Output:**

- Exit 0 = success. Stdout that is a single JSON object is parsed for fields (`continue`, `decision: "block"`, `hookSpecificOutput.permissionDecision: allow|deny|ask|defer`, `updatedInput`, `additionalContext`, …). Plain stdout goes to the debug log for most events but is **added to Claude's context** for `UserPromptSubmit`, `UserPromptExpansion`, `SessionStart`, and `PostModelSwitch`. Context strings and plain stdout are capped at 10,000 characters (overflow is written to a file).
- Exit 2 = block + feed stderr back to Claude (on blockable events: `PreToolUse`, `UserPromptSubmit`, `Stop`, `PreCompact`, `PreModelSwitch`, …; not `PostToolUse`, `Notification`, `SessionStart`, `PermissionRequest`).
- Any other exit code (including 1) is a **non-blocking error** — the action proceeds unless the handler has `onFailure: "block"`.
- `${CLAUDE_PROJECT_DIR}` is the project root where the session started and is exported to the hook. **Inside a worktree it stays at the original root**; read the `cwd` stdin field for the directory Claude is actually working in.
- `SessionStart`, `Setup`, `CwdChanged`, and `FileChanged` hooks can append `export VAR=…` lines to the file named by `$CLAUDE_ENV_FILE` to set variables for later Bash commands.

Hooks declared in a skill's frontmatter register when the skill is invoked and persist for the session (`once: true` to remove after the first success); hooks in a subagent's frontmatter run only while that subagent runs (`Stop` becomes `SubagentStop`). `"disableAllHooks": true` turns everything off; `allowedHttpHookUrls` allowlists `http` endpoints; `allowManagedHooksOnly` (managed settings) blocks all non-managed hooks.

## Recommended Hook Configuration

Tested 2026-10-19 under `/bin/sh` (dash) with sample stdin, including the branch-protection hook inside a git worktree.

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "jq -r '.tool_input.file_path' | { read fp; if echo \"$fp\" | grep -qE '\\.(ts|tsx|js|jsx|mjs|css|json|md)$'; then npx prettier --write \"$fp\" 2>/dev/null; fi; } || true"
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
            "command": "fp=$(jq -r '.tool_input.file_path // empty'); blocked=false; for pattern in .env package-lock.json pnpm-lock.yaml yarn.lock .git/ node_modules/ dist/ .next/ build/; do case \"$fp\" in *\"$pattern\"*) blocked=true;; esac; done; if $blocked; then echo \"BLOCKED: Writing to $fp is not allowed.\" >&2; exit 2; fi",
            "onFailure": "block"
          }
        ]
      },
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "in=$(cat); cmd=$(printf '%s' \"$in\" | jq -r '.tool_input.command // empty'); d=$(printf '%s' \"$in\" | jq -r '.cwd // empty'); branch=$(git -C \"${d:-.}\" symbolic-ref --short HEAD 2>/dev/null); if echo \"$cmd\" | grep -qE '^git commit' && echo \"$branch\" | grep -qE '^(main|master|dev)$'; then echo \"BLOCKED: Never commit directly on $branch. Create a feature branch first.\" >&2; exit 2; fi; if echo \"$cmd\" | grep -qE 'git push.*(origin )?(main|master|dev)( |$)'; then echo \"BLOCKED: Never push directly to main/master/dev. Merge via PR only.\" >&2; exit 2; fi",
            "onFailure": "block"
          }
        ]
      }
    ],
    "Stop": [
      {
        "matcher": "",
        "hooks": [
          {
            "type": "command",
            "command": "cd \"$CLAUDE_PROJECT_DIR\" && git diff --name-only 2>/dev/null | xargs grep -l 'console\\.log\\|console\\.debug' 2>/dev/null | head -10 | { files=$(cat); if [ -n \"$files\" ]; then echo \"WARNING: Debug statements found in modified files:\" >&2; echo \"$files\" >&2; fi; } || true"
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
| PostToolUse (prettier) | After any file edit | Auto-format (ts, tsx, js, jsx, mjs, css, json, md) — **include only if prettier is a devDependency**; otherwise omit it or swap in your formatter (`npx prettier` would download it on every edit) |
| PreToolUse (file protection) | Before any write | Block writes to .env, lockfiles, .git, node_modules, build dirs (substring match — it also catches `.envrc` or a `rebuild/` directory; tighten the patterns if that bites) |
| PreToolUse (branch protection) | Before git commit/push | Block commits on protected branches and direct pushes — reads the branch from the stdin `cwd`, so it is correct inside `claude -w` worktrees (a version using `$CLAUDE_PROJECT_DIR` blocked commits on feature branches in worktrees). `git symbolic-ref` also works before a new repository's first commit. Known gaps: `cd <dir> && git commit`, `git -C <dir> commit`, and a bare `git push` with an upstream set pass through — hooks match the usual spelling, so the `ask` rule in Chapter 4 is the hard checkpoint |
| Stop (console.log scanner) | When Claude finishes | Scan **unstaged tracked** changes for leftover debug statements (staged and untracked files are skipped; widen with `git diff HEAD --name-only` plus `git ls-files --others --exclude-standard`) |
| Notification | Permission prompt waiting ~6 s or idle ~60 s | Desktop notification — `notify-send` needs a notification daemon (not SSH/containers); `osascript` needs macOS notification permission for the calling terminal (untested here); both fail silently when they can't notify |

Why branch protection still matters: in auto mode the classifier **allows pushes to any branch of the current repository, including the default branch, by default**. Pair this hook with `permissions.ask` rules for `Bash(git push *)` / `Bash(gh pr create *)` if you want a human checkpoint ([Chapter 4](04-permissions.md)).

**Blocking-hook shell pattern (important):** read stdin once (`in=$(cat)`) or with command substitution (`fp=$(jq -r …)`) and call `exit 2` at the top level, as above. Do **not** pipe stdin into a group — `jq … | { read fp; …; exit 2; } || true` exits only the pipeline's subshell, and the trailing `|| true` rewrites the status to 0, so the hook prints `BLOCKED` but never blocks. For policy hooks add `"onFailure": "block"` (2.1.295+) so a missing `jq` or a typo in the command fails closed instead of open.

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

On `Stop`, `ok: false` keeps Claude working with the reason as its next instruction — unless the model also returns `impossible: true`, which lets the turn end (`/goal <condition>` sets up exactly this without config). At most 12 prompt/agent hooks of one event run at a time (2.1.302+).

### Agent-Based Verification (type: "agent")

Same answer schema, but the verifier can read files and run searches (up to 50 turns, 60 s default timeout — raise `timeout` for real test runs). On `ok: false` the reason is fed back and the turn continues:

```json
{
  "hooks": {
    "Stop": [
      {
        "matcher": "",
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
        "matcher": "",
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
        "matcher": "",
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
- A hook exiting 2 blocks the call even when an allow rule matches; since 2.1.288 a `PreToolUse` hook that fails to match or serialize its input blocks the call rather than being skipped.
- The `if` filter is best-effort (subshells, `$()`, variables) — enforce hard allow/deny with permission rules, use hooks for the logic rules can't express.
- Auto mode (the default starting mode since 2.1.283) suspends broad allow rules such as `Bash(*)` — see [Chapter 4](04-permissions.md). Hooks keep working in every mode, which is why must-hold rules belong here.

## Hook Design Best Practices

1. **End non-policy shell hooks with `|| true`** (formatters, scanners, notifications) so a tool failure never blocks work. Policy hooks do the opposite: `exit 2` to block, `onFailure: "block"` to fail closed.
2. **Use `jq` for JSON parsing** of stdin; read stdin once if you need several fields.
3. **Keep `command` hooks fast** — they run synchronously unless `async: true`; `UserPromptSubmit` hooks stall every prompt.
4. **Use `prompt`/`agent` hooks sparingly** — they consume tokens and add latency; prefer `/goal` for a one-off completion condition.
5. **Test hooks before enabling them**, with the same shell Claude Code uses:
   ```bash
   jq -r '.hooks.PreToolUse[1].hooks[0].command' .claude/settings.json > /tmp/hook.sh   # extract (quoting survives)
   echo '{"tool_input":{"command":"git push origin main"},"cwd":"'"$PWD"'"}' | sh /tmp/hook.sh; echo "exit=$?"   # expect 2
   ```
6. **Debug:** `claude --debug` writes per-hook execution details (matched hooks, duration, exit code) to `~/.claude/debug/<session-id>.txt`; `/hooks` shows which settings file a hook came from.
7. **Enterprise:** `allowManagedHooksOnly` in managed settings blocks all non-managed hooks; `disableAllHooks` at lower levels cannot disable managed hooks.

---

**Sources (official):**
- [Hooks guide](https://code.claude.com/docs/en/hooks-guide)
- [Hooks reference (all events, payloads, exit codes, prompt/agent/http hooks)](https://code.claude.com/docs/en/hooks)
- [Permission modes — what auto mode allows by default](https://code.claude.com/docs/en/permission-modes)

**Next:** [Chapter 8: Skills & Commands →](08-skills.md)
