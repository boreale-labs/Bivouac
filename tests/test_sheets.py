import json
import tempfile
import unittest
from pathlib import Path

from tests import builders  # noqa: F401  (puts tools/ on the path)

import check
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

    def test_what_unlocks_a_console_says_it(self):
        for purpose in sheets.UNLOCKING:
            self.assertEqual(len(sheets.problems("lamp", {**GOOD, "purposes": [purpose]})), 1, purpose)
            self.assertEqual(sheets.problems("lamp", {**GOOD, "purposes": [purpose], "unlocks": True}), [], purpose)
        self.assertTrue(sheets.problems("lamp", {**GOOD, "unlocks": False}))

    def test_a_warning_is_one_the_site_has_words_for(self):
        self.assertEqual(sheets.problems("lamp", {**GOOD, "warns": ["game", "keys"]}), [])
        for warns in ([], ["copies", "copies"], ["danger"], "copies", [1], [["copies"]]):
            self.assertTrue(sheets.problems("lamp", {**GOOD, "warns": warns}), warns)
        for path in sorted((sheets.ROOT / "site/i18n").glob("*.json")):
            words = json.loads(path.read_text(encoding="utf-8"))
            for kind in sheets.WARNS:
                self.assertTrue(words[f"warns_{kind}_title"] and words[f"warns_{kind}_text"], (path.name, kind))

    def test_a_plugin_of_the_steam_deck(self):
        plugin = {**GOOD, "files": [{"console": "deck", "file": "lamp.zip"}], "root": True}
        self.assertEqual(sheets.problems("lamp", plugin), [])
        self.assertEqual(sheets.problems("lamp", {**plugin, "store": True, "files": [{"console": "deck"}]}), [])
        for wrong in ({"files": [{"console": "deck"}]}, {"root": False}, {"store": "yes"}):
            self.assertTrue(sheets.problems("lamp", {**plugin, **wrong}), wrong)
        self.assertTrue(sheets.problems("lamp", {**GOOD, "root": True}))        # Only a plugin has rights to speak of.

    def test_a_playstation_file_says_its_kind(self):
        file = {"console": "ps4", "file": "lamp.pkg", "kind": "pkg"}
        for good in (file, {**file, "console": "ps5", "kind": "app"}, {**file, "firmware": {"min": "5.05", "max": "11.00"}},
                     {**file, "firmware": {"source": "Tested on 9.00."}}):
            self.assertEqual(sheets.problems("lamp", {**GOOD, "files": [good]}), [], good)
        for wrong in ({"console": "ps4", "file": "lamp.pkg"}, {**file, "kind": "app"}, {**file, "kind": "nro"}, {**file, "console": "switch"},
                      {**file, "firmware": {}}, {**file, "firmware": {"source": ""}}, {**file, "firmware": {"min": "any"}}):
            self.assertTrue(sheets.problems("lamp", {**GOOD, "files": [wrong]}), wrong)

    def test_a_file_for_one_model_has_its_proof(self):
        model = {"name": "series", "how": "only", "source": "Xbox Series consoles only."}
        file = {"console": "xboxone", "file": "lamp.msix", "kind": "msix"}
        for good in (model, {**model, "name": "one", "how": "made"}):
            self.assertEqual(sheets.problems("lamp", {**GOOD, "files": [{**file, "model": good}]}), [], good)
        for wrong in ({}, {"name": "series", "how": "only"}, {**model, "name": "new"}, {**model, "how": "best"}, {**model, "source": ""}):
            self.assertTrue(sheets.problems("lamp", {**GOOD, "files": [{**file, "model": wrong}]}), wrong)
        self.assertTrue(sheets.problems("lamp", {**GOOD, "files": [{"console": "ps4", "file": "lamp.pkg", "kind": "pkg", "model": model}]}))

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
        self.assertTrue(sheets.paths())
        for path in sheets.paths():
            sheet = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(sheets.problems(path.stem, sheet) or check.misplaced(path, sheet), [], path.name)

    def test_each_sheet_has_one_folder(self):
        ps4, ps5 = ({"console": console, "file": "lamp.elf", "kind": "elf"} for console in ("ps4", "ps5"))
        for files, place in ((GOOD["files"], "apps/nintendo/switch/i-o/lamp.json"), ([ps5], "apps/playstation/ps5/i-o/lamp.json"),
                             ([ps4, ps5], "apps/playstation/ps4/i-o/lamp.json"), ([*GOOD["files"], ps4], "apps/nintendo/switch/i-o/lamp.json")):
            self.assertEqual(sheets.place({**GOOD, "files": files}), place)
        self.assertEqual({sheets.place({**GOOD, "files": [{"console": console}]}).split("/")[2] for console in sheets.CONSOLES}, set(sheets.CONSOLES))

    def test_a_console_is_sorted_by_ranges_of_first_letters(self):
        vita = [{"console": "vita", "file": "lamp.vpk", "kind": "vpk"}]
        for name, place in (("lamp", "apps/playstation/vita/i-o/lamp.json"), ("3d-lamp", "apps/playstation/vita/0-c/3d-lamp.json"), ("candle", "apps/playstation/vita/0-c/candle.json"),
                            ("dusk", "apps/playstation/vita/d-h/dusk.json"), ("vita-lamp", "apps/playstation/vita/v-z/vita-lamp.json"), ("zest", "apps/playstation/vita/v-z/zest.json")):
            self.assertEqual(sheets.place({**GOOD, "id": name, "files": vita}), place)
        self.assertEqual(sheets.place({**GOOD, "files": [{"console": "n3ds"}, {"console": "switch"}]}), "apps/nintendo/n3ds/i-o/lamp.json")
        self.assertEqual({sheets.place({**GOOD, "files": [{"console": console}]}).split("/")[3] for console in sheets.CONSOLES}, {"i-o"})     # On every console.
        found = [sheets.span(first) for first in "0123456789abcdefghijklmnopqrstuvwxyz"]
        self.assertEqual((found, sorted(set(found))), (sorted(found), sorted(sheets.RANGES)))            # Every first character has one range, in order.
        with tempfile.TemporaryDirectory() as folder:
            root, lamp = Path(folder), {**GOOD, "files": vita}
            for name in ("apps/playstation/vita/lamp.json", "apps/playstation/vita/l/lamp.json", "apps/playstation/vita/p-r/lamp.json"):          # Where it used to go, then the wrong range.
                wrong = check.misplaced(root / name, lamp, root)
                self.assertIn("sorted by the first character of their id", wrong[0])
                self.assertIn("goes in apps/playstation/vita/i-o/", wrong[0])
            self.assertEqual(check.misplaced(root / "apps/playstation/vita/i-o/lamp.json", lamp, root), [])
            self.assertIn("the first console of its `files` is vita", check.misplaced(root / "apps/playstation/ps5/lamp.json", lamp, root)[0])
            (root / "apps/playstation/vita").mkdir(parents=True)
            (root / "apps/playstation/vita/lamp.json").write_text(json.dumps(lamp), encoding="utf-8")
            self.assertEqual(check.move(root), ["apps/playstation/vita/lamp.json -> apps/playstation/vita/i-o/lamp.json"])

    def test_a_folder_github_cannot_list_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for place, count in (("apps/nintendo/nds/0-c", sheets.NEAR - 1), ("apps/nintendo/wii/i-o", sheets.NEAR), ("apps/playstation/vita/v-z", sheets.MOST + 1)):
                (root / place).mkdir(parents=True)
                for at in range(count):
                    (root / place / f"lamp-{at}.json").write_text("{}", encoding="utf-8")
            full, near = check.crowded(root)
            self.assertEqual([one.split("/ holds ")[0] for one in full], ["apps/playstation/vita/v-z"])
            self.assertIn(f"holds {sheets.MOST + 1} sheets", full[0])
            self.assertIn("needs cutting in `RANGES`", full[0])
            self.assertEqual([one.split("/ holds ")[0] for one in near], ["apps/nintendo/wii/i-o"])
        self.assertEqual(check.crowded()[0], [])

    def test_a_sheet_in_the_wrong_folder_is_refused_then_moved(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            torch = {**GOOD, "id": "torch", "files": [{"console": "ps5", "file": "torch.elf", "kind": "elf"}]}
            for name, sheet in (("apps/lamp.json", GOOD), ("apps/nintendo/switch/torch.json", torch)):
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text(json.dumps(sheet), encoding="utf-8")
            wrong = check.misplaced(root / "apps/nintendo/switch/torch.json", torch, root)
            self.assertIn("is in apps/nintendo/switch/", wrong[0])
            self.assertIn("goes in apps/playstation/ps5/", wrong[0])
            self.assertEqual(len(check.move(root)), 2)
            self.assertEqual([path.relative_to(root).as_posix() for path in sheets.paths(root / "apps")],
                             ["apps/nintendo/switch/i-o/lamp.json", "apps/playstation/ps5/s-u/torch.json"])
            self.assertEqual([sheet["id"] for sheet in sheets.load(root / "apps")], ["lamp", "torch"])
            self.assertEqual(check.move(root), [])


if __name__ == "__main__":
    unittest.main()
