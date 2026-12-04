# Fresh review (M/L)

One reader who did not build it, once per feature, after the walk and the rebase. It is the only
pass that holds the build against the request and the user's answers sentence by sentence; the
passes after it read the code.

## Send it

Fill the plan's `**Review:**` line with `sent at <HEAD short hash>`, then start a fresh sub-agent -
never yourself, never one that wrote the code - with this prompt. Fill the brackets, paste the user's
request verbatim, and add nothing: no goal, no summary of what you built, no hint of where to look.

```
Someone else implemented a feature in <repository path> (branch <branch>). The user's request is
quoted below. The approved plan is .specs/features/<feature>/plan.md. The work is every commit after
<base commit>.

Check whether what was built does what the request and the plan ask. Decide yourself how. At least:
- read the request, and each reply quoted under the plan's `## Answers`, sentence by sentence
  against what was built, not only the criteria: a clause of a reply binds like the request;
- for a screen with a design reference, open the running app at the reference's size, bring it to
  each state the reference draws, and list each difference - text, control, icon, colour, spacing,
  what fits in the window - with what the running screen shows instead;
- read the code hardest where behaviour goes wrong: undo and reversal, money and rounding, bounds,
  the rules of the existing code the change must keep, and each `(must never)` criterion on every
  path.

Look for behaviour that is wrong, not for weak tests. A suspicion that data is lost or misstated,
that something is refused that should pass or let through that should be refused, or that a quoted
reply is broken, gets one probe - a throwaway test or request in a scratch directory outside the
repository - with its input and what it returned. A suspicion no probe confirmed is a note.

Do not change the code, commit, or change the data the running app holds. To reach a state the data
does not have, stub the response in the browser or use a throwaway copy of the database, and say
which. Write to .specs/features/<feature>/review.md and reply with the same: your verdict;
`## Findings`, each problem a probe confirmed with the probe, and each difference from a binding
design reference; `## Notes`, the rest, one line each.

Environment
- Stay in this repository.
- <how to start the app, its ports, any other copy running at the same time>
- No git push.

The user's request:
<verbatim>
```

Without sub-agents, run the prompt in a new session or hand it to the user, and say so.

## Fix pass

Fix `## Findings` in one pass: the smallest change that makes the probe right, and the probe becomes
a test in the repo. A difference from a binding design reference is fixed, or asked when fixing it
needs a decision; never kept with a reason of your own. Another finding that is a product decision
goes to the user; one you disagree with stays, with your reason in the report. Then write
`**Fix pass:** done - <what it changed, or no changes needed>` and commit. Notes are findings for the
follow-ups rule (SKILL.md). The review is not sent again.
