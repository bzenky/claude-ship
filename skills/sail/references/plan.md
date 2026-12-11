# Plan

plan.md is where a person can object to the work before any code exists. The builder, the fresh
reviewer and the verifier all measure the work against it, so anything it omits is checked by no one.
Only M/L changes get one; S keeps `request.md` (SKILL.md, Plan) and XS has none.

## First, without asking

- Read `## Decisions` in `.specs/STATE.md`. Each `active` `AD-NNN` limits the shape you may choose:
  follow it, or add a new entry that supersedes it and give the reason.
- Open every design reference the request came with, all of it, every frame and every state.
- Look up or run anything that is a fact. Ask only decisions. A decision belongs to the user when it
  is about scope, priority, product behaviour or a trade-off, more than one answer is defensible, and
  the code does not already settle it. Every other choice is an `assumed:` line in `sail.md`.

## Problem

Write it in the present tense and keep the solution out of it: what is true now that should not be,
who bears it, and what it costs them. Quote whatever evidence the source gives, or say it gives none.
End with one line saying what changes for a user once this ships. The build and every review are
measured against that line.

## Questions for the user

Put every product decision in the same message as the plan, each with the answer you recommend, so
one "ok" settles all of them. Ask once, too, **what must never happen**, and offer your own list as the
recommended answer. Cover harm to a user (an email or message they should not get, access granted that
should not be, data gone), to the business (money charged, a credential some other job depends on, a
vendor suspending the account), and to a third party. Every item the user keeps becomes an IF/THEN criterion marked `(must never)`, with a test that
goes red if its guard is removed. A harm that no mechanism could prevent is a question, not a
criterion.

Write each reply under `## Answers` in the turn it arrives, word for word, with what it changed: a
criterion, an `Out of scope` row, an `AD-NNN`. Every clause of a reply (a rule, a code of any kind, a refusal, a value) must be carried by some criterion; a clause none carries is a gap. Replies do not approve the
plan: add them, present the plan again, and stop.

Before you present the plan, verify every third-party behaviour it depends on: what a call does on the
side (sends an email, grants access, writes a record elsewhere), what a read leaves out, what happens
on a repeat or a retry, who else draws on the same token. Verify it with a sandbox call, a test, a
read-only look at production, the vendor's documentation, or the vendor's written word, and note
under `## Sources` which. A behaviour no one can verify becomes a question that blocks the plan.

## Surfaces and what each one owes

Each kind of surface comes with the same set of decisions. For every surface the feature exposes,
every item below ends as a criterion, as an existing behaviour you name, or as nothing to decide:

- **a screen**: the empty, loading, error and not-allowed states; order; the widths it has to work
  at; how a long list or a wide table behaves; what a destructive action asks before it acts; for
  each control, who uses it, which control it is, and what the page shows next;
- **an API or webhook**: the shape of responses and errors, with codes; who may call it; what a
  caller who may not receives; rate limits;
- **a command or job**: its output, flags and defaults, exit codes; what is left behind when it stops
  or crashes halfway; what running it twice does; two copies running together; the backlog on the
  first run; shared tokens or queues it could starve;
- **a write to a third party**: what else the call triggers, what repeating it does, what the
  vendor's reads stop showing afterwards;
- **a validator, parser or allowlist**: inputs it does not know, known inputs in the wrong place,
  malformed shapes at each level, and every size or depth limit tried with input it does not
  recognise.

The error shape and the empty state are the two most often missed.

## Criteria, written in EARS

| Pattern | Template |
| --- | --- |
| Ubiquitous | The [system] SHALL [response] |
| Event-driven | WHEN [trigger] THEN the [system] SHALL [response] |
| State-driven | WHILE [state] the [system] SHALL [response] |
| Optional | WHERE [feature is present] the [system] SHALL [response] |
| Unwanted | IF [condition] THEN the [system] SHALL [response] |

Each criterion holds one requirement and a concrete value (a status or exit code, a
field name, a limit) and
never a word like "quickly" or "properly". Edge cases are criteria too, usually IF/THEN. A backend
criterion is a rule followed by examples, and one example is the hard case: the boundary, or the input
that breaks code written to pass only the obvious sample.

