# Plan

The one file a human reads to object to the work before any code. The builder, the reviewer and
the verifier hold the work against it, so what it leaves out reaches nobody. Size M/L only; S keeps
`request.md` (SKILL.md, Plan) and XS has no plan.

## Before asking anything

- Read `.specs/STATE.md` `## Decisions`. Every `active` `AD-NNN` constrains the shape: conform, or
  append an entry that supersedes it and say why.
- Open every design reference that came with the request, in full, every frame and state.
- Facts you look up or run; only decisions are asked. A decision is the user's when it is scope,
  priority, product behaviour or a trade-off, has more than one defensible answer, and the code does
  not settle it. Anything else is an `assumed:` line in `sail.md`.

## Problem

Present tense, no solution inside it: what is true today that should not be, who pays for it, what
it costs. Copy the evidence the source gives, or say it gives none. Close with one line: what is
different for a user when this ships. That line is what the build and every review are held to.

## Ask

Ask every product decision in the message that presents the plan, each with your recommendation,
so "ok" approves all of it. Also ask, once, **what must never happen**, with your own list as the
recommendation: harm to a user (an email they should not get, access they should not have, data
lost), to the business (a charge, a token another job needs, a vendor's ban), to a third party. Each
item the user keeps becomes an IF/THEN criterion marked `(must never)`, whose test fails if the
guard is gone. A harm with no mechanism that can prevent it is a question, not a criterion.

Each reply goes under `## Answers` in the turn it arrives, verbatim, with what it changed: a
criterion, an `Out of scope` row, an `AD-NNN`. Each clause of a reply - a rule, a code, a refusal, a
value - is carried by a criterion; a clause no criterion carries is a gap. Answers are not the
approval: write them in, present the plan again, and stop.

A third-party behaviour the plan relies on - what a call does besides (an email, access granted, a
record elsewhere), what a read hides, what a repeat or a retry does, who else spends the token - is
verified before the plan is presented: a sandbox call, a test, a read-only production observation, the
vendor's doc or the vendor in writing. Record it under `## Sources` with how it was verified. One
nobody can verify is a question that blocks the plan.

## Walk the surfaces

Each kind of surface carries the same decisions. For every one the feature exposes, each item
becomes a criterion, an existing behaviour you name, or nothing to decide:

- **a screen**: empty, loading, error and unauthorised states; ordering; the widths it must work
  at; what a long list or wide table does; what a destructive action confirms; what each control
  does when used - who acts, which control, what the page shows afterwards;
- **an API or webhook**: response and error shape with codes, who may call it, what a caller who
  may not gets, rate limits;
- **a command or job**: output, flags and defaults, exit codes, what a stop or a crash halfway
  leaves, what a rerun does twice, two copies at once, the first run's backlog, the shared tokens
  or queues it can starve;
- **a write to a third party**: what else the call does, what a repeat does, what the vendor's
  reads hide afterwards;
- **a validator, parser or allowlist**: unknown inputs, known inputs in the wrong place, malformed
  shapes at every level, and any size or depth bound exercised with unrecognised input.

The two that hide best: the error shape and the empty state.

## Criteria in EARS

| Pattern | Template |
| --- | --- |
| Ubiquitous | The [system] SHALL [response] |
| Event-driven | WHEN [trigger] THEN the [system] SHALL [response] |
| State-driven | WHILE [state] the [system] SHALL [response] |
| Optional | WHERE [feature is present] the [system] SHALL [response] |
| Unwanted | IF [condition] THEN the [system] SHALL [response] |

One requirement per criterion, with a concrete value - a status code, a field, a bound - never
"quickly" or "properly". Edge cases are criteria, usually IF/THEN. A backend criterion is a rule with
examples under it, one of them the strong case: the boundary, or the input where code fitted to the
obvious sample breaks.

```
12. IF a coupon has expired THEN checkout SHALL reject it with 422 `coupon_expired`
    - expired yesterday → 422; expires today at 23:59 → accepted; no expiry date → accepted
```

- **A rule with two or more inputs lists every combination of their states** (absent, empty, same
  as stored, different, malformed), not the scenarios you can picture. Ask of each cell what a real
  caller sends; the cell a normal caller hits is often the one nobody listed.
- **A control owes a gesture**: who acts, which control, what the page shows afterwards.
- **A design reference binds** unless the user called it inspiration (quote them in `## Sources`).
  Each screen it draws gets a criterion naming the gesture that reaches it and the frame. Labels it
  draws are copied character for character. Departing from it - removing, renaming, changing what it
  draws - is asked, and the answer goes under `## Answers`. A screen with no reference gets outcomes,
  not layout.
- **A guarantee that something will not happen points at its mechanism**, or it is a question.
- **One run must settle it.** A percentile or an uptime is a service target, not a criterion.
- A criterion you cannot imagine a test for is not ready.

Slices: `### S1`, `### S2`... Each is an outcome a user can watch, cut through every layer it needs.
S1 is the thinnest path a user can walk end to end. "The API" or "the screen" is a layer, not a slice.

## Shape - the path and what it disturbs

Open with one sentence on what this reuses instead of duplicating, and one on where the rules that
change an outcome run - in a layer the repo's tests reach. Filtering, searching, sorting and
counting are rules.

- **The data shape first**: the entities this reads or writes and the structure that organises them.
- **The path**: one numbered line per hop - what enters, which module it crosses, what it hands on,
  what persists or goes out. Mark each module `(exists)`, `(door <n>)` or `(new)`.
  `single module - <name>` is complete.
- **A drawing only when the path branches, fans out, hands off to a queue or job, or something moves
  through states**: a mermaid `flowchart` or `sequenceDiagram` numbered like the list, and a
  `stateDiagram-v2` with every state the owner can put an entity in, including the ones another
  system triggers (removed, cancelled, refunded).
- **Changes underneath**: a table of what already exists and changes - a term that changes meaning,
  stored data (backfill, migrate on read, nothing), each reader that will see the new data, and
  each piece of shared code (a method, a schema, a serializer, a job argument) with every caller
  found by a search. Each reader and caller gets a criterion or an `Out of scope` row.
  `none - nothing existing changes` is complete; a missing row is a search nobody ran.

## Surface

Each route this adds or whose signature changes: route, in, out, statuses including what a caller
who may not call gets, and who may call it. A GraphQL operation is `` `POST /graphql` mutation
`<name>` ``. The build probes every row (build.md). `None - nothing consumed outside` is complete.

## Landing - the one-way doors

A door is one-way when reversing it costs more than a refactor: a persisted schema, a new stored key
or value format, a contract someone consumes, a new dependency, a backfill, a pattern the codebase
does not have yet. Each row gives the literal shape the next person copies and the alternative
rejected, with the property that disqualified it. `None - <why>` is complete. A door that reaches
past this feature also goes in `.specs/STATE.md` `## Decisions` (SKILL.md, Decisions).

## Out of scope

Each row names the criterion it was tested against, read literally. "It never did that before"
compares against the old code, not the criterion; a criterion's domain is its full domain (every
endpoint, every caller, every outcome it names).

