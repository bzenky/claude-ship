#!/usr/bin/env python3
"""
selftest.py - checks Sail's scripts against throwaway runs: sail_next.py's report, the `assumed:`
list from both files, every rule `--stage` enforces and the walk/review/fix-pass steps it prints;
validate_plan.py on a good and a broken plan;
both hooks, with a fake `gh` and a real git repository. Each case runs the real script in a temp project
root.

Usage:
  python3 <sail-dir>/scripts/selftest.py

Exit codes: 0 every case passed, 1 a case failed (each failure is printed).
"""

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "sail_next.py")
HOOK = os.path.join(HERE, "status_hook.py")
PUSH_HOOK = os.path.join(HERE, "push_hook.py")

GOAL = "goal: `todo list --pending` shows open items only"
S_RUN = f"""{GOAL}
size: S
base: main
stage: validate/1-shared
assumed: size S - two files
assumed: base main - CLAUDE.md names it
assumed: feature folder list-filter - no ticket
"""
S_REQUEST = """# Request

Add --pending and --done flags to `todo list`.

assumed: the flags are mutually exclusive - both together is a guess
assumed: no match prints nothing and exits 0 - same as an empty store
assumed: output format unchanged - only filtering was asked for
assumed: the filter lives in cli.py - Store stays unchanged
"""
XS_RUN = f"""{GOAL}
size: XS
base: main
stage: build
"""


def project(runs):
    """runs: {feature: {"sail.md": text, "request.md": text}} -> project root."""
    root = tempfile.mkdtemp(prefix="sail-selftest-")
    for feature, files in runs.items():
        d = os.path.join(root, ".specs", "features", feature)
        os.makedirs(d)
        for name, text in files.items():
            with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                f.write(text)
    return root


def run(root, *args, script=SCRIPT, view=None):
    env = hook_env(root, view)
    p = subprocess.run([sys.executable, script, "--root", root, *args],
                       capture_output=True, text=True, env=env)
    return p.returncode, p.stdout + p.stderr


def stage_of(root, feature):
    with open(os.path.join(root, ".specs", "features", feature, "sail.md"), encoding="utf-8") as f:
        return next(l.split(":", 1)[1].strip() for l in f if l.startswith("stage:"))


def s_project():
    return project({"list-filter": {"sail.md": S_RUN, "request.md": S_REQUEST}})


def case_report_lists_both_files():
    code, out = run(s_project())
    assert code == 0, out
    assert "7 assumed" in out, out
    assert out.count("assumed (sail.md):") == 3, out
    assert out.count("assumed (request.md):") == 4, out
    assert "stage validate/1-shared:" in out and "then: validate/3-code-review" in out, out


def case_next_stage_moves_and_prints_what_it_owes():
    root = s_project()
    code, out = run(root, "--stage", "validate/3-code-review")
    assert code == 0, out
    assert stage_of(root, "list-filter") == "validate/3-code-review"
    assert "stage validate/3-code-review: `/code-review medium" in out, out


def case_same_stage_is_accepted():
    root = s_project()
    code, out = run(root, "--stage", "validate/1-shared")
    assert code == 0, out
    assert stage_of(root, "list-filter") == "validate/1-shared"


def case_skip_is_refused_and_file_kept():
    root = s_project()
    code, out = run(root, "--stage", "validate/4-judge")
    assert code == 2, out
    assert "skips validate/3-code-review" in out and "move to `validate/3-code-review` first" in out, out
    assert stage_of(root, "list-filter") == "validate/1-shared"


def case_guessed_name_is_refused_with_the_real_names():
    root = s_project()
    code, out = run(root, "--stage", "validate/7-reverify")
    assert code == 2, out
    assert "validate/7-reround" in out, out
    assert stage_of(root, "list-filter") == "validate/1-shared"


def case_back_for_a_reround_is_accepted():
    root = s_project()
    code, out = run(root, "--stage", "build")
    assert code == 0, out
    assert stage_of(root, "list-filter") == "build"


def case_back_with_an_open_pr_prints_the_amendment():
    root = project({"list-filter": {"sail.md": S_RUN.replace("stage: validate/1-shared", "stage: dock")
                                    + "pr: https://example.test/pr/1\n"}})
    code, out = run(root, "--stage", "build")
    assert code == 0 and "scope amendment" in out and "the project's gates" in out, out
    code, out = run(root, "--stage", "validate/0-rebase")
    assert code == 0 and "scope amendment" not in out, out


