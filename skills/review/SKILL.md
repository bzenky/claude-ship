---
name: review
description: 'Reviews a pull request, chat only, in its own worktree and state folder so several reviews can run at once in separate threads: reads the ticket, sizes the review, runs /code-review, the-judge and one verifier (plus the repo profile''s extra gates), re-checks every finding itself, then shows the findings and, for someone else''s PR, ready-to-post comments; later checks the author''s updates, re-checks fixes, resolves threads and approves. Reads a repo profile (`.claude/review-profile.md` in the repo, or `~/.claude/review-profiles/<repo>.md`) for ticket lookup, test isolation, commands that must not overlap, what counts as risky and the comment voice. Use when the user says "review #123", "/ship:review", "review this PR", "check updates" on a PR this skill reviewed, or asks for a re-check after the author pushed. Do NOT use for the validate stage of a /ship:sail run (sail has its own), for answering review comments on your own PR, or for posting anything before the user approves it.'
---

# Review

One PR per workspace. A workspace owns what no other run touches: its worktree, its `.review/`
folder and whatever test isolation the profile sets up (a per-PR database, say). Anything shared
(a fixed port, a lockfile-wide install) goes through a lock.

`<skills>` is this plugin's `skills/` folder; `<ws>` is `python3 <skills>/review/scripts/review_ws.py`.

## 0. Workspace

```bash
<ws> setup <what the user gave: PR number, PR URL or ticket key>...
```

A ticket key with several open PRs (or none) stops with the list; ask which, never pick one.

It prints `worktree`, `state`, `head`, `base`, `profile`, `round`, `previous_head` (the head our last
posted review was on) and `activity`: other reviewers' latest states, open threads by others, draft
state. **Read `activity` before anything else.** When someone else requested changes, or their open
threads already cover the PR, say so and ask whether to go on; a full run on a PR another reviewer is
already handling is wasted.

From here every command runs in `worktree`, never in the checkout the thread started in, and every
file this run writes goes in `state`. Pass absolute paths to the-judge's scripts.

Read the `profile` file if setup found one: the repo's own `.claude/review-profile.md`, else the
user's `~/.claude/review-profiles/<repo name>.md`. It overrides the defaults below for ticket lookup,
setup, test isolation, locks, sizing, extra gates and comment voice. No profile: use the defaults and
say so in the report.

Set up only the services the diff touches, as the profile says. For dependency folders, try
`<ws> clone-deps <worktree> <dir>:<lockfile>` first; install only what it says differs.

**Related PRs.** When the user hands over PRs that may affect each other, pass them all to one
`setup`: each gets its own workspace and its own stages, then one extra check covers how they
interact (same files, config or CI paths, merge order), and one verifier covers all of them.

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

Add each extra gate the profile lists when its trigger matches the diff or the
user's request, whatever the tier.

## 3. Checks

Run the repo's checks for the touched files only: lint, typecheck, the changed and directly affected
tests. Use the profile's isolation (e.g. a per-PR test database). Run each through
`<ws> run <state> <name> [--lock <lock>] -- <command>`: the output goes to `state/logs/<name>.log` and
only the exit code and tail come back. Use `--lock` for each command the profile marks as shared. Read
a log with `grep` or `tail`, never whole. A check red on `base` too is pre-existing; note it and move
on. Write commands and results to `state/checks.md`.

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
   locks and isolation, and restores every mutation. Write its table to `state/verifier.md`, then run
   `<ws> clean <worktree>`; restore anything it lists (an interrupted verifier leaves its mutation
   behind) before going on.

## 5. Pre-post check

Run this yourself, every time, before showing any draft. In past runs it caught a verifier that was
wrong, comments anchored on the wrong line, stale counts, a finding another reviewer had already
posted, and comments the PR did not need. For each surviving finding:

1. **Re-run its evidence.** Every mutation, repro or count a finding rests on is run again by you,
   through `<ws> run`, not taken from the verifier's table. Measured beats read; a claim you could
   only read (another OS, prod config) becomes a question, and the draft says it was not run. Write
   the result as the draft's `evidence`: `ran: <command> - <result>` or `read: <file:line> - <why it was
   not run>`. It is shown to the user, never posted, and lint refuses a draft without it.
2. **Narrow it** to the inputs and settings that actually reach it (feature flags, env defaults).
3. **Is it needed?** Drop "what if someone later..." cases, tests for behaviour already covered, a
   third round on a nit, and anything the ticket rules out of scope.
4. **Not already said.** `activity` lists other reviewers' open threads; drop or merge overlaps.

Then `<ws> clean <worktree>`. Record what changed (dropped, narrowed, corrected) for the report.

## 6. Report and drafts

Open with the PR, the ticket goal and the tier. Then: the conformance table, the surviving findings
by severity with each verifier verdict, what the pre-post check changed, the gate verdicts, and the
checks run.

Someone else's PR: write every surviving finding to `state/drafts.json`, the only source of what gets
posted:

```json
{"head": "<head the drafts were checked on>", "event": "COMMENT",
 "lint": ["<the profile's voice flags>"],
 "summary": "<review body; pre-existing items folded in; optional when there are comments>",
 "comments": [{"id": "c1", "path": "app/x.rb", "line": 42, "body": "...",
               "evidence": "ran: <command> - <result>", "status": "draft"}]}