## Before presenting

Run `validate_plan.py <feature>`. Then read the request again, one sentence at a time: each one lands
on a criterion, an `Out of scope` row or a question. A sentence that lands nowhere is the requirement
that goes missing.

## Break the plan

A plan with a write to a third-party system or a `Landing` door is broken before the user reads it.
Start a fresh sub-agent - never yourself - with this prompt, filled in, nothing of your own added:

```
Try to BREAK a feature plan before it is built. Someone else wrote it for <repository path>
(branch <branch>); it is not approved. The user's request is quoted at the end and the plan is
.specs/features/<feature>/plan.md. Read both, and the code the plan names.

Find how, built exactly as written, it would harm a user, the business or a third party, or fail
to deliver what the request asks. Look hardest at:
- a third-party behaviour nobody verified, or one that changes in a state the plan did not draw;
- a `(must never)` criterion whose guard does not hold on every path, or a harm nobody listed;
- running it: stopped mid-run, restarted, two copies at once, the first run's volume, a shared
  token or rate limit it can starve;
- existing code the plan changes and a caller it does not name;
- an `Out of scope` row that a criterion, read literally, still covers.

Return ONLY critical findings (harm to a user, data lost, access granted or removed wrongly, a
one-way door shut the wrong way, the request not delivered) or high ones (a promised outcome that
fails in a plausible case). No nits, no style, no "add tests". For each: the scenario step by step,
the plan line it breaks, and the evidence - file:line, the doc, or what you ran. "Nothing critical"
is a valid answer.

Change nothing: no file, no commit, no write to any external system. Reply with
`critical: <n>, high: <n>` on the first line, then the findings.

The user's request:
<verbatim>
```

