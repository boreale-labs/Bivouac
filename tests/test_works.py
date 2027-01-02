"""« Works for me »: what is read of an answer, and what a sheet counts of it."""
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qsl, urlsplit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import comments  # noqa: E402
import systems  # noqa: E402
import works  # noqa: E402
from tests.test_comments import PLACE  # noqa: E402
from tests.test_site import LIBRARY, Building, app, file  # noqa: E402
if LIBRARY:
    import check_site
    import whole
    import works_page
    from site_parts import CONSOLES

URL = "https://github.com/boreale-labs/Bivouac/discussions/9"


def answered(console="Switch", version="1.0.0", firmware="19.0.1", result="It works") -> str:
    return (f"### Console\n\n{console}\n\n### Version tried\n\n{version}\n\n### System version\n\n{firmware}\n\n"
            f"### Result\n\n{result}\n\n### Anything to add?\n\n_No response_")


def thread(body=None, author="visitor", at="2026-12-20T10:00:00Z", title="app/lamp", category="works-for-me", **more) -> dict:
    return {"title": title, "category": {"slug": category}, "author": {"login": author} if author else None, "createdAt": at,
            "url": URL, "body": answered() if body is None else body, "closed": False, **more}


class Reading(unittest.TestCase):
    @unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
    def test_the_form_asks_what_is_read(self):
        form = (ROOT / ".github/DISCUSSION_TEMPLATE" / f"{works.CATEGORY}.yml").read_text(encoding="utf-8")
        for label in (*works.FIELDS.values(), works.TRIED_FIELD, *works.TRIED, *works.RESULTS):
            self.assertIn(label, form)
        self.assertEqual(works.NAMES, {name.replace("\u00a0", " "): console for console, name in CONSOLES.items()})
        offered = re.findall(r'^        - "?(?!label:)([^"\n]+?)"?$', form, re.M)
        # Each choice about the try starts empty: GitHub would otherwise show the first one as chosen.
        self.assertEqual(offered, [name.replace("\u00a0", " ") for name in CONSOLES.values()] + ["Choose one", *works.TRIED, "Choose one", *works.RESULTS])

    def test_an_answer_badly_filled_is_left_aside(self):
        bad = ["", "it works", answered(console="Toaster"), answered(version="latest"), answered(version="1.0 <b>"),
               answered(result="Great"), answered(version="_No response_")]
        self.assertEqual(works.gather([thread(body) for body in bad]), {})
        self.assertEqual(works.gather([thread(title="lamp"), thread(category="general"), thread(author=None), thread(closed=True)]), {})

    def test_nowhere_to_answer_is_said(self):
        def page(enabled=True, category={"id": "1"}):
            return lambda *_: {"data": {"repository": {"hasDiscussionsEnabled": enabled, "discussionCategory": category,
                                                       "discussions": {"nodes": [thread()], "pageInfo": {"hasNextPage": False, "endCursor": None}}}}}

        self.assertEqual(works.kept(works.fetch(page()))["open"], True)
        for closed in (page(enabled=False), page(category=None)):
            self.assertEqual(works.kept(works.fetch(closed)), {"schema": 1, "open": False, "sheets": {}})

    def test_the_system_version_is_optional_and_short(self):
        self.assertEqual(works.report(answered(firmware="19.0.1 (Atmosphere)"))["firmware"], "19.0.1")
        self.assertEqual(works.report(answered(firmware="11.17.0-50E"))["firmware"], "11.17.0-50E")
        self.assertEqual(works.report(answered(firmware="the last one"))["firmware"], "")

    def test_how_far_the_try_went_is_kept_when_said(self):
        for answer, tried in works.TRIED.items():
            self.assertEqual(works.report(f"{answered()}\n\n### {works.TRIED_FIELD}\n\n{answer}")["tried"], tried)
        # An answer given before the question, or left empty, says nothing of a change to the console.
        for body in (answered(), f"{answered()}\n\n### {works.TRIED_FIELD}\n\n_No response_"):
            self.assertNotIn("tried", works.report(body))

    def test_one_answer_counts_for_a_person_a_console_and_a_version(self):
        found = works.gather([thread(answered(result="It does not work", version="v1.0.0"), at="2026-12-22T10:00:00Z", author="Visitor"),
                              thread(at="2026-12-20T10:00:00Z"), thread(answered(console="Switch 2")), thread(answered(version="0.9"))])["lamp"]
        self.assertEqual(sorted((one["console"], one["version"], one["result"]) for one in found),
                         [("switch", "0.9", "works"), ("switch", "v1.0.0", "fails"), ("switch2", "1.0.0", "works")])


