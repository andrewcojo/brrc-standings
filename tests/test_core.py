"""Tests for uspsa_core. Run: python3 -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from uspsa_core import Person, check_report, clean_member, member_key, parse_report, person_rows, title  # noqa: E402

# A small made-up match: stage 1 is Comstock (scaled by best hit factor), stage 2 Fixed Time
# (points shot count as-is). Comp 4 never shot; comp 5 is DQ'd with the best hit factor.
REPORT = """$PRACTISCORE 1.682 RESULTS
$INFO Match name:Test Match
$INFO Match date:03/14/2026
$INFO Club Name:Test Club
$INFO Club Code:XX00
$INFO Match Level:Level I
D Comp,USPSA,FirstName,LastName,DQPistol,Class,Division,Match Points
E 1,A100,ANNE,ALPHA,No,M,Carry Optics,75.0000
E 2,TY200,bob,bravo,No,B,Carry Optics,68.0000
E 3,None,Cal,Charlie,No,C,Limited,60.0000
E 4,A400,Dee,Delta,No,U,Carry Optics,0.0000
E 5,A500,Eve,Echo,Yes,A,Carry Optics,0.0000
F Number,Guntype,Minimum Rounds,Maximum Points,Classifier,Classifier_No,Stage_name,ScoringType,TimesRun
G 1,Pistol,10,50,Yes,CM 99-01,Speed,Comstock,1
G 2,Pistol,6,30,No,,Hold,Fixed,1
H Comp,Stage,A,B,C,D,Miss,No Shoot,Procedural,DQ,DNF,Time,Total Points,Hit Factor
I 1,1,10,0,0,0,0,0,0,No,No,10.00,50,5.0000
I 1,2,5,0,0,0,0,0,0,No,No,8.00,25,0
I 2,1,6,0,4,0,0,0,0,No,No,10.50,42,4.0000
I 2,2,5,0,1,0,0,0,0,No,No,8.00,28,0
I 3,1,10,0,0,0,0,0,0,No,No,25.00,50,2.0000
I 3,2,2,0,0,0,0,0,0,No,No,8.00,10,0
I 5,1,10,0,0,0,0,0,0,Yes,No,8.33,50,6.0000
$END
"""


class Identity(unittest.TestCase):
    def test_member_key_drops_renewal_prefix(self):
        self.assertEqual(member_key("A163233"), "163233")
        self.assertEqual(member_key("ty163233"), "163233")
        self.assertEqual(member_key("L1234"), "L1234")

    def test_clean_member_drops_junk(self):
        self.assertEqual(clean_member(" a 12345 "), "A12345")
        self.assertEqual(clean_member("None"), "")

    def test_title(self):
        self.assertEqual(title("BOB  SMITH"), "Bob Smith")
        self.assertEqual(title("Jo McDonald"), "Jo McDonald")

    def test_person_matches_number_or_last_name(self):
        p = Person(member="100", last_name="alpha")
        self.assertTrue(p.matches({"USPSA": "TY100", "LastName": "X"}))
        self.assertTrue(p.matches({"USPSA": "", "LastName": "ALPHA"}))
        self.assertFalse(p.matches({"USPSA": "A200", "LastName": "Bravo"}))


class Scoring(unittest.TestCase):
    def setUp(self):
        self.meta, self.rows = parse_report(REPORT)
        self.by = {r["comp"]: r for r in self.rows}

    def test_fixed_time_counts_points_shot(self):
        # stage 1: 50 * HF / best HF (the DQ's 6.0 doesn't count); stage 2: points shot
        self.assertAlmostEqual(self.by["1"]["points"], 50 + 25)
        self.assertAlmostEqual(self.by["2"]["points"], 40 + 28)

    def test_alone_in_division_and_dq_and_no_show(self):
        self.assertAlmostEqual(self.by["3"]["points"], 60)
        self.assertEqual(self.by["5"]["points"], 0)
        self.assertTrue(self.by["5"]["dq"])
        self.assertNotIn("4", self.by)          # entered, never shot

    def test_meta(self):
        self.assertEqual(self.meta["date"], "2026-03-14")
        self.assertEqual([s["fixed"] for s in self.meta["stages"]], [False, True])

    def test_check_report(self):
        meta, rows, wrong, entries = check_report(REPORT)
        self.assertEqual((len(rows), wrong, entries), (4, [], 5))
        bad = check_report(REPORT.replace("E 2,TY200,bob,bravo,No,B,Carry Optics,68.0000",
                                          "E 2,TY200,bob,bravo,No,B,Carry Optics,70.0000"))[2]
        self.assertEqual([r["comp"] for r in bad], ["2"])


class Season(unittest.TestCase):
    def test_person_rows(self):
        season, stages = person_rows(REPORT, Person(member="200"), {"Test Club": "TC"})
        self.assertEqual(len(season), 1)
        r = season[0]
        self.assertEqual((r["club"], r["place"], r["entrants"], r["pct"]), ("TC", 2, 3, round(100 * 68 / 75, 2)))
        self.assertEqual((r["alphas"], r["charlies"], r["alpha_pct"]), (11, 5, round(100 * 11 / 16, 1)))
        self.assertEqual([s["stage_pct"] for s in stages], [80.0, round(100 * 28 / 30, 2)])
        self.assertEqual(stages[0]["classifier"], "CM 99-01")

    def test_no_scores_gives_one_note_row(self):
        season, stages = person_rows(REPORT, Person(member="400"))
        self.assertEqual([r.get("note") for r in season], ["No stage scores in PractiScore's upload"])
        self.assertEqual(stages, [])


class RealReports(unittest.TestCase):
    def test_every_report_in_this_repo_matches_practiscore(self):
        files = sorted(ROOT.glob("matches/*/*.txt"))
        self.assertTrue(files)
        for f in files:
            with self.subTest(report=f.name):
                self.assertEqual(check_report(f.read_text(errors="replace"))[2], [])


if __name__ == "__main__":
    unittest.main()
