"""The collections (tools/picks.py): their format, what keeps them standing, and their pages."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import picks  # noqa: E402
import sheets  # noqa: E402
from tests.test_site import LIBRARY, Building, app  # noqa: E402

if LIBRARY:
    import build_site
    import picks_page


def one(*ids, **more) -> dict:
    return {"schema": 1, "id": "evening", "title": "First <evening>", "summary": "Two things to start with",
            "homebrews": [{"id": name, "why": f"Why {name}"} for name in ids or ("lamp", "torch")], "reviewed": "2026-12-30", **more}


class Format(unittest.TestCase):
    def folder(self, **files) -> Path:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        (root / "collections").mkdir()
        for name, content in files.items():
            (root / "collections" / f"{name}.json").write_text(json.dumps(content, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return root

    def test_those_of_the_repository_are_good(self):
        self.assertEqual(picks.check({sheet["id"] for sheet in sheets.load()}), [])
        self.assertGreaterEqual(len(picks.load()), 1)

    def test_what_is_refused(self):
        self.assertEqual(picks.problems("evening", one()), [])
        for wrong in (one("lamp"), one("lamp", "lamp"), one(title="Ends."), one(reviewed="today"), one(colour="red"), one(id="other"), one(schema=2)):
            self.assertTrue(picks.problems("evening", wrong), wrong)

    def test_a_homebrew_without_a_sheet_is_refused(self):
        root = self.folder(evening=one())
        self.assertEqual(picks.check({"lamp", "torch"}, root), [])
        self.assertIn("picks torch, which has no sheet", picks.check({"lamp"}, root)[0])

    def test_a_newer_schema_is_absent_and_left_as_it_is(self):
        root = self.folder(evening=one(), later=one(id="later", schema=2, order="new"))
        self.assertEqual([found["id"] for found in picks.load(root)], ["evening"])
        before = (root / "collections" / "later.json").read_text(encoding="utf-8")
        picks.forget("lamp", root)
        self.assertEqual((root / "collections" / "later.json").read_text(encoding="utf-8"), before)

    def test_a_withdrawn_homebrew_leaves_its_collections(self):
        root = self.folder(evening=one("lamp", "torch", "wick"), pair=one(id="pair"))
        picks.forget("lamp", root)
        self.assertEqual([entry["id"] for entry in picks.load(root)[0]["homebrews"]], ["torch", "wick"])
        self.assertFalse((root / "collections" / "pair.json").exists())

    def test_only_what_is_added_has_to_be_looked_after(self):
        index = {"apps": [app("lamp"), app("torch", upkeep={"state": "unmaintained", "crashes": False})], "archived": [{"id": "wick"}]}
        self.assertEqual(picks.neglected([one("lamp", "torch")], [one("lamp", "torch")], index), [])
        found = picks.neglected([one("lamp", "torch")], [one("lamp", "torch", "wick")], index)
        self.assertEqual(len(found), 1)
        self.assertIn("wick", found[0])
        self.assertEqual(len(picks.neglected([], [one("lamp", "torch")], index)), 1)

    def test_what_falls_is_said_once(self):
        last = {"apps": [app("lamp"), app("torch")], "archived": []}
        now = {"apps": [app("lamp", upkeep={"state": "archived", "crashes": False})], "archived": [{"id": "torch"}]}
        found = picks.fallen([one(), one("lamp", "wick", id="pair")], last, now)
        self.assertEqual(len(found), 2)
        self.assertIn("**lamp**", found[0])
        self.assertIn("collections/evening.json, collections/pair.json", found[0])
        self.assertIn("**torch**", found[1])
        self.assertEqual(picks.fallen([one()], now, now), [])


@unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
class Pages(Building):
    def built(self, *collections, **more) -> Path:
        with mock.patch.object(picks, "load", return_value=list(collections)):
            return self.build(app(), app("torch", upkeep={"state": "archived", "crashes": False}), **more)

    def test_a_collection_has_its_page_and_the_ways_to_it(self):
        out = self.built(one())
        page = (out / "collections" / "evening" / "index.html").read_text(encoding="utf-8")
        self.assertIn("First &lt;evening&gt;", page)
        self.assertIn("Why lamp", page)
        self.assertIn('class="left"', page)     # torch is archived: said, not hidden
        for path in ("index.html", "collections/index.html", "apps/switch/index.html"):
            self.assertIn("collections/evening/", (out / path).read_text(encoding="utf-8"), path)

    def test_two_collections_never_wear_the_same_colour(self):
        index = {"apps": [app("lamp"), app("torch")]}
        found = picks_page.shown(index, [one(), one("lamp", "torch", id="pair"), one("torch", "lamp", id="third")])
        self.assertEqual(len(set(picks_page.hues(found).values())), 3)

    def test_the_camp_shows_what_most_of_a_collection_does(self):
        self.assertEqual(picks_page.theme([({"category": "saves"}, ""), ({"category": "files"}, ""), ({"category": "files"}, "")]), "files")
        self.assertIn("coll-art", (self.built(one()) / "collections" / "evening" / "index.html").read_text(encoding="utf-8"))

    def test_a_sheet_leads_to_the_collections_that_picked_it(self):
        out = self.built(one(), one("torch", "lamp", id="pair", title="A pair"))
        page = (out / "app" / "lamp" / "index.html").read_text(encoding="utf-8")
        self.assertIn('class="in-colls"', page)
        for way in ("collections/evening/", "collections/pair/", "A pair"):
            self.assertIn(way, page)
        french = (out / "fr" / "app" / "lamp" / "index.html").read_text(encoding="utf-8")
        self.assertIn(build_site.texts()["fr"]["picks_in"], french)

    def test_a_sheet_in_no_collection_says_nothing(self):
        out = self.built(one("torch", "gone"))
        self.assertNotIn("in-colls", (out / "app" / "lamp" / "index.html").read_text(encoding="utf-8"))

    def test_what_is_gone_is_left_out(self):
        out = self.built(one("lamp", "gone"), one("gone", "lost", id="empty"))
        self.assertNotIn("Why gone", (out / "collections" / "evening" / "index.html").read_text(encoding="utf-8"))
        self.assertFalse((out / "collections" / "empty").exists())
        self.assertNotIn("collections/empty/", (out / "collections" / "index.html").read_text(encoding="utf-8"))

    def test_the_devices_are_those_they_all_have(self):
        both, switch = app("lamp"), app("torch")
        both["files"].append({**both["files"][0], "console": "switch2"})
        self.assertEqual(picks_page.devices([both, switch]), ["switch"])
        self.assertEqual(picks_page.devices([both, app("wick", {**switch["files"][0], "console": "ps5"})]), ["switch", "switch2", "ps5"])
        self.assertIn("picks_title", build_site.texts()["en-US"])


if __name__ == "__main__":
    unittest.main()
