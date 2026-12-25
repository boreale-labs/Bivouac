"""What other programs read: the light files and their schemas, the feeds, the badges, the camp."""
import json
import re
import sys
import unittest
import xml.etree.ElementTree as xml
from pathlib import Path
from unittest import mock

from tests import test_site
from tests.test_site import LIBRARY, app, file

ROOT = Path(__file__).resolve().parent.parent
if LIBRARY:
    import open_data
    import releases
    import share

ATOM = "{http://www.w3.org/2005/Atom}"
RISK = {"kind": "security", "what": "Its page has <no> password", "protect": "Use it at home", "quote": "There is no password",
        "source": "https://github.com/example/lamp#security", "date": "2026-12-20", "system": {}}


@unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
class OpenData(test_site.Building):
    def data(self, out, path) -> dict:
        return json.loads((out / "api" / "1" / path).read_text(encoding="utf-8"))

    def test_every_file_follows_its_schema(self):
        out = self.build(app(risks=[RISK]), app("torch", file("ps5", None, kind="elf")))
        self.assertEqual(open_data.check(out), [])
        light = self.data(out, "apps.json")
        self.assertEqual(light["schema"], 1)
        self.assertEqual([one["risks"] for one in light["apps"]], [["security"], []])
        self.assertEqual(self.data(out, "versions.json")["versions"], {"lamp@switch": "v2", "torch@ps5": "v2"})
        self.assertEqual(light["apps"][0]["links"]["json"], "https://bivouac.example.org/api/1/app/lamp.json")

    def test_a_homebrews_file_only_moves_with_it(self):
        self.assertNotIn("date", self.data(self.build(app()), "app/lamp.json"))

    def test_its_pictures_have_whole_addresses(self):
        pictures = {"icon": {"file": "pictures/lamp/icon.webp", "source": None, "hue": 10}, "shots": []}
        out = self.build(app(pictures=pictures), pictures=["pictures/lamp/icon.webp"])
        self.assertEqual(self.data(out, "app/lamp.json")["pictures"]["icon"]["file"], "https://bivouac.example.org/pictures/lamp/icon.webp")
        self.assertEqual(self.data(out, "apps.json")["apps"][0]["icon"], "https://bivouac.example.org/pictures/lamp/icon.webp")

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
        self.assertEqual(xml.parse(out / "fr" / "app" / "lamp" / "feed.xml").getroot().get("{http://www.w3.org/XML/1998/namespace}lang"), "fr")

    def test_a_release_for_two_consoles_is_told_once(self):
        self.assertEqual([one["consoles"] for one in releases.releases(app("lamp", file(), file("switch2")))], [["switch", "switch2"]])

    def test_a_badge_says_what_the_sheet_says(self):
        self.assertEqual(open_data.answer(app(quality={"level": "ridge", "rules": []}))[0], "up to date · Ridge")
        self.assertEqual(open_data.answer(app("lamp", file(), file("switch2", "may-crash")))[0], "may crash")
        self.assertEqual(open_data.answer(app("lamp", file("ps5", None)))[0], "listed")
        for drawn in (open_data.badge(app()), open_data.card(app() | {"name": "A <b> & c"})):
            xml.fromstring(drawn)

    def test_no_text_closes_the_facts_for_search_engines(self):
        page = self.sheet(app(summary="</script><b>"))
        facts = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)[1])
        self.assertEqual(facts["@graph"][0]["description"], "</script><b>")
        self.assertNotIn("aggregateRating", facts["@graph"][0])

    def test_without_pillow_a_sheet_shares_the_sites_picture(self):
        with mock.patch.object(share, "Image", None):
            page = self.sheet(app())
        self.assertNotIn("share/lamp.jpg", page)
        self.assertIn('property="og:image"', page)

    def test_the_camp_holds_every_homebrew_of_every_console(self):
        module = [{"id": "4200000000000001", "path": "a.nsp", "kernel": None, "boot": True}]
        inside = {**test_site.Site.INSIDE, "modules": module}
        page = (self.build(app("lamp", file(inside=inside), file("switch2")), app("torch", file(inside=inside))) / "camp" / "index.html").read_text(encoding="utf-8")
        rows = page[page.index('<template id="every">'):]
        self.assertEqual(sorted(re.findall(r'data-key="([^"]+)"', rows)), ["lamp@switch", "lamp@switch2", "torch@switch"])
        self.assertIn('data-rivals="torch@switch"', rows)
        self.assertEqual(page.count('class="pick-one"'), 3)

    def test_what_follows_the_hash_is_not_counted(self):
        self.assertIn('data-exclude-hash="true"', (self.build(app()) / "camp" / "index.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    sys.exit(unittest.main())
