#!/usr/bin/env python3
"""Per-PR review workspace, so reviews in parallel threads never share files.

  review_ws.py setup <pr|url|ticket>...           worktree + .review/ state per PR, who else is reviewing; prints JSON
  review_ws.py clone-deps <worktree> <dir:lock>...  reuse the main checkout's dependency folder
  review_ws.py lock <name> -- <command...>          run a command that must not overlap across threads
  review_ws.py run <state> <name> [--lock L] -- <command...>
                                                    output to <state>/logs/<name>.log, prints exit code and tail
  review_ws.py clean <worktree>                     fails if anything outside .review/ changed
  review_ws.py lint <state> [voice flags]           checks drafts.json: evidence, anchors, voice, overlap with
                                                    open threads
  review_ws.py post <state> [--event E]             lints, checks the head, posts drafts.json as one review;
                                                    --event APPROVE approves with the drafts as its comments
  review_ws.py approve <state> <body>               posts an APPROVE on the checked head; drafts.json untouched
  review_ws.py reply <state> <draft id|thread id> <body>
                                                    lints the body, then answers in that review thread
  review_ws.py sync <state>                         pushes edited bodies of posted drafts to GitHub
  review_ws.py updates <state>                      new commits, CI, replies on our threads, other reviews
  review_ws.py resolve <state> (--all-mine | <draft id|thread id>...)

Voice flags (lint, or "lint" in drafts.json): --max-lines N --max-chars N --lowercase
--space-before-q --no-dash --no-exclamation --no-emoji --no-jargon --no-fix
"""
import fcntl
import filecmp
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

LOCK_DIR = Path.home() / ".cache" / "ship-review"
TAIL = 40
OPEN = ("draft", "kept")
THREADS_Q = """query($o:String!,$r:String!,$n:Int!){repository(owner:$o,name:$r){pullRequest(number:$n){
reviewThreads(first:100){nodes{id isResolved isOutdated path line
comments(first:50){nodes{databaseId author{login} body createdAt}}}}}}}"""


def sh(cmd, cwd=None, stdin=None):
    return subprocess.run(cmd, cwd=cwd, input=stdin, check=True, capture_output=True, text=True).stdout.strip()


def git(*args, cwd=None):
    return sh(["git", *args], cwd=cwd)


def gh_json(*args, cwd=None, stdin=None):
    out = sh(["gh", *args], cwd=cwd, stdin=stdin)
    return json.loads(out) if out else None


def main_checkout():
    return Path(git("rev-parse", "--path-format=absolute", "--git-common-dir")).parent


def owner_repo(main):
    url = git("remote", "get-url", "origin", cwd=main).rstrip("/").removesuffix(".git")
    owner, repo = re.split(r"[:/]", url)[-2:]
    return owner, repo


def resolve_pr(ref):
    """A PR number, #number, PR URL, or ticket key / text matched against open PRs."""
    m = re.fullmatch(r"#?(\d+)", ref) or re.search(r"/pull/(\d+)", ref)
    if m:
        return m.group(1)
    found = gh_json("pr", "list", "--state", "open", "--search", ref, "--json", "number,title,headRefName")
    key = re.compile(rf"(?<![\w-]){re.escape(ref)}(?!\d)", re.I)
    hits = [p for p in found if key.search(p["title"] + " " + p["headRefName"])]
    if len(hits) == 1:
        return str(hits[0]["number"])
    listing = "\n".join(f"  #{p['number']} {p['title']}" for p in hits) or "  none"
    sys.exit(f"{len(hits)} open PRs match {ref!r}; pass the PR number:\n{listing}")


def fetch_head(main, pr):
    # A ref per PR: FETCH_HEAD is shared, so parallel setups would read each other's fetch.
    git("fetch", "--quiet", "origin", f"+pull/{pr}/head:refs/review/{pr}", cwd=main)
    return git("rev-parse", f"refs/review/{pr}", cwd=main)


