import contextlib
import datetime
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import tests.builders  # noqa: F401  (it finds tools/)

import discover


def release(tag: str, *names: str, draft: bool = False) -> dict:
    return {"tagName": tag, "publishedAt": "2026-02-03T00:00:00Z", "isDraft": draft, "isPrerelease": False,
            "releaseAssets": {"nodes": [{"name": name, "size": 9, "downloadCount": 40} for name in names]}}


def repository(*releases: dict, number: int = 1, name: str = "a/lamp") -> dict:
    return {"databaseId": number, "nameWithOwner": name, "description": None, "stargazerCount": 3, "pushedAt": "2026-02-03T00:00:00Z",
            "isArchived": False, "isFork": False, "licenseInfo": None, "releases": {"totalCount": len(releases), "nodes": list(releases)}}


def answer(number: int, name: str) -> dict:
    return {"id": number, "full_name": name, "description": f"{name} by @someone | https://example.org", "stargazers_count": 3,
            "pushed_at": "2026-02-03T00:00:00Z", "archived": False, "fork": False}


class Files(unittest.TestCase):
    def test_the_newest_release_with_a_file_of_the_console(self):
        facts = repository(release("v4", "lamp.nro", draft=True), release("v3", "lamp.exe"), release("v2", "lamp.nro", "lamp.elf"), release("v1", "lamp.nro"))
        self.assertEqual([(one["version"], one["name"]) for one in discover.files(facts, {"switch"})], [("v2", "lamp.nro")])
        self.assertEqual([one["name"] for one in discover.files(facts, {"ps5"})], ["lamp.elf"])
        self.assertEqual(discover.files(repository(release("v1", "lamp.exe")), {"switch", "ps4"}), [])

    def test_an_archive_of_a_project_that_says_switch_2(self):
        facts = repository(release("v1", "quake-1.0.zip", "quake-windows.zip", "quake-macos.7z"), name="a/ounze-quake")
        self.assertEqual([one["name"] for one in discover.files(facts, {"switch2"})], ["quake-1.0.zip"])
        self.assertEqual(discover.files(facts, {"switch"}), [])
        self.assertEqual(discover.files(repository(release("v1", "quake-1.0.zip")), {"switch2"}), [])


