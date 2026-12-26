"""What stands beside the catalogue: its sheets, what the daily run reads of them, and the site's two pages."""
import gzip
import json
import re
import tempfile
import unittest
from pathlib import Path

from tests import builders  # noqa: F401  (puts tools/ on the path)
from tests.test_site import LIBRARY, Building, app, file

import aside
import aside_page
import expected

COMMON = {"schema": 1, "name": "Lantern", "summary": "Lights a lamp from afar", "reviewed": "2026-12-20"}
MATE = {**COMMON, "id": "lantern", "repository": {"id": 8, "name": "someone/lantern"}, "serves": ["ps5"], "files": [{"runs_on": "windows", "file": "lantern-*.zip"}]}
DRAFT = {**COMMON, "id": "spark", "name": "Spark", "repository": {"id": 9, "name": "someone/spark"}, "consoles": ["switch"], "missing": ["The light"],
         "quote": "nothing works yet", "source": "https://github.com/someone/spark#readme"}
PLUGIN = {**COMMON, "id": "lamp-deck", "name": "Lamp Deck", "repository": {"id": 10, "name": "someone/lamp-deck"}, "serves": ["deck"], "category": "system",
          "files": [{"runs_on": "deck", "file": "lamp-*.zip"}], "root": True, "store": True}
SHEETS = {"companions": MATE, "lab": DRAFT}


def release(tag="v1", date="2026-12-01", early=False, name="lantern-1.zip") -> dict:
    return {"tagName": tag, "publishedAt": f"{date}T10:00:00Z", "isDraft": False, "isPrerelease": early, "url": f"https://github.com/someone/x/releases/tag/{tag}",
            "releaseAssets": {"nodes": [{"name": name, "downloadUrl": f"https://github.com/someone/x/releases/download/{tag}/{name}", "size": 5, "digest": "sha256:" + "ab" * 32}]}}


def answer(sheet: dict, *releases) -> dict:
    return {"databaseId": sheet["repository"]["id"], "nameWithOwner": sheet["repository"]["name"], "url": f"https://github.com/{sheet['repository']['name']}",
            "licenseInfo": {"spdxId": "MIT"}, "stargazerCount": 3, "pushedAt": "2026-12-02T00:00:00Z", "isArchived": False, "releases": {"nodes": list(releases)}}


class Sheets(unittest.TestCase):
    def test_its_need_is_one_of_the_catalogues(self):
        for part, sheet in SHEETS.items():
            self.assertEqual(aside.problems(part, sheet["id"], {**sheet, "category": "saves"}), [], part)

    def test_good_ones(self):
        for part, sheet in SHEETS.items():
            self.assertEqual(aside.problems(part, sheet["id"], sheet), [], part)

    def test_a_plugin_of_the_steam_deck(self):
        self.assertEqual(aside.problems("companions", "lamp-deck", PLUGIN), [])
        for change in ({"category": "toys"}, {"root": False}, {"store": "yes"}, {"serves": ["deck", "ps5"]}, {"serves": ["ps5"]}, {"serves": 3}):
            self.assertTrue(aside.problems("companions", "lamp-deck", {**PLUGIN, **change}), change)
        self.assertTrue(aside.problems("companions", "lamp-deck", {key: value for key, value in PLUGIN.items() if key != "category"}))
        self.assertTrue(aside.problems("lab", "spark", {**DRAFT, "consoles": ["deck"]}))       # It is no console of the catalogue.

    def test_what_is_refused(self):
        changes = {"companions": ({"schema": 2}, {"id": "Lantern"}, {"summary": "Lights."}, {"serves": []}, {"serves": ["n64"]}, {"files": []}, {"files": [{"runs_on": "ps5"}]},
                                  {"files": [{"runs_on": "web", "url": "x"}]}, {"docs": "https://example.org/"}, {"missing": ["x"]}, {"goes_with": "lamp"}, {"needs": "a@example.org"}, {"category": "lamps"}),
                   "lab": ({"missing": []}, {"missing": ["It ends."]}, {"quote": "x" * 201}, {"source": "https://example.org/"}, {"files": []}, {"consoles": ["pc"]}, {"reviewed": "today"})}
        for part, those in changes.items():
            for change in those:
                self.assertTrue(aside.problems(part, SHEETS[part]["id"], {**SHEETS[part], **change}), change)
            for field in aside.REQUIRED[part]:
                self.assertTrue(aside.problems(part, SHEETS[part]["id"], {key: value for key, value in SHEETS[part].items() if key != field}), field)


