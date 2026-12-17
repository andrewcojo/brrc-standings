# Bedford Boys season standings

Year-long USPSA standings for Bedford Boys Practical Shooters (BRRC, club VA46), scored by division.

**Site:** `index.html`. GitHub Pages serves it.

## How the points work
- Each match is scored within your division, the same way PractiScore scores it. Your match % is your points divided by the division winner's points.
- Your season total is the sum of your best matches. About 10 of every 12 count: best 10 of 12, or best 8 of 9.
- A DQ scores 0 for that match. If you re-enter the same division, the better run counts. If you signed up but never shot a stage, that match isn't counted for you.

## Adding a match
1. On the match's PractiScore results page, click **Web Report**, enter club code `VA46`, and save the text as `matches/YYYY/YYYY-MM Month.txt` (one folder per season).
2. Run `python3 standings.py`. This rebuilds every season's pages; the home page shows the latest season.
3. Commit and push. The site updates within a minute or two.

If the same person is entered under two spellings, add them to `ALIASES` in `standings.py`.
