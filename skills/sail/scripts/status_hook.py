#!/usr/bin/env python3
"""
status_hook.py - Stop hook for Sail. From Validate on, a message that ends a turn carries the status
line (rule 7), and an `amendment:` line sends the run back to plan or build in the turn it is written.
When either is missing the hook blocks the stop once and asks for it alone.

The run is the one this session last moved with `sail_next.py --stage` (or named with --feature);
a session that never ran sail_next.py is left alone, as is a run before Validate, at `done`, or whose
PR is merged or closed. The PR is only looked up when the hook is about to block.

Input: the Stop hook JSON on stdin (cwd, transcript_path, stop_hook_active).
Output: nothing, or {"decision": "block", "reason": ...}. Always exits 0: a hook error never
blocks a session.
"""

import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sail_next import STAGES, amendment_error, first_validate, read_sail, status_line  # noqa: E402

RUN_RE = re.compile(rb'sail_next\.py[^"\n]*?--feature[ =]+([\w.-]+)|`([\w.-]+)`: stage set to')
TAIL_BYTES = 2_000_000


def session_feature(data):
    found = None
    for m in RUN_RE.finditer(data):
        found = (m.group(1) or m.group(2)).decode()
    return found


def project_root(cwd):
    """The nearest folder at or above cwd that holds .specs/features: a session often sits in a subfolder."""
    d = os.path.abspath(cwd)
    while not os.path.isdir(os.path.join(d, ".specs", "features")):
        up = os.path.dirname(d)
        if up == d:
            return cwd
        d = up
    return d


def open_runs(root):
    base = os.path.join(root, ".specs", "features")
    if not os.path.isdir(base):
        return {}
    runs = {}
    for name in os.listdir(base):
        path = os.path.join(base, name, "sail.md")
        if os.path.isfile(path):
            runs[name] = read_sail(path)[0]
    return runs


def session_run(cwd, transcript_path):
    """(feature, fields, transcript) of the run this session is on, or None."""
    if not os.path.isfile(transcript_path or ""):
        return None
    with open(transcript_path, "rb") as f:
        data = f.read()
    if b"sail_next.py" not in data:
        return None
    runs = open_runs(project_root(cwd))
    feature = session_feature(data)
    if feature not in runs:
        live = [n for n, fl in runs.items() if fl.get("stage") not in (None, "done")]
        feature = live[0] if len(live) == 1 else None
    return (feature, runs[feature], data) if feature else None


def stage_order(fields):
    return [s for s, _ in STAGES.get(fields.get("size", "").upper(), [])]


def pr_view(pr):
    """The PR as GitHub has it now, or {} when gh cannot say."""
    try:
        p = subprocess.run(["gh", "pr", "view", pr.split()[0], "--json",
                            "state,isDraft,headRefName,headRefOid,baseRefName"],
                           capture_output=True, text=True, timeout=10)
        return json.loads(p.stdout) if p.returncode == 0 else {}
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return {}


def last_message(data):
    """The text the turn ended with: the text blocks after its last tool call."""
    texts = []
    for raw in data[-TAIL_BYTES:].splitlines():
        try:
            d = json.loads(raw)
        except ValueError:
            continue
        content = (d.get("message") or {}).get("content")
        if d.get("type") == "user":
            if isinstance(content, str) or any(
                    isinstance(c, dict) and c.get("type") == "text" for c in content or []):
                texts = []
            continue
        if d.get("type") != "assistant" or not isinstance(content, list):
            continue
        for c in content:
            if c.get("type") == "tool_use":
                texts = []
            elif c.get("type") == "text" and c.get("text", "").strip():
                texts.append(c["text"])
    return "\n".join(texts)


def has_status_line(text, pr):
    """Anywhere in the message: asking again for a line that is there but not first only repeats it."""
    for line in text.replace("*", "").replace("`", "").splitlines():
        if " · " in line and "next:" in line and (not pr or "body current" in line or "body updated" in line):
            return True
    return False


def check(hook):
    if hook.get("stop_hook_active"):
        return None
    run = session_run(hook.get("cwd") or os.getcwd(), hook.get("transcript_path"))
    if not run:
        return None
    feature, fields, data = run
    order, stage, pr = stage_order(fields), fields.get("stage"), fields.get("pr")
    if stage not in order or stage == "done":
        return None
    reason = amendment_error(feature, fields, order, fields["size"].upper())
    if reason:
        reason = f"Sail scope amendment: {reason}. Move it back now with sail_next.py and follow what it prints."
    elif order.index(stage) >= order.index(first_validate(order)):
        text = hook.get("last_assistant_message")
        if not isinstance(text, str):
            text = last_message(data)
        if text.strip() and not has_status_line(text, pr):
            reason = (f"Sail rule 7: `{feature}` is at `{stage}` and this turn ended without the status "
                      f"line. Send only that line, filled in, nothing else: {status_line(stage, pr)}")
    if not reason or (pr and pr_view(pr).get("state") in ("MERGED", "CLOSED")):
        return None
    return {"decision": "block", "reason": reason}


def main():
    try:
        out = check(json.load(sys.stdin))
    except Exception:  # a broken hook must never block the session
        return 0
    if out:
        print(json.dumps(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
