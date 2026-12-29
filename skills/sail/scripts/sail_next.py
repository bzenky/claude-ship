#!/usr/bin/env python3
"""
sail_next.py - what a Sail run still owes, read from each feature's sail.md; with --stage, it also
moves the run to a stage, so every stage change prints what the new stage owes.

After a compaction one command says where the run is, instead of a rule read hours earlier. From
build through the fresh review it also reads the run lines in plan.md (M/L) or request.md (S) and
prints the walk, review or fix pass still owed. From Validate on it prints the status line each
turn-ending message opens with; with a PR open, that line asks whether the PR body still holds.

sail.md holds one `key: value` per line (a leading `- ` is fine):

    goal: <the user's goal, in one sentence, as stated at intake>
    size: XS | S | M | L
    base: <base branch>
    stage: <one of the stages below for that size>
    assumed: <decision> - <why>        (any number)
    fixed: <finding> - <size>, <files> (any number; a finding fixed in this PR, not a decision)
    follow-up: <finding> - <size>, <files> - risk <level>: <what could break> - <a, b or c: why>
    gate: <name> - <ran|skipped|red> - found <n> - <result or why>   (any number)
    event: <what happened in Dock>     (any number: a push, a CI result, a bot or human review, a merge)
    pr: <url>                          (once the draft PR is open; only the URL)
    amendment: <n> - <new scope> - user: "<their words>"   (one per scope growth after approval)
    reopened: amendment <n> - <stage>  (written by --stage, never by hand)
    closed: <url>                      (written when that PR is seen merged or closed, never by hand)

A gate's name is one of GATES, or `project/<name>` for a gate or step the project names. A second run
of the same gate keeps the name and says what it covered in parentheses: `gate: verifier (round 2) - ...`.
Any other name is warned about, and from the PR stage on the report lists the gates that have no line.

An S change keeps its product decisions as `assumed:` lines in request.md, where the judge reads
them; the report counts and lists the `assumed:` lines of both files.

Usage:
  python3 <sail-dir>/scripts/sail_next.py [--root DIR]
  python3 <sail-dir>/scripts/sail_next.py --stage STAGE [--feature NAME] [--root DIR]

--stage rewrites the `stage:` line of the feature's sail.md (the only open run when --feature is
omitted), then prints the report. It accepts the current stage, the next one in order, any earlier
one (a re-round), or `done` (the run ends); it refuses a stage the size does not have and a move that
skips a stage, so a conditional step is entered and decided there, not jumped over. Moving back while
a PR is open prints what a scope amendment owes again.

An `amendment:` line is entered by moving back to plan (M/L) or build (S, XS); the move writes a
`reopened:` line for it. Until then the report fails and --stage refuses every move but that one and
`done`, so scope that grew in Dock cannot skip the plan, the walk or the gates. The hooks read the same
rule, so a run that never calls this script again is still held: status_hook.py at the end of a turn,
push_hook.py before a push. Scope growth written under another key (`decision: scope amendment ...`)
fails the report too.

An open run whose PR is merged or closed on GitHub is moved to `done`, here and by status_hook.py, once
per PR: a run moved back afterwards stays open. When `gh` cannot say, nothing is moved.

Exit codes: 0 read or moved, 1 a sail.md is missing a field or names an unknown size or stage,
2 --stage could not be applied (no such run, several open runs without --feature, or an unknown stage).
"""

import argparse
import json
import os
import re
import subprocess
import sys

from specs import APPROVED_RE, FIX_DONE_RE, REVIEW_SENT_RE, owes_walk, read_lines, routes, walked, has_screen

