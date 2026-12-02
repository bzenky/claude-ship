<p align="center"><img src=".claude-plugin/icon.png" width="128" alt="ship icon"></p>

# ship

A Claude Code plugin that takes one change, from a ticket or a plain request, to a draft pull request ready to mark ready, with
stops where a human has to decide and an independent check before anything is called done.

> **An experiment.** `ship` is my test of merging two skills I already rely on, tlc-spec-lean
> (plan, build, a fresh reviewer) and the-judge (evidence-first review), into one flow, guided by principles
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
| `tlc-spec-lean` skill (bundled) | `/ship:tlc-spec-lean` | Plan (with a fresh sub-agent that breaks risky plans before you see them), build, the live walk and the fresh reviewer that `sail` runs |
| `the-judge` skill (bundled) | `/ship:the-judge` | Evidence-first code review that `sail` runs as its last review pass |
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
| XS | config, copy, a one-liner | the goal statement | project tests for touched files + `/code-review low` |
| S | roughly under 3 files, no hard-to-reverse decision | the request and its assumed decisions in `request.md`, no plan | full gate |
| M/L | anything bigger, or any one-way door: a migration, a public API, or a stored shape (a new optional key included) | full plan with criteria | full gate |

**Few stops.** `sail` takes its own recommendations and keeps going. It stops for you at plan
approval (M/L only), before the first push and draft PR, before it writes to the tracker, and before
the PR is marked ready (every push after that stops too). Later pushes to the draft don't stop. Every call it
makes for you is recorded as an `assumed:` line (in `sail.md`, or in `request.md` for an S change's
product decisions), shown with the push question, and listed
at the top of the final report. It still stops on a one-way door you didn't approve, evidence against
the request, a ticket that isn't ready, a command that was red before the change, or two failed fixes on the same premise. Say
`careful` in the request to bring every stop back.

**The full gate**, in order, each step on the code the previous one left:

0. Rebase onto the base branch. The change has run live during the build: each screen opened and
   used, and each added or changed route probed against the local app as an allowed and a refused
   caller, on the `**Walked:**` line.
1. Tests that observe shared output run when the diff changes something many callers share.
2. tlc-spec-lean's review: a fresh sub-agent with its fixed prompt, then one fix pass.
3. `/code-review medium` for correctness bugs (`high` for money, auth, migrations, data).
4. `the-judge` over the local branch, results in chat only, never posted.
5. One `ship:verifier` subagent refutes the judge's findings and hunts for missed blockers.
6. Fixes, then at most one more scoped verifier round; the repo's test, build and lint commands pass.

Each gate's result goes on a `gate:` line in `sail.md`, and the push question and final report show
that list, so whether a gate ran is never left to memory.

**Dock.** Once the draft PR is open, `sail` watches it: it fixes valid review comments and answers the
rest, fixes failing checks caused by the diff, updates the branch when the base moves, pushes, keeps
the PR description current and re-triggers your review bot. It stops at "mark it ready?" once the bot
gives its done signal and every check is green. The bot's trigger, re-trigger and done signal come
from your `CLAUDE.md` or memory.

**Small follow-ups ship in the PR.** A finding outside the request that is XS or S, in files the diff
already touches, with no one-way door, is fixed in its own commit and recorded as `assumed:`. Bigger
ones are listed with their size and go to the tracker only after you agree.

**Habits it holds in every stage:**

- **Goal first.** The first message and the final report state the goal, the problem behind it and
  the smallest change expected to meet it.
- **Lean code.** Name the data shape before the logic, subtract before adding, fix root causes,
  test behaviour rather than implementation, guard at boundaries, attack a premise that keeps
  failing, and prove it works on the real artifact.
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
- Python 3.8+ for tlc-spec-lean's scripts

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
skills/
├── sail/              # the flow, scripts/sail_next.py and its selftest.py; references/principles/ from pstack, MIT
├── tlc-spec-lean/     # bundled, CC-BY-4.0, see NOTICE.md
└── the-judge/         # bundled, CC-BY-4.0, see NOTICE.md
assets/icon.svg
NOTICE.md              # third-party credits and changes
```

## Credits

`ship` bundles two skills and borrows ideas from a third. Details, versions and changes are in
[NOTICE.md](NOTICE.md).

- **tlc-spec-lean** by [Tech Leads Club](https://github.com/tech-leads-club) (CC-BY-4.0), derived
  from tlc-spec-driven by Felipe Rodrigues.
- **the-judge** by [Felipe Rodrigues](https://github.com/felipfr) (CC-BY-4.0).
- **poteto-mode** from [pstack](https://github.com/cursor/plugins/tree/main/pstack) by Lauren Tan
  (MIT). Eight of its principle files are bundled as Sail references; the goal-first,
  evidence-labelled, cite-the-principle and candour habits are adapted from poteto-mode.

The bundled skills don't auto-trigger, so they don't compete with copies you already have; run them
by name (`/ship:tlc-spec-lean`, `/ship:the-judge`) or through `/ship:sail`.

## License

[MIT](LICENSE), except `skills/tlc-spec-lean/` and `skills/the-judge/`, which keep their authors'
[CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) license, and
`skills/sail/references/principles/`, which keeps pstack's MIT notice.
