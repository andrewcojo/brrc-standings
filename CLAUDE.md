# Bedford Boys season standings

Year-long USPSA standings for Bedford Boys Practical Shooters (club VA46). GitHub Pages serves `index.html` from `main`, at https://bedford-boys.github.io/brrc-standings/

## When the user pastes a PractiScore report (text starting with `$PRACTISCORE`)
1. Save it exactly as pasted, from `$PRACTISCORE` through `$END`, to `matches/YYYY-MM Month.txt`, using the match date.
2. Run `python3 standings.py`. This rebuilds `data.json`, `index.html` and `alt.html` (a trial view ranked by average match %, 4+ matches to rank).
3. Check the result: for each `E` row, the score `standings.parse_report` computes should equal that row's Match Points (column 11). The exceptions are entries that never shot a stage and aren't DQ'd: those are skipped on purpose.
4. Commit and push to `main`. The site updates by itself.
5. Tell the user who now leads each division, and point out anything odd: a name entered two ways (add it to `ALIASES`), or a member number that looks junk.

## Rules (agreed with the club)
- Scores are by division: match % = your points / the division winner's points.
- Season total = sum of the best N matches, where N = 10/12 of the season's matches, rounded half up.
- A DQ scores 0. A re-entry in the same division keeps the better score. A shooter alone in a division gets 100%.

## Before the first 2027 match
`standings.py` currently reads every file in `matches/` as one season. Split it by year: for example `matches/2026/` and `matches/2027/`, with the site showing the current year and links to past years. That way 2026 stays as it is.
