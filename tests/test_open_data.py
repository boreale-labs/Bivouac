"""What other programs read: the light files and their schemas, the feeds, the badges, the camp."""
import gzip
import json
import re
import sys
import unittest
import xml.etree.ElementTree as xml
from pathlib import Path
from unittest import mock

from tests import test_site
from tests.builders import graded
from tests.test_site import LIBRARY, app, file

ROOT = Path(__file__).resolve().parent.parent
if LIBRARY:
    import check_site
    import grown
    import open_data
    import releases
    import whole

ATOM = "{http://www.w3.org/2005/Atom}"
RISK = {"kind": "security", "what": "Its page has <no> password", "protect": "Use it at home", "quote": "There is no password",
        "source": "https://github.com/example/lamp#security", "date": "2026-12-20", "system": {}}


@unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
class OpenData(test_site.Building):
    def data(self, out, path) -> dict:
        return json.loads((out / "api" / "1" / path).read_text(encoding="utf-8"))

    def test_the_lists_follow_their_schemas(self):
        out = self.build(app(risks=[RISK]), app("torch", file("ps5", None, kind="elf")))
        self.assertEqual(open_data.check(out), [])
        light = self.data(out, "apps.json")
        self.assertEqual(light["schema"], 1)
        self.assertEqual([one["risks"] for one in light["apps"]], [["security"], []])
        self.assertEqual(self.data(out, "versions.json")["versions"], {"lamp@switch": "v2", "torch@ps5": "v2"})
        self.assertEqual(light["apps"][0]["addresses"]["json"], "https://bivouac.example.org/api/1/app/lamp.json")

    def test_its_icon_has_a_whole_address(self):
        pictures = {"icon": {"file": "pictures/lamp/icon.webp", "source": None, "hue": 10}, "shots": []}
        out = self.build(app(pictures=pictures), pictures=["pictures/lamp/icon.webp"])
        self.assertEqual(self.data(out, "apps.json")["apps"][0]["icon"], "https://assets.bivouac.boreale.dev/pictures/lamp/icon.webp")

    def test_the_checker_sees_what_is_wrong(self):
        schema = {"type": "object", "required": ["a"], "properties": {"a": {"type": "integer"}, "b": {"$ref": "#/$defs/b"}, "c": {"type": "array", "items": {"enum": ["x"]}}},
                  "$defs": {"b": {"type": ["string", "null"], "pattern": "^h"}}}
        self.assertEqual(open_data.problems({"a": 1, "b": None, "c": ["x"], "new": 3}, schema), [])
        self.assertEqual(len(open_data.problems({"a": True, "b": "no", "c": ["y"]}, schema)), 3)
        self.assertEqual(open_data.problems({}, schema), [".a is missing"])

    def test_the_feeds_tell_releases_and_risks_with_ids_that_hold(self):
        out = self.build(app(risks=[RISK, {**RISK, "read": True, "kind": "crash"}]), app("torch", file("ps5", None, kind="elf")))
        feed = xml.parse(out / "feed.xml").getroot()
        ids = [one.findtext(f"{ATOM}id") for one in feed.iter(f"{ATOM}entry")]
        self.assertEqual(ids, ["tag:boreale.dev,2026:bivouac/lamp/risk/security/2026-12-20", "tag:boreale.dev,2026:bivouac/lamp/release/v2", "tag:boreale.dev,2026:bivouac/torch/release/v2"])
        self.assertIn("Its page has &lt;no&gt; password", feed.find(f"{ATOM}entry/{ATOM}content").text)
        self.assertEqual(len(xml.parse(out / "apps" / "ps5" / "feed.xml").getroot().findall(f"{ATOM}entry")), 1)
        self.assertEqual(xml.parse(out / "fr" / "feed.xml").getroot().get("{http://www.w3.org/XML/1998/namespace}lang"), "fr")

    def test_one_homebrew_is_followed_where_its_author_publishes(self):
        """No feed of its own here: the one GitHub makes of its repository, on its sheet, in the light list and for a reader that looks for it."""
        out = self.build(app(), app("torch", file("ps5", None, kind="elf")))
        where = f'https://github.com/{self.data(out, "app/lamp.json")["repository"]["name"]}/releases.atom'
        self.assertEqual(list(out.rglob("app/*/feed.xml")), [])
        self.assertEqual(self.data(out, "apps.json")["apps"][0]["addresses"]["feed"], where)
        sheet = (out / "app" / "lamp" / "index.html").read_text(encoding="utf-8")
        self.assertIn(f'<link rel="alternate" type="application/atom+xml" title="Lamp · GitHub" href="{where}">', sheet)
        self.assertNotIn("feed.xml", sheet.partition("</head>")[0])
        self.assertNotIn("releases.atom", (out / "fr" / "app" / "lamp" / "index.html").read_text(encoding="utf-8").partition("</head>")[0])

    def test_a_release_for_two_consoles_is_told_once(self):
        self.assertEqual([one["consoles"] for one in releases.releases(app("lamp", file(), file("switch2")))], [["switch", "switch2"]])

    def test_a_badge_says_what_the_sheet_says(self):
        self.assertEqual(open_data.answer(app(quality=graded("ridge")))[0], "up to date · 4/5")
        self.assertEqual(open_data.answer(app("lamp", file(), file("switch2", "may-crash")))[0], "may crash")
        self.assertEqual(open_data.answer(app("lamp", file("ps5", None)))[0], "listed")
        for drawn in (open_data.badge(app()), open_data.card(app() | {"name": "A <b> & c"})):
            xml.fromstring(drawn)

    def test_no_text_closes_the_facts_for_search_engines(self):
        page = self.sheet(app(summary="</script><b>"))
        facts = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)[1])
        self.assertEqual(facts["@graph"][0]["description"], "</script><b>")
        self.assertNotIn("aggregateRating", facts["@graph"][0])

    def test_its_shared_link_shows_its_picture_or_the_sites(self):
        self.assertIn('<meta property="og:image" content="https://assets.bivouac.boreale.dev/share/lamp.jpg">', self.sheet(app()))
        page = whole.page(self.build(app(), held={"schema": 1, "pictures": {}, "share": []}), "app/lamp/")
        self.assertNotIn("share/lamp.jpg", page)
        self.assertIn('property="og:image"', page)

    def test_the_camp_holds_every_homebrew_of_every_console(self):
        module = [{"id": "4200000000000001", "path": "a.nsp", "kernel": None, "boot": True}]
        inside = {**test_site.Site.INSIDE, "modules": module}
        out = self.build(app("lamp", file(inside=inside), file("switch2")), app("torch", file(inside=inside)))
        found = {console: json.loads((out / "apps" / console / "rows.json").read_text(encoding="utf-8")) for console in ("switch", "switch2")}
        self.assertEqual([one["schema"] for one in found.values()], [1, 1])
        self.assertEqual({console: sorted(one["id"] for one in rows["apps"]) for console, rows in found.items()}, {"switch": ["lamp", "torch"], "switch2": ["lamp"]})
        self.assertEqual(next(one for one in found["switch"]["apps"] if one["id"] == "lamp")["rivals"], ["torch"])

    def test_the_site_says_what_it_weighs(self):
        out = self.build(app(), app("torch"))
        errors, warnings, line = check_site.weight(out)
        self.assertEqual((errors, warnings), ([], []))
        self.assertIn("for 2 homebrews", line)
        with mock.patch.object(check_site, "LIMIT", 10_000):
            self.assertEqual(len(check_site.weight(out)[0]), 1)
        # What 10,000 like these would be, in megabytes and in files, and what a language's own sheets cost.
        self.assertRegex(line, r"with 10000, \d+ MB in \d+ files, of the 1000 MB GitHub Pages takes; room for \d+ more before 95%")
        self.assertIn("13 languages have sheets of their own, ", line)
        with mock.patch.dict(check_site.site_parts.SHARED, {}, clear=True):
            self.assertIn("15 languages have sheets of their own, ", check_site.weight(self.build(app(), app("torch")))[2])

    def test_a_copy_of_the_data_with_more_homebrews(self):
        """grown.py: twins of the real ones, each with its own id, author and repository, that the site is built with."""
        index = {"schema": 1, "date": "2026-12-24", "apps": [app(owner={"id": 7, "login": "example", "kind": "person"}), app("torch", owner={"id": 7, "login": "example", "kind": "person"})]}
        self.assertEqual(grown.grow(index, 5), 3)
        self.assertEqual(len({one["id"] for one in index["apps"]}), 5)
        self.assertEqual(len({one["repository"]["name"] for one in index["apps"]}), 5)
        self.assertEqual({one["owner"]["login"] for one in index["apps"][2:]}, {"example-twin1", "example-twin2"})
        again = {"apps": [app(owner={"id": 7, "login": "example", "kind": "person"}), app("torch", owner={"id": 7, "login": "example", "kind": "person"})]}
        grown.grow(again, 5)
        self.assertEqual([one["id"] for one in again["apps"]], [one["id"] for one in index["apps"]])
        self.assertIn("for 5 homebrews", check_site.weight(self.build(*index["apps"]))[2])

    def test_a_homebrew_too_heavy_is_a_warning(self):
        # An error here would keep the site from being published, with nothing wrong in it.
        out = self.build(*(app(f"lamp-{at}") for at in range(50)))
        with mock.patch.object(check_site, "EACH", 1), mock.patch.object(check_site, "AIM", 0):
            errors, warnings, _ = check_site.weight(out)
        self.assertEqual((errors, len(warnings)), ([], 1))

    def test_the_sitemaps_hold_every_page_in_every_language(self):
        out = self.build(app(), app("torch"))
        index = xml.parse(out / "sitemap.xml").getroot()
        names = [one.text.rsplit("/", 1)[1] for one in index.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
        written = "".join(gzip.decompress((out / name).read_bytes()).decode() for name in names)
        for address in ("app/lamp/", "fr/app/torch/", "ja/apps/switch/"):
            self.assertIn(f"<loc>https://bivouac.example.org/{address}</loc>", written)

    def test_what_a_visitor_typed_is_not_counted(self):
        self.assertIn('data-before-send="borealeSeen"', (self.build(app()) / "camp" / "index.html").read_text(encoding="utf-8"))

    def test_nothing_is_counted_of_a_visitors_own(self):
        out = self.build(app())
        for page in ("camp", "card"):
            self.assertIn('<main id="main" data-audience="private">', (out / page / "index.html").read_text(encoding="utf-8"))
        self.assertIn('<form class="finder own" data-audience="private"', (out / "yours" / "index.html").read_text(encoding="utf-8"))
        self.assertIn('<input type="search" name="q" data-audience="search"', (out / "index.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    sys.exit(unittest.main())
