#!/usr/bin/env python3
"""Club season standings for USPSA matches.

Usage: python3 standings.py [club folder]   (default: this folder)

The club folder holds club.json (name, subtitle, aliases...) and matches/YYYY/.
Reads match results (PractiScore "Web Report" .txt files, or a results page
saved as PDF) from matches/YYYY/ and writes data.json with per-division season
standings using the Rowan-style formula:

  match score  = shooter's percent of the division winner in that match
  season points = sum of the shooter's best BEST_N match scores,
                  BEST_N = 10/12 of the season's matches (rounded)
  points/match  = season points / min(matches shot, BEST_N)
"""
import json, re, subprocess, sys
from collections import defaultdict
from pathlib import Path

COUNT_SHARE = 10 / 12   # like Rowan's best 10 of 12: about 5 of every 6 matches count


def best_n(match_count):
    """How many of a shooter's best matches count, rounding halves up (9 matches -> 8)."""
    return max(1, int(match_count * COUNT_SHARE + 0.5))
DIVISIONS = ["Carry Optics", "Limited Optics", "Limited 10", "Limited", "Open",
             "PCC", "Production", "Single Stack", "Revolver"]


# Per-club settings, from club.json in the club folder (see load_club)
CLUB = {}
ALIASES = {}        # the same person entered under different spellings (lowercase key -> name to use)
MEMBER_FIXES = {}   # member numbers typed wrong at one match (wrong -> right)


def load_club(folder):
    """Read club.json: title, subtitle, prefix (regex stripped from match names), aliases, member_fixes."""
    global CLUB, ALIASES, MEMBER_FIXES
    path = folder / "club.json"
    if not path.exists():
        sys.exit(f"No club.json in {folder}")
    CLUB = json.loads(path.read_text())
    ALIASES = {k.lower(): v for k, v in CLUB.get("aliases", {}).items()}
    MEMBER_FIXES = CLUB.get("member_fixes", {})


def title(name):
    name = " ".join(name.split())
    return name.title() if name.isupper() or name.islower() else name


def member_key(mem):
    """A/TY/FY numbers keep their digits when a member renews; lifetime etc. stay as-is."""
    mem = (mem or "").strip().upper()
    m = re.fullmatch(r"(A|TY|FY|F)(\d+)", mem)
    return m.group(2) if m else mem


def clean_member(mem):
    """Keep real USPSA numbers (A12345, TY123, L1234...); drop blanks like 'None' or 'Unsure'."""
    mem = (mem or "").strip().upper().replace(" ", "")
    return mem if re.fullmatch(r"[A-Z]{1,3}\d{2,}", mem) else ""


# ---------- PractiScore web report (.txt) ----------

