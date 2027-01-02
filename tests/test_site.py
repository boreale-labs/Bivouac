"""The site, built from a small index: what a sheet claims, where it sends, and what it does without."""
import gzip
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import source  # noqa: E402
from tests.builders import graded  # noqa: E402

LIBRARY = (ROOT / "library" / "boreale-site" / "boreale_site").is_dir()
if LIBRARY:
    import build_site
    import check_site
    import devices
    import finds
    import once
    import whole


def file(console="switch", status="up-to-date", **more) -> dict:
    return {"console": console, "name": "lamp.nro", "url": f"https://github.com/example/lamp/releases/download/v2/{console}.nro",
            "page": "https://github.com/example/lamp/releases/tag/v2", "version": "v2", "date": "2026-12-01", "prerelease": False,
            "size": 2_500_000, "sha256": "ab" * 32, "digest_published": True, "status": status,
            "programs": [{"path": "lamp.nro", "mark": "current"}], **more}


def app(name="lamp", *files, **more) -> dict:
    return {"id": name, "name": name.title(), "category": "system", "summary": "Lights the <lamp>",
            "repository": {"id": 1, "name": f"example/{name}", "url": f"https://github.com/example/{name}", "license": "MIT",
                           "pushed": "2026-12-02", "archived": False}, "files": list(files) or [file()], **more}


@unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
class Building(unittest.TestCase):
    def build(self, *apps, pictures=(), held=None, **more) -> Path:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        data, out = Path(folder.name) / "data", Path(folder.name) / "out"
        data.mkdir()
        (data / "index.json").write_text(json.dumps({"schema": 1, "date": "2026-12-24", "apps": list(apps), **more}), encoding="utf-8")
        for path in pictures:
            (data / path).parent.mkdir(parents=True, exist_ok=True)
            (data / path).write_bytes(b"webp")
        with mock.patch.dict(os.environ, {"SITE_OFFLINE": "1", "SITE_URL": "https://bivouac.example.org/"}):
            build_site.build(out, build_site.read(data), data, held=held)
        return out

    def sheet(self, one: dict, language="en-US") -> str:
        """The whole of it, as a browser puts it together."""
        return whole.page(self.build(one), f"app/{one['id']}/", language)


@unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
class Site(Building):
    def test_every_page_in_every_language(self):
        out = self.build(app(), app("torch"))
        self.assertEqual(len(list(out.rglob("app/*/index.html"))), 2 * (len(build_site.CODES) - len(build_site.SHARED)))
        self.assertTrue((out / "fr" / "apps" / "index.html").exists())
        self.assertTrue((out / "favicon.ico").exists())

    def test_the_site_is_a_source_apps_read(self):
        out = self.build(app(), app("torch"))
        done = source.Check(str(out / "api" / "1")).run()
        self.assertEqual(done.wrong, [])
        entry = json.loads((out / "api" / "1" / "source.json").read_text(encoding="utf-8"))
        self.assertEqual(len(entry["languages"]), len(build_site.CODES) - 1)
        self.assertEqual(entry["home"], "https://bivouac.example.org/")

    def test_a_sheet_of_the_first_index_has_no_notes(self):
        page = self.sheet(app())
        self.assertIn("Its author's notes are on the release page.", page)
        self.assertIn('href="https://github.com/example/lamp/releases/tag/v2"', page)

    def test_notes_are_text(self):
        def block(kind, *spans, **more):
            return {"kind": kind, "spans": [{"text": words, **({"style": style} if style else {})} for words, style in spans], **more}

        page = self.sheet(app("lamp", file(notes_blocks=[
            block("title", ("New", None)), block("text", ("Fixed <b>it</b> ", None), ("<i>now</i>", "strong"), ("x", "script")),
            block("point", ("One", None)), block("point", ("--a <b>", "code")), block("step", ("Two", None), number=2)])))
        self.assertIn('<p class="notes-title">New</p><p>Fixed &lt;b&gt;it&lt;/b&gt; <strong>&lt;i&gt;now&lt;/i&gt;</strong>x</p>'
                      '<ul><li>One</li><li><code>--a &lt;b&gt;</code></li></ul><ol><li value="2">Two</li></ol>', page)

    def test_where_to_begin_puts_no_author_aside_for_a_risk_it_documents(self):
        life = {"downloads": 5000, "releases": [], "created": "2025-01-01", "languages": [], "people": 1, "commits_year": 1, "forks": 0, "origin": None}
        ridge = graded("ridge")
        risk = lambda kind: [{**self.RISK, "kind": kind}]   # noqa: E731

        def saver(name, *files, downloads=5000, **more):
            return app(name, *files, **{"category": "saves", "purposes": ["save-manager"], "quality": ridge, "life": {**life, "downloads": downloads}, **more})
        out = self.build(saver("calm"), saver("loved", downloads=9000), saver("risky", downloads=90000, risks=risk("security")),
                         saver("brick", risks=risk("brick")), saver("opener", unlocks=True), saver("old", file(status="may-crash")), saver("left", upkeep={"state": "unmaintained", "crashes": False}),
                         saver("new", downloads=10), saver("dwarf", downloads=3000), saver("low", quality=graded("valley")), saver("editor", purposes=["save-editor"]),
                         saver("aside", downloads=70000, purposes=["save-editor", "save-manager"]),      # That comes second for it.
                         *(saver(name, category="media", purposes=["video-player"], downloads=many) for name, many in (("film", 300000), ("clip", 6000))))
        page = (out / "apps" / "switch" / "index.html").read_text(encoding="utf-8")
        shelf = re.search(r'<section class="starts".*?</section>', page, re.S)[0]
        self.assertEqual(re.findall(r'app/([a-z]+)/"', shelf), ["risky", "loved", "brick", "film"])
        self.assertEqual(re.findall(r'<li class="app" data-id="([a-z]+)"', page)[:2], ["film", "risky"])      # The list: the most downloaded first.
        # No need whose only answer is hardly used, and no shelf for a single need.
        few = self.build(saver("calm"), saver("loved"), saver("film", category="media", purposes=["video-player"]))
        self.assertNotIn('class="starts"', (few / "apps" / "switch" / "index.html").read_text(encoding="utf-8"))
        self.assertNotIn('class="starts"', (self.build(app()) / "apps" / "switch" / "index.html").read_text(encoding="utf-8"))

    def test_a_list_can_leave_out_what_another_model_needs(self):
        def xbox(name: str, **more) -> dict:
            return app(name, file("xboxone", None, kind="msix", **more))
        said_so = {"name": "series", "how": "only", "source": "Series consoles <only>."}
        out = self.build(xbox("lamp"), xbox("torch", model=said_so), xbox("candle", model={**said_so, "how": "made"}))
        page = (out / "apps" / "xboxone" / "index.html").read_text(encoding="utf-8")
        choices = re.search(r'<select name="model">.*?</select>', page)[0]
        self.assertEqual(re.findall(r'value="([^"]*)">([^<]*)', choices), [("", "All"), ("one", "For Xbox One"), ("made-series", "Made for Xbox Series")])
        facts = {one["id"]: (one.get("model"), one.get("only")) for one in whole.read(out / "apps" / "xboxone" / "rows.json")["apps"]}
        self.assertEqual(facts, {"lamp": (None, None), "torch": ("series", True), "candle": ("series", None)})
        sheet = (out / "app" / "torch" / "index.html").read_text(encoding="utf-8")
        self.assertIn("<b>Xbox Series only</b>", sheet)
        self.assertIn("“Series consoles &lt;only&gt;.”", sheet)
        self.assertNotIn('name="model"', (self.build(xbox("lamp")) / "apps" / "xboxone" / "index.html").read_text(encoding="utf-8"))

    def test_a_list_can_keep_only_what_asks_for_a_game_s_files(self):
        port = app("port", category="games", warns=["game"])
        out = self.build(port, app("engine", category="games", warns=["borrowed"], needs="The files of the game"), app())
        page = (out / "apps" / "switch" / "index.html").read_text(encoding="utf-8")
        self.assertIn('name="asks" value="game"', page)
        rows = whole.read(out / "apps" / "switch" / "rows.json")["apps"]
        self.assertEqual({row["id"]: row.get("asks", False) for row in rows}, {"port": True, "engine": True, "lamp": False})
        self.assertNotIn('name="asks"', (self.build(app()) / "apps" / "switch" / "index.html").read_text(encoding="utf-8"))

    def test_a_list_starts_with_homebrews_then_says_where_to_begin(self):
        many = [app(f"app{at}", category="saves" if at % 2 else "media", purposes=["save-manager" if at % 2 else "video-player"], quality=graded("ridge"),
                    life={**self.LIFE, "downloads": 9000 - at}) for at in range(12)]
        page = (self.build(*many) / "apps" / "switch" / "index.html").read_text(encoding="utf-8")
        rows = re.search(r'<ul class="apps showcase" data-begin="(\d+)">(.*)', page, re.S)
        before = rows[2].split('<li class="apps-break">')[0]
        self.assertEqual(before.count('<li class="app"'), int(rows[1]))
        self.assertLess(page.index('class="filters-bar"'), page.index('<li class="app"'))

    def test_authors_find_their_sheet_and_the_forms(self):
        out = self.build(app())
        page = (out / "yours" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(whole.read(out / "apps" / "repositories.json"), {"schema": 1, "apps": {"example/lamp": ["lamp", "Lamp"]}})
        for template in ("propose", "correct", "withdraw"):
            self.assertIn(f'<a class="button" href="https://github.com/boreale-labs/Bivouac/issues/new?template={template}.yml"', page)

    def test_removal_requests_have_their_page_and_are_led_to(self):
        out = self.build(app())
        page = (out / "takedown" / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="https://github.com/boreale-labs/Bivouac/issues/new?template=withdraw.yml"', page)
        self.assertIn('id="wrong"', page)
        self.assertIn('takedown/', (out / "yours" / "index.html").read_text(encoding="utf-8"))
        footer = page.split('<footer class="footer">')[1]
        self.assertEqual(footer.count('takedown/"'), 1)
        self.assertIn('takedown/', self.sheet(app()))

    def test_the_top_is_one_card_then_captures_and_what_it_does(self):
        page = self.sheet(app(features=["Shines"]))
        order = [page.index(mark) for mark in ('class="sheet-what"', 'class="sheet-get"', 'class="sheet-media', 'id="does"', '<main id="main">')]
        self.assertEqual(order, sorted(order))
        self.assertIn('<p class="no-shot">', page)

    def test_text_of_the_index_is_escaped(self):
        self.assertIn("Lights the &lt;lamp&gt;", self.sheet(app()))

    def test_a_summary_with_no_translation_is_marked_english(self):
        self.assertIn('<span lang="en">Lights the &lt;lamp&gt;</span>', self.sheet(app(), "fr"))

    def test_may_crash_is_said_as_read_not_tried(self):
        page = self.sheet(app("lamp", file(status="may-crash")))
        self.assertIn("May crash", page)
        self.assertRegex(page, r"Read in the file itself on .*, not tried on a device\.")

    def rated(self, name="lamp", level="ridge", risks=(), **touches) -> dict:
        said = {"license": {"value": "MIT", "source": "https://github.com/example/lamp"}, "guarded": {"status": "unknown"}}
        quality = graded(level)
        quality["rules"] = [rule | said.get(rule["id"], {}) for rule in quality["rules"]]
        return app(name, quality=quality, risks=list(risks), reviewed="2026-12-24", **({"touches": touches} if touches else {}))

    RISK = {"kind": "security", "what": "Its page has <no> password", "protect": "Use it at home", "quote": "There is no password",
            "source": "https://github.com/example/lamp#security", "date": "2026-12-20", "system": {"max": "21.0.0"}}

    DOWNLOAD = 'class="button primary" href="https://github.com/example/lamp/releases/download/'

    def before(self, page: str) -> str:
        """What the sheet says before the download, which it does come before."""
        at = page.index('<div class="before">')
        self.assertLess(at, page.index(self.DOWNLOAD))
        return page[at:page.index("</ul></div>", at)]

    def test_a_risk_comes_before_the_download_whatever_the_level(self):
        told = self.before(self.sheet(self.rated(level="summit", risks=[self.RISK])))
        for words in ("<summary>", "Its page has &lt;no&gt; password", "Use it at home", "There is no password", "2026-12-20"):
            self.assertIn(words, told)
        self.assertNotIn('<div class="before">', self.sheet(self.rated()))
        self.assertIn("ban", self.before(self.sheet(self.rated() | {"unlocks": True})))

    def test_no_ban_where_no_online_service_is_left(self):
        one = self.rated() | {"unlocks": True, "warns": ["copies"]}
        self.assertIn("banned", self.before(self.sheet(one)))
        old = one | {"files": [file | {"console": "ps2", "kind": "ee"} for file in one["files"]]}
        told = self.before(self.sheet(old))
        self.assertIn("A mistake can stop it from starting.", told)
        self.assertIn("Use only the copies you made of games you own.", told)
        self.assertNotIn("ban", told)

    def test_what_it_does_is_told_whether_or_not_its_author_does(self):
        changes = {"read": "a" * 40, "changes": [{"what": "system", "where": "a.c#L1", "source": "https://github.com/example/lamp/blob/main/a.c#L1"}], "reach": "storage"}
        silent = self.rated() | {"touches": changes}
        brick = {**self.RISK, "kind": "brick", "what": "It can stop the console"}
        bare, said = (self.before(self.sheet(one)) for one in (silent, silent | {"risks": [brick]}))
        title = re.search(r"<summary>.*?</summary>", bare, re.S)[0]
        self.assertIn(title, said)
        self.assertEqual((bare.count("<summary>"), said.count("<summary>")), (1, 1))      # What its author adds is inside the same line.
        self.assertIn("It can stop the console", said)

    def test_an_open_door_is_told_once_with_its_proof(self):
        door = {"read": "a" * 40, "listens": {"how": "open", "where": "src/web.c#L3"}}
        told = self.before(self.sheet(self.rated() | {"touches": door}))
        self.assertIn(f"/blob/{'a' * 40}/src/web.c#L3", told)
        self.assertNotIn("src/web.c", self.before(self.sheet(self.rated(risks=[self.RISK]) | {"touches": door})))

    def test_a_warning_comes_before_the_download(self):
        page = self.sheet(self.rated() | {"warns": ["copies", "later"]})
        self.assertLess(page.index('<div class="before">'), page.index(self.DOWNLOAD))
        self.assertIn("It runs game files", page)
        self.assertEqual(self.before(page).count("<summary>"), 1)       # A kind of a newer index is not shown.

    def test_a_card_marks_what_goes_deep_and_not_who_documents(self):
        out = self.build(self.rated(risks=[self.RISK]), self.rated("moth", "valley") | {"unlocks": True})
        page = (out / "apps" / "switch" / "index.html").read_text(encoding="utf-8")
        lamp, moth = (next(row for row in page.split("<li") if f"app/{name}/" in row) for name in ("lamp", "moth"))
        self.assertNotIn('class="deep"', lamp)
        self.assertNotIn("password", lamp)
        self.assertIn('class="deep"', moth)
        facts = {one["id"]: one for one in whole.read(out / "apps" / "switch" / "rows.json")["apps"]}
        self.assertEqual((facts["lamp"]["level"], facts["lamp"]["grade"], facts["lamp"]["depth"] < 10, facts["moth"]["depth"] >= 10), (2, 4, True, True))
        self.assertIn('name="does"', page)
        self.assertIn('value="level"', page)

    def test_what_we_do_not_know_is_said_as_ours(self):
        page = self.sheet(self.rated())
        self.assertIn("Not known", page)
        self.assertIn("Not known yet. That is not a bad sign.", page)

    def test_a_backup_comes_first_when_it_goes_that_deep(self):
        change = {"what": "titles", "where": "a.c#L1", "source": "https://github.com/example/lamp/blob/abc/a.c#L1"}
        self.assertIn("(NAND)", self.sheet(self.rated(read="abc", changes=[change], reach="storage")))
        self.assertNotIn('class="backup"', self.sheet(self.rated(read="abc", changes=[], reach="files")))

    def test_an_index_older_than_the_scale_shows_nothing_of_it(self):
        out = self.build(app())
        page = whole.page(out, "app/lamp/")
        self.assertNotIn('id="quality"', page)
        self.assertNotIn('id="changes"', page)
        self.assertNotIn('name="level"', (out / "apps" / "switch" / "index.html").read_text(encoding="utf-8"))

    def test_what_takes_its_place_comes_before_the_rest(self):
        old = app("lamp", upkeep={"state": "archived", "crashes": False}, links={"replacements": [
            {"id": "torch", "how": "successor", "quote": "Use <Torch>", "source": "https://github.com/example/lamp/issues/1"}, {"id": "gone", "how": "fork"}, {"name": "Sun", "how": "later"}]})
        out = self.build(old, app("torch"))
        page = whole.page(out, "app/lamp/")
        block = page[page.index('class="instead"'):].split("</section>")[0]
        self.assertIn('/app/torch/"', block)
        self.assertIn("Use &lt;Torch&gt;", block)
        self.assertEqual(block.count("<li>"), 1)
        self.assertNotIn('class="instead"', whole.page(out, "app/torch/"))
        self.assertNotIn("left-too", block)

    def test_a_fork_and_its_original_lead_to_each_other(self):
        proof = {"adds": "Keeps <its> settings", "quote": "It keeps them", "source": "https://github.com/example/torch/issues/1"}
        out = self.build(app("lamp", links={"forks": [{"id": "torch", **proof}, {"id": "gone", **proof}]}), app("torch", links={"fork_of": [{"id": "lamp", **proof}]}))
        page = whole.page(out, "app/lamp/")
        block = page.split('id="forks"')[1].split("</section>")[0]
        self.assertIn('/app/torch/"', block)
        self.assertIn("Keeps &lt;its&gt; settings", block)
        self.assertEqual(block.count("<li>"), 1)
        page = whole.page(out, "app/torch/")
        self.assertRegex(page, r'class="fork-of"><strong>Fork of <a href="[^"]*app/lamp/">Lamp</a></strong> <span>Keeps &lt;its&gt; settings</span>')
        self.assertNotIn('id="forks"', page)

    def test_what_takes_its_place_may_have_ended_too(self):
        links = {"replacements": [{"id": "torch", "how": "successor", "source": "https://github.com/example/lamp"}]}
        out = self.build(app("lamp", upkeep={"state": "archived", "crashes": False}, links=links), app("torch", upkeep={"state": "archived", "crashes": False}))
        for language, words in (("en-US", "Its author has archived it too."), ("fr", "Son auteur l'a archivé lui aussi.")):
            block = whole.page(out, "app/lamp/", language).split('class="instead"')[1].split("</section>")[0]
            self.assertIn(words, block.replace("&#x27;", "'"))
        rows = {one["id"]: one for one in whole.read(out / "apps" / "switch" / "rows.json")["apps"]}
        self.assertEqual((rows["lamp"]["after"], rows["lamp"]["too"]), ("Torch", True))
        self.assertIn('class="left"', rows["lamp"]["row"])

    def test_the_way_to_the_content_passes_over_no_risk(self):
        page = self.sheet(self.rated(risks=[self.RISK]))
        self.assertIn('class="skip" href="#opening"', page)
        self.assertLess(page.index('id="opening"'), page.index('<div class="before">'))
        self.assertIn('aria-labelledby="opening-title"', page)
        self.assertEqual(page.count('id="opening-title"'), 1)

    def test_the_files_facts_are_all_there_to_open(self):
        block = self.sheet(app()).split('<details class="leaf" id="file">')[1].split('<details class="leaf"')[0]
        self.assertIn('<span class="gist">2.4\u00a0MB</span>', block)
        self.assertIn("ab" * 32, block)

    def test_each_part_is_a_line_that_opens_after_the_risks(self):
        page = self.sheet(self.rated(risks=[self.RISK]))
        parts = re.findall(r'<details class="leaf" id="([\w-]+)"( open)?><summary><h2>[^<]+</h2>', page)
        self.assertLess(page.index('<div class="before">'), page.index('<details class="leaf"'))
        self.assertGreater(len(parts), 3)
        for one, opened in parts:
            self.assertEqual(page.count(f'id="{one}"'), 1, one)
            self.assertFalse(opened, one)

    def test_the_notes_are_open_where_the_sheet_shows_nothing_else(self):
        noted = file(notes_blocks=[{"kind": "text", "spans": [{"text": "Brighter"}]}])
        self.assertIn('id="notes" open>', self.sheet(app("lamp", noted)))
        self.assertIn('id="notes">', self.sheet(app("lamp", noted, features=["Shines"])))
        self.assertIn('id="notes">', self.sheet(app()))

    def test_the_file_says_how_it_is_opened(self):
        inside = lambda *paths: {**self.INSIDE, "places": [{"path": path, "size": 1} for path in paths]}   # noqa: E731
        for one, words in ((file(), "the switch folder"), (file(name="lamp.ovl"), "switch/.overlays"),
                           (file(name="lamp.zip", inside=inside("switch/lamp/", "README.md")), "at the root of the SD card"),
                           (file("ps5", None, kind="elf"), "sent to the console over the network")):
            self.assertRegex(self.sheet(app("lamp", one)), rf'<p class="opens">[^<]*{re.escape(words)}')
        # An archive that does not say where its files go, and one nobody has read.
        for one in (file(name="lamp.zip", inside=inside("switch/lamp/", "lamp/")), file(name="lamp.zip")):
            self.assertNotIn('class="opens"', self.sheet(app("lamp", one)))

    def test_the_download_at_hand_goes_through_what_to_know_first(self):
        hand = lambda one: whole.read(self.build(one) / "app/lamp/sheet.json.gz")["top"]["hand"]    # noqa: E731
        self.assertIn('href="https://github.com/example/lamp/releases/download/v2/switch.nro"', hand(app()))
        self.assertIn('href="#opening"', hand(app(warns=["game"])))
        self.assertIn('href="#opening"', hand(app("lamp", file(), file("ps5", None, kind="elf"))))

    def test_a_sheet_has_its_neighbours_in_the_sky(self):
        points = lambda many: {"popularity": {"points": many, "share": 1}}     # noqa: E731
        stars = [app(f"star{at}", **points(100 - at)) for at in range(9)]
        for one in stars:
            one["repository"]["stars"] = 5
        out = self.build(*stars, app("other", category="games"))
        block = whole.page(out, "app/star4/").split('id="near"')[1].split("</section>")[0]
        self.assertEqual(re.findall(r'<li class="low-\d"[^>]*>.*?<span>(\w+)</span>', block, re.S), [f"Star{at}" for at in range(1, 8)])
        self.assertEqual(block.count('aria-current="page"'), 1)
        self.assertIn('sky/?console=switch&amp;category=system#star4"', block)
        self.assertNotIn('id="near"', whole.page(out, "app/other/"))

    def test_the_card_page_asks_for_nothing_by_itself(self):
        page = (self.build(app()) / "card" / "index.html").read_text(encoding="utf-8")
        for path in ("known.json", "icons-", "rows.json", "versions.json"):
            self.assertNotRegex(page, rf'<link[^>]*{re.escape(path)}')
        script = (ROOT / "site" / "assets" / "card.js").read_text(encoding="utf-8")
        calls = [line for line in script.splitlines() if re.match(r"(load|prepare)\(\)", line)]
        self.assertEqual(calls, [])             # Only inside what answers a press or a card held over the page.

    def test_the_consoles_of_one_project_are_a_switch(self):
        out = self.build(app("four", file("ps4", None, kind="pkg"), links={"versions": [{"id": "five"}]}), app("five", file("ps5", None, kind="elf")))
        page = whole.page(out, "app/four/")
        self.assertRegex(page, r'versions-pick[^>]*><a href="[^"]*app/four/" aria-current="page">PS4</a><a href="[^"]*app/five/">PS5</a>')

    def test_what_it_needs_is_named_once_enough(self):
        page = self.sheet(app(links={"needs": [{"any": [{"name": "Loader"}, {"name": "Other", "url": "https://github.com/example/other"}], "quote": "Needs it", "source": "https://github.com/example/lamp/issues/2"}]}))
        self.assertRegex(page, r'<span class="named">Loader</span> <span class="or">or</span> <a href="https://github.com/example/other"')

    def test_an_author_has_a_page(self):
        port = app("port", links={"port_of": [{"name": "Game"}]})
        out = self.build(app(authors=[{"login": "Friend"}]), port)
        page = whole.page(out, "author/example/")
        self.assertLess(page.index('id="own"'), page.index('id="others"'))
        # Of a single homebrew, its sheet says it all: the name leads to the account.
        self.assertFalse((out / "author/friend").exists())
        self.assertIn('href="https://github.com/Friend"', whole.page(out, "app/lamp/"))
        self.assertIn('href="../../author/example/"', whole.page(out, "app/lamp/"))
        out = self.build(app(authors=[{"login": "Friend"}]), app("torch", authors=[{"login": "Friend"}]))
        self.assertIn('id="shared"', whole.page(out, "author/friend/"))
        page = (out / "authors/index.html").read_text(encoding="utf-8")
        self.assertIn('author/example/"', page)
        self.assertRegex(page, r'<li data-find="Lamp Torch"><a href="[^"]*author/friend/">Friend</a>')    # Found by what they made too.

    def test_the_authors_of_one_device(self):
        out = self.build(app(authors=[{"login": "Friend"}]), app("torch", file("switch2")), app("candle"))
        page = (out / "authors/index.html").read_text(encoding="utf-8")
        # The devices, as everywhere, and where what is for each of them is.
        self.assertIn('<div class="by-letter" data-facts="../authors/">', page)
        self.assertRegex(page, r'<input type="radio" name="console" value="" checked>.*<input type="radio" name="console" value="switch2">')
        # How many each has for it, those they had a hand in too; and the cards of those with several.
        switch = json.loads((out / "authors/switch.json").read_text(encoding="utf-8"))
        self.assertEqual((switch["schema"], switch["authors"]), (1, {"example": 2, "friend": 1}))
        self.assertRegex(switch["cards"], r'^<li><a href="[^"]*author/example/">.*</li>$')
        self.assertEqual(switch["cards"].count("<li>"), 1)
        other = json.loads((out / "authors/switch2.json").read_text(encoding="utf-8"))
        self.assertEqual((other["authors"], other["cards"]), ({"example": 1}, ""))
        # A console's names have the field alone.
        self.assertNotIn('name="console"', (out / "apps/switch/all/index.html").read_text(encoding="utf-8"))

    def test_an_author_s_homebrews_can_be_put_in_a_list_s_orders(self):
        out = self.build(app(), app("torch"), app("candle"), app("wick", authors=[{"login": "Friend"}]), app("match", authors=[{"login": "Friend"}]))
        page = whole.page(out, "author/example/")
        self.assertRegex(page, r'<form class="author-sort"><label class="sort"><span>Sort</span><select name="sort"><option value="">[^<]+</option><option value="popularity">Most popular</option>'
                               r'<option value="date">Latest release</option><option value="name">Name</option></select></label></form><ul class="apps">')
        self.assertEqual(page.count('class="author-sort"'), 1)
        self.assertIn('data-points="0"', page)
        # With a few, there is nothing to sort.
        self.assertNotIn("author-sort", whole.page(out, "author/friend/"))


    def test_what_is_written_once_reads_as_each_language_would_write_it(self):
        lamp = app("lamp", file(inside=self.INSIDE, notes_blocks=[{"kind": "text", "spans": [{"text": "50 % \x91of\x94 {n}"}]}]), file("switch2", "may-crash"), life=self.LIFE, authors=[{"login": "Friend"}],
                   **{key: value for key, value in self.rated(risks=[self.RISK], read="abc", reach="storage", changes=[]).items() if key in ("quality", "risks", "reviewed", "touches")})
        out = self.build(lamp, app("torch"))
        shown = build_site.read(out.parent / "data")
        catalogs = build_site.texts()
        for language in build_site.CODES:
            words, said = whole.read(out / build_site.folder(language) / "words.json"), whole.read(out / build_site.folder(language) / "texts.json")["said"]
            for one in shown["apps"]:
                there = build_site.sheet_page.rest(one, shown, language, catalogs[language], "HOME/" + build_site.folder(language))
                every = build_site.sheet_page.rest(one, shown, once.EVERY, once.Words(catalogs["en-US"]), once.HOME)
                for part, written in there.items():
                    with self.subTest(language=language, app=one["id"], part=part):
                        got = once.told(every[part], words, said, "HOME/" + build_site.folder(language), "HOME/")
                        self.assertEqual(got, written)
        self.assertNotIn("\x91", (out / "app" / "lamp" / "index.html").read_text(encoding="utf-8"))

    def test_a_slim_page_reads_without_a_script(self):
        out = self.build(app(features=["Shines"]), app("torch"))
        for path, words in (("app/lamp/", ("Lights the", "Shines", "releases/download/v2/", "example/lamp")), ("author/example/", ("Lights the", "app/lamp/", "app/torch/"))):
            for language in ("", "fr/"):
                page = (out / language / path / "index.html").read_text(encoding="utf-8")
                for one in ("<h1", 'rel="canonical"', 'property="og:description"', *words):
                    self.assertIn(one, page)
        # Its grade and what to know before the download are in the page itself.
        page = (self.build(self.rated(risks=[self.RISK])) / "fr" / "app" / "lamp" / "index.html").read_text(encoding="utf-8")
        self.assertLess(page.index('class="own-level"'), page.index('<div class="before">'))
        self.assertLess(page.index('<div class="before">'), page.index("releases/download/v2/"))
        # What those like it do comes in the page's language.
        self.assertIn('<span lang="en">Lights the &lt;lamp&gt;</span>', whole.read(out / "app/lamp/sheet.json.gz")["said"]["torch"]["fr"])
        self.assertEqual(whole.read(out / "app/lamp/sheet.json.gz")["said"]["torch"].keys(), {build_site.html_lang(code) for code in build_site.CODES if code != "en-US"})

    def test_a_page_as_long_as_the_index_never_stops_the_site(self):
        long, own = "fr/authors/index.html: 834 KB loaded at once (23 files", "how/index.html: 834 KB loaded at once (23 files"
        self.assertEqual(check_site.longer([long, own]), ([own], [long]))
        mates = "fr/companions/index.html: 767 KB loaded at once (24 files and the page), above the budget of 700 KB"
        self.assertEqual(check_site.longer([long, mates]), ([], [long, mates]))
        self.assertEqual(check_site.longer([long, mates], strict=True), ([mates], [long]))      # Before a merge.

    def test_a_list_has_its_first_rows_and_the_way_to_the_others(self):
        many = [app(f"lamp-{at}") for at in range(build_site.FIRST + 2)]
        out = self.build(*many)
        page = (out / "fr" / "apps" / "switch" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(page.count('<li class="app"'), build_site.FIRST)
        self.assertIn(f'data-total="{len(many)}"', page)
        self.assertIn('apps/switch/all/"', page)
        self.assertEqual(len(re.findall(r'href="[^"]*app/lamp-\d+/"', (out / "fr" / "apps" / "switch" / "all" / "index.html").read_text(encoding="utf-8"))), len(many))
        self.assertEqual(len(whole.read(out / "apps" / "switch" / "rows.json")["apps"]), len(many))
        self.assertIn('<p class="more-of" hidden>', (self.build(app()) / "apps" / "switch" / "index.html").read_text(encoding="utf-8"))

    def test_the_scale_has_its_page(self):
        page = (self.build(self.rated()) / "quality" / "index.html").read_text(encoding="utf-8")
        for words in ("Basic", "Fair", "Good", "Very good", "Excellent", "5 out of 5", "2 points", "1 point", "Not counted in the grade", "Acts on the system", "docs/quality.md"):
            self.assertIn(words, page)
        self.assertEqual(page.count("<h1"), 1)

    def test_the_best_grade_comes_first_and_each_camp_says_how_many(self):
        page = (self.build(self.rated()) / "quality" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r'<li class="grade-(\d)">', page), ["5", "4", "3", "2", "1", "0"])
        # One mountain for the console: how many are at each of its five camps.
        self.assertEqual(re.findall(r'<text class="many" [^>]*>(\d+)</text>', page), ["0", "0", "0", "1", "0"])

    def test_an_archived_homebrew_keeps_its_address_and_offers_no_file(self):
        entry = {"id": "torch", "name": "Torch", "summary": "Lights the way", "category": "system", "purposes": [], "consoles": ["switch"],
                 "repository": {"name": "example/torch", "url": "https://github.com/example/torch"}, "reason": "gone", "since": "2026-12-20"}
        out = self.build(app(), archived=[entry])
        page = (out / "app" / "torch" / "index.html").read_text(encoding="utf-8")
        self.assertIn("Its repository is no longer on GitHub.", page)
        self.assertNotIn("releases/download", page)
        self.assertIn('app/torch/"', (out / "archive" / "index.html").read_text(encoding="utf-8"))
        self.assertNotIn("Torch", (out / "apps" / "switch" / "index.html").read_text(encoding="utf-8"))

    def test_an_archived_homebrew_still_shows_what_was_read_of_it(self):
        kept = app(id="torch", name="Torch", features=["Shines in the dark"], docs="https://github.com/example/torch/wiki")
        entry = {"id": "torch", "name": "Torch", "summary": "Lights the way", "category": "system", "purposes": [], "consoles": ["switch"],
                 "repository": kept["repository"], "reason": "gone", "since": "2026-12-20", "kept": kept}
        page = (self.build(app(), archived=[entry]) / "app" / "torch" / "index.html").read_text(encoding="utf-8")
        self.assertIn("Shines in the dark", page)
        self.assertIn(kept["files"][0]["sha256"], page)
        self.assertNotIn("releases/download", page)
        self.assertNotIn("torch/wiki", page)

    def test_an_archived_homebrew_says_where_else_to_look(self):
        entry = {"id": "torch", "name": "Torch", "summary": "Lights the way", "category": "system", "purposes": [], "consoles": ["switch"],
                 "repository": {"name": "example/torch", "url": "https://github.com/example/torch"}, "reason": "gone", "since": "2026-12-20",
                 "archives": [{"name": "Software Heritage", "url": "https://archive.softwareheritage.org/x"}],
                 "copy": {"name": "someone/torch", "url": "https://github.com/someone/torch"}}
        near = app(category="system", repository={**app()["repository"], "stars": 3})
        page = (self.build(near, archived=[entry]) / "app" / "torch" / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="https://archive.softwareheritage.org/x" rel="noreferrer"', page)
        self.assertIn('href="https://github.com/someone/torch" rel="noreferrer"', page)
        self.assertIn("Others of the same kind", page)

    def test_each_mark_of_the_real_sheet_leads_to_its_words(self):
        page = (self.build(self.rated()) / "how" / "index.html").read_text(encoding="utf-8")
        for name in ("words", "quality", "station", "rules", "camp", "steps", "data"):          # Addresses given elsewhere.
            self.assertEqual(page.count(f' id="{name}"'), 1, name)
        for name in re.findall(r'<li><a href="#([\w-]+)"', page):
            self.assertIn(f'<details class="leaf" id="{name}"', page)

    @unittest.skipUnless(shutil.which("node"), "Node.js is not there")
    def test_the_old_feed_of_a_homebrew_leads_to_its_sheet(self):
        """lost.js, as the page runs it: the address of a feed that is gone goes to the sheet, in its language, and no other does."""
        run = ("const went = []; globalThis.sessionStorage = { setItem() {} }; globalThis.document = { currentScript: { dataset: { shared: 'fr-ca=fr es-419=es' } }, documentElement: { removeAttribute: (name) => went.push(name) } };"
               "globalThis.location = { pathname: process.argv[2], search: process.argv[3] ?? '', hash: '', replace: (where) => went.push(where) };"
               "(0, eval)(require('node:fs').readFileSync(process.argv[1], 'utf8')); console.log(JSON.stringify(went));")
        went = lambda path, *more: json.loads(subprocess.run(["node", "-e", run, str(ROOT / "site" / "assets" / "lost.js"), path, *more], capture_output=True, text=True, check=True).stdout)   # noqa: E731
        self.assertEqual(went("/app/lamp/feed.xml"), ["data-lost", "/app/lamp/"])
        self.assertEqual(went("/Bivouac/fr/app/lamp/feed.xml"), ["data-lost", "/Bivouac/fr/app/lamp/"])
        for path in ("/feed.xml", "/apps/switch/feed.xml", "/app/lamp/", "/app/lamp/sheet.json.gz"):
            self.assertEqual(went(path), [], path)
        # A variant with no sheets of its own: the address in its folder leads to its closest language's, once.
        self.assertEqual(went("/fr-ca/app/lamp/"), ["data-lost", "/fr/app/lamp/"])
        self.assertEqual(went("/Bivouac/es-419/author/example/index.html", "?sort=date"), ["data-lost", "/Bivouac/es/author/example/index.html?sort=date"])
        self.assertEqual(went("/fr-ca/app/lamp/feed.xml"), ["data-lost", "/fr/app/lamp/"])
        for path in ("/fr/app/lamp/", "/pt-br/app/lamp/", "/fr-ca/apps/switch/", "/fr-ca/app/", "/fr-ca/authors/", "/fr-ca/app/lamp/sheet.json.gz"):
            self.assertEqual(went(path), [], path)
        # The build tells it which variants read which language: its setting, and nothing written twice.
        self.assertIn('<script src="/assets/lost.js" data-shared="fr-ca=fr es-419=es"></script>', (self.build(app()) / "404.html").read_text(encoding="utf-8"))

    @unittest.skipUnless(shutil.which("node"), "Node.js is not there")
    def test_the_old_addresses_of_the_plugins_lead_to_the_steam_deck(self):
        run = ("const went = []; globalThis.sessionStorage = { setItem() {} }; globalThis.document = { currentScript: { dataset: {} }, documentElement: { removeAttribute() {} } };"
               "globalThis.location = { pathname: process.argv[2], search: '', hash: process.argv[3] ?? '', replace: (where) => went.push(where) };"
               "(0, eval)(require('node:fs').readFileSync(process.argv[1], 'utf8')); console.log(JSON.stringify(went));")
        went = lambda path, *more: json.loads(subprocess.run(["node", "-e", run, str(ROOT / "site" / "assets" / "lost.js"), path, *more], capture_output=True, text=True, check=True).stdout)   # noqa: E731
        self.assertEqual(went("/companions/deck/"), ["/apps/deck/"])
        self.assertEqual(went("/fr/companions/deck/system/"), ["/fr/apps/deck/?category=system"])
        self.assertEqual(went("/fr/companions/deck/system/", "#css-loader"), ["/fr/app/css-loader/"])
        self.assertEqual(went("/companions/deck/system/index.html", "#nimbus"), ["/app/nimbus-deck/"])
        self.assertEqual(went("/companions/ps5/"), [])

    def test_a_plugin_of_the_steam_deck_says_what_it_needs(self):
        stored = {"console": "deck", "page": "https://github.com/example/lamp", "version": "1.0.0", "date": "2026-12-01", "prerelease": False,
                  "status": None, "programs": [], "digest_published": False, "opened": False}
        for one in (app("lamp", file("deck", None), root=True), app("lamp", stored, store=True)):
            page = self.sheet(one, "fr")
            self.assertIn("Decky Loader", page)
        self.assertNotIn("/releases/download/", self.sheet(app("lamp", stored, store=True), "fr"))

    def test_how_many_languages_have_sheets_is_one_setting(self):
        """SHARED alone says which variants read their closest language's sheets: none, those of today, or all three."""
        self.assertEqual(set(build_site.VARIANTS), set(build_site.CLOSEST))
        self.assertEqual(dict(build_site.SHARED), {"fr-CA": "fr", "es-419": "es"})          # Changing it is a choice: say so here too.
        said = {code: {"Lights the <lamp>": f"A lamp, {code}"} for code in build_site.CODES}
        for shared in ({}, {"pt-BR": "pt"}, {"fr-CA": "fr", "es-419": "es", "pt-BR": "pt"}):
            with mock.patch.dict(build_site.SHARED, shared, clear=True), mock.patch.object(build_site, "summaries", return_value=said):
                out = self.build(app(), app("torch"))
                self.assertEqual(len(list(out.rglob("app/*/index.html"))), 2 * (len(build_site.CODES) - len(shared)), shared)
                told = " ".join(f"{build_site.folder(code)[:-1]}={build_site.folder(near)[:-1]}" for code, near in shared.items())
                self.assertIn(f'lost.js" data-shared="{told}"></script>', (out / "404.html").read_text(encoding="utf-8"))
                self.assertEqual(sorted(whole.read(out / "app/lamp/sheet.json.gz").get("near", {})), sorted(build_site.html_lang(code) for code in shared))
                for code, near in build_site.CLOSEST.items():
                    own, read = build_site.folder(code), build_site.folder(near)
                    self.assertEqual((out / own / "app/lamp/index.html").exists(), code not in shared, (code, shared))
                    self.assertEqual(f'"near":{{"folder":"{own}"' in (out / read / "frame.js").read_text(encoding="utf-8"), code in shared, (code, shared))
                    page = whole.page(out, "app/lamp/", code)
                    self.assertIn(f'<html lang="{build_site.html_lang(code)}"', page)
                    self.assertIn(f"A lamp, {code}", page)
                self.assertEqual(check_site.together(out, build_site.site_of("https://bivouac.example.org/")), [], shared)
        # A whole language read in another's pages is not something the site does: the build says so and stops.
        for shared in ({"nl": "en-US"}, {"fr-CA": "es"}):
            with mock.patch.dict(build_site.SHARED, shared, clear=True), self.assertRaises(SystemExit) as stopped:
                self.build(app())
            self.assertIn(next(iter(shared)), str(stopped.exception.code))

    def test_a_variant_reads_the_sheets_of_its_closest_language(self):
        """fr-CA and es-419 have no sheets and no authors' pages: their lists, their feeds and the search engines lead to
        those of fr and es, which say what the variant says otherwise, in its own menus."""
        said = {code: {"Lights the <lamp>": f"A lamp, {code}"} for code in build_site.CODES}
        with mock.patch.object(build_site, "summaries", return_value=said):
            out = self.build(app(), app("torch"))
        for code, near in build_site.SHARED.items():
            own, read = build_site.folder(code), build_site.folder(near)
            self.assertFalse((out / own / "app").exists() or (out / own / "author").exists(), code)
            # Its own pages, in its own words, lead to the sheets it reads; nothing leads to one it has not.
            for path in ("index.html", "apps/switch/index.html", "apps/switch/all/index.html", "news/index.html", "feed.xml", "apps/switch/feed.xml"):
                page = (out / own / path).read_text(encoding="utf-8")
                self.assertIn(f"{read}app/lamp/", page, f"{own}{path}")
                self.assertNotIn(f"{own}app/", page, f"{own}{path}")
            self.assertIn(f'href="../../../{read}app/lamp/"', (out / own / "apps/switch/index.html").read_text(encoding="utf-8"))
            self.assertIn(f'data-sheets="../../../{read}"', (out / own / "apps/switch/index.html").read_text(encoding="utf-8"))
            # For search engines and lang.js: the variant's language is answered by the sheet it reads, which is no page of its own.
            address = f'hreflang="{build_site.html_lang(code)}" href="https://bivouac.example.org/{read}app/lamp/"'
            self.assertIn(f"<link rel=\"alternate\" {address}>", (out / "app/lamp/index.html").read_text(encoding="utf-8"))
            maps = "".join(gzip.decompress(path.read_bytes()).decode() for path in out.glob("sitemap-*.xml.gz"))
            self.assertIn(f"<xhtml:link rel=\"alternate\" {address}/>", maps)
            self.assertNotIn(f"{own}app/", maps)
            self.assertNotIn(f"{own}author/", maps)
            self.assertIn(f"<loc>https://bivouac.example.org/{own}apps/switch/</loc>", maps)
            # The sheet read says what the variant says otherwise, and frame.js puts the variant's menus around it.
            words = whole.read(out / "app/lamp/sheet.json.gz")["near"][build_site.html_lang(code)]
            self.assertEqual(words[f"A lamp, {near}"], f"A lamp, {code}")
            frame, frame_read = ((out / folder / "frame.js").read_text(encoding="utf-8") for folder in (own, read))
            self.assertIn(f'"sheets":"{read}"', frame)
            self.assertIn(f'"near":{{"folder":"{own}"', frame_read)
            self.assertIn(f'href=\\"@root@{read}@path@\\" data-lang=\\"{own[:-1]}\\"', frame)
            self.assertNotIn(f"@root@{own}@path@", frame + frame_read)
            page = whole.page(out, "app/lamp/", code)
            self.assertIn(f'<html lang="{build_site.html_lang(code)}"', page)
            self.assertIn(f"A lamp, {code}", page)
            self.assertNotIn(f"A lamp, {near}<", page)
            self.assertIn(f'href="../../../{own}apps/"', page)
            self.assertNotIn('href="../../apps/', page)
        # Brazil's Portuguese has its own.
        self.assertTrue((out / "pt-br/app/lamp/index.html").exists())
        self.assertNotIn("near", json.loads((out / "pt/frame.js").read_text(encoding="utf-8").split("const own = ")[1].split(";\n")[0]))

    @unittest.skipUnless(shutil.which("node"), "Node.js is not there")
    def test_the_frame_of_a_language_gives_way_to_its_variant(self):
        """frame.js, as a sheet runs it the first time: who chose the variant, or whose browser asks for it with nothing chosen, has the variant's."""
        out = self.build(app())
        run = ("const [file, chosen, tags] = process.argv.slice(1); const wrote = []; const body = { dataset: {} };"
               "globalThis.localStorage = { getItem: () => chosen || null }; Object.defineProperty(globalThis, 'navigator', { value: { languages: tags.split(',') } });"
               "globalThis.location = { pathname: '/fr/app/lamp/', href: 'https://bivouac.example.org/fr/app/lamp/' };"
               "globalThis.document = { body, documentElement: { classList: { add() {} } }, head: { insertAdjacentHTML() {} }, write: (html) => wrote.push(html),"
               " currentScript: { getAttribute: () => '../../frame.js', insertAdjacentHTML() {} } };"
               "globalThis.fetch = () => new Promise(() => {}); globalThis.window = globalThis;"
               "(0, eval)(require('node:fs').readFileSync(file, 'utf8')); console.log(JSON.stringify([wrote, body.dataset.near, body.dataset.sheets ?? null]));")
        went = lambda language, chosen, tags: json.loads(subprocess.run(["node", "-e", run, str(out / language / "frame.js"), chosen, tags], capture_output=True, text=True, check=True).stdout)   # noqa: E731
        variant = [['<script src="../../../fr-ca/frame.js"></script>'], "fr-ca/", None]
        self.assertEqual(went("fr", "", "fr-CA,en"), variant)
        self.assertEqual(went("fr", "fr-ca", "fr-FR"), variant)
        self.assertEqual(went("fr", "", "en-CA,fr-CA"), variant)
        for chosen, tags in (("", "fr-FR,fr-CA"), ("", "fr"), ("fr", "fr-CA"), ("de", "fr-CA"), ("", "en-US"), ("es-419", "fr-FR")):
            self.assertEqual(went("fr", chosen, tags), [[], "", "../../"], (chosen, tags))
        self.assertEqual(went("es", "", "es-MX")[1], "es-419/")
        self.assertEqual(went("es", "", "es-419")[1], "es-419/")
        for tags in ("es-ES", "es", "pt-BR"):
            self.assertEqual(went("es", "", tags)[1], "", tags)
        # Brazil's Portuguese has its own sheets: Portugal's frame gives way to nothing.
        self.assertEqual(went("pt", "pt-br", "pt-BR"), [[], None, "../../"])

    def test_two_pages_not_made_alike_exchange_nothing(self):
        page = lambda inside: f"<html><head><title>Lamp</title></head><body><main>{inside}</main></body></html>"   # noqa: E731
        self.assertEqual(build_site.differing(page("<p>Good to know &amp; so on</p><p>Same</p>"), page("<p>Worth knowing &amp; so on</p><p>Same</p>")), {"Good to know & so on": "Worth knowing & so on"})
        self.assertEqual(build_site.differing(page("<p>One</p>"), page("<p>One</p>")), {})
        self.assertEqual(build_site.differing(page("<p>One</p>"), page("<p><b>Un</b></p>")), {})

    def test_a_lost_page_searches_from_the_address(self):
        out = self.build(app())
        page, french = ((out / path).read_text(encoding="utf-8") for path in ("404.html", "fr/404.html"))
        self.assertLess(page.index("assets/lost.js"), page.index("assets/lang.js"))             # Before the language changes the address.
        self.assertNotIn("assets/lost.js", french)
        for one in (page, french):
            self.assertIn('type="search"', one)
            self.assertIn('class="finder', one)

    def test_each_console_has_its_answer(self):
        page = self.sheet(app("lamp", file(), file("switch2", "may-crash")))
        self.assertRegex(page, r"Switch\u00a02: May crash")
        self.assertEqual(len(re.findall(r'class="button primary" href="https://github\.com/example/lamp/releases/download', page)), 2)

    def test_one_file_for_both_consoles_has_one_button(self):
        page = self.sheet(app("lamp", file(), file("switch2", url=file()["url"])))
        self.assertEqual(page.count('class="button primary" href="https://github.com/example/lamp/releases/download'), 1)

    def station(self, console="ps5", kind="app", **more) -> dict:
        return file(console, None, kind=kind, programs=[], opened=True, **more)

    def test_a_playstation_sheet_says_what_the_file_is_and_never_that_it_may_crash(self):
        page = self.sheet(app("lamp", self.station(firmware={"min": "4.03", "max": "12.00", "source": "Works <on> 4.03-12.00"})))
        self.assertIn('<span class="kind">Folder to copy (ZIP)</span>', page)
        self.assertIn("from system 4.03 to 12.00", page)
        self.assertIn('lang="en">“Works &lt;on&gt; 4.03-12.00”</blockquote>', page)
        own = page[page.index("<section"):page.index("<footer")]        # The footer has a link to the page that reads a card.
        for words in ("Up to date", "May crash", "Not verifiable", "libnx", "SD card", "Built for the Switch"):
            self.assertNotIn(words, own)
        self.assertIn("Its author does not say which system versions", self.sheet(app("lamp", self.station())))

    def test_a_file_that_was_not_opened_is_not_said_to_be_read(self):
        page = self.sheet(app("lamp", self.station() | {"opened": False}))
        self.assertNotIn("Read in the file itself", page)
        self.assertIn("too large for us to open", page)
        self.assertIn("Given by GitHub", page)

    def test_each_console_has_its_own_list(self):
        out = self.build(app("lamp", file(), self.station("ps4", "pkg")), app("torch", self.station()))
        read = lambda path: (out / path).read_text(encoding="utf-8")   # noqa: E731
        listed = lambda path: re.findall(r'data-id="(\w+)"', read(path))   # noqa: E731
        self.assertEqual([listed(f"apps/{console}/index.html") for console in ("switch", "ps4", "ps5")], [["lamp"], ["lamp"], ["torch"]])
        self.assertFalse((out / "apps" / "switch2").exists())
        self.assertIn('name="state"', read("apps/switch/index.html"))
        self.assertNotIn('name="state"', read("apps/ps4/index.html"))
        self.assertNotIn("Up to date", re.search(r'<ul class="apps[ "].*?</ul>', read("apps/ps4/index.html"), re.S)[0])
        self.assertEqual(re.findall(r'<li id="(\w+)"><a href="../apps/\1/"', read("apps/index.html")), ["switch", "ps4", "ps5"])
        self.assertEqual(read("how/index.html").count('class="camp"'), 1)

    def test_a_find_each_day_among_those_few_would_meet(self):
        ridge = graded("ridge")

        def found(name, stars, **more):
            return app(name, **{"repository": {**app(name)["repository"], "stars": stars, "watchers": 1}, "quality": ridge, "pictures": {"icon": {"file": f"pictures/{name}/icon.webp", "source": None, "hue": 40}}, "popularity": {"points": stars, "share": 5, "recent": 0}, **more})
        apps = [found(f"top{at}", 900 - at) for at in range(finds.KNOWN)] + [found(name, 9) for name in ("oak", "elm", "ash")]
        apps += [found("opener", 8, unlocks=True), found("left", 8, upkeep={"state": "unmaintained", "crashes": False}), found("low", 8, quality=graded("valley")),
                 found("bare", 8, pictures={}), app("torch", self.station("ps4", "pkg"))]
        # Each in turn, then again.
        turns = [[one["id"] for one in finds.finds({"date": f"2026-12-{day}", "apps": apps})["switch"]] for day in (24, 25, 26, 27)]
        self.assertEqual({turn[0] for turn in turns[:3]}, {"oak", "elm", "ash"})
        self.assertEqual(turns[0], turns[3])
        self.assertNotIn("ps4", finds.finds({"date": "2026-12-24", "apps": apps}))
        out = self.build(*apps, pictures=[f"pictures/{one['id']}/icon.webp" for one in apps])
        page = (out / "fr" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(re.search(r'data-key="(\w+)@switch"', page[page.index('id="trove"'):])[1], turns[0][0])
        held = json.loads((out / "fr" / "finds" / "switch.json").read_text(encoding="utf-8"))["finds"]
        self.assertEqual([re.search(r'data-key="(\w+)@', card)[1] for card in held], turns[0])
        self.assertTrue(held[0] in page)
        self.assertNotIn('id="trove"', (self.build(app()) / "index.html").read_text(encoding="utf-8"))

    def test_every_console_is_drawn(self):
        self.assertEqual(set(build_site.CONSOLES) - set(devices.DRAWN), set())
        self.assertEqual(set(build_site.CONSOLES) - {key for _, inside in devices.FAMILIES for key in inside}, set())
        page = (self.build(app(), app("torch", self.station("ps4", "pkg"))) / "index.html").read_text(encoding="utf-8")
        for console in ("switch", "ps4"):
            self.assertIn(f'<symbol id="dv-{console}"', page)
            self.assertIn(f'href="#dv-{console}"', page)

    INSIDE = {"said": None, "languages": ["en", "fr"], "access": ["network", "clocks"], "everything": False, "files": 3, "unpacked": 4096,
              "modules": [{"id": "4200000000000001", "path": "a.nsp", "kernel": None, "boot": True}],
              "places": [{"path": "atmosphere/contents/4200000000000001/", "files": 2, "size": 3000}, {"path": "README.md", "files": 1, "size": 9}]}
    LIFE = {"created": "2024-01-10", "forks": 3, "people": 2, "commits_year": 0, "issues": 1, "discussions": False, "downloads": 1234567,
            "languages": [{"name": "C++", "share": .9}], "origin": None,
            "releases": [{"version": "v1", "date": "2025-01-01", "prerelease": False, "downloads": 1230000},
                         {"version": "v2", "date": "2026-12-01", "prerelease": False, "downloads": 4567}]}

    def test_a_block_with_nothing_to_say_is_not_there(self):
        page = self.sheet(app())
        for name in ("shots", "does", "touch", "around"):
            self.assertNotIn(f'id="{name}"', page)
        self.assertNotIn("<dt>Downloads</dt>", page)

    def test_what_it_touches_is_lit_on_the_console(self):
        page = self.sheet(app("lamp", file(inside=self.INSIDE)))
        self.assertIn('class="r r-network on"', page)
        self.assertIn('class="r r-usb"', page)
        self.assertIn("A console, lit where this homebrew can reach: The internet and your network, Clock speeds and fan, Your SD card.", page)
        self.assertIn("It starts with the console", page)
        self.assertIn("<code>atmosphere/contents/4200000000000001/</code>", page)
        self.assertNotIn("<code>README.md</code>", page)
        self.assertIn('<span lang="fr">Français</span>', page)

    def test_an_archive_that_names_no_folder_of_the_card_says_nothing_of_it(self):
        page = self.sheet(app("lamp", file(inside={**self.INSIDE, "places": [{"path": "lamp-1.0/", "files": 3, "size": 4096}]})))
        self.assertNotIn("Your SD card", page)

    def test_its_life(self):
        page = self.sheet(app(life=self.LIFE))
        self.assertIn("<dt>Downloads</dt><dd>1,234,567</dd>", page)
        self.assertEqual(page.count('class="peak'), 2)
        self.assertIn("<title>v2, Dec 1, 2026: 4,567</title>", page)
        self.assertIn("<dt>Code changes in a year</dt><dd>0</dd>", page)

    def test_two_modules_of_one_number_are_told_apart(self):
        out = self.build(app("lamp", links={"conflicts": [{"id": "torch", "same_module": True, "computed": True}]}), app("torch"))
        page = whole.page(out, "app/lamp/")
        self.assertRegex(page, r'Not together with</span></dt><dd><ul class="mates"><li><a class="mate" href="../../app/torch/">')
        self.assertIn("the console only keeps one", page)

    def test_pictures_are_served_apart(self):
        icon, shot = "pictures/lamp/icon.webp", {"file": "pictures/lamp/1.webp", "small": "pictures/lamp/1-small.webp", "source": "a.png", "width": 1120, "height": 630}
        lamp = app(pictures={"icon": {"file": icon, "source": None, "hue": 40}, "shots": [shot, {**shot, "file": "../secret.webp"}]})
        out = self.build(lamp, pictures=(icon, shot["file"], shot["small"]))
        page = whole.page(out, "app/lamp/", "fr")
        self.assertIn('class="sky sky-own h-40"', page)
        self.assertIn('src="https://assets.bivouac.boreale.dev/pictures/lamp/icon.webp"', page)
        self.assertIn('href="https://assets.bivouac.boreale.dev/pictures/lamp/1.webp?utm_source=bivouac&amp;utm_medium=link"', page)
        self.assertIn('content="https://assets.bivouac.boreale.dev/share/lamp.jpg"', page)
        self.assertEqual(page.count('alt="Lamp, capture'), 1)                    # Not the one from elsewhere.
        self.assertIn("retirées dès qu’il le demande", page)
        # The pages may show a picture from there, and read nothing there: sw.js keeps the camp's icons (offline.js).
        for path in ("app/lamp/index.html", "index.html", "camp/index.html"):
            policy = re.search(r'Content-Security-Policy" content="([^"]+)"', (out / path).read_text(encoding="utf-8"))[1]
            self.assertIn("img-src 'self' data: assets.bivouac.boreale.dev https://wsrv.nl;", policy, path)
            # The home page also reads the announcements (assets/announcements.js), a sheet the answers of "Works for me" (assets/works.js).
            read = " https://raw.githubusercontent.com" if path == "index.html" or path.startswith("app/") else ""
            self.assertIn(f"connect-src 'self' https://gateway.umami.is https://api.github.com{read};", policy, path)
        self.assertIn('data-assets="https://assets.bivouac.boreale.dev/"', (out / "index.html").read_text(encoding="utf-8"))
        self.assertIn('"assets":"https://assets.bivouac.boreale.dev/"', (out / "frame.js").read_text(encoding="utf-8"))
        for script in ("sw.js", "assets/offline.js"):
            self.assertIn("assets.bivouac.boreale.dev/pictures/" if script == "sw.js" else "dataset.assets", (out / script).read_text(encoding="utf-8"), script)
        self.assertFalse((out / "share").exists())
        # The source names that address too, and the site has no picture of a homebrew.
        self.assertEqual(json.loads((out / "api/1/source.json").read_text(encoding="utf-8"))["pictures"], "https://assets.bivouac.boreale.dev/")
        self.assertFalse((out / "pictures").exists())

    def test_a_picture_that_is_not_published_is_not_shown(self):
        icon, shot = "pictures/lamp/icon.webp", {"file": "pictures/lamp/1.webp", "small": "pictures/lamp/1-small.webp", "source": "a.png", "width": 1120, "height": 630}
        lamp = app(pictures={"icon": {"file": icon, "source": None, "hue": 40}, "shots": [shot]})
        files, held = (icon, shot["file"], shot["small"]), {"schema": 1, "pictures": {"lamp": ["icon.webp", "1.webp"]}, "share": []}
        out = self.build(lamp, pictures=files, held=held)
        page = whole.page(out, "app/lamp/")
        self.assertIn("pictures/lamp/icon.webp", page)
        self.assertNotIn("pictures/lamp/1", page)                                # Its small one is not there: neither is shown.
        self.assertNotIn("share/lamp.jpg", page)
        self.assertIn('property="og:image"', page)                               # The site's own picture, then.
        self.assertEqual(json.loads((out / "api" / "1" / "app" / "lamp.json").read_text(encoding="utf-8"))["pictures"]["shots"], [])
        self.assertFalse((out / shot["file"]).exists())
        self.assertIn("share/lamp.jpg", whole.page(self.build(lamp, pictures=files, held={**held, "share": ["lamp"], "later": 1}), "app/lamp/"))
        # A have.json of a later schema is not read: it names nothing, and nothing is shown.
        page = whole.page(self.build(lamp, pictures=files, held={**held, "schema": 2, "share": ["lamp"]}), "app/lamp/")
        self.assertNotIn("assets.bivouac.boreale.dev/pictures/", page)
        self.assertNotIn("share/lamp.jpg", page)

    def test_a_capture_says_who_made_it_and_of_which_version(self):
        shot = {"file": "pictures/lamp/1.webp", "small": "pictures/lamp/1-small.webp", "source": "a.png", "width": 1120, "height": 630,
                "page": "https://github.com/example/lamp/blob/HEAD/a.png", "by": "author", "version": "v1", "taken": "2026-05-02", "behind": True}
        elsewhere = "https://github.com/example/lamp#readme"
        lamp = app(pictures={"icon": None, "shots": [shot, {**shot, "by": "someone"}], "elsewhere": elsewhere})
        page = whole.page(self.build(lamp, pictures=(shot["file"], shot["small"])), "app/lamp/")
        for said in (shot["page"], elsewhere, "v1", 'datetime="2026-05-02"', 'class="late"'):
            self.assertIn(said, page)
        self.assertNotIn("someone", page)

    def test_a_picture_that_is_not_there_leaves_its_category_drawing(self):
        page = self.sheet(app(pictures={"icon": {"file": "pictures/lamp/icon.webp", "source": None, "hue": None}, "shots": []}))
        self.assertIn('class="sky sky-own c-system"', page)
        self.assertNotIn("pictures/", page)

    def test_buttons_are_said_in_the_pages_language(self):
        page = self.sheet(app(controls=[{"press": "Hold A", "does": "Lights"}, {"press": "+ and −", "does": "Quit"}]), "fr")
        self.assertIn("<dt>Maintenir <kbd>A</kbd></dt>", page)
        self.assertIn("<kbd>+</kbd><span>+</span><kbd>−</kbd>", page)

    def test_another_address_stops_the_build(self):
        for url in ("https://example.org/lamp.nro", "http://github.com/lamp", "javascript:alert(1)", "https://github.com.example.org/x"):
            with self.subTest(url), self.assertRaises(SystemExit):
                self.build(app("lamp", file(url=url)))

    def test_an_index_it_does_not_know_stops_the_build(self):
        with tempfile.TemporaryDirectory() as folder:
            for index in ({"schema": 2, "apps": [app()]}, {"schema": 1, "apps": []}):
                (Path(folder) / "index.json").write_text(json.dumps(index), encoding="utf-8")
                with self.assertRaises(SystemExit):
                    build_site.read(Path(folder))

    def test_the_menu_names_bivouac_once(self):
        keys = [site["key"] for _, sites in build_site.site_of().groups for site in sites]
        self.assertEqual(keys.count("bivouac"), 1)

    def test_same_words_to_fill_in_each_language(self):
        texts = {path.stem: json.loads(path.read_text(encoding="utf-8")) for path in (ROOT / "site" / "i18n").glob("*.json")}
        for language, words in texts.items():
            for key, english in texts["en-US"].items():
                with self.subTest(language=language, key=key):
                    self.assertEqual(sorted(re.findall(r"\{\w+\}", words[key])), sorted(re.findall(r"\{\w+\}", english)))


if __name__ == "__main__":
    unittest.main()