def case_back_without_a_pr_prints_no_amendment():
    root = s_project()
    code, out = run(root, "--stage", "build")
    assert code == 0 and "scope amendment" not in out, out


def case_done_ends_the_run_from_any_stage():
    root = s_project()
    code, out = run(root, "--stage", "done")
    assert code == 0, out
    assert stage_of(root, "list-filter") == "done"
    assert "no open Sail run" in out, out


def case_xs_has_its_own_stages():
    root = project({"tiny": {"sail.md": XS_RUN}})
    code, out = run(root, "--stage", "validate/4-judge")
    assert code == 2 and "is not a XS stage" in out, out
    code, out = run(root, "--stage", "validate/xs")
    assert code == 0, out
    assert stage_of(root, "tiny") == "validate/xs"


def case_two_open_runs_need_feature():
    root = project({"a": {"sail.md": S_RUN, "request.md": S_REQUEST},
                    "b": {"sail.md": S_RUN, "request.md": S_REQUEST}})
    code, out = run(root, "--stage", "validate/3-code-review")
    assert code == 2 and "open: a, b" in out, out
    code, out = run(root, "--stage", "validate/3-code-review", "--feature", "b")
    assert code == 0, out
    assert stage_of(root, "a") == "validate/1-shared"
    assert stage_of(root, "b") == "validate/3-code-review"


def case_a_finished_run_is_not_open():
    root = project({"old": {"sail.md": S_RUN.replace("validate/1-shared", "done")},
                    "new": {"sail.md": S_RUN, "request.md": S_REQUEST}})
    code, out = run(root, "--stage", "validate/3-code-review")
    assert code == 0, out
    assert stage_of(root, "new") == "validate/3-code-review"
    assert stage_of(root, "old") == "done"


def case_unknown_feature_is_refused():
    code, out = run(s_project(), "--stage", "validate/3-code-review", "--feature", "nope")
    assert code == 2 and "no sail.md for `nope`" in out, out


def case_feature_without_stage_is_a_usage_error():
    code, out = run(s_project(), "--feature", "list-filter")
    assert code == 2 and "--feature only goes with --stage" in out, out


def case_missing_goal_fails_the_read():
    root = project({"x": {"sail.md": S_RUN.replace(GOAL + "\n", "")}})
    code, out = run(root)
    assert code == 1 and "has no goal line" in out, out


def case_unknown_stage_in_file_fails_the_read():
    root = project({"x": {"sail.md": S_RUN.replace("validate/1-shared", "validate/8-repo")}})
    code, out = run(root)
    assert code == 1 and "stage `validate/8-repo` is not a S stage" in out, out


def case_missing_stage_line_starts_at_intake():
    root = project({"x": {"sail.md": S_RUN.replace("stage: validate/1-shared\n", "")}})
    code, out = run(root, "--stage", "plan", "--feature", "x")
    assert code == 2 and "move to `intake` first" in out, out
    code, out = run(root, "--stage", "intake", "--feature", "x")
    assert code == 0, out
    assert stage_of(root, "x") == "intake"


M_RUN = f"""{GOAL}
size: M
base: main
stage: build
"""
PLAN = """# List filter

**Approved**: 2026-12-04 - user: "ok, go"
**Break the plan:** round 1 - critical: 0, high: 0 - nothing changed
**Walked:** <each screen used>
**Review:** <sent at>
**Fix pass:** <done>

## Problem

Users scroll past done items to find open ones.

Open items are one command away.

## Shape

Reuses `Store.items`; the filter runs in `cli.py`, which the CLI tests reach.

1. `todo list --pending` -> `cli.py` (exists) - filters, prints

## Surface

| Route | In | Out | Status | Who |
| --- | --- | --- | --- | --- |
| `GET /items` | `status` | items | `200`, `401` | a signed-in user; others get 401 |

## Landing

None - nothing stored changes

## Criteria

### S1: list open items

1. WHEN the user runs `todo list --pending` THEN the CLI SHALL print only items whose status is open

## Out of scope

| Excluded | Why | Tested against |
| --- | --- | --- |
| sorting | not asked | criterion 1, read literally |

## Answers

- Q1 flags exclusive: "yes" - criterion 1

**Open questions:** none

## Sources

- request - what it settles
"""


def m_project(plan=PLAN):
    return project({"list-filter": {"sail.md": M_RUN, "plan.md": plan}})


