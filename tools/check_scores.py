#!/usr/bin/env python3
"""Check computed scores against PractiScore's own Match Points.

Usage: python3 tools/check_scores.py [club folder or report files...]

For every competitor in each report, the points uspsa_core.parse_report works out
should equal that row's Match Points. Entries that never shot a stage (and
aren't DQ'd) are skipped on purpose and listed as "skipped".
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from uspsa_core import check_report  # noqa: E402

args = [Path(a).expanduser() for a in sys.argv[1:]] or [Path(__file__).resolve().parent.parent]
files = []
for a in args:
    files += sorted(a.glob("matches/*/*.txt")) + sorted(a.glob("matches/*.txt")) if a.is_dir() else [a]

bad = total = 0
for f in files:
    meta, rows, wrong, entries = check_report(f.read_text(errors="replace"))
    total += len(rows)
    bad += len(wrong)
    dqs = ", ".join(r["name"] for r in rows if r["dq"])
    print(f'{meta["date"]}  {meta["name"][:55]:55}  scored {len(rows):3}  skipped {entries - len(rows)}'
          + (f"  DQ: {dqs}" if dqs else "") + (f"  MISMATCHES {len(wrong)}" if wrong else ""))
    for r in wrong:
        print(f'    {r["name"]} ({r["division"]}): computed {r["points"]:.4f}, report {r["match_points"]}')
print(f"\n{len(files)} reports, {total} entries, {bad} mismatches")
sys.exit(1 if bad else 0)
