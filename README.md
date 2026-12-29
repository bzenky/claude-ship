<p align="center"><img src=".claude-plugin/icon.png" width="128" alt="ship icon"></p>

# ship

A Claude Code plugin that takes one change, from a ticket or a plain request, to a draft pull request ready to mark ready, with
stops where a human has to decide and an independent check before anything is called done.

> **An experiment.** `ship` started as my test of merging two skills I already rely on, tlc-spec-lean
> (plan, build, a fresh reviewer) and the-judge (evidence-first review), into one flow. Since 0.14.0
> sail's plan, build and review stages are its own, written from what held up in real runs. It is guided by principles
> borrowed from pstack's poteto-mode (goal first, lean code, prove it works, evidence-labelled
> replies). I think they connect well and fit how I work day to day. It is shaped by that work, not
> meant as a general tool, and it changes as I learn what holds up. Credit goes to their authors;
> see [Credits](#credits).

```
INTAKE → PLAN → BUILD → VALIDATE → PR → DOCK
          stop                       stop before    stop before
          (M/L)                      first push     mark ready
```

## What's inside

| Component | Invoke | What it does |
| --- | --- | --- |
| `sail` skill | `/ship:sail` | Runs the whole flow for one change |
| `the-judge` skill (bundled) | `/ship:the-judge` | Evidence-first code review that `sail` runs as its last review pass |
| `review` skill | `/ship:review` | Reviews a PR chat-only in its own worktree and state folder (plus the test isolation your profile sets up), so reviews in parallel threads don't collide; re-checks every finding before drafting and shows what it ran for each, lints drafts against your comment voice, posts exactly what you saw, then handles updates, replies, re-checks, resolves and approvals; repo specifics come from `.claude/review-profile.md` in the repo or `~/.claude/review-profiles/<repo>.md` |
| `verifier` agent | spawned by `sail` | Tries to refute the-judge's findings with evidence and mutations, then hunts the diff for missed blockers |

## How `sail` works

**Ready first.** At intake `sail` names the ticket key and title, then checks that the ticket says
what done looks like, that its comments agree with its description, that no other ticket owns the
change, and that what it names exists. A gap the code answers is no gap; one with a single cheap
reading becomes an `assumed:` line; anything else stops with the questions before any plan.

**Size first.** At intake `sail` recommends a size with one line of why, so small changes don't pay
for the full ceremony:

| Size | When | Plan | Validate |
| --- | --- | --- | --- |
| XS | config, copy, a one-liner | the goal statement | project tests for touched files + `/code-review low` in a fresh sub-agent |
| S | roughly under 3 files, no hard-to-reverse decision | the request and its assumed decisions in `request.md`, no plan | full gate without the fresh reviewer |
| M/L | anything bigger, or any one-way door: a migration, a public API, or a stored shape (a new optional key included) | full plan with criteria | full gate |

**Few stops.** `sail` takes its own recommendations and keeps going. It stops for you at plan
approval (M/L only), before the first push and draft PR, before it writes to the tracker, and before
the PR is marked ready (every push after that stops too, except a merge of the base you asked for). Later pushes to the draft don't stop. Every call it
makes for you is recorded as an `assumed:` line (in `sail.md`, or in `request.md` for an S change's
product decisions), shown with the push question, and listed
at the top of the final report. It still stops on a one-way door you didn't approve, evidence against
the request, a ticket that isn't ready, a command that was red before the change, two failed fixes on the same premise,
or a change that would ship as more than one PR. Say `careful` in the request to bring every stop back.

**The plan is attacked before you read it.** For M/L, a fresh sub-agent tries to break the plan
(harm to a user, data lost, the request not delivered) before the approval stop; what it finds changes
the plan or becomes a question.

**The full gate**, in order, each step on the code the previous one left. Every review pass runs in
a fresh sub-agent, never a fork of the session that wrote the code, so the author's reasoning can't
steer it:

0. Rebase onto the base branch. The change has run live during the build: each screen opened and
   used, and each added or changed route probed against the local app as an allowed and a refused
   caller, on the `**Walked:**` line.
1. Tests that observe shared output run when the diff changes something many callers share.
2. M/L: a fresh sub-agent reviews the build against the request and the user's answers, then one fix pass.
3. `/code-review medium` for correctness bugs, in a fresh sub-agent (`high` for money, auth, migrations, data).
4. `the-judge` over the local branch in a fresh sub-agent, results in chat only, never posted.
5. One `ship:verifier` subagent refutes the judge's findings and hunts for missed blockers. It owns
   the mutation checks: during the build, the author only watches each regression test fail without its
   fix, so no rule is mutated twice.
6. Fixes, then at most one more scoped verifier round; the repo's test, build and lint commands pass.
7. Any gates your `CLAUDE.md` or memory names, when the diff as it stands needs them, and any steps
   they name before a PR is marked ready, for the releases they apply to.

A test that flips on the same code gets five runs, then goes on the known-failures list as flaky
(or is fixed, when the base is green), instead of looping until it looks stable.

Each gate's result goes on a `gate:` line in `sail.md`, under a fixed name, with how many findings led
to a change. The push question, the "mark it ready?" question and the final report show that list, so whether a gate ran is never left to memory and
later runs show which gates earn their cost.

**Dock.** Once the draft PR is open, `sail` watches it: it fixes valid review comments and answers the
rest, fixes failing checks caused by the diff, updates the branch when the base moves, pushes, keeps
the PR description current and re-triggers your review bot. It stops at "mark it ready?" once the bot
gives its done signal, every check is green and the project's steps before ready have run. The bot's trigger, re-trigger and done signal come
from your `CLAUDE.md` or memory. Dock only fixes within the scope the goal states: a new criterion, or
a screen, route or job the diff didn't touch, goes back through the scope amendment, even when it is
XS and you approve it in Dock.

**Follow-ups are the exception.** Every finding, nits and review notes included, is fixed in the PR in
its own commit and recorded as `fixed:`, apart from the decisions. It becomes a follow-up only when the fix is bigger than S,
another open ticket owns it, or it sits outside what the change touches: not in the diff, not in code
the changed behaviour runs through, and not another copy of the defect the request fixes. "Pre-existing"
never keeps a finding out on its own. A finding that needs a product call is fixed on the
recommendation when a wrong guess is cheap to undo; otherwise it is asked, and only your answer keeps
it out. Whatever the run leaves as it is goes in the PR body's notes with who decided, and the notes
never replace a fix the rule above asks for. Each follow-up shows its size, files
and risk, with fixing it here as an option, and goes to the tracker only after you agree.

**One ticket, one PR.** Splitting a change into several PRs, or stacking it on another PR's branch, is
asked as its own question with its cost, never approved inside a plan's "ok". When the scope grows
after approval, the run records an `amendment:` line and goes back to plan or build, the goal line is
rewritten to cover the new scope, and every gate after that runs again for the new commits. Until the
run moves back, `sail_next.py` fails its report and refuses any other stage move, and hooks hold the end
of the turn once and every push, so scope added late in
Dock, or after a compaction, can't skip the plan and the gates.

**Habits it holds in every stage:**

- **Goal first.** The first message and the final report state the goal, the problem behind it and
  the smallest change expected to meet it.
- **Lean code.** Name the data shape before the logic, subtract before adding, fix root causes,
  test behaviour rather than implementation, guard at boundaries, attack a premise that keeps
  failing, and prove it works on the real artifact.
- **Say where the run is.** From Validate on, every message that ends a turn opens with the stage,
  the PR link and the one next action, and who owns it. With a PR open, the line also says whether the
  PR's title and body still hold, so they are checked every turn, not only after a push. A Stop hook
  checks it: when the session's run is at Validate or later and a turn ends without the line, it asks
  for the line once. A run whose PR was merged or closed is moved to `done` for you.
- **A ready PR is not pushed to by surprise.** A hook on `git push` refuses a push to a PR that is ready
  for review once, listing the commits it carries, unless the push only merges the base.
- **Evidence-labelled replies.** Every claim a decision or the report rests on is marked measured,
  inferred or guess.
- **State on disk.** Goal, size, base, stage, the PR link, each gate's result and every `assumed:` call live in
  `.specs/features/<feature>/sail.md`; `skills/sail/scripts/sail_next.py --stage <stage>` is the only way the stage
  moves: one stage forward at a time, and it prints what the new stage owes; without `--stage` it reads the run back after a
  compaction. An S change's product decisions stay in `request.md`, and the script lists them too.

**Your conventions win.** PR title format, PR template, commit style and the review bot's trigger and done signal come
from the project's `CLAUDE.md` and your Claude Code memory, not from the plugin.

## Requirements

- [Claude Code](https://claude.com/claude-code)
- `gh` (GitHub CLI), authenticated, for opening the PR
- Python 3.8+ for sail's scripts

## Install

```sh
claude plugin marketplace add bzenky/claude-ship
claude plugin install ship@bzenky
```

Restart the Claude Code session, then run `/ship:sail` with a ticket or a description of the change.

## Update

```sh
claude plugin marketplace update bzenky
claude plugin update ship@bzenky
```

## Layout

```
.claude-plugin/
├── plugin.json        # plugin manifest
├── marketplace.json   # lets the repo be added as a marketplace
└── icon.png           # rendered from assets/icon.svg
agents/verifier.md
hooks/hooks.json       # Stop hook (status line, amendments), push hook (ready PRs, amendments)
skills/
├── sail/              # the flow; references/ plan, build, review and principles/ (pstack, MIT); scripts/
└── the-judge/         # bundled, CC-BY-4.0, see NOTICE.md
assets/icon.svg
NOTICE.md              # third-party credits and changes
```

## Credits

`ship` bundles one skill, borrows ideas from a second and was first inspired by a third. Details, versions and changes are in
[NOTICE.md](NOTICE.md).

- **the-judge** by [Felipe Rodrigues](https://github.com/felipfr) (CC-BY-4.0).
- **poteto-mode** from [pstack](https://github.com/cursor/plugins/tree/main/pstack) by Lauren Tan
  (MIT). Ten of its principle files are bundled as Sail references; the goal-first,
  evidence-labelled, cite-the-principle and candour habits are adapted from poteto-mode.
- Sail's plan, build and review stages were inspired by **tlc-spec-lean** by
  [Tech Leads Club](https://github.com/tech-leads-club).

The bundled the-judge doesn't auto-trigger, so it doesn't compete with a copy you already have; run
it by name (`/ship:the-judge`) or through `/ship:sail`.

## License

[MIT](LICENSE), except `skills/the-judge/`, which keeps its author's
[CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) license, and
`skills/sail/references/principles/`, which keeps pstack's MIT notice.
