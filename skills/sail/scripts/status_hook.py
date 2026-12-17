#!/usr/bin/env python3
"""
status_hook.py - Stop hook for rule 7: from Validate on, every message that ends a turn opens with
the status line. When this session's Sail run is at Validate or later and the turn's last message
does not open with it, the hook blocks the stop once and asks for the line alone.

The run is the one this session last moved with `sail_next.py --stage` (or named with --feature);
a session that never ran sail_next.py is left alone, as is a run before Validate or `done`.

Input: the Stop hook JSON on stdin (cwd, transcript_path, stop_hook_active).
Output: nothing, or {"decision": "block", "reason": ...}. Always exits 0: a hook error never
blocks a session.
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sail_next import STAGES, first_validate, read_sail, status_line  # noqa: E402

RUN_RE = re.compile(rb'sail_next\.py[^"\n]*?--feature[ =]+([\w.-]+)|`([\w.-]+)`: stage set to')
TAIL_BYTES = 2_000_000


def session_feature(data):
    found = None
    for m in RUN_RE.finditer(data):
        found = (m.group(1) or m.group(2)).decode()
    return found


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
    first = next((line for line in text.splitlines() if line.strip()), "")
    first = first.replace("*", "").replace("`", "")
    if " · " not in first or "next:" not in first:
        return False
    return not pr or "body current" in first or "body updated" in first


def check(hook):
    if hook.get("stop_hook_active"):
        return None
    path = hook.get("transcript_path") or ""
    if not os.path.isfile(path):
        return None
    with open(path, "rb") as f:
        data = f.read()
    if b"sail_next.py" not in data:
        return None
    runs = open_runs(hook.get("cwd") or os.getcwd())
    feature = session_feature(data)
    if feature not in runs:
        live = [n for n, fl in runs.items() if fl.get("stage") not in (None, "done")]
        feature = live[0] if len(live) == 1 else None
    if not feature:
        return None
    fields = runs[feature]
    size, stage = fields.get("size", "").upper(), fields.get("stage")
    order = [s for s, _ in STAGES.get(size, [])]
    if stage not in order or stage == "done" or order.index(stage) < order.index(first_validate(order)):
        return None
    text = hook.get("last_assistant_message")
    if not isinstance(text, str):
        text = last_message(data)
    if not text.strip() or has_status_line(text, fields.get("pr")):
        return None
    return {"decision": "block",
            "reason": (f"Sail rule 7: `{feature}` is at `{stage}` and this turn ended without the status "
                       f"line. Send only that line, filled in, nothing else: "
                       f"{status_line(stage, fields.get('pr'))}")}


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
