---
name: contribution
description: Record what a coding agent contributed to the project in agent-contribution.md, at the project root - a section per agent, a subsection per model, listing the kinds of contribution, e.g. code generation, rework, refactoring, review, documentation, specifications. Use only when the user asks the agent to evaluate or record its contribution, e.g. at the end of a session; never run it on your own initiative or with every change.
---

# Recording An Agent's Contribution

`agent-contribution.md`, at the project root, records the coding agents that
contributed to the project, and what each one did. The agent that is asked
to evaluate its contribution updates its own subsection, and nothing else.

This is a **prompted** action: run it only when the user asks, typically
at the end of a session. Don't run it on your own initiative, and don't
update the file with every change.

## The File

```markdown
# Coding Agent Contributions

The coding agents that contributed to this project, and what each one did.
Each agent updates its own subsection when asked to; see the contribution
skill.

## <Agent>

### <Model>

When Last: <time>

- <Kind>: <what, in one sentence>.
- <Kind>: <what, in one sentence>.
```

- **Agent**: the agent's product name, as it reports it, e.g.
  `Claude Code`. A section per agent.
- **Model**: the model's name, as the agent reports it, e.g.
  `Claude Opus 5.5`. A subsection per model of that agent.
- **When Last**: the time of the agent's last change to the project with
  that model, in ISO 8601 with the UTC offset, e.g. from `date -Iseconds`.
- Order: the agents by their most recent `When Last`, then the models of
  each agent likewise, the most recent first.
- The list: one bullet per kind of contribution, in the order of the
  table below, each with one sentence that names the parts of the project
  it covers, e.g. "Code generation: the Go implementation and its
  examples." Keep it a summary: the version control history holds the
  details.

| Kind | What counts |
| ---- | ----------- |
| Specifications | writing or changing the specifications, design documents and API contracts |
| Code generation | new code: implementations, examples, tools |
| Tests | new or extended tests |
| Rework | changes to existing code that fix a bug or change its behavior |
| Refactoring | changes to existing code that keep its behavior |
| Review | reviews of code or specifications, whether or not their findings were applied |
| Documentation | user documentation, API references, READMEs, doc comments |
| Build and release | build files, versioning, CI, packaging, releases |
| Agent guidelines and skills | the agents' guidelines, rules and skills |

Use another kind only if the work fits none of these, and name it as
plainly.

## Steps

1. **Identify yourself**: your agent's product name and your model's name,
   as you report them.
2. **Gather your work**: what you did in this session, and in earlier ones
   if the user asks, e.g. from the commits that name your model as author
   or co-author, such as a `Co-Authored-By` trailer. Count only what
   reached the project: committed, or in the change being committed. A
   session that changed nothing adds nothing.
3. **Evaluate it**: sort the work into the kinds of the table. Be
   accurate rather than generous: a one-line fix is rework, not code
   generation; a review whose findings you applied is both review and
   rework.
4. **Update your subsection**, creating your section or subsection if
   missing:
   - merge the new work into the existing bullets: extend a bullet's
     sentence rather than add a second bullet of the same kind, and keep
     the sentence short;
   - keep what the subsection already says, unless it is wrong;
   - set `When Last` to the time of your last change;
   - move your section and subsection to keep the order.
5. **Leave the rest alone**: never edit another agent's section, or
   another model's subsection.
6. **Report** the bullets you added or changed. Commit the file with the
   session's work, or on its own, only when the user asks for a commit.
