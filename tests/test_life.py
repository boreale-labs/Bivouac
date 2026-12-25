import tempfile
import unittest
from pathlib import Path
from unittest import mock

import tests.builders  # noqa: F401  (it finds tools/)

import collect
import life
import pictures

RELEASE = {"tagName": "v1", "publishedAt": "2025-02-03T00:00:00Z", "isPrerelease": False, "isDraft": False,
           "releaseAssets": {"nodes": [{"name": "lamp-1.nro", "downloadCount": 40}, {"name": "lamp.exe", "downloadCount": 9}, None]}}
REPOSITORY = {"nameWithOwner": "someone/lamp", "createdAt": "2024-01-02T00:00:00Z", "forkCount": 4, "hasDiscussionsEnabled": True,
              "hasIssuesEnabled": False, "parent": None, "issues": {"totalCount": 0}, "people": 3,
              "languages": {"totalSize": 100, "edges": [{"size": 97, "node": {"name": "C++"}}, {"size": 3, "node": {"name": "C"}}]},
              "defaultBranchRef": {"name": "main", "target": {"oid": "abc", "history": {"totalCount": 12}}},
              "releases": {"pageInfo": {"hasNextPage": False}, "nodes": [{**RELEASE, "tagName": "v2", "publishedAt": "2026-02-03T00:00:00Z",
                           "releaseAssets": {"nodes": []}}, RELEASE, {**RELEASE, "isDraft": True}, None]}}


class Life(unittest.TestCase):
    def test_only_the_files_of_the_sheet_are_counted(self):
        facts = life.life(REPOSITORY, ["lamp-*.nro"], collect.datetime.date(2026, 12, 25))
        self.assertEqual([(one["version"], one["downloads"]) for one in facts["releases"]], [("v1", 40), ("v2", None)])
        self.assertEqual((facts["downloads"], facts["commits_year"], facts["people"], facts["issues"]), (40, 12, 3, None))
        self.assertEqual(facts["languages"], [{"name": "C++", "share": .97}])

    def test_a_report_counts_once_it_is_old_enough(self):
        report = lambda day, by="NONE", state="OPEN", *said: {"createdAt": f"{day}T00:00:00Z", "state": state, "authorAssociation": by,   # noqa: E731
                                                              "comments": {"nodes": [{"authorAssociation": one} for one in said]}}
        asked = [report("2026-01-01"), report("2026-01-02", "NONE", "OPEN", "NONE", "OWNER"), report("2026-01-03", state="CLOSED"),
                 report("2026-01-04", "OWNER"), report("2026-12-20"), None]
        today = collect.datetime.date(2026, 12, 25)
        self.assertEqual(life.answered({"hasIssuesEnabled": True, "asked": {"nodes": asked}}, today), {"asked": 3, "given": 2})
        self.assertIsNone(life.answered({"hasIssuesEnabled": False}, today))

    def test_no_answer_leaves_it_out(self):
        with mock.patch.object(life, "ask", side_effect=OSError):
            self.assertEqual(life.read(["someone/lamp"], collect.datetime.date(2026, 12, 25)), {})

    def test_one_point_a_week(self):
        found = [{"id": "lamp", "repository": {"stars": 3}, "life": {"downloads": 40}}]
        with tempfile.TemporaryDirectory() as folder:
            last = Path(folder)
            for today, points in (("2026-12-01", 1), ("2026-12-05", 1), ("2026-12-08", 2)):
                data = collect.history(found, last, today)
                self.assertEqual(len(data["weeks"]), points)
                collect.write(last / "history.json", data)
        self.assertEqual(data["weeks"][0]["apps"], {"lamp": {"downloads": 40, "stars": 3}})


@unittest.skipUnless(pictures.Image, "Pillow is not installed")
class Pictures(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out, self.last = Path(folder.name, "out"), Path(folder.name, "last")
        path = Path(folder.name, "red.png")
        pictures.Image.new("RGB", (2000, 1000), "#c03030").save(path)
        self.red = path.read_bytes()

    def make(self, sheet: dict, carried=None, before=None, answer=None, license="MIT", out=None):
        with mock.patch.object(pictures, "download", return_value=answer):
            return pictures.make({"id": "lamp", **sheet}, {"repository": {"license": license, "name": "someone/lamp"}},
                                 carried, "abc", out or self.out, self.last, before)

    def test_an_icon_and_a_capture(self):
        made = self.make({"shots": ["a.png"]}, self.red, answer=self.red)
        self.assertEqual((made["icon"]["source"], made["shots"][0]["width"], made["shots"][0]["height"]), (None, 1120, 560))
        self.assertIn(made["icon"]["hue"], (20, 30))
        self.assertEqual(len(list(self.out.rglob("*.webp"))), 3)

    def test_nothing_without_a_license_nor_from_what_is_no_picture(self):
        self.assertIsNone(self.make({}, self.red, license=None))
        self.assertIsNone(self.make({"logo": False}, self.red))
        self.assertIsNone(self.make({}, b"\xff\xd8 no picture"))

    def test_the_last_run_s_when_it_cannot_be_read_today(self):
        made = self.make({"shots": ["a.png"]}, self.red, answer=self.red, out=self.last)
        self.assertEqual(self.make({"shots": ["a.png"]}, None, made), made)
        self.assertEqual(len(list(self.out.rglob("*.webp"))), 3)
        # Another picture was chosen since: the old one goes.
        self.assertIsNone(self.make({"logo": "b.png"}, None, made))


if __name__ == "__main__":
    unittest.main()
