"""
specs.py - reads the run lines Sail keeps in plan.md (M/L) and request.md (S).

Shared by sail_next.py, check_commit.py and validate_plan.py. Standard library only.
"""

import re

APPROVED_RE = re.compile(
    r"^\**\s*Approved\s*\**\s*:\s*\**\s*\d{4}-\d{2}-\d{2}\b.*\buser\s*:\s*[\"“][^\"”]*\S[^\"”]*[\"”]",
    re.IGNORECASE)
REVIEW_SENT_RE = re.compile(r"^\**\s*Review\s*:?\s*\**\s*:?\s*sent at\s+`?([0-9a-f]{4,40})`?", re.IGNORECASE)
FIX_DONE_RE = re.compile(r"^\**\s*Fix pass\s*:?\s*\**\s*:?\s*done\b", re.IGNORECASE)
WALKED_RE = re.compile(r"^\**\s*Walked\s*:?\s*\**\s*:?\s*", re.IGNORECASE)
CRITERION_RE = re.compile(r"^\s*\d+\.\s+(.*)$")
ROUTE_RE = re.compile(r"(/[A-Za-z0-9_\-/:{}.]*)")
GRAPHQL_OP_RE = re.compile(r"\b(?:query|mutation|subscription)\s+`?([A-Za-z_]\w*)", re.IGNORECASE)
PLACEHOLDER_RE = re.compile(r"^\s*[\[<].+[\]>]\s*$")
SCREEN_RE = re.compile(
    r"\bSHALL\s+(?:NOT\s+)?(?:show|display|render|hide|list|highlight|enable|disable|focus|open|navigate)\b"
    r"|\bWHEN\b[^,]*?\b(?:clicks?|taps?|selects?|chooses?|drags?|drops?|hovers?|scrolls?|presses?|types?|toggles?)\b"
    r"|\b(?:page|screen|modal|dialog|button|dropdown|tooltip|toast|sidebar)s?\b",
    re.IGNORECASE)
EMPTY_VALUES = ("none", "n/a", "-", "tbd", "")


def read_lines(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return [ln.strip() for ln in f]


def strip_fences(lines):
    out, fenced = [], False
    for ln in lines:
        if ln.startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            out.append(ln)
    return out


def section(lines, name):
    """Lines under a `#`/`##` heading named `name`, up to the next `#`/`##` heading."""
    out, inside = [], False
    for s in lines:
        if re.match(r"^#{1,2}\s+\S", s):
            inside = re.match(r"^#{1,2}\s+" + re.escape(name) + r"\b", s, re.IGNORECASE) is not None
            continue
        if inside:
            out.append(s)
    return out


def headings(lines):
    return {re.sub(r"^#{1,2}\s+", "", s).split(" - ")[0].strip().lower()
            for s in lines if re.match(r"^#{1,2}\s+\S", s)}


def criteria(lines):
    return [m.group(1) for m in map(CRITERION_RE.match, section(lines, "Criteria")) if m]


def table_rows(lines):
    """Body rows of the first markdown table in `lines`, as lists of cells."""
    rows = []
    for s in lines:
        if not s.startswith("|"):
            if rows:
                break
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if all(set(c) <= set("-: ") for c in cells):
            continue
        rows.append(cells)
    return rows[1:]


def line_value(lines, label):
    """Text after `**<label>:**` / `**<label>**:`, or None when the line is absent."""
    pat = re.compile(r"^\**\s*" + re.escape(label) + r"\s*:?\s*\**\s*:?\s*(.*)$", re.IGNORECASE)
    for s in lines:
        m = pat.match(s)
        if m:
            return m.group(1).strip(" *")
    return None


def filled(value):
    return bool(value) and not value.startswith(("<", "[")) and value.lower().rstrip(".") not in EMPTY_VALUES


def walked(lines):
    return filled(line_value(lines, "Walked") or "")


def routes(lines):
    """Each route `## Surface` names: the GraphQL operation when the row names one, else the path."""
    out = []
    for cells in table_rows(section(lines, "Surface")):
        first = cells[0] if cells else ""
        if not first or PLACEHOLDER_RE.match(first):
            continue
        m = GRAPHQL_OP_RE.search(first) or ROUTE_RE.search(first)
        if m:
            out.append(m.group(1))
    return out


def has_screen(lines):
    return any(SCREEN_RE.search(c) for c in criteria(lines))


def owes_walk(lines):
    return has_screen(lines) or bool(routes(lines))
