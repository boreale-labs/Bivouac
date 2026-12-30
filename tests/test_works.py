"""« Works for me »: what is read of an answer, and what a sheet counts of it."""
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import comments  # noqa: E402
import works  # noqa: E402
from tests.test_site import LIBRARY, Building, app, file  # noqa: E402
if LIBRARY:
    import whole
    from site_parts import CONSOLES

URL = "https://github.com/boreale-labs/Bivouac/discussions/9"


def answered(console="Switch", version="1.0.0", firmware="19.0.1", result="It works") -> str:
    return (f"### Console\n\n{console}\n\n### Version tried\n\n{version}\n\n### System version\n\n{firmware}\n\n"
            f"### Result\n\n{result}\n\n### Anything to add?\n\n_No response_")


def thread(body=None, author="visitor", at="2026-12-20T10:00:00Z", title="app/lamp", category="show-and-tell", **more) -> dict:
    return {"title": title, "category": {"slug": category}, "author": {"login": author} if author else None, "createdAt": at,
            "url": URL, "body": answered() if body is None else body, "closed": False, **more}


class Reading(unittest.TestCase):
    @unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
    def test_the_form_asks_what_is_read(self):
        form = (ROOT / ".github/DISCUSSION_TEMPLATE" / f"{works.CATEGORY}.yml").read_text(encoding="utf-8")
        for label in (*works.FIELDS.values(), *works.RESULTS):
            self.assertIn(label, form)
        self.assertEqual(works.NAMES, {name.replace("\u00a0", " "): console for console, name in CONSOLES.items()})
        offered = re.findall(r'^        - "?([^"\n]+?)"?$', form, re.M)
        self.assertEqual(offered, [name.replace("\u00a0", " ") for name in CONSOLES.values()] + list(works.RESULTS))

    def test_an_answer_badly_filled_is_left_aside(self):
        bad = ["", "it works", answered(console="Toaster"), answered(version="latest"), answered(version="1.0 <b>"),
               answered(result="Great"), answered(version="_No response_")]
        self.assertEqual(works.gather([thread(body) for body in bad]), {})
        self.assertEqual(works.gather([thread(title="lamp"), thread(category="general"), thread(author=None), thread(closed=True)]), {})

    def test_the_system_version_is_optional_and_short(self):
        self.assertEqual(works.report(answered(firmware="19.0.1 (Atmosphere)"))["firmware"], "19.0.1")
        self.assertEqual(works.report(answered(firmware="11.17.0-50E"))["firmware"], "11.17.0-50E")
        self.assertEqual(works.report(answered(firmware="the last one"))["firmware"], "")

    def test_one_answer_counts_for_a_person_a_console_and_a_version(self):
        found = works.gather([thread(answered(result="It does not work", version="v1.0.0"), at="2026-12-22T10:00:00Z", author="Visitor"),
                              thread(at="2026-12-20T10:00:00Z"), thread(answered(console="Switch 2")), thread(answered(version="0.9"))])["lamp"]
        self.assertEqual(sorted((one["console"], one["version"], one["result"]) for one in found),
                         [("switch", "0.9", "works"), ("switch", "v1.0.0", "fails"), ("switch2", "1.0.0", "works")])


@unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
class Showing(Building):
    def part(self, *threads, language="en-US") -> str:
        found = works.gather(list(threads))
        with mock.patch.object(comments, "read", lambda data, kind="sheets": found if kind == "works" else {}):
            page = whole.page(self.build(app("lamp", file(version="1.0.0"))), "app/lamp/", language)
        return page.split('id="works"')[1].split('id="comments"')[0]

    def test_without_an_answer_the_way_to_give_one(self):
        part = self.part()
        self.assertIn("discussions/new?category=show-and-tell&amp;title=app%2Flamp", part)
        self.assertIn("no answer for this version", part)

    def test_one_answer_concludes_nothing(self):
        part = self.part(thread())
        self.assertIn("A single answer", part)
        self.assertNotIn("%", re.sub(r"<[^>]*>", "", part))

    def test_an_older_version_is_counted_apart(self):
        part = self.part(thread(), thread(answered(version="v1.0.0", result="It works, with problems"), author="other"),
                         thread(answered(version="0.9", result="It does not work"), author="third"))
        self.assertNotIn("A single answer", part)
        self.assertIn("Answers: 2", part)
        now, older = part.split("Other versions, answers: 1")
        self.assertNotIn("third", now)
        self.assertIn("0.9", older)

    def test_a_console_it_does_not_run_on_is_left_out(self):
        self.assertIn("no answer for this version", self.part(thread(answered(console="PS5"))))
        self.assertIn("Answers: 1", self.part(thread(answered(console="Switch 2"))))

    def test_without_the_reports_there_is_no_part(self):
        self.assertNotIn('id="works"', self.sheet(app()))


if __name__ == "__main__":
    unittest.main()
