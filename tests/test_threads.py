"""The forum threads of a sheet: what proves one, what the daily run can see of it, and what the site says."""
import datetime
import unittest

from tests import builders  # noqa: F401  (puts tools/ on the path)
from tests.test_sheets import GOOD
from tests.test_site import Building, app

import sheets
import threads

URL = "https://gbatemp.net/threads/lamp-a-light.123456/"
SOURCE = f"https://github.com/someone/lamp/blob/{'a' * 40}/README.md?plain=1#L5"
NAMED = {"url": URL, "title": "Lamp <a light>", "kind": "author", "source": SOURCE, "read": "2026-12-25"}


class Written(unittest.TestCase):
    def test_a_thread_has_its_proof(self):
        opened = {**{key: NAMED[key] for key in ("url", "title", "kind", "read")}, "by": "Someone"}
        other = {**NAMED, "url": "https://gbatemp.net/threads/another.7/", "kind": "discussion"}
        for good in ([NAMED], [opened], [NAMED, other]):
            self.assertEqual(sheets.problems("lamp", {**GOOD, "threads": good}), [], good)
        helper = {"login": "Helper", "quote": "Made with Helper", "source": SOURCE}
        self.assertEqual(sheets.problems("lamp", {**GOOD, "authors": [helper], "threads": [{**opened, "by": "helper"}]}), [])

    def test_what_is_refused(self):
        without = {key: value for key, value in NAMED.items() if key != "source"}
        for wrong in ([], {}, "x", ["x"], [without], [{**without, "by": "stranger"}], [{**NAMED, "kind": "discussion", "by": "someone"}],
                      [NAMED, {**NAMED, "url": "https://gbatemp.net/threads/renamed.123456/"}], [NAMED] * 4, [{**NAMED, "views": "9"}],
                      [{**NAMED, "kind": "guide"}], [{**NAMED, "title": ""}], [{**NAMED, "title": "x" * 161}], [{**NAMED, "read": "today"}],
                      [{**NAMED, "source": SOURCE.replace("someone", "stranger")}], [{**NAMED, "source": SOURCE.replace("a" * 40, "main")}],
                      *([{**NAMED, "url": url}] for url in ("http://gbatemp.net/threads/lamp.1/", "https://example.org/threads/lamp.1/", URL + "page-2", URL + "?x=1",
                                                          "https://gbatemp.net/download/lamp.1/"))):
            self.assertTrue(sheets.problems("lamp", {**GOOD, "threads": wrong}), wrong)


class Daily(unittest.TestCase):
    def test_a_thread_the_project_no_longer_names(self):
        sheet = {"threads": [NAMED]}
        for page, gone in ((f"[Forum]({URL})", 0), ("https://gbatemp.net/threads/older-title.123456/page-3", 0), ("https://gbatemp.net/threads/123456", 0),
                           (None, 0), ("", 1), ("https://gbatemp.net/threads/lamp-a-light.1234567/", 1)):
            self.assertEqual(len(threads.unnamed(sheet, lambda repository, path, page=page: page)), gone, page)

    def test_a_thread_nobody_has_opened_for_long(self):
        self.assertEqual(threads.old({"threads": [NAMED]}, datetime.date(2027, 6, 23)), [])
        self.assertEqual(threads.old({"threads": [NAMED]}, datetime.date(2027, 6, 24)), [URL])


class Shown(Building):
    def test_the_sheet_leads_to_it(self):
        page = self.sheet(app(threads=[NAMED, {**NAMED, "url": "https://example.org/x"}]))
        self.assertIn(f'<a href="{URL}" lang="und" rel="noreferrer">Lamp &lt;a light&gt;</a>', page)
        self.assertIn("The author's thread", page)
        self.assertRegex(page, r'<details class="leaf" id="threads"><summary><h2>[^<]+</h2><span class="gist">GBAtemp</span></summary>')
        self.assertNotIn("example.org/x", page)

    def test_nothing_without_one(self):
        self.assertNotIn('id="threads"', self.sheet(app()))


if __name__ == "__main__":
    unittest.main()