```
7. IF a download link is older than its lifetime (24 h unless set) THEN the export endpoint SHALL answer 410 `link_expired`
   - created 25 h ago → 410; created 23 h 59 min ago → file served; lifetime set to never expire → file served
```

- **When a rule takes two or more inputs, list every combination of their states** (absent, empty,
  equal to what is stored, different, malformed), not only the cases that come to mind. For each
  cell, ask what a real caller actually sends: the cell an ordinary caller lands in is often the one
  left out.
- **Every control needs its gesture**: who uses it, which control, and what the page shows next.
- **A design reference is binding** unless the user called it inspiration (quote them under
  `## Sources`). Each screen it draws gets a criterion that names the gesture that gets there and the
  frame. Its labels are copied exactly, character for character. Any departure from it - removing,
  renaming, drawing something else - is asked, and the reply goes under `## Answers`. A screen without
  a reference gets outcomes, not a layout.
- **A promise that something will not happen names what stops it**, or it becomes a question.
- **One run has to be enough to settle it.** A percentile or an uptime figure is a service target, not
  a criterion.
- If you cannot picture the test for a criterion, the criterion is not ready.

Slices are `### S1`, `### S2` and so on. Each is a result a user can see happen, cut through every
layer it needs. S1 is the narrowest end-to-end path a user can follow. "Build the API" or "build
the screen" describes a layer; slices are never layers.

## Shape: the path and what it touches

Start with one sentence on what the change reuses rather than copies, and one on where the rules that
decide an outcome live, which must be a layer covered by the repo's tests. Filtering, searching, sorting and counting
count as rules.

- **Data shape before anything else**: which entities this reads or writes, and the structure that
  holds them together.
- **The path**: a numbered line for each hop - what comes in, which module it passes through, what it
  passes on, what is stored or sent out. Tag every module `(exists)`, `(door <n>)` or `(new)`.
  `single module - <name>` is a complete answer.
- **Draw it only when the path branches, fans out, hands work to a queue or job, or moves something
  through states**: a mermaid `flowchart` or `sequenceDiagram` numbered to match the list, and a
  `stateDiagram-v2` showing every state an owner can put an entity in, including those another
  system sets (removed, cancelled, refunded).
- **Changes underneath**: a table of existing things that change - a term whose meaning shifts,
  stored data (backfilled, migrated on read, or left alone), every reader that will meet the new
  data, and every piece of shared code (a method, a schema, a serializer, a job argument) with each
  caller a search turned up. Each reader and each caller ends up in a criterion or in an `Out of
  scope` row. Writing `none - nothing existing changes` is a complete answer; a row that is missing is a search no one
  ran.

## Surface

One row per route this adds or whose signature changes: the route, what goes in, what comes out, the
statuses (including what a caller who may not call it receives), and who may call it. Write a
GraphQL operation as `` `POST /graphql` mutation `<name>` ``. The build calls every row (build.md).
`None - nothing consumed outside` is a complete answer.

## Landing: decisions that are hard to undo

Call it a one-way door when backing it out would cost more than refactoring: a schema that gets
persisted, a new stored key or a new format for a stored value, a contract something else consumes, an
added dependency, a backfill, a pattern new to the codebase. Each row shows the exact shape the next person will copy and the alternative you
turned down, with the property that ruled it out. `None - <why>` is a complete answer. A door whose
effect reaches beyond this feature also goes into `## Decisions` in `.specs/STATE.md` (SKILL.md,
Decisions).

## Out of scope

Each row names the criterion it was checked against, read word for word. "It never did that before"
measures against the old code, not against the criterion; a criterion covers its whole domain - every
endpoint, every caller, every outcome it mentions.

## Before you present it

Run `validate_plan.py <feature>`. Then reread the request one sentence at a time: each sentence must
map to a criterion, to a row under `Out of scope`, or to a question. Whatever sentence maps to nothing
is the requirement that goes missing later.

## Break the plan

Every M/L plan is attacked before the user sees it. Give a new sub-agent - never yourself - this brief,
with the brackets filled and nothing of yours added:

