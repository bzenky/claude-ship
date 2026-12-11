"""
specs.py - parsing helpers for the run lines Sail keeps in plan.md (M/L) and request.md (S).

Imported by sail_next.py and validate_plan.py. Standard library only.
"""

import pathlib
import re

_IC = re.IGNORECASE
_DATE = r"\d{4}-\d{2}-\d{2}"
_QUOTED = r"[\"“][^\"”]*\S[^\"”]*[\"”]"
_HEADING = re.compile(r"^#{1,2}\s+(\S.*)$")


def _label(name):
    """Prefix of a run line, written `**Name:**`, `**Name**:` or `Name:`."""
    return r"^\**\s*" + name + r"\s*:?\s*\**\s*:?\s*"


APPROVED_RE = re.compile(r"^\**\s*Approved\s*\**\s*:\s*\**\s*" + _DATE + r"\b.*\buser\s*:\s*" + _QUOTED, _IC)
REVIEW_SENT_RE = re.compile(_label("Review") + r"sent at\s+`?([0-9a-f]{4,40})`?", _IC)
FIX_DONE_RE = re.compile(_label("Fix pass") + r"done\b", _IC)

_NUMBERED = re.compile(r"^\s*\d+\.\s+(.*)$")
_PATH = re.compile(r"(/[A-Za-z0-9_\-/:{}.]*)")
_OPERATION = re.compile(r"\b(?:mutation|query|subscription)\s+`?([A-Za-z_]\w*)", _IC)
_TEMPLATE_CELL = re.compile(r"^\s*[\[<].+[\]>]\s*$")

_SCREEN_VERBS = "disable display enable focus hide highlight list navigate open render show"
_GESTURES = "chooses? clicks? drags? drops? hovers? presses? scrolls? selects? taps? toggles? types?"
_WIDGETS = "button dialog dropdown modal page screen sidebar toast tooltip"
_SCREEN = re.compile("|".join((
    r"\bSHALL\s+(?:NOT\s+)?(?:" + _SCREEN_VERBS.replace(" ", "|") + r")\b",
    r"\bWHEN\b[^,]*?\b(?:" + _GESTURES.replace(" ", "|") + r")\b",
    r"\b(?:" + _WIDGETS.replace(" ", "|") + r")s?\b",
)), _IC)
_BLANK = {"", "-", "n/a", "none", "tbd"}


def read_lines(path):
    text = pathlib.Path(path).read_text(encoding="utf-8", errors="replace")
    return [line.strip() for line in text.splitlines()]


def strip_fences(lines):
    """`lines` without fenced code blocks or their ``` markers."""
    kept, in_code = [], False
    for line in lines:
        if line.startswith("```"):
            in_code = not in_code
        elif not in_code:
            kept.append(line)
    return kept


def section(lines, name):
    """The body of the `#` or `##` heading called `name`, stopping at the next such heading."""
    wanted = re.compile(re.escape(name) + r"\b", _IC)
    body, current = [], False
    for line in lines:
        heading = _HEADING.match(line)
        if heading:
            current = wanted.match(heading.group(1)) is not None
        elif current:
            body.append(line)
    return body


def headings(lines):
    names = set()
    for line in lines:
        heading = _HEADING.match(line)
        if heading:
            names.add(heading.group(1).split(" - ")[0].strip().lower())
    return names


def criteria(lines):
    found = (_NUMBERED.match(line) for line in section(lines, "Criteria"))
    return [m.group(1) for m in found if m]


def table_rows(lines):
    """Cells of each body row in the first markdown table of `lines` (header and rule dropped)."""
    table = []
    for line in lines:
        if line.startswith("|"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if not all(set(cell) <= set("-: ") for cell in cells):
                table.append(cells)
        elif table:
            break
    return table[1:]


def line_value(lines, label):
    """What follows `**<label>:**` (or `**<label>**:`), or None when no line carries the label."""
    pattern = re.compile(_label(re.escape(label)) + r"(.*)$", _IC)
    hit = next((m for m in map(pattern.match, lines) if m), None)
    return hit.group(1).strip(" *") if hit else None


def filled(value):
    if not value or value.startswith(("<", "[")):
        return False
    return value.lower().rstrip(".") not in _BLANK


def walked(lines):
    return filled(line_value(lines, "Walked") or "")


def routes(lines):
    """Per `## Surface` row: its GraphQL operation name if it has one, otherwise its path."""
    named = []
    for row in table_rows(section(lines, "Surface")):
        cell = row[0] if row else ""
        if not cell or _TEMPLATE_CELL.match(cell):
            continue
        hit = _OPERATION.search(cell) or _PATH.search(cell)
        if hit:
            named.append(hit.group(1))
    return named


def has_screen(lines):
    return any(_SCREEN.search(text) for text in criteria(lines))


def owes_walk(lines):
    return bool(routes(lines)) or has_screen(lines)
