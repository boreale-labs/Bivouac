"""Who is thanked by name (tools/campers.py): only who ticked the box."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import campers  # noqa: E402
import works  # noqa: E402

BOX = "### Campers page\n\n- [X] Name me on Bivouac's campers page."
APPS = {"lamp": {"id": "lamp", "repository": {"name": "maker/lamp"}, "files": []}}


def issue(number: int, login: str, body: str, *labels: str, **more) -> dict:
    return {"number": number, "user": {"login": login, "type": "User"}, "body": body, "created_at": f"2027-01-0{number}T00:00:00Z",
            "labels": [{"name": name} for name in labels], **more}


def gather(entries: list, reports: dict | None = None, files: list | None = None) -> list:
    return campers.gather(entries, APPS, reports or {}, lambda number: files or [], {"evening": "An evening"})


class Gathering(unittest.TestCase):
    def test_an_unticked_box_names_nobody(self):
        body = "### Its repository on GitHub\n\nhttps://github.com/maker/lamp\n\n- [ ] Name me on Bivouac's campers page."
        self.assertEqual(gather([issue(1, "visitor", body, "proposal")], {"lamp": [{"author": "visitor", "at": "2027"}]}), [])

    def test_what_was_contributed(self):
        proposal = f"### Its repository on GitHub\n\nhttps://github.com/maker/lamp\n\n{BOX}"
        correction = f"### Which homebrew\n\nlamp\n\n{BOX}"
        found = gather([issue(1, "Bea", proposal, "proposal"), issue(2, "ada", correction, "correction", state_reason="completed"),
                        issue(3, "cy", correction, "correction", state_reason="not_planned")],
                       {"lamp": [{"author": "Bea", "at": "2027-01-05T00:00:00Z", "named": True}]})
        self.assertEqual(found, [{"login": "ada", "corrected": ["lamp"]}, {"login": "Bea", "tested": ["lamp"], "proposed": ["lamp"]}])

    def test_a_merged_pull_request(self):
        files = [{"filename": "collections/evening.json", "status": "added"}, {"filename": "site/summaries/fr.json", "status": "modified"}]
        pulls = [issue(1, "ada", BOX, pull_request={"merged_at": "2027-01-02T00:00:00Z"}), issue(2, "bea", BOX, pull_request={"merged_at": None})]
        self.assertEqual(gather(pulls, files=files), [{"login": "ada", "collections": ["evening"], "translated": True}])

    def test_an_author_is_not_thanked_for_their_own(self):
        self.assertEqual(gather([], {"lamp": [{"author": "Maker", "at": "2027", "named": True}]}), [])

    def test_a_name_taken_off_stays_off_until_a_newer_box(self):
        before, after = ({"author": "ada", "at": at, "named": True} for at in ("2027-01-01T00:00:00Z", "2027-01-03T00:00:00Z"))
        leave = issue(2, "ada", "", "unname")
        self.assertEqual(gather([leave], {"lamp": [before]}), [])
        self.assertEqual(gather([leave], {"lamp": [after]}), [{"login": "ada", "tested": ["lamp"]}])

    def test_the_box_of_every_form_is_the_one_read(self):
        forms = (".github/ISSUE_TEMPLATE/propose.yml", ".github/ISSUE_TEMPLATE/correct.yml", f".github/DISCUSSION_TEMPLATE/{works.CATEGORY}.yml")
        for path in forms:
            self.assertIn("label: Name me on Bivouac's campers page.", (ROOT / path).read_text(encoding="utf-8"))
        template = (ROOT / ".github/pull_request_template.md").read_text(encoding="utf-8")
        self.assertFalse(campers.named(template))
        self.assertTrue(campers.named(template.replace("- [ ] Name me", "- [x] Name me")))


if __name__ == "__main__":
    unittest.main()
