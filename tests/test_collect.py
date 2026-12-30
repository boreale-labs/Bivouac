import copy
import hashlib
import json
import shutil
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from tests.builders import LIBNX, SWITCH2, archive, nro, nsp

import collect
import github
import life
import table

NOW = collect.datetime.datetime(2026, 12, 25, 12, tzinfo=collect.datetime.UTC)
SHEET = {"schema": 1, "id": "lamp", "name": "Lamp", "summary": "Lights a | lamp", "category": "system",
         "repository": {"id": 7, "name": "someone/lamp"}, "files": [{"console": "switch", "file": "lamp-*.nro"}],
         "reviewed": "2026-12-25"}


def asset(name: str, data: bytes, digest: str | None = "") -> dict:
    return {"name": name, "size": len(data), "downloadCount": 0, "downloadUrl": f"https://example.org/{name}", "updatedAt": "2026-12-01T00:00:00Z",
            "digest": "sha256:" + hashlib.sha256(data).hexdigest() if digest == "" else digest}


def release(tag: str, *assets: dict, early: bool = False, draft: bool = False) -> dict:
    return {"tagName": tag, "url": f"https://example.org/{tag}", "publishedAt": "2026-12-01T00:00:00Z", "updatedAt": "2026-12-01T00:00:00Z",
            "isPrerelease": early, "isDraft": draft, "description": "## New\n- A **lamp**", "releaseAssets": {"nodes": list(assets)}}


def repository(*releases: dict, **changes) -> dict:
    return {"databaseId": 7, "nameWithOwner": "someone/lamp", "url": "https://example.org/lamp", "isArchived": False,
            "pushedAt": "2026-12-01T00:00:00Z", "stargazerCount": 3, "licenseInfo": {"spdxId": "MIT"},
            "releases": {"nodes": list(releases)}, **changes}


def setUpModule():
    patch = mock.patch.object(collect.life, "read", return_value={})
    patch.start()
    unittest.addModuleCleanup(patch.stop)


