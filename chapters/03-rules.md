---
description: "Modular rule files in .claude/rules/: path-scoped rules, glob patterns, sharing across projects (user-level rules vs symlinks), and five ready-to-use rule files. Read when a project needs coding standards beyond a minimal CLAUDE.md."
read_when:
  - "team coding standards span multiple domains (style, testing, security, git)"
  - "CLAUDE.md is growing past ~60 lines and needs splitting"
  - "different rules should apply to different paths"
topics: [rules, path-scoped-rules, coding-standards, glob-patterns]
verified: 2026-10-19
claude_code_version: "2.1.303"
---

# Chapter 3: Rules — Modular Guidelines

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [CLAUDE.md & Memory](02-claude-md-memory.md) · **Next:** [Permissions](04-permissions.md)

Rules are markdown files in `.claude/rules/` that organize guidelines by topic. Rules **without** `paths` frontmatter load at launch with the same priority as `.claude/CLAUDE.md`. Rules **with** `paths` frontmatter load only when Claude works with matching files — this is the main tool for keeping always-on context small.

All `.md` files under `.claude/rules/` are discovered recursively, so you can organize into subdirectories like `frontend/` or `backend/`. Project rules are skipped when `project` is excluded from `--setting-sources` (before 2.1.211 path-scoped and nested rules still loaded).

## When to Use Rules vs CLAUDE.md vs Skills

| Use CLAUDE.md for | Use Rules for | Use Skills for |
|-------------------|---------------|----------------|
| Project overview, tech stack, key commands | Topic-specific guidelines | Multi-step procedures |
| Facts needed every session (<200 lines) | Path-scoped conventions | Reference material needed occasionally |
| Architecture summary | Team-agreed standards per domain | Workflows triggered with `/<name>` |

## Path-Scoped Rules

```markdown
---
paths:
  - "src/api/**/*.ts"
  - "src/routes/**/*.ts"
---

# API Development Rules

- All endpoints must validate input with schema validation
- Use consistent response format: { data, error, meta }
- Return proper HTTP status codes
```

A path-scoped rule loads when Claude uses the **Read, Write, or Edit** tool on a matching file, or views one with a single-file Bash command that counts as a read (`cat`, `head`, `tail`, `sed -n`, `grep`) — not on every tool use. (Write/Edit triggers since 2.1.288, Bash views since 2.1.293; before that only Read triggered them.) Matching also works through a symlinked checkout path. Glob patterns support brace expansion:

```yaml
paths:
  - "src/**/*.{ts,tsx}"
  - "tests/**/*.test.ts"
```

| Pattern | Matches |
|---------|---------|
| `**/*.ts` | All TypeScript files in any directory |
| `src/**/*` | All files under `src/` |
| `*.md` | Markdown files in the project root |

Frontmatter facts: `paths` is the **only** field Claude Code reads (a YAML list or a comma-separated string); any other field is ignored. If the YAML doesn't parse, the frontmatter is ignored and the rule loads as unscoped — check with `claude --debug`. A rule's whole `paths` list shares a budget of 1,000 expanded patterns / 4 MiB (brace groups multiply); a `[` that isn't a bracket expression must be escaped (`photos \[2024/**`).

## Sharing Rules Across Projects

**Default — user-level rules.** Personal rules in `~/.claude/rules/` apply to every project on your machine and load before project rules. Neither set overrides the other: if a user rule and a project rule conflict, Claude may follow either one, so keep them consistent. For team-shared standards, commit the rule files (or ship them as a [plugin](05-plugins.md)).

**Escape hatch — symlinks.** `.claude/rules/` supports symlinks (circular links are handled), but a link whose target is **outside the working directory** is treated like an external import: the linked rules don't load until you approve external imports for the project (a one-time dialog at the start of an interactive session), and after approval **only rules without `paths` load** — path-scoped rules can't be shared this way. Links to network paths (`\\server\share`, `/net/...`) are never followed.

```bash
# Share a rules directory across projects (unscoped rules only, needs approval once per project)
ln -s ~/shared-claude-rules .claude/rules/shared

# Share a single rule file
ln -s ~/company-standards/security.md .claude/rules/security.md
```

`claudeMdExcludes` patterns match a symlinked rule by either its path under `.claude/rules/` or its link target (2.1.239+).

## Recommended Rule Files

### `.claude/rules/coding-style.md`

```markdown
# Coding Style

- Prefer immutability — use const/readonly/final where possible
- Early returns over nested conditionals
- Max function length: 50 lines — split if larger
- Max file length: 300 lines — split if larger
- No magic numbers — use named constants
- Group imports: stdlib > external > internal > types
- Named exports over default exports (easier to refactor/search)
```

### `.claude/rules/testing.md`

```markdown
# Testing Rules

- Test behavior, not implementation details
- Arrange-Act-Assert pattern for all tests
- Descriptive names: "should [expected] when [condition]"
- Mock at boundaries (network, database, filesystem) not internal modules
- Never test private/internal functions directly
- Use factories/fixtures for test data — not inline literals
- Colocate tests with source: `foo.ts` > `foo.test.ts`
- Every new feature/endpoint needs at least one test
- IMPORTANT: Run the specific test file, not the full suite
```

### `.claude/rules/security.md`

```markdown
# Security Rules

- Never log sensitive data (passwords, tokens, PII)
- Always validate and sanitize user input on the server
- Use parameterized queries — never string concatenation for SQL
- Store secrets in environment variables, never in code
- Never commit .env, credentials, or API keys
- Hash passwords with modern algorithms (argon2/bcrypt) — never MD5/SHA
- Rate limit all public endpoints
- CORS: whitelist specific origins, never wildcard in production
- Never expose stack traces or internal error details to clients
```

### `.claude/rules/git-workflow.md`

```markdown
# Git Workflow

- Conventional commits: `type(scope): description`
  - Types: feat, fix, docs, style, refactor, perf, test, chore, ci
- Imperative mood: "add feature" not "added feature"
- Keep commits atomic — one logical change per commit
- Never force-push to main/master
- Feature branches for all changes
```

### `.claude/rules/agent-delegation.md`

```markdown
# Agent Delegation Rules

When to delegate:
- Security-sensitive changes: run /security-review before the PR, and the
  security-reviewer agent for anything touching auth, payments, or secrets
- Completed features: run /code-review (or the code-reviewer agent for
  project-specific criteria) before opening a PR
- Build or type errors: delegate to the build-fixer agent
- Features touching 3+ files: plan first (plan mode or the planner agent)

When NOT to delegate:
- Simple single-file edits
- Typo fixes
- Configuration changes
```

Remember: rules shape behavior but don't enforce it. Pair a "never force-push" rule with a [hook](07-hooks.md) or a [permission deny rule](04-permissions.md) for actual enforcement — and note that the auto-mode classifier reads your CLAUDE.md too, so the same sentence steers both Claude and the classifier.

---

**Sources (official):**
- [Memory — organize rules with .claude/rules/](https://code.claude.com/docs/en/memory#organize-rules-with-claude%2Frules%2F)

**Next:** [Chapter 4: Permissions →](04-permissions.md)
