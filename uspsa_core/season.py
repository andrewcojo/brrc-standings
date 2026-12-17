"""One person's rows from one report: a season row per entry, a stage row per stage shot.

These are the rows of the personal season page's season.csv and stages.csv.
"""
from collections import defaultdict

from .report import read_report

HIT_COLS = {"A": "alphas", "B": "bravos", "C": "charlies", "D": "deltas", "Miss": "misses",
            "No Shoot": "no_shoots", "Procedural": "procedurals"}
NO_SCORES = "No stage scores in PractiScore's upload"


def num(v):
    try:
        return float(v or 0)
    except ValueError:
        return 0.0


def stage_order(st):
    return int(st) if st.isdigit() else 0


def person_rows(text, person, club_names=None, note=None):
    """(season_rows, stage_rows) for `person` (an identity.Person) in one report.

    club_names maps PractiScore club names to shorter ones. note(meta, info, entry)
    returns a note for a scored entry ("" for none). An entry with no stage scores
    gives one season row per match with a note and no numbers.
    """
    meta, rows, info, comps, stage_rows, scores = read_report(text)
    club = (club_names or {}).get(info.get("Club Name", ""), info.get("Club Name", ""))
    by_comp = {r["comp"]: r for r in rows}
    season, stages_out = [], []
    for cid, c in comps.items():
        if not person.matches(c):
            continue
        me = by_comp.get(cid)
        base = {"date": meta["date"], "club": club, "match": meta["name"], "division": c["Division"],
                "class": c.get("Class", ""), "level": info.get("Match Level", "")}
        if me is None or not scores.get(cid):
            if not season:
                season.append({**base, "note": NO_SCORES})
            continue
        div = [r for r in rows if r["division"] == me["division"]]
        top = max(r["points"] for r in div)
        assert abs(me["points"] - num(c.get("Match Points"))) < 0.001, (meta["name"], me["points"])
        # best M or GM shooter in the division, not counting this person
        masters = [r for r in div if r["class"] in ("M", "GM") and r is not me]
        best_m = max((r["points"] for r in masters), default=0)
        hits = defaultdict(int)
        for s in scores[cid].values():
            for col, key in HIT_COLS.items():
                hits[key] += int(num(s.get(col)))
        shots = sum(hits[k] for k in ("alphas", "bravos", "charlies", "deltas"))
        season.append({**base,
                       "pct": round(100 * me["points"] / top, 2) if top else 0,
                       "place": 1 + sum(r["points"] > me["points"] for r in div),
                       "entrants": len(div), "shooters": len(rows), "points": round(me["points"], 4),
                       "pct_of_best_m": round(100 * me["points"] / best_m, 2) if best_m else "",
                       "masters": len(masters),
                       "alpha_pct": round(100 * hits["alphas"] / shots, 1) if shots else "",
                       **{k: hits[k] for k in ("alphas", "charlies", "deltas", "misses", "no_shoots", "procedurals")},
                       "note": note(meta, info, c) if note else ""})
        for st, s in sorted(scores[cid].items(), key=lambda kv: stage_order(kv[0])):
            g = stage_rows.get(st, {})
            mine = me["stages"].get(st, 0)
            field = [r["stages"].get(st, 0) for r in div]
            best = max(field, default=0)
            max_pts = num(g.get("Maximum Points"))
            fixed = (g.get("ScoringType") or "").lower() == "fixed"
            if fixed:
                pct = round(100 * mine / max_pts, 2) if max_pts else 0
            else:
                pct = round(100 * mine / best, 2) if best else 0
            stages_out.append({
                "date": meta["date"], "club": club, "division": c["Division"],
                "stage": int(st) if st.isdigit() else st,
                "stage_name": g.get("Stage_name", ""), "scoring": g.get("ScoringType", ""),
                "classifier": g.get("Classifier_No", "") if g.get("Classifier") == "Yes" else "",
                "max_points": int(max_pts), "rounds": int(num(g.get("Minimum Rounds"))),
                "time": round(num(s.get("Time")), 2), "points_shot": int(num(s.get("Total Points"))),
                "hit_factor": round(num(s.get("Hit Factor")), 4),
                "stage_pct": pct,
                "stage_place": 1 + sum(v > mine for v in field), "of": len(field),
                **{HIT_COLS[col]: int(num(s.get(col))) for col in ("A", "C", "D", "Miss", "No Shoot", "Procedural")},
                "dq": s.get("DQ") == "Yes",
            })
    return season, stages_out
