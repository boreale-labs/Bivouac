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
                       {"summary": "Write to a@example.org"}, {"stars": 5}, {"ours": False}, {"closed": False}, {"reviewed": "today"},
                       {"repository": {"id": "7", "name": "someone/lamp"}}, {"repository": {"id": 7, "name": "https://example.org"}},
                       {"files": []}, {"files": [file, file]}, {"files": [{**file, "console": "3ds"}]}, {"files": [{**file, "url": "x"}]}):
            self.assertTrue(sheets.problems("lamp", {**GOOD, **change}), change)
        for field in sheets.REQUIRED:
            self.assertTrue(sheets.problems("lamp", {k: v for k, v in GOOD.items() if k != field}), field)

    def test_a_playstation_file_says_its_kind(self):
        file = {"console": "ps4", "file": "lamp.pkg", "kind": "pkg"}
        for good in (file, {**file, "console": "ps5", "kind": "app"}, {**file, "firmware": {"min": "5.05", "max": "11.00"}},
                     {**file, "firmware": {"source": "Tested on 9.00."}}):
            self.assertEqual(sheets.problems("lamp", {**GOOD, "files": [good]}), [], good)
        for wrong in ({"console": "ps4", "file": "lamp.pkg"}, {**file, "kind": "app"}, {**file, "kind": "nro"}, {**file, "console": "switch"},
                      {**file, "firmware": {}}, {**file, "firmware": {"source": ""}}, {**file, "firmware": {"min": "any"}}):
            self.assertTrue(sheets.problems("lamp", {**GOOD, "files": [wrong]}), wrong)

    def test_what_it_touches_has_its_proof(self):
        read, line = "a" * 40, {"what": "clocks", "where": "source/main.cpp#L12"}
        for good in ({"read": read, "changes": []}, {"read": read, "changes": [line]}, {"read": read, "listens": {"how": "no"}},
                     {"read": read, "listens": {"how": "open", "where": "README.md#L3"}}):
            self.assertEqual(sheets.problems("lamp", {**GOOD, "touches": good}), [], good)
        for wrong in ({"read": read}, {"read": "main", "changes": []}, {"read": read, "changes": [{"what": "clocks"}]}, {"read": read, "changes": [line, line]},
                      {"read": read, "changes": [{**line, "what": "hearts"}]}, {"read": read, "changes": [{**line, "where": "../x"}]},
                      {"read": read, "listens": {"how": "open"}}, {"read": read, "listens": {"how": "no", "where": "a.c"}}):
            self.assertTrue(sheets.problems("lamp", {**GOOD, "touches": wrong}), wrong)

    def test_a_risk_is_documented(self):
        risk = {"kind": "crash", "what": "It can crash", "protect": "Update it", "quote": "It may crash.", "date": "2026-12-25",
                "source": "https://github.com/someone/lamp/blob/main/README.md?plain=1#L3"}
        self.assertEqual(sheets.problems("lamp", {**GOOD, "risks": [risk, {**risk, "system": {"min": "21.0.0"}}]}), [])
        self.assertIn("It can crash", sheets.told({**GOOD, "risks": [risk]}))
        for change in ({"kind": "ugly"}, {"what": ""}, {"what": "It can crash."}, {"protect": "x" * 131}, {"source": "https://example.org/a"}, {"date": "today"}, {"extra": 1}):
            self.assertTrue(sheets.problems("lamp", {**GOOD, "risks": [{**risk, **change}]}), change)
        for field in risk:
            self.assertTrue(sheets.problems("lamp", {**GOOD, "risks": [{k: v for k, v in risk.items() if k != field}]}), field)

    def test_the_sheets_of_the_repository(self):
        for path in (sheets.ROOT / "apps").glob("*.json"):
            self.assertEqual(sheets.problems(path.stem, json.loads(path.read_text(encoding="utf-8"))), [], path.name)


if __name__ == "__main__":
    unittest.main()
