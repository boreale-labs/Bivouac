import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlparse

from tests import builders  # noqa: F401  (tools/ on the path)

import issues
import sheets
import withdraw

LAMP = {"schema": 1, "id": "lamp", "name": "Lamp NX", "summary": "Lights a lamp", "category": "system",
        "repository": {"id": 7, "name": "someone/lamp"}, "files": [{"console": "switch", "file": "lamp.nro"}], "reviewed": "2026-12-25"}
AUTHOR, OTHER = {"id": 1, "login": "someone"}, {"id": 2, "login": "other"}
FORMS = sheets.ROOT / ".github" / "ISSUE_TEMPLATE"


def body(**answers) -> str:
    return "\n\n".join(f"### {getattr(issues, question)}\n\n{answer}" for question, answer in answers.items())


def issue(user=AUTHOR, label="withdrawal", **answers) -> dict:
    return {"number": 12, "state": "open", "user": user, "labels": [{"name": label}], "body": body(**answers)}


def repository(kind="User", **changes) -> dict:
    return {"id": 7, "name": "lamp", "full_name": "someone/lamp", "owner": {**AUTHOR, "type": kind}, "private": False, "fork": False,
            "archived": False, "license": {"spdx_id": "MIT"}, **changes}


def release(*names: str, tag="v1.2", **changes) -> dict:
    return {"tag_name": tag, "draft": False, "prerelease": False, "assets": [{"name": name} for name in names], **changes}


