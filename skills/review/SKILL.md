---
name: review
description: 'Reviews one pull request, chat only, in its own worktree and state folder so several reviews can run at once in separate threads: reads the ticket, sizes the review, runs /code-review, the-judge and one verifier (plus the repo profile''s extra gates), then shows the findings and, for someone else''s PR, ready-to-post comments. Reads a repo profile (`.claude/review-profile.md` in the repo, or `~/.claude/review-profiles/<repo>.md`) for ticket lookup, test isolation, commands that must not overlap, and what counts as risky. Use when the user says "review #123", "sec review #123", "/ship:review", "review this PR", or asks for a re-check after the author pushed. Do NOT use for the validate stage of a /ship:sail run (sail has its own), for answering review comments on your own PR, or for posting anything before the user approves it.'
---

# Review

One PR per run. A run owns three things no other run touches: its worktree, its `.review/` folder
and its test database. Anything shared (a fixed port, a lockfile-wide install) goes through a lock.

`<skills>` is this plugin's `skills/` folder; `<ws>` is `python3 <skills>/review/scripts/review_ws.py`.

## 0. Workspace

```bash
<ws> setup <what the user gave: PR number, PR URL or ticket key>
```

A ticket key with several open PRs (or none) stops with the list; ask which, never pick one.

It prints `worktree`, `state`, `head`, `base`, `profile` and whether the worktree was reused (a re-check).
From here every command runs in `worktree`, never in the checkout the thread started in, and every
file this run writes goes in `state`. Pass absolute paths to the-judge's scripts.

Read the `profile` file if setup found one: the repo's own `.claude/review-profile.md`, else the
user's `~/.claude/review-profiles/<repo name>.md` for repos that keep no review config. It overrides the defaults below for
ticket lookup, setup, test isolation, locks, sizing and extra gates. No profile: use the defaults and
say so in the report.

Set up only the services the diff touches, as the profile says. For dependency folders, try
`<ws> clone-deps <worktree> <dir>:<lockfile>` first; install only what it says differs.

## 1. Ticket

Find the ticket key the profile names in the PR title, branch or body, fetch it and its comments,
and write `state/ticket.md`: goal, acceptance criteria, test scenarios, out-of-scope notes, decisions
made in comments. No ticket: say so; the PR description stands in. Every later stage gets this file.

## 2. Size

Pick one tier from the diff and the ticket, with one line of why:

| Tier | When | Stages |
| --- | --- | --- |
| XS | config, copy, a one-liner | project checks for touched files + `/code-review low` |
| default | anything else | `/code-review medium` → the-judge → verifier |
| risky | the profile's risky list (default: money, auth, migrations, data deletion) | `/code-review high` → the-judge → verifier |

Add each extra gate the profile lists when its trigger matches the diff. "sec review" always adds the
profile's security gate, whatever the tier. A re-check after the author's fixes runs the same tier on
`<previous head>..<head>` plus every open finding.

## 3. Checks

Run the repo's checks for the touched files only: lint, typecheck, the changed and directly affected
tests. Use the profile's isolation (e.g. a per-PR test database) and wrap each command the profile
marks as shared in `<ws> lock <name> -- <command>`. A check red on `base` too is pre-existing; note
it and move on. Write commands and results to `state/checks.md`.

## 4. Stages

Each stage runs in the worktree, reads `state/ticket.md`, and spawns nothing of its own.

1. `/code-review <level> <pr>`, no `--comment`, no `--fix`. Use the ticket's criteria to tell bugs
   from intended behaviour.
2. the-judge (XS skips it). Read `<skills>/the-judge/SKILL.md` by path and run Steps 0 to 6 with
   `state/findings.json` as the file; skip Step 1 (step 3 above ran it) and never run Step 7. Add a
   ticket-conformance table: each criterion met, partly met, missing or out of scope, with file:line
   or the test that proves it. A missing criterion is should-fix or worse.
3. Extra gates from the profile, chat only.
4. One `ship:verifier` subagent for everything above: the judge's and gates' findings, every "met"
   in the conformance table, and the diff range `base...head`. It runs in the worktree, uses the same
   locks and isolation, and restores every mutation. Spot-check new evidence it cites. Write its
   table to `state/verifier.md`.

## 5. Report

Open with the PR, the ticket goal and the tier. Then: the conformance table, the surviving findings
by severity with each verifier verdict, the gate verdicts, and the checks run.

Someone else's PR: end with every surviving finding drafted as a comment in the user's voice
(the-judge's `references/comment-voice.md` plus any voice rules the user gave), each labelled with
file:line, pre-existing items folded into a draft summary. Save them to `state/drafts.md`. The user's
own PR: findings become fixes or PR-description lines, never draft comments.

Post nothing until the user approves; then post one COMMENT review with the drafts they kept and
mark them posted in `state/drafts.md`.

## Rules

- Never review in a checkout another thread may be using, and never write outside `worktree` and
  `state` (locks excepted).
- Keep the worktree after the run; it serves the re-check. Remove it, and drop its test database,
  only when the user says so.
- The tier caps the work: no extra stages, levels or subagents beyond the table without asking.
