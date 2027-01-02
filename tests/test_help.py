"""« Help the camp » (tools/help_page.py): which missions are drawn, and that none asks for a risky try."""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from tests.test_site import LIBRARY  # noqa: E402

if LIBRARY:
    import help_page


def lamp(name="lamp", **more) -> dict:
    return {"id": name, "name": name.title(), "summary": "A lamp", "category": "media", "repository": {"license": "MIT", "url": f"https://github.com/o/{name}"},
            "files": [{"console": "switch", "version": "2.0", "status": "up-to-date", "programs": [{"format": "nro"}]}],
            "touches": {"changes": []}, "risks": [], **more}


def said(**more) -> dict:
    return {"schema": 1, "open": True, "sheets": {}, "systems": {"switch": ["23.0.1", "23.0.0"]}, **more}


def report(version="2.0", firmware="23.0.1") -> dict:
    return {"console": "switch", "version": version, "firmware": firmware, "result": "works"}


def index(*apps, works=None, comments=True) -> dict:
    return {"date": "2027-01-02", "apps": list(apps), "comments": {"repo": "r"} if comments else None, "works": said() if works is None else works}


@unittest.skipUnless(LIBRARY, "needs library/boreale-site")
class Missions(unittest.TestCase):
    def setUp(self):
        graded = mock.patch.object(help_page, "rank", lambda app: 1)      # the grade has its own tests
        graded.start()
        self.addCleanup(graded.stop)

    def test_nothing_risky_is_asked_to_be_tried(self):
        self.assertTrue(help_page.safe(lamp(), "switch"))
        for wrong in ({"unlocks": True}, {"warns": ["game"]}, {"risks": [{"kind": "crash"}]}, {"touches": None}, {"root": True},
                      {"touches": {"changes": [{"what": "system"}]}}, {"category": "system"}, {"category": "overlays"}):
            self.assertFalse(help_page.safe(lamp(**wrong), "switch"), wrong)
        for file in ({"programs": [{"format": "nro"}, {"format": "nsp"}]}, {"programs": []}):
            self.assertFalse(help_page.safe(lamp(files=[{"console": "switch", "status": "up-to-date", **file}]), "switch"), file)
        self.assertFalse(help_page.safe(lamp(files=[{"console": "vita", "kind": "skprx", "status": "up-to-date"}]), "vita"))

    def test_what_is_missing(self):
        for reports, asked in (([], ("help_try_none", "")), ([report("1.0")], ("help_try_old", "2.0")),
                               ([report(firmware="23.0.0")], ("help_try_system", "23.0.1")), ([report("v2.0")], None)):
            self.assertEqual(help_page.missing(lamp(), "switch", said(sheets={"lamp": reports})), asked, reports)

    def test_without_the_answers_nobody_is_said_to_have_said_nothing(self):
        for works in ({}, {"schema": 2, "open": True, "sheets": {}}, said(open=False)):
            self.assertNotIn("try", help_page.missions(index(lamp(), works=works), "en-US", {}).get("switch", {}), works)
        self.assertNotIn("try", help_page.missions(index(lamp(), comments=False), "en-US", {})["switch"])
        self.assertIn("try", help_page.missions(index(lamp()), "en-US", {})["switch"])

    def test_only_what_is_missing_is_shown(self):
        pictured = lamp(pictures={"shots": [{}], "elsewhere": None})
        done = help_page.missions(index(pictured, works=said(sheets={"lamp": [report()]})), "fr", {"A lamp": "Une lampe"})
        self.assertEqual(done, {})
        self.assertEqual(list(help_page.missions(index(pictured, works={}), "fr", {})["switch"]), ["translate"])


if __name__ == "__main__":
    unittest.main()
