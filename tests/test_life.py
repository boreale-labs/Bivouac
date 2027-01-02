import json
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

    def make(self, sheet: dict, carried=None, before=None, answer=None, license="MIT", out=None, files=(), **more):
        with mock.patch.object(pictures, "fetch", side_effect=answer if callable(answer) else lambda url: (answer, "2025-01-01")):
            return pictures.make({"id": "lamp", **sheet}, {"repository": {"license": license, "name": "someone/lamp"}, "files": list(files)},
                                 carried, "abc", out or self.out, self.last, before, **more)

    def mine(self, version: str, count=1) -> dict:
        """Captures of Bivouac's own, as captured() gives them."""
        self.last.mkdir(exist_ok=True)
        files = [f"{number}.png" for number in range(count)]
        for name in files:
            (self.last / name).write_bytes(self.red)
        (self.last / "captures.json").write_text(json.dumps({"schema": 1, "apps": {"lamp": {"version": version, "taken": "2026-12-01", "files": files}}}))
        return pictures.captured(self.last)["lamp"]

    def test_an_icon_and_a_capture(self):
        made = self.make({"shots": ["a.png"]}, self.red, answer=self.red)
        self.assertEqual((made["icon"]["source"], made["shots"][0]["width"], made["shots"][0]["height"]), (None, 1120, 560))
        self.assertIn(made["icon"]["hue"], (20, 30))
        self.assertEqual(len(list(self.out.rglob("*.webp"))), 3)

    def test_a_small_capture_is_written_once(self):
        pictures.Image.new("RGB", (600, 300), "#c03030").save(self.out.parent / "small.png")
        shot = self.make({"shots": ["a.png"]}, answer=(self.out.parent / "small.png").read_bytes())["shots"][0]
        self.assertEqual((shot["small"], shot["width"], len(list(self.out.rglob("*.webp")))), (shot["file"], 600, 1))

    def test_nothing_without_a_license_nor_from_what_is_no_picture(self):
        self.assertIsNone(self.make({}, self.red, license=None))
        self.assertIsNone(self.make({"logo": False}, self.red))
        self.assertIsNone(self.make({}, b"\xff\xd8 no picture"))

    def test_captures_without_a_license_but_no_icon(self):
        made = self.make({"shots": ["a.png"]}, self.red, answer=self.red, license=None)
        self.assertEqual((made["icon"], len(made["shots"])), (None, 1))

    def test_the_last_run_s_when_it_cannot_be_read_today(self):
        made = self.make({"shots": ["a.png"]}, self.red, answer=self.red, out=self.last)
        self.assertEqual(self.make({"shots": ["a.png"]}, None, made), made)
        self.assertEqual(len(list(self.out.rglob("*.webp"))), 3)
        # Another picture was chosen since: the old one goes.
        self.assertIsNone(self.make({"logo": "b.png"}, None, made))

    def test_a_toolkit_s_default_icon_is_no_icon(self):
        for number, template in enumerate(pictures.TEMPLATES):
            path = self.out.parent / f"template-{number}.png"
            pictures.Image.frombytes("RGB", (8, 8), template).resize((256, 256), pictures.Image.NEAREST).save(path)
            self.assertIsNone(self.make({}, path.read_bytes()), number)
        # One the last run published goes too, when its program is not opened again.
        old = self.out.parent / "template-0.png"
        (self.last / "pictures/lamp").mkdir(parents=True)
        pictures.icon(old.read_bytes(), self.last / "pictures/lamp/icon.webp")
        self.assertIsNone(self.make({}, None, {"icon": {"file": "pictures/lamp/icon.webp", "source": None, "hue": 20}}))
        self.assertIsNotNone(self.make({}, self.red))

    def test_a_capture_says_where_when_and_which_version(self):
        shot = self.make({"shots": [{"path": "a b.png", "version": "v1"}]}, answer=self.red, days={"a b.png": "2026-05-02"})["shots"][0]
        self.assertEqual((shot["source"], shot["page"], shot["by"], shot["version"], shot["taken"]),
                         ("a b.png", "https://github.com/someone/lamp/blob/HEAD/a%20b.png", "author", "v1", "2026-05-02"))

    def test_a_picture_kept_elsewhere_must_be_in_the_readme(self):
        url = "https://i.imgur.com/lamp.png"
        for readme, count in ((f"![A lamp]({url})", 1), ("Nothing to see", 0)):
            made = self.make({"shots": [{"url": url}]}, answer=lambda at, readme=readme: (self.red if at == url else readme.encode(), "2026-04-03"))
            self.assertEqual(len(made["shots"]) if made else 0, count)
        self.assertIsNone(made)

    def test_a_newer_version_came_since(self):
        def release(version, date, prerelease=False):
            return {"version": version, "date": date, "prerelease": prerelease}

        new = [release("v2", "2026-06-20"), release("v3-beta", "2026-12-01", True)]
        for version, taken, files, answer in (("v1", None, new, True), ("2", None, new, False), ("v3-beta", None, new, False),
                                              (None, "2026-06-01", new, False), (None, "2026-05-01", new, True), (None, None, new, None),
                                              ("v1", None, new[1:], None)):
            self.assertIs(pictures.behind({"version": version, "taken": taken}, {"files": files}), answer, (version, taken))

    def test_bivouacs_own_after_its_authors_and_the_late_ones_last(self):
        files = [{"version": "v2", "date": "2026-12-01", "prerelease": False}]
        old, new = {"path": "a.png", "version": "v1"}, {"path": "b.png", "version": "v2"}
        made = self.make({"shots": [old, new]}, answer=self.red, files=files, own=self.mine("v2", 3))
        self.assertEqual([(one["by"], one["version"]) for one in made["shots"]], [("author", "v2"), ("bivouac", "v2"), ("bivouac", "v2"), ("bivouac", "v2")])
        self.assertEqual(len(list(self.out.rglob("*.webp"))), 2 * pictures.MOST)      # The fifth is not published.

    def test_where_its_author_shows_others(self):
        page = {"shots_elsewhere": "https://github.com/someone/lamp#readme"}
        for license in ("MIT", None):
            self.assertEqual(self.make(page, license=license), {"icon": None, "shots": [], "elsewhere": page["shots_elsewhere"]})

    def test_the_day_a_capture_last_changed(self):
        answer = {"data": {"r0": {"object": {"p0": {"nodes": [{"committedDate": "2026-05-02T10:00:00Z"}]}, "p1": {"nodes": []}}}}}
        lamp = {"id": "lamp", "repository": {"name": "someone/lamp"}, "shots": ["a.png", {"path": "b.png"}, {"url": "https://i.imgur.com/c.png"}]}
        with mock.patch.object(pictures, "ask", return_value=answer) as ask:
            self.assertEqual(pictures.dates([lamp, {"id": "torch"}]), {"lamp": {"a.png": "2026-05-02"}})
        self.assertNotIn("imgur", ask.call_args.args[1]["query"])
        with mock.patch.object(pictures, "ask", side_effect=OSError):
            self.assertEqual(pictures.dates([lamp]), {})


if __name__ == "__main__":
    unittest.main()
