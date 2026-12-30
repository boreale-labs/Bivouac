"""What is named without a sheet (not-listed.json): no address, no sheet, and only for a source that is not public."""
import json
import re
import sys
import unittest
from pathlib import Path

from tests import builders  # noqa: F401  (puts tools/ on the path)

import not_listed

ROOT = Path(__file__).resolve().parent.parent
LIBRARY = ROOT / "library" / "boreale-site"
sys.path.insert(0, str(LIBRARY))

ENTRY = {"id": "closed", "name": "Closed", "author": "someone", "repository": 1, "consoles": ["ps4"],
         "why": "no-source", "summary": "Does a thing.", "unlocks": True, "shop": False, "stated": True, "read": "2026-12-30"}
LEFT = [{"repository": 1, "why": "no-source"}]


class TheFile(unittest.TestCase):
    def test_what_is_named_holds(self):
        left = json.loads((ROOT / "left-out.json").read_text(encoding="utf-8"))["left_out"]
        self.assertEqual(not_listed.problems(not_listed.load(), set(), left), [])

    def test_an_entry_has_no_address_no_sheet_and_no_other_reason(self):
        self.assertEqual(not_listed.problems([ENTRY], set(), LEFT), [])
        self.assertTrue(not_listed.problems([{**ENTRY, "summary": "See https://example.org"}], set(), LEFT))
        self.assertTrue(not_listed.problems([ENTRY], {1}, LEFT))
        self.assertTrue(not_listed.problems([ENTRY], set(), [{"repository": 1, "why": "rules"}]))
        self.assertTrue(not_listed.problems([{**ENTRY, "url": "x"}], set(), LEFT))

    @unittest.skipUnless((LIBRARY / "boreale_site").is_dir(), "library/boreale-site is not checked out")
    def test_only_an_author_who_says_it_is_said_to_keep_the_source(self):
        catalog = json.loads((ROOT / "site" / "i18n" / "en-US.json").read_text(encoding="utf-8"))
        self.assertIn(catalog["out_why"], not_listed.card(ENTRY, "en-US", catalog, {}))
        silent = not_listed.card({**ENTRY, "stated": False}, "en-US", catalog, {})
        self.assertIn(catalog["out_repo"], silent)
        self.assertNotIn(catalog["out_why"], silent)

    @unittest.skipUnless((LIBRARY / "boreale_site").is_dir(), "library/boreale-site is not checked out")
    def test_the_page_links_to_nothing(self):
        catalog = json.loads((ROOT / "site" / "i18n" / "en-US.json").read_text(encoding="utf-8"))
        cards = [not_listed.card(one, "en-US", catalog, {}) for one in not_listed.load()]
        self.assertTrue(cards)
        self.assertFalse([card for card in cards if re.search(r'<a\b|href="(?!#)', card)])


if __name__ == "__main__":
    unittest.main()