```
Your task is to BREAK a feature plan before anyone builds it. It was written by someone else for
<repository path> (branch <branch>) and has not been approved. The plan sits at .specs/features/<feature>/plan.md
and the user's request closes this brief. Read the two of them, then the code the plan refers to.

Work out how the feature, built exactly as the plan says, would hurt a user, the business or a third
party, or would not deliver what the request asks. Push hardest on:
- third-party behaviour that nobody verified, or that behaves differently in a state the plan never
  drew;
- a `(must never)` criterion whose guard fails on some path, or a harm that is missing from the list;
- the feature in operation: stopped partway, restarted, run as two copies at once, facing the first
  run's volume, starving a shared token or rate limit;
- existing code the plan modifies, and callers of it the plan does not mention;
- an `Out of scope` row that a criterion, read word for word, still covers.

Report ONLY critical findings (a user harmed, data lost, access granted or revoked wrongly, a one-way
door closed the wrong way, the request not met) and high ones (a promised outcome that fails in a
realistic case). Skip nits, style and "add tests". Every finding needs three things: how it unfolds,
in steps; which plan line it defeats; and your evidence (file:line, a document, or something you ran).
"Nothing critical" is an acceptable answer.

Do not change anything: no files, no commits, no writes to any outside system. Begin your reply with
the line `critical: <n>, high: <n>`, then list the findings.

The user's request:
<verbatim>
```

A critical finding either changes the plan or joins the questions for the user. A high one is handled
the same way, or kept as it is with your reason on the line. There is one round, never a second. Record it as
`**Break the plan:** round 1 - critical: <n>, high: <n> - <what changed>`.

## Stop

Present the plan with its questions and stop. Call out the Shape, every door that has a real
alternative, any change to data already stored or to a contract something else consumes, and what the break
round changed. Once the user says yes, add
`**Approved**: <YYYY-MM-DD> - user: "<their words>"` below the title. Never write an approval they did not give, and never quote an answer as the approval.

A request that comes in after approval changes the plan: add its criterion and put its words under
`## Answers` marked `(mid-build)` before writing its code.

## Template: `.specs/features/<feature>/plan.md`

`````markdown
# <Feature>

**Approved**: <YYYY-MM-DD - user: "their words", added when they approve>
**Break the plan:** <round 1 - critical: n, high: n - what changed>
**Walked:** <added before Validate - each screen used and what it showed; each call made: request, caller, status, response>
**Review:** <added when the fresh review goes out - sent at <short hash>>
**Fix pass:** <done - the changes it made, or none needed>

## Problem

<What is true now, who bears it, what it costs; the evidence, or "none given".>

<What changes for a user once this ships.>

## Shape

<What this reuses. Where the rules run.>

Data: <the entities and the structure that holds them; New: <what this adds>, or nothing - read only>

1. <what comes in> -> `<Module>` (exists) - <what it decides, what it passes on>
2. `<Module>` (door 1) - stores `<Entity>`

**Changes underneath**

| Front | What changes |
| --- | --- |
| shared code | `<name>` <change> - callers: `<path>`, `<path>` |

## Surface

| Route | In | Out | Status | Who |
| --- | --- | --- | --- | --- |
| `<METHOD> /<path>` | `<field>` | `<field>` | `<code>`, `<denied code>` | <who may call, and what everyone else gets> |

## Landing

| One-way door | Literal shape | Alternative rejected |
| --- | --- | --- |
| <what> | <the exact shape a reader will copy> | <the option, and what ruled it out> |

## Criteria

### S1: <the result someone can see happen>

1. WHEN <trigger> THEN the system SHALL <outcome, with its concrete value>
2. IF <condition> THEN the system SHALL <response> (must never)
   - <example> → <result>; <the hard case> → <result>

## Out of scope

| Excluded | Why | Tested against |
| --- | --- | --- |
| <capability> | <reason> | criterion <n>, read word for word |

## Answers

- Q1 <the question, briefly>: "<the reply, word for word>" - criteria <n> / Out of scope / AD-NNN

**Open questions:** <none, or each one still open>

## Sources

- <ticket> - <what it settles>
- <design reference> - binding / non-binding - user: "<their words>"
- <third-party behaviour relied on> - verified by <sandbox YYYY-MM-DD / test / production YYYY-MM-DD / doc link / vendor quote>
`````