Each critical finding changes the plan or becomes a question asked with the others; a high one does
the same or stays with your reason on the line. One round, never a second. Record it:
`**Break the plan:** round 1 - critical: <n>, high: <n> - <what changed>`, or `not owed - <why>`.

## Then stop

Present the plan with the questions and stop. Name the Shape, each door with a live alternative,
anything that changes existing data or a consumed contract, and what the break round changed. When
the user approves, write `**Approved**: <YYYY-MM-DD> - user: "<their words>"` under the title - never
one they did not give, and never an answer quoted as the approval.

A request that arrives after the approval is a plan change: its criterion goes in, and its words go
under `## Answers` marked `(mid-build)`, before its code.

## Template: `.specs/features/<feature>/plan.md`

`````markdown
# <Feature>

**Approved**: <YYYY-MM-DD - user: "their words", written when they approve>
**Break the plan:** <round 1 - critical: n, high: n - what changed; or not owed - why>
**Walked:** <written before Validate - each screen used and what it showed; each route probed: request, caller, status, what came back>
**Review:** <written when the fresh review is sent - sent at <short hash>>
**Fix pass:** <done - what it changed, or no changes needed>

## Problem

<What is true today, who pays, what it costs; the evidence or "none given".>

<What is different for a user when this ships.>

## Shape

<What this reuses. Where the rules run.>

Data: <entities and the structure that organises them; New: <what this adds> or nothing - read only>

1. <what enters> -> `<Module>` (exists) - <what it decides, what it hands on>
2. `<Module>` (door 1) - persists `<Entity>`

**Changes underneath**

| Front | What changes |
| --- | --- |
| shared code | `<name>` <change> - callers: `<path>`, `<path>` |

## Surface

| Route | In | Out | Status | Who |
| --- | --- | --- | --- | --- |
| `<METHOD> /<path>` | `<field>` | `<field>` | `<code>`, `<denied code>` | <who, and what the rest get> |

## Landing

| One-way door | Literal shape | Alternative rejected |
| --- | --- | --- |
| <what> | <the literal a reader copies> | <the option, and what disqualified it> |

## Criteria

### S1: <the outcome someone can watch>

1. WHEN <trigger> THEN the system SHALL <outcome with the concrete value>
2. IF <condition> THEN the system SHALL <response> (must never)
   - <example> → <result>; <the strong case> → <result>

## Out of scope

| Excluded | Why | Tested against |
| --- | --- | --- |
| <capability> | <reason> | criterion <n>, read literally |

## Answers

- Q1 <the question, in a few words>: "<the reply, verbatim>" - criteria <n> / Out of scope / AD-NNN

**Open questions:** <none, or each one still waiting>

## Sources

- <ticket> - <what it settles>
- <design reference> - binding / non-binding - user: "<their words>"
- <third-party behaviour relied on> - verified by <sandbox YYYY-MM-DD / test / production YYYY-MM-DD / doc link / vendor quote>
`````
