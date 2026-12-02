---
name: sail
description: 'Takes one change, from a ticket or a plain request, to an open draft PR: size it, plan, build, validate (a fresh reviewer, code-review, the-judge, one verifier that refutes the judge), then open the PR. Runs tlc-spec-lean for plan/build/review and the-judge for the last review pass; adds goal restatement, lean-code principles and evidence-labelled replies. Use when the user says "sail", "/ship:sail", "take this ticket to a PR", "build this and open a PR", "plan, build, validate and open the PR", or hands over a ticket or a feature/fix request to deliver end to end in an existing repo. Do NOT use for reviewing someone else''s PR (use the-judge), for babysitting an open PR, for a design doc, or for a throwaway prototype or a brand-new project that will not end in a PR.'
---

# Sail

One change, from a ticket or a plain request, intake to draft PR. Sail owns the order of the stages and the stops; the stages themselves
belong to the skills it calls, so read them rather than re-deriving them here.

```
INTAKE → PLAN → BUILD → VALIDATE → PR
          stop                       stop before push
          (M/L)
```

## Stops

Sail runs on its own recommendations by default. It stops for the user only at:

1. **Plan approval, M/L only**: every product decision and the plan in one message, each decision
   with its recommendation, so "ok" approves all of it.
2. **Before `git push`** and opening the draft PR.
3. **Before writing to the tracker**: creating a follow-up ticket or editing an existing one.

Everywhere else, take the recommendation and keep going: the size, the base branch, reading a
handoff, an S or XS change's product decisions, each commit, each fix. Write each decision the user
did not make to `sail.md` as `assumed: <decision> - <why>` in the turn you make it, and list them at
the top of the final report.

Stop anyway, whatever the mode, when:

- the change needs a one-way door that the user has not approved in a plan: a migration, a change to
  a public API or a stored shape, deleting or rewriting data;
- the evidence rules out the change that was asked for;
- a test, build or lint command was red before the change;
- two fixes on the same premise have failed the same gate (`attack-the-premise.md`);
- a product decision is one where a wrong guess costs more than the question, for example two
  readings of the request that lead to different screens or different stored data.

**`careful`**: when the request says `careful`, or the project's `CLAUDE.md` or the user's memory asks
for it, every stop comes back: size and base at intake, the plan for S too, and each commit.

## Precedence

