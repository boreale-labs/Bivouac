"""The month's meet-up (tools/month_page.py): which homebrews a month has, and what is said of who tried them."""
import sys
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from tests.test_help import index, lamp, report, said  # noqa: E402
from tests.test_site import LIBRARY  # noqa: E402

if LIBRARY:
    import help_page
    import month_page


def answer(author="ada", at="2027-01-05T10:00:00Z", **more) -> dict:
    return {**report(), "author": author, "at": at, **more}


@unittest.skipUnless(LIBRARY, "needs library/boreale-site")
class Month(unittest.TestCase):
    def setUp(self):
        graded = mock.patch.object(help_page, "rank", lambda app: 1)      # the grade has its own tests
        graded.start()
        self.addCleanup(graded.stop)

    def test_the_months_around_a_day(self):
        self.assertEqual(month_page.months(date(2027, 1, 2)), ("2027-01", "2026-12", date(2027, 2, 1)))
        self.assertEqual(month_page.months(date(2026, 12, 31)), ("2026-12", "2026-11", date(2027, 1, 1)))

    def test_a_month_has_its_homebrews_and_none_comes_back_the_next(self):
        apps = [lamp(f"lamp-{at}") for at in range(60)]
        months = [f"2027-{at:02d}" for at in range(1, 13)]
        drawn = [[app["id"] for app in month_page.picks(apps, "switch", month)] for month in months]
        self.assertEqual(drawn[0], [app["id"] for app in month_page.picks(apps[::-1], "switch", months[0])])
        for one, following in zip(drawn, drawn[1:]):
            self.assertEqual(len(one), month_page.EACH)
            self.assertFalse(set(one) & set(following))

    def test_a_device_with_few_still_has_its_month_and_nothing_risky(self):
        apps = [lamp(), lamp("bulb"), lamp("risky", unlocks=True)]
        self.assertEqual(sorted(app["id"] for app in month_page.picks(apps, "switch", "2027-01")), ["bulb", "lamp"])

    def test_only_those_who_asked_are_named(self):
        found = said(campers=[{"login": "Ada", "tested": ["lamp"]}])
        answers = [answer(), answer("bob")]
        self.assertEqual(month_page.named(found, lamp(), answers), ["ada"])
        self.assertEqual(month_page.named(said(), lamp(), answers), [])

    def test_nothing_is_said_of_a_month_when_nobody_tried(self):
        catalog = {key: key for key in ("mo_past", "mo_heard", "mo_by", "mo_months")} | {"mo_months": "|".join("abcdefghijkl")}
        quiet = index(lamp())
        self.assertEqual(month_page.before(quiet, "switch", "2026-12", "en-US", catalog, {}, "", ""), "")
        self.assertEqual(month_page.heard(said(), lamp(), [], catalog), "")
        self.assertEqual(month_page.tried(said(sheets={"lamp": [answer()]}), lamp(), "switch", "2026-12"), [])

    def test_without_somewhere_to_answer_no_sheet_leads_there(self):
        self.assertEqual(month_page.chosen(index(lamp(), comments=False)), set())
        self.assertEqual(month_page.chosen(index(lamp())), {"lamp"})


if __name__ == "__main__":
    unittest.main()
