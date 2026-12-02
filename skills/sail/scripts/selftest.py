#!/usr/bin/env python3
"""
selftest.py - checks sail_next.py against throwaway runs: the report, the `assumed:` list from both
files, and every rule `--stage` enforces. Each case runs the real script in a temp project root.

Usage:
  python3 <sail-dir>/scripts/selftest.py

Exit codes: 0 every case passed, 1 a case failed (each failure is printed).
"""

import os
import subprocess
import sys
import tempfile

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sail_next.py")

GOAL = "goal: `todo list --pending` shows open items only"
S_RUN = f"""{GOAL}
size: S
base: main
stage: validate/2-review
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


def run(root, *args):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run([sys.executable, SCRIPT, "--root", root, *args],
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
    assert "stage validate/2-review:" in out and "then: validate/3-code-review" in out, out


def case_next_stage_moves_and_prints_what_it_owes():
    root = s_project()
    code, out = run(root, "--stage", "validate/3-code-review")
    assert code == 0, out
    assert stage_of(root, "list-filter") == "validate/3-code-review"
    assert "stage validate/3-code-review: `/code-review medium" in out, out


def case_same_stage_is_accepted():
    root = s_project()
    code, out = run(root, "--stage", "validate/2-review")
    assert code == 0, out
    assert stage_of(root, "list-filter") == "validate/2-review"


def case_skip_is_refused_and_file_kept():
    root = s_project()
    code, out = run(root, "--stage", "validate/4-judge")
    assert code == 2, out
    assert "skips validate/3-code-review" in out and "move to `validate/3-code-review` first" in out, out
    assert stage_of(root, "list-filter") == "validate/2-review"


def case_guessed_name_is_refused_with_the_real_names():
    root = s_project()
    code, out = run(root, "--stage", "validate/7-reverify")
    assert code == 2, out
    assert "validate/7-reround" in out, out
    assert stage_of(root, "list-filter") == "validate/2-review"


def case_back_for_a_reround_is_accepted():
    root = s_project()
    code, out = run(root, "--stage", "build")
    assert code == 0, out
    assert stage_of(root, "list-filter") == "build"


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
    assert stage_of(root, "a") == "validate/2-review"
    assert stage_of(root, "b") == "validate/3-code-review"


def case_a_finished_run_is_not_open():
    root = project({"old": {"sail.md": S_RUN.replace("validate/2-review", "done")},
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
    root = project({"x": {"sail.md": S_RUN.replace("validate/2-review", "validate/8-repo")}})
    code, out = run(root)
    assert code == 1 and "stage `validate/8-repo` is not a S stage" in out, out


def case_missing_stage_line_starts_at_intake():
    root = project({"x": {"sail.md": S_RUN.replace("stage: validate/2-review\n", "")}})
    code, out = run(root, "--stage", "plan", "--feature", "x")
    assert code == 2 and "move to `intake` first" in out, out
    code, out = run(root, "--stage", "intake", "--feature", "x")
    assert code == 0, out
    assert stage_of(root, "x") == "intake"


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