INTAKE = ("intake", "ticket key and title, readiness gaps, goal, size and base stated in the first message; goal, size and base written here")
ML = [
    INTAKE,
    ("plan", "references/plan.md: plan.md, the break round, then stop for approval"),
    ("build", "references/build.md: slice by slice, each committed, the `**Walked:**` line written"),
    ("validate/0-rebase", "rebase onto the base, update deps and schema, re-walk what the rebase touched"),
    ("validate/1-shared", "if shared code changed, run every test file that observes its output"),
    ("validate/2-review", "references/review.md: the fresh reviewer, then its one fix pass"),
    ("validate/3-code-review", "`/code-review medium <branch>` in a new sub-agent with the brief template (high for money, auth, migrations, data)"),
    ("validate/4-judge", "the-judge over `git diff <base>...HEAD` in a new sub-agent, chat only"),
    ("validate/5-verifier", "one ship:verifier subagent with the brief template"),
    ("validate/6-fix", "spot-check the verifier's evidence, fix what it confirmed and found"),
    ("validate/7-reround", "if a fix changed behaviour: tests, re-walk, one scoped verifier round"),
    ("validate/8-commands", "the repo's test, build and lint commands pass at HEAD"),
    ("pr", "stop before the first push with the gate checklist and the `assumed:` list, then the draft PR, `pr:` and Handoff"),
    ("dock", "answer review comments and failing checks, push to the draft, stop at \"mark it ready?\" with the gate checklist"),
    ("done", ""),
]
S = [
    INTAKE,
    ("plan", "request.md: the request verbatim, then each product decision as an `assumed:` line"),
    ("build", "references/build.md: slice by slice, each committed, the `**Walked:**` line in request.md"),
] + [st for st in ML if st[0].startswith("validate/") and st[0] != "validate/2-review"] + ML[-3:]
XS = [
    INTAKE,
    ("build", "the change, committed"),
    ("validate/xs", "tests for touched files, `/code-review low` in a new sub-agent, one look at the screen or route"),
    ("pr", "stop before the first push with the gate checklist and the `assumed:` list, then the draft PR and `pr:`"),
    ("dock", "answer review comments and failing checks, push to the draft, stop at \"mark it ready?\" with the gate checklist"),
    ("done", ""),
]
STAGES = {"XS": XS, "S": S, "M": ML, "L": ML}
GATES = {
    "XS": ["tests", "code-review"],
    "S": ["tests", "walk", "shared-output", "code-review", "judge", "verifier", "repo-commands"],
    "M": ["plan-break", "tests", "walk", "shared-output", "fresh-review", "code-review", "judge", "verifier",
          "repo-commands"],
}
GATES["L"] = GATES["M"]
GATE_RE = re.compile(r"^(" + "|".join(GATES["M"]) + r"|project/[\w.-]+)(?:\s*\([^)]*\))?\s+-\s+"
                     r"(?:(?:ran|red)\s+-\s+found\s+\d+\b|skipped\s+-\s+\S)")
# `assumed: fixed ... in this PR` is how runs before the `fixed:` key wrote it.
OLD_FIXED_RE = re.compile(r"^fixed\b.*\bin this PR\b", re.IGNORECASE)
EVENTS_SHOWN = 5
SPEC_STAGES = {"build", "validate/0-rebase", "validate/1-shared", "validate/2-review"}
FIELD_RE = re.compile(r"^(?:-\s+)?(goal|size|base|stage|assumed|fixed|follow-up|gate|event|pr|amendment|reopened|closed)\s*:\s*(.*)$",
                      re.IGNORECASE)
MISFILED_RE = re.compile(r"^(?:-\s+)?(?!amendment\b|reopened\b|goal\b)\w+\s*:\s*scope amendment\b", re.IGNORECASE)
AMEND_TARGET = {"XS": "build", "S": "build", "M": "plan", "L": "plan"}
STAGE_LINE_RE = re.compile(r"^(?:-\s+)?stage\s*:.*$", re.IGNORECASE | re.MULTILINE)


def read_sail(path):
    fields, assumed, gates = {"amendment": 0, "reopened": 0, "fixed": 0, "events": [], "closed": [],
                              "follow-up": []}, [], []
    for line in read_lines(path):
        m = FIELD_RE.match(line)
        if not m:
            continue
        key, value = m.group(1).lower(), m.group(2).strip()
        if key == "fixed" or (key == "assumed" and OLD_FIXED_RE.match(value)):
            fields["fixed"] += 1
        elif key == "assumed":
            assumed.append(value)
        elif key == "gate":
            gates.append(value)
        elif key == "event":
            fields["events"].append(value)
        elif key in ("closed", "follow-up"):
            fields[key].append(value)
        elif key == "pr" and fields.get("pr") and not value.startswith("http"):
            fields["events"].append(value)  # a note filed under `pr:` must not hide the URL
        elif key in ("amendment", "reopened"):
            fields[key] += 1
        else:
            fields[key] = value
    return fields, assumed, gates