class Listed(unittest.TestCase):
    """Since CHECKED, a version and a system are ones that were released."""

    LAMP = {"files": [{"console": "switch", "version": "v1.1", "versions": [{"version": "v1.1"}, {"version": "v1.0"}]},
                      {"console": "ps4", "version": "nightly"}]}
    SYSTEMS = {"switch": ["19.0.1", "19.0.0"], "ps5": ["10.01.00"], "n3ds": ["11.17.0-50"]}
    AFTER = "2027-01-02T10:00:00Z"

    def read(self, **answer):
        return works.report(answered(**answer), self.LAMP, self.SYSTEMS)

    def test_a_released_version_is_written_as_released(self):
        self.assertEqual(self.read(version="1.0")["version"], "v1.0")
        self.assertEqual(self.read(console="PS4", version="nightly")["version"], "nightly")
        # A console that runs the ones before it offers what they have.
        self.assertEqual(self.read(console="Switch 2", version="v1.1")["version"], "v1.1")

    def test_another_version_is_left_out_and_the_answer_counts(self):
        for written in ("9.9", "unknown"):
            self.assertEqual(self.read(version=written)["version"], "")
        self.assertIsNone(self.read(version="it was the last one"))

    def test_a_released_system_only(self):
        self.assertEqual(self.read(firmware="19.0.0")["firmware"], "19.0.0")
        self.assertEqual(self.read(firmware="19.5.0")["firmware"], "")
        self.assertEqual(self.read(firmware="unknown")["firmware"], "")
        self.assertEqual(works.system_of("11.17.0-50E", "n3ds", self.SYSTEMS["n3ds"]), "11.17.0-50")
        self.assertEqual(works.system_of("10.01", "ps5", self.SYSTEMS["ps5"]), "10.01.00")
        # No list for a console: none can be checked, none is shown.
        self.assertEqual(self.read(console="PS4", version="nightly", firmware="9.00")["firmware"], "")

    def test_an_answer_given_before_is_read_as_it_was(self):
        body = answered(version="9.9", firmware="99.0.0")
        old = works.gather([thread(body)], {"lamp": self.LAMP}, self.SYSTEMS)["lamp"][0]
        self.assertEqual((old["version"], old["firmware"]), ("9.9", "99.0.0"))
        new = works.gather([thread(body, at=self.AFTER)], {"lamp": self.LAMP}, self.SYSTEMS)["lamp"][0]
        self.assertEqual((new["version"], new["firmware"]), ("", ""))

    def test_what_was_accepted_stays_when_the_list_drops_it(self):
        one = thread(answered(version="v0.9", firmware="19.0.1"), at=self.AFTER)
        before = {"lamp": [{"url": URL, "console": "switch", "version": "v0.9", "firmware": "19.0.1"}]}
        self.assertEqual(works.gather([one], {"lamp": self.LAMP}, self.SYSTEMS, before)["lamp"][0]["version"], "v0.9")
        # An answer edited since is read again.
        edited = thread(answered(version="v0.8"), at=self.AFTER)
        self.assertEqual(works.gather([edited], {"lamp": self.LAMP}, self.SYSTEMS, before)["lamp"][0]["version"], "")

    def test_the_file_carries_the_systems(self):
        self.assertEqual(works.kept([], listed=self.SYSTEMS)["systems"], self.SYSTEMS)


class Systems(unittest.TestCase):
    def test_the_seed_holds_versions_of_the_right_shape(self):
        seed = json.loads(systems.SEED.read_text(encoding="utf-8"))
        self.assertEqual(seed["schema"], systems.SCHEMA)
        for console, one in seed["consoles"].items():
            self.assertIn(console, works.NAMES.values())
            self.assertTrue(one["source"].startswith("https://"))
            self.assertEqual(one["versions"], systems.newest_first(one["versions"]))
            for version in one["versions"]:
                self.assertRegex(version, f"^({systems.SHAPES[console]})$")

    def test_the_reports_are_read(self):
        def row(version, console):
            return f"<tr><td>date</td><td><a>{version}</a></td><td>{console}</td></tr>"

        page = "".join((row("20.0.0", "Switch"), row("17.0.0_rebootless36", "Switch"), row("11.17.0-50E", "Old3DS"), row("2.0.0_Initial_scan", "WiiU")))
        self.assertEqual(systems.reports(page), {"switch": ["20.0.0"], "n3ds": ["11.17.0-50"]})

    def test_a_source_that_does_not_answer_takes_nothing_away(self):
        def silent(_):
            raise OSError("no")

        self.assertEqual(systems.fresh(silent, say=lambda *_: None), {})
        self.assertEqual(systems.known(), systems.known({}))
        self.assertEqual(systems.known({"switch": ["99.0.0", "<b>"], "toaster": ["1"]})["switch"][0], "99.0.0")
        self.assertNotIn("toaster", systems.known({"toaster": ["1"]}))


