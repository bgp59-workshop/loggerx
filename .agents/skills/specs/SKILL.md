---
name: specs
description: Write and maintain specifications - design documents, user API contracts and language-neutral implementation specs that people and coding agents implement from. Use whenever creating, changing, reviewing or reorganizing a specification, and whenever a design decision or a code change alters what a specification says.
---

# Writing Specifications

A specification is what an agent, or a person, reads before writing the
code. Write it so that two implementers who read only the specification,
possibly in different languages, build components that behave the same and
fit together.

This guidance applies on top of
[behavioral-guidelines.md](../../behavioral-guidelines.md). The project's
own rules, e.g. in `AGENTS.md` or in the specifications' index, take
precedence over it.

## Before Writing

- Read the specifications' index, the documents the change touches, and the
  documents that link to them. Find where each concept involved is defined
  today.
- State in one or two sentences what changes and why.
- If the request leaves a behavior open, ask. Don't invent it, and don't
  pick silently between two readings.
- List the documents the change affects before editing any of them; see
  [Changing A Specification](#changing-a-specification).

## Where Things Go

- Define each fact once, in the document that owns it, and link to it from
  everywhere else. A copy drifts from its source.
  - A one-line summary followed by a link is fine. A restated rule is not.
  - Documents meant to be read standalone, such as user guides, the user
    API, tutorials and reference files, may repeat facts. Keep them
    consistent with their source.
- Keep these apart, each in its own document or documents:
  - the design: _what_ the system does and _why_;
  - the contract with the user's code: the public names and their behavior;
  - the implementation: _how_ each component is built.
- Keep an index (`README.md`) that lists the documents, what each one
  specifies, its audience and the reading order. It also says which
  document wins when two disagree: the more specific one.
- Define the shared vocabulary once, in the index: terminology, basic
  types, notation, naming rules. Define constants and tuning parameters in
  one place, and refer to them by name.

## Structure

- Start with the title and a short paragraph: what the document specifies,
  with a link to the design section it implements.
- Give long documents a table of contents. If it is generated from markers,
  keep the markers and regenerate it whenever headings change.
- Give each component, object or feature its own section. Use the same
  subsections, in the same order, in sibling documents, e.g. purpose,
  states, attributes, errors, constructor, methods, concurrency,
  statistics.
- Headings are anchors that other documents link to. When renaming one,
  find and fix every link to it.

## Content

Specify what an implementation must do and what its callers can observe:

- inputs, results, and each error together with the condition that causes
  it;
- states, and the operations allowed and their effect in each state;
- blocking calls: what they wait for, their timeout, and how they are
  cancelled;
- ownership: who creates a resource, who holds it, who releases it;
- concurrency: who calls what from which thread, what each lock guards,
  what ordering is guaranteed;
- units, ranges, defaults, and what zero, empty or none mean;
- edge cases: empty, full, closed, repeated calls, concurrent calls, and
  shutdown in the middle of an operation.

Also:

- Say explicitly what is left to the implementation, e.g. "each language
  adds the synchronization primitives it needs", rather than leave it
  unsaid.
- Give the reason for a rule that is not obvious, or that rejects a
  tempting alternative. One or two sentences.
- Write algorithms as pseudo-code, marked as such. It shows the logic, not
  a language's syntax.
- Illustrate complex rules with examples. Check examples as strictly as
  rules: a wrong example is a wrong specification.
- Mind the hot paths. Where the cost matters, specify the data layout and
  the allocations, not only the behavior.

## Wording

- Use each defined term with exactly its defined meaning. No synonyms for
  one concept, and no single word for two.
- Write specification names, i.e. types, methods, attributes, constants and
  configuration keys, in `code` font, with the same spelling in every
  document. Rename one only on purpose, and then everywhere, the code
  included.
- State requirements in the present tense: "`Add` blocks while the queue is
  full". Use "may" for what is optional. Avoid "should", "normally",
  "typically" and "etc." in a rule: the reader can't tell what is required.
- Replace vague words, such as "fast", "large", "soon" or "appropriate",
  with a number or the name of the parameter that sets it.
- Keep one requirement per sentence or bullet. Use a table when several
  items have the same fields, e.g. attributes, errors, or the behavior of
  each method in each state.
- Link the first mention of a concept in each section, with a relative
  path and an anchor.

## Language Neutrality

When one specification serves several languages:

- Write it in generic terms, using the vocabulary defined in the index.
- Put the translation into each language in one place, a language mapping
  section: names, errors, pointers, optional arguments, timeouts, packages.
  Elsewhere, mention a language only where its behavior differs, and link
  to the mapping.
- Where a language can't follow the generic design, say what it does
  instead and why, e.g. "Python may leave out the pools: ...".

## Changing A Specification

- Follow the change through every document. Search for the names, values
  and sections it touches, in the specifications and in what derives from
  them, e.g. reference configuration files and examples. One change of
  behavior often reaches the design, the user API, several implementation
  documents and the constants.
- Update the index when adding, removing or renaming a document, and the
  table of contents when headings change.
- Rewrite the affected paragraphs so that the document reads as a whole.
  Don't append exceptions or notes at the end.
- Describe the current behavior only. No "now", "new", "no longer" or
  "previously": the history is in version control.
- When you find two documents that disagree, report it, and fix the less
  specific one, or ask if precedence doesn't settle it.
- When implementing reveals that a specification is ambiguous or wrong,
  settle the question first, then fix the specification, before or with
  the code.

## Verifying

- Check that every link and anchor you added or changed resolves. An
  anchor is the heading in lowercase, with spaces replaced by `-` and
  punctuation dropped.
- After a rename, search for the old name: no occurrence may remain.
- Run the project's Markdown linter, if it has one.
- Reread the changed sections as an implementer: could you write the code
  and its tests from them alone? Every error has a condition, every state
  its transitions, every parameter its unit and default.

Report which documents you changed, what you checked, and any open
questions.
