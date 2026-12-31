"""The comments of the sheets: where the discussions are, what a sheet asks the frame for, and who is its author."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import comments  # noqa: E402
from tests.test_site import LIBRARY, Building, app  # noqa: E402
if LIBRARY:
    import comments_page
    import whole

PLACE = {"repo": "R_one", "category": "DIC_two", "name": "Sheets"}


def answer(enabled=True, *slugs) -> dict:
    nodes = [{"id": "DIC_two", "slug": slug, "name": "Sheets"} for slug in slugs]
    return {"data": {"repository": {"id": "R_one", "hasDiscussionsEnabled": enabled, "discussionCategories": {"nodes": nodes}}}}


class Reading(unittest.TestCase):
    def test_the_two_ids_of_the_category(self):
        self.assertEqual(comments.fetch(lambda *_: answer(True, "general", "sheets")), PLACE)

    def test_without_discussions_or_the_category_there_is_no_place(self):
        self.assertIsNone(comments.fetch(lambda *_: answer(False, "sheets")))
        self.assertIsNone(comments.fetch(lambda *_: answer(True, "general")))
        with self.assertRaises(ValueError):
            comments.fetch(lambda *_: {"errors": [{"message": "no"}]})

    def test_what_is_kept_is_read_only_in_its_schema(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            for kept, found in ((None, None), ({}, None), ({"schema": 1, "sheets": {}}, None), ({"schema": 3, **PLACE}, None),
                                ({"schema": 2, **PLACE, "more": 1}, PLACE)):
                if kept is not None:
                    (data / "comments.json").write_text(json.dumps(kept), encoding="utf-8")
                self.assertEqual(comments.read(data), found, kept)


@unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
class Showing(Building):
    def built(self, place=None, language="en-US") -> str:
        with mock.patch.object(comments, "read", lambda _: place):
            self.out = self.build(app("lamp"))
        return whole.page(self.out, "app/lamp/", language)

    def test_the_sheet_asks_for_its_own_discussion(self):
        page = self.built(PLACE)
        self.assertIn('data-term="app/lamp"', page)
        self.assertIn('data-repo="R_one"', page)
        self.assertIn('data-category="DIC_two"', page)
        self.assertIn("talk.js", page)
        self.assertIn("frame-src https://giscus.app;", page)
        self.assertNotIn('src="https://giscus.app', page)

    def test_the_author_is_marked_by_the_looks_of_their_account(self):
        self.built(PLACE)
        owner = comments_page.owner(app("lamp"))
        looks = (self.out / "assets" / "talk" / f"{owner.lower()}.css").read_text(encoding="utf-8")
        self.assertIn('@import url("../talk.css");', looks)
        self.assertIn(f'[href="https://github.com/{owner}" i]::after', looks)
        self.assertIn('html[lang="fr"] main { --talk-author: "Auteur"; }', (self.out / "assets" / "talk.css").read_text(encoding="utf-8"))

    def test_who_is_an_author(self):
        lamp = app("lamp")
        owner = comments_page.owner(lamp).lower()
        lamp["files"][0]["programs"] = [{"said": {"author": "Maker, Friend & a name with spaces"}}]
        # A person's repository: its owner, and nobody their programs name.
        self.assertEqual(comments_page.authors(lamp), [owner])
        lamp["owner"] = {"kind": "organisation"}
        self.assertEqual(comments_page.authors(lamp), sorted([owner, "friend", "maker"]))
        self.assertEqual(comments_page.look(lamp), "_".join(comments_page.authors(lamp)))
        lamp["authors"] = [{"login": "Second"}]
        self.assertIn("second", comments_page.authors(lamp))

    def test_no_place_no_part(self):
        self.assertNotIn('id="comments"', self.built())