def parse_report(text):
    info, comps, stages, scores, names = {}, {}, {}, [], {}
    fixed = set()   # Fixed Time stages: points shot count as-is, not scaled by hit factor
    d_hdr = h_hdr = None
    for line in text.splitlines():
        line = line.rstrip("\r")
        if line.startswith("$INFO"):
            k, _, v = line[6:].partition(":")
            info[k.strip()] = v.strip()
        elif line.startswith("D "):
            d_hdr = line[2:].split(",")
        elif line.startswith("H "):
            h_hdr = line[2:].split(",")
        elif line.startswith("E "):
            r = dict(zip(d_hdr, line[2:].split(",")))
            comps[r["Comp"]] = r
        elif line.startswith("G "):
            f = line[2:].split(",")
            stages[f[0]] = float(f[3] or 0)
            names[f[0]] = f[6].strip() if len(f) > 6 else ""
            if len(f) > 7 and f[7].strip().lower() == "fixed":
                fixed.add(f[0])
        elif line.startswith("I "):
            scores.append(dict(zip(h_hdr, line[2:].split(","))))

    # best hit factor per (division, stage)
    hf, shot = {}, set()
    for s in scores:
        if s.get("DNF") != "Yes":
            shot.add(s["Comp"])
        c = comps.get(s["Comp"])
        if not c:
            continue
        score = s.get("Total Points") if s["Stage"] in fixed else s.get("Hit Factor")
        v = 0.0 if s.get("DQ") == "Yes" or c.get("DQPistol") == "Yes" else float(score or 0)
        hf[(s["Comp"], s["Stage"])] = v
    best = defaultdict(float)
    for (cid, st), v in hf.items():
        k = (comps[cid]["Division"], st)
        best[k] = max(best[k], v)
    pts = defaultdict(float)
    for (cid, st), v in hf.items():
        b = best[(comps[cid]["Division"], st)]
        if st in fixed:
            pts[cid] += v
        elif b > 0:
            pts[cid] += stages.get(st, 0) * v / b

    results = []
    for cid, c in comps.items():
        dq = c.get("DQPistol") == "Yes"
        if not dq and cid not in shot:
            continue  # entered but never shot a stage (no-show re-entry): not a match attended
        results.append({
            "name": title(f'{c["FirstName"]} {c["LastName"]}'),
            "member": clean_member(c.get("USPSA", "")),
            "division": c["Division"], "class": c.get("Class", ""),
            "points": 0.0 if dq else pts[cid], "dq": dq,
            "match_points": c.get("Match Points", ""),
            "stages": {st: v for (c2, st), v in hf.items() if c2 == cid},
        })
    name = info.get("Match name", "")
    m, d, y = info.get("Match date", "01/01/1900").split("/")
    stage_list = [{"n": st, "name": names.get(st, ""), "fixed": st in fixed}
                  for st in sorted(stages, key=lambda x: int(x) if x.isdigit() else 0)]
    return {"name": name, "date": f"{y}-{m}-{d}", "official": True, "stages": stage_list}, results


# ---------- Results page saved as PDF (combined results) ----------

ROW = re.compile(
    r"^\s*(\d+)-(.+?)\s{2,}(\d+\.\d+)%\s+(\d+\.\d+)\s+(\d+\.\d+)\s+(\d+\.\d+)%\s+"
    r"(" + "|".join(DIVISIONS) + r")\s+(\S+)\s+(.*?)\b(MINOR|MAJOR)\b\s*([A-Z]+\d+)?")


def parse_pdf(path):
    text = subprocess.run(["pdftotext", "-layout", str(path), "-"],
                          capture_output=True, text=True, check=True).stdout
    head = re.search(r"^\s*(.+?)\s+USPSA\s+(\d{4}-\d{2}-\d{2})", text, re.M)
    results = []
    for line in text.splitlines():
        m = ROW.match(line)
        if not m:
            continue
        name = re.sub(r"\s+\d+$", "", m.group(2).strip())  # drop score-edit badge
        results.append({"name": title(name), "member": (m.group(11) or "").upper(),
                        "division": m.group(7), "class": m.group(8),
                        "points": float(m.group(4)), "dq": False})
    if not results:
        raise ValueError(f"no results rows found in {path}")
    return {"name": head.group(1).strip(), "date": head.group(2), "official": False}, results


# ---------- Season ----------

def load(path):
    if path.suffix.lower() == ".pdf":
        return parse_pdf(path)
    return parse_report(path.read_text(errors="replace"))


