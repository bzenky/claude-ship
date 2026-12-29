---
name: sail
description: 'Takes one change, from a ticket or a plain request, to a draft PR that is ready to mark ready: size it, plan, build, validate (a fresh reviewer, code-review, the-judge, one verifier that refutes the judge), open the PR, then dock it (answer review comments and failing checks until the review bot and CI are green). Plans with EARS criteria a human approves, builds slice by slice with a live walk of every screen and route, and runs the-judge for the last review pass; adds goal restatement, lean-code principles and evidence-labelled replies. Use when the user says "sail", "/ship:sail", "take this ticket to a PR", "build this and open a PR", "plan, build, validate and open the PR", hands over a ticket or a feature/fix request to deliver end to end in an existing repo, or resumes a Sail run whose PR is open. Do NOT use for reviewing someone else''s PR (use the-judge), for babysitting a PR no Sail run opened, for a design doc, or for a throwaway prototype or a brand-new project that will not end in a PR.'
---

# Sail

One change, from a ticket or a plain request, intake to a draft PR ready to mark ready. The budget
goes into what decides most of the result: one plan a human approves, the change used live, and
readers who did not write the code. Each stage's detail is in its reference; read it when the stage
comes.

```
INTAKE → PLAN → BUILD → VALIDATE → PR → DOCK
          stop                       stop before    stop before
          (M/L)                      first push     mark ready
```

## Stops

Sail runs on its own recommendations by default. It stops for the user only at:

1. **Plan approval, M/L only**: every product decision and the plan in one message, each decision
   with its recommendation, so "ok" approves all of it.
2. **Before the first `git push`** and opening the draft PR. Later pushes to the same PR while it is
   a draft don't stop.
3. **Before writing to the tracker**: creating a follow-up ticket or editing an existing one.
4. **Before marking the PR ready for review**, and before every push once it is ready: a push to a
   ready PR usually runs the full CI suite and notifies reviewers. One exception: a request to resolve
   conflicts or update the branch covers pushing the merge itself. Any other commit, a fix the merge
   turned up included, is asked first. `push_hook.py` refuses such a push once; repeat it only when the
   user approved those commits.

Everywhere else, take the recommendation and keep going: the size, the base branch, reading a
handoff, an S or XS change's product decisions, each commit, each fix, each push to the draft. Write each decision the user
did not make as `assumed: <decision> - <why>` in the turn you make it: in `sail.md`, except an S
change's product decisions, which go in `request.md` (see Plan) and only there. `sail_next.py`
lists both files' `assumed:` lines; that list goes at the top of the final report. A finding you fixed
is not a decision: it gets a `fixed:` line instead (follow-ups rule, below).

Stop anyway, whatever the mode, when:

- the change needs a one-way door that the user has not approved in a plan: a migration, a change to
  a public API or a stored shape, deleting or rewriting data. Writing a new key, or a new format for a
  value, into stored data (a file, a table, a cache, a message) is a stored-shape change even when it
  is additive and old code ignores it: once data is written, the format changes only by migrating it;
- the evidence rules out the change that was asked for;
- the ticket or request is not ready to build from (Intake step 2);
- the change would ship as more than one PR, or stack on another open PR's branch instead of the
  base. One ticket is one PR. A split is asked as its own question, with what it costs (a branch
  rebuilt, gates and evidence run twice) and what it buys. It is never an `assumed:` line and never
  part of the decisions a plan's "ok" approves;
- a test, build or lint command was red before the change;
- two fixes on the same premise have failed the same gate (`attack-the-premise.md`);
- a product decision is one where a wrong guess costs more than the question, for example two
  readings of the request that lead to different screens or different stored data.

**`careful`**: when the request says `careful`, or the project's `CLAUDE.md` or the user's memory asks
for it, every stop comes back: every readiness gap, size and base at intake, the plan for S too, each commit and each push.

## Precedence