class App(unittest.TestCase):
    def look(self, data: bytes, sheet=SHEET, before=None, name="lamp-1.nro", **changes) -> dict:
        facts = repository(release("v1", asset(name, data)), **changes)
        with mock.patch.object(collect, "download", return_value=data) as self.download, \
                mock.patch.object(collect, "attested", return_value=False):
            return collect.app(sheet, facts, before)

    def test_statuses(self):
        self.assertEqual(self.look(nro())["files"][0]["status"], "up-to-date")
        self.assertEqual(self.look(nro(LIBNX))["files"][0]["status"], "may-crash")
        self.assertEqual(self.look(nro(()))["files"][0]["status"], "not-verifiable")

    def test_a_file_too_large_is_not_downloaded(self):
        data, large = nro(), collect.LARGEST + 1
        for digest in (asset("lamp-1.nro", data)["digest"], None):
            facts = repository(release("v1", {**asset("lamp-1.nro", data), "size": large, "digest": digest}))
            with mock.patch.object(collect, "download") as download, mock.patch.object(collect, "attested", return_value=False):
                if digest:
                    file = collect.app(SHEET, facts, None)["files"][0]
                    self.assertEqual((file["opened"], file["status"], file["programs"], file["sha256"]),
                                     (False, "not-verifiable", [], hashlib.sha256(data).hexdigest()))
                else:
                    with self.assertRaisesRegex(collect.Problem, "too large"):
                        collect.app(SHEET, facts, None)
            download.assert_not_called()

    def test_one_old_program_is_enough(self):
        sheet = {**SHEET, "files": [{"console": "switch", "file": "lamp-*.zip"}]}
        for other, status in ((nsp(LIBNX), "may-crash"), (nsp(()), "not-verifiable"), (nsp(), "up-to-date")):
            data = archive({"lamp.nro": nro(), "exefs.nsp": other})
            self.assertEqual(self.look(data, sheet, name="lamp-1.zip")["files"][0]["status"], status)

    def test_its_programs_are_told_apart(self):
        data = nro()
        (found,) = self.look(data)["files"][0]["programs"]
        self.assertEqual((found["size"], found["sha256"], found["said"]), (len(data), hashlib.sha256(data).hexdigest(), None))

    def test_an_unread_archive_is_not_verifiable(self):
        sheet = {**SHEET, "files": [{"console": "switch", "file": "lamp-*.zip"}]}
        self.assertEqual(self.look(b"nothing", sheet, name="lamp-1.zip")["files"][0]["status"], "not-verifiable")

    def test_the_file_is_the_published_one(self):
        facts = repository(release("v1", asset("lamp-1.nro", b"other")))
        with mock.patch.object(collect, "download", return_value=nro()), self.assertRaisesRegex(collect.Problem, "SHA-256"):
            collect.app(SHEET, facts, None)

    def test_the_console_is_the_one_said(self):
        with self.assertRaisesRegex(collect.Problem, "console"):
            self.look(nro(SWITCH2))
        sheet = {**SHEET, "files": [{"console": "switch2", "file": "lamp-*.nro"}]}
        self.assertEqual(self.look(nro(SWITCH2), sheet)["files"][0]["status"], "up-to-date")

    def test_an_attestation_github_did_not_say_is_asked_again(self):
        data = nro()
        before = {"files": [{**self.look(data)["files"][0], "attested": None}]}
        facts = repository(release("v1", asset("lamp-1.nro", data)))
        with mock.patch.object(collect, "attested", return_value=True), mock.patch.object(collect, "download") as download:
            self.assertTrue(collect.app(SHEET, facts, before)["files"][0]["attested"])
        download.assert_not_called()

    def test_an_attestation_said_before_it_was_checked_is_checked(self):
        data = nro()
        before = {"files": [{**self.look(data)["files"][0], "attested": True}]}
        facts = repository(release("v1", asset("lamp-1.nro", data)))
        built = {"commit": "a" * 40, "run": "https://github.com/someone/lamp/actions/runs/1/attempts/1"}
        with mock.patch.object(collect, "attested", return_value=built):
            file = collect.app(SHEET, facts, before)["files"][0]
        self.assertEqual((file["attested"], file["provenance"]), (True, built))
        with mock.patch.object(collect, "attested", return_value=False):
            file = collect.app(SHEET, facts, {"files": [file | {"provenance": None} | {"attested": None}]})["files"][0]
        self.assertFalse(file["attested"])
        self.assertNotIn("provenance", file)

    def test_a_build_never_checked_is_read_at_once(self):
        last = {"old": {"files": [{"attested": True}]}, "checked": {"files": [{"attested": True, "provenance": {}}]}, "none": {"files": [{"attested": False}]}}
        self.assertEqual(collect.unproven(last), {"old"})

    def test_a_build_is_said_only_once_it_is_verified(self):
        data, commit, run = b"file", "a" * 40, "https://github.com/someone/lamp/actions/runs/1/attempts/1"
        digest = hashlib.sha256(data).hexdigest()
        said = [{"verificationResult": {"signature": {"certificate": {
            "sourceRepositoryDigest": commit, "runInvocationURI": run, "githubWorkflowRepository": "someone/lamp"}}}}]
        done = lambda code, out=said: mock.Mock(returncode=code, stdout=json.dumps(out).encode())   # noqa: E731
        with mock.patch.dict(github.left, {}, clear=True), mock.patch.object(collect, "ask", return_value={"attestations": [{"bundle": {}}]}):
            with mock.patch.dict(github.left, {}, clear=True), mock.patch("subprocess.run", return_value=done(0)) as gh:
                self.assertIsNone(collect.attested("someone/lamp", digest, "u", data))    # An empty bundle is none.
                gh.assert_not_called()
        with mock.patch.dict(github.left, {}, clear=True), mock.patch.object(collect, "ask", return_value={"attestations": [{"bundle": {"a": 1}}]}):
            with mock.patch("subprocess.run", return_value=done(0)) as gh:
                self.assertEqual(collect.attested("someone/lamp", digest, "u", data), {"commit": commit, "run": run})
                self.assertIn("--deny-self-hosted-runners", gh.call_args.args[0])
                self.assertEqual(gh.call_args.args[0][gh.call_args.args[0].index("--repo") + 1], "someone/lamp")
                self.assertIsNone(collect.attested("someone/lamp", "0" * 64, "u", data))     # Not the file asked about.
            for failed in (mock.Mock(return_value=done(1)), mock.Mock(side_effect=FileNotFoundError), mock.Mock(return_value=done(0, []))):
                with mock.patch("subprocess.run", failed):
                    self.assertIsNone(collect.attested("someone/lamp", digest, "u", data))

    def test_a_file_already_read_is_not_downloaded_again(self):
        first = self.look(nro())
        again = self.look(nro(), before=first, stargazerCount=9)
        self.download.assert_not_called()
        self.assertEqual(again["files"], first["files"])
        self.assertEqual(again["repository"]["stars"], 9)

    def test_the_model_follows_its_sheet(self):
        model = {"name": "series", "how": "only", "source": "Series consoles only."}
        first = self.look(nro(), sheet={**SHEET, "files": [{**SHEET["files"][0], "model": model}]})
        self.assertEqual(first["files"][0]["model"], model)
        self.assertNotIn("model", self.look(nro(), before=first)["files"][0])      # Taken out of the sheet, it leaves the index.

    def test_what_the_author_wrote_of_the_release(self):
        file = self.look(nro())["files"][0]
        self.assertEqual((file["notes"], len(file["versions"])), ("New\n\u2022 A lamp", 1))

    def test_a_repository_that_changed_hides_the_homebrew(self):
        for facts in (None, repository(databaseId=8), repository(nameWithOwner="other/lamp")):
            with self.assertRaises(collect.Problem) as caught:
                collect.app(SHEET, facts, None)
            self.assertTrue(caught.exception.gone)


