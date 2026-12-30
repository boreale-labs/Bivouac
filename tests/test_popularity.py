"""How followed a homebrew is: what counts, what does not, and what the site says of it."""
import datetime
import unittest
from unittest import mock

from tests import test_site
from tests.test_site import app

import popularity

TODAY = datetime.date(2026, 12, 25)


def repository(*assets, stars=100, **more) -> dict:
    return {"stargazerCount": stars, "releases": {"nodes": [None, {"tagName": "v2", "publishedAt": "2026-12-01T00:00:00Z", "isPrerelease": False, "isDraft": False,
            "releaseAssets": {"nodes": [None, *({"name": name, "downloadCount": many} for name, many in assets)]}}]}, **more}


def add(facts: dict, days=None, before=None, today=TODAY, downloads=0) -> dict:
    one = {"id": "lamp", "repository": {"stars": facts["stargazerCount"]}, "life": {"downloads": downloads, "releases": []}}
    popularity.add(one, facts, ["lamp-*.nro"], days, before, today)
    return one


class Counting(unittest.TestCase):
    def test_a_project_for_computers_too_counts_in_proportion(self):
        for name in ("lamp-win64.zip", "Lamp.AppImage", "lamp-dreamcast.7z", "lamp_android.apk", "lamp-macos.tar.gz"):
            self.assertEqual(popularity.share(repository(("lamp-1.nro", 10), (name, 90)), ["lamp-*.nro"]), .1, name)
        for name in ("lamp-sd.zip", "lamp-1.nro.sha256", "darwinia.ovl", "windowed.nro", "lamp-ps5.elf", "lamp-3ds.7z", "lamp.cia", "lamp-wii.7z", "lamp-psp.7z", "lamp-xbox.7z", "lamp.xex", "lamp.pbp", "lamp.wuhb", "linux-1gb.elf"):
            self.assertEqual(popularity.share(repository(("lamp-1.nro", 10), (name, 90)), ["lamp-*.nro"]), 1, name)

    def test_robots_alone_make_nothing_popular(self):
        self.assertEqual(add(repository(("lamp-1.nro", 9000), stars=0))["popularity"]["points"], 0)
        self.assertEqual(add(repository(("lamp-1.nro", 90000)))["popularity"]["points"], 200)
        self.assertEqual(add(repository(("lamp-1.nro", 1000)))["popularity"]["points"], 110)

    def test_an_archived_project_comes_after(self):
        one = {"repository": {"stars": 100, "archived": True}}
        self.assertEqual(popularity.points(one, 1, {}, datetime.date(2026, 12, 30))["points"], 25)

    def test_new_stars_count_more_and_follow_the_days(self):
        days = [0] * 26 + [20, 10]
        first = add(repository(("lamp-1.nro", 0)), days)
        self.assertEqual((first["popularity"]["recent"], first["popularity"]["points"]), (30, 100 + 9 * 30))
        later = add(repository(("lamp-1.nro", 0), stars=104), before=first, today=TODAY + datetime.timedelta(days=3))
        self.assertEqual((later["popularity"]["recent"], later["popularity"]["read"]), (34, "2026-12-25"))
        gone = add(repository(("lamp-1.nro", 0), stars=104), before=first, today=TODAY + datetime.timedelta(days=27))
        self.assertEqual(gone["popularity"]["recent"], 14)
        self.assertIsNone(add(repository(), before=first, today=TODAY + datetime.timedelta(days=28))["popularity"]["recent"])

    def test_today_s_stars_are_enough_between_two_readings(self):
        one = add(repository(("lamp-1.nro", 0), ("lamp.exe", 0)), [0] * 26 + [20, 10])
        self.assertEqual((one["popularity"]["recent"], one["popularity"]["points"]), (30, 100 + 9 * 30))
        one["repository"]["stars"] = 106
        popularity.again(one, TODAY + datetime.timedelta(days=2))
        self.assertEqual(one["popularity"], {"points": 106 + 9 * 36, "share": 1, "recent": 36, "rising": one["popularity"]["rising"], "read": "2026-12-25", "stars": 100, "days": [0] * 26 + [20, 10]})
        self.assertGreater(one["popularity"]["rising"], 3)
        bare = {"repository": {"stars": 3}}
        popularity.again(bare, TODAY)                              # Never read: nothing to say yet.
        self.assertNotIn("popularity", bare)

    def test_a_small_new_one_rises_above_a_large_old_one(self):
        small, large = (add(repository(stars=stars), [0] * 27 + [many])["popularity"]["rising"] for stars, many in ((40, 30), (20000, 300)))
        self.assertGreater(small, large)
        self.assertEqual(add(repository(stars=4), [0] * 27 + [4])["popularity"]["rising"], 0)

    def test_the_last_downloads_are_todays(self):
        one = {"id": "lamp", "repository": {"stars": 1}, "life": {"downloads": 7, "releases": [
            {"version": "v1", "date": "2026-01-01", "prerelease": False, "downloads": 7}, {"version": "v2", "date": "2026-12-01", "prerelease": False, "downloads": None}]}}
        popularity.add(one, repository(("lamp-1.nro", 5), ("lamp-2.nro", 6), ("lamp.exe", 99)), ["lamp-*.nro"], None, None, TODAY)
        self.assertEqual((one["life"]["downloads"], [point["downloads"] for point in one["life"]["releases"]]), (18, [7, 11]))