def case_s_has_no_fresh_review_stage():
    root = s_project()
    code, out = run(root, "--stage", "validate/2-review")
    assert code == 2 and "is not a S stage" in out, out


def case_m_build_owes_the_walk_with_its_routes():
    code, out = run(m_project())
    assert code == 0, out
    assert "next: run the app" in out and "probe `/items`" in out, out


def case_m_walked_then_owes_the_review():
    plan = PLAN.replace("**Walked:** <each screen used>", "**Walked:** GET /items as alice 200, as anon 401")
    code, out = run(m_project(plan))
    assert "send the fresh review" in out, out


def case_m_review_sent_then_fix_pass_closes():
    plan = PLAN.replace("**Walked:** <each screen used>", "**Walked:** probed").replace(
        "**Review:** <sent at>", "**Review:** sent at abc1234")
    code, out = run(m_project(plan))
    assert "sent at abc1234; wait for it" in out, out
    code, out = run(m_project(plan.replace("**Fix pass:** <done>", "**Fix pass:** done - no changes needed")))
    assert "move to `validate/3-code-review`" in out, out


def case_m_unapproved_plan_stops():
    code, out = run(m_project(PLAN.replace('**Approved**: 2026-12-04 - user: "ok, go"', "**Approved**: <date>")))
    assert "present it and stop" in out, out


def validate(plan):
    root = m_project(plan)
    return run(root, "list-filter", script=os.path.join(HERE, "validate_plan.py"))


def case_validate_passes_a_good_plan():
    code, out = validate(PLAN)
    assert code == 0 and "validate_plan: OK" in out, out


def case_validate_catches_what_makes_a_plan_lie():
    broken = (PLAN.replace("SHALL print", "prints")
                  .replace("`200`, `401`", "`200`")
                  .replace("criterion 1, read literally", "")
                  .replace("**Open questions:** none", "**Open questions:** Q2 colours?")
                  .replace("None - nothing stored changes",
                           "| One-way door | Literal shape | Alternative rejected |\n| --- | --- | --- |\n| new column | `done_at` | |")
                  .replace("**Break the plan:** round 1 - critical: 0, high: 0 - nothing changed", "**Break the plan:** <round>"))
    code, out = validate(broken)
    assert code == 1, out
    for needle in ("criterion 1 has no SHALL", "a caller who may not", "names no criterion it was tested against",
                   "Open questions", "literal shape and the alternative", "run the break round"):
        assert needle in out, (needle, out)


def case_validate_needs_the_break_round_without_a_door():
    code, out = validate(PLAN.replace("**Break the plan:** round 1 - critical: 0, high: 0 - nothing changed",
                                      "**Break the plan:** <round>"))
    assert code == 1 and "run the break round" in out, out


def case_status_line_from_validate_on():
    root = s_project()
    code, out = run(root)
    assert code == 0 and "status line: validate/1-shared · no PR yet · next:" in out, out
    with open(os.path.join(root, ".specs", "features", "list-filter", "sail.md"), "a", encoding="utf-8") as f:
        f.write("pr: https://example.test/pr/7\n")
    code, out = run(root)
    assert "status line: validate/1-shared · https://example.test/pr/7 (body current|body updated)" in out, out
    code, out = run(root, "--stage", "build")
    assert "status line" not in out, out


def dock_project(extra):
    run_md = S_RUN.replace("stage: validate/1-shared", "stage: dock") + "pr: https://example.test/pr/7\n" + extra
    return project({"list-filter": {"sail.md": run_md, "request.md": S_REQUEST}})


AMEND = 'amendment: 1 - mail suppression too - user: "fix it here"\n'


def case_amendment_in_dock_fails_the_report():
    code, out = run(dock_project(AMEND))
    assert code == 1 and "amendment 1 is recorded but the run is still at `dock`" in out, out
    assert "`--stage build`" in out, out


def case_amendment_refuses_every_move_but_back_and_done():
    root = dock_project(AMEND)
    for stage in ("dock", "pr", "validate/8-commands"):
        code, out = run(root, "--stage", stage)
        assert code == 2 and "has not gone back yet" in out, (stage, out)
        assert stage_of(root, "list-filter") == "dock", out
    code, out = run(root, "--stage", "done")
    assert code == 0 and stage_of(root, "list-filter") == "done", out


