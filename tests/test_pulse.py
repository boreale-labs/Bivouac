"""« Life around the camp » of the home page: what is kept of what visitors did, and what the browser shows of it."""
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import campers  # noqa: E402
import likes  # noqa: E402

NOW = "Date.parse('2027-01-10T12:00:00Z')"
NAMED = "- [X] Name me on Bivouac"


def recent(answers, found):
    script = (ROOT / "site/assets/pulse.js").read_text(encoding="utf-8")
    call = f"\nconsole.log(JSON.stringify(pulse.recent({json.dumps(answers)}, {json.dumps(found)}, {NOW})))"
    return json.loads(subprocess.run(["node", "-e", script + call], capture_output=True, text=True, check=True).stdout)


def report(author, day, result="works"):
    return {"author": author, "at": f"2027-01-{day}T10:00:00Z", "result": result, "console": "switch", "named": True}


class Dates(unittest.TestCase):
    def test_the_last_like_and_message_on_show(self):
        thread = {"title": "app/jksv", "reactions": {"totalCount": 2, "nodes": [{"createdAt": "2027-01-02T00:00:00Z"}]},
                  "comments": {"nodes": [{"createdAt": "2027-01-03T00:00:00Z"}, {"createdAt": "2027-01-04T00:00:00Z", "isMinimized": True}]}}
        self.assertEqual(likes.kept([thread, {"title": "app/none", "comments": {"nodes": []}}, {"title": "Hello"}])["last"],
                         {"jksv": {"liked": "2027-01-02T00:00:00Z", "commented": "2027-01-03T00:00:00Z"}})

    def test_a_sheet_arrived_thanks_to_someone_who_asked(self):
        apps = {"lamp": {"id": "lamp", "repository": {"name": "maker/lamp"}, "files": []}}
        pull = {"number": 1, "user": {"login": "ada"}, "body": NAMED, "created_at": "2027-01-01", "labels": [],
                "pull_request": {"merged_at": "2027-01-05"}}
        for body, expected in ((NAMED, [{"sheet": "lamp", "login": "ada", "at": "2027-01-05"}]), ("", [])):
            arrived = []
            campers.gather([{**pull, "body": body}], apps, {}, lambda number: [{"filename": "apps/a/b/c/lamp.json", "status": "added"}], {}, arrived)
            self.assertEqual(arrived, expected)


@unittest.skipUnless(shutil.which("node"), "Node.js")
class Shown(unittest.TestCase):
    def test_nothing_under_three_things_of_the_last_thirty_days(self):
        answers = {"schema": 1, "sheets": {"a": [report("ada", "09")], "b": [report("ada", "08")], "c": [{**report("ada", "01"), "at": "2026-11-01T00:00:00Z"}]}}
        self.assertEqual(recent(answers, None), [])
        self.assertEqual(recent(None, None), [])

    def test_newest_first_and_named_only_on_the_campers_list(self):
        answers = {"schema": 1, "campers": [{"login": "ada", "tested": ["a"]}],
                   "sheets": {"a": [report("ada", "07"), report("ada", "06")], "b": [report("bea", "09", "fails")]},
                   "arrived": [{"sheet": "c", "login": "cy", "at": "2027-01-05T00:00:00Z"}]}
        found = recent(answers, {"schema": 1, "last": {"d": {"liked": "2027-01-08T00:00:00Z"}}})
        self.assertEqual([(one["kind"], one["sheet"], one.get("who", "")) for one in found],
                         [("fails", "b", ""), ("liked", "d", ""), ("works", "a", "ada"), ("added", "c", "cy")])

    def test_a_newer_file_says_nothing(self):
        newer = {"schema": 2, "sheets": {name: [report("ada", "09")] for name in "abc"}}
        self.assertEqual(recent(newer, {"schema": 2, "last": {"d": {"liked": "2027-01-08T00:00:00Z"}}}), [])

    def test_the_browser_reads_the_branches_the_workflows_write(self):
        page = (ROOT / "tools/pulse_page.py").read_text(encoding="utf-8")
        self.assertIn("/boreale-labs/Bivouac/likes/likes.json", page)


if __name__ == "__main__":
    unittest.main()