class Asking(unittest.TestCase):
    def setUp(self):                    # Whatever the other tests left of the allowance.
        patch = mock.patch.object(popularity, "room", return_value=True)
        patch.start()
        self.addCleanup(patch.stop)

    def test_the_days_end_today(self):
        sunday = int(datetime.datetime(2026, 12, 20, tzinfo=datetime.UTC).timestamp())
        with mock.patch.object(popularity, "ask", return_value=[{"week": sunday, "total": 6, "days": [1, 0, 0, 0, 2, 3, 0]}, {"week": sunday - 604800, "total": 1, "days": [0] * 6 + [1]}]):
            self.assertEqual(popularity.read(["someone/lamp"], TODAY), {"someone/lamp": [0] * 21 + [1, 1, 0, 0, 0, 2, 3]})
        with mock.patch.object(popularity, "ask", side_effect=OSError):
            self.assertEqual(popularity.read(["someone/lamp"], TODAY), {})
        with mock.patch.object(popularity, "room", return_value=False), mock.patch.object(popularity, "ask") as ask:
            self.assertEqual(popularity.read(["someone/lamp"], TODAY), {})
            ask.assert_not_called()

    def test_a_slow_answer_does_not_hold_the_run(self):
        with mock.patch.object(popularity, "ask", return_value=[]) as ask, mock.patch.object(popularity.time, "monotonic", side_effect=[0, 0, 200, 301]):
            self.assertEqual(len(popularity.read(["someone/a", "someone/b", "someone/c"], TODAY)), 2)
        self.assertEqual(ask.call_count, 2)

    def test_those_never_asked_come_first_and_the_smallest_never(self):
        sheets = [{"id": name, "repository": {"name": f"someone/{name}"}} for name in ("old", "today", "big", "mid", "tiny", "gone")]
        facts = {f"someone/{name}": {"stargazerCount": many} for name, many in (("old", 900), ("today", 900), ("big", 90), ("mid", 9), ("tiny", 4))} | {"someone/gone": None}
        last = {"old": {"popularity": {"read": "2026-12-20"}}, "today": {"popularity": {"read": "2026-12-25"}}}
        self.assertEqual(popularity.due(sheets, facts, last, TODAY), ["someone/big", "someone/mid", "someone/old"])


@unittest.skipUnless(test_site.LIBRARY, "library/boreale-site is not checked out")
class Shown(test_site.Building):
    def known(self, name: str, points: int, rising=0.0, share=1, **more) -> dict:
        one = app(name, life={**test_site.Site.LIFE, "downloads": 1000}, popularity={"points": points, "share": share, "recent": 12, "rising": rising}, **more)
        one["repository"]["stars"] = 50
        return one

    def test_the_most_popular_first_and_what_rises_above(self):
        many = [self.known("small", 1, 9.0), self.known("large", 900, 1.0), self.known("opens", 5, 20.0, unlocks=True), self.known("ends", 4, 20.0, upkeep={"state": "archived", "crashes": False}), app("quiet")]
        page = (self.build(*many) / "apps" / "switch" / "index.html").read_text(encoding="utf-8")
        shelf = page.split('class="starts rising"')[1].split("</section>", 1)[0]
        self.assertEqual([shelf.count(f"app/{name}/") for name in ("small", "large", "opens", "ends", "quiet")], [1, 1, 0, 0, 0])
        self.assertLess(shelf.index("app/small/"), shelf.index("app/large/"))
        self.assertLess(page.index('data-id="large"'), page.index('data-id="opens"'))

    def test_a_place_is_only_told_near_the_top(self):
        many = [self.known(f"lamp-{at}", 100 - at, share=.02) for at in range(8)]
        out = self.build(*many)
        first, last = (test_site.whole.page(out, f"app/lamp-{at}/", "en-US") for at in (1, 5))
        self.assertIn("<dt>Place on Switch</dt><dd>2\u00a0/\u00a08</dd>", first)
        self.assertNotIn("Place on", last)
        self.assertIn("About 2% of its downloads", last)
        self.assertNotIn('id="popularity"', self.sheet(app()))


if __name__ == "__main__":
    unittest.main()
