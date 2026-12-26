import copy
import datetime
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.builders import LIBNX, nro
from tests.test_collect import SHEET, asset, release, repository

import collect
import watch

NOW = datetime.datetime(2026, 12, 25, 12, tzinfo=datetime.UTC)
OTHER = {**SHEET, "id": "torch", "name": "Torch", "repository": {"id": 8, "name": "someone/torch"}}


def read(sheet: dict, facts: dict, data: bytes = b"") -> dict:
    """A homebrew as a daily run leaves it."""
    with mock.patch.object(collect, "download", return_value=data or nro()), mock.patch.object(collect, "attested", return_value=False), \
            mock.patch.object(collect, "by_workflow", return_value=False):
        return collect.app(sheet, facts, None)


class News(unittest.TestCase):
    first = release("v1", asset("lamp-1.nro", nro()))
    second = release("v2", asset("lamp-2.nro", nro()))

    def news(self, *releases, was=None, **more) -> bool:
        return watch.news(SHEET, repository(*releases), read(SHEET, repository(*(was or (self.first,)))), **more)

    def test_a_new_release_is_seen_once_its_file_is_there(self):
        self.assertFalse(self.news(self.first))
        self.assertTrue(self.news(self.second, self.first))
        self.assertFalse(self.news(release("v2"), self.first))
        self.assertFalse(self.news(release("v2", asset("notes.txt", b"")), self.first))
        self.assertFalse(self.news({**self.second, "isDraft": True}, self.first))

    def test_a_file_sent_again_is_seen(self):
        self.assertTrue(self.news(release("v1", {**asset("lamp-1.nro", nro()), "updatedAt": "2026-12-02T00:00:00Z"})))

    def test_a_release_taken_back_is_seen(self):
        self.assertTrue(self.news(self.first, was=(self.second, self.first)))
        self.assertTrue(self.news())

    def test_a_pre_release_is_no_news_beside_a_version(self):
        early = release("v3-rc", asset("lamp-3.nro", nro()), early=True)
        self.assertFalse(self.news(early, self.first))
        # The version may be further than the releases asked for.
        self.assertFalse(self.news(early, early, early))
        self.assertFalse(self.news(release("a"), release("b"), release("c")))
        self.assertTrue(self.news(early, was=(release("v2-rc", asset("lamp-2.nro", nro()), early=True),)))

    def test_what_could_not_be_read_waits_for_another_file(self):
        self.assertFalse(self.news(self.second, self.first, tried="2026-12-01T00:00:00Z"))
        self.assertTrue(self.news(self.second, self.first, tried="2026-11-30T00:00:00Z"))

    def test_another_repository_is_the_daily_run_s(self):
        before = read(SHEET, repository(self.first))
        self.assertFalse(watch.news(SHEET, None, before))
        self.assertFalse(watch.news(SHEET, repository(self.second, databaseId=9), before))
        self.assertFalse(watch.news(SHEET, repository(self.second, nameWithOwner="other/lamp"), before))


class Moved(unittest.TestCase):
    """Which repositories are asked for their files, from their releases alone."""

    def moved(self, *releases, version="v1", date="2026-12-01", since="2026-12-24T12:00:00Z") -> bool:
        nodes = [{"tagName": tag, "publishedAt": at, "updatedAt": later or at} for tag, at, later in releases]
        return watch.moved(SHEET, {"releases": {"nodes": nodes}}, {"files": [{"version": version, "date": date}]}, since)

    def test_a_release_that_came_or_changed_lately_is(self):
        old = ("v1", "2026-12-01T00:00:00Z", None)
        self.assertFalse(self.moved(old))
        self.assertTrue(self.moved(("v2", "2026-12-25T00:00:00Z", None), old))
        self.assertTrue(self.moved(("v1", "2026-12-01T00:00:00Z", "2026-12-25T00:00:00Z")))
        self.assertFalse(watch.moved(SHEET, None, {"files": []}, ""))

    def test_one_taken_back_is_and_one_further_is_not(self):
        three = [(tag, f"2026-11-0{day}T00:00:00Z", None) for tag, day in (("c", 3), ("b", 2), ("a", 1))]
        self.assertTrue(self.moved())
        self.assertTrue(self.moved(*three))
        self.assertTrue(self.moved(*three[:2], date="2026-10-01"))
        self.assertFalse(self.moved(*three, date="2026-10-01"))


