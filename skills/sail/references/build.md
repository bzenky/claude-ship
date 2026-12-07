# Build

Deliver what the plan says at the quality you would sign. Fixed: the criteria and the `Landing`
rows the user approved - changing them is renegotiation - and building one slice at a time, S1
first. Yours: how a slice is decomposed, file placement, naming, helpers; the repo's conventions
answer most of it.

`Landing` and `Surface` are additive: a door found mid-build stops for the user (SKILL.md, Stops); a
route found mid-build is appended in the commit that adds it. The path and `Changes underneath` stay
true: take a different path and change the hop in that commit. A choice of yours a later feature must
follow is an `AD-NNN` in `.specs/STATE.md`, written when you make it.

## Slice by slice

A slice goes through every layer its outcome needs - route, rule in the tested layer, tests, screen
- and is done when its tests are green, a person can do it in the running app when it has a screen,
and it is committed. Then the next. S1 stays thin: it puts the contract between layers in real use
while a wrong shape is still cheap to change. Never build one layer for every slice first; when a
slice turns out to be a layer, cut it again by outcome.

## Tests

- Write each test from a criterion and its concrete value, not from the implementation. Each rule in
  the tested layer has a test that fails if the rule is wrong: both sides of a filter, a tie in a
  sort, a match in the middle of a string.
- A test changes only with the claim it proves. Changing one to make a suite pass hides the failure
  it exists to show: stop and ask.
- Search for an existing spec of the same code before writing a new file, and extend it.
- Behaviour shared by several hosts is tested once at its own layer; each host gets one wiring test.
  One test may settle several criteria that share a setup. No test for a file the diff does not touch.
- **A regression test counts only once it has been seen failing without the fix.** Revert the fix,
  run the test, confirm it fails for the expected reason, restore. A fix in two parts gets two
  reverts. A test that passes without the fix proves nothing: fix the test, not the threshold.
- When a change sends new kinds of value into a sink - logs, a JSON encoder, SQL, a prompt - test a
  malformed value (a nil, invalid UTF-8, a huge value) and what happens when the sink raises.
- A test is named for what it can observe. When the harness stubs or leaves out the thing the claim
  is about (a third-party script, a queue, the network), name the test for the event it does see.
- "Exactly once" is asserted after things settle: wait until the event shows up, let pending tasks
  and frames run, then assert the exact count. A poll that stops at its first match lets a later
  duplicate through.

Each slice's tests run green before its commit. Before the last commit, run the repo's own test,
build or type check, and lint commands. A command already red before any change is not yours to fix:
it is a stop (SKILL.md).

## The walk

Green tests run through a harness; the walk runs through the app as it starts locally, with its real
config, auth and data.

- **Screens**: open the running app at the widths the plan names - a design reference's size when
  there is one - and do what the plan promises as the user would, each slice as it lands. Put each
  state beside its design reference and fix what differs. Screens that share the state you changed
  must still work. Screenshots are for comparing, not kept as proof.
- **Routes**: probe each route in `## Surface` (with no plan, each entry point the change adds or
  changes) once as a caller it allows and once as one it refuses, with a real token from the
  project's own sign-in. A probe that disagrees with a green test is a bug in the slice.
- **Unchanged look**: when the change claims a screen looks the same (an element swap, a style reset,
  a refactor of markup), compare base and branch on the same screen: the computed styles and box of
  each changed element and its children, and a screenshot of each. Size alone is not the look.
- **Default behaviours**: walk each item of the default-behaviour list (Code) as a user would reach
  it - hold the key, double-click, submit the form, go back.
- **Browser fallbacks**: if the browser tool is held by another session, drive the project's own
  Playwright with the installed Chrome channel; a deployed site that returns 403 to headless Chrome
  may accept a desktop user agent. To catch a navigation without leaving the page, fulfil it with an
  empty 204: an aborted navigation is retried and counts twice.

Write the `**Walked:**` line before Validate: what you did on each screen and what it showed, each
probe's request, caller, status and the part of the response the claim is about. No screen and no
route: `none - <why>`. If the app cannot start, the line says so and names the steps and requests
handed to the user.

## Code

Surgical: do not improve adjacent code or formatting, and remove only what your change orphaned.
Outside the plan's scope, surface a bug or note an improvement (SKILL.md, follow-ups). Inside it,
nothing is missing: what a control needs to work for real is the work even when no criterion names
it. Comments say a non-obvious why in plain words; never a criterion id, a plan section or a ticket
number - those live in the commit message.

- **What the new thing does by default.** When the diff swaps an element, component, library or API
  for another, list what the new one does on its own that the old one did not: keyboard activation and
  key repeat, form submit, focus and disabled semantics, retries, caching, redirects, events it fires.
  Each item gets a test, a line on `**Walked:**`, or an `assumed:` line saying why it cannot matter.
- **Before deleting code, read why it is there.** For code that talks to a third party or looks like
  glue (a forwarded click, a retry, a sleep, a shim), read the commit that added it
  (`git log -S '<line>'`) and check that its premise still holds in the running app, or on a deployed
  one when local config differs. The evidence goes in the PR's notes, so a reviewer who reads the same
  history sees why it went.

## Commit

Each slice ends in its own commit before the next starts, naming the slice and the criteria it
closes: `feat(billing): suspend on a failed charge (S2, criteria 3-5)`. Follow the repo's commit
convention, Conventional Commits where it has none; no agent trailer unless the repo asks for one.
With Conventional Commits, run `check_commit.py --message "<msg>"` before each commit. Commit
`.specs/` only when the repo tracks it.

The build ends with everything committed and a clean tree. Browser and test tools leave files
behind; `check_commit.py` lists what is untracked. Delete it or ignore it the way the repo does;
never commit it to get a clean tree.
