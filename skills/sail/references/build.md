# Build

Turn the approved plan into code you would put your name to. Two things are not yours to change: the
criteria and `Landing` rows the user approved (changing them reopens the plan), and the order - one
slice at a time, starting with S1. What is yours: how a slice breaks down, where files
go, names, helpers. The repo's existing conventions settle most of that.

`Landing` and `Surface` only grow. A one-way door you discover while building is a stop for the user
(SKILL.md, Stops). A route you discover is added to `Surface` in the same commit that adds the route.
Keep the path and `Changes underneath` true as you go: if you take a different route through the
code, edit the hop in the commit that takes it. When you make a choice later features will have to
follow, write it as an `AD-NNN` in `.specs/STATE.md` at the moment you make it.

## Slices

A slice reaches down through all the layers its result depends on: route, rule (in a layer the tests
reach), tests, screen. It is finished once its tests pass, someone can actually use it in the running app
when it has a screen, and the commit is made. Only then does the next one start. Keep S1 thin: its
job is to put the contract between layers into real use while getting the shape wrong still costs little.
Do not build one layer across all slices first. If a slice turns out to be a layer, re-cut it by
outcome.

## Tests

- Write a test from a criterion and the concrete value it names, never from the implementation. Every rule
  in the tested layer gets a test that goes red when the rule is wrong: both sides of a filter, two
  equal keys in a sort, text that matches mid-string.
- Change a test only when the claim it proves changes. Editing a test so the suite goes green hides
  the very failure it exists to catch: stop and ask instead.
- Before creating a spec file, look for one that already covers the same code and add to it.
- Behaviour several hosts share is tested once, where it lives, plus one wiring test per host. One
  test can close several criteria when they share a setup. A file the diff leaves alone gets no new
  test.
- **A regression test only counts after you have watched it fail without the fix.** Take the fix
  out, run the test, check it fails for the reason you expect, put the fix back. A fix in two parts
  needs two of these. If the test passes without the fix it proves nothing: change the test, never
  the threshold. This red check is the only mutation the build runs. Breaking each other rule to show
  its test goes red is the verifier's work at Validate; doing it here as well runs it twice.
- **A test that passes and fails on the same code gets five runs, no more.** Still mixed after five:
  run it five times on the base. Mixed there too, it goes under `## Known failures` in `.specs/STATE.md`
  as flaky, with both counts. Green on the base, the diff made it flaky: that is a bug to fix. A fix
  for a flaky test is shown by five green runs, not a longer loop.
- When the change feeds a new kind of value into a sink - a log, a JSON encoder, SQL, a prompt - add a
  case with a malformed value (nil, invalid UTF-8, something huge) and a case where the sink itself
  raises.
- Name a test for what it can actually see. If the harness stubs or drops the thing the claim is
  about (a third-party script, a queue, the network), name it after the event it does observe.
- Assert "exactly once" only after things have settled: wait for the event to appear, let pending
  tasks and frames run, then check the exact count. A poll that returns on its first match misses a
  duplicate that arrives later.

A slice's tests pass before its commit. Before the last commit of the build, run the repo's own test,
type-check or build, and lint commands. A command that was already red before you changed anything is
not yours to repair: it is a stop (SKILL.md).

## The walk

Tests run inside a harness. The walk runs the app as it starts on your machine, with the config, auth
and data it really uses.

- **Screens.** Open the running app at every width the plan names - at a design reference's size when there is one - and do what the plan promises the way a user would, as each slice lands. Set each
  state next to its design reference and fix what does not match. Other screens that share the state
  you changed must keep working. Screenshots are for comparison, not evidence to keep.
- **Routes.** Call every route in `## Surface` - or, with no plan, every entry point the change adds or
  alters - once as a caller it lets in and once as one it turns away, with a real token issued by the
  project's sign-in. A call that contradicts a passing test means the slice has a bug.
- **Same look.** When the change says a screen looks the same (one element swapped for another, a
  style reset, markup refactored), compare base and branch on that screen: the computed styles and
  box of every changed element and its children, plus a screenshot of each. Matching size is not
  matching look.
- **Defaults.** Walk every entry on the defaults list (Code) the way a user would reach it: hold the
  key down, double-click, submit the form, press back.
- **When the browser is busy.** If another session holds the browser tool, drive the app with the
  project's own browser test runner (Playwright or similar) against an installed browser. A deployed
  site that answers headless Chrome with 403 may accept a desktop user agent. To catch a navigation without leaving the page, answer it with
  an empty 204; an aborted navigation is retried and gets counted twice.

Before Validate, write the `**Walked:**` line: for each screen, what you did and what it showed; for
each call, the request, the caller, the status and the part of the response the claim rests on. With
no screen and no route, write `none - <why>`. When the app will not start, the line says so and lists
the steps and requests handed to the user.

## Code

Be surgical: leave nearby code and formatting alone, and delete only what your
change left unused. A problem outside the plan's scope goes through the follow-ups rule (SKILL.md), which decides whether it is fixed here or raised.
Inside the scope nothing is optional: whatever a control needs to really work is part of the job,
named in a criterion or not. A comment states, in plain words, a why the code cannot; it never carries a criterion id,
a plan section or a ticket number - those belong in the commit message.

- **Defaults of the replacement.** When the diff swaps one element, component, library or API for
  another, list what the new one does by itself that the old one did not: activation from the
  keyboard and key repeat, form submission, focus and disabled behaviour, retries, caching,
  redirects, the events it emits. Each entry gets a test, a `**Walked:**` line, or an `assumed:` line
  saying why it cannot matter.
- **Find out why before you delete.** For code that talks to a third party or looks like glue (a
  forwarded click, a retry, a sleep, a shim), read the commit that introduced it
  (`git log -S '<line>'`) and check that its reason still holds in the running app, or on a deployed
  one when local config differs. Put that evidence in the PR's notes so a reviewer reading the same
  history sees why it was removed.

## Commits

Every slice gets its own commit before the next slice starts, and the message names the slice and
the criteria it closes: `feat(invoices): pause the account after a declined card (S2, criteria 3-5)`. Use the
repo's commit convention, or Conventional Commits when it has none, and no agent trailer unless the
repo wants one. `.specs/` is committed only when the repo tracks it.

The build is over when everything is committed and the tree is clean. Browsers and test runners leave
files behind: check `git status --porcelain` before each commit, then delete each leftover or ignore it
the way the repo already does. Never commit it just to get a clean tree.