class Late(unittest.TestCase):
    """The daily run GitHub skipped."""

    def late(self, old: int, began: str, day: int = 24) -> bool:
        read = {str(one): {"at": f"2026-12-{day if one < old else 25}T11:00:00Z"} for one in range(600)}
        with mock.patch.object(collect, "reading", return_value=read), mock.patch.object(collect, "previous", return_value=read), \
                mock.patch.object(watch, "runs", return_value=[{"created_at": f"2026-12-25T{began}:00Z", "conclusion": "success"}]):
            return watch.late(Path("last"), NOW)

    def test_it_is_started_for_many_and_an_hour_after_the_last(self):
        self.assertTrue(self.late(600, "10:00"))                    # Nothing read for a day: a sixth of them is owed.
        self.assertFalse(self.late(600, "11:00"))
        self.assertFalse(self.late(500, "10:00"))                   # The day's share is read.
        self.assertFalse(self.late(540, "10:00"))                   # Nearly: the few left wait.
        self.assertTrue(self.late(60, "10:00", 18))                 # Read too long ago, whatever the day read.


class Run(unittest.TestCase):
    """Two homebrews of the index, one of which has a new release."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.last, self.out = Path(folder.name, "last"), Path(folder.name, "out")
        first = release("v1", asset("lamp-1.nro", nro()))
        self.torch = repository(first, databaseId=8, nameWithOwner="someone/torch")
        self.facts = {"someone/lamp": repository({**release("v2", asset("lamp-2.nro", nro(LIBNX))), "updatedAt": "2026-12-25T00:00:00Z"}, first), "someone/torch": self.torch}
        apps = [read(SHEET, repository(first)), read(OTHER, self.torch)]
        for app, sheet in zip(apps, (SHEET, OTHER), strict=True):
            collect.enrich(sheet, app, None, {}, None, None, None)
        self.last.mkdir()
        for name in ("lamp", "torch"):
            (self.last / "pictures" / name).mkdir(parents=True)
            (self.last / "pictures" / name / "icon.webp").write_bytes(b"old")
        with mock.patch.object(collect.atlas, "add"):
            collect.complete(apps, [SHEET, OTHER], {}, "2026-12-24")
        collect.put(self.last, {"schema": 1, "date": "2026-12-24", "apps": apps, "companions": [{"id": "mate"}]}, 2, [], None, {}, NOW)
        for what in (mock.patch.object(watch, "kept", return_value=[SHEET, OTHER]), mock.patch("builtins.print"), mock.patch.object(collect.atlas, "add"),
                     mock.patch.object(collect, "attested", return_value=False), mock.patch.object(collect, "by_workflow", return_value=False),
                     mock.patch.object(collect.life, "read", return_value={}),
                     mock.patch.object(collect, "repositories", side_effect=lambda names, *_: {name: copy.deepcopy(self.facts[name]) for name in names})):
            what.start()
            self.addCleanup(what.stop)

    def run_read(self, *ids, data: bytes | None = None, now=NOW) -> bool:
        with mock.patch.object(collect, "download", return_value=data or nro(LIBNX)) as self.download:
            return watch.read(list(ids), self.out, self.last, None, now)

    def wrote(self, name: str) -> dict:
        return json.loads((self.out / name).read_text(encoding="utf-8"))

    def test_only_what_changed_is_looked_for_and_read(self):
        self.assertEqual(watch.look(self.last, NOW), ["lamp"])
        self.assertTrue(self.run_read("lamp"))
        self.assertEqual(self.download.call_count, 1)
        index = self.wrote("index.json")
        self.assertEqual([(app["id"], app["files"][0]["version"], app["files"][0]["status"]) for app in index["apps"]],
                         [("lamp", "v2", "may-crash"), ("torch", "v1", "up-to-date")])
        self.assertEqual((index["date"], index["companions"]), ("2026-12-24", [{"id": "mate"}]))
        # It was read in full: the daily runs leave it for a while, and its sheet says the day.
        self.assertEqual((self.wrote("report.json")["read"], index["apps"][0]["read"], "read" in index["apps"][1]),
                         ({"lamp": {"at": "2026-12-25T12:00:00Z", "sheet": collect.digest(SHEET)}}, "2026-12-25", False))
        self.assertTrue((self.out / "pictures/torch/icon.webp").is_file())
        # What the new file risks is in the journal, as after a daily run.
        self.assertIn(("lamp", "risk"), [(one["id"], one["kind"]) for one in self.wrote("history.json")["changes"]])
        # Read again, there is nothing left to see.
        self.assertEqual(watch.look(self.out, NOW), [])

    def test_the_files_are_asked_for_only_where_a_release_moved(self):
        self.assertEqual(watch.look(self.last, NOW), ["lamp"])
        self.assertEqual([call.args[0] for call in collect.repositories.call_args_list], [["someone/lamp", "someone/torch"], ["someone/lamp"]])

    def test_nothing_new_writes_nothing(self):
        self.assertFalse(self.run_read("torch"))
        self.assertFalse(self.out.exists())

    def test_a_file_that_cannot_be_read_is_said_once_and_not_at_once(self):
        soon = datetime.datetime(2026, 12, 1, 0, 30, tzinfo=datetime.UTC)
        self.assertFalse(self.run_read("lamp", data=b"half", now=soon))
        self.assertTrue(self.run_read("lamp", data=b"half"))
        self.assertEqual(self.wrote("index.json")["apps"][0]["files"][0]["version"], "v1")
        self.assertEqual([(one["id"], one["tried"]) for one in self.wrote("report.json")["problems"]], [("lamp", "2026-12-01T00:00:00Z")])
        self.assertIn("**lamp**", (self.out / "new.md").read_text())
        self.assertEqual(watch.look(self.out, NOW), [])

    def test_one_no_run_came_to_for_too_long_is_said_once(self):
        report = self.last / "report.json"
        old = {"lamp": {"at": "2026-12-25T00:00:00Z", "sheet": ""}, "torch": {"at": "2026-12-18T11:00:00Z", "sheet": ""},
               "companions/mate": {"at": "2026-12-25T00:00:00Z", "sheet": ""}}
        report.write_text(json.dumps({**json.loads(report.read_text()), "read": old, "overdue": 0}))
        self.assertTrue(self.run_read("lamp"))
        self.assertEqual(self.wrote("report.json")["overdue"], 1)
        self.assertIn("**1 not read in full for more than 7 days**, `torch` first", (self.out / "new.md").read_text())
        self.last = self.out
        self.out = self.last.parent / "next"
        self.facts["someone/lamp"]["releases"]["nodes"].insert(0, {**release("v3", asset("lamp-3.nro", nro(LIBNX))), "updatedAt": "2026-12-25T10:00:00Z"})
        self.assertTrue(self.run_read("lamp"))
        self.assertEqual((self.wrote("report.json")["overdue"], (self.out / "new.md").read_text()), (1, ""))

    def test_github_silent_is_a_failure_and_a_spent_allowance_is_not(self):
        with mock.patch.object(collect, "repositories", side_effect=OSError):
            self.assertRaises(OSError, watch.look, self.last, NOW)
        with mock.patch.dict("github.left", {"graphql": 10}), mock.patch.object(collect, "repositories", side_effect=AssertionError):
            self.assertEqual(watch.look(self.last, NOW), [])


class Site(unittest.TestCase):
    def due(self, data: str, *runs) -> bool:
        listed = {"workflow_runs": [{"created_at": f"2026-12-25T{at}:00Z", "conclusion": conclusion} for at, conclusion in runs]}
        commit = {"commit": {"committer": {"date": f"2026-12-25T{data}:00Z"}}}
        with mock.patch.object(watch, "ask", side_effect=lambda url: listed if "/runs" in url else commit):
            return watch.due(NOW)

    def test_releases_close_to_each_other_are_published_together(self):
        self.assertTrue(self.due("11:50", ("11:20", "success")))
        self.assertFalse(self.due("11:50", ("11:45", "success")))
        self.assertFalse(self.due("11:10", ("11:20", "success")))

    def test_a_run_that_did_nothing_does_not_count_and_one_that_failed_does(self):
        self.assertTrue(self.due("11:10", ("11:20", "cancelled"), ("11:00", "success")))
        self.assertFalse(self.due("11:10", ("11:20", "failure"), ("11:00", "success")))


if __name__ == "__main__":
    unittest.main()
