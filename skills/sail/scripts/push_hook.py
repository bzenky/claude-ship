#!/usr/bin/env python3
"""
push_hook.py - PreToolUse hook on Bash: two checks before a `git push` of a Sail run's branch.

- An `amendment:` line whose run has not gone back to plan or build refuses the push until it has.
- A push to a PR that is ready for review is refused once per HEAD when it carries commits of its own,
  with those commits listed: the run asks the user, or repeats the push when they already approved it.
  A push that only brings the base in goes through, since resolving conflicts is what the user asked for.

The run is found as status_hook.py finds it, and the push counts only when it is for that PR's branch;
any other branch or repository is left alone.

Input: the PreToolUse hook JSON on stdin (cwd, transcript_path, session_id, tool_input.command).
Output: nothing, or a `deny` decision with the reason. Always exits 0: a hook error, or a `gh` that
cannot answer, never blocks a push.
"""

import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sail_next import amendment_error  # noqa: E402
from status_hook import pr_view, session_run, stage_order  # noqa: E402

GIT = r"(?:^|[;&|(\n])\s*git\s+(?:-C\s+(\S+)\s+|-c\s+\S+\s+)*"
PUSH_RE = re.compile(GIT + r"push\b([^;&|\n]*)")
COMMIT_RE = re.compile(GIT + r"(?:commit|cherry-pick|revert|am)\b")
CD_RE = re.compile(r"(?:^|[;&|(\n])\s*cd\s+(\"[^\"]+\"|'[^']+'|[^\s;&|)]+)")


def git(cwd, *args):
    p = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, timeout=10)
    return p.stdout.strip() if p.returncode == 0 else None


def push_dir(cwd, before, dash_c):
    for path in [m.group(1) for m in CD_RE.finditer(before)] + ([dash_c] if dash_c else []):
        cwd = os.path.join(cwd, os.path.expanduser(path.strip("\"'")))
    return cwd


def own_commits(cwd, before, view):
    """What the push adds besides the base: commit lines, [] for a base merge alone."""
    commits = len(COMMIT_RE.findall(before))
    if commits > (1 if git(cwd, "rev-parse", "-q", "--verify", "MERGE_HEAD") else 0):
        return ["the commit made in this same command"]
    out = git(cwd, "log", "--no-merges", "--format=%h %s", "HEAD",
              "--not", view["headRefOid"], f"origin/{view['baseRefName']}")
    return ["commits git could not compare with the PR's head"] if out is None else out.splitlines()


def first_time(session, head):
    """True the first time this session tries to push this HEAD to a ready PR."""
    path = os.path.join(tempfile.gettempdir(), f"ship-ready-push-{re.sub(r'[^A-Za-z0-9-]', '', session)}")
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            if f.read() == head:
                return False
    with open(path, "w", encoding="utf-8") as f:
        f.write(head)
    return True


def check(hook):
    command = (hook.get("tool_input") or {}).get("command") or ""
    push = PUSH_RE.search(command)
    if not push:
        return None
    before = command[:push.start()]
    cwd = push_dir(hook.get("cwd") or os.getcwd(), before, push.group(1))
    run = session_run(cwd, hook.get("transcript_path"))
    if not run:
        return None
    feature, fields, _ = run
    order, stage, pr = stage_order(fields), fields.get("stage"), fields.get("pr")
    if stage not in order or stage == "done":
        return None
    view = pr_view(pr) if pr else {}
    if pr:
        branch = view.get("headRefName")
        named = branch and re.search(rf"(?:^|[\s:/]){re.escape(branch)}(?:\s|$)", push.group(2))
        if not branch or view["state"] != "OPEN" or not (named or git(cwd, "branch", "--show-current") == branch):
            return None
    err = amendment_error(feature, fields, order, fields["size"].upper())
    if err:
        return f"Sail scope amendment, push refused: {err}."
    if not pr or view["isDraft"]:
        return None
    own = own_commits(cwd, before, view)
    if own and first_time(hook.get("session_id") or "", git(cwd, "rev-parse", "HEAD") or ""):
        return (f"Sail stop 4: {pr.split()[0]} is ready for review, and this push carries more than a merge of the "
                f"base: {'; '.join(own[:5])}. If the user approved pushing these commits, run the same command "
                "again; otherwise ask them first and end the turn. A request to resolve conflicts covers only the merge.")
    return None


def main():
    try:
        reason = check(json.load(sys.stdin))
    except Exception:  # a broken hook must never block a push
        return 0
    if reason:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                 "permissionDecisionReason": reason}}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
