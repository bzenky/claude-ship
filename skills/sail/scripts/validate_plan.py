#!/usr/bin/env python3
"""
validate_plan.py - the structural check of an M/L plan.md, run before it is presented and after the
break round. It catches what makes a plan lie rather than inform; whether the plan is right stays the
author's and the user's (references/plan.md, Before presenting).

  ERROR  a required section is missing: Problem, Shape, Surface, Landing, Criteria, Out of scope,
         Answers
  ERROR  Problem, Shape, Surface or Landing is empty (each has a one-line `None - <why>` answer)
  ERROR  no `### S1` slice, or a numbered criterion with no SHALL
  ERROR  a Landing row with no literal shape or no rejected alternative
  ERROR  a Surface row with no status code, or one whose Who is not `anyone` and whose Status names
         no code for a caller who may not (3xx, 401, 403, 404)
  ERROR  an Out of scope row that names no criterion it was tested against
  ERROR  Landing has a door and the `**Break the plan:**` line is not filled
  ERROR  an `**Approved**:` line that is filled but has no date and no quoted user words
  ERROR  the plan is approved while `**Open questions:**` still lists one
  WARN   a criterion carries a vague word instead of a concrete value

Usage:
  python3 <sail-dir>/scripts/validate_plan.py <feature> [--root DIR]

Exit codes: 0 pass (warnings allowed), 1 an error, 2 no such plan.
"""

import argparse
import os
import re
import sys

from specs import (APPROVED_RE, criteria, filled, headings, line_value, read_lines, section,
                   strip_fences, table_rows)

REQUIRED = ["problem", "shape", "surface", "landing", "criteria", "out of scope", "answers"]
VAGUE_RE = re.compile(r"\b(quickly|properly|correctly|appropriately|fast|user-friendly|seamless(?:ly)?|"
                      r"as expected|reasonable|etc)\b", re.IGNORECASE)
DENIED_RE = re.compile(r"\b(3\d\d|401|403|404)\b")
CODE_RE = re.compile(r"\b[1-5]\d\d\b")


def body(lines, name):
    return [s for s in section(lines, name) if s and not s.startswith(("<", "**Changes underneath"))]


def check(lines):
    errors, warnings = [], []
    have = headings(lines)
    for name in REQUIRED:
        if name not in have:
            errors.append(f"no `## {name.capitalize()}` section")
    for name in ("Problem", "Shape", "Surface", "Landing"):
        if name.lower() in have and not body(lines, name):
            errors.append(f"`## {name}` is empty; write `None - <why>` when there is nothing")

    if "criteria" in have:
        if not any(re.match(r"^###\s+S1\b", s) for s in section(lines, "Criteria")):
            errors.append("`## Criteria` has no `### S1` slice")
        for i, text in enumerate(criteria(lines), 1):
            if "SHALL" not in text:
                errors.append(f"criterion {i} has no SHALL: {text[:60]!r}")
            elif VAGUE_RE.search(text):
                warnings.append(f"criterion {i} says {VAGUE_RE.search(text).group(0)!r}; give the concrete value")

    doors = [r for r in table_rows(section(lines, "Landing")) if r and not r[0].startswith("<")]
    for r in doors:
        if len(r) < 3 or not filled(r[1]) or not filled(r[2]):
            errors.append(f"Landing row {r[0]!r} needs its literal shape and the alternative rejected")
    if doors and not filled(line_value(lines, "Break the plan") or ""):
        errors.append("Landing has a door: run the break round and fill `**Break the plan:**`")

    for r in table_rows(section(lines, "Surface")):
        if not r or r[0].startswith("<"):
            continue
        status = r[3] if len(r) > 3 else ""
        who = r[4] if len(r) > 4 else ""
        if not CODE_RE.search(status):
            errors.append(f"Surface row {r[0]!r} names no status code")
        elif who.lower() != "anyone" and not DENIED_RE.search(status):
            errors.append(f"Surface row {r[0]!r}: what does a caller who may not call get (3xx, 401, 403, 404)?")

    for r in table_rows(section(lines, "Out of scope")):
        if r and not r[0].startswith("<") and (len(r) < 3 or not filled(r[2])):
            errors.append(f"Out of scope row {r[0]!r} names no criterion it was tested against")

    approved = line_value(lines, "Approved")
    if approved is not None and filled(approved):
        if not any(APPROVED_RE.match(s) for s in lines):
            errors.append('`**Approved**:` needs `<YYYY-MM-DD> - user: "<their words>"`')
        elif filled(line_value(lines, "Open questions") or ""):
            errors.append("approved while `**Open questions:**` still lists one")
    return errors, warnings


def main(argv=None):
    p = argparse.ArgumentParser(prog="validate_plan.py", description="Check a plan.md's structure.")
    p.add_argument("feature")
    p.add_argument("--root", default=".")
    args = p.parse_args(argv)
    path = os.path.join(args.root, ".specs", "features", args.feature, "plan.md")
    if not os.path.isfile(path):
        print(f"validate_plan: no plan at {path}")
        return 2
    errors, warnings = check(strip_fences(read_lines(path)))
    for w in warnings:
        print(f"  WARN  {w}")
    for e in errors:
        print(f"  ERROR {e}")
    print(f"validate_plan: {'FAIL' if errors else 'OK'}")
    return 1 if errors else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