class Folder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def put(self, **sheets):
        for part, sheet in sheets.items():
            folder = self.root / part / ("deck" if "category" in sheet else "")
            folder.mkdir(parents=True, exist_ok=True)
            (folder / f"{sheet['id']}.json").write_text(json.dumps(sheet, indent=2) + "\n", encoding="utf-8")

    def collect(self, answers: dict, last=None, refused=()):
        return aside.collect(lambda names: {name: answers[name] for name in names if name in answers}, last or {}, set(refused), self.root)[:2]

    def test_a_plugin_has_its_own_folder(self):
        self.put(companions=PLUGIN)
        self.assertEqual(aside.check({}, set(), self.root), [])
        self.assertEqual([sheet["id"] for sheet in aside.load("companions", self.root)], ["lamp-deck"])
        (self.root / "companions" / "deck" / "lamp-deck.json").rename(self.root / "companions" / "lamp-deck.json")
        self.assertEqual(aside.check({}, set(), self.root), ["companions/lamp-deck.json: goes in companions/deck/"])

    def test_an_id_is_used_once_in_both_folders(self):
        self.put(companions=PLUGIN)
        self.put(companions={**MATE, "id": "lamp-deck"})
        self.assertEqual(len(aside.check({}, set(), self.root)), 1)

    def test_only_what_is_due_is_asked_for(self):
        self.put(companions=MATE, lab=DRAFT)
        asked, before = [], {"companions": [{"id": "lantern", "name": "Before"}]}

        def ask(names):
            asked.extend(names)
            return {"someone/spark": answer(DRAFT)}
        index, wrong, looked, read = aside.collect(ask, before, set(), self.root, due=lambda wanted, had: [sheet for sheet in wanted if sheet["id"] not in had])
        self.assertEqual((asked, wrong, [sheet["id"] for sheet in looked], [sheet["id"] for sheet in read]), (["someone/spark"], [], ["lab/spark"], ["lab/spark"]))
        self.assertEqual((index["companions"], len(index["lab"])), (before["companions"], 1))

    def test_a_repository_has_one_sheet(self):
        self.put(**SHEETS)
        self.assertEqual(aside.check({}, set(), self.root), [])
        self.assertEqual(len(aside.check({8: "apps/x.json"}, set(), self.root)), 1)

    def test_it_goes_with_a_homebrew_that_has_a_sheet(self):
        self.put(companions={**MATE, "goes_with": ["lamp"]})
        self.assertEqual(aside.check({}, {"lamp"}, self.root), [])
        self.assertEqual(len(aside.check({}, set(), self.root)), 1)

    def test_a_sheet_of_a_newer_schema_is_absent(self):
        self.put(companions={**MATE, "schema": 2})
        self.assertEqual(aside.load("companions", self.root), [])

    def test_the_published_file(self):
        self.put(companions=MATE)
        index, wrong = self.collect({"someone/lantern": answer(MATE, release("v2", early=True), release("v1"))})
        self.assertEqual(wrong, [])
        self.assertEqual({key: index["companions"][0]["files"][0][key] for key in ("runs_on", "version", "date", "sha256")},
                         {"runs_on": "windows", "version": "v1", "date": "2026-12-01", "sha256": "ab" * 32})

    def test_without_its_file_it_is_shown_and_reported(self):
        self.put(companions=MATE)
        index, wrong = self.collect({"someone/lantern": answer(MATE, release(name="other.zip"))})
        self.assertEqual(index["companions"][0]["files"], [{"runs_on": "windows"}])
        self.assertEqual([one["shown"] for one in wrong], [True])

    def test_a_real_version_calls_a_reader(self):
        self.put(lab=DRAFT)
        for found, calls in ((release(date="2026-12-01"), 0), (release(date="2026-12-21", early=True), 0), (release(date="2026-12-21"), 1)):
            index, wrong = self.collect({"someone/spark": answer(DRAFT, found)})
            self.assertEqual((len(index["lab"]), len(wrong)), (1, calls), found)

    def test_what_is_not_answered_is_kept_and_what_is_gone_is_not(self):
        self.put(companions=MATE)
        before = {"companions": [{"id": "lantern", "name": "Before"}]}
        self.assertEqual(self.collect({}, before)[:2], ({"companions": before["companions"], "lab": []}, []))        # It waits for the next run.
        self.assertEqual(self.collect({"someone/lantern": None}, before)[0]["companions"], [])
        # Asked a second time, it is there: the answer could not be trusted.
        index, wrong, *_ = aside.collect(lambda names: {"someone/lantern": None}, before, set(), self.root, gone=lambda sheet: False)
        self.assertEqual((index["companions"], wrong), (before["companions"], []))
        self.assertEqual(self.collect({"someone/lantern": {**answer(MATE), "databaseId": 1}}, before)[0]["companions"], [])
        self.assertEqual(self.collect({"someone/lantern": answer(MATE)}, before, {8})[0]["companions"], [])


@unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
class Pages(Building):
    def setUp(self):
        mate, _ = aside.facts("companions", {**MATE, "goes_with": ["lamp"]}, answer(MATE, release()))
        plugin, _ = aside.facts("companions", PLUGIN, answer(PLUGIN, release(name="lamp-1.zip")))
        draft, _ = aside.facts("lab", DRAFT, answer(DRAFT, release()))
        self.out = self.build(app(), companions=[mate, plugin], lab=[draft])

    def read(self, path: str) -> str:
        return (self.out / path).read_text(encoding="utf-8")

    def test_a_companion_says_where_it_runs_and_is_downloaded(self):
        page = self.read("companions/index.html")
        for one in ('id="lantern"', "Windows", "PS5", 'href="https://github.com/someone/x/releases/download/v1/lantern-1.zip"', 'app/lamp/"'):
            self.assertIn(one, page)

    def test_the_plugins_of_the_steam_deck_have_their_pages(self):
        self.assertIn('companions/deck/"', self.read("companions/index.html"))
        self.assertNotIn("Lamp Deck", self.read("companions/index.html"))
        self.assertIn('companions/deck/system/#lamp-deck"', self.read("companions/deck/index.html"))
        page = self.read("fr/companions/deck/system/index.html")
        for one in ('id="lamp-deck"', "Depuis le magasin de Decky", "Administrateur (root)", "releases/download/v1/lamp-1.zip"):
            self.assertIn(one, page)
        self.assertIn("companions/deck/system/", "".join(gzip.decompress(path.read_bytes()).decode() for path in self.out.glob("sitemap-*.xml.gz")))

    def test_the_first_devices_are_shown_and_the_others_lead_to_theirs(self):
        kinds = {"n3ds": "cia", "wiiu": "wuhb", "wii": "dol", "psp": "pbp", "vita": "vpk", "ps5": "elf"}
        keys = ("switch", *kinds)
        self.assertGreater(len(keys), aside_page.FEW)
        apps = [app("lamp-switch"), *(app(f"lamp-{key}", file(key, None, kind=kind, programs=[], opened=True)) for key, kind in kinds.items())]
        mates = [aside.facts("companions", {**MATE, "id": f"mate-{key}", "name": f"Mate {key}", "serves": [key]}, answer(MATE, release()))[0] for key in keys]
        page = (self.build(*apps, companions=mates) / "companions" / "index.html").read_text(encoding="utf-8")
        shown, more = [key for key in keys if f'id="mate-{key}"' in page], page.split('class="aside-devices"')[1].split("</ul>")[0]
        self.assertEqual(len(shown), aside_page.FEW)
        for key in set(keys) - set(shown):
            self.assertIn(f'companions/{key}/"', more)

    def test_no_ban_where_no_online_service_is_left(self):
        both = [{**MATE, "id": f"mate-{key}", "serves": [key], "warns": ["copies"]} for key in ("ps2", "ps5")]
        mates = [aside.facts("companions", one, answer(one, release()))[0] for one in both]
        page = (self.build(app(), companions=mates) / "companions" / "index.html").read_text(encoding="utf-8")
        old, new = (page.split(f'id="mate-{key}"')[1].split("</li>")[0] for key in ("ps2", "ps5"))
        self.assertIn("banned", new)
        self.assertNotIn("banned", old)

    def test_the_lab_downloads_nothing(self):
        page = self.read("lab/index.html")
        for one in ("The light", "nothing works yet", 'href="https://github.com/someone/spark#readme"'):
            self.assertIn(one, page)
        self.assertNotIn("/releases/download/", page)

    def test_a_device_shows_a_few_and_keeps_the_others_at_hand(self):
        def mate(at, **more):
            one = aside.facts("companions", {**MATE, "id": f"mate{at}", "name": f"Mate {at}", **more}, answer(MATE, release()))[0]
            return {**one, "repository": {**one["repository"], "stars": at}}
        def page(many):
            self.out = self.build(app(), companions=[mate(at, category="saves") for at in range(many)])
            return self.read("companions/index.html")
        shown = page(6)
        self.assertEqual(re.findall(r'id="mate(\d)"', shown), ["5", "4"])
        self.assertIn('href="../companions/ps5/">', shown)
        self.assertIn('data-counts="{&quot;&quot;:{&quot;&quot;:6,&quot;saves&quot;:6},&quot;ps5&quot;:{&quot;&quot;:6,&quot;saves&quot;:6}}" data-apart', shown)
        self.assertEqual(re.findall(r'id="mate(\d)"', self.read("fr/companions/ps5/index.html")), ["5", "4", "3", "2", "1", "0"])
        self.assertIn("companions/ps5/", "".join(gzip.decompress(path.read_bytes()).decode() for path in self.out.glob("sitemap-*.xml.gz")))
        self.assertIn('data-for="ps5" data-need="saves"', shown)
        self.assertEqual(re.findall(r'name="(?:console|category)" value="(\w+)"', shown), ["ps5", "saves"])
        self.assertNotIn("companions/ps5/", page(3))         # No button for a single one.

    def test_without_a_need_there_is_no_choice_of_one(self):
        self.assertNotIn('name="category"', self.read("companions/index.html"))

    def test_a_homebrew_names_its_companion(self):
        import whole
        self.assertIn('companions/ps5/#lantern"', whole.page(self.out, "app/lamp/", "en-US"))

    def test_a_pull_request_is_built_with_those_it_adds(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for part, sheet in (("companions", MATE), ("lab", DRAFT)):
                (root / part).mkdir()
                (root / part / f"{sheet['id']}.json").write_text(json.dumps(sheet), encoding="utf-8")
            index = {"companions": [{"id": "mate"}]}
            self.assertEqual(expected.add(index, root), {"companions": 1, "lab": 1})
            self.assertEqual(expected.add(index, root), {"companions": 0, "lab": 0})
        self.assertEqual([one["id"] for one in index["companions"]], ["mate", MATE["id"]])
        self.assertTrue(index["companions"][1]["files"][0]["url"].startswith("https://github.com/"))

    def test_no_list_nor_source_holds_them(self):
        for path in (*self.out.rglob("api/1/*.json"), *self.out.rglob("rows.json"), *self.out.rglob("search/*.json")):
            self.assertNotRegex(path.read_text(encoding="utf-8"), "someone/(lantern|spark|lamp-deck)", str(path))

    def test_an_index_without_them_has_empty_pages(self):
        out = self.build(app())
        page = (out / "companions" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn('class="aside"', page)
        self.assertNotIn("companions/deck/", page)
        self.assertFalse((out / "companions" / "deck").exists())


if __name__ == "__main__":
    unittest.main()
