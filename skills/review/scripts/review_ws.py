#!/usr/bin/env python3
"""Per-PR review workspace, so reviews in parallel threads never share files.

  review_ws.py setup <pr|url|ticket>           worktree + .review/ state folder, prints JSON
  review_ws.py clone-deps <worktree> <dir:lock>  reuse the main checkout's dependency folder
  review_ws.py lock <name> -- <command...>       run a command that must not overlap across threads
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


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def main_checkout():
    common = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir"))
    return common.parent


def resolve_pr(ref):
    """A PR number, #number, PR URL, or ticket key / text matched against open PRs."""
    m = re.fullmatch(r"#?(\d+)", ref) or re.search(r"/pull/(\d+)", ref)
    if m:
        return m.group(1)
    found = json.loads(subprocess.run(
        ["gh", "pr", "list", "--state", "open", "--search", ref, "--json", "number,title,headRefName"],
        check=True, capture_output=True, text=True).stdout)
    key = re.compile(rf"(?<![\w-]){re.escape(ref)}(?!\d)", re.I)
    hits = [p for p in found if key.search(p["title"] + " " + p["headRefName"])]
    if len(hits) == 1:
        return str(hits[0]["number"])
    listing = "\n".join(f"  #{p['number']} {p['title']}" for p in hits) or "  none"
    sys.exit(f"{len(hits)} open PRs match {ref!r}; pass the PR number:\n{listing}")


def setup(ref):
    pr = resolve_pr(ref)
    main = main_checkout()
    wt = main.parent / f"{main.name}-review-{pr}"
    # A ref per PR: FETCH_HEAD is shared, so parallel setups would read each other's fetch.
    git("fetch", "--quiet", "origin", f"+pull/{pr}/head:refs/review/{pr}", cwd=main)
    head = git("rev-parse", f"refs/review/{pr}", cwd=main)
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
    state.mkdir(exist_ok=True)
    meta = json.loads(subprocess.run(
        ["gh", "pr", "view", str(pr), "--json", "number,title,headRefName,baseRefName,author,url,body"],
        cwd=wt, check=True, capture_output=True, text=True).stdout)
    meta["head"] = head
    repo = git("remote", "get-url", "origin", cwd=main).rstrip("/").removesuffix(".git").rsplit("/", 1)[-1]
    profile = next((str(c) for c in (wt / ".claude" / "review-profile.md",
                                     Path.home() / ".claude" / "review-profiles" / f"{repo}.md") if c.exists()), None)
    (state / "pr.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps({"worktree": str(wt), "state": str(state), "head": head,
                      "base": meta["baseRefName"], "reused": reused, "main": str(main), "profile": profile}, indent=2))


def clone_deps(wt, pairs):
    wt, main = Path(wt), main_checkout()
    for pair in pairs:
        dep, lock = pair.split(":", 1)
        src, dst = main / dep, wt / dep
        lock_src, lock_dst = src.parent / lock, dst.parent / lock
        if dst.exists():
            print(f"{dep}: already present")
        elif not src.exists():
            print(f"{dep}: main checkout has none, install it")
        elif not lock_dst.exists() or not filecmp.cmp(lock_src, lock_dst, shallow=False):
            print(f"{dep}: {lock} differs from the main checkout, install it")
        else:
            # APFS clone on macOS and reflink on Linux copy no data blocks.
            flag = ["-cR"] if platform.system() == "Darwin" else ["-a", "--reflink=auto"]
            if subprocess.run(["cp", *flag, str(src), str(dst)]).returncode:
                shutil.copytree(src, dst, symlinks=True)
            print(f"{dep}: cloned from the main checkout")


def lock(name, cmd):
    LOCK_DIR.mkdir(parents=True, exist_ok=True)
    path = LOCK_DIR / f"{name}.lock"
    with path.open("a+") as f:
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
        sys.exit(subprocess.run(cmd).returncode)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["setup"] and len(a) == 2:
        setup(a[1])
    elif a[:1] == ["clone-deps"] and len(a) >= 3:
        clone_deps(a[1], a[2:])
    elif a[:1] == ["lock"] and "--" in a and len(a) > a.index("--") + 1:
        lock(a[1], a[a.index("--") + 1:])
    else:
        sys.exit(__doc__)
