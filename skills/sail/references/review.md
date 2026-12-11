# Fresh review (M/L)

A second pair of eyes that had no part in the build. It runs once per feature, after the walk and
the rebase, and it is the only pass that sets the request and the user's replies,
sentence by sentence, against what now runs. Code-review, the judge and the verifier come after it and read the code.

## Sending it

Write `**Review:** sent at <HEAD short hash>` in plan.md first. Then hand the brief below to a new
sub-agent. You are not the reviewer, and neither is any agent that wrote part of the change. Fill the
angle brackets, paste the user's request word for word, and put nothing else in: not the goal, not
what you built, no hint of where to look.

```
A feature has been built in <repository path> on branch <branch> by someone else. You will find the
user's request at the end of this brief and the approved plan at
.specs/features/<feature>/plan.md. The change is every commit after <base commit>.

Your job: decide whether the result does what the request and the plan ask for. The method is yours,
but it must include these three things.
- Go through the request, and every reply quoted under the plan's `## Answers`, one sentence at a
  time, and hold each sentence against what was built - not just against the criteria. A clause in
  a reply is as binding as the request itself.
- Where a screen has a design reference, run the app at the reference's size, put the screen in
  every state the reference shows, and list every way it differs: wording, controls, icons,
  colours, spacing, what fits on screen. Say what the running screen shows in each case.
- Spend the most time on the code where behaviour tends to break: undo and reversal, money and
  rounding, bounds, rules the existing code already enforces and the change has to keep, and every
  criterion marked `(must never)`, on every path that reaches it.

You are hunting wrong behaviour, not thin tests. When you suspect that data is lost or misreported,
that a valid action is blocked or an invalid one goes through, or that a reply the user gave is
not honoured, confirm it with one probe: a throwaway test or request written in a scratch
directory outside the repository. Record what you sent and what came back. A suspicion that no probe
confirmed is a note, not a finding.

Do not change the code, do not commit, and do not change the running app's data. To reach a state missing from
the current data, either fake the response in the browser or use a disposable database copy, and
mention which one. Save your result as .specs/features/<feature>/review.md and send that same text back:
first a verdict; then `## Findings`, listing every probe-confirmed problem together with its probe, and
every way the screen departs from a binding design reference; `## Notes` - everything else, one line each.

Environment
- Work only inside this repository, apart from the scratch directory your probes use.
- <how to start the app, which ports it uses, any other copy running at the same time>
- Do not git push.

The user's request:
<verbatim>
```

When no sub-agent is available, run the brief in a new session or give it to the user, and say which.

## The one fix pass

Take `## Findings` in a single pass. For each, make the smallest change that turns its probe's result
right, and keep the probe as a test in the repository. A difference from a binding design reference is
either fixed or put to the user when fixing it needs a decision; it is never kept on a reason of your
own. A finding that is really a product decision goes to the user. A finding you disagree with is left
as is, and your reason goes in the report. Close with `**Fix pass:** done - <what changed, or no changes needed>` and a commit. Every line under `## Notes` is a finding for the follow-ups rule
(SKILL.md). The review is never sent a second time.