def new_work(main, pr, base, old, head):
    """What the author did since `old`: their own commits, apart from the base merges that came with them.

    A merge lists only the files whose content git's own merge would not have produced, which is where
    the author resolved a conflict or edited by hand; [] is a clean merge, None is a git too old to tell.
    """
    base_ref = f"refs/review/{pr}-base"
    try:
        git("fetch", "--quiet", "origin", f"+refs/heads/{base}:{base_ref}", cwd=main)
        merged = subprocess.run(["git", "merge-base", "--is-ancestor", head, base_ref], cwd=main).returncode == 0
        skip = [] if merged else ["--not", base_ref]
    except subprocess.CalledProcessError:  # the base branch is gone from the remote
        skip = []
    pushed_over = subprocess.run(["git", "merge-base", "--is-ancestor", old, head], cwd=main).returncode != 0
    own = git("log", "--no-merges", "--format=%h %an: %s", f"{old}..{head}", *skip, cwd=main).splitlines()
    merges = []
    for line in git("log", "--merges", "--format=%h %s", f"{old}..{head}", *skip, cwd=main).splitlines():
        try:
            files = git("show", "--remerge-diff", "--format=", "--name-only", line.split()[0], cwd=main).splitlines()
        except subprocess.CalledProcessError:
            files = None
        merges.append({"commit": line, "resolved_by_hand": files})
    return {"force_pushed": pushed_over, "commits": own, "merges": merges}


def load(path, default):
    return json.loads(path.read_text()) if path.exists() else default


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def viewer():
    return sh(["gh", "api", "user", "--jq", ".login"])


def threads(main, pr):
    o, r = owner_repo(main)
    data = gh_json("api", "graphql", "-f", f"query={THREADS_Q}", "-f", f"o={o}", "-f", f"r={r}", "-F", f"n={pr}")
    return data["data"]["repository"]["pullRequest"]["reviewThreads"]["nodes"]


def ci_summary(rollup):
    counts, failing = {}, []
    for c in rollup or []:
        res = (c.get("conclusion") or c.get("state") or c.get("status") or "?").upper()
        counts[res] = counts.get(res, 0) + 1
        if res in ("FAILURE", "ERROR", "TIMED_OUT", "CANCELLED", "ACTION_REQUIRED"):
            failing.append(c.get("name") or c.get("context"))
    return {"counts": counts, "failing": failing}


def activity(main, pr, me):
    view = gh_json("pr", "view", str(pr), "--json", "isDraft,reviewDecision,reviews,author", cwd=main)
    latest = {}
    for r in view["reviews"]:
        who, state = r["author"]["login"], r["state"]
        # As GitHub decides: a reply on a thread is a COMMENTED review and does not undo a change request.
        if state == "PENDING" or (state == "COMMENTED" and latest.get(who, {}).get("state", "COMMENTED") != "COMMENTED"):
            continue
        latest[who] = {"state": state, "at": r["submittedAt"], "commit": (r.get("commit") or {}).get("oid", "")[:10]}
    others = []
    for t in threads(main, pr):
        first = t["comments"]["nodes"][0]
        if not t["isResolved"] and first["author"]["login"] != me:
            others.append({"by": first["author"]["login"], "path": t["path"], "line": t["line"],
                           "outdated": t["isOutdated"], "body": first["body"][:160]})
    asked = [who for who, r in latest.items() if who != me and r["state"] == "CHANGES_REQUESTED"]
    return {"draft": view["isDraft"], "decision": view["reviewDecision"], "author": view["author"]["login"],
            "reviews": latest, "open_threads_by_others": others, "changes_requested_by": asked}


