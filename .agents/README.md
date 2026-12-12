# Agentic Coding Support

## Scope

This project is developed using multiple AI coding agents side by side in
VS Code: **Claude Code**, **OpenAI Codex**, and **GitHub Copilot**. Each
agent has its own directory and file conventions for rules, skills,
commands/prompts, and personas — different names for largely the same
concepts.

`.agents/` is the single, tool-agnostic source of truth for that shared
configuration. Content is written once under `.agents/` and exposed to each
agent either as a **symlink** (where the file format is identical across tools)
or as a **thin wrapper file** (where a tool requires its own frontmatter or
invocation syntax). The goal is one edit point per concept, with no manual
duplication and no drift between agents.

`AGENTS.md` — an emerging cross-tool standard — is read natively by Codex
and Copilot, and by Claude Code (v2.1.277+) as a fallback when no
`CLAUDE.md` is present. This project relies on that native support and
does not use a `CLAUDE.md` file.

## Concept mapping

| Concept | Claude Code | Codex CLI | GitHub Copilot (VS Code) |
| --- | --- | --- | --- |
| Project-wide rules / system prompt | `AGENTS.md` (native fallback, v2.1.277+) | `AGENTS.md` (root + nested per-directory, `AGENTS.override.md` wins over `AGENTS.md`) | `.github/copilot-instructions.md`, and natively reads `AGENTS.md` too |
| Scoped / path-specific rules | `.claude/rules/*.md`, optionally with `paths:` frontmatter; nested `AGENTS.md` files also picked up per directory | Nested `AGENTS.md` per directory (closest file wins) | `.github/instructions/*.instructions.md` with an `applyTo:` glob in frontmatter |
| User-level (global, all projects) rules | `~/.claude/AGENTS.md` / `~/.claude/CLAUDE.md` | `~/.codex/AGENTS.md` | No true global equivalent yet |
| Skills (packaged, multi-step capabilities) | `.claude/skills/<name>/SKILL.md` (project) or `~/.claude/skills/` (user) | `.codex/skills/<name>/SKILL.md` or `~/.codex/skills/` | `.github/skills/<name>/SKILL.md` (newer/experimental) |
| Slash commands / reusable prompts | `.claude/commands/*.md`, invoked as `/name` | `.codex/prompts/*.md` or `~/.codex/prompts/`, invoked as `/name` | `.github/prompts/*.prompt.md`, invoked as `/name`, with YAML frontmatter (`mode`, `tools`) |
| Custom agent personas / subagents | `.claude/agents/*.md` with frontmatter (`name`, `description`, `tools`, `model`) | Subagent/exec-policy config (less standardized) | `.github/agents/*.agent.md` or `.github/chatmodes/*.chatmode.md` |
| MCP servers | `.mcp.json` | `~/.codex/config.toml` (`[mcp_servers]`, TOML) | `.vscode/mcp.json` |
| Permissions / sandboxing | `.claude/settings.json` | `config.toml` approval/sandbox policy | VS Code trust + tool-approval settings |

`SKILL.md` is a genuinely shared, tool-agnostic format — the same file
works verbatim in all three tools. Rules and commands are not: the
markdown body can be shared, but the wrapper (filename, frontmatter,
invocation syntax) differs per tool, which is why some entries below are
symlinks and others are wrapper files.

## Directory structure

```text
your-project/
├── AGENTS.md -> .agents/AGENTS.md        # symlink; read natively by Codex, Copilot, AND Claude Code (fallback)
│
├── .agents/                              # canonical source of truth — edit here, nowhere else
│   ├── AGENTS.md                      # root rules, incl. @rules/*.md includes
│   ├── rules/                         # modular rule bodies, frontmatter-free
│   │   └── code-style.md
│   ├── skills/                        # SKILL.md format is identical across all three tools
│   │   ├── db-migration/SKILL.md
│   │   └── release-notes/SKILL.md
│   ├── prompts/                       # plain-markdown prompt bodies, no frontmatter
│   │   ├── review.md
│   │   └── summarize-pr.md
│   ├── agents/                        # persona bodies only; each tool adds its own frontmatter on top
│   │   └── reviewer.md
│   └── mcp/
│       └── servers.json               # single list of servers; hand/script-synced into each tool's own format
│
├── .claude/
│   ├── settings.json
│   ├── rules/
│   │   └── code-style.md -> ../../.agents/rules/code-style.md
│   ├── skills/
│   │   ├── db-migration -> ../../.agents/skills/db-migration
│   │   └── release-notes -> ../../.agents/skills/release-notes
│   ├── commands/
│   │   └── review.md -> ../../.agents/prompts/review.md
│   └── agents/
│       └── reviewer.md                # NOT a symlink: frontmatter (name/description/tools/model) + @../../.agents/agents/reviewer.md
│
├── .codex/
│   ├── skills/
│   │   ├── db-migration -> ../../.agents/skills/db-migration
│   │   └── release-notes -> ../../.agents/skills/release-notes
│   └── prompts/
│       └── review.md -> ../../.agents/prompts/review.md   # Codex prompts are plain markdown too, symlink works
│
└── .github/
    ├── instructions/
    │   └── code-style.instructions.md # frontmatter (applyTo: "**/*") + body synced from .agents/rules/code-style.md
    ├── skills/
    │   ├── db-migration -> ../.agents/skills/db-migration
    │   └── release-notes -> ../.agents/skills/release-notes
    ├── prompts/
    │   └── review.prompt.md           # frontmatter (mode/tools) + body synced from .agents/prompts/review.md
    └── agents/
        └── reviewer.agent.md          # frontmatter + body synced from .agents/agents/reviewer.md
```

## Notes and caveats

- **Symlinks only work where the format is identical.** Skills
  (`SKILL.md`) and plain prompt bodies (Claude commands, Codex prompts)
  symlink cleanly because no tool-specific frontmatter is required.
  Anything Copilot or a Claude subagent needs its own frontmatter for
  (instructions files, prompt files, agent personas) has to be a small
  wrapper file that adds the frontmatter and is synced from the `.agents/`
  body — it can't be a pure symlink.
- **Nested / path-scoped `AGENTS.md` files** (e.g. a rule that only
  applies inside one package directory) still have to physically live at
  that path for Codex, Copilot, and Claude to discover them via directory
  walk. They can still be symlinked back into `.agents/` if you want a
  single edit point.
- **Frontmatter does not nest.** If a file with frontmatter `@import`s
  another file that also has frontmatter, the imported file's frontmatter
  is not re-interpreted — it is inlined as literal text. Keep frontmatter
  to exactly one layer: the outermost file that a tool loads directly
  should carry the frontmatter, and anything it imports should be a plain
  body with none.
- **Wrapper files can drift** from their `.agents/` source since Copilot's
  frontmatter files don't reliably resolve `@import` syntax. A small
  sync script (concatenate frontmatter + the `.agents/...` body into the
  target file), run as a pre-commit hook, is the practical way to keep
  `.github/instructions/*.instructions.md`, `.github/prompts/*.prompt.md`,
  and `.github/agents/*.agent.md` in sync with `.agents/`.
- **MCP server config** cannot be symlinked across tools because the
  formats differ (JSON for Claude/Copilot, TOML for Codex). `.agents/mcp/servers.json`
  is the single source of truth; regenerate or hand-edit each tool's
  native config from it.