def request_assumed(feature_dir):
    path = os.path.join(feature_dir, "request.md")
    if not os.path.isfile(path):
        return []
    return [m.group(2).strip() for m in map(FIELD_RE.match, read_lines(path))
            if m and m.group(1).lower() == "assumed"]


def spec_next(feature_dir, size):
    """The walk, review or fix pass the run lines still owe, or None when they owe nothing."""
    if size == "S":
        path = os.path.join(feature_dir, "request.md")
        if not os.path.isfile(path):
            return "no request.md: save the user's request in it verbatim, then the `assumed:` decisions"
        if not walked(read_lines(path)):
            return ("after the last build commit, walk each screen and probe each entry point the change adds "
                    "or changes, and write `**Walked:**` in request.md")
        return None
    path = os.path.join(feature_dir, "plan.md")
    if not os.path.isfile(path):
        return "no plan.md: write it (references/plan.md)"
    lines = read_lines(path)
    if not any(APPROVED_RE.match(s) for s in lines):
        return 'plan.md has no `**Approved**: <date> - user: "<their words>"` line: present it and stop'
    if owes_walk(lines) and not walked(lines):
        todo = (["use each screen as the user would"] if has_screen(lines) else []) + (
            [f"probe {', '.join(f'`{r}`' for r in routes(lines))} as a caller it allows and one it refuses"]
            if routes(lines) else [])
        return (f"run the app as the project's docs start it, {' and '.join(todo)}, and write "
                "`**Walked:**` in plan.md with what you did and what came back")
    sent = next((m for m in map(REVIEW_SENT_RE.match, lines) if m), None)
    if any(FIX_DONE_RE.match(s) for s in lines):
        return "the fix pass is recorded: move to `validate/3-code-review`"
    if not sent:
        return "at validate/2-review, send the fresh review (references/review.md)"
    if not os.path.isfile(os.path.join(feature_dir, "review.md")):
        return f"the review was sent at {sent.group(1)}; wait for it, then make the one fix pass"
    return "make the one fix pass, write `**Fix pass:** done - <what it changed>` in plan.md, commit"


def pr_view(pr):
    """The PR as GitHub has it now, or {} when gh cannot say."""
    try:
        p = subprocess.run(["gh", "pr", "view", pr.split()[0], "--json",
                            "state,isDraft,headRefName,headRefOid,baseRefName"],
                           capture_output=True, text=True, timeout=10)
        return json.loads(p.stdout) if p.returncode == 0 else {}
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return {}


def write_stage(path, stage, extra=()):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if STAGE_LINE_RE.search(text):
        text = STAGE_LINE_RE.sub(f"stage: {stage}", text, count=1)
    else:
        text = text.rstrip("\n") + f"\nstage: {stage}\n"
    for line in extra:
        text = text.rstrip("\n") + f"\n{line}\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def close_if_over(path, fields):
    """Move the run to `done` when its PR is merged or closed; return the PR's state then, else None."""
    pr = (fields.get("pr") or "").split()
    if not pr or not pr[0].startswith("http") or fields.get("stage") == "done" or pr[0] in fields["closed"]:
        return None
    state = pr_view(pr[0]).get("state")
    if state not in ("MERGED", "CLOSED"):
        return None
    write_stage(path, "done", [f"closed: {pr[0]}"])
    return state.lower()


def close_finished(root):
    """Close every open run whose PR is over; return the names of the runs it closed."""
    base = os.path.join(root, ".specs", "features")
    closed = []
    for name in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        path = os.path.join(base, name, "sail.md")
        if os.path.isfile(path):
            state = close_if_over(path, read_sail(path)[0])
            if state:
                print(f"`{name}`: its PR is {state}, run moved to done")
                closed.append(name)
    return closed


