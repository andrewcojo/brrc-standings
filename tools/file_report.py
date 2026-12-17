#!/usr/bin/env python3
"""Move a downloaded PractiScore Web Report into a club folder.

Usage: python3 tools/file_report.py CLUB_FOLDER [REPORT]
       python3 tools/file_report.py --dated FOLDER [REPORT]

REPORT defaults to the newest report*.txt in ~/Downloads. It is filed by its
match date as CLUB_FOLDER/matches/YYYY/YYYY-MM Month.txt (one match a month),
or with --dated as FOLDER/matches/YYYY-MM-DD <match name>.txt (any number a month).
Refuses to overwrite a file that is already there.
"""
import calendar, re, shutil, sys
from pathlib import Path

args = sys.argv[1:]
dated = "--dated" in args
args = [a for a in args if a != "--dated"]
if not args:
    sys.exit(__doc__)
dest_root = Path(args[0]).expanduser()
if len(args) > 1:
    src = Path(args[1]).expanduser()
else:
    found = sorted(Path.home().joinpath("Downloads").glob("report*.txt"), key=lambda p: p.stat().st_mtime)
    if not found:
        sys.exit("No report*.txt in ~/Downloads")
    src = found[-1]

text = src.read_text(errors="replace")
if not text.lstrip().startswith("$PRACTISCORE"):
    sys.exit(f"{src} isn't a PractiScore report")
info = dict(l[6:].split(":", 1) for l in text.splitlines() if l.startswith("$INFO") and ":" in l)
name = info.get("Match name", "").strip()
m, d, y = info["Match date"].strip().split("/")
if dated:
    safe = re.sub(r"\s+", " ", re.sub(r'[/:"\\]', "", name))[:80].strip()
    dest = dest_root / "matches" / f"{y}-{m}-{d} {safe}.txt"
else:
    dest = dest_root / "matches" / y / f"{y}-{m} {calendar.month_name[int(m)]}.txt"
if dest.exists():
    sys.exit(f"Already there, not overwritten: {dest}")
dest.parent.mkdir(parents=True, exist_ok=True)
shutil.move(str(src), dest)
print(f"{name} ({y}-{m}-{d}) -> {dest}")
