"""What stands beside the catalogue: its sheets, what the daily run reads of them, and the site's two pages."""
import json
import re
import tempfile
import unittest
from pathlib import Path

from tests import builders  # noqa: F401  (puts tools/ on the path)
from tests.test_site import LIBRARY, Building, app

import aside

COMMON = {"schema": 1, "name": "Lantern", "summary": "Lights a lamp from afar", "reviewed": "2026-12-20"}
MATE = {**COMMON, "id": "lantern", "repository": {"id": 8, "name": "someone/lantern"}, "serves": ["ps5"], "files": [{"runs_on": "windows", "file": "lantern-*.zip"}]}
DRAFT = {**COMMON, "id": "spark", "name": "Spark", "repository": {"id": 9, "name": "someone/spark"}, "consoles": ["switch"], "missing": ["The light"],
         "quote": "nothing works yet", "source": "https://github.com/someone/spark#readme"}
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
            (self.root / part).mkdir(exist_ok=True)
            (self.root / part / f"{sheet['id']}.json").write_text(json.dumps(sheet, indent=2) + "\n", encoding="utf-8")

    def collect(self, answers: dict, last=None, refused=()):
        return aside.collect(lambda names: {name: answers[name] for name in names if name in answers}, last or {}, set(refused), self.root)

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
        self.assertEqual(self.collect({}, before)[0]["companions"], before["companions"])
        self.assertEqual(self.collect({"someone/lantern": None}, before)[0]["companions"], [])
        self.assertEqual(self.collect({"someone/lantern": {**answer(MATE), "databaseId": 1}}, before)[0]["companions"], [])
        self.assertEqual(self.collect({"someone/lantern": answer(MATE)}, before, {8})[0]["companions"], [])


@unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
class Pages(Building):
    def setUp(self):
        mate, _ = aside.facts("companions", {**MATE, "goes_with": ["lamp"]}, answer(MATE, release()))
        draft, _ = aside.facts("lab", DRAFT, answer(DRAFT, release()))
        self.out = self.build(app(), companions=[mate], lab=[draft])

    def read(self, path: str) -> str:
        return (self.out / path).read_text(encoding="utf-8")

    def test_a_companion_says_where_it_runs_and_is_downloaded(self):
        page = self.read("companions/index.html")
        for one in ('id="lantern"', "Windows", "PS5", 'href="https://github.com/someone/x/releases/download/v1/lantern-1.zip"', 'app/lamp/"'):
            self.assertIn(one, page)

    def test_the_lab_downloads_nothing(self):
        page = self.read("lab/index.html")
        for one in ("The light", "nothing works yet", 'href="https://github.com/someone/spark#readme"'):
            self.assertIn(one, page)
        self.assertNotIn("/releases/download/", page)

    def test_a_device_shows_a_few_and_keeps_the_others_at_hand(self):
        def mate(at, **more):
            one = aside.facts("companions", {**MATE, "id": f"mate{at}", "name": f"Mate {at}", **more}, answer(MATE, release()))[0]
            return {**one, "repository": {**one["repository"], "stars": at}}
        page = lambda many: (self.build(app(), companions=[mate(at, category="saves") for at in range(many)]) / "companions" / "index.html").read_text(encoding="utf-8")   # noqa: E731
        shown, kept = page(6).split('<details class="aside-rest">')
        self.assertEqual((re.findall(r'id="mate(\d)"', shown), re.findall(r'id="mate(\d)"', kept)), (["5", "4"], ["3", "2", "1", "0"]))
        self.assertIn('data-for="ps5" data-need="saves"', shown)
        self.assertEqual(re.findall(r'name="(?:console|category)" value="(\w+)"', shown), ["ps5", "saves"])
        self.assertNotIn("aside-rest", page(3))         # No button for a single one.

    def test_without_a_need_there_is_no_choice_of_one(self):
        self.assertNotIn('name="category"', self.read("companions/index.html"))

    def test_a_homebrew_names_its_companion(self):
        import whole
        self.assertIn('companions/#lantern"', whole.page(self.out, "app/lamp/", "en-US"))

    def test_no_list_nor_source_holds_them(self):
        for path in (*self.out.rglob("api/1/*.json"), *self.out.rglob("rows.json"), *self.out.rglob("search/*.json")):
            self.assertNotRegex(path.read_text(encoding="utf-8"), "someone/(lantern|spark)", str(path))

    def test_an_index_without_them_has_empty_pages(self):
        out = self.build(app())
        self.assertNotIn('class="aside"', (out / "companions" / "index.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