NODE = shutil.which("node")
SCRIPT = ROOT / "site" / "assets" / "works.js"


@unittest.skipUnless(NODE, "node is not installed")
class Counting(unittest.TestCase):
    def count(self, reports, versions=("1.0.0",)) -> dict:
        app = {"id": "lamp", "authors": ["example"], "consoles": [{"id": console, "name": console, "versions": list(versions)} for console in ("switch", "switch2")]}
        script = (f"await import({json.dumps(SCRIPT.as_uri())});"
                  f"console.log(JSON.stringify(globalThis.works.count({json.dumps(reports)}, {json.dumps(app)})));")
        done = subprocess.run([NODE, "--input-type=module", "-e", script], capture_output=True, text=True, check=True)
        return json.loads(done.stdout)

    def test_an_older_version_is_counted_apart(self):
        found = self.count(works.gather([thread(), thread(answered(version="v1.0.0", console="Switch 2"), author="other"),
                                         thread(answered(version="0.9", result="It does not work"), author="third")])["lamp"])
        self.assertEqual((found["total"], found["older"]), (2, 1))
        self.assertEqual([group["console"]["id"] for group in found["now"]], ["switch", "switch2"])
        self.assertEqual([group["version"] for group in found["before"]], ["0.9"])

    def test_a_console_it_does_not_run_on_is_left_out(self):
        self.assertEqual(self.count(works.gather([thread(answered(console="PS5"))])["lamp"])["total"], 0)
        self.assertEqual(self.count(None)["total"], 0)


@unittest.skipUnless(NODE, "Node.js is not installed")
class Offering(unittest.TestCase):
    def run_script(self, expression: str):
        script = f"await import({json.dumps(SCRIPT.as_uri())});console.log(JSON.stringify({expression}));"
        done = subprocess.run([NODE, "--input-type=module", "-e", script], capture_output=True, text=True, check=True)
        return json.loads(done.stdout)

    def test_the_latest_comes_first(self):
        console = {"id": "switch", "versions": ["1.1"], "released": ["1.1", "1.0"]}
        found = self.run_script(f"globalThis.works.offered({json.dumps(console)}, {{switch: ['19.0.1', '19.0.0']}})")
        self.assertEqual((found["versions"], found["systems"]), (["1.1", "1.0"], ["19.0.1", "19.0.0"]))
        self.assertEqual(self.run_script(f"globalThis.works.offered({json.dumps(console)}, undefined)")["systems"], [])

    @unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
    def test_what_the_sheet_sends_github_is_what_is_read_back(self):
        chosen = {"console": "switch2", "version": "", "firmware": "21.0.0", "tried": "used", "result": "partly"}
        found = self.run_script(f"globalThis.works.address('https://github.com/x?title=a', {json.dumps(works_page.answers())}, {json.dumps(chosen)})")
        given = dict(parse_qsl(urlsplit(found).query))
        body = "\n\n".join(f"### {label}\n\n{given[key]}" for key, label in {**works.FIELDS, "tried": works.TRIED_FIELD}.items())
        self.assertEqual(works.report(body), {"console": "switch2", "version": "", "firmware": "21.0.0", "tried": "used", "result": "partly"})


@unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
class Showing(Building):
    def test_the_sheet_has_the_way_to_answer_and_no_answer_of_its_own(self):
        with mock.patch.object(comments, "read", lambda _: PLACE):
            out = self.build(app("lamp", file(version="1.0.0")))
        page = whole.page(out, "app/lamp/", "en-US")
        self.assertIn('<div class="wk" id="works" hidden', page)
        self.assertNotIn('id="works"', page.split('id="comments"')[1])
        self.assertIn("discussions/new?category=works-for-me&amp;title=app%2Flamp", page)
        self.assertIn(works_page.ANSWERS, page)

    def test_a_newer_console_runs_what_was_made_for_the_one_before(self):
        facts = works_page.facts(app("lamp", file(version="1.0.0")))
        self.assertEqual([one["id"] for one in facts["consoles"]], ["switch", "switch2"])


@unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
class CheckTest(unittest.TestCase):
    def test_a_sheet_alone_may_read_the_answers(self):
        def error(name, hosts):
            return f"{name}: its policy's connect-src is {hosts}, not 'self' and Umami's alone"

        ours = "'self' https://gateway.umami.is https://api.github.com https://raw.githubusercontent.com"
        self.assertEqual(check_site.answered([error("app/lamp/index.html", ours), error("fr/app/lamp/ (whole)", ours)]), [])
        kept = [error("author/sam/index.html", ours), error("index.html", ours), error("app/lamp/index.html", f"{ours} https://example.org")]
        self.assertEqual(check_site.answered(kept), kept)


if __name__ == "__main__":
    unittest.main()
