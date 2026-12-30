"""The comments of the sheets: what is read of the Discussions, and what a sheet shows of it."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import comments  # noqa: E402
from tests.test_site import LIBRARY, Building, app  # noqa: E402
if LIBRARY:
    import whole

AT = "https://github.com/boreale-labs/Bivouac/discussions/7"


def node(body="Works", author="visitor", at="2026-12-20T10:00:00Z", **more) -> dict:
    return {"author": {"login": author} if author else None, "body": body, "createdAt": at, "url": AT, **more}


def thread(*nodes, title="app/lamp", category="general", total=None, **more) -> dict:
    return {**node(**more), "title": title, "category": {"slug": category},
            "comments": {"totalCount": len(nodes) if total is None else total, "nodes": list(nodes)}}


def comment(*replies, **more) -> dict:
    return {**node(**more), "replies": {"totalCount": len(replies), "nodes": list(replies)}}


class Reading(unittest.TestCase):
    def test_a_sheet_s_threads_are_one(self):
        found = comments.gather([thread(comment(node("Yes", "example"), body="Really?", at="2026-12-22T10:00:00Z")),
                                 thread(body="Later", at="2026-12-23T10:00:00Z", total=4)])["lamp"]
        self.assertEqual([one["body"] for one in found["comments"]], ["Works", "Really?", "Later"])
        self.assertEqual([one["body"] for one in found["comments"][1]["replies"]], ["Yes"])
        self.assertEqual(found["more"], 4)

    def test_another_title_or_category_is_left_alone(self):
        self.assertEqual(comments.gather([thread(title="lamp"), thread(title="App/Lamp"), thread(category="ideas")]), {})

    def test_what_a_moderator_took_away_is_gone(self):
        hidden = comment(node("Under it"), body="Spam", isMinimized=True)
        deleted = comment(node("Still here"), body="", deletedAt="2026-12-21T10:00:00Z")
        found = comments.gather([thread(hidden, deleted)])["lamp"]
        self.assertEqual([one["body"] for one in found["comments"]], ["Works", "Still here"])

    def test_every_page_is_asked_for_and_an_error_is_one(self):
        def page(nodes, more, enabled=True):
            return {"data": {"repository": {"hasDiscussionsEnabled": enabled, "discussions": {"nodes": nodes, "pageInfo": {"hasNextPage": more, "endCursor": "next"}}}}}

        answers = iter([page([1], True), page([2], False)])
        self.assertEqual(comments.fetch(lambda *_: next(answers)), [1, 2])
        self.assertIsNone(comments.fetch(lambda *_: page([], False, enabled=False)))
        with self.assertRaises(ValueError):
            comments.fetch(lambda *_: {"errors": [{"message": "no"}]})

    def test_threads_that_were_not_read_are_not_none(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder)
            self.assertIsNone(comments.read(data))
            (data / "comments.json").write_text("{}", encoding="utf-8")
            self.assertIsNone(comments.read(data))
            (data / "comments.json").write_text(json.dumps({"schema": 1, "sheets": {}}), encoding="utf-8")
            self.assertEqual(comments.read(data), {})


@unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
class Showing(Building):
    def said(self, *nodes, language="en-US", **more) -> str:
        """The part of the lamp's sheet, built with these messages in its thread."""
        sheets = comments.gather([thread(*nodes[1:], **nodes[0])]) if nodes else {}
        with mock.patch.object(comments, "read", lambda data, kind="sheets": sheets if kind == "sheets" else None):
            page = whole.page(self.build(app(**more)), "app/lamp/", language)
        return page.split('id="comments"')[1].split("</details>\n")[0] if 'id="comments"' in page else ""

    def test_a_sheet_nobody_wrote_on_leads_to_a_new_thread(self):
        part = self.said()
        self.assertIn("discussions/new?category=general&amp;title=app%2Flamp", part)
        self.assertIn("none yet", part)

    def test_the_author_is_told_apart(self):
        part = self.said({"body": "Does it shine?"}, comment(body="It does.", author="Example"))
        self.assertEqual(part.count('class="talk-badge"'), 1)
        self.assertIn("Messages: 2 · the author replied", part)
        self.assertIn(f'href="{AT}"', part)

    def test_a_message_brings_no_tag_link_nor_refused_subject(self):
        part = self.said({"body": "<script>x</script> see https://bad.example/a <img src=x>"}, comment(body="get sigpatches here"))
        for one in ("<script", "bad.example", "<img", "sigpatch"):
            self.assertNotIn(one, part)

    def test_without_the_threads_there_is_no_part(self):
        self.assertNotIn('id="comments"', self.sheet(app()))


if __name__ == "__main__":
    unittest.main()