def gate_lines(feature, size, stage, order, gates):
    """The gate checklist, then the names that cannot be compared and the gates with no line."""
    out = [f"  gate: {g}" for g in gates]
    bad = [g for g in gates if not GATE_RE.match(g)]
    if bad:
        out.append(f"  WARN {len(bad)} gate line(s) not in the form `<name> (<scope>) - <ran|skipped|red> - found <n> - "
                   f"<result>`, first: `{bad[0][:60]}`. Names: {', '.join(GATES['M'])}, project/<name>; "
                   "a push, CI result, review or merge is an `event:` line")
    if order.index(stage) >= order.index("pr"):
        seen = {re.split(r"\s+-\s+|\s*\(", g, maxsplit=1)[0] for g in gates}
        missing = [g for g in GATES[size] if g not in seen]
        if missing:
            out.append(f"  WARN no gate line for: {', '.join(missing)}; rename the line if it ran under another name, else run it or record why it was skipped")
    return out


def unentered(fields):
    """Amendments recorded with no move back to plan/build yet."""
    return max(0, fields["amendment"] - fields["reopened"])


def amendment_error(feature, fields, order, size):
    target = AMEND_TARGET[size]
    if unentered(fields) and order.index(fields["stage"]) > order.index(target):
        n = fields["amendment"]
        return (f"`{feature}`: amendment {n} is recorded but the run is still at `{fields['stage']}`; "
                f"scope that grew goes back: `--stage {target}`, then every stage runs again for the new commits")
    return None


def misfiled_amendment(path):
    return next((line.strip() for line in read_lines(path) if MISFILED_RE.match(line)), None)


def first_validate(order):
    return next(s for s in order if s.startswith("validate/"))


def status_line(stage, pr):
    """The line every turn-ending message opens with from Validate on (SKILL.md, rule 7)."""
    where = f"{pr.split()[0]} (body current|body updated)" if pr else "no PR yet"
    return f"{stage} · {where} · next: <one action> - <me or you>"


def report(root):
    base = os.path.join(root, ".specs", "features")
    if not os.path.isdir(base):
        return [], []
    lines, errors = [], []
    for feature in sorted(os.listdir(base)):
        path = os.path.join(base, feature, "sail.md")
        if not os.path.isfile(path):
            continue
        fields, assumed, gates = read_sail(path)
        missing = [k for k in ("goal", "size", "base", "stage") if not fields.get(k)]
        if missing:
            errors.append(f"`{feature}`: sail.md has no {', '.join(missing)} line")
            continue
        size, stage = fields["size"].upper(), fields["stage"]
        if size not in STAGES:
            errors.append(f"`{feature}`: size `{fields['size']}` is not XS, S, M or L")
            continue
        order = [s for s, _ in STAGES[size]]
        if stage not in order:
            errors.append(f"`{feature}`: stage `{stage}` is not a {size} stage: {', '.join(order)}")
            continue
        if stage == "done":
            continue
        err = amendment_error(feature, fields, order, size)
        if err:
            errors.append(err)
        misfiled = misfiled_amendment(path)
        if misfiled:
            errors.append(f"`{feature}`: `{misfiled[:60]}` hides a scope amendment from the guard; "
                          'write it as `amendment: <n> - <new scope> - user: "<their words>"`')
        i = order.index(stage)
        owes = dict(STAGES[size])[stage]
        decisions = [(a, "sail.md") for a in assumed]
        decisions += [(a, "request.md") for a in request_assumed(os.path.join(base, feature))]
        out = [f"`{feature}` ({size}, base {fields['base']}, {len(decisions)} assumed)",
               f"  goal: {fields['goal']}",
               f"  stage {stage}: {owes}",
               f"  then: {order[i + 1]}"]
        if fields.get("pr"):
            out.append(f"  pr: {fields['pr']}")
        if stage in order[order.index(first_validate(order)):]:
            out.append(f"  status line: {status_line(stage, fields.get('pr'))}")
        out += gate_lines(feature, size, stage, order, gates)
        events = fields["events"]
        if len(events) > EVENTS_SHOWN:
            out.append(f"  {len(events) - EVENTS_SHOWN} earlier events in sail.md")
        out += [f"  event: {e}" for e in events[-EVENTS_SHOWN:]]
        out += [f"  follow-up (fix here or raise?): {u}" for u in fields["follow-up"]]
        if fields["fixed"]:
            out.append(f"  {fields['fixed']} findings fixed in this PR (sail.md), not decisions")
        out += [f"  assumed ({src}): {a}" for a, src in decisions]
        if size != "XS" and stage in SPEC_STAGES:
            step = spec_next(os.path.join(base, feature), size)
            if step:
                out.append(f"  next: {step}")
        lines.append("\n".join(out))
    return lines, errors


