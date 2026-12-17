"""The score check every report must pass: computed points equal PractiScore's Match Points."""
from .report import parse_report

TOLERANCE = 0.001


def check_report(text):
    """(meta, rows, wrong, entries) for one report's text.

    rows are parse_report's scored entries; wrong the rows whose computed points
    differ from the report's Match Points; entries the number of E rows, so
    entries - len(rows) is how many were skipped (never shot a stage, not DQ'd).
    """
    meta, rows = parse_report(text)
    entries = sum(1 for line in text.splitlines() if line.startswith("E "))
    wrong = [r for r in rows if abs(r["points"] - float(r["match_points"] or 0)) > TOLERANCE]
    return meta, rows, wrong, entries