class Plugins(unittest.TestCase):
    """The Steam Deck's: their files are not opened."""

    def look(self, entry: dict, *releases, downloaded=b"zip"):
        with mock.patch.object(collect, "download", return_value=downloaded) as self.download, \
                mock.patch.object(collect, "attested", return_value=False), mock.patch.object(collect, "by_workflow", return_value=False):
            return collect.look(entry, repository(*releases), None, [])

    def test_the_digest_github_gives_is_enough(self):
        found = self.look({"console": "deck", "file": "lamp.zip"}, release("v1", asset("lamp.zip", b"zip")))
        self.assertEqual((found["version"], found["opened"], found["status"]), ("v1", False, None))
        self.download.assert_not_called()

    def test_one_only_the_store_builds_takes_its_packages_version(self):
        found = self.look({"console": "deck"}, downloaded=b'{"version": "0.3.1"}')
        self.assertEqual(found["version"], "0.3.1")
        self.assertNotIn("url", found)
        with self.assertRaises(collect.Problem):
            self.look({"console": "deck"}, downloaded=b"{}")
        self.assertEqual(collect.line("lamp", found).split(), ["lamp", "deck", "-", "0.3.1", found["date"], "-"])


class Pick(unittest.TestCase):
    def test_the_newest_release_that_has_the_file(self):
        found = [release("v3", asset("lamp.exe", b"")), release("v2", asset("lamp-2.nro", b"")), release("v1", asset("lamp-1.nro", b""))]
        self.assertEqual(collect.pick(found, "lamp-*.nro")[0]["tagName"], "v2")

    def test_a_pre_release_comes_last_and_a_draft_never(self):
        found = [release("v4", asset("lamp-4.nro", b""), draft=True), release("v3", asset("lamp-3.nro", b""), early=True)]
        self.assertEqual(collect.pick(found, "lamp-*.nro")[0]["tagName"], "v3")
        found.append(release("v2", asset("lamp-2.nro", b"")))
        self.assertEqual(collect.pick(found, "lamp-*.nro")[0]["tagName"], "v2")
        with self.assertRaises(collect.Problem):
            collect.pick(found, "torch.nro")


    def test_the_last_releases_that_have_the_file(self):
        found = [release(f"v{n}", asset(f"lamp-{n}.nro", b""), early=n == 9) for n in range(9, 1, -1)]
        found[2]["releaseAssets"]["nodes"][0]["name"] = "lamp.exe"
        named = collect.versions(found, "lamp-*.nro")
        self.assertEqual([one["version"] for one in named], ["v9", "v8", "v6", "v5", "v4"])
        self.assertEqual([one["prerelease"] for one in named][:2], [True, False])


class Repositories(unittest.TestCase):
    """What is done of an answer GitHub could not finish: null in place of a release or a file."""
    NEW, OLD = release("v2", asset("lamp-2.nro", b"2")), release("v1", asset("lamp-1.nro", b"1"))

    def read(self, *answers: dict) -> tuple[dict, int]:
        with mock.patch.object(collect, "ask", side_effect=[{"data": answer} for answer in answers]) as ask:
            return collect.repositories(["someone/lamp", "someone/torch"]), ask.call_count

    def test_a_hole_is_asked_for_again(self):
        for hole in (None, {**self.NEW, "releaseAssets": {"nodes": [None]}}):
            found, asked = self.read({"r0": repository(hole, self.OLD), "r1": repository(self.OLD)}, {"r0": repository(self.NEW, self.OLD)})
            self.assertEqual(asked, 2)
            self.assertEqual(collect.pick(found["someone/lamp"]["releases"]["nodes"], "lamp-*.nro")[0]["tagName"], "v2")

    def test_what_github_cannot_show_is_left_out(self):
        holed = repository(None, {**self.NEW, "releaseAssets": {"nodes": [None]}}, self.OLD)
        found, _ = self.read({"r0": holed, "r1": repository(self.OLD)}, {"r0": holed})
        self.assertEqual(collect.pick(found["someone/lamp"]["releases"]["nodes"], "lamp-*.nro")[0]["tagName"], "v1")

    def test_one_that_does_not_answer_again_keeps_its_last_facts(self):
        found, _ = self.read({"r0": repository(None), "r1": repository(self.OLD)}, {"r0": None})
        self.assertEqual(list(found), ["someone/torch"])