def set_stage(root, stage, feature=None):
    """Rewrite the stage line of one run's sail.md; return an error message, or None once written."""
    base = os.path.join(root, ".specs", "features")
    runs = []
    if os.path.isdir(base):
        for name in sorted(os.listdir(base)):
            path = os.path.join(base, name, "sail.md")
            if os.path.isfile(path) and (feature or read_sail(path)[0].get("stage") != "done"):
                runs.append(name)
    if feature:
        if feature not in runs:
            return f"no sail.md for `{feature}` under .specs/features/"
    elif len(runs) != 1:
        found = ", ".join(runs) or "none"
        return f"--stage needs --feature when there is not exactly one open run (open: {found})"
    else:
        feature = runs[0]
    path = os.path.join(base, feature, "sail.md")
    fields = read_sail(path)[0]
    size = fields.get("size", "").upper()
    if size not in STAGES:
        return f"`{feature}`: sail.md has no valid size line; write it before moving the stage"
    order = [s for s, _ in STAGES[size]]
    if stage not in order:
        return f"`{feature}`: stage `{stage}` is not a {size} stage: {', '.join(order)}"
    current = fields.get("stage")
    at = order.index(current) if current in order else -1
    target = order.index(AMEND_TARGET[size])
    reopen = unentered(fields) if stage != "done" and (order.index(stage) <= target or at <= target) else 0
    if unentered(fields) and stage != "done" and not reopen:
        return (f"`{feature}`: amendment {fields['amendment']} has not gone back yet; "
                f"`--stage {AMEND_TARGET[size]}` first (or `done` to end the run)")
    if stage != "done" and order.index(stage) > at + 1:
        nxt = order[at + 1]
        skipped = ", ".join(order[at + 1:order.index(stage)])
        return (f"`{feature}`: `{current or 'no stage'}` -> `{stage}` skips {skipped}; "
                f"move to `{nxt}` first and do or decide what it owes")
    write_stage(path, stage, [f"reopened: amendment {k} - {stage}"
                              for k in range(fields["reopened"] + 1, fields["reopened"] + reopen + 1)])
    print(f"`{feature}`: stage set to {stage}")
    if fields.get("pr") and stage != "done" and order.index(stage) < at:
        print(f"`{feature}`: scope amendment on an open PR: every stage from {stage} to dock runs again, "
              "scoped to the new commits; walk, Validate gates, the project's gates and its steps "
              "before ready are owed again for the diff as it now stands; update the PR body")
    return None


def main(argv=None):
    p = argparse.ArgumentParser(prog="sail_next.py", description="Print what each Sail run still owes.")
    p.add_argument("--root", default=".", help="project root that contains .specs/ (default: current dir)")
    p.add_argument("--stage", help="move the run to this stage, then print the report")
    p.add_argument("--feature", help="the run --stage applies to, when more than one is open")
    args = p.parse_args(argv)
    if args.feature and not args.stage:
        p.error("--feature only goes with --stage")
    closed = close_finished(args.root)
    if args.stage:
        target = args.feature or (closed[0] if len(closed) == 1 else None)
        if target not in closed:
            err = set_stage(args.root, args.stage, args.feature)
        elif args.stage == "done":
            err = None
        else:
            err = (f"`{target}`: its PR is over, so the run was closed instead of moved to `{args.stage}`; "
                   f"to reopen it for new work, run `--stage {args.stage} --feature {target}` again")
        if err:
            print(f"ERROR {err}")
            return 2
    lines, errors = report(args.root)
    for e in errors:
        print(f"ERROR {e}")
    print("\n\n".join(lines) if lines else "sail_next: no open Sail run under .specs/features/")
    return 1 if errors else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
