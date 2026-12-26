"""The journal: what counts as a change, how it is kept, and what the site says of it."""
import copy
import json
import re
import unittest
import xml.etree.ElementTree as xml
from unittest import mock

from tests.test_site import LIBRARY, Building, app, file

import atlas
import journal
import quality

if LIBRARY:
    import build_site
    import news_page
    import open_data
    import site_art

ATOM = "{http://www.w3.org/2005/Atom}"
RISK = {"kind": "security", "what": "Its page has no password", "protect": "Use it at home", "quote": "There is no password",
        "source": "https://github.com/example/lamp#security", "date": "2026-12-20", "system": {}}
READ = {"kind": "crash", "what": "Built long ago", "protect": "Look for a newer one", "source": "https://github.com/example/x", "date": "2026-12-20", "read": True}


def one(name="lamp", level="trail", state="active", risks=(), **rules) -> dict:
    return {"id": name, "risks": list(risks), "upkeep": {"state": state},
            "quality": {"level": level, "rules": [{"id": rule, "status": status} for rule, status in rules.items()]}}


class Changes(unittest.TestCase):
    def add(self, before: list, found: list, at="2026-12-20T05:00:00Z", history=None) -> dict:
        return journal.add(history or {"schema": 1, "weeks": []}, {app["id"]: app for app in before}, found, at)

    def kinds(self, *runs) -> list:
        return [change["kind"] for change in self.add(*runs)["changes"]]

    def test_without_a_last_run_nothing_is_new(self):
        done = self.add([], [one()])
        self.assertEqual((done["changes"], done["at"]), ([], "2026-12-20T05:00:00Z"))

    def test_one_that_comes_in_comes_in_once(self):
        first = self.add([one()], [one(), one("torch", risks=[RISK])])
        self.assertEqual([(change["id"], change["kind"]) for change in first["changes"]], [("torch", "arrived")])
        hidden = self.add([one(), one("torch")], [one()], "2026-12-21T05:00:00Z", first | {"weeks": [{"date": "2026-12-20", "apps": {"torch": {}}}]})
        self.assertEqual(hidden["changes"], [])                     # Out of the index, out of the journal.
        self.assertEqual(self.add([one()], [one(), one("torch")], "2026-12-22T05:00:00Z", hidden)["changes"], [])

    def test_a_risk_comes_and_goes(self):
        done = self.add([one()], [one(risks=[RISK])])
        self.assertEqual(done["changes"], [{"at": "2026-12-20T05:00:00Z", "id": "lamp", "kind": "risk", "risk": "security", "date": "2026-12-20"}])
        self.assertEqual(self.kinds([one(risks=[READ])], [one()]), ["cleared"])
        self.assertEqual(self.kinds([one()], [one(risks=[READ])]), ["risk"])

    def test_a_risk_written_again_is_not_a_new_one(self):
        self.assertEqual(self.kinds([one(risks=[RISK])], [one(risks=[{**RISK, "date": "2026-12-24"}])]), [])
        self.assertEqual(self.kinds([one(risks=[RISK])], [one(risks=[RISK, {**RISK, "date": "2026-12-24"}])]), ["risk"])

    def test_an_index_of_before_the_risks_tells_none(self):
        self.assertEqual(self.kinds([{"id": "lamp"}], [one(risks=[RISK])]), [])

    def test_a_project_stops_and_starts_again(self):
        self.assertEqual(self.kinds([one()], [one(state="archived")]), ["left"])
        self.assertEqual(self.kinds([one(state="unmaintained")], [one()]), ["back"])
        for before, now in (("unknown", "unmaintained"), ("unmaintained", "archived"), ("finished", "active")):
            self.assertEqual(self.kinds([one(state=before)], [one(state=now)]), [])

    def test_a_level_moves_for_a_rule_not_for_what_we_learn(self):
        done = self.add([one(notes="missing")], [one(level="ridge", notes="met")])
        self.assertEqual({key: done["changes"][0][key] for key in ("kind", "from", "to", "rules")}, {"kind": "level", "from": "trail", "to": "ridge", "rules": ["notes"]})
        self.assertEqual(self.kinds([one(notes="unknown")], [one(level="ridge", notes="met")]), [])
        with mock.patch.object(quality, "SCALE", 2):                # A stricter scale is our doing.
            self.assertEqual(self.add([one(notes="met", level="ridge")], [one(notes="missing")], history={"weeks": [], "scale": 1})["changes"], [])

    def test_what_is_undone_the_same_day_never_happened(self):
        bad, good = one(risks=[RISK], state="archived", level="ridge", notes="met"), one(notes="missing")
        first = self.add([good], [bad])
        self.assertEqual(len(first["changes"]), 3)
        self.assertEqual(self.add([bad], [good], "2026-12-20T15:00:00Z", first)["changes"], [])
        self.assertEqual(len(self.add([bad], [good], "2026-12-21T05:00:00Z", first)["changes"]), 6)

    def test_a_year_and_unknown_keys_are_kept(self):
        old = {"at": "2025-01-01T00:00:00Z", "id": "lamp", "kind": "left", "state": "archived"}
        done = self.add([one()], [one()], history={"schema": 1, "weeks": [], "later": 3, "changes": [old]})
        self.assertEqual((done["changes"], done["later"]), ([], 3))