def case_moving_back_enters_the_amendment():
    root = dock_project(AMEND)
    code, out = run(root, "--stage", "build")
    assert code == 0 and "scope amendment on an open PR" in out, out
    with open(os.path.join(root, ".specs", "features", "list-filter", "sail.md"), encoding="utf-8") as f:
        assert f.read().count("reopened: amendment 1 - build") == 1
    code, out = run(root, "--stage", "validate/0-rebase")
    assert code == 0, out
    code, out = run(root)
    assert code == 0 and "is recorded but" not in out, out


def case_second_amendment_needs_its_own_move_back():
    root = dock_project(AMEND + "reopened: amendment 1 - build\n"
                        'amendment: 2 - reviewer asked for more - user: "ok"\n')
    code, out = run(root)
    assert code == 1 and "amendment 2 is recorded" in out, out
    code, out = run(root, "--stage", "build")
    with open(os.path.join(root, ".specs", "features", "list-filter", "sail.md"), encoding="utf-8") as f:
        text = f.read()
    assert code == 0 and "reopened: amendment 2 - build" in text and text.count("reopened:") == 2, (out, text)


def case_amendment_written_at_the_target_moves_on():
    run_md = S_RUN.replace("stage: validate/1-shared", "stage: build") + AMEND
    root = project({"list-filter": {"sail.md": run_md, "request.md": S_REQUEST}})
    code, out = run(root, "--stage", "validate/0-rebase")
    assert code == 0 and stage_of(root, "list-filter") == "validate/0-rebase", out
    code, out = run(root)
    assert code == 0, out


def transcript(root, final_text, moved=True):
    """A session that moved the run with sail_next.py, then ended a turn with final_text."""
    lines = [{"type": "user", "message": {"role": "user", "content": "go"}}]
    if moved:
        lines += [
            {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "id": "t1", "name": "Bash",
             "input": {"command": "python3 sail_next.py --stage dock --feature list-filter"}}]}},
            {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1",
             "content": "`list-filter`: stage set to dock"}]}}]
    lines.append({"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": final_text}]}})
    path = os.path.join(root, "session.jsonl")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(json.dumps(l) for l in lines) + "\n")
    return path


def hook_env(root, view=None):
    """PATH with a `gh` that answers `pr view` with view, or fails when view is None."""
    bin_dir = os.path.join(root, "bin")
    os.makedirs(bin_dir, exist_ok=True)
    with open(os.path.join(bin_dir, "gh"), "w", encoding="utf-8") as f:
        f.write("#!/bin/sh\n" + (f"cat <<'EOF'\n{json.dumps(view)}\nEOF\n" if view else "exit 1\n"))
    os.chmod(os.path.join(bin_dir, "gh"), 0o755)
    return dict(os.environ, PYTHONDONTWRITEBYTECODE="1", TMPDIR=root, PATH=bin_dir + os.pathsep + os.environ["PATH"])


def hook(root, path, active=False, view=None, cwd=None):
    p = subprocess.run([sys.executable, HOOK], capture_output=True, text=True, env=hook_env(root, view),
                       input=json.dumps({"cwd": cwd or root, "transcript_path": path, "stop_hook_active": active}))
    assert p.returncode == 0, p.stderr
    return p.stdout


DOCK_LINE = "dock · https://example.test/pr/7 (body current) · next: wait for CI - me\n\nCI is running."


def case_hook_blocks_a_dock_turn_without_the_status_line():
    root = dock_project("")
    out = hook(root, transcript(root, "CI is still running; I'll pick up when it reports."))
    reason = json.loads(out)["reason"]
    assert "dock · https://example.test/pr/7 (body current|body updated) · next:" in reason, out


def case_hook_passes_a_turn_with_the_status_line():
    root = dock_project("")
    assert hook(root, transcript(root, DOCK_LINE)) == ""
    assert hook(root, transcript(root, "**" + DOCK_LINE.replace("\n", "**\n", 1))) == ""


def case_hook_blocks_without_a_pr_too():
    root = s_project()
    out = hook(root, transcript(root, "The suite is running in the background."))
    assert "validate/1-shared · no PR yet · next:" in json.loads(out)["reason"], out
    assert hook(root, transcript(root, "validate/1-shared · no PR yet · next: read the suite - me")) == ""


def case_hook_wants_the_body_slot_once_a_pr_is_open():
    root = dock_project("")
    out = hook(root, transcript(root, "dock · https://example.test/pr/7 · next: wait for CI - me"))
    assert '"block"' in out, out


