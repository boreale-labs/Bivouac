"""The open format: what make writes, what check refuses, and Bivouac's own source."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import own_source
import source

EXAMPLE = ROOT / "examples" / "source"


def file(name="lamp.nro", *programs, console="switch", **more) -> dict:
    return {"console": console, "name": name, "programs": [{"path": path} for path in programs], "wanted": None,
            "inside": {"places": [{"path": "switch/lamp/"}, {"path": "README.md"}]}, **more}


class Format(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name) / "source"
        shutil.copytree(EXAMPLE, self.folder)

    def change(self, name: str, change) -> list[str]:
        """What check says once `change` was made to a file."""
        path = self.folder / name
        value = json.loads(path.read_text(encoding="utf-8"))
        change(value)
        path.write_text(json.dumps(value), encoding="utf-8")
        return source.Check(str(self.folder)).run().wrong

    def remade(self, name: str, change) -> list[str]:
        """The same, the lists made again: only the sheet itself is at fault."""
        self.change(name, change)
        source.make(self.folder, False)
        return source.Check(str(self.folder)).run().wrong

    def test_the_example_is_a_source(self):
        self.assertEqual(source.Check(str(EXAMPLE)).run().wrong, [])

    def test_made_again_nothing_moves_but_the_day(self):
        before = {path: path.read_bytes() for path in self.folder.rglob("*.json") if path.name != "source.json"}
        source.make(self.folder, False)
        self.assertEqual(before, {path: path.read_bytes() for path in before})
        self.assertEqual(json.loads((self.folder / "source.json").read_text())["lists"], json.loads((EXAMPLE / "source.json").read_text())["lists"])

    def test_an_unknown_field_is_kept_and_accepted(self):
        self.assertEqual(self.remade("app/paper-lamp.json", lambda sheet: sheet.update(later={"a": 1})), [])
        self.assertIn("later", json.loads((self.folder / "app/paper-lamp.json").read_text()))

    def test_a_newer_schema_is_refused_and_not_written_over(self):
        self.assertTrue(self.change("app/paper-lamp.json", lambda sheet: sheet.update(schema=2)))
        with self.assertRaises(SystemExit):
            source.make(self.folder, False)
        self.assertEqual(json.loads((self.folder / "app/paper-lamp.json").read_text())["schema"], 2)

    def test_a_schema_left_out_is_refused(self):
        self.assertTrue(self.change("source.json", lambda entry: entry.pop("schema")))

    def test_a_list_that_is_not_the_one_named(self):
        self.assertTrue(self.change("apps-switch.json", lambda content: content["apps"][0].update(version="9")))

    def test_a_list_cannot_hide_a_risk(self):
        wrong = self.change("apps-switch.json", lambda content: content["apps"][1].pop("risk"))
        self.assertTrue(any("`risk`" in line for line in wrong))

    def test_what_is_refused_of_a_file(self):
        for more in ({"url": "http://homebrew.example.org/a.nro"}, {"sha256": "AB"}, {"size": 0}, {"name": "../a.nro"}, {"version": ""}):
            with self.subTest(more):
                self.assertTrue(self.change("app/paper-lamp.json", lambda sheet, more=more: sheet["files"][0].update(more)))
                self.setUp()

    def test_a_place_never_leaves_the_card(self):
        for to in ("../a.nro", "/switch/a.nro", "sdmc:/a.nro", "switch//a.nro", "switch\\a.nro", ""):
            with self.subTest(to):
                self.assertIsNotNone(source.install({"how": "file", "to": to}, "switch"))
        for more in ({"from": "../"}, {"from": "a"}, {"to": "/switch/"}, {"take": []}, {"take": ["../b"]}):
            with self.subTest(more):
                self.assertIsNotNone(source.install({"how": "archive", **more}, "switch"))
        self.assertIsNone(source.install({"how": "archive", "from": "nx/", "to": "switch/lamp/"}, "switch"))
        self.assertIsNone(source.install({"how": "a-later-way"}, "switch"))

    def test_a_homebrew_without_a_file_has_a_page(self):
        def page(sheet):
            for field in ("url", "size", "sha256", "install"):
                sheet["files"][0].pop(field)
        self.assertEqual(self.remade("app/paper-lamp.json", page), [])
        self.assertTrue(self.remade("app/paper-lamp.json", lambda sheet: sheet["files"][0].pop("page")))

    def test_a_link_to_nothing(self):
        self.assertTrue(self.remade("app/tide-clock.json", lambda sheet: sheet["links"]["works_with"].append({"id": "gone"})))

    def test_needs_with_a_choice(self):
        self.assertEqual(self.remade("app/tide-clock.json", lambda sheet: sheet["links"].update(
            needs=[{"any": [{"id": "paper-lamp"}, {"name": "Another"}]}])), [])


class Own(unittest.TestCase):
    def test_a_sheet_the_format_refuses_is_said_before_the_merge(self):
        said = json.loads((EXAMPLE / "app/paper-lamp.json").read_text(encoding="utf-8"))
        app = said | {"repository": {"name": "org/lamp"}, "files": [file("lamp.zip", "lamp.nro") | {
            "version": "1", "url": "https://example.org/lamp.zip", "size": 1, "sha256": "0" * 64}]}
        self.assertEqual(own_source.wrong(app), [])
        app["files"][0]["install"] = {"how": "archive", "from": "./"}
        self.assertEqual(len(own_source.wrong(app)), 1)

    def test_where_a_file_goes(self):
        self.assertEqual(own_source.install(file()), {"how": "file", "to": "switch/lamp.nro"})
        self.assertEqual(own_source.install(file("lamp.ovl")), {"how": "file", "to": "switch/.overlays/lamp.ovl"})
        self.assertEqual(own_source.install(file("lamp.zip", "Lamp-1/switch/lamp/lamp.nro")), {"how": "archive", "from": "Lamp-1/", "take": ["switch/"]})
        self.assertEqual(own_source.install(file("lamp.zip", "./switch/lamp/lamp.nro")), {"how": "archive", "from": "", "take": ["switch/"]})

    def test_what_unlocks_a_console_is_not_installed(self):
        said = json.loads((EXAMPLE / "app/paper-lamp.json").read_text(encoding="utf-8"))
        said |= {"repository": {"name": "org/lamp"}, "files": [file() | {"version": "1", "url": "https://example.org/lamp.nro", "size": 1, "sha256": "0" * 64}]}
        self.assertIsNotNone(own_source.sheet(said)["files"][0]["install"])
        warned = own_source.sheet(said | {"unlocks": True})
        self.assertIsNone(warned["files"][0]["install"])
        line = source.row(warned, warned["files"][0], b"")
        self.assertEqual((line["unlocks"], line["installs"]), (True, False))

    def test_what_warns_is_not_installed(self):
        said = json.loads((EXAMPLE / "app/paper-lamp.json").read_text(encoding="utf-8"))
        said |= {"repository": {"name": "org/lamp"}, "files": [file() | {"version": "1", "url": "https://example.org/lamp.nro", "size": 1, "sha256": "0" * 64}], "warns": ["copies"]}
        warned = own_source.sheet(said)
        self.assertIsNone(warned["files"][0]["install"])
        line = source.row(warned, warned["files"][0], b"")
        self.assertEqual((line["warns"], line["installs"]), (["copies"], False))
        self.assertEqual(own_source.wrong(said), [])

    def test_what_is_not_known_is_not_guessed(self):
        self.assertIsNone(own_source.install(file("lamp.zip", "lamp.nro")))
        self.assertIsNone(own_source.install(file("lamp.zip", "a/switch/a.nro", "b/switch/b.nro")))
        self.assertIsNone(own_source.install(file("lamp.zip", "switch/a.nro", wanted="switch/*")))
        self.assertIsNone(own_source.install(file("lamp.elf", console="ps5")))

    def test_the_sheet_has_the_last_word(self):
        said = {"how": "archive", "to": "switch/lamp/"}
        self.assertEqual(own_source.install(file("lamp.zip", "lamp.nro", install=said)), said)

    def test_a_folder_named_after_the_version(self):
        said = {"how": "archive", "from": "Lamp-*/", "to": "switch/"}
        self.assertEqual(own_source.install(file("lamp.zip", "Lamp-1.2/lamp.nro", install=said)), {**said, "from": "Lamp-1.2/"})
        self.assertIsNone(own_source.install(file("lamp.zip", "Paper-1.2/lamp.nro", install=said)))

    def test_a_star_more_moves_no_rev(self):
        def rev(stars):
            app = {"id": "lamp", "name": "Lamp", "summary": "Lights", "repository": {"id": 1, "name": "example/lamp", "stars": stars},
                   "files": [file(url="https://example.org/a", size=1, sha256="ab" * 32, version="1")], "life": {"downloads": stars}}
            with tempfile.TemporaryDirectory() as folder:
                own_source.publish(Path(folder), {"date": "2026-12-25", "apps": [app]}, {"fr": {"Lights": "Éclaire"}}, "https://example.org/")
                self.assertEqual(source.Check(folder).run().wrong, [])
                self.assertEqual(json.loads((Path(folder) / "text/fr/apps-switch.json").read_text())["summaries"], {"lamp": "Éclaire"})
                self.assertEqual(json.loads((Path(folder) / "text/fr/sheets-switch.json").read_text()), {"schema": 1, "texts": {"Lights": "Éclaire"}})
                return json.loads((Path(folder) / "apps-switch.json").read_text())["apps"][0]["rev"]
        self.assertEqual(rev(1), rev(2))

    def sheets(self):
        both = [{"id": "lamp", "name": "Lamp", "summary": "Lights", "features": ["Dims", "Glows"],
                 "files": [{"console": "switch", "version": "1", "page": "https://example.org/lamp"}, {"console": "wiiu", "version": "1", "page": "https://example.org/lamp"}]},
                {"id": "tide", "name": "Tide", "summary": "Tells the tide", "features": ["Glows"], "files": [{"console": "switch", "version": "2", "page": "https://example.org/tide"}]}]
        return both, {"fr": {"Lights": "Éclaire", "Glows": "Luit", "Tells the tide": "Dit la marée", "Dims": "Dims"}}

    def test_a_console_has_the_texts_of_its_homebrew_in_one_file(self):
        with tempfile.TemporaryDirectory() as folder:
            entry = source.write(Path(folder), {"id": "org.example", "name": "A", "about": "B", "home": "https://example.org/"}, *self.sheets(), "2026-12-26")
            self.assertEqual(entry["sheet_texts"], "text/{language}/sheets-{console}.json")
            read = lambda name: json.loads((Path(folder) / name).read_text(encoding="utf-8"))  # noqa: E731
            # Each text once, a homebrew of two consoles in both, and nothing for a text that stays as it is.
            self.assertEqual(read("text/fr/sheets-switch.json"), {"schema": 1, "texts": {"Lights": "Éclaire", "Glows": "Luit", "Tells the tide": "Dit la marée"}})
            self.assertEqual(read("text/fr/sheets-wiiu.json"), {"schema": 1, "texts": {"Lights": "Éclaire", "Glows": "Luit"}})
            self.assertEqual(read("text/fr/app/lamp.json")["texts"], read("text/fr/sheets-wiiu.json")["texts"])
            self.assertEqual(source.Check(folder).run().wrong, [])

    def test_the_texts_of_each_homebrew_can_be_left_out(self):
        with tempfile.TemporaryDirectory() as folder:
            source.write(Path(folder), {"id": "org.example", "name": "A", "about": "B", "home": "https://example.org/"}, *self.sheets(), "2026-12-26", each=False)
            self.assertFalse((Path(folder) / "text/fr/app").exists())
            self.assertTrue((Path(folder) / "text/fr/sheets-switch.json").exists())
            self.assertEqual(source.Check(folder).run().wrong, [])

    def test_texts_that_are_not_texts_are_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            source.write(Path(folder), {"id": "org.example", "name": "A", "about": "B", "home": "https://example.org/"}, *self.sheets(), "2026-12-26")
            (Path(folder) / "text/fr/sheets-switch.json").write_text('{"schema": 1, "summaries": {}}', encoding="utf-8")
            self.assertTrue(any("sheets" in one or "texts" in one for one in source.Check(folder).run().wrong))
            entry = json.loads((Path(folder) / "source.json").read_text(encoding="utf-8")) | {"sheet_texts": "text/{language}/all.json"}
            (Path(folder) / "source.json").write_text(json.dumps(entry), encoding="utf-8")
            self.assertTrue(any("sheet_texts" in one for one in source.Check(folder).run().wrong))


if __name__ == "__main__":
    unittest.main()