class Discover(unittest.TestCase):
    FACTS = {"a/lamp": repository(release("v1", "lamp.nro")), "a/desk": repository(release("v1", "desk.exe"), number=3, name="a/desk"),
             "a/torch": repository(release("v1", "torch.nro", "torch-debug.nro"), number=2, name="a/torch")}

    def test_only_what_is_new_and_has_a_file(self):
        answers = [answer(1, "a/lamp"), answer(2, "a/torch"), answer(3, "a/desk"), answer(4, "a/gone"), answer(5, "a/known")]
        with mock.patch.object(discover, "search", return_value=answers), mock.patch.object(discover, "releases", return_value=self.FACTS) as asked:
            found = discover.discover({5}, None)
        self.assertEqual([one["repository"]["name"] for one in found], ["a/torch", "a/lamp"])
        self.assertNotIn("a/known", asked.call_args.args[0])

    def test_a_file_that_names_no_release_file_stops_nothing(self):
        plugin = {"repository": {"id": 1, "name": "a/plugin"}, "store": True, "files": [{"console": "deck"}]}
        broken = {"repository": {"id": 2, "name": "a/broken"}, "files": [{"console": "switch"}]}
        fork = repository(release("v1", "lamp.nro"), number=10, name="b/broken")

        def together(query, asked, size):
            if query == discover.FORKED:
                return [(one, {"nameWithOwner": one[0], "forks": {"nodes": [fork] if one == ("a/broken",) else []}}) for one in asked]
            if query == discover.QUERY:
                return [(one, fork) for one in asked]
            return []
        with mock.patch.object(discover, "together", side_effect=together), contextlib.redirect_stdout(io.StringIO()) as log:
            found, empty = discover.forks([plugin, broken], set(), None)
        self.assertEqual([(one["repository"]["name"], one["fork_of"]) for one in found], [("b/broken", "a/broken")])
        self.assertEqual(empty, set())
        self.assertIn("::warning title=discover::a/broken", log.getvalue())
        self.assertNotIn("a/plugin", log.getvalue())   # Built by Decky's store: its sheet lacks nothing.

    def test_a_fork_counts_when_its_release_has_commits_of_its_own(self):
        listed = [{"repository": {"id": 1, "name": "a/lamp"}, "files": [{"console": "switch", "file": "lamp-*.zip"}]}]
        names = ("same", "more", "unsure", "nofile", "known", "old")
        made = {name: repository(release("v1", "lamp.exe" if name == "nofile" else "lamp-2.zip"), number=at, name=f"{name}/lamp") for at, name in enumerate(names, 10)}
        made["more"]["pushedAt"], made["old"]["pushedAt"] = "2026-02-09T00:00:00Z", "2025-02-03T00:00:00Z"
        ahead = {"same:refs/tags/v1": {"aheadBy": 0}, "more:refs/tags/v1": {"aheadBy": 3}, "unsure:refs/tags/v1": None}

        def together(query, asked, size):
            if query == discover.FORKED:
                return [(("a/lamp",), {"nameWithOwner": "a/lamp", "forks": {"nodes": [*made.values(), None]}})]
            if query == discover.QUERY:
                return [(one, next(about for about in made.values() if about["nameWithOwner"] == one[0])) for one in asked]
            return [(one, {"defaultBranchRef": {"compare": ahead[one[1]]}}) for one in asked]
        with mock.patch.object(discover, "together", side_effect=together):
            found, empty = discover.forks(listed, {14}, datetime.date(2026, 1, 1))
        self.assertEqual([(one["repository"]["name"], one["fork_of"], one["ahead"]) for one in found], [("more/lamp", "a/lamp", 3), ("unsure/lamp", "a/lamp", None)])
        self.assertEqual(empty, {10})
        text = discover.page(found, "2026-02-10")
        self.assertIn("| `more/lamp` | `a/lamp` | 3 | 40 | 2026-02-09 |", text)
        self.assertIn("| `unsure/lamp` | `a/lamp` | ? |", text)

    def test_the_repositories_a_person_names(self):
        facts = {"b/old": repository(release("v2", "both.nro"), release("v1", "both.pkg"), number=7, name="b/New"),
                 "a/known": repository(release("v1", "known.nro"), number=5, name="a/known"), "a/desk": self.FACTS["a/desk"]}
        with mock.patch.object(discover, "releases", return_value=facts) as asked:
            found = discover.named(["b/Old", "b/old", "a/known", "a/desk", "not a name"], {5})
        self.assertEqual(asked.call_args.args[0], ["b/old", "a/known", "a/desk"])
        self.assertEqual([(one["repository"]["name"], one["consoles"], [file["name"] for file in one["files"]]) for one in found],
                         [("b/New", ["ps4", "switch", "switch2"], ["both.nro", "both.pkg"]), ("a/desk", [], ["desk.exe"])])

    def test_a_named_one_with_a_sheet_is_told_for_the_other_consoles(self):
        facts = {"a/known": repository(release("v1", "known.nro", "known.3dsx"), number=5, name="a/known"), "a/desk": self.FACTS["a/desk"] | {"databaseId": 6}}
        with mock.patch.object(discover, "releases", return_value=facts):
            found = discover.named(list(facts), {5, 6}, {5: {"switch", "switch2"}, 6: {"switch"}})
        self.assertEqual([(one["repository"]["name"], one["consoles"], [file["name"] for file in one["files"]]) for one in found], [("a/known", ["n3ds"], ["known.3dsx"])])

    def test_a_search_can_ask_for_what_moved(self):
        self.assertTrue(all(text.endswith(" pushed:>=2026-12-17") for _, text in discover.searches(datetime.date(2026, 12, 17))))

    def test_the_switch_2_is_asked_with_its_forks_and_in_the_readmes(self):
        asked = discover.searches(datetime.date(2026, 12, 17), ("switch2", "wii"))
        switch2 = [text for console, text in asked if console == "switch2"]
        self.assertTrue(all(" fork:true" in text for text in switch2))
        self.assertIn("kaihen in:readme fork:true pushed:>=2026-12-17", switch2)
        self.assertFalse(any("fork:true" in text for console, text in asked if console == "wii"))
        self.assertFalse(any("in:readme in:" in text for text in switch2))
        whole = discover.searches(datetime.date(2026, 12, 17), ("switch2", "wii"), ("switch2",))
        self.assertEqual({console for console, text in whole if "pushed:" not in text}, {"switch2"})

    def test_what_nobody_ruled_on_stays_in_the_list(self):
        def one(number, downloads, version):
            return {"repository": {"id": number, "name": f"a/{number}"}, "consoles": ["switch2"], "downloads": downloads,
                    "files": [{"name": "a.nro", "version": version}]}
        found = discover.kept([one(1, 5, "v2")], [one(1, 1, "v1"), one(2, 9, "v1"), one(3, 7, "v1")], {3})
        self.assertEqual([(project["repository"]["id"], [file["version"] for file in project["files"]]) for project in found], [(2, ["v1"]), (1, ["v2"])])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "found.json"
            self.assertEqual(discover.before(path), [])
            path.write_text(json.dumps({"schema": 1, "found": [one(1, 5, "v2")]}))
            self.assertEqual(len(discover.before(path)), 1)
            path.write_text(json.dumps({"schema": 2, "found": [one(1, 5, "v2")]}))
            self.assertEqual(discover.before(path), [])

    def test_the_switch_2_ones_past_the_first_are_listed_apart(self):
        found = [{"repository": {"id": number, "name": f"a/{number}"}, "consoles": ["switch2" if number % 2 else "wii"], "about": "x",
                  "downloads": 1000 - number, "stars": 0, "pushed": f"2026-12-{1 + number % 28:02}"} for number in range(600)]
        text = discover.page(found, "2026-12-30")
        self.assertIn("## Switch 2\n\n270 more", text)
        self.assertEqual(text.split("## Switch 2")[1].count("| `a/"), discover.YOUNG)
        self.assertLess(len(text), 65536)

    def test_a_week_looks_at_the_forks_of_every_homebrew(self):
        listed = [{"repository": {"id": number, "name": f"a/{number}"}} for number in range(100, 130)]
        days = [discover.turn(listed, datetime.date(2026, 12, 21) + datetime.timedelta(days=day)) for day in range(discover.WEEK)]
        self.assertEqual(sorted(sheet["repository"]["id"] for day in days for sheet in day), list(range(100, 130)))

    def test_a_search_for_some_consoles_only(self):
        self.assertEqual({console for console, _ in discover.searches(None, ("n3ds", "nds"))}, {"n3ds", "nds"})
        listed = [{"repository": {"id": at, "name": name}, "files": [{"console": console, "file": "*"}]} for at, (name, console) in enumerate((("a/lamp", "switch"), ("a/cup", "nds")))]
        with mock.patch.object(discover, "together", return_value=[]) as asked:
            discover.forks(listed, set(), None, ("n3ds", "nds"))
        self.assertEqual(asked.call_args_list[0].args[1], [("a/cup",)])

    def test_someone_else_s_words_stay_words(self):
        self.assertEqual(discover.cell("Hi @someone, [see](https://example.org/a) | `x`\n#5"), "Hi someone, see ( x 5")

    def test_what_a_person_left_out(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "left-out.json"
            path.write_text(json.dumps({"schema": 1, "left_out": [{"repository": 7, "why": "rules"}]}))
            self.assertEqual(discover.left_out(Path(folder)), {7})
            path.write_text(json.dumps({"schema": 2, "left_out": [{"repository": 7}]}))
            self.assertEqual(discover.left_out(Path(folder)), set())


if __name__ == "__main__":
    unittest.main()