def case_hook_stays_quiet_before_validate_after_done_and_on_a_retry():
    root = dock_project("")
    path = transcript(root, "CI is running.")
    assert hook(root, path, active=True) == ""
    for stage in ("build", "done"):
        run(root, "--stage", stage)
        assert hook(root, path) == "", stage


def case_hook_ignores_a_session_that_never_ran_sail():
    root = dock_project("")
    assert hook(root, transcript(root, "Here is the answer.", moved=False)) == ""


def case_hook_accepts_the_line_below_the_answer():
    root = dock_project("")
    assert hook(root, transcript(root, "CI is running.\n\n" + DOCK_LINE)) == ""


def case_hook_leaves_a_merged_or_closed_pr_alone():
    root = dock_project("")
    path = transcript(root, "Here is the answer.")
    assert hook(root, path, view={"state": "OPEN"}) != ""
    for state in ("MERGED", "CLOSED"):
        root = dock_project("")
        assert hook(root, transcript(root, DOCK_LINE), view={"state": state}) == "", state
        assert stage_of(root, "list-filter") == "done", state


def case_merged_pr_closes_the_run_once():
    root, over = dock_project(""), {"state": "MERGED"}
    assert "moved to done" not in run(root, view={"state": "OPEN"})[1]
    assert "moved to done" not in run(root)[1] and stage_of(root, "list-filter") == "dock"
    code, out = run(root, "--stage", "build", view=over)
    assert code == 2 and "closed instead of moved" in out and stage_of(root, "list-filter") == "done", out
    code, out = run(root, "--stage", "build", "--feature", "list-filter", view=over)
    assert code == 0 and stage_of(root, "list-filter") == "build", out
    code, out = run(root, view=over)
    assert code == 0 and stage_of(root, "list-filter") == "build", out


def case_done_on_a_merged_pr_leaves_the_other_open_run_alone():
    root = project({"list-filter": {"sail.md": S_RUN.replace("validate/1-shared", "dock") + "pr: https://example.test/pr/7\n"},
                    "other": {"sail.md": XS_RUN}})
    code, out = run(root, "--stage", "done", view={"state": "MERGED"})
    assert code == 0 and stage_of(root, "list-filter") == "done" and stage_of(root, "other") == "build", out


def case_a_note_under_pr_keeps_the_url():
    code, out = run(dock_project("pr: ready for review 2026-01-02\n"))
    assert "pr: https://example.test/pr/7" in out and "event: ready for review" in out, out


def case_gate_names_are_checked_and_missing_gates_listed():
    good = "".join(f"gate: {g} - ran - found 0 - ok\n" for g in
                   ("tests", "walk", "shared-output", "code-review", "judge", "verifier (round 2)", "project/audit"))
    code, out = run(dock_project(good + "gate: repo-commands - skipped - docs only\n"))
    assert code == 0 and "WARN" not in out, out
    code, out = run(dock_project(good + "gate: push abc123 - checks green\n"))
    assert code == 0 and "WARN 1 gate line(s)" in out and "`push abc123" in out, out
    assert "no gate line for: repo-commands;" in out, out
    code, out = run(s_project())
    assert "no gate line" not in out, out


def case_fixes_and_old_events_stay_out_of_the_decisions():
    extra = "fixed: held Enter - XS, form.py\nassumed: fixed the label in this PR - XS, form.py\n"
    code, out = run(dock_project(extra + "assumed: fixed fee kept - the ticket says so\n"
                                 + "follow-up: slow query - S, db.py - risk low: ordering - b: other ticket\n"
                                 + "".join(f"event: push {i}\n" for i in range(7))))
    assert "8 assumed" in out and "2 findings fixed in this PR" in out and "held Enter" not in out, out
    assert "follow-up (fix here or raise?): slow query - S, db.py - risk low" in out, out
    assert "fixed fee kept" in out and "2 earlier events" in out and "push 6" in out and "push 1\n" not in out, out


def case_hook_finds_the_run_from_a_subfolder():
    root = dock_project("")
    sub = os.path.join(root, "app", "api")
    os.makedirs(sub)
    assert '"block"' in hook(root, transcript(root, "CI is running."), cwd=sub)


def case_hook_sends_an_amendment_back_even_with_the_status_line():
    root = dock_project(AMEND)
    assert "`--stage build`" in json.loads(hook(root, transcript(root, DOCK_LINE)))["reason"]
    run(root, "--stage", "build")
    assert hook(root, transcript(root, DOCK_LINE)) == ""


