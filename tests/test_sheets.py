import json
import unittest

from tests import builders  # noqa: F401  (puts tools/ on the path)

import sheets

GOOD = {"schema": 1, "id": "lamp", "name": "Lamp", "summary": "Lights a lamp", "category": "system",
        "repository": {"id": 7, "name": "someone/lamp"}, "files": [{"console": "switch", "file": "lamp.nro"}],
        "reviewed": "2026-12-25"}


class Problems(unittest.TestCase):
    def test_a_good_sheet(self):
        self.assertEqual(sheets.problems("lamp", GOOD), [])

    def test_what_is_refused(self):
        file = {"console": "switch", "file": "lamp.nro"}
        for change in ({"schema": 2}, {"id": "torch"}, {"summary": "Lights a lamp."}, {"summary": "x" * 121}, {"category": "best"},
                       {"summary": "Write to a@example.org"}, {"stars": 5}, {"ours": False}, {"reviewed": "today"},
                       {"repository": {"id": "7", "name": "someone/lamp"}}, {"repository": {"id": 7, "name": "https://example.org"}},
                       {"files": []}, {"files": [file, file]}, {"files": [{**file, "console": "3ds"}]}, {"files": [{**file, "url": "x"}]}):
            self.assertTrue(sheets.problems("lamp", {**GOOD, **change}), change)
        for field in sheets.REQUIRED:
            self.assertTrue(sheets.problems("lamp", {k: v for k, v in GOOD.items() if k != field}), field)

    def test_the_sheets_of_the_repository(self):
        for path in (sheets.ROOT / "apps").glob("*.json"):
            self.assertEqual(sheets.problems(path.stem, json.loads(path.read_text(encoding="utf-8"))), [], path.name)


if __name__ == "__main__":
    unittest.main()
