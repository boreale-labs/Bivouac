"""The search: what its two files hold, and what it finds (site/assets/search-engine.js, run by Node.js)."""
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.test_site import LIBRARY, ROOT, Building, app, file

if LIBRARY:
    import search_index
    from boreale_site import html_lang

NODE = shutil.which("node")
ENGINE = ROOT / "site" / "assets" / "search-engine.js"
RUN = """
import { readFileSync } from "node:fs";
const { engine, folder, language, asked } = JSON.parse(readFileSync(0));
const { prepare, search, marked, reason, rescue } = await import(engine);
const read = (name) => JSON.parse(readFileSync(`${folder}/${name}.json`));
const ready = prepare(read("index"), read(language));
console.log(JSON.stringify(asked.map(([query, on]) => {
  const { apps, counts, total, close, words } = search(ready, query, on);
  return { ids: apps.map((one) => one.id), counts, total, close, lit: apps.map((one) => marked(one.name + " | " + one.summary, words).filter(([, found]) => found).map(([text]) => text)), why: apps.map((one) => reason(one, words)), near: rescue(ready, query, on) };
})));
"""


def named(key: str, name: str, *files, **more) -> dict:
    return app(key, *files, **more) | {"name": name}


def life(downloads: int) -> dict:
    return {"downloads": downloads, "releases": [], "created": "2025-01-01", "languages": [], "people": 1, "commits_year": 1, "forks": 0, "origin": None}


def ask(folder: Path, language: str, asked: list) -> list:
    """What the engine answers to each (query, console)."""
    done = subprocess.run([NODE, "--input-type=module", "-e", RUN], input=json.dumps({"engine": ENGINE.as_uri(), "folder": str(folder), "language": language, "asked": asked}),
                          capture_output=True, text=True, timeout=60)
    if done.returncode:
        raise AssertionError(done.stderr)
    return json.loads(done.stdout)


def level(name: str) -> dict:
    return {"level": name, "rules": []}


@unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
class Index(Building):
    def test_the_two_files_go_together_in_each_language(self):
        out = self.build(app("torch"), app("lamp", features=["Dims <it>"]))
        read = lambda name: json.loads((out / "search" / f"{name}.json").read_text(encoding="utf-8"))   # noqa: E731
        facts = read("index")
        self.assertEqual([one[0] for one in facts["apps"]], ["lamp", "torch"])
        languages = {re.search(r'<html lang="([^"]+)"', path.read_text(encoding="utf-8"))[1] for path in out.glob("**/how/index.html")}
        self.assertEqual({path.stem for path in (out / "search").glob("*.json")}, languages | {"index"})
        for language in languages:
            words = read(language)
            self.assertEqual((words["stamp"], len(words["apps"])), (facts["stamp"], 2))
        self.assertEqual(read("en")["apps"][0], ["Lights the <lamp>", ["Dims <it>"]])
        self.assertEqual(read("fr")["apps"][0][2], 1)              # Still in English: the page says so.

    def test_each_page_has_the_way_to_it_and_not_the_index(self):
        import whole
        out = self.build(app())
        for page, home in (((out / "index.html").read_text(encoding="utf-8"), ""), (whole.page(out, "app/lamp/", "fr"), "../../../fr/")):
            self.assertIn("assets/search.js", page)
            self.assertIn("assets/search.css", page)
            self.assertEqual(page.count('class="top-find"'), 1)
            self.assertIn(f'<a class="top-find" href="{home}apps/"', page)
            self.assertNotIn("search-engine.js", page)
        self.assertIn('template="https://bivouac.example.org/#find={searchTerms}"', (out / "opensearch.xml").read_text(encoding="utf-8"))