def case_misfiled_amendment_fails_the_report():
    code, out = run(dock_project("decision: scope amendment - mail too\n"))
    assert code == 1 and "hides a scope amendment" in out, out
    code, out = run(dock_project("gate: walk - ran - found 0 - scope amendment walked too\n"))
    assert code == 0, out


def git(root, *args):
    return subprocess.run(["git", "-C", root, "-c", "user.name=t", "-c", "user.email=t@example.test",
                           "-c", "commit.gpgsign=false", *args], check=True, capture_output=True, text=True).stdout.strip()


def commit(root, name):
    with open(os.path.join(root, name), "w", encoding="utf-8") as f:
        f.write(name)
    git(root, "add", name)
    git(root, "commit", "-q", "-m", f"add {name}")


def pushed_project(extra="", **view):
    """A run in Dock whose branch `feat` is pushed, with origin/main one commit ahead of it."""
    root = dock_project(extra)
    git(root, "init", "-q", "-b", "main")
    commit(root, "a")
    git(root, "checkout", "-q", "-b", "feat")
    commit(root, "b")
    head = git(root, "rev-parse", "HEAD")
    git(root, "checkout", "-q", "main")
    commit(root, "c")
    git(root, "update-ref", "refs/remotes/origin/main", "main")
    git(root, "checkout", "-q", "feat")
    return root, {"state": "OPEN", "isDraft": False, "headRefName": "feat", "headRefOid": head,
                  "baseRefName": "main", **view}


def push(root, view, command="git push origin HEAD", cwd=None):
    p = subprocess.run([sys.executable, PUSH_HOOK], capture_output=True, text=True, env=hook_env(root, view),
                       input=json.dumps({"cwd": cwd or root, "transcript_path": transcript(root, "x"), "session_id": "s1",
                                         "tool_input": {"command": command}}))
    assert p.returncode == 0 and not p.stderr, p.stderr
    return json.loads(p.stdout)["hookSpecificOutput"]["permissionDecisionReason"] if p.stdout else ""


def case_push_to_a_ready_pr_is_refused_once_per_head():
    root, view = pushed_project()
    commit(root, "fix1")
    assert "add fix1" in push(root, view)
    assert push(root, view) == ""
    commit(root, "fix2")
    assert "add fix2" in push(root, view)


def case_push_of_a_base_merge_goes_through():
    root, view = pushed_project()
    git(root, "merge", "-q", "--no-edit", "main")
    assert push(root, view) == ""
    commit(root, "fix")
    out = push(root, view)
    assert "add fix" in out and "add c" not in out, out


def case_push_sees_a_commit_made_in_the_same_command():
    root, view = pushed_project()
    assert "same command" in push(root, view, "git commit -qam fix && git push")
    git(root, "merge", "-q", "--no-commit", "--no-ff", "main")
    assert push(root, view, "git commit --no-edit && git push") == ""


def case_push_is_left_alone_when_it_is_not_to_a_ready_pr_of_the_run():
    root, view = pushed_project()
    commit(root, "fix")
    for other in ({"isDraft": True}, {"state": "MERGED"}):
        assert push(root, {**view, **other}) == "", other
    assert push(root, None) == ""
    for command in ("git stash push -m x", "echo 'then git push'", "git status"):
        assert push(root, view, command) == "", command
    git(root, "checkout", "-q", "-b", "other")
    assert push(root, view) == ""
    assert "add fix" in push(root, view, "git push origin HEAD:feat")


def case_push_follows_cd_and_dash_c():
    root, view = pushed_project()
    commit(root, "fix")
    elsewhere = tempfile.mkdtemp(prefix="sail-selftest-")
    assert push(root, view, f"cd {elsewhere} && git push") == ""
    assert push(root, view, f"git -C {elsewhere} push") == ""
    assert "add fix" in push(root, view, f"cd '{root}' && git push", cwd=elsewhere)


def case_push_with_an_open_amendment_is_refused_until_the_run_goes_back():
    root, view = pushed_project(AMEND, isDraft=True)
    for _ in range(2):
        assert "`--stage build`" in push(root, view)
    run(root, "--stage", "build")
    assert push(root, view) == ""


def main():
    cases = [(name, fn) for name, fn in globals().items() if name.startswith("case_")]
    failed = 0
    for name, fn in cases:
        try:
            fn()
        except AssertionError as e:
            failed += 1
            print(f"FAIL {name}\n{e}\n")
    print(f"selftest: {len(cases) - failed}/{len(cases)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
