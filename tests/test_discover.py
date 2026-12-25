import datetime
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


def repository(*releases: dict) -> dict:
    return {"licenseInfo": None, "releases": {"totalCount": len(releases), "nodes": list(releases)}}


def answer(number: int, name: str) -> dict:
    return {"id": number, "full_name": name, "description": f"{name} by @someone | https://example.org", "stargazers_count": 3,
            "pushed_at": "2026-02-03T00:00:00Z", "archived": False, "fork": False}


class Files(unittest.TestCase):
    def test_the_newest_release_with_a_file_of_the_console(self):
        facts = repository(release("v4", "lamp.nro", draft=True), release("v3", "lamp.exe"), release("v2", "lamp.nro", "lamp.elf"), release("v1", "lamp.nro"))
        self.assertEqual([(one["version"], one["name"]) for one in discover.files(facts, {"switch"})], [("v2", "lamp.nro")])
        self.assertEqual([one["name"] for one in discover.files(facts, {"ps5"})], ["lamp.elf"])
        self.assertEqual(discover.files(repository(release("v1", "lamp.exe")), {"switch", "ps4"}), [])


class Discover(unittest.TestCase):
    FACTS = {"a/lamp": repository(release("v1", "lamp.nro")), "a/torch": repository(release("v1", "torch.nro", "torch-debug.nro")), "a/desk": repository(release("v1", "desk.exe"))}

    def test_only_what_is_new_and_has_a_file(self):
        answers = [answer(1, "a/lamp"), answer(2, "a/torch"), answer(3, "a/desk"), answer(4, "a/gone"), answer(5, "a/known")]
        with mock.patch.object(discover, "search", return_value=answers), mock.patch.object(discover, "releases", return_value=self.FACTS) as asked:
            found = discover.discover({5}, None)
        self.assertEqual([one["repository"]["name"] for one in found], ["a/torch", "a/lamp"])
        self.assertNotIn("a/known", asked.call_args.args[0])

    def test_a_search_can_ask_for_what_moved(self):
        self.assertTrue(all(text.endswith(" pushed:>=2026-12-17") for _, text in discover.searches(datetime.date(2026, 12, 17))))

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
