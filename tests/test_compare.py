"""The page that puts homebrews side by side: what sets them apart (site/assets/compare-facts.js, run by Node.js), the
ways that lead to it (tools/compare_page.py) and the links to it (tools/check_site.py)."""
import gzip
import html
import json
import re
import shutil
import subprocess
import unittest

from tests.test_site import LIBRARY, ROOT, Building, app, file

NODE = shutil.which("node")
FACTS = ROOT / "site" / "assets" / "compare-facts.js"
RUN = """
import { readFileSync } from "node:fs";
const { module, hashes, apps, console: on, marked } = JSON.parse(readFileSync(0));
const { MOST, asked, address, facts, apart, between } = await import(module);
const all = apps.map((app) => facts(app, on, marked)).filter(Boolean);
console.log(JSON.stringify({
  most: MOST, asked: hashes.map((hash) => asked(hash, ["switch", "ps5"])), back: hashes.map((hash) => { const { console, ids } = asked(hash, ["switch", "ps5"]); return address(console, ids); }),
  facts: all.map(({ status, ...rest }) => ({ ...rest, guarded: status("guarded") })),
  apart: apart(all).map(({ key, best, unknown }) => [key, best.map(({ id }) => id), unknown.map(({ id }) => id)]),
  between: between(all).map(({ kind, one, other }) => [kind, one.id, other.id]),
}));
"""

LEVELS = ("valley", "trail", "ridge", "summit")


def rated(name, level="trail", risks=(), reach=None, state="active", rules=(), files=None, grade=None, **more) -> dict:
    """A homebrew as api/1/ has it, all of it known unless said."""
    touches = {"touches": {"reach": reach, "changes": [{"what": "saves"}] if reach == "data" else []}} if reach else {}
    return app(name, *(files or [file()]), quality={"level": level, "grade": grade or LEVELS.index(level) + 2, "rules": list(rules)}, risks=[{"kind": kind, "what": "It breaks"} for kind in risks],
               upkeep={"state": state, "crashes": False}, **touches, **more)


@unittest.skipUnless(NODE, "Node.js is not installed")
class Facts(unittest.TestCase):
    def look(self, *apps, hashes=(), console="switch", marked=True) -> dict:
        asked = {"module": FACTS.as_uri(), "hashes": list(hashes), "apps": list(apps), "console": console, "marked": marked}
        ran = subprocess.run([NODE, "--input-type=module", "-e", RUN], input=json.dumps(asked), capture_output=True, text=True, check=False)
        self.assertEqual(ran.returncode, 0, ran.stderr)
        return json.loads(ran.stdout)

    def apart(self, *apps, **more) -> dict:
        return {key: (best, unknown) for key, best, unknown in self.look(*apps, **more)["apart"]}

    def test_the_address(self):
        found = self.look(hashes=["#switch=lamp,torch", "#wii=lamp&ps5=torch,lamp,torch,moth,kite", "#switch=<b>,../x,lamp", "", "#top", "#switch="])
        self.assertEqual(found["back"], ["#switch=lamp,torch", "#ps5=torch,lamp,moth", "#switch=lamp", "", "", ""])
        self.assertEqual(found["asked"][3], {"console": "", "ids": []})

    def test_the_order_is_what_it_changes_first(self):
        found = self.look(rated("lamp", "ridge", reach="files", files=[file(size=100)]),
                          rated("torch", "valley", ["crash"], "data", "unmaintained", files=[file(status="may-crash", size=200)]))
        self.assertEqual([key for key, *_ in found["apart"]], ["reach", "level", "upkeep", "system", "size"])
        self.assertEqual({tuple(best) for _, best, _ in found["apart"]}, {("lamp",)})

    def test_a_documented_risk_sets_nobody_behind_and_what_goes_deep_does(self):
        self.assertEqual(self.apart(rated("lamp", risks=["brick", "crash"]), rated("torch")), {})
        self.assertEqual(self.apart(rated("lamp", reach="storage"), rated("torch", deep=["start"]))["reach"], (["lamp"], []))

    def test_what_is_the_same_sets_nothing_apart(self):
        self.assertEqual(self.apart(rated("lamp"), rated("torch")), {})
        self.assertNotIn("size", self.apart(rated("lamp", files=[file(size=1000)]), rated("torch", files=[file(size=1090)])))
        self.assertIn("size", self.apart(rated("lamp", files=[file(size=1000)]), rated("torch", files=[file(size=1200)])))

    def test_unknown_is_told_and_counts_for_nobody(self):
        """docs/rules.md: a page says what the file says, never more."""
        known, other, unread = rated("lamp", reach="files"), rated("torch", reach="data"), rated("moth")
        self.assertEqual(self.apart(known, other, unread)["reach"], (["lamp"], ["moth"]))
        self.assertNotIn("reach", self.apart(known, unread))
        bare = app("bare")
        self.assertEqual(self.apart(bare, rated("torch", "summit", ["brick"])), {})
        (facts,) = self.look(bare)["facts"]
        for key in ("risks", "changes", "reach", "level", "state", "changed", "answers", "background", "unpacked", "features", "languages", "downloads"):
            self.assertIsNone(facts[key], key)
        self.assertEqual(facts["guarded"], "unknown")

    def test_a_grade_with_an_unknown_answer_may_be_higher(self):
        def stopped(*statuses):
            return [{"id": f"rule{at}", "level": "ridge", "area": "openness", "weight": 1, "status": status} for at, status in enumerate(statuses)]
        found = self.apart(rated("lamp", "ridge"), rated("torch", rules=stopped("met", "unknown")), rated("moth", rules=stopped("missing", "unknown")))
        self.assertEqual(found["level"], (["lamp"], ["torch", "moth"]))

    def test_finished_is_not_abandoned(self):
        self.assertEqual(self.apart(rated("lamp", state="finished"), rated("torch", state="archived"), rated("moth"))["upkeep"], (["lamp", "moth"], []))

    def test_answers_and_the_background(self):
        (facts,) = self.look(rated("lamp", rules=[{"id": "answers", "level": "summit", "status": "met", "value": "19/23"}],
                                   files=[file(inside={"modules": [{"id": "4200000000000ABC", "boot": True}], "unpacked": 9})]))["facts"]
        self.assertEqual((facts["answers"], facts["background"], facts["unpacked"]), ({"given": 19, "asked": 23}, "boot", 9))

    def test_a_console_without_marks_and_one_it_is_not_for(self):
        found = self.look(rated("lamp", files=[file("ps5", kind="elf")]), rated("torch"), console="ps5", marked=False)["facts"]
        self.assertEqual([(one["id"], one["system"], one["kind"], one["background"]) for one in found], [("lamp", None, "elf", None)])

    def test_what_stands_between_two(self):
        clash = {"links": {"conflicts": [{"id": "torch", "same_module": True}]}}
        after = {"links": {"replacements": [{"id": "lamp", "how": "successor"}, {"id": "torch", "how": "alternative"}]}}
        found = self.look(rated("lamp", **clash), rated("torch", links={"conflicts": [{"id": "lamp", "same_module": True}]}), rated("moth", **after))
        self.assertEqual(found["between"], [["clash", "lamp", "torch"], ["after", "moth", "lamp"]])


@unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
class Page(Building):
    def test_a_sheet_leads_there_alone(self):
        import compare_page
        lamp, torch, moth = rated("lamp"), rated("torch"), rated("moth", files=[file("wii")])
        way = compare_page.start(lamp, {"apps": [lamp, torch, moth]}, "../../", {"cmp_do": "Compare"})
        self.assertIn('href="../../compare/#switch=lamp"', way)
        self.assertEqual("", compare_page.start(moth, {"apps": [lamp, torch, moth]}, "", {"cmp_do": "Compare"}))

    def test_the_page_in_every_language(self):
        import build_site
        import compare_page
        out = self.build(rated("lamp"), rated("torch"))
        for language in build_site.CODES:
            page = (out / ("" if language == "en-US" else language.lower()) / "compare" / "index.html").read_text(encoding="utf-8")
            words = json.loads(html.unescape(re.search(r'data-words="([^"]*)"', page)[1]))
            self.assertLessEqual(set(compare_page.WORDS), set(words))
            self.assertNotIn("{{", page)
            # The names are in the address, never in the title the audience counter gets.
            self.assertNotIn("Lamp", page)
        self.assertIn("/compare/</loc>", gzip.decompress((out / "sitemap-1.xml.gz").read_bytes()).decode())

    def test_each_text_the_page_asks_for_is_given(self):
        import compare_page
        script = (ROOT / "site" / "assets" / "compare.js").read_text(encoding="utf-8")
        asked = set(re.findall(r"\bwords\.([a-z_]+)", script)) - {"json"}
        given = set(compare_page.WORDS) | {"risk_crash"}
        self.assertEqual(asked - given, set())

    def test_the_same_most_on_each_side(self):
        import compare_page
        for name in ("compare-facts.js", "choose.js"):
            self.assertIn(f"MOST = {compare_page.MOST};", (ROOT / "site" / "assets" / name).read_text(encoding="utf-8"), name)

    def test_a_link_leads_to_the_console_with_the_most(self):
        import compare_page
        both = app("lamp", file(), file("ps5"))
        others = [app("torch", file("ps5")), app("moth", file("ps5")), app("kite"), app("wren", file("ps5"))]
        self.assertEqual(compare_page.way(both, others), "compare/#ps5=lamp,torch,moth")
        self.assertEqual(compare_page.way(app("lamp"), others), "compare/#switch=lamp,kite")
        self.assertEqual(compare_page.way(app("lamp"), others[:2]), "")

    def test_the_check_knows_a_comparison_from_a_missing_part(self):
        import check_site
        out = self.build(app("lamp"), app("torch"))
        wrong = "app/lamp/index.html: ../../compare/#switch=lamp,{}: #switch=lamp,{} is not on compare/index.html"
        right, gone, other = wrong.format("torch", "torch"), wrong.format("moth", "moth"), "how/index.html: #nope is not on how/index.html"
        self.assertEqual(check_site.misled(out, [right, gone, other]), [gone, other])


if __name__ == "__main__":
    unittest.main()