class Collect(unittest.TestCase):
    def test_a_failure_keeps_the_last_facts_unless_the_repository_is_gone(self):
        last = {"lamp": {"id": "lamp", "files": []}}
        with mock.patch.object(collect, "repositories", return_value={}):
            found, wrong = collect.collect([SHEET], last)
        self.assertEqual((found, wrong[0]["shown"]), ([last["lamp"]], True))
        with mock.patch.object(collect, "repositories", return_value={"someone/lamp": None}), mock.patch.object(collect, "find", return_value=None) as find:
            found, wrong = collect.collect([SHEET], last)
            find.assert_called_once_with("repositories/7")
        self.assertEqual((found, wrong[0]["shown"]), ([], False))

    def test_a_repository_is_asked_for_twice_before_its_homebrew_is_hidden(self):
        last = {"lamp": {"id": "lamp", "files": []}}
        # An answer GitHub could not finish says "not found" of one that is there, or gives another's facts.
        for answer in (None, repository(databaseId=1), repository(nameWithOwner="other/lamp")):
            with mock.patch.object(collect, "repositories", return_value={"someone/lamp": answer}), \
                    mock.patch.object(collect, "find", return_value={"id": 7, "full_name": "Someone/Lamp"}):
                found, wrong = collect.collect([SHEET], last)
            self.assertEqual((found, wrong[0]["shown"]), ([last["lamp"]], True), answer)
            for there in ({"side_effect": OSError}, {"return_value": {"id": 7, "full_name": "someone/lantern"}}):
                with mock.patch.object(collect, "repositories", return_value={"someone/lamp": answer}), mock.patch.object(collect, "find", **there):
                    self.assertEqual(len(collect.collect([SHEET], last)[0]), "side_effect" in there, answer)
        # A new sheet has nothing to lose: it is not asked for.
        with mock.patch.object(collect, "repositories", return_value={"someone/lamp": None}), mock.patch.object(collect, "find", side_effect=AssertionError):
            self.assertEqual(collect.collect([SHEET], {})[0], [])

    def test_a_sheet_that_failed_in_a_pull_request_is_read_again(self):
        lamp, torch = SHEET, {**SHEET, "id": "torch"}
        gone = {"id": "lamp", "problem": "a file could not be downloaded", "shown": False}
        with mock.patch.object(collect.time, "sleep") as sleep, mock.patch("builtins.print"):
            again = mock.Mock(return_value=([{"id": "lamp"}], []))
            self.assertEqual(collect.reread([lamp, torch], [{"id": "torch"}], [gone], again), ([{"id": "lamp"}, {"id": "torch"}], []))
            again.assert_called_once_with([lamp])                       # The others are not read a second time.
            again = mock.Mock(return_value=([], [gone]))                # Truly missing: it still fails.
            self.assertEqual(collect.reread([lamp, torch], [{"id": "torch"}], [gone], again), ([{"id": "torch"}], [gone]))
            self.assertEqual(again.call_count, len(collect.REREAD))
            sleep.reset_mock()
            collect.reread([lamp, torch], [lamp, torch], [], again)
            with mock.patch.object(collect, "FEW", 0):                  # So many: the fault is elsewhere.
                collect.reread([lamp, torch], [], [gone], again)
            sleep.assert_not_called()

    def test_the_lives_read_the_longest_ago_come_first(self):
        today = collect.datetime.date(2026, 12, 25)
        wanted = [{"id": name, "repository": {"name": f"someone/{name}"}} for name in ("today", "recent", "old", "new", "older", "undated")]
        last = {"today": {"life": {"read": "2026-12-25"}}, "recent": {"life": {"read": "2026-12-23"}}, "old": {"life": {"read": "2026-12-22"}}, "older": {"life": {"read": "2026-12-20"}},
                "undated": {"life": {}}}
        self.assertEqual(collect.due(wanted, last, today), ["someone/new", "someone/undated", "someone/older", "someone/old"])
        with mock.patch.object(collect, "LIVES", 3):
            self.assertEqual(len(collect.due(wanted, last, today)), 3)

    def test_what_can_wait_leaves_requests_for_the_site(self):
        with mock.patch.dict(github.left, {}, clear=True), mock.patch.object(collect, "ask", return_value={"attestations": [], "assets": []}) as ask:
            self.assertIs(collect.attested("someone/lamp", "0", "u"), False)    # Nothing said yet: it is asked.
            github.note({"X-RateLimit-Resource": "core", "X-RateLimit-Remaining": str(github.RESERVE - 1)})
            self.assertIsNone(collect.attested("someone/lamp", "0", "u"))
            self.assertIsNone(collect.by_workflow("someone/lamp", "v1", "lamp.nro"))
            self.assertEqual(ask.call_count, 1)
            with mock.patch.object(life, "ask", side_effect=AssertionError):
                self.assertEqual(life.read(["someone/lamp"], collect.datetime.date(2026, 12, 25)), {})

    def test_an_allowance_that_is_spent_is_not_asked_again(self):
        spent = urllib.error.HTTPError("", 403, "", {"X-RateLimit-Resource": "core", "X-RateLimit-Remaining": "0"}, None)
        with mock.patch.dict(github.left, {}, clear=True), mock.patch("urllib.request.urlopen", side_effect=spent) as asked, mock.patch("time.sleep"):
            with self.assertRaises(urllib.error.HTTPError):
                github.ask("https://example.org")
            self.assertEqual((asked.call_count, github.room()), (1, False))

    def test_the_last_run_of_another_schema_counts_as_absent(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "index.json"
            self.assertEqual(collect.previous(Path(folder)), {})
            path.write_text(json.dumps({"schema": 1, "more": 1, "apps": [{"id": "lamp"}]}))
            self.assertEqual(list(collect.previous(Path(folder))), ["lamp"])
            path.write_text(json.dumps({"schema": 2, "apps": [{"id": "lamp"}]}))
            self.assertEqual(collect.previous(Path(folder)), {})

    def test_a_run_after_an_index_written_before_the_archive(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            self.run_main(folder, [SHEET])
            path = folder / "last" / "index.json"
            index = json.loads(path.read_text(encoding="utf-8"))
            del index["archived"]                                               # The same schema: the key was added to it.
            path.write_text(json.dumps(index), encoding="utf-8")
            index = self.run_main(folder, [SHEET])[1]
            self.assertEqual(([one["id"] for one in index["apps"]], index["archived"]), (["lamp"], []))

    def test_a_sheet_its_author_withdrew_is_left_out_at_once(self):
        for asked, read in (({}, ["someone/lamp"]), ({"lamp": 12}, [])):
            with tempfile.TemporaryDirectory() as folder, mock.patch("sys.argv", ["collect.py", folder + "/out"]), \
                    mock.patch.object(collect.sheets, "load", return_value=[SHEET]), mock.patch("builtins.print"), \
                    mock.patch.object(collect.issues, "withdrawals", return_value=asked), \
                    mock.patch.object(collect.aside, "load", return_value=[]), \
                    mock.patch.object(collect, "repositories", return_value={}) as repositories:
                collect.main()
                self.assertEqual(sorted({name for call in repositories.call_args_list for name in call.args[0]}), read)

    def test_after_a_merge_only_the_new_companion_is_asked_for(self):
        mate = {"schema": 1, "id": "mate", "name": "Mate", "summary": "Sends files to the console.", "repository": {"id": 7, "name": "someone/mate"},
                "serves": ["switch"], "files": [{"runs_on": "web"}], "reviewed": "2026-12-26"}
        plugin = {**mate, "id": "plugin", "name": "Plugin", "repository": {"id": 7, "name": "someone/plugin"}}
        with tempfile.TemporaryDirectory() as name:
            self.assertEqual(self.run_main(Path(name), [], beside=[mate])[0], ["mate"])
            asked, index, report = self.run_main(Path(name), [], "--changed", beside=[mate, plugin])
            self.assertEqual((asked, [one["id"] for one in index["companions"]], sorted(report["read"])), (["plugin"], ["mate", "plugin"], ["companions/mate", "companions/plugin"]))
            self.assertEqual(self.run_main(Path(name), [], "--changed", beside=[mate, plugin])[0], [])
            self.assertEqual(self.run_main(Path(name), [], "--changed", beside=[{**mate, "summary": "Other words."}, plugin])[0], ["mate"])

    def run_main(self, folder: Path, sheets: list[dict], *options: str, spent: bool = False, beside: list[dict] = (), glanced: dict | None = None,
                 silent: tuple = ()) -> tuple[list[str], dict, dict]:
        """The repositories asked for, then the index and the report written. What it writes is the next run's last.
        `glanced` is what GitHub says of some that day, by id; `silent` those it fails to answer for."""
        asked, glanced, silent = [], glanced or {}, {f"someone/{name}" for name in silent}

        def repositories(names, what=collect.QUERY, *_, **__):
            if what is collect.GLANCE:                       # Every repository, each day: not what is read in full.
                return {name: repository(nameWithOwner=name, **glanced.get(name.split("/")[1], {})) for name in names if glanced.get(name.split("/")[1]) != "silent"}
            if silent.intersection(names):
                raise OSError("no answer")
            asked.extend(names)
            return {name: repository(release("v1", asset("lamp-1.nro", nro())), nameWithOwner=name) for name in names}
        with mock.patch("sys.argv", ["collect.py", f"{folder}/out", "--last", f"{folder}/last", *options]), mock.patch("builtins.print"), \
                mock.patch.object(collect.sheets, "load", return_value=copy.deepcopy(sheets)), mock.patch.object(collect.issues, "withdrawals", return_value={}), \
                mock.patch.object(collect.aside, "load", side_effect=lambda part, *_: copy.deepcopy(list(beside)) if part == "companions" else []), mock.patch.object(collect, "download", return_value=nro()), \
                mock.patch.object(collect, "attested", return_value=False), mock.patch.object(collect, "by_workflow", return_value=False), \
                mock.patch.object(collect.atlas, "add"), mock.patch.object(collect, "SLICE", 1), mock.patch.object(collect, "room", side_effect=lambda *_: not (spent and asked)), \
                mock.patch.object(collect, "repositories", side_effect=repositories), mock.patch.object(collect, "find", return_value=None):
            self.assertEqual(collect.main(), 0)
        index, report = (json.loads((folder / "out" / name).read_text(encoding="utf-8")) for name in ("index.json", "report.json"))
        shutil.rmtree(folder / "last", ignore_errors=True)
        (folder / "out").rename(folder / "last")
        return [name.split("/")[1] for name in asked], index, report

    def test_a_merge_only_reads_the_sheets_it_changes(self):
        lamp, torch, moon = ({**SHEET, "id": name, "repository": {"id": 7, "name": f"someone/{name}"}} for name in ("lamp", "torch", "moon"))
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            self.assertEqual(self.run_main(folder, [lamp, torch], "--changed")[0], ["lamp", "torch"])       # No last run: a whole one.
            (folder / "last" / "pictures" / "torch").mkdir(parents=True)
            (folder / "last" / "pictures" / "torch" / "icon.webp").write_bytes(b"icon")
            asked, index, report = self.run_main(folder, [{**lamp, "summary": "Lights two lamps"}, moon, torch], "--changed")
            self.assertEqual(asked, ["moon", "lamp"])
            self.assertEqual([one["id"] for one in index["apps"]], ["lamp", "moon", "torch"])
            self.assertEqual(sorted(report["read"]), ["lamp", "moon", "torch"])
            self.assertTrue((folder / "last" / "pictures" / "torch" / "icon.webp").is_file())
            self.assertEqual(self.run_main(folder, [lamp, torch])[0], ["lamp", "torch"])                    # Asked for the oldest: all of them.
            self.assertEqual(self.run_main(folder, [lamp, torch], "--due")[0], [])                          # The day's share is read.
            self.assertEqual(self.run_main(folder, [lamp, torch], "--changed")[0], [])

    def test_the_oldest_come_first_after_the_new_and_those_that_moved(self):
        lamp, torch, moon = ({**SHEET, "id": name, "repository": {"id": 7, "name": f"someone/{name}"}} for name in ("lamp", "torch", "moon"))
        known = {"lamp": {"at": "2026-12-25T01:30:00Z", "sheet": collect.digest(lamp)}, "torch": {"at": "2026-12-24T03:30:00Z", "sheet": collect.digest(torch)},
                 "moon": {"at": "2026-12-24T01:30:00Z", "sheet": "another"}}
        order = lambda *more: [sheet["id"] for sheet in collect.first([lamp, torch, moon], dict.fromkeys(known, {}), known, *more)]   # noqa: E731
        self.assertEqual(order(), ["moon", "torch", "lamp"])
        self.assertEqual((order(lambda names: 0), order(lambda names: len(names) - 1)), (["moon"], ["moon", "torch"]))
        self.assertEqual((order(lambda names: 0, {"lamp"}), order(None, {"lamp"})), (["moon", "lamp"], ["moon", "lamp", "torch"]))
        with mock.patch.object(collect, "SHEETS", 1):
            self.assertEqual(order(), ["moon"])

    def test_a_day_owes_its_share_and_what_the_days_before_left(self):
        now, names = NOW, [str(one) for one in range(60)]
        at = lambda **ago: collect.stamp(now - collect.datetime.timedelta(**ago))   # noqa: E731
        known = {name: {"at": at(days=2)} for name in names}
        self.assertEqual(collect.owed(known, names, now), 10)                                   # A sixth of them.
        known |= {name: {"at": at(hours=3)} for name in names[:4]}                               # Read since by a merge, or for a release.
        self.assertEqual(collect.owed(known, names, now), 6)
        known |= {name: {"at": at(hours=3)} for name in names[:30]}
        self.assertEqual(collect.owed(known, names, now), 0)
        known |= {name: {"at": at(days=6, hours=1)} for name in names[30:55]}                    # Days without a run: they are caught up.
        self.assertEqual(collect.owed(known, names, now), 25)
        self.assertEqual(collect.owed({}, names, now), 60)
        self.assertEqual(collect.overdue(known | {"59": {"at": at(days=7, hours=1)}}, names, now), ["59"])

    def test_no_homebrew_is_left_behind_whatever_the_days_bring(self):
        """A year of runs that GitHub starts late, skips or cuts short: every sheet is read in turn, and none is ever older than said."""
        sheets = [{**SHEET, "id": f"{one:03}"} for one in range(500)]
        names, start = [sheet["id"] for sheet in sheets], NOW
        known = {name: {"at": collect.stamp(start), "sheet": collect.digest(sheet)} for name, sheet in zip(names, sheets, strict=True)}
        oldest = 0
        for day in range(1, 366):
            for hour in ((1, 7) if day % 11 else ()):                                           # A day in eleven has no run at all.
                now = start + collect.datetime.timedelta(days=day, hours=hour + day % 5)
                read = collect.first(sheets, dict.fromkeys(names, {}), known, lambda some, now=now: collect.owed(known, some, now))
                read = read[:len(read) // 2] if day % 7 == 3 and hour == 1 else read              # Cut short: the next run reads what it left.
                self.assertLessEqual(len(read), 200)
                known |= {sheet["id"]: {"at": collect.stamp(now), "sheet": collect.digest(sheet)} for sheet in read}
                self.assertEqual(collect.overdue(known, names, now), [], day)
                oldest = max(oldest, (now - collect.datetime.datetime.fromisoformat(min(one["at"] for one in known.values()))).total_seconds() / 86400)
        self.assertLess(oldest, collect.OLDEST)
        self.assertGreater(oldest, collect.TURN - 1)                                           # And not read more often than needed.

    def test_what_is_not_read_in_full_still_has_the_day_s_stars(self):
        lamp, torch = ({**SHEET, "id": name, "repository": {"id": 7, "name": f"someone/{name}"}} for name in ("lamp", "torch"))
        with tempfile.TemporaryDirectory() as name:
            _, index, report = self.run_main(Path(name), [lamp, torch], "--due")
            self.assertEqual([one["repository"]["stars"] for one in index["apps"]], [3, 3])
            today = {"stargazerCount": 40, "isArchived": True, "pushedAt": "2026-12-26T08:00:00Z"}
            asked, index, after = self.run_main(Path(name), [lamp, torch], "--due", glanced={"lamp": today, "torch": "silent"})
            self.assertEqual(asked, [])
            self.assertEqual([one["repository"] | {"points": one["popularity"]["points"]} for one in index["apps"]],
                             [{**index["apps"][1]["repository"], "name": "someone/lamp", "url": index["apps"][0]["repository"]["url"],
                               "stars": 40, "archived": True, "pushed": "2026-12-26", "points": 10},
                              {**index["apps"][1]["repository"], "stars": 3, "archived": False, "points": 3}])
            self.assertEqual((after["read"], index["apps"][0]["read"], after["overdue"]), (report["read"], report["read"]["lamp"]["at"][:10], 0))

    def test_a_repository_that_moved_is_read_at_once(self):
        lamp, torch = ({**SHEET, "id": name, "repository": {"id": 7, "name": f"someone/{name}"}} for name in ("lamp", "torch"))
        with tempfile.TemporaryDirectory() as name:
            self.run_main(Path(name), [lamp, torch], "--due")
            self.assertEqual(self.run_main(Path(name), [lamp, torch], "--due", glanced={"torch": {"databaseId": 9}})[0], ["torch"])
            self.assertEqual(self.run_main(Path(name), [lamp, torch], "--changed", glanced={"torch": {"databaseId": 9}})[0], [])     # A merge looks at its sheets only.

    def test_github_failing_for_some_leaves_them_for_the_next_run(self):
        lamp, torch, moon = ({**SHEET, "id": name, "repository": {"id": 7, "name": f"someone/{name}"}} for name in ("lamp", "torch", "moon"))
        with tempfile.TemporaryDirectory() as name:
            self.run_main(Path(name), [lamp, torch])
            asked, index, report = self.run_main(Path(name), [lamp, torch, moon], silent=("torch", "moon"))
            self.assertEqual((asked, [one["id"] for one in index["apps"]], report["problems"]), (["lamp"], ["lamp", "torch"], []))
            asked, index, _ = self.run_main(Path(name), [lamp, torch, moon])
            self.assertEqual((asked[0], sorted(asked), [one["id"] for one in index["apps"]]), ("moon", ["lamp", "moon", "torch"], ["lamp", "torch", "moon"]))

    def test_a_run_cut_short_keeps_what_it_read(self):
        lamp, torch = ({**SHEET, "id": name, "repository": {"id": 7, "name": f"someone/{name}"}} for name in ("lamp", "torch"))
        with tempfile.TemporaryDirectory() as name:
            asked, index, _ = self.run_main(Path(name), [lamp, torch], spent=True)
            self.assertEqual((asked, [one["id"] for one in index["apps"]]), (["lamp"], ["lamp"]))
            asked, index, _ = self.run_main(Path(name), [lamp, torch], spent=True)
            self.assertEqual((asked, [one["id"] for one in index["apps"]]), (["torch"], ["lamp", "torch"]))

    def test_nothing_is_written_when_the_source_is_at_fault(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch("sys.argv", ["collect.py", folder + "/out"]), \
                mock.patch.object(collect.sheets, "load", return_value=[SHEET]), \
                mock.patch.object(collect.issues, "withdrawals", return_value={}), \
                mock.patch.object(collect, "repositories", return_value={}), mock.patch("builtins.print"):
            self.assertEqual(collect.main(), 1)
            self.assertFalse(Path(folder, "out").exists())


class Archived(unittest.TestCase):
    SHEET = {**SHEET, "name": "Lamp", "summary": "Lights the lamp", "category": "system", "gone": "2026-12-20"}
    GONE = {"id": SHEET["id"], "problem": "its repository is gone", "shown": False, "gone": "gone"}

    def test_a_gone_repository_keeps_a_page_with_its_reason_and_no_file(self):
        before = {SHEET["id"]: {"files": [{"version": "v2", "date": "2026-12-01"}]}}
        entry, = collect.archived([self.SHEET], [self.GONE], [], before, {}, "2026-12-30")
        self.assertEqual((entry["reason"], entry["since"], entry["version"], "files" in entry), ("gone", "2026-12-20", "v2", False))
        # A later run that did not try it keeps what was said.
        self.assertEqual(collect.archived([self.SHEET], [], [], {}, {entry["id"]: entry}, "2027-01-02"), [entry])

    def test_the_last_facts_stay_in_the_entry_with_their_pictures(self):
        last = {"id": SHEET["id"], "files": [{"version": "v2", "date": "2026-12-01"}], "pictures": {"icon": {"file": f"pictures/{SHEET['id']}/icon.webp"}}}
        entry, = collect.archived([self.SHEET], [self.GONE], [], {SHEET["id"]: last}, {}, "2026-12-30")
        self.assertEqual(entry["kept"], last)
        self.assertEqual(collect.archived([self.SHEET], [], [], {}, {entry["id"]: entry}, "2027-01-02"), [entry])
        with tempfile.TemporaryDirectory() as name:
            before, out = Path(name, "last"), Path(name, "out")
            (before / "pictures" / SHEET["id"]).mkdir(parents=True)
            (before / "pictures" / SHEET["id"] / "icon.webp").write_bytes(b"icon")
            collect.carry([entry], out, before)
            self.assertEqual((out / "pictures" / SHEET["id"] / "icon.webp").read_bytes(), b"icon")

    def test_one_archived_without_its_facts_takes_them_back(self):
        lost = {"id": SHEET["id"], "files": [{"version": "v1", "date": "2026-12-01"}]}
        old = {SHEET["id"]: {"id": SHEET["id"], "reason": "gone", "since": "2026-12-20"}}
        with mock.patch.object(collect, "recovered", return_value={SHEET["id"]: lost}):
            entry, = collect.archived([self.SHEET], [], [], {}, old, "2026-12-30")
        self.assertEqual((entry["kept"], entry["version"]), (lost, "v1"))

    def test_a_copy_is_the_sheets_and_goes_with_it(self):
        entry, = collect.archived([{**self.SHEET, "gone": "2026-12-20", "copy": "someone/lamp"}], [self.GONE], [], {}, {}, "2026-12-30")
        self.assertEqual(entry["copy"], {"name": "someone/lamp", "url": "https://github.com/someone/lamp"})
        later, = collect.archived([self.SHEET], [], [], {}, {entry["id"]: entry}, "2027-01-02")
        self.assertNotIn("copy", later)

    def test_an_archive_is_named_only_when_it_says_it_holds_the_code(self):
        entry = {"repository": {"url": "https://github.com/example/lamp"}}
        collect.elsewhere([entry], ask=lambda url: {})
        self.assertNotIn("archives", entry)
        collect.elsewhere([entry], ask=lambda url: {"snapshot": "0"} if "softwareheritage" in url else {"archived_snapshots": {}})
        self.assertEqual([one["name"] for one in entry["archives"]], ["Software Heritage"])
        snapshot = {"available": True, "url": "http://web.archive.org/web/2026/https://github.com/example/lamp"}
        collect.elsewhere([entry], ask=lambda url: {"archived_snapshots": {"closest": snapshot}})
        self.assertEqual([one["name"] for one in entry["archives"]], ["Software Heritage", "Wayback Machine"])
        self.assertTrue(entry["archives"][1]["url"].startswith("https://"))

    def test_one_that_is_read_again_is_no_longer_archived(self):
        old = {SHEET["id"]: {"id": SHEET["id"], "reason": "gone", "since": "2026-12-20"}}
        self.assertEqual(collect.archived([self.SHEET], [], [{"id": SHEET["id"]}], {}, old, "2026-12-30"), [])

    def test_one_never_listed_is_asked_for_again_before_it_is_archived(self):
        sheet = {key: value for key, value in self.SHEET.items() if key != "gone"}
        with mock.patch.object(collect, "gone", return_value=False):
            self.assertEqual(collect.archived([sheet], [self.GONE], [], {}, {}, "2026-12-30"), [])
        with mock.patch.object(collect, "gone", return_value=True):
            self.assertEqual(collect.archived([sheet], [self.GONE], [], {}, {}, "2026-12-30")[0]["since"], "2026-12-30")


class Table(unittest.TestCase):
    def test_a_text_stays_in_its_cell(self):
        data = nro()
        with mock.patch.object(collect, "download", return_value=data), mock.patch.object(collect, "attested", return_value=None):
            app = collect.app(copy.deepcopy(SHEET), repository(release("v1", asset("lamp-1.nro", data))), None)
        page = table.page([app], "2026-12-25")
        self.assertIn(r"| [Lamp](https://example.org/lamp) | Lights a \| lamp | 🟢 up to date | [v1]", page)
        self.assertNotIn("## Nintendo Switch 2", page)


if __name__ == "__main__":
    unittest.main()