```

Voice: the profile's comment voice, else the user's own voice rules, else the-judge's
`references/comment-voice.md`. Run `<ws> lint <state>` and fix every ERROR (a line GitHub will refuse,
a voice break); judge each WARN, and reword an internal id like F3 or D1 (a real name such as
the F5 key stays). Show the user each draft's final
text exactly as it will post, labelled `path:line`, never by id, and the summary labelled "review body
(posts above the comments)"; leave `summary` out when the user wants only the comments. Under each draft, show its `evidence` line, so the user sees what was
checked without asking. If they still say "double check", go to the `read:` ones first: run what can be
run, narrow or drop the rest, and say what changed rather than that all is well.

The user's own PR: findings become fixes or PR-description lines, never draft comments.

**Posting.** Post nothing until the user approves. Approval of the findings ("post them", "double
check then comment") is approval to post the drafts as shown; any draft that changed after they saw
it is shown again first. Mark the ones they dropped `"status": "dropped"`, then `<ws> post <state>`:
it refuses a dirty worktree, lint errors, a head that moved or drafts already posted, posts one
review and records the ids in `drafts.json` and `status.json`. If it says the read-back of the ids
failed, the review is posted: never run `post` again for it. Never post with `gh api` by hand. To change a posted comment, edit
its body in `drafts.json` and run `<ws> sync <state>`.

## 7. Follow-up

- **"check updates"**: `<ws> updates <state>` lists new commits since our review, CI, replies on our
  threads and other reviews since. Report it as a table (our comment, the reply, the fix commit) and
  say what a re-check would cover. Don't re-check before the user asks.
- **Re-check**: `<ws> setup <pr>` moves the worktree to the new head and prints `since_previous`: the
  author's own `commits`, and the `merges` of the base with the files `resolved_by_hand`. Run the same
  tier on those commits (`git show <commit>`), on each merge's hand-made part (`git show --remerge-diff
  <merge>`), and on every open finding. Code that only came in with a merge was reviewed in its own PR:
  leave it out, and give each stage this list, not the range `<previous_head>..<head>`. With
  `force_pushed`, compare the two versions with `git range-diff` first. For each fix the author claims, break the fix and
  run its test; a test that still passes does not cover the fix. Then the pre-post check and new
  drafts as above.
- **"Approve if it passes"**, said with a review or a re-check, is the approval for that run: don't ask
  again. It passes when every fix held, no finding is should-fix or worse, no criterion is missing and
  the checks are green. Then resolve the threads whose fix held, approve, and report both, with any nit
  listed in the report and not posted. If it does not pass, approve nothing, say what stopped it and
  show the drafts. **"Approve once CI is green"** adds a wait: read CI with `<ws> updates`, and while it
  runs use the host's PR watch tool, or say you will pick up when they report it; never poll. A head
  that moved in the meantime needs a re-check first.
- **Resolve**: on the user's word, `<ws> resolve <state> <draft id or thread id>...` or `--all-mine`,
  only for threads whose fix held.
- **Reply**: show the reply's text and, once the user approves it, `<ws> reply <state> <draft id or
  thread id> "<text>"`. It is linted like a draft. Never reply with `gh api` by hand.
- **Approve with comments**: when the approval carries drafts, `<ws> post <state> --event APPROVE` posts
  both as one review, with every check `post` makes.
- **Approve**: on the user's word, `<ws> approve <state> "<short summary>"`. It approves the head the
  worktree was checked on and leaves `drafts.json` alone, so earlier comments can still be synced.

## Rules

- `state/` is the run's memory. After a compaction or in a new thread, read `status.json`,
  `drafts.json`, `findings.json` and `verifier.md` before answering anything about the review.
- Keep command output out of the conversation: long output goes through `<ws> run`, logs are read
  with `grep` or `tail`.
- Never review in a checkout another thread may be using, and never write outside `worktree` and
  `state` (locks excepted).
- Keep the worktree after the run; it serves the re-check. Remove it, and drop any per-PR test data
  the profile set up, only when the user clearly says so; a word that only looks like "remove" is a
  question.
- The tier caps the work: no extra stages, levels or subagents beyond the table without asking.