def setup_one(ref, me):
    pr = resolve_pr(ref)
    main = main_checkout()
    wt = main.parent / f"{main.name}-review-{pr}"
    head = fetch_head(main, pr)
    if wt.exists():
        dirty = git("status", "--porcelain", cwd=wt)
        if dirty:
            sys.exit(f"{wt} has uncommitted changes; restore them before re-checking:\n{dirty}")
        git("checkout", "--quiet", "--detach", head, cwd=wt)
        reused = True
    else:
        git("worktree", "add", "--quiet", "--detach", str(wt), head, cwd=main)
        reused = False

    exclude = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir", cwd=wt)) / "info" / "exclude"
    exclude.parent.mkdir(exist_ok=True)
    if "/.review/" not in (exclude.read_text() if exclude.exists() else "").splitlines():
        with exclude.open("a") as f:
            f.write("\n/.review/\n")

    state = wt / ".review"
    (state / "logs").mkdir(parents=True, exist_ok=True)
    meta = gh_json("pr", "view", str(pr), "--json", "number,title,headRefName,baseRefName,author,url,body", cwd=wt)
    meta["head"] = head
    save(state / "pr.json", meta)

    status = load(state / "status.json", {"pr": int(pr), "rounds": []})
    rounds = status["rounds"]
    previous = next((r["head"] for r in reversed(rounds) if r.get("review_id")), None)
    if not rounds or rounds[-1]["head"] != head:
        rounds.append({"head": head, "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    save(state / "status.json", status)

    repo = owner_repo(main)[1]
    profile = next((str(c) for c in (wt / ".claude" / "review-profile.md",
                                     Path.home() / ".claude" / "review-profiles" / f"{repo}.md") if c.exists()), None)
    return {"pr": int(pr), "worktree": str(wt), "state": str(state), "head": head, "base": meta["baseRefName"],
            "reused": reused, "round": len(rounds), "previous_head": previous, "main": str(main),
            "since_previous": new_work(main, pr, meta["baseRefName"], previous, head) if previous else None,
            "profile": profile, "activity": activity(main, pr, me)}


def setup(refs):
    me = viewer()
    out = [setup_one(r, me) for r in refs]
    print(json.dumps(out[0] if len(out) == 1 else out, indent=2))


def clone_deps(wt, pairs):
    wt, main = Path(wt), main_checkout()
    for pair in pairs:
        dep, lock_file = pair.split(":", 1)
        src, dst = main / dep, wt / dep
        lock_src, lock_dst = src.parent / lock_file, dst.parent / lock_file
        if dst.exists():
            print(f"{dep}: already present")
        elif not src.exists():
            print(f"{dep}: main checkout has none, install it")
        elif not lock_dst.exists() or not filecmp.cmp(lock_src, lock_dst, shallow=False):
            print(f"{dep}: {lock_file} differs from the main checkout, install it")
        else:
            # APFS clone on macOS and reflink on Linux copy no data blocks.
            flag = ["-cR"] if platform.system() == "Darwin" else ["-a", "--reflink=auto"]
            if subprocess.run(["cp", *flag, str(src), str(dst)]).returncode:
                shutil.copytree(src, dst, symlinks=True)
            print(f"{dep}: cloned from the main checkout")


def hold(name):
    LOCK_DIR.mkdir(parents=True, exist_ok=True)
    f = (LOCK_DIR / f"{name}.lock").open("a+")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        f.seek(0)
        print(f"waiting for {name}: held by {f.read().strip() or 'another review'}", flush=True)
        fcntl.flock(f, fcntl.LOCK_EX)
    f.seek(0)
    f.truncate()
    f.write(f"pid {os.getpid()} in {os.getcwd()} since {time.strftime('%H:%M:%S')}")
    f.flush()
    return f


def lock(name, cmd):
    with hold(name):
        sys.exit(subprocess.run(cmd).returncode)


def run(state, name, lock_name, cmd):
    log = Path(state) / "logs" / f"{name}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    held = hold(lock_name) if lock_name else None
    start = time.time()
    with log.open("w") as out:
        code = subprocess.run(cmd, stdout=out, stderr=subprocess.STDOUT).returncode
    if held:
        held.close()
    lines = log.read_text(errors="replace").splitlines()
    print(f"exit {code} in {time.time() - start:.0f}s, {len(lines)} lines in {log}")
    print("\n".join(lines[-TAIL:]))
    sys.exit(code)


def dirty_files(wt):
    out = git("status", "--porcelain", "--untracked-files=all", cwd=wt)
    return [l for l in out.splitlines() if l[3:].split("/")[0] != ".review"]


def clean(wt):
    dirty = dirty_files(wt)
    if dirty:
        sys.exit("worktree changed, restore before reporting:\n" + "\n".join(dirty))
    print("clean")


def ctx(state):
    state = Path(state)
    wt = state.parent
    pr = load(state / "status.json", None) or sys.exit(f"no status.json in {state}; run setup first")
    return state, wt, main_checkout(), pr["pr"]


def anchors(wt, pr):
    """Lines of the PR diff GitHub accepts a RIGHT-side comment on, per path."""
    ok, path, line = {}, None, 0
    for l in sh(["gh", "pr", "diff", str(pr)], cwd=wt).splitlines():
        if l.startswith("+++ "):
            path = l[6:] if l.startswith("+++ b/") else None
        elif l.startswith("@@"):
            line = int(re.search(r"\+(\d+)", l).group(1))
        elif path and l[:1] in (" ", "+"):
            ok.setdefault(path, set()).add(line)
            line += 1
    return ok


def strip_code(s):
    return re.sub(r"`[^`\n]*`", " ", re.sub(r"```.*?```", " ", s, flags=re.S))


INTERNAL_ID = re.compile(r"\b[FD]\d{1,2}\b")
TICKET_ID = re.compile(r"\b(?:R|AC)\d{1,2}\b")
JARGON = re.compile(r"\bshould-fix\b|\bblocker\b|\bnit:|\bverdict\b|the-judge|\bverifier\b"
                    r"|conformance", re.I)
EMOJI = re.compile("[\U0001F534\U0001F7E0\U0001F7E1\U0001F7E3]")
FIX = re.compile(r"\b(should we|can we|could we|we should|you should|instead of|suggest|consider|fix:|"
                 r"belongs in|move (it|this)|how about|why not)\b", re.I)


def voice_opts(args):
    o, i = {}, 0
    while i < len(args):
        a = args[i]
        if a in ("--max-lines", "--max-chars"):
            o[a[2:]] = int(args[i + 1])
            i += 2
        elif a in ("--lowercase", "--space-before-q", "--no-dash", "--no-exclamation", "--no-emoji", "--no-jargon",
                   "--no-fix"):
            o[a[2:]] = True
            i += 1
        else:
            sys.exit(f"unknown voice flag {a}\n{__doc__}")
    return o


def text_issues(text, o):
    errs, warns = [], []
    plain = strip_code(text)
    if o.get("no-dash") and ("\u2014" in plain or "\u2013" in plain):
        errs.append("em/en dash")
    if o.get("no-exclamation") and "!" in plain:
        errs.append("exclamation mark")
    if INTERNAL_ID.search(plain):
        warns.append(f"{INTERNAL_ID.search(plain).group(0)}: an internal id the author never saw, unless it is a real name (F5, D3)")
    if TICKET_ID.search(plain):
        warns.append(f"{TICKET_ID.search(plain).group(0)}: fine only if the ticket uses that id")
    if o.get("no-jargon") and JARGON.search(plain):
        errs.append(f"review jargon {JARGON.search(plain).group(0)!r}")
    if o.get("no-emoji") and EMOJI.search(text):
        errs.append("severity emoji")
    if o.get("space-before-q") and re.search(r"[^\s?]\?(\s|$)", plain):
        errs.append("no space before ?")
    if o.get("lowercase"):
        for l in plain.splitlines():
            w = re.sub(r"^[\s>*-]+|^\d+\.\s*", "", l).split(" ")[0]
            if re.match(r"[A-Z][a-z]", w):
                errs.append(f"line starts uppercase: {w!r}")
                break
    if o.get("no-fix") and FIX.search(plain):
        warns.append(f"reads like a suggested fix: {FIX.search(plain).group(0)!r}")
    return errs, warns


def lint_drafts(state, wt, main, pr, extra):
    d = load(state / "drafts.json", None) or sys.exit(f"no drafts.json in {state}")
    o = {**voice_opts(d.get("lint", [])), **voice_opts(extra)}
    ok = anchors(wt, pr)
    me = viewer()
    open_threads = [t for t in threads(main, pr) if not t["isResolved"]]
    out, bad = [], 0
    errs, warns = text_issues(d.get("summary", ""), o)
    for e in errs:
        out.append(f"ERROR summary: {e}")
    out += [f"WARN  summary: {w}" for w in warns]
    for c in d.get("comments", []):
        if c.get("status", "draft") not in OPEN:
            continue
        tag = f"{c['id']} {c['path']}:{c['line']}"
        errs, warns = text_issues(c["body"], o)
        if c["line"] not in ok.get(c["path"], set()):
            errs.append("line is not in the PR diff, GitHub will refuse it")
        if not re.match(r"(ran|read): \S", c.get("evidence") or ""):
            errs.append('no evidence; add "evidence": "ran: <command and result>" or "read: <what, and why not run>"')
        lines = [l for l in c["body"].splitlines() if l.strip()]
        if "max-lines" in o and len(lines) > o["max-lines"]:
            warns.append(f"{len(lines)} lines, voice says at most {o['max-lines']}")
        if "max-chars" in o and len(c["body"]) > o["max-chars"]:
            warns.append(f"{len(c['body'])} chars, voice says at most {o['max-chars']}")
        for t in open_threads:
            if t["path"] == c["path"] and t["line"] and abs(t["line"] - c["line"]) <= 3:
                first = t["comments"]["nodes"][0]
                who = first["author"]["login"]
                what = "already raised by you" if who == me else f"near an open thread by {who}"
                warns.append(f"{what}: {first['body'][:100]!r}")
        bad += len(errs)
        out += [f"ERROR {tag}: {e}" for e in errs] + [f"WARN  {tag}: {w}" for w in warns]
    return d, out, bad


def lint(state, extra):
    state, wt, main, pr = ctx(state)
    _, out, bad = lint_drafts(state, wt, main, pr, extra)
    print("\n".join(out) or "drafts ok")
    sys.exit(1 if bad else 0)


def send_review(state, main, pr, head, event, body, todo):
    """Posts one review and records it at once, so a failure after the POST never leads to a second post."""
    payload = {"commit_id": head, "event": event, **({"body": body} if body else {}),
               "comments": [{"path": c["path"], "line": c["line"], "side": "RIGHT", "body": c["body"]} for c in todo]}
    o, r = owner_repo(main)
    review = gh_json("api", "-X", "POST", f"repos/{o}/{r}/pulls/{pr}/reviews", "--input", "-", stdin=json.dumps(payload))
    status = load(state / "status.json", {})
    rounds = status["rounds"]
    # A second post on the same head (an approve after comments, more comments) is its own round.
    if rounds[-1].get("review_id"):
        rounds.append({"head": head, "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    rnd = rounds[-1]
    rnd.update(review_id=review["id"], event=event, posted_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               comments=[{"id": c["id"], "path": c["path"], "line": c["line"]} for c in todo])
    save(state / "status.json", status)
    return review, status, rnd


def post(state, event):
    state, wt, main, pr = ctx(state)
    dirty = dirty_files(wt)
    if dirty:
        sys.exit("worktree changed, restore before posting:\n" + "\n".join(dirty))
    d, out, bad = lint_drafts(state, wt, main, pr, [])
    print("\n".join(out))
    if bad:
        sys.exit("lint errors; fix drafts.json first")
    head = fetch_head(main, pr)
    if head != d.get("head"):
        sys.exit(f"head moved to {head[:10]} since the drafts ({str(d.get('head'))[:10]}); re-check first")
    todo = [c for c in d.get("comments", []) if c.get("status", "draft") in OPEN]
    if d.get("review_id") and not todo:
        sys.exit(f"nothing left to post: review {d['review_id']} already holds these drafts")
    event = event or d.get("event", "COMMENT")
    if event != "APPROVE" and not todo and not d.get("summary"):
        sys.exit("nothing to post: no open draft and no summary")
    review, status, rnd = send_review(state, main, pr, head, event, d.get("summary", ""), todo)
    for c in todo:
        c["status"] = "posted"
    d["review_id"] = review["id"]
    save(state / "drafts.json", d)
    o, r = owner_repo(main)
    try:
        posted = gh_json("api", f"repos/{o}/{r}/pulls/{pr}/reviews/{review['id']}/comments", "--paginate")
        tid = {t["comments"]["nodes"][0]["databaseId"]: t["id"] for t in threads(main, pr)}
    except (subprocess.CalledProcessError, json.JSONDecodeError) as e:
        sys.exit(f"posted {review['html_url']}, but reading back its comment ids failed ({e}); "
                 "sync and resolve by draft id won't reach them, resolve --all-mine still works")
    for c in todo:
        hit = next((p for p in posted if p["path"] == c["path"] and p["body"] == c["body"]), None)
        c.update(comment_id=hit and hit["id"], thread_id=hit and tid.get(hit["id"]))
    save(state / "drafts.json", d)
    rnd["comments"] = [{k: c.get(k) for k in ("id", "path", "line", "comment_id", "thread_id")} for c in todo]
    save(state / "status.json", status)
    print(f"posted {event} with {len(todo)} comments: {review['html_url']}")


def approve(state, body):
    """Approves without touching drafts.json, which keeps the posted comments' ids for sync."""
    state, wt, main, pr = ctx(state)
    dirty = dirty_files(wt)
    if dirty:
        sys.exit("worktree changed, restore before approving:\n" + "\n".join(dirty))
    d = load(state / "drafts.json", {})
    errs, warns = text_issues(body, voice_opts(d.get("lint", [])))
    print("\n".join([f"ERROR body: {e}" for e in errs] + [f"WARN  body: {w}" for w in warns]))
    if errs:
        sys.exit("lint errors in the approval body")
    head = fetch_head(main, pr)
    checked = load(state / "status.json", {})["rounds"][-1]["head"]
    if head != checked:
        sys.exit(f"head moved to {head[:10]} since the worktree's {checked[:10]}; re-check first")
    review, _, _ = send_review(state, main, pr, head, "APPROVE", body, [])
    print(f"posted APPROVE: {review['html_url']}")


def sync(state):
    state, wt, main, pr = ctx(state)
    d = load(state / "drafts.json", None) or sys.exit(f"no drafts.json in {state}")
    o, r = owner_repo(main)
    n = 0
    if d.get("review_id"):
        live = gh_json("api", f"repos/{o}/{r}/pulls/{pr}/reviews/{d['review_id']}")
        if d.get("summary") and live["body"] != d["summary"]:
            gh_json("api", "-X", "PUT", f"repos/{o}/{r}/pulls/{pr}/reviews/{d['review_id']}", "-f", f"body={d['summary']}")
            n += 1
    for c in d.get("comments", []):
        if c.get("status") == "posted" and c.get("comment_id"):
            live = gh_json("api", f"repos/{o}/{r}/pulls/comments/{c['comment_id']}")
            if live["body"] != c["body"]:
                gh_json("api", "-X", "PATCH", f"repos/{o}/{r}/pulls/comments/{c['comment_id']}", "-f", f"body={c['body']}")
                n += 1
    print(f"{n} posted bodies updated to match drafts.json")


def updates(state):
    state, wt, main, pr = ctx(state)
    status = load(state / "status.json", {})
    last = next((r for r in reversed(status["rounds"]) if r.get("review_id")), None)
    me = viewer()
    view = gh_json("pr", "view", str(pr), "--json", "reviews,statusCheckRollup,isDraft,reviewDecision,state,baseRefName", cwd=main)
    if not last:
        # Posted before this workspace kept status.json: start from our latest review on GitHub.
        own = [r for r in view["reviews"] if r["author"]["login"] == me]
        if not own:
            sys.exit("no review of ours on this PR yet")
        last = {"head": own[-1]["commit"]["oid"], "posted_at": own[-1]["submittedAt"]}
    head = fetch_head(main, pr)
    work = new_work(main, pr, view["baseRefName"], last["head"], head)
    ours = {c["thread_id"] for r in status["rounds"] for c in r.get("comments", []) if c.get("thread_id")}
    mine = []
    for t in threads(main, pr):
        nodes = t["comments"]["nodes"]
        if t["id"] in ours or nodes[0]["author"]["login"] == me:
            mine.append({"thread": t["id"], "path": t["path"], "line": t["line"], "resolved": t["isResolved"],
                         "outdated": t["isOutdated"], "ours": nodes[0]["body"][:100],
                         "replies": [{"by": n["author"]["login"], "body": n["body"][:300]} for n in nodes[1:]]})
    since = [{"by": r["author"]["login"], "state": r["state"], "at": r["submittedAt"]} for r in view["reviews"]
             if r["submittedAt"] > last["posted_at"] and r["author"]["login"] != me]
    print(json.dumps({"reviewed_head": last["head"], "head": head, "since_review": work,
                      "pr": {k: view[k] for k in ("state", "isDraft", "reviewDecision")},
                      "ci": ci_summary(view["statusCheckRollup"]), "our_threads": mine,
                      "other_reviews_since": since}, indent=2))


def threads_by_draft(state):
    status = load(state / "status.json", {})
    return {c["id"]: c["thread_id"] for r in status["rounds"] for c in r.get("comments", []) if c.get("thread_id")}


def reply(state, target, body):
    state, wt, main, pr = ctx(state)
    errs, warns = text_issues(body, voice_opts(load(state / "drafts.json", {}).get("lint", [])))
    print("\n".join([f"ERROR reply: {e}" for e in errs] + [f"WARN  reply: {w}" for w in warns]))
    if errs or not body.strip():
        sys.exit("lint errors in the reply" if errs else "empty reply")
    tid = threads_by_draft(state).get(target, target)
    thread = next((t for t in threads(main, pr) if t["id"] == tid), None)
    if not thread:
        sys.exit(f"no thread {target} on #{pr}")
    last = thread["comments"]["nodes"][-1]
    if last["author"]["login"] == viewer() and last["body"].strip() == body.strip():
        sys.exit("that reply is already the last comment on the thread")
    out = gh_json("api", "graphql", "-f", "query=mutation($t:ID!,$b:String!){addPullRequestReviewThreadReply("
                  "input:{pullRequestReviewThreadId:$t,body:$b}){comment{url}}}", "-f", f"t={tid}", "-f", f"b={body}")
    print(f"replied on {thread['path']}:{thread['line']}: "
          f"{out['data']['addPullRequestReviewThreadReply']['comment']['url']}")


def resolve(state, targets):
    state, wt, main, pr = ctx(state)
    by_draft = threads_by_draft(state)
    me = viewer()
    live = {t["id"]: t for t in threads(main, pr)}
    if targets == ["--all-mine"]:
        ids = [i for i, t in live.items() if not t["isResolved"] and t["comments"]["nodes"][0]["author"]["login"] == me]
    else:
        ids = [by_draft.get(x, x) for x in targets]
    for i in ids:
        if i not in live:
            sys.exit(f"no thread {i} on #{pr}")
        if live[i]["isResolved"]:
            continue
        gh_json("api", "graphql", "-f", "query=mutation($t:ID!){resolveReviewThread(input:{threadId:$t}){thread{id}}}",
                "-f", f"t={i}")
        print(f"resolved {live[i]['path']}:{live[i]['line']}")


if __name__ == "__main__":
    a = sys.argv[1:]
    cmd = a[:1]
    if cmd == ["setup"] and len(a) >= 2:
        setup(a[1:])
    elif cmd == ["clone-deps"] and len(a) >= 3:
        clone_deps(a[1], a[2:])
    elif cmd == ["lock"] and "--" in a and len(a) > a.index("--") + 1:
        lock(a[1], a[a.index("--") + 1:])
    elif cmd == ["run"] and "--" in a and len(a) > a.index("--") + 1 and a.index("--") in (3, 5):
        pre = a[:a.index("--")]
        run(pre[1], pre[2], pre[4] if len(pre) == 5 and pre[3] == "--lock" else None, a[a.index("--") + 1:])
    elif cmd == ["clean"] and len(a) == 2:
        clean(a[1])
    elif cmd == ["lint"] and len(a) >= 2:
        lint(a[1], a[2:])
    elif cmd == ["post"] and len(a) in (2, 4) and (len(a) == 2 or a[2] == "--event"):
        post(a[1], a[3] if len(a) == 4 else None)
    elif cmd == ["approve"] and len(a) == 3:
        approve(a[1], a[2])
    elif cmd == ["reply"] and len(a) == 4:
        reply(a[1], a[2], a[3])
    elif cmd == ["sync"] and len(a) == 2:
        sync(a[1])
    elif cmd == ["updates"] and len(a) == 2:
        updates(a[1])
    elif cmd == ["resolve"] and len(a) >= 3:
        resolve(a[1], a[2:])
    else:
        sys.exit(__doc__)