The project's `CLAUDE.md` and the user's memory win over Sail: PR title format, PR template, branch
names, commit style, review-bot comments, attribution lines. Sail wins over the defaults of the skills
it calls where it says so below (the-judge never posts; fixes from the passes after tlc-spec-lean's
review are allowed; for S, a product decision Sail takes on its recommendation is recorded as assumed
instead of asked, which replaces tlc-spec-lean's rule 1 there). tlc-spec-lean's own rules
hold everywhere else.

## Bundled skills

`tlc-spec-lean` and `the-judge` ship with this plugin, beside this file. Resolve `<skills>` as the
directory that holds this `SKILL.md`'s folder and read `<skills>/tlc-spec-lean/SKILL.md` and
`<skills>/the-judge/SKILL.md` by path when their stage comes. Use these copies even when the project
has its own: Sail was written against them, and another version may name its scripts or steps
differently.

| Skill | Used for |
| --- | --- |
| `<skills>/tlc-spec-lean` | plan, build, the walk, the fresh reviewer (`references/review.md`), `check_commit.py` |
| `<skills>/the-judge` | the last review pass, chat only |
| `/code-review` (built in) | correctness pass before the judge |

## Habits that hold in every stage

**Goal first.** Your first message on a change states, in your own words, the user's goal, the problem
behind it, and the smallest change you expect to meet it. Don't wait for confirmation. If the evidence
rules out the change that was asked for, show the evidence and stop. Write it as one sentence on
`sail.md`'s `goal:` line, and from then on quote that line, not your memory of it, at the top of every
subagent brief and of the final report: a subagent that doesn't know the goal optimises for its own
reading of the task, and a goal rebuilt after a compaction drifts.

**Lean code.** When one of these situations comes up, read its file in `references/principles/` (beside
this file) before acting. Each is short; the table names when, the file says what.

| Situation | File |
| --- | --- |
| choosing a data shape, or code that branches a lot | `model-the-domain.md` |
| sizing a diff, tempted to add a layer or an abstraction | `laziness-protocol.md` |
| sequencing an addition, refactor or rewrite | `subtract-before-you-add.md` |
| debugging, or a fix that adds a guard | `fix-root-causes.md` |
| writing, changing or keeping a test | `test-behavior-not-implementation.md` |
| wiring validation, error handling or a framework adapter | `boundary-discipline.md` |
| a second fix on the same premise has failed the same gate | `attack-the-premise.md` |
| about to call a step done or say something works | `prove-it-works.md` |

When a principle changed a decision, name it and the choice it changed, in the reply that reports that
decision. Cite only files you read in this session.

**No is an acceptable answer.** Asked whether to do something, invited to add scope, or shown an
approach, give your real judgment. Decline or push back when that is true; agreement is not the default.

**Evidence-labelled replies.** Short declarative sentences. A claim that a decision, a stop or the
final report rests on (it works, it is fixed, it is safe, this caused that) carries its evidence or its
label in the same sentence: measured (with the command or file:line), inferred, or guess. Progress
lines (`step 3 started`, `committed abc1234`) need none. Never hand the user a check you could run
yourself.

## 0. Intake

1. If the branch or request names a ticket, fetch it (the project's tracker tool) and any business
   rules the project's `CLAUDE.md` points to. With no ticket, the request is the source; name the
   feature folder after the change.
2. If `.specs/STATE.md` has a `## Handoff` for this feature, read it and say so.
3. Restate the goal (above).
4. Pick the size, with one line of why, and the base branch the PR will target. The base decides the
   diff every later stage reads: take it from the project's `CLAUDE.md`, else the ticket, else
   `gh repo view --json defaultBranchRef --jq .defaultBranchRef.name`. State both in the first message
   with how you got them, so a wrong one is corrected before any work rests on it, and record them as
   `assumed:`.

| Size | When | Plan artifact | Validate |
| --- | --- | --- | --- |
| **XS** | config, copy, a one-liner, no new branch of behaviour | none, the goal statement is the plan | project tests for touched files + `/code-review low` |
| **S** | roughly under 3 files, no one-way door | Sail's `request.md`, no `plan.md` (tlc-spec-lean's no-plan path) | full gate |
| **M/L** | anything bigger, or any one-way door | full `plan.md` | full gate |

Write `.specs/features/<feature>/sail.md` for every size, XS included, as soon as these are decided,
one `key: value` per line:

```
goal: <the goal, one sentence>
size: S
base: main
stage: intake
assumed: base main - CLAUDE.md names it
```

Rewrite the `stage:` line as each stage and each Validate step starts (for example
`stage: validate/4-judge`, `done` after the report). The chat does not survive a compaction; that file
and tlc-spec-lean's files do. On resume and at each stage change, run
`python3 <skills>/sail/scripts/sail_next.py` from the project root. It prints the goal, what the current
stage owes, the stage after it, and through Validate step 2 tlc-spec-lean's own next step. Follow it
over `check_commit.py`'s closing line, which stops at tlc-spec-lean's report while Sail still owes
Validate 3-8 and the PR. It exits 1 on a missing field or an unknown stage; fix `sail.md` first.

## 1. Plan (stop for M/L)

Run tlc-spec-lean's Plan phase as its references say (for S, its no-plan path), with these
additions:

- M/L: when tlc-spec-lean owes its break-the-plan round (a third-party write or a one-way door), run
  it before the stop, so the plan you present already carries its `**Break the plan:**` line. Then
  ask the product decisions and present the plan in the same message, each decision with its
  recommendation, and stop for approval. The user's reply goes verbatim under the plan's
  `## Answers`, and the `**Approved**:` line quotes their words, as tlc-spec-lean's rules 1 and 7
  say; never fill either on your own.
- S: tlc-spec-lean keeps no file for a change without a plan, so Sail keeps one:
  `.specs/features/<feature>/request.md` holds the user's request verbatim, saved before anything
  else, then each product decision as `assumed: <decision> - <recommendation and why>`, not as an
  answer from the user, then the `**Walked:**`, `**Review:**` and `**Fix pass:**` lines in
  tlc-spec-lean's formats. The reviewer gets the request and those decisions from this file, so it
  sees which calls were the user's and which were yours. A third-party behaviour the change relies
  on is verified (a sandbox, a test, the vendor's docs) or it is a stop: tlc-spec-lean never lets it
  be assumed.

- In the plan, name the data shape and its organising structure before the path.
- When a question is a fact you could observe by running something (behaviour, output, layout), run a
  throwaway sketch and let the result answer it. Only product or preference calls are decisions, as
  above.
  When the change maps another service's response to something the user sees, read what that service
  actually returns at that moment before writing the branch.
- Propose the trimmed test list with the plan, before writing any test: one test may settle several
  criteria that share a setup.

XS skips this phase.

## 2. Build

Run tlc-spec-lean's Build phase, committing each slice without asking (its rule 6: an approved plan,
or for S the recorded request, authorises local commits). Before each commit, strip comments that
restate the code: keep only a non-obvious why.

The build is not done until the change has run live: each screen used and each route the change adds
or changes probed as an allowed and a refused caller, on the `**Walked:**` line (tlc-spec-lean's rule
8 and `references/build.md`). Start the app the way the project's `CLAUDE.md` says; if it cannot start,
hand the user the steps and the exact requests and say so on the line. `check_commit.py` names what the
feature still owes after each commit.

## 3. Validate

**XS:** run the project's tests for the touched files, plus the shared-output search in step 1 below
if the change touches shared code, then `/code-review low` (chat only). If the
change reaches a screen or a route, look at it in the running app or send it one request, and say
what came back; no file, no gate. Fix real bugs, then go to PR. The review bot on the PR is the
backstop.

**S, M/L:** in this order, each step on the code the previous one left.

0. Rebase onto the base branch and bring the test environment up to date with it (dependencies,
   schema). Every later step runs on that `HEAD`; a rebase after them makes their results stale.
   The walk ran before the rebase: if the rebase resolved a conflict or brought in changes to a
   screen, route or shared code the walk went through, walk or probe that part again and add it to
   `**Walked:**`; otherwise write `predates rebase onto <base> at <hash>, nothing it touched changed`
   on that line.
1. If the diff changes something many callers share (an error handler, a serializer, middleware, a
   response shape), search the whole test suite for what callers observe (an error code, a field name,
   a message) and run every file that matches. The plan's tests cover only what the plan named.
2. tlc-spec-lean's Review, exactly as `references/review.md` says: `**Walked:**` written, the
   `**Review:**` line, then a fresh sub-agent with its fixed prompt. Add nothing to that prompt, not the
   goal and not your notes; its independence is the point. Then its one fix pass and the `**Fix pass:**`
   line, and its commit.
3. `/code-review medium <branch>`, no `--comment`, no `--fix`. Use `high` only for money, auth,
   migrations or data. The tree is clean by now, so its default target, the current diff, may be
   empty: name the branch, and check that the files it reviewed match
   `git diff --stat <base>...HEAD`. Fix real bugs, in commits.
4. `the-judge` over the local branch, chat only. There is no PR yet: replace its Step 0 `gh` calls with
   `git diff <base>...HEAD` and treat it as round 1. In its Step 1, run the bypass scan as
   `git diff <base>...HEAD | python3 <skills>/the-judge/scripts/scan_bypasses.py`; its `scripts/`
   path is relative to the-judge's folder, not the project. Write its summary and findings in the
   chat only, with no `findings.json` in the repo, and skip its Gate and Post steps. Its findings
   never go on any PR, not even later; it is the user's private check.
5. One `ship:verifier` subagent at the same `HEAD`, no other subagents. Its brief is this template
   and nothing else: no summary of the build, no judge reasoning, no hint of where to look.

   ```
   Goal: <sail.md's goal: line, verbatim>
   Feature: .specs/features/<feature>/   Repo: <path>   Diff: <base>...<HEAD short hash>
   Judge findings:
   | ID | claim | file:line |
   | J1 | <the claim in one sentence> | <where> |
   ```
6. Spot-check any new evidence the verifier cites, then fix what it CONFIRMED and what it found, in
   commits. Report the judge result and the verifier's verdict table together.
7. If a fix in steps 3-6 changed behaviour, run the project's tests for the touched files and walk or
   probe again what it touched, adding to `**Walked:**`, then one more verifier round scoped to the new
   commits. Two rounds at most, unless a remaining gap can reach a user; a surviving mutant on a path no
   user reaches is a note, not a failure. tlc-spec-lean's review is not sent again.
8. The repo's own test, build and lint commands pass at `HEAD`, and the last `check_commit.py` names
   only the report for the feature. A red command goes right after the goal in the final report,
   before anything else.

If the change is security work and the project defines a security gate skill, run it after step 8;
its NO-GO stops the PR.

## 4. PR (stop before push)

Ask before `git push`, in one message with what the user needs to decide it: the Validate results,
the `assumed:` list from `sail.md`, and the follow-ups you would raise in the tracker, so one answer
covers the push and the tickets. Then:

- Open the PR **as a draft** against the base from intake, title and body per the project's convention
  and PR template. Fill the template; leave out empty sections and any generated-by footer.
- Assign the user (`--assignee @me`). If the project's `CLAUDE.md` or the user's memory names a
  review-bot trigger comment, post it; otherwise skip this step.
- The Testing section is click-through steps for the reviewing developer, not a list of automated tests.
  Write it from `**Walked:**`: the same steps and requests, with what the reviewer should see.

List follow-ups (out-of-scope findings, residual risks) in the final report. Raise them in the tracker
only after the user agrees, and never add scope to a ticket that is already in review, test or done:
use an open ticket or a new one.

Then write a `## Handoff` into `.specs/STATE.md` (PR state, pending reviews, flaky tests, next step).

## Final report

Open with the goal, then the decisions you made for the user: each `assumed:` line from `sail.md`,
one line each. Then: what changed, the size and why, what ran live (walked, probed, or handed to
the user), the commands' result at `HEAD`, the reviewer's verdict and what its fix pass changed, the
judge and verifier verdicts (what was fixed, what was refuted),
the principles that changed a decision, open decisions, and the PR link. Every claim labelled.