The project's `CLAUDE.md` and the user's memory win over Sail: PR title format, PR template, branch
names, commit style, attribution lines, test budgets, and the review bot: its trigger comment, its re-trigger
comment, how to answer and resolve its threads, and the signal that it is done (a score, a reaction, an
approval). With no review bot named, Sail skips the bot steps in Dock. Sail wins over the-judge's
defaults where it says so below: the-judge never posts.

## Rules

These hold in every stage, even when no reference is read.

1. **Every product decision is the user's or an `assumed:` line, never silent.** M/L asks them at
   the plan stop; S and XS take the recommendation and record it. A third-party behaviour the change
   relies on is verified (a sandbox, a test, the vendor's docs or the vendor in writing) or it is a
   stop. The user's approval goes on the plan as `**Approved**: <date> - user: "<their words>"`,
   never one they did not give.
2. **Rules run where the repo's tests reach.** What changes an outcome - filtering, searching,
   sorting and counting included - lives in a layer the tests cover, and each rule has a test that
   fails if the rule is wrong. Tests assert what the criteria say, not what the code happens to do.
3. **One slice at a time, each committed** before the next, naming the slice and the criteria it
   closes. An uncommitted change is not delivered. An approved plan, or for S the recorded request,
   authorises local commits; pushes follow the stops above.
4. **What a person or a caller reaches is used live before Validate.** A screen is opened and used;
   each route is probed as a caller it allows and one it refuses, on the running app with its real
   config, auth and data. Both go on the `**Walked:**` line.
5. **Reviewers never wrote the code**: the fresh reviewer, code-review, the judge and the verifier
   each run in a new sub-agent with a fixed brief, and nothing of the author's reasoning is added to
   it. Never a fork: a fork inherits the conversation that wrote the code. With no sub-agent
   available, run the brief in a new session or give it to the user, and say which; never in the
   thread that wrote the code.
6. **The files hold the run; the chat does not survive a compaction.** `sail.md`, `plan.md` or
   `request.md`, and `.specs/STATE.md` hold every answer, decision and run line in the turn it
   happens. After a compaction or in a new session, re-read this file and the current stage's
   reference, run `sail_next.py`, and reconcile with git: the commits are fact, a note is intent.
7. **From Validate on, every message that ends a turn opens with the status line**, before anything
   else, the final report included: `<stage> · <PR url, or no PR yet> · next: <one action> - <me or
   you>`. Once a PR is open, the PR part reads `<PR url> (body current)` or `<PR url> (body updated)`:
   before writing it, hold the PR's title and body against this turn's pushes, decisions, answers and
   check results, and update them first when they no longer hold. `sail_next.py` prints it with the
   stage and PR filled in. The user runs other work in parallel and reads this line first.

## References and bundled skill

Resolve `<sail-dir>` as the directory that holds this `SKILL.md`, and `<skills>` as its parent.

| Path | Used for |
| --- | --- |
| `<sail-dir>/references/plan.md` | the M/L plan: problem, criteria, shape, doors, the break round, the template |
| `<sail-dir>/references/build.md` | slices, tests, the walk, commits |
| `<sail-dir>/references/review.md` | the fresh reviewer's fixed prompt and its one fix pass (M/L) |
| `<sail-dir>/scripts/` | `sail_next.py`, `validate_plan.py`, `selftest.py` (after editing a script) |
| `<skills>/the-judge` | the last review pass, chat only; use this bundled copy even when the project has its own |
| `/code-review` (built in) | correctness pass before the judge |

## Decisions

`.specs/STATE.md` `## Decisions` holds the choices a later change has to conform to: a convention, an
API pattern, a change to code other modules share, a one-way door that reaches past this change.
Write `| AD-NNN | <decision> | <rationale> | active | <date> |` when the choice is made, edit only that
section's body, and supersede rather than rewrite (`superseded by AD-NNN`). Where the repo keeps ADRs
or a decision log, use that instead. Every `active` entry constrains the plan.

## Habits that hold in every stage

**Goal first.** Your first message on a change states, in your own words, the user's goal, the problem
behind it, and the smallest change you expect to meet it. Don't wait for confirmation. If the evidence
rules out the change that was asked for, show the evidence and stop. Write it as one sentence on
`sail.md`'s `goal:` line, and from then on quote that line, not your memory of it, at the top of every
subagent brief and, right after the status line, of the final report: a subagent that doesn't know the goal optimises for its own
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
| writing a job, consumer, webhook handler, migration or command that can be retried, rerun or stop halfway | `make-operations-idempotent.md` |
| a wrapper, pass-through or adapter with one caller, or state a reader has to track across functions | `minimize-reader-load.md` |

When a principle changed a decision, name it and the choice it changed, in the reply that reports that
decision. Cite only files you read in this session.

**Follow-ups are the exception.** Every finding is fixed in this PR, in its own commit, recorded as
`fixed: <finding> - <size>, <files>` in `sail.md`, which the report only counts. That covers any pass, a reviewer's note,
a nit the judge or verifier left, and a review comment. A finding becomes a follow-up only when one
of these holds:

- (a) the fix is bigger than S;
- (b) another open ticket owns it;
- (c) it is outside what the change touches: not in a file the diff touches, not in code the changed
  behaviour runs through (a component, helper or handler the changed screen, route or job calls),
  and not another copy of the defect the request fixes. An XS or S fix in code the changed behaviour
  runs through is fixed here, even when its file is not in the diff yet.

A fix that needs a one-way door is a stop, not a follow-up. "Pre-existing", "outside the ticket",
"a nit" or "kept as a note" never keeps a finding out on its own: the reader of the PR sees the
component, not the blame, and a reviewer will ask for the fix anyway. A finding that needs a product
call never stays out silently: when a wrong guess is cheap to undo, take the recommendation as an
`assumed:` line and fix it (M/L asks it in the push question); when it is not, ask it, and only the
user's answer keeps it out, as a note that names them. A finding you judge wrong is refuted with its
evidence, not deferred.
Write each follow-up in `sail.md` as `follow-up: <finding> - <size>, <files> - risk <low|medium|high>:
<what could break> - <a, b or c: why>`. Wherever you show one, show all of that and offer "fix it here"
next to "raise a ticket", with the one you recommend, so the user never has to ask how big or how risky
it is. When they choose here, new scope goes through `## Scope amendment`; anything else is fixed as a
finding, and its line becomes `fixed:`. Raise it in the tracker only after the user agrees. The fresh reviewer's notes count as findings: its one fix pass leaves
them alone, so fix them after that pass is committed, with the findings of Validate steps 3-6.

**No is an acceptable answer.** Asked whether to do something, invited to add scope, or shown an
approach, give your real judgment. Decline or push back when that is true; agreement is not the default.

**Evidence-labelled replies.** Short declarative sentences. A claim that a decision, a stop or the
final report rests on (it works, it is fixed, it is safe, this caused that) carries its evidence or its
label in the same sentence: measured (with the command or file:line), inferred, or guess. Progress
lines (`step 3 started`, `committed abc1234`) need none. Never hand the user a check you could run
yourself. Commit messages and the PR body make claims too: they state only what the evidence shows,
and say what the change does, not a cause or an impact no one measured.

## 0. Intake

1. If the branch or request names a ticket, fetch it (the project's tracker tool) with its comments,
   its linked issues, and the titles and statuses of the other tickets under the same parent, plus any
   business rules the project's `CLAUDE.md` points to. Comments often change the scope the
   description states; a sibling ticket may already own part of the change. When the parent holds
   many tickets, search them for the change's key terms instead of listing them all. Say which of these
   changed what you will build. With no ticket, the request is the source; name the feature folder
   after the change.
2. Check that the source is ready to build from. Name the ticket key and title in your first message,
   so a wrong number is caught before any work rests on it. Then check the ticket or request, comments
   included, for:
   - **done is defined**: acceptance criteria, or a description concrete enough to derive a check from;
   - **one story**: the comments don't contradict the description, or each other, on what to build;
   - **still open and unowned**: the ticket isn't closed, and no sibling or linked ticket owns or has
     already shipped the change;
   - **references resolve**: the screens, fields, endpoints or files it names exist (one search each).

   A gap the code or the project's docs answer is no gap. A gap with one reasonable reading, where a
   wrong guess costs a small rework, is taken on that reading and recorded as `assumed:`. Any other gap
   is a stop: ask every question in one message, each with the reading you recommend and what changes
   if it is wrong, and plan nothing until the answers come. Before drafting a question for anyone but
   the user (a product owner, the ticket's author), check that the ticket's comments, its linked and
   sibling tickets, the plan's `## Answers` and `STATE.md` leave it open. If they answer it, take
   their answer and cite it. The question goes to the user, who decides whether to send it on.
3. If `.specs/STATE.md` has a `## Handoff` for this feature, read it and say so.
4. Restate the goal (above).
5. Pick the size, with one line of why, and the base branch the PR will target. The base decides the
   diff every later stage reads: take it from the project's `CLAUDE.md`, else the ticket, else
   `gh repo view --json defaultBranchRef --jq .defaultBranchRef.name`. State both in the first message
   with how you got them, so a wrong one is corrected before any work rests on it, and record them as
   `assumed:`.

| Size | When | Plan artifact | Validate |
| --- | --- | --- | --- |
| **XS** | config, copy, a one-liner, no new branch of behaviour | none, the goal statement is the plan | project tests for touched files + `/code-review low` |
| **S** | roughly under 3 files, no one-way door | `request.md`, no `plan.md` | full gate without the fresh reviewer |
| **M/L** | anything bigger, or any one-way door, a new stored key included | full `plan.md` | full gate |

Write `.specs/features/<feature>/sail.md` for every size, XS included, as soon as these are decided,
one `key: value` per line:

```
goal: <the goal, one sentence>
size: S
base: main
stage: intake
assumed: base main - CLAUDE.md names it
```

Move the run as each stage and each Validate step starts with
`python3 <sail-dir>/scripts/sail_next.py --stage <stage>` from the project root (for example
`--stage validate/4-judge`; add `--feature <name>` when more than one run is open). Never edit the
`stage:` line by hand, and never silence the command's output: it rewrites the line, prints what the
new stage owes, and refuses a stage the size does not have or a move that skips one. Move one stage
at a time, including a conditional step such as `validate/1-shared`: enter it, then decide there
whether it applies. Moving back for a re-round and `--stage done` to end the run are always allowed.
A run whose PR was merged or closed moves to `done` by itself, here or in the Stop hook, once per PR.
On resume, run `sail_next.py` without `--stage`. Both forms print the goal, what the current stage
owes, the stage after it, the gates, every `assumed:` line from `sail.md` and `request.md`, and from
build through the fresh review the walk, review or fix pass the run lines still owe. It exits 1 on a
missing field or an unknown stage, and 2 when `--stage` cannot be applied; fix `sail.md` first.

## 1. Plan (stop for M/L)

- **M/L**: write `plan.md` as `references/plan.md` says and run `validate_plan.py <feature>`. Run
  the break round before the stop, so the plan you present carries its `**Break the plan:**` line. Then ask the product decisions and what
  must never happen in the same message as the plan, each with its recommendation, and stop for
  approval. Replies go verbatim under `## Answers`; the `**Approved**:` line quotes the user's words.
  Never fill either on your own.
- **S**: `.specs/features/<feature>/request.md` holds the user's request verbatim, saved before
  anything else, then each product decision as `assumed: <decision> - <recommendation and why>`, then
  the `**Walked:**` line. Each third-party behaviour the change relies on is verified or it is a stop.
- In both: name the data shape and its organising structure before the path. When a question is a
  fact you could observe by running something (behaviour, output, layout), run a throwaway sketch and
  let the result answer it; only product or preference calls are decisions. When the change maps
  another service's response to something the user sees, read what that service actually returns at
  that moment before writing the branch.
- Propose the trimmed test list with the plan, before writing any test: one test may settle several
  criteria that share a setup.

XS skips this phase.

## 2. Build

Build as `references/build.md` says, committing each slice without asking (rule 3). Before each commit,
strip comments that restate the code: keep only a non-obvious why.

The build is not done until the change has run live (rule 4) and the `**Walked:**` line says what
came back. Start the app the way the project's `CLAUDE.md` says; if it cannot start, hand the user
the steps and the exact requests and say so on the line.

## 3. Validate

**XS:** run the project's tests for the touched files, plus the shared-output search in step 1 below
if the change touches shared code, then `/code-review low` in a new sub-agent with step 3's brief
(chat only). If the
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
2. M/L only: the fresh review, exactly as `references/review.md` says: the `**Review:**` line, then
   a fresh sub-agent with its fixed prompt. Add nothing to that prompt, not the goal and not your
   notes; its independence is the point. Then its one fix pass, the `**Fix pass:**` line, and its
   commit. S has no fresh reviewer: the judge's brief carries `request.md` as the spec instead (step 4).
3. `/code-review medium <branch>` in a new sub-agent (rule 5). Use `high` only for money, auth,
   migrations or data. The tree is clean by now, so its default target, the current diff, may be
   empty: the brief names the branch. Its brief is this template and nothing else:

   ```
   Goal: <sail.md's goal: line, verbatim>
   Repo: <path>   Branch: <branch>   Base: <base>
   Run `/code-review medium <branch>` with no `--comment` and no `--fix`, and edit nothing.
   Check that the files it reviewed match `git diff --stat <base>...HEAD`, and say if they don't.
   Return only the findings: severity, claim, file:line, evidence.
   ```

   Fix real bugs, in commits.
4. `the-judge` over the local branch, in one new sub-agent (rule 5), so its file reads stay out of
   the main context and none of the build's reasoning reaches it.
   The subagent reads `<skills>/the-judge/SKILL.md` by path, edits nothing, spawns no subagents (it
   runs the-judge's Step 3 passes one after another, as the-judge allows), and returns only the summary and the findings table (ID, severity, claim, file:line, evidence). Its
   brief, after the goal line, carries these overrides: there is no PR yet, so replace Step 0's `gh`
   calls with `git diff <base>...HEAD` and treat it as round 1; in Step 1 run the bypass scan as
   `git diff <base>...HEAD | python3 <skills>/the-judge/scripts/scan_bypasses.py` (the path is
   relative to the-judge's folder, not the project); write no `findings.json`; skip the Gate and Post
   steps. For S, the brief also names `.specs/features/<feature>/request.md` as the spec: check each
   sentence of the request and each `assumed:` decision against the diff. Show the returned findings in the chat. They never go on any PR, not even later; it is the
   user's private check. Without subagents, follow rule 5's fallback with the same brief.
5. One `ship:verifier` subagent at the same `HEAD`. Its brief is this template
   and nothing else: no summary of the build, no judge reasoning, no hint of where to look.

   ```
   Goal: <sail.md's goal: line, verbatim>
   Feature: .specs/features/<feature>/   Repo: <path>   Diff: <base>...<HEAD short hash>
   Judge findings:
   | ID | claim | file:line |
   | J1 | <the claim in one sentence> | <where> |
   ```
6. Spot-check any new evidence the verifier cites, then fix what it CONFIRMED and what it found, in
   commits. A note that a test cannot observe what its name claims (the harness stubs or leaves out
   the thing) is a finding: rename the test or make it observe the thing. Report the judge result and
   the verifier's verdict table together.
7. If a fix in steps 3-6 changed behaviour, run the project's tests for the touched files and walk or
   probe again what it touched, adding to `**Walked:**`, then one more verifier round scoped to the new
   commits. The fix's own red check (references/build.md, Tests) is the only mutation you run; the
   verifier round mutates the rest. Two rounds at most, unless a remaining gap can reach a user; a surviving mutant on a path no
   user reaches is a note, not a failure. The fresh review is not sent again.
8. The repo's own test, build and lint commands pass at `HEAD`, and the tree is clean. A red command
   goes right after the goal in the final report, before anything else. When the full suite fails
   outside the diff, check those failures on the base once per base commit and keep the list in
   `.specs/STATE.md` under `## Known failures` (`<base> <hash>: <test file> ...`, with `flaky <n>/5`
   for a test that flips, references/build.md). A later run on the same base commit compares against
   that list instead of running the base again.

**Project gates.** The project's `CLAUDE.md` or the user's memory may name gates of its own, each with
when it applies. Run each one that applies after step 8; a failing verdict stops the PR. Decide it from
the diff as it stands, not from the plan: a change that came in later can still owe one.

**Project steps before ready.** The project's `CLAUDE.md` or the user's memory may name steps to run
before a PR is marked ready. They may apply only to
some releases, labels or bases; check which ones apply to this change at intake and record each as
`assumed:`. Each one that applies is a gate, and it runs in Dock before the "mark it ready?" stop.

**Gate checklist.** Keep one line per gate in `sail.md` as `gate: <name> - <ran|skipped|red> - found
<n> - <result or why skipped>`, written when the gate finishes. The names are fixed, so runs can be
compared: `plan-break` and `fresh-review` (M/L), `tests` (touched files), `walk`, `shared-output`,
`code-review`, `judge`, `verifier`, `repo-commands`, and `project/<name>` for each gate or step the
project names. A second run of a gate keeps the name and puts what it covered in parentheses:
`gate: verifier (round 2) - ran - found 1 - ...`. A gate that did not apply still gets its line, as
`skipped` with why. XS owes `tests` and `code-review`. `found` counts what that gate turned up that led
to a change - a fix, a criterion, a question - not notes or refuted claims, so later runs show which
gates earn their cost. A push, a CI result, a review or a merge is not a gate: write it as
`event: <what happened>`. `sail_next.py` warns about any other name and, from the PR stage on, about a
gate with no line. The push question, the "mark it ready?" question and the final report show this list
as it is in the file, so the user never has to ask whether a gate ran.

## 4. PR (stop before the first push)

Ask before the first `git push`, in one message with what the user needs to decide it: the gate
checklist, the `assumed:` list `sail_next.py` prints (from `sail.md` and `request.md`), and the follow-ups you would raise in the tracker, so
one answer covers the push and the tickets. Then:

- Open the PR **as a draft** against the base from intake, title and body per the project's convention
  and PR template. Fill the template; leave out empty sections and any generated-by footer.
- Assign the user (`--assignee @me`). If the project's `CLAUDE.md` or the user's memory names a
  review-bot trigger comment, post it; otherwise skip this step.
- The Testing section is click-through steps for the reviewing developer, not a list of automated tests.
  Write it from `**Walked:**`: the same steps and requests, with what the reviewer should see.
- Code the diff deletes that talked to a third party or looked like glue gets one line in the
  template's notes section: why it existed (the commit that added it) and the evidence that it is no
  longer needed (references/build.md, Code).
- Every known defect or edge case the run left as it is goes in the notes section, one line each with
  the reason and who decided: a plan's Out of scope line, an `## Answers` choice to keep today's
  behaviour, an `assumed:` line, a refuted or deferred finding. A reviewer who finds it on their own
  reads it as a miss. The notes record what was decided, never a way out of a fix: a finding the
  follow-ups rule says to fix in this PR is fixed before the PR opens, not listed here.
- Each claim in the body (a rule, a scenario marked as covered or green) reaches only as far as the
  criteria and the tests behind it. Before opening, and on each later body update, read every claim
  against them and narrow any that says more.

List follow-ups (out-of-scope findings, residual risks) in the final report. Raise them in the tracker
only after the user agrees, and never add scope to a ticket that is already in review, test or done:
use an open ticket or a new one.

Write the PR's URL to `sail.md` as `pr: <url>` and nothing else on that line, then a `## Handoff` into `.specs/STATE.md` (PR
state, pending reviews, flaky tests, next step), and give the final report.

## 5. Dock (stop before mark ready)

The PR is open as a draft; Dock takes it to the point where the user only has to say "mark it ready".
Run `sail_next.py --stage dock`. Watch the PR with the host's PR watch tool if there is one; without one, tell the
user Dock resumes when they say the PR changed, and end the turn. Never poll in a loop.

On each change to the PR, run `sail_next.py` first: it re-reads the run after a compaction and prints
the status line (rule 7) this turn opens with. Then:

- **A review comment, from the bot or a person.** Read the whole thread and the code it points to.
  Valid: fix it in a commit (the follow-ups rule decides whether it belongs in this PR) and answer or
  resolve the thread as the project's review-bot convention says. Not valid: reply with the evidence,
  in the user's voice as their memory describes it. A comment from a person that asks for a product
  or scope decision is a stop, not a fix.
- **A failing check.** Read its log. Caused by the diff: fix it. Not caused by the diff: re-run it once
  and say it looked flaky; red again, stop and report.
- **The base moved or conflicts.** Update the branch the way the project merges (rebase or merge),
  then run the tests for the touched files. On a ready PR, push the merge alone; a fix it needs that
  changes behaviour waits for the user's yes.
- **After a fix that changed behaviour**, run the tests for the touched files and walk or probe again
  what it touched, adding to `**Walked:**`, then one `ship:verifier` round scoped to the new commits,
  as in Validate step 7, so the verified range ends at the commit you push. These rounds answer new
  comments, so they do not count toward Validate's two. Write each as a `gate: verifier (dock <n>)` line. A fix bigger
  than S, or one that opens a one-way door, is a stop.
- **New scope is not a Dock fix.** Work that adds a criterion the goal does not state, or reaches a
  screen, route or job the diff did not touch, is a scope amendment even when the user approves it
  here and it is XS: leave Dock and follow `## Scope amendment` below. The loop above is only for
  fixes inside the scope the goal already states.

Then push (no stop while the PR is a draft), re-trigger the review bot as the project says, and update
the Handoff. Update the PR's title and body whenever what they say is no longer true: after a push,
and also after a decision, a resolved conflict or a scope amendment that came with no push.

Stop and ask "mark it ready?", with the gate checklist in the same message, when the review bot gives its done signal, every check is green at
`HEAD`, the project's steps before ready that apply have run, and no review thread is waiting on an
answer. With no review bot, green checks and no open
thread are enough. Never mark the PR ready yourself. Once the user marks it or says to, every
further push is a stop, except a merge of the base they asked for (Stops, 4). When the PR is merged or
closed, or the user ends the run, run `sail_next.py --stage done` before anything else in that turn.

## Scope amendment

When the scope grows after the plan was approved (new criteria, another ticket's work or a planned
second PR folded in, a review comment that asks for more), the run goes back. Write
`amendment: <n> - <new scope> - user: "<their words>"` in `sail.md` in the turn the scope grows; until
the run moves back, `sail_next.py` fails its report and refuses every other move, and the hooks refuse
to end the turn once and to push at all. Each amendment goes back on its own, the second and third
included; tests and a verifier round in Dock don't replace it. M/L: `--stage plan`,
the new criteria and their questions, and the user's approval. S: `--stage build` with the new
`assumed:` lines in `request.md`. In both, rewrite `sail.md`'s `goal:` line to cover the new scope
before any brief quotes it. Then every stage runs again from there, scoped to the new commits:
the walk for any new screen or route, the gates of Validate, the project's own gates and its
steps before ready, decided again for the diff as it now stands. Evidence recorded before the
amendment that no longer shows what the PR does is recorded again.

## Final report

Give it when the draft PR opens, and again, shorter, at the Dock stop.

Open with the status line (rule 7), then the goal, then any `red` gate, then the decisions you made for the user: each `assumed:`
line `sail_next.py` lists from `sail.md` and `request.md`, one line each, then the rest of the gate checklist. Then: what changed, how many findings were fixed in the PR, the size and why, what ran live (walked,
probed, or handed to the user), for M/L the fresh reviewer's verdict and what its fix pass changed, the judge and
verifier verdicts (what was fixed, what was refuted), the principles that changed a decision, open
decisions, follow-ups with their size, files and risk, and the PR link. In the Dock report: the review comments and
how each was answered, the checks, and what is left before "ready". Every claim labelled.
