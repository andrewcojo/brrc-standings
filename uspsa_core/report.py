"""PractiScore Web Report (.txt) parsing.

parse_report scores every entry the way PractiScore does: Fixed Time stages count
the points shot as-is, every other stage is scaled against the division's best
hit factor, a DQ scores 0, and entries that never shot a stage (and aren't DQ'd)
are left out.
"""
from collections import defaultdict

from .identity import clean_member, title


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
            "comp": cid,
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


def read_report(text):
    """parse_report's results, plus the raw rows: (meta, rows, info, comps, stage_rows, scores).

    info is the $INFO lines; comps the E rows by competitor; stage_rows the G rows
    by stage number; scores the I rows as scores[competitor][stage].
    """
    meta, rows = parse_report(text)
    info, comps, stage_rows, scores = {}, {}, {}, defaultdict(dict)
    d_hdr = h_hdr = f_hdr = None
    for line in text.splitlines():
        line = line.rstrip("\r")
        if line.startswith("$INFO"):
            k, _, v = line[6:].partition(":")
            info[k.strip()] = v.strip()
        elif line.startswith("D "):
            d_hdr = line[2:].split(",")
        elif line.startswith("F "):
            f_hdr = line[2:].split(",")
        elif line.startswith("H "):
            h_hdr = line[2:].split(",")
        elif line.startswith("E "):
            r = dict(zip(d_hdr, line[2:].split(",")))
            comps[r["Comp"]] = r
        elif line.startswith("G "):
            g = dict(zip(f_hdr, line[2:].split(",")))
            stage_rows[g["Number"]] = g
        elif line.startswith("I "):
            s = dict(zip(h_hdr, line[2:].split(",")))
            scores[s["Comp"]][s["Stage"]] = s
    return meta, rows, info, comps, stage_rows, scores
