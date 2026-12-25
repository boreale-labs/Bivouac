"""The site, built from a small index: what a sheet claims, where it sends, and what it does without."""
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
LIBRARY = (ROOT / "library" / "boreale-site" / "boreale_site").is_dir()
if LIBRARY:
    import build_site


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
class Site(unittest.TestCase):
    def build(self, *apps) -> Path:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        data, out = Path(folder.name) / "data", Path(folder.name) / "out"
        data.mkdir()
        (data / "index.json").write_text(json.dumps({"schema": 1, "date": "2026-12-24", "apps": list(apps)}), encoding="utf-8")
        with mock.patch.dict(os.environ, {"SITE_OFFLINE": "1", "SITE_URL": "https://bivouac.example.org/"}):
            build_site.build(out, build_site.read(data))
        return out

    def sheet(self, one: dict, language="") -> str:
        return (self.build(one) / language / "app" / one["id"] / "index.html").read_text(encoding="utf-8")

    def test_every_page_in_every_language(self):
        out = self.build(app(), app("torch"))
        self.assertEqual(len(list(out.rglob("app/*/index.html"))), 2 * len(build_site.CODES))
        self.assertTrue((out / "fr" / "apps" / "index.html").exists())
        self.assertTrue((out / "favicon.ico").exists())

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

    def test_authors_find_their_sheet_and_the_forms(self):
        page = (self.build(app()) / "yours" / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-apps="{&quot;example/lamp&quot;:[&quot;lamp&quot;,&quot;Lamp&quot;]}"', page)
        for template in ("propose", "correct", "withdraw"):
            self.assertIn(f'<a class="button" href="https://github.com/boreale-labs/Bivouac/issues/new?template={template}.yml"', page)

    def test_text_of_the_index_is_escaped(self):
        self.assertIn("Lights the &lt;lamp&gt;", self.sheet(app()))

    def test_a_summary_with_no_translation_is_marked_english(self):
        self.assertIn('<span lang="en">Lights the &lt;lamp&gt;</span>', self.sheet(app(), "fr"))

    def test_may_crash_is_said_as_read_not_tried(self):
        page = self.sheet(app("lamp", file(status="may-crash")))
        self.assertIn("May crash", page)
        self.assertRegex(page, r"Read in the file itself on .*, not tried on a console\.")

    def test_each_console_has_its_answer(self):
        page = self.sheet(app("lamp", file(), file("switch2", "may-crash")))
        self.assertRegex(page, r"Switch\u00a02: May crash")
        self.assertEqual(len(re.findall(r'class="button primary" href="https://github\.com/example/lamp/releases/download', page)), 2)

    def test_one_file_for_both_consoles_has_one_button(self):
        page = self.sheet(app("lamp", file(), file("switch2", url=file()["url"])))
        self.assertEqual(page.count('class="button primary" href="https://github.com/example/lamp/releases/download'), 1)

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
        keys = [site["key"] for _, sites in build_site.groups() for site in sites]
        self.assertEqual(keys.count("bivouac"), 1)

    def test_same_words_to_fill_in_each_language(self):
        texts = {path.stem: json.loads(path.read_text(encoding="utf-8")) for path in (ROOT / "site" / "i18n").glob("*.json")}
        for language, words in texts.items():
            for key, english in texts["en-US"].items():
                with self.subTest(language=language, key=key):
                    self.assertEqual(sorted(re.findall(r"\{\w+\}", words[key])), sorted(re.findall(r"\{\w+\}", english)))


if __name__ == "__main__":
    unittest.main()
