"""The quality scale: each rule's answers, the level they give, and the risks beside it."""
import unittest
from unittest import mock

import tests.builders  # noqa: F401  (it finds tools/)

import collect
import quality

TODAY, READ = "2026-12-25", "a" * 40


def app(files=({},), life=(), repository=(), **more) -> dict:
    """A homebrew that follows every rule, then what is changed in it."""
    return {"id": "lamp", "reviewed": "2026-12-20",
            "repository": {"url": "https://github.com/someone/lamp", "archived": False, "pushed": "2026-12-01", "license": "MIT", **dict(repository)},
            "files": [{"console": "switch", "status": "up-to-date", "digest_published": True, "attested": False, "by_workflow": True, "prerelease": False,
                       "version": "v2", "page": "https://github.com/someone/lamp/releases/tag/v2", "notes": "New", "firmware": None, **file} for file in files],
            "life": {"issues": 3, "discussions": False, "answered": {"asked": 4, "given": 2}, **dict(life)},
            "touches": {"read": READ, "changes": [], "listens": {"how": "no"}}, **more}


class Scale(unittest.TestCase):
    def rule(self, name: str, one: dict) -> str:
        return next(rule["status"] for rule in quality.quality(one, TODAY)["rules"] if rule["id"] == name)

    def test_a_level_asks_for_every_rule_below(self):
        level = lambda one: quality.quality(one, TODAY)["level"]   # noqa: E731
        self.assertEqual(level(app()), "summit")
        self.assertEqual(level(app([{"by_workflow": False}])), "ridge")
        self.assertEqual(level(app([{"digest_published": False}])), "trail")
        self.assertEqual(level(app(repository={"license": None})), "valley")

    def test_what_we_do_not_know_is_not_a_fault(self):
        for name, one in (("fingerprint", app([{"digest_published": False}])), ("built", app([{"by_workflow": None}])), ("guarded", app(touches=None)),
                          ("current", app([{"status": "not-verifiable"}])), ("firmware", app([{"console": "ps5", "status": None}])),
                          ("answers", app() | {"life": None}), ("reports", app() | {"life": None})):
            self.assertEqual(self.rule(name, one), "unknown", name)

    def test_a_console_whose_system_no_longer_changes(self):
        for console in quality.SETTLED:
            one = app([{"console": console, "status": None}])
            self.assertEqual((self.rule("current", one), self.rule("firmware", one)), ("exempt", "exempt"))

    def test_a_finished_project_is_not_abandoned(self):
        old = {"pushed": "2023-01-01"}
        self.assertEqual(self.rule("tended", app(repository=old)), "met")
        self.assertEqual(self.rule("tended", app(repository=old, life={"issues": 6})), "missing")
        self.assertEqual(self.rule("tended", app(repository=old, life={"issues": None})), "unknown")
        self.assertEqual(self.rule("tended", app(repository={"archived": True})), "missing")

    def test_what_does_not_concern_it(self):
        self.assertEqual(self.rule("firmware", app()), "exempt")
        self.assertEqual(self.rule("current", app([{"console": "ps4", "status": None}])), "exempt")
        self.assertEqual(self.rule("answers", app(life={"answered": {"asked": 0, "given": 0}})), "exempt")
        self.assertEqual(self.rule("answers", app(life={"answered": None})), "exempt")

    def test_both_files_must_follow_a_rule(self):
        self.assertEqual(self.rule("current", app([{}, {"console": "switch2", "status": "may-crash"}])), "missing")
        self.assertEqual(self.rule("built", app([{}, {"console": "switch2", "by_workflow": False}])), "missing")
        self.assertEqual(self.rule("built", app([{"by_workflow": False, "attested": True}])), "met")

    def test_an_open_door_has_its_proof(self):
        one = app(touches={"read": READ, "listens": {"how": "open", "where": "README.md#L3"}})
        found = next(rule for rule in quality.quality(one, TODAY)["rules"] if rule["id"] == "guarded")
        self.assertEqual((found["status"], found["source"], found["date"]),
                         ("missing", f"https://github.com/someone/lamp/blob/{READ}/README.md?plain=1#L3", "2026-12-20"))

    def test_how_far_it_goes(self):
        change = lambda *what: app(touches={"read": READ, "changes": [{"what": one, "where": "a.c#L1"} for one in what]})   # noqa: E731
        self.assertEqual([quality.reach(one) for one in (change("clocks", "saves", "system"), change("saves", "clocks"), change("clocks"), change(), app(touches=None))],
                         ["storage", "data", "running", "files", None])

    def test_risks_never_touch_the_level(self):
        risk = {"kind": "brick", "what": "It can brick", "protect": "Back up", "quote": "-", "source": "-", "date": TODAY}
        one = app()
        quality.add(one, {"risks": [risk]}, TODAY)
        self.assertEqual((one["quality"]["level"], one["risks"]), ("summit", [risk]))

    def test_an_old_file_is_a_risk_until_it_is_built_again(self):
        old = app([{"status": "may-crash"}])
        quality.add(old, {"risks": [{"kind": "brick"}]}, TODAY)
        self.assertEqual([risk["kind"] for risk in old["risks"]], ["brick", "crash"])
        self.assertEqual(quality.risks({}, app()["files"], TODAY), [])


class Unsaid(unittest.TestCase):
    RISK = {"kind": "crash", "quote": "It may crash the console.", "source": f"https://github.com/someone/lamp/blob/{READ}/README.md?plain=1#L3"}

    def gone(self, **answer) -> list:
        with mock.patch.object(collect, "download", **answer) as self.download:
            return collect.unsaid({"risks": [self.RISK]})

    def test_a_warning_still_there(self):
        self.assertEqual(self.gone(return_value=b"> **It may**\n> crash the `console`."), [])
        self.download.assert_called_with("https://raw.githubusercontent.com/someone/lamp/HEAD/README.md")

    def test_a_warning_its_author_removed(self):
        self.assertEqual(self.gone(return_value=b"All is well."), ["the crash risk"])
        self.assertEqual(self.gone(side_effect=collect.Problem("a file could not be downloaded (HTTP Error 404: Not Found)")), ["the crash risk"])

    def test_no_answer_concludes_nothing(self):
        self.assertEqual(self.gone(side_effect=collect.Problem("a file could not be downloaded (timed out)")), [])


if __name__ == "__main__":
    unittest.main()
