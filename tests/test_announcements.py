"""The announcements (tools/announcements.py) and what the browser shows of their file (site/assets/announcements.js)."""
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import announcements  # noqa: E402
from tests.test_site import LIBRARY, Building, app  # noqa: E402

SCRIPT = ROOT / "site" / "assets" / "announcements.js"


def discussion(number: int, at: str, body: str = "<p>Hello</p>", closed: bool = False) -> dict:
    return {"number": number, "title": f"News {number}", "createdAt": at, "url": f"https://github.com/o/r/discussions/{number}", "closed": closed, "bodyHTML": body}


class Kept(unittest.TestCase):
    def test_only_harmless_tags_and_https_links_are_kept(self):
        rendered = ('<h1 dir="auto">Big</h1>\n<p onclick="x()">A <b>bold</b> <a href="https://github.com/o">link</a>, '
                    '<a href="javascript:alert(1)">not one</a><script>alert(1)</script></p>\n<p><a href="https://example.org/i.png"><img src="x"></a></p>')
        self.assertEqual(announcements.tree(rendered), [
            ["h3", ["Big"]], ["p", ["A ", ["strong", ["bold"]], " ", ["a", ["link"], "https://github.com/o"], ", ", "not one"]]])

    def test_a_block_of_code_keeps_its_lines(self):
        self.assertEqual(announcements.tree("<pre><code>a\n<span>\n</span>b</code></pre>"), [["pre", [["code", ["a\n", "\n", "b"]]]]])

    def test_the_latest_first_and_no_closed_one(self):
        found = announcements.posts([discussion(1, "2026-12-01T00:00:00Z"), discussion(3, "2026-12-03T00:00:00Z", closed=True), discussion(2, "2026-12-02T00:00:00Z")])
        self.assertEqual([one["number"] for one in found], [2, 1])

    def test_the_category_is_found_in_the_list(self):
        repository = {"id": "R", "hasDiscussionsEnabled": True, "discussionCategories": {"nodes": [{"id": "A", "slug": "announcements", "name": "Announcements"}]}}

        def ask(url, asked):
            if "discussionCategories" in asked["query"]:
                return {"data": {"repository": repository}}
            self.assertEqual(asked["variables"]["category"], "A")
            return {"data": {"repository": {"discussions": {"nodes": [discussion(1, "2026-12-01T00:00:00Z")]}}}}

        found = announcements.fetch(ask)
        self.assertEqual((found["category"], [one["number"] for one in found["posts"]]), ("A", [1]))

    def test_without_the_category_there_is_no_announcement(self):
        answer = {"data": {"repository": {"id": "R", "hasDiscussionsEnabled": True, "discussionCategories": {"nodes": [{"id": "C", "slug": "sheets", "name": "Sheets"}]}}}}
        self.assertEqual(announcements.fetch(lambda url, query: answer), {"schema": 1, "posts": []})


@unittest.skipUnless(shutil.which("node"), "Node.js is not here")
class Read(unittest.TestCase):
    def shown(self, file) -> list:
        code = (f'await import({json.dumps(SCRIPT.as_uri())}); const found = globalThis.announcements.posts({json.dumps(file)});'
                'console.log(JSON.stringify(found.map((one) => [one.number, globalThis.announcements.recent(one, Date.parse("2026-12-30T00:00:00Z"))])));')
        return json.loads(subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, check=True, text=True).stdout)

    def test_a_newer_shape_or_a_broken_entry_shows_nothing(self):
        one = announcements.posts([discussion(1, "2026-12-20T00:00:00Z")])[0]
        self.assertEqual(self.shown({"schema": 2, "posts": [one]}), [])
        self.assertEqual(self.shown({"schema": 1, "posts": [{**one, "url": "https://example.org"}, None]}), [])

    def test_only_a_recent_one_is_shown_on_the_home_page(self):
        found = announcements.posts([discussion(1, "2026-10-01T00:00:00Z"), discussion(2, "2026-12-20T00:00:00Z")])
        self.assertEqual(self.shown({"schema": 1, "posts": found, "extra": 1}), [[2, True], [1, False]])


@unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
class Pages(Building if LIBRARY else unittest.TestCase):
    def test_the_home_page_and_the_news_hold_the_parts_hidden(self):
        out = self.build(app("lamp"))
        for path, part, frames in (("index.html", "announcement", False), ("news/index.html", "announcements", True), ("fr/news/index.html", "announcements", True)):
            page = (out / path).read_text(encoding="utf-8")
            self.assertRegex(page, rf'id="{part}" hidden data-feed="https://raw\.githubusercontent\.com/boreale-labs/Bivouac/announcements/announcements\.json"')
            self.assertIn("assets/announcements.js", page)
            self.assertIn("connect-src 'self' https://gateway.umami.is https://api.github.com https://raw.githubusercontent.com;", page)
            self.assertEqual("frame-src https://giscus.app;" in page, frames, path)
        self.assertNotIn("announcements.js", (out / "apps" / "index.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
