"""The sky: where its stars go (site/assets/sky-map.js, run by Node.js) and what its page has without a drawing (tools/sky_page.py)."""
import gzip
import json
import re
import shutil
import subprocess
import unittest

from tests.test_site import ROOT, Building, app, file

import sheets

NODE = shutil.which("node")
MAP = ROOT / "site" / "assets" / "sky-map.js"
RUN = """
import { readFileSync } from "node:fs";
const { module, apps, console: on, width, height } = JSON.parse(readFileSync(0));
const { FIGURES, apart, magnitude, map, nearest } = await import(module);
const { groups, places } = map(apps, on, width, height), first = places.findIndex(Boolean);
const see = (at) => places[at] && { ...places[at], r: 1 };
console.log(JSON.stringify({ figures: FIGURES, groups, places, bright: [0, 1, 100, 1e9].map(magnitude),
  moved: apart([{ x: 50, y: 100, w: 80, h: 32 }, { x: 60, y: 110, w: 80, h: 32 }, { x: 300, y: 100, w: 80, h: 32 }, { x: 55, y: 100, w: 80, h: 32 }], 400),
  touched: first < 0 ? null : nearest(apps.length, see, places[first].x + 2, places[first].y, 20) === first, far: nearest(apps.length, see, -500, -500, 20) }));
"""


def star(at: int, category="games", console="switch") -> dict:
    return {"id": f"app{at}", "category": category, "consoles": {console: ""}, "points": 5000 // (at + 1), "downloads": at}


@unittest.skipUnless(NODE, "Node.js is not installed")
class Map(unittest.TestCase):
    def look(self, apps, console="", width=390, height=700) -> dict:
        asked = json.dumps({"module": MAP.as_uri(), "apps": apps, "console": console, "width": width, "height": height})
        ran = subprocess.run([NODE, "--input-type=module", "-e", RUN], input=asked, capture_output=True, text=True, check=False)
        self.assertEqual(ran.returncode, 0, ran.stderr)
        return json.loads(ran.stdout)

    def test_each_need_has_its_figure(self):
        figures = self.look([star(0)])["figures"]
        self.assertEqual(set(figures), set(sheets.CATEGORIES))
        for key, figure in figures.items():
            self.assertTrue(all(abs(at) <= 1 for point in figure["at"] for at in point), key)
            self.assertEqual({at for line in figure["lines"] for at in line}, set(range(len(figure["at"]))), key)

    def test_every_star_is_on_the_screen_whatever_its_shape(self):
        kinds = sorted(sheets.CATEGORIES)
        many = [star(at, kinds[(at * at) % len(kinds)]) for at in range(900)]
        for width, height in ((320, 560), (390, 700), (1600, 700)):
            for place in self.look(many, width=width, height=height)["places"]:
                self.assertTrue(-12 <= place["x"] <= width + 12 and -12 <= place["y"] <= height + 12, (width, place))

    def test_the_same_sky_each_time_and_the_most_popular_on_the_figure(self):
        many = [star(at) for at in range(40)]
        one, two = self.look(many), self.look(list(reversed(many)))
        self.assertEqual(one["places"], list(reversed(two["places"])))
        self.assertEqual(one["groups"][0]["stars"][0], 0)
        self.assertTrue(one["places"][0]["main"])
        self.assertFalse(one["places"][39]["main"])

    def test_a_device_has_its_own_homebrews(self):
        found = self.look([star(0), star(1, "saves", "ps5"), star(2, "saves")], "ps5")
        self.assertEqual([bool(place) for place in found["places"]], [False, True, False])
        self.assertEqual([group["key"] for group in found["groups"]], ["saves"])

    def test_nothing_at_all_and_a_need_without_a_figure(self):
        self.assertEqual(self.look([])["groups"], [])
        self.assertTrue(self.look([star(0, "gardening")])["places"][0])

    def test_no_name_covers_another(self):
        # The third is clear of the others and stays; the others are moved off one another, up or down.
        moved = self.look([star(0)])["moved"]
        self.assertEqual((moved[0], moved[2]), (100, 100))
        self.assertTrue(all(abs(a - b) >= 32 for a, b in ((moved[0], moved[1]), (moved[0], moved[3]), (moved[1], moved[3]))), moved)

    def test_a_finger_finds_the_nearest_and_nothing_far_away(self):
        found = self.look([star(at) for at in range(3)])
        self.assertEqual((found["touched"], found["far"]), (True, -1))
        self.assertEqual(found["bright"], sorted(found["bright"]))
        self.assertEqual((found["bright"][0], found["bright"][-1]), (0, 1))


class Page(Building):
    def test_without_a_drawing_it_has_each_devices_list(self):
        out = self.build(app(), app("torch", file("ps4", "unknown", kind="pkg", opened=False)))
        page = (out / "fr" / "sky" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r'<a href="\.\./apps/(\w+)/"><span>', page), ["switch", "ps4"])
        self.assertEqual(re.findall(r'name="console" value="(\w*)"', page), ["", "switch", "ps4"])
        self.assertIn("sky/", (out / "apps" / "index.html").read_text(encoding="utf-8"))
        self.assertIn("/sky/", gzip.decompress((out / "sitemap-1.xml.gz").read_bytes()).decode())

    def test_its_stars_are_what_the_search_reads(self):
        lamp = app(popularity={"points": 70, "share": 1.0, "recent": 1, "rising": 0})
        lamp["repository"]["stars"] = 9
        out = self.build(lamp, app("torch"))
        self.assertEqual({one[0]: one[13] for one in json.loads((out / "search" / "index.json").read_text(encoding="utf-8"))["apps"]}, {"lamp": 70, "torch": 0})


if __name__ == "__main__":
    unittest.main()