class Issues(unittest.TestCase):
    def setUp(self):
        self.repository, self.there, self.releases = repository(), set(), [release("lamp-1.2.nro", "lamp-1.2.zip", "source.txt")]
        for name, what in (("find", lambda path: self.repository), ("exists", lambda path: path in self.there), ("ask", lambda url: self.releases)):
            patch = mock.patch.object(issues, name, side_effect=what)
            patch.start()
            self.addCleanup(patch.stop)

    def test_the_forms_ask_what_is_read(self):
        asked = {"propose": ("REPOSITORY", "CONSOLE", "CATEGORY", "SUMMARY", "FILE"), "correct": ("HOMEBREW",), "withdraw": ("HOMEBREW", "WHO", "RIGHTS", "CLAIM")}
        for form, questions in asked.items():
            text = (FORMS / f"{form}.yml").read_text(encoding="utf-8")
            for question in questions:
                self.assertIn(getattr(issues, question), text, form)
        self.assertIn(f"[{', '.join(sheets.CATEGORIES)}]", (FORMS / "propose.yml").read_text(encoding="utf-8"))

    def test_answers(self):
        self.assertEqual(issues.answers("### A\r\n\r\none\r\n\r\n### B\r\n\r\n_No response_\r\n\r\n### A\r\n\r\ntwo"), {"A": "one", "B": ""})
        self.assertEqual(issues.answers(None), {})

    def test_a_repository_s_address(self):
        for text in ("someone/lamp", "https://github.com/someone/lamp", "github.com/someone/lamp.git", " https://github.com/someone/lamp/releases?a=b "):
            self.assertEqual(issues.repository_of(text), "someone/lamp", text)
        for text in ("", "lamp", "https://example.org/someone/lamp", "someone/..", "someone/lamp and more", "https://github.com/someone"):
            self.assertIsNone(issues.repository_of(text), text)

    def test_the_sheet_meant(self):
        for text in ("lamp", "Lamp NX", "someone/Lamp", "https://github.com/someone/lamp"):
            self.assertEqual(issues.sheet_of(text, [LAMP]), LAMP, text)
        self.assertIsNone(issues.sheet_of("torch", [LAMP]))
        self.assertIsNone(issues.sheet_of("", [LAMP]))

    def test_who_is_the_author(self):
        organization = repository("Organization", owner={"id": 9, "login": "lamps", "type": "Organization"})
        self.assertTrue(issues.proof(issue(), repository()))
        self.assertIsNone(issues.proof(issue(OTHER), repository()))
        self.assertIsNone(issues.proof(issue(OTHER), organization))
        self.there = {"orgs/lamps/public_members/other"}
        self.assertTrue(issues.proof(issue(OTHER), organization))
        self.there = {"repos/someone/lamp/git/ref/heads/bivouac-12"}
        self.assertTrue(issues.proof(issue(OTHER), repository()))
        self.assertIsNone(issues.proof({**issue(OTHER), "number": 13}, repository()))

    def withdrawn(self, *asked) -> dict:
        with mock.patch.object(issues, "ask", return_value=list(asked)):
            return issues.withdrawals([LAMP])

    def test_only_its_author_takes_a_sheet_out(self):
        self.assertEqual(self.withdrawn(issue(HOMEBREW="lamp", WHO="Its author")), {"lamp": 12})
        self.assertEqual(self.withdrawn(issue(OTHER, HOMEBREW="lamp", WHO="Its author")), {})
        self.assertEqual(self.withdrawn(issue(HOMEBREW="torch", WHO="Its author")), {})
        self.assertEqual(self.withdrawn(issue(HOMEBREW="lamp", WHO=issues.RIGHTS)), {})
        self.assertEqual(self.withdrawn({**issue(HOMEBREW="lamp"), "pull_request": {}}), {})

    def test_a_withdrawal_is_answered(self):
        for user, answers, words, leaves in (
                (AUTHOR, {"HOMEBREW": "lamp"}, "is leaving the site", True), (OTHER, {"HOMEBREW": "lamp"}, "`bivouac-12`", False),
                (AUTHOR, {"HOMEBREW": "torch"}, "No sheet matches", False), (OTHER, {"HOMEBREW": "lamp", "WHO": issues.RIGHTS}, "taken down first", False)):
            one = issue(user, **answers)
            text, left = issues.withdrawal(one, issues.answers(one["body"]), [LAMP])
            self.assertIn(words, text)
            self.assertEqual(left, leaves)

    def proposed(self, known=(), user=OTHER, **answers) -> str:
        one = issue(user, "proposal", **{"REPOSITORY": "someone/lamp", "CONSOLE": "Nintendo Switch", "CATEGORY": "media", "SUMMARY": "Lights a lamp.", **answers})
        return issues.proposal(one, issues.answers(one["body"]), list(known))

    def sheet(self, text: str) -> dict:
        return json.loads(text.split("```json\n")[1].split("```")[0])

    def test_a_proposal_gets_a_draft_that_passes_the_checks(self):
        text = self.proposed()
        sheet = self.sheet(text)
        self.assertEqual(sheets.problems("lamp", sheet), [])
        self.assertEqual((sheet["summary"], sheet["category"], sheet["files"]), ("Lights a lamp", "media", [{"console": "switch", "file": "lamp-*.nro"}]))
        link = parse_qs(urlparse(text.split("as a new file](")[1].split(")")[0]).query)
        self.assertEqual((link["filename"], json.loads(link["value"][0])), (["apps/nintendo/switch/i-o/lamp.json"], sheet))

    def test_a_proposal_s_file_and_consoles(self):
        sheet = self.sheet(self.proposed(FILE="lamp-1.2.zip", CONSOLE="Both"))
        self.assertEqual(sheet["files"], [{"console": "switch", "file": "lamp-*.zip"}, {"console": "switch2", "file": "lamp-*.zip"}])
        self.releases = [release("lamp.nro", draft=True), release("early.nro", prerelease=True), release("notes.txt"), release("old.ovl")]
        self.assertEqual(self.sheet(self.proposed())["files"][0]["file"], "old.ovl")

    def test_a_proposal_for_a_playstation(self):
        self.releases = [release("lamp-1.2.nro", "lamp-1.2.pkg", "lamp-1.2.elf")]
        sheet = self.sheet(self.proposed(CONSOLE="PlayStation 4"))
        self.assertEqual(sheet["files"], [{"console": "ps4", "file": "lamp-*.pkg", "kind": "pkg"}])
        self.assertEqual(sheets.problems("lamp", sheet), [])
        self.releases = [release("lamp-1.2.elf", "lamp-1.2.zip")]
        self.assertEqual(self.sheet(self.proposed(CONSOLE="PlayStation 5"))["files"], [{"console": "ps5", "file": "lamp-*.zip", "kind": "app"}])
        self.releases = [release("lamp.nro")]
        self.assertIn("`.pkg`", self.proposed(CONSOLE="PlayStation 4"))

    def test_a_proposal_for_a_console_before_the_switch(self):
        for name, asked, console, kind in (("lamp.cia", "Nintendo 3DS", "n3ds", "cia"), ("lamp.zip", "Nintendo 3DS", "n3ds", "3dsx"),
                                           ("lamp.nds", "Nintendo DS", "nds", "nds"), ("lamp.dsi", "Nintendo DS", "nds", "nds"),
                                           ("lamp.wuhb", "Nintendo Wii U", "wiiu", "wuhb"), ("lamp.elf", "Nintendo Wii U", "wiiu", "hbl"), ("lamp.zip", "Nintendo Wii U", "wiiu", "rpx"),
                                           ("lamp.elf", "Nintendo Wii", "wii", "dol"), ("lamp.wad", "Nintendo Wii", "wii", "wad"),
                                           ("EBOOT.PBP", "PlayStation Portable", "psp", "pbp"), ("lamp.zip", "PlayStation Portable", "psp", "pbp"), ("lamp.prx", "PlayStation Portable", "psp", "prx"),
                                           ("lamp.zip", "Xbox", "xbox", "xbe"), ("lamp.iso", "Xbox", "xbox", "iso"), ("lamp.xex", "Xbox 360", "xbox360", "xex"), ("lamp.elf32", "Xbox 360", "xbox360", "xenon"),
                                           ("lamp.msixbundle", "Xbox One or Series", "xboxone", "msix"), ("lamp.zip", "Xbox One or Series", "xboxone", "msix"),
                                           ("lamp.pkg", "PlayStation 3", "ps3", "pkg"), ("lamp.zip", "PlayStation 3", "ps3", "pkg"), ("lamp.sprx", "PlayStation 3", "ps3", "sprx")):
            self.releases = [release(name)]
            sheet = self.sheet(self.proposed(CONSOLE=asked))
            self.assertEqual(sheet["files"], [{"console": console, "file": name, "kind": kind}])
            self.assertEqual(sheets.problems("lamp", sheet), [])

    def test_a_proposal_for_a_vita(self):
        for name, file, kind in (("lamp-1.2.vpk", "lamp-*.vpk", "vpk"), ("lamp.skprx", "lamp.skprx", "skprx")):
            self.releases = [release(name)]
            sheet = self.sheet(self.proposed(CONSOLE="PlayStation Vita"))
            self.assertEqual([(one["file"], one["kind"]) for one in sheet["files"]], [(file, kind)])
            self.assertEqual(sheets.problems("lamp", sheet), [])

    def test_a_proposal_for_a_television(self):
        self.releases = [release("org.lamp_1.2_all.ipk", "lamp-1.2.tpk", "lamp-1.2.wgt")]
        for asked, file, kind in (("webOS", "org.lamp_*_all.ipk", "ipk"), ("Tizen", "lamp-*.wgt", "wgt")):
            sheet = self.sheet(self.proposed(CONSOLE=asked))
            self.assertEqual([(one["file"], one["kind"]) for one in sheet["files"]], [(file, kind)])
            self.assertEqual(sheets.problems("lamp", sheet), [])

    def test_a_proposal_that_goes_no_further(self):
        self.assertIn("already has", self.proposed([LAMP]))
        with mock.patch.object(sheets, "withdrawn", return_value={7}):
            self.assertIn("left out", self.proposed())
        self.releases = [release("lamp.exe")]
        self.assertIn("None of the last releases", self.proposed())
        self.repository = None
        self.assertIn("no public repository", self.proposed())
        self.assertIn("not GitHub's", self.proposed(REPOSITORY="https://example.org/x/y"))

    def test_somebody_s_text_stays_text(self):
        self.releases = [release("a`@someone` [x](https://example.org).nro")]
        text = self.proposed(SUMMARY="``` @someone <img src=x> write to a@example.org")
        before, _, after = text.partition("```json\n")
        self.assertIn("`a'@someone' [x](https://example.org).nro`", before)
        self.assertEqual(after.count("```"), 1)
        self.assertNotIn("a@example.org", text)

    def test_one_comment_kept_up_to_date(self):
        ours = {"id": 5, "user": {"login": issues.BOT}, "body": issues.MARK + "\nold"}
        theirs = {"id": 4, "user": {"login": "someone"}, "body": issues.MARK + "\nold"}
        for comments, text, changed, calls in (([theirs], "old", True, 2), ([theirs, ours], "old", False, 1), ([theirs, ours], "new", True, 2)):
            with mock.patch.object(issues, "ask", return_value=comments) as ask:
                self.assertEqual(issues.say(12, text), changed)
                self.assertEqual(ask.call_count, calls)
                self.assertEqual(ask.call_args.kwargs.get("method") == "PATCH", text == "new")


class Withdraw(unittest.TestCase):
    def test_the_sheet_goes_and_its_repository_is_kept_out(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "site" / "summaries").mkdir(parents=True)
            torch = {**LAMP, "id": "torch", "summary": "Lights a torch", "needs": "A torch"}
            for sheet in (LAMP, torch):
                (root / sheets.place(sheet)).parent.mkdir(parents=True, exist_ok=True)
                withdraw.write(root / sheets.place(sheet), sheet)
            withdraw.write(root / "withdrawn.json", {"schema": 1, "withdrawn": []})
            withdraw.write(root / "site" / "summaries" / "fr.json", {"Lights a lamp": "Allume", "Lights a torch": "Allume", "A torch": "Une torche"})
            withdraw.withdraw("lamp", 12, root)
            self.assertEqual([sheet["id"] for sheet in sheets.load(root / "apps")], ["torch"])
            self.assertEqual(sheets.withdrawn(root), {7})
            self.assertEqual(list(json.loads((root / "site" / "summaries" / "fr.json").read_text())), ["Lights a torch", "A torch"])


if __name__ == "__main__":
    unittest.main()