def build(paths):
    global BEST_N
    matches = {}
    for p in sorted(paths):
        meta, rows = load(p)
        meta["id"] = f'{meta["date"]}-{re.sub(r"[^a-z0-9]+", "-", meta["name"].lower()).strip("-")}'
        if meta["id"] in matches and not meta["official"] and matches[meta["id"]][0]["official"]:
            continue  # an official report beats a saved page of the same match
        matches[meta["id"]] = (meta, rows)

    # people: member number when known, otherwise name; a name-only entry joins a
    # member with the same name
    for meta, rows in matches.values():
        for r in rows:
            r["name"] = ALIASES.get(r["name"].lower(), r["name"])
            r["member"] = MEMBER_FIXES.get(r["member"], r["member"])
    names_to_key = {}
    for meta, rows in matches.values():
        for r in rows:
            if r["member"]:
                names_to_key[r["name"].lower()] = member_key(r["member"])

    BEST_N = best_n(len(matches))
    divs = defaultdict(lambda: defaultdict(lambda: {"scores": {}}))
    match_list = []
    for meta, rows in sorted(matches.values(), key=lambda m: m[0]["date"]):
        top = defaultdict(float)
        for r in rows:
            top[r["division"]] = max(top[r["division"]], r["points"])
        counts = defaultdict(int)
        for r in rows:
            key = member_key(r["member"]) or names_to_key.get(r["name"].lower()) or "n:" + r["name"].lower()
            pct = 100 * r["points"] / top[r["division"]] if top[r["division"]] else 0
            s = divs[r["division"]][key]
            # a re-entry in the same division keeps the better score
            s["scores"][meta["id"]] = round(max(pct, s["scores"].get(meta["id"], 0)), 2)
            s.update(name=r["name"], member=r["member"] or s.get("member", ""), cls=r["class"])
            counts[r["division"]] += 1
        stage_list = []
        for st in meta.get("stages", []):
            win = {}
            for r in rows:
                v = r.get("stages", {}).get(st["n"], 0)
                if v > 0 and v > win.get(r["division"], ("", 0))[1]:
                    win[r["division"]] = (r["name"], round(v, 4))
            stage_list.append({"n": st["n"], "name": st["name"], "fixed": st["fixed"],
                               "win": {d: list(w) for d, w in win.items()}})
        match_list.append({"id": meta["id"], "name": meta["name"], "date": meta["date"],
                           "official": meta["official"], "shooters": len(rows),
                           "divisions": dict(counts), "stages": stage_list})

    out = []
    for div in sorted(divs, key=lambda d: (-len(divs[d]), d)):
        table = []
        for s in divs[div].values():
            best = sorted(s["scores"].values(), reverse=True)[:BEST_N]
            pts = round(sum(best), 1)
            table.append({"name": s["name"], "member": s["member"], "class": s["cls"],
                          "points": pts, "matches": len(s["scores"]),
                          "avg": round(pts / len(best), 1), "scores": s["scores"]})
        table.sort(key=lambda t: (-t["points"], -t["avg"], t["name"]))
        out.append({"division": div, "standings": table})
    return {"bestN": BEST_N, "matches": match_list, "divisions": out}


def write_site(folder, data, template, base):
    """index.html (average % view) and points.html (best-N points backup) for one season."""
    folder.mkdir(exist_ok=True)
    (folder / "data.json").write_text(json.dumps(data, indent=1))
    page = dict(data, base=base, club=CLUB.get("title", ""), prefix=CLUB.get("prefix", ""))
    template = template.replace("__CLUB__", CLUB.get("title", "")).replace("__SUB__", CLUB.get("subtitle", ""))
    html = template.replace("/*DATA*/null", json.dumps(page, separators=(",", ":")).replace("</", "<\\/"))
    (folder / "index.html").write_text(html.replace("/*MODE*/'points'", "'alt'"))
    (folder / "points.html").write_text(html.replace("/*MODE*/'points'", "'points'"))


if __name__ == "__main__":
    # one season per folder: matches/2026/, matches/2027/, ...
    root = Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) > 1 else Path(__file__).parent
    load_club(root)
    loose = [p.name for p in (root / "matches").iterdir() if p.is_file() and p.suffix.lower() in (".txt", ".pdf")]
    if loose:
        sys.exit(f"Move these into a year folder (matches/YYYY/): {', '.join(loose)}")
    years = sorted(p.name for p in (root / "matches").iterdir() if p.is_dir() and re.fullmatch(r"\d{4}", p.name))
    template = (Path(__file__).parent / "template.html").read_text()
    for year in years:
        files = [p for p in (root / "matches" / year).iterdir() if p.suffix.lower() in (".txt", ".pdf")]
        data = build(files)
        for m in data["matches"]:
            if not m["date"].startswith(year):
                print(f'warning: {m["name"]} ({m["date"]}) is filed under matches/{year}/', file=sys.stderr)
        # running leaderboard until the season's December match is in; past seasons are final regardless
        final = year != years[-1] or any(m["date"][5:7] == "12" for m in data["matches"])
        data.update(year=year, years=years, final=final)
        print(f'{year}: {len(data["matches"])} matches, {len(data["divisions"])} divisions, {"final" if final else "running"}', file=sys.stderr)
        write_site(root / year, data, template, "../")
        if year == years[-1]:
            write_site(root, data, template, "")   # the home page shows the latest season