@unittest.skipUnless(LIBRARY and NODE, "library/boreale-site or Node.js is missing")
class Finding(Building):
    APPS = (
        named("jksv", "JKSV", file("switch"), category="saves", summary="Backs up and restores game saves", purposes=["save-manager"], life=life(2000), quality=level("ridge")),
        named("jksv-ns2", "JKSV-NS2", file("switch2"), category="saves", summary="Backs up and restores game saves; a port of JKSV", purposes=["save-manager"], life=life(1500), quality=level("ridge")),
        named("old-saver", "Old Saver", file("switch", "may-crash"), category="saves", summary="Backs up and restores game saves", purposes=["save-manager"], life=life(10000), quality=level("ridge")),
        named("upthemall", "UpThemAll", file("switch"), category="games", summary="A shooter", purposes=["shooter-game"], life=life(90000), quality=level("summit")),
        named("themer", "Themer", file("switch"), category="themes", summary="Installs looks for the HOME menu", purposes=["home-themes"], quality=level("valley")),
        named("ftpd", "ftpd", file("switch"), category="network", summary="FTP server for the SD card", quality=level("trail")),
        named("sphaira", "Sphaira", file("switch"), file("switch2"), category="launchers", summary="Homebrew menu with a file browser, themes and an installer",
            features=["Also an FTP server", "Starts homebrew"], quality=level("summit")),
        named("mission-control", "MissionControl", file("switch"), category="controllers", summary="Connects other consoles' controllers over Bluetooth, without an adapter",
            quality=level("ridge"), risks=[{"kind": "brick", "what": "x", "protect": "y", "source": "https://github.com/example/x", "date": "2026-12-20"}]),
        named("sys-clk", "sys-clk", file("switch"), category="system", summary="Changes the console's clock speeds", quality=level("ridge"),
              reviewed="2026-12-24", touches={"changes": [{"what": "clocks", "source": "https://github.com/example/sys-clk/blob/1/a.c"}]}),
        named("hearth", "Hearth", file("webos", None, kind="ipk", programs=[], opened=True), category="launchers", summary="Another home screen", quality=level("valley")),
        named("lantern", "Lantern", file("vita", None, kind="vpk", programs=[], opened=True), category="files", summary="Another file manager", quality=level("valley")),
        named("websrv", "websrv", file("ps5", None, kind="elf", programs=[], opened=True), category="launchers", summary="Homebrew launcher in a web page", quality=level("trail")),
        named("lantern-fish", "Lantern Fish", file("n3ds", None, kind="cia", programs=[], opened=True), category="media", summary="Lights the room", quality=level("trail")),
        named("big-lamp", "Big Lamp", file("wiiu", None, kind="wuhb", programs=[], opened=True), category="media", summary="Lights a house", quality=level("trail")),
        named("old-lamp", "Old Lamp", file("wii", None, kind="dol", programs=[], opened=True), category="media", summary="Lights a street", quality=level("trail")),
        named("bright-lamp", "Bright Lamp", file("psp", None, kind="pbp", programs=[], opened=True), category="media", summary="Lights a hand", quality=level("trail")),
        named("tall-lamp", "Tall Lamp", file("ps3", None, kind="pkg", programs=[], opened=True), category="media", summary="Lights a hall", quality=level("trail")),
        named("first-lamp", "First Lamp", file("xbox", None, kind="xbe", programs=[], opened=True), category="media", summary="Lights a cellar", quality=level("trail")),
        named("second-lamp", "Second Lamp", file("xbox360", None, kind="xex", programs=[], opened=True), category="media", summary="Lights a kitchen", quality=level("trail")),
        named("later-lamp", "Later Lamp", file("xboxone", None, kind="msix", programs=[], opened=True), category="media", summary="Lights an attic", quality=level("trail")),
        named("pocket-lamp", "Pocket Lamp", file("nds", None, kind="nds", programs=[], opened=True), category="media", summary="Lights a pocket", quality=level("trail")),
    )

    @classmethod
    def setUpClass(cls):
        cls.kept = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.kept.cleanup)
        one = cls("find")
        shutil.copytree(one.build(*cls.APPS) / "search", Path(cls.kept.name) / "search")
        one.doCleanups()

    def find(self, *asked, language="en") -> list:
        return ask(Path(self.kept.name) / "search", language, [one if isinstance(one, tuple) else (one, "") for one in asked])

    def test_a_name_however_it_is_typed(self):
        asked = ("sphaira", "SPHAIRA", "shpaira", "sphara", "sph", "mission control", "missioncontrol", "jskv", "sphäira")
        for query, found in zip(asked, self.find(*asked), strict=True):
            with self.subTest(query):
                self.assertIn(found["ids"][0], ("sphaira", "mission-control", "jksv"))
                self.assertFalse(found["close"])

    def test_a_need_in_the_pages_language(self):
        saves = ["jksv", "jksv-ns2", "old-saver"]
        for language, queries in {"en": ("back up my saves", "backup"), "fr": ("sauvegardes", "Sauvegarder mes parties", "sauvgarde", "récupérer"), "de": ("Spielstände", "spielstande"),
                                  "ja": ("セーブデータ", "バックアップ"), "ko": ("백업",), "ru": ("сохранения",), "zh-Hans": ("存档",)}.items():
            for query, found in zip(queries, self.find(*queries, language=language), strict=True):
                with self.subTest(language=language, query=query):
                    self.assertEqual(sorted(found["ids"][:3]), saves)

    def test_a_television_by_its_maker(self):
        self.assertEqual([one["ids"][:1] for one in self.find("webos", "lg", "LG TV")], [["hearth"]] * 3)

    def test_a_console_by_its_short_name(self):
        self.assertEqual([one["ids"] for one in self.find("3ds", "3 DS", "Nintendo 3DS")], [["lantern-fish"]] * 3)
        self.assertEqual([one["ids"] for one in self.find("ds", "dsi")], [["pocket-lamp"]] * 2)
        self.assertEqual([one["ids"] for one in self.find("wiiu", "Wii U")], [["big-lamp"]] * 2)
        self.assertEqual([one["ids"][:1] for one in self.find("wii", "Nintendo Wii")], [["old-lamp"]] * 2)

    def test_a_vita_by_its_names(self):
        self.assertEqual([one["ids"][:1] for one in self.find("vita", "PS Vita", "PSVita", "PlayStation Vita", "PS TV")], [["lantern"]] * 5)

    def test_a_psp_and_a_ps3_by_their_names(self):
        self.assertEqual([one["ids"][:1] for one in self.find("psp", "PlayStation Portable")], [["bright-lamp"]] * 2)
        self.assertEqual([one["ids"][:1] for one in self.find("ps3", "PS 3", "PlayStation 3")], [["tall-lamp"]] * 3)

    def test_an_xbox_by_its_names(self):
        self.assertEqual([one["ids"][:1] for one in self.find("original Xbox", "OG Xbox")], [["first-lamp"]] * 2)
        self.assertEqual([one["ids"][:1] for one in self.find("xbox 360", "Xbox360", "x360")], [["second-lamp"]] * 3)
        self.assertEqual([one["ids"][:1] for one in self.find("Xbox One", "Xbox Series X", "Xbox Series")], [["later-lamp"]] * 3)

    def test_what_it_changes_is_a_need_too(self):
        self.assertEqual([one["ids"] for one in self.find("overclock", "surcadencer", language="fr")], [["sys-clk"]] * 2)

    def test_a_use_goes_before_a_name_that_holds_its_word(self):
        found, both = self.find("theme", "home themes")
        self.assertEqual(found["ids"], ["themer", "upthemall", "sphaira"])
        self.assertEqual(both["ids"][0], "themer")

    def test_the_most_used_first_unless_it_is_left_or_may_crash(self):
        # Ten times fewer: "Old Saver" is downloaded five times more than JKSV, but it may crash.
        self.assertEqual(self.find("saves")[0]["ids"], ["jksv", "jksv-ns2", "old-saver"])

    def test_the_best_rated_first_and_the_least_risk(self):
        by_name, ftp = self.find("saves", "ftp")
        self.assertEqual(by_name["ids"][-1], "old-saver")          # The same level, but it may crash.
        self.assertEqual(ftp["ids"], ["ftpd", "sphaira"])          # Its name first; then the one that also does it.
        self.assertEqual(ftp["why"], ["", "Also an FTP server"])

    def test_on_one_console_and_how_many_on_the_others(self):
        saves, ps5, other = self.find(("saves", "switch2"), "ps 5 launcher", ("websrv", "switch"))
        self.assertEqual((saves["ids"], saves["counts"]["switch"], saves["total"]), (["jksv-ns2"], 2, 3))
        self.assertEqual(ps5["ids"][0], "websrv")
        self.assertEqual((other["ids"], other["total"]), ([], 1))

    def test_words_nobody_has_leave_the_closest(self):
        some, none = self.find("ftp zzzzzz", "zzzzzz")
        self.assertEqual((some["ids"][0], some["close"]), ("ftpd", True))
        self.assertEqual(none["ids"], [])

    def test_a_slip_leads_to_the_words_of_the_index(self):
        slip, two, none, right = (one["near"] for one in self.find("spharai", "blutooth adaptor", "zzqx", "sphaira"))
        self.assertEqual((slip["words"][0], slip["apps"][0]["id"]), ("Sphaira", "sphaira"))
        self.assertEqual((two["words"][0].lower(), two["apps"][0]["id"]), ("bluetooth adapter", "mission-control"))
        self.assertEqual((none["words"], none["apps"], none["needs"]), ([], [], []))
        self.assertEqual(right["words"], [])

    def test_the_nearest_needs_come_with_it(self):
        self.assertEqual(self.find("spharai")[0]["near"]["needs"][0], "launchers")
        self.assertIn("saves", self.find("sauvegardr mes jeux", language="fr")[0]["near"]["needs"])

    def test_what_was_found_is_marked(self):
        self.assertEqual(self.find("ftp")[0]["lit"][0], ["ftpd", "FTP"])

    def test_every_use_has_its_words_in_every_language(self):
        """A purpose added to tools/sheets.py is a line in each file of site/purposes/."""
        import sheets
        read = lambda code: json.loads((ROOT / "site" / "purposes" / f"{code}.json").read_text(encoding="utf-8"))   # noqa: E731
        self.assertEqual(set(read("en-US")), set(sheets.PURPOSES))
        machines = {one for one in sheets.PURPOSES if one.startswith("emulator-")}         # Their names are the same everywhere.
        for path in (ROOT / "site" / "purposes").glob("*.json"):
            found = read(path.stem)
            self.assertLessEqual(set(sheets.PURPOSES) - machines, set(found), path.name)
            self.assertLessEqual(set(found), set(sheets.PURPOSES), path.name)
            self.assertTrue(all(search_index.split(words) for words in found.values()), path.name)

    def test_a_followed_homebrew_nobody_downloads_from_its_releases_is_not_last(self):
        import build_site
        import sheets
        kept = [{**sheet, "files": [{**one, "status": "up-to-date"} for one in sheet["files"]]} for sheet in sheets.load() if sheet["id"] in ("jksv", "checkpoint")]
        apps = [{**kept[0], "life": {"downloads": 50}}, {**kept[1], "popularity": {"points": 100}}]
        with tempfile.TemporaryDirectory() as folder:
            search_index.publish(Path(folder) / "search", {"apps": apps}, build_site.texts(), build_site.summaries(), build_site.NEEDS)
            (found,) = ask(Path(folder) / "search", "en", [("save", "")])
        self.assertEqual(found["ids"], [apps[1]["id"], apps[0]["id"]])

    def test_the_witness_searches_over_the_whole_catalogue(self):
        """What people look for most, over every sheet of apps/: the homebrews of tests/searches.json are in the first three.
        Their downloads there were read on 2026-12-25 and their points on 2026-12-30, so that nothing but a sheet or the way it is ranked changes the answer."""
        import build_site
        import sheets
        kept = json.loads((ROOT / "tests" / "searches.json").read_text(encoding="utf-8"))
        apps = [{**sheet, "files": [{**one, "status": "up-to-date"} for one in sheet["files"]], "life": {"downloads": kept["downloads"].get(sheet["id"], 0)}, "popularity": {"points": kept["points"].get(sheet["id"], 0)}} for sheet in sheets.load()]
        self.assertEqual(set(kept["searches"]), set(build_site.CODES))
        with tempfile.TemporaryDirectory() as folder:
            search_index.publish(Path(folder) / "search", {"apps": apps}, build_site.texts(), build_site.summaries(), build_site.NEEDS)
            for language, asked in kept["searches"].items():
                answers = ask(Path(folder) / "search", html_lang(language), [(query, "") for query in asked])
                for (query, wanted), found in zip(asked.items(), answers, strict=True):
                    with self.subTest(language=language, query=query):
                        self.assertLessEqual(set(wanted) & {sheet["id"] for sheet in apps}, set(found["ids"][:3]))


if __name__ == "__main__":
    unittest.main()