class Games(unittest.TestCase):
    LIST = {"schema": 1, "homebrew": {"lamp": {"games": [{"game": "switch/0100000011D90000", "name": "Night", "kind": "tool"}, {"game": "Q42", "name": "Dawn", "kind": "engine"},
                                                         {"game": "Q43", "name": "Dusk", "kind": "poem"}, {"game": "Q1&x=<b>", "name": "No", "kind": "tool"}]}}}

    def add(self, answer, last=None) -> dict:
        lamp = {"id": "lamp"}
        def fetch(url=atlas.LIST):
            if url != atlas.LIST:
                if url.endswith("/Q42.json"):
                    return self.PAGE
                raise OSError("no page")
            if isinstance(answer, Exception):
                raise answer
            return answer
        with mock.patch.object(atlas, "fetch", side_effect=fetch), mock.patch("builtins.print"):
            atlas.add([lamp], last or {})
        return lamp

    PAGE = {"schema": 1, "cover": "https://images.igdb.com/igdb/image/upload/t_cover_big/co1.jpg", "released": "1996-12-31"}

    def test_the_cover_and_year_of_a_game(self):
        dawn, night = self.add(self.LIST)["games"]
        self.assertEqual((dawn["cover"], dawn["year"]), (self.PAGE["cover"], "1996"))
        self.assertNotIn("cover", night)

    def test_a_cover_from_elsewhere_is_left_out(self):
        self.PAGE = {"schema": 1, "cover": "https://example.org/x.jpg", "released": "soon"}
        self.assertFalse({"cover", "year"} & set(self.add(self.LIST)["games"][0]))

    def test_without_the_games_page_the_last_cover_stays(self):
        self.PAGE = {"schema": 2}
        last = {"lamp": {"id": "lamp", "games": [{"game": "Q42", "cover": "kept", "year": "1990"}]}}
        self.assertEqual(self.add(self.LIST, last)["games"][0]["cover"], "kept")

    def test_the_games_atlas_gives(self):
        self.assertEqual([(game["name"], game["url"]) for game in self.add(self.LIST)["games"]],
                         [("Dawn", "https://atlas.boreale.dev/open/?wikidata=Q42"), ("Night", "https://atlas.boreale.dev/open/?switch=0100000011D90000")])

    def test_without_an_answer_the_last_ones_stay(self):
        self.PAGE = {"schema": 2}
        last = {"lamp": {"id": "lamp", "games": [{"game": "Q42"}]}}
        for answer in (OSError("down"), {"schema": 2, "homebrew": {}}, {"schema": 1, "homebrew": {"lamp": {}}}, []):
            self.assertEqual(self.add(answer, copy.deepcopy(last))["games"], [{"game": "Q42"}])
        self.assertNotIn("games", self.add({"schema": 1, "homebrew": {}}, last))


@unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
class Told(Building):
    CHANGES = [{"at": "2026-12-24T05:00:00Z", "id": "torch", "kind": "risk", "risk": "crash", "read": True}, {"at": "2026-12-24T05:00:00Z", "id": "lamp", "kind": "arrived"},
               {"at": "2026-12-23T05:00:00Z", "id": "torch", "kind": "left", "state": "archived"}, {"at": "2026-12-23T05:00:00Z", "id": "torch", "kind": "level", "from": "ridge", "to": "trail", "rules": ["tended"]},
               {"at": "2026-12-22T05:00:00Z", "id": "gone", "kind": "arrived"}, {"at": "2026-12-22T05:00:00Z", "id": "torch", "kind": "danced"},
               {"at": "2026-08-01T05:00:00Z", "id": "lamp", "kind": "back"}]

    def told(self):
        history = {"schema": 1, "at": "2026-12-24T05:00:00Z", "weeks": [], "changes": self.CHANGES}
        read = journal.read
        with mock.patch.object(journal, "read", side_effect=lambda data, index: (data / "history.json").write_text(json.dumps(history), encoding="utf-8") and read(data, index)):
            return self.build(app(risks=[RISK]), app("torch", file("ps5", None, kind="elf"), risks=[READ]))

    def test_the_page_says_the_days_then_the_precautions(self):
        page = (self.told() / "news" / "index.html").read_text(encoding="utf-8")
        self.assertLess(page.index('id="news"'), page.index('id="risks"'))
        risks = page[page.index('id="risks"'):]
        self.assertEqual(re.findall(r'data-id="(\w+)"', risks), ["torch", "lamp"])          # The latest day first.
        self.assertIn("Use it at home.", risks)
        self.assertEqual(re.findall(r'<h3><time datetime="([\d-]+)"', page), ["2026-12-24", "2026-12-23", "2026-12-01"])
        self.assertIn("New in Bivouac: 1", page)
        self.assertIn("No longer maintained", page)

    def test_the_latest_week_is_open_and_the_others_behind_their_dates(self):
        page = (self.told() / "news" / "index.html").read_text(encoding="utf-8")
        before, old = page.split('<details class="week">')
        self.assertIn('datetime="2026-12-23"', before)
        self.assertNotIn('datetime="2026-12-01"', before)
        self.assertIn('datetime="2026-12-01"', old)
        self.assertIn("Noted: ", page[page.index('id="risks"'):])

    def test_an_authors_notes_are_written_once(self):
        notes = [{"kind": "text", "spans": [{"text": "The lamp turns."}]}]
        out = self.build(app("lamp", file(notes_blocks=notes)))
        page = (out / "news" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("The lamp turns.", page)
        self.assertIn('data-notes="lamp"', page)
        self.assertIn("The lamp turns.", json.loads((out / "news" / "notes.json").read_text(encoding="utf-8"))["notes"]["lamp"])

    def test_a_drawing_repeated_is_in_the_page_once(self):
        page = (self.told() / "news" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(page.count('<symbol id="tile-system"'), 1)
        self.assertEqual(page.count(site_art.TILES["system"]), 1)
        self.assertGreater(page.count('<use href="#tile-system"/>'), 2)

    def test_a_busy_day_names_some_and_counts_all(self):
        many = [app(f"lamp-{n}", file()) for n in range(news_page.BULK + 5)] + [app("torch", file("ps5", None, kind="elf"))]
        history = {"schema": 1, "at": "2026-12-24T05:00:00Z", "weeks": [], "changes": [{"at": "2026-12-24T05:00:00Z", "id": one["id"], "kind": "arrived"} for one in many]}
        read = journal.read
        with mock.patch.object(journal, "read", side_effect=lambda data, index: (data / "history.json").write_text(json.dumps(history), encoding="utf-8") and read(data, index)):
            page = (self.build(*many) / "news" / "index.html").read_text(encoding="utf-8")
        came = page[page.index('class="arrivals"'):]
        came = came[:came.index("</details></li></ul></details>")]
        self.assertIn(f"New in Bivouac: {len(many)}<", came)
        self.assertEqual(came.count("data-id="), news_page.ARRIVED + 1)
        self.assertIn('data-id="torch"', came)
        self.assertIn('<details class="wave"><summary>', came)
        self.assertEqual(re.findall(r'<li data-device="(\w+)">', came), ["switch", "ps5"])
        self.assertRegex(came, r'href="[^"]*apps/switch/\?category=\w+"')

    def test_nothing_changed_yet(self):
        page = (self.build(app()) / "news" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn('id="risks"', page)
        self.assertIn('data-id="lamp"', page)

    def test_the_file_for_other_programs(self):
        out = self.told()
        self.assertEqual(open_data.check(out), [])
        told = json.loads((out / "api" / "1" / "changes.json").read_text(encoding="utf-8"))
        self.assertEqual((told["at"], [change["kind"] for change in told["changes"]]), ("2026-12-24T05:00:00Z", ["risk", "arrived", "left", "level"]))

    def test_the_feeds(self):
        out = self.told()
        ids = lambda path: [entry.findtext(f"{ATOM}id").partition("bivouac/")[2] for entry in xml.parse(out / path).getroot().iter(f"{ATOM}entry")]   # noqa: E731
        self.assertEqual(ids("feed.xml")[:4], ["arrived/all/2026-12-24", "torch/risk/2026-12-24/crash", "level/all/2026-12-23", "torch/left/2026-12-23"])
        self.assertEqual([one for one in ids("apps/switch/feed.xml") if "torch" in one or "level" in one], [])

    def test_the_first_games_have_their_cover_and_the_rest_their_name(self):
        games = [{"game": f"Q{n}", "name": f"Game {n}", "kind": "mods", "url": atlas.address(f"Q{n}"), "cover": f"https://images.igdb.com/{n}.jpg"} for n in range(1, 6)]
        top = self.sheet(app(games=games), "fr").split("</section>")[0]
        self.assertEqual(top.count("https://wsrv.nl/?url=https%3A%2F%2Fimages.igdb.com%2F"), 3)
        self.assertIn(">Game 5</a>", top)
        self.assertIn(build_site.texts()["fr"]["game_covers"], top)

    def test_a_sheet_names_its_games(self):
        page = self.sheet(app(games=[{"game": "Q42", "name": "Dawn & <co>", "kind": "engine", "url": atlas.address("Q42")}]), "fr")
        self.assertIn('href="https://atlas.boreale.dev/open/?wikidata=Q42&amp;', page)
        self.assertIn("<strong>Dawn &amp; &lt;co&gt;</strong>", page)
        self.assertIn(f'<h2>{build_site.texts()["fr"]["game_one"]}</h2>', page.split("</section>")[0])          # at the top, nothing to open
        self.assertNotIn("wsrv.nl/?url=", page)
        self.assertNotIn("atlas.boreale.dev/open/", self.sheet(app()))


if __name__ == "__main__":
    unittest.main()
