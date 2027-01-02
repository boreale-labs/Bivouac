"""Recommendations: what is counted of the sheets' 👍, and what a row and a sheet take of the file."""
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import likes  # noqa: E402


def thread(title, many):
    return {"title": title, "reactions": {"totalCount": many}}


class Likes(unittest.TestCase):
    def test_counts_the_sheets_with_one_at_least(self):
        found = likes.kept([thread("app/jksv", 3), thread("app/none", 0), thread("Hello", 9), thread("app/twice", 2), thread("app/twice", 1)])
        self.assertEqual(found, {"schema": 1, "sheets": {"jksv": 3, "twice": 2}, "last": {}})

    def test_nothing_without_the_category(self):
        with mock.patch.object(likes.comments, "fetch", return_value=None):
            self.assertEqual(likes.fetch(ask=self.fail), [])

    def test_reads_every_page(self):
        def page(nodes, after):
            return {"data": {"repository": {"discussions": {"nodes": nodes, "pageInfo": {"hasNextPage": bool(after), "endCursor": after}}}}}
        pages = iter([page([thread("app/a", 1)], "next"), page([thread("app/b", 2)], None)])
        with mock.patch.object(likes.comments, "fetch", return_value={"category": "C"}):
            self.assertEqual(likes.gather(likes.fetch(ask=lambda *_: next(pages))), {"a": 1, "b": 2})

    def test_the_browser_reads_the_branch_the_workflow_writes(self):
        script = (ROOT / "site/assets/likes.js").read_text(encoding="utf-8")
        workflow = (ROOT / ".github/workflows/likes.yml").read_text(encoding="utf-8")
        self.assertIn("/boreale-labs/Bivouac/likes/likes.json", script)
        self.assertIn('git push --force origin "$commit:refs/heads/likes"', workflow)

    @unittest.skipUnless(shutil.which("node"), "Node.js")
    def test_none_until_read_and_nothing_for_an_unknown_id(self):
        script = (ROOT / "site/assets/likes.js").read_text(encoding="utf-8")
        found = subprocess.run(["node", "-e", script + "\nconsole.log(JSON.stringify([likes.of('jksv'), likes.of('constructor')]))"],
                               capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(found), [0, 0])


if __name__ == "__main__":
    unittest.main()
