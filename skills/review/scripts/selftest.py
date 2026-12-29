#!/usr/bin/env python3
"""
selftest.py - checks what review_ws.py sends to GitHub when it posts, approves with comments and
replies, with every `gh` and git call replaced, so nothing leaves the machine.

Usage: python3 <review-dir>/scripts/selftest.py
Exit codes: 0 every case passed, 1 a case failed.
"""
import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import review_ws as ws  # noqa: E402

THREAD = {"id": "T1", "isResolved": True, "isOutdated": False, "path": "a.py", "line": 3,
          "comments": {"nodes": [{"databaseId": 9, "author": {"login": "me"}, "body": "why?", "createdAt": ""}]}}


def workspace(**drafts):
    state = Path(tempfile.mkdtemp(prefix="review-selftest-")) / ".review"
    state.mkdir()
    ws.save(state / "status.json", {"pr": 5, "rounds": [
        {"head": "h", "comments": [{"id": "c1", "thread_id": "T1"}]}]})
    ws.save(state / "drafts.json", {"head": "h", **drafts})
    return state


def call(fn, *args):
    """(what was sent to gh, what was printed, the exit message or None)"""
    sent = []

    def gh_json(*a, cwd=None, stdin=None):
        sent.append((a, json.loads(stdin) if stdin else None))
        if "graphql" in a:
            return {"data": {"addPullRequestReviewThreadReply": {"comment": {"url": "u"}}}}
        return {"id": 1, "html_url": "u"} if stdin else []

    ws.gh_json, ws.viewer, ws.threads = gh_json, lambda: "me", lambda main, pr: [THREAD]
    ws.main_checkout, ws.owner_repo = lambda: Path("."), lambda main: ("o", "r")
    ws.dirty_files, ws.fetch_head, ws.anchors = lambda wt: [], lambda main, pr: "h", lambda wt, pr: {"a.py": {3}}
    out, stop = io.StringIO(), None
    with contextlib.redirect_stdout(out):
        try:
            fn(*args)
        except SystemExit as e:
            stop = str(e.code)
    return sent, out.getvalue(), stop


DRAFT = {"id": "c2", "path": "a.py", "line": 3, "body": "off by one", "status": "draft"}


def case_post_without_a_summary_sends_no_body():
    sent, _, stop = call(ws.post, workspace(comments=[DRAFT]), None)
    payload = sent[0][1]
    assert stop is None and "body" not in payload and len(payload["comments"]) == 1, (stop, payload)


def case_approve_with_the_drafts():
    sent, _, stop = call(ws.post, workspace(comments=[DRAFT], summary="looks right"), "APPROVE")
    payload = sent[0][1]
    assert stop is None and payload["event"] == "APPROVE" and payload["body"] == "looks right", (stop, payload)
    assert len(payload["comments"]) == 1, payload


def case_nothing_to_post_is_refused():
    sent, _, stop = call(ws.post, workspace(comments=[]), None)
    assert not sent and "nothing to post" in stop, (sent, stop)


def case_reply_reaches_the_drafts_thread():
    for target in ("c1", "T1"):
        sent, out, stop = call(ws.reply, workspace(), target, "fixed, thanks")
        assert stop is None and "t=T1" in sent[0][0] and "b=fixed, thanks" in sent[0][0], (sent, stop)
        assert "a.py:3" in out, out


def case_reply_refuses_lint_errors_unknown_threads_and_repeats():
    for state, target, body, why in ((workspace(lint=["--no-exclamation"]), "c1", "thanks!", "lint errors"),
                                     (workspace(), "c9", "ok", "no thread c9"),
                                     (workspace(), "c1", "why?", "already the last comment")):
        sent, _, stop = call(ws.reply, state, target, body)
        assert not sent and why in stop, (sent, stop)


def main():
    cases = [(n, f) for n, f in globals().items() if n.startswith("case_")]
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
