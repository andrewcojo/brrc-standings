# Bedford Boys season standings

Year-long USPSA standings for Bedford Boys Practical Shooters (club VA46). GitHub Pages serves `index.html` from `main`, at https://bedford-boys.github.io/brrc-standings/

## When the user pastes a PractiScore report (text starting with `$PRACTISCORE`)
1. Save it exactly as pasted, from `$PRACTISCORE` through `$END`, to `matches/YYYY/YYYY-MM Month.txt`, using the match date (for example `matches/2027/2027-01 January.txt`). The first match of a new year needs its year folder created. If it was downloaded as `report.txt` instead, `python3 tools/file_report.py .` moves the newest one from ~/Downloads into place.
2. Run `python3 standings.py`. This rebuilds each season's `YYYY/` folder (`data.json`, `index.html` ranked by average match %, and `points.html`, the old best-N points table kept as a backup), and copies the latest season to the site root. `alt.html` only redirects to the main page, for old links.
3. Check the result with `python3 tools/check_scores.py`: for each `E` row, the score `uspsa_core.parse_report` computes must equal that row's Match Points. Entries that never shot a stage and aren't DQ'd are skipped on purpose.
4. Commit and push to `main`. The site updates by itself.
5. Tell the user who now leads each division on the main (average %) page, and point out anything odd: a name entered two ways (add it to `aliases` in `club.json`), or a member number that looks junk (`member_fixes`).

## Rules (agreed with the club)
- Scores are by division: match % = your points / the division winner's points.
- Main ranking (since Dec 2026): average of every match % in that division. While the season is running, everyone is ranked and anyone under 4 matches is tagged "needs N more". Once final, a shooter needs 4+ matches in a division to be ranked; others are listed below, unranked. "Top 10s" counts top-10 finishes in the division at each match.
- Backup ranking (`points.html`): season total = sum of the best N matches, where N = 10/12 of the season's matches, rounded half up.
- A DQ scores 0 (and counts toward the average). A re-entry in the same division keeps the better score. A shooter alone in a division gets 100%.

## Seasons
Each folder `matches/YYYY/` is one season, built into `YYYY/` on the site; the home page always shows the latest season, with links to past ones. The latest season is a *running leaderboard* until a December match is loaded, then *final*. Past seasons are always final.

## Code shared with other clubs
The scoring itself lives in the `uspsa_core/` package (`parse_report`, `check_report`, `person_rows`, `Person`, `member_key`); `standings.py`, `tools/check_scores.py`, the personal season page (`~/Claude/my-2026-season/my_season.py`) and the Downloads watcher all import it, so fix scoring there once. After changing it, run `python3 -m unittest discover -s tests` and make sure rebuilt outputs are unchanged unless the change is meant to alter them.

`standings.py` and `template.html` are shared: `python3 standings.py FOLDER` builds any club folder that has a `club.json` (title, subtitle, `prefix` stripped from match names, `aliases`, `member_fixes`) and `matches/YYYY/`. This repo's own settings are in `club.json`. Other clubs' folders keep their own `club.json` and data outside this repo, so fix scoring here once and rebuild them. `tools/check_scores.py FOLDER...` and `tools/file_report.py FOLDER` take a folder too.

Scoring notes: Fixed Time stages count the points shot as-is; every other stage is scaled against the division's best hit factor. Each match in `data.json` also lists every stage's winner per division, shown under "Matches this season".
