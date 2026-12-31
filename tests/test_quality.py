"""The quality scale: each rule's answers, the level they give, and the risks beside it."""
import json
import pathlib
import unittest
from unittest import mock

import tests.builders  # noqa: F401  (it finds tools/)

import collect
import quality
import quality_page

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
    def test_an_open_door_counts_on_a_ps4_and_a_ps5_alone(self):
        door = {"read": READ, "changes": [], "listens": {"how": "open", "where": "a.c#L1"}}
        for console, points in (("ps4", 1), ("ps5", 1), ("switch", 0), ("webos", 0)):
            rules = quality.quality(app([{"console": console}], touches=door), TODAY)["rules"]
            self.assertEqual(next(one["weight"] for one in rules if one["id"] == "guarded"), points, console)

    def rule(self, name: str, one: dict) -> str:
        return next(rule["status"] for rule in quality.quality(one, TODAY)["rules"] if rule["id"] == name)

    def grade(self, one: dict) -> int | None:
        return quality.grade(one | {"quality": quality.quality(one, TODAY)})

    def test_the_grade_is_the_share_of_the_known_points(self):
        bare, unanswered = {"license": None}, {"answered": {"asked": 4, "given": 0}}
        self.assertEqual([self.grade(one) for one in (app(), app([{"notes": ""}]), app(repository=bare), app(repository=bare, life=unanswered),
                                                      app([{"notes": "", "prerelease": True, "by_workflow": False}], repository=bare, life=unanswered))],
                         [5, 4, 3, 2, 1])
        self.assertIsNone(quality.grade(app()))

    def test_five_asks_for_every_known_point_and_the_file_built_by_github(self):
        self.assertEqual([self.grade(app([{"by_workflow": False}])), self.grade(app([{"by_workflow": None}]))], [4, 4])

    def test_what_weighs_nothing_moves_nothing(self):
        for one in (app([{"digest_published": False}]), app([{"console": "ps5", "status": None}]),
                    app(touches={"read": READ, "listens": {"how": "open", "where": "README.md#L3"}})):
            self.assertEqual(self.grade(one), 5)

    def test_a_file_that_may_crash_or_an_archived_project_stops_at_two(self):
        for one in (app([{"status": "may-crash"}]), app(repository={"archived": True})):
            self.assertEqual(self.grade(one), quality.CAP)

    def test_the_word_the_open_format_had_follows_the_grade(self):
        word = lambda one: quality.quality(one, TODAY)["level"]   # noqa: E731
        self.assertEqual([word(app()), word(app([{"by_workflow": False}])), word(app(repository={"license": None})), word(app([{"status": "may-crash"}]))],
                         ["summit", "ridge", "trail", "valley"])

    def test_an_index_read_before_the_points_is_graded_from_its_answers(self):
        one = app()
        old = [{**{key: value for key, value in rule.items() if key != "weight"}, "level": "trail"} for rule in quality.quality(one, TODAY)["rules"]]
        one["quality"] = {"level": "valley", "rules": old}
        quality.restate(one)
        self.assertEqual(one["quality"], quality.quality(app(), TODAY))
        bare = app()
        quality.restate(bare)
        self.assertNotIn("quality", bare)

    def test_what_we_do_not_know_is_not_a_fault(self):
        for name, one in (("fingerprint", app([{"digest_published": False}])), ("built", app([{"by_workflow": None}])), ("guarded", app(touches=None)),
                          ("current", app([{"status": "not-verifiable"}])), ("firmware", app([{"console": "ps5", "status": None}])),
                          ("answers", app() | {"life": None}), ("reports", app() | {"life": None})):
            self.assertEqual(self.rule(name, one), "unknown", name)

    def test_a_file_that_cannot_be_looked_inside_holds_nothing_back(self):
        self.assertEqual(self.grade(app([{"status": "not-verifiable"}])), 5)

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
        one, silent = app(category="saves"), app(category="saves")
        quality.add(one, {"risks": [risk]}, TODAY)
        quality.add(silent, {}, TODAY)
        self.assertEqual((one["quality"]["level"], one["risks"]), ("summit", [risk]))
        self.assertEqual((quality.grade(one), quality.deep(one)), (quality.grade(silent), quality.deep(silent)))

    def test_no_grade_while_too_little_is_known(self):
        rules = lambda **said: {"quality": {"rules": [{"id": rule, "status": status} for rule, status in said.items()]}}   # noqa: E731
        self.assertEqual([quality.grade(rules(reports="met", license="met", notes="met")),       # 4 points known.
                          quality.grade(rules(reports="met", license="met")),                   # 3.
                          quality.grade(rules(reports="unknown", license="met", tended="met")),  # Its repository's life is not read.
                          quality.grade({"quality": {"rules": []}})], [4, 0, 0, None])

    def test_what_goes_deep_is_read_in_what_it_does(self):
        def does(category="tools", what=(), **more):
            return quality.deep(app(category=category, **{"touches": {"read": READ, "changes": [{"what": one, "where": "a.c#L1"} for one in what]}, **more}))
        self.assertEqual(does(), [])
        self.assertEqual(does(touches=None), [])                    # Nobody read it: nothing is guessed.
        self.assertEqual(does(what=["saves", "clocks"]), [])        # A player raises the clocks within the console's own.
        self.assertEqual(does("system", ["clocks"]), ["hardware"])
        self.assertEqual(does(purposes=["fan-control"]), ["hardware"])
        self.assertEqual(does(what=["system"], unlocks=True, warns=["firmware"]), ["start", "firmware", "system"])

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


class Sentences(unittest.TestCase):
    """An answer is said by its own sentence: what is not followed never reads as a yes."""

    def told(self, rule, status, **more):
        return quality_page.told({"id": rule, "status": status}, app(**more))

    def test_each_answer_has_its_sentence(self):
        self.assertEqual(self.told("license", "met"), "rule_q_license")
        self.assertEqual(self.told("license", "missing"), "rule_no_license")
        self.assertEqual(self.told("answers", "unknown"), "rule_unknown_answers")

    def test_with_two_files_one_of_them_is_enough(self):
        self.assertEqual(self.told("built", "missing", files=({}, {})), "rule_no_built_many")
        self.assertEqual(self.told("firmware", "unknown", files=({}, {})), "rule_unknown_firmware_many")
        self.assertEqual(self.told("license", "missing", files=({}, {})), "rule_no_license")

    def test_an_archive_is_not_a_year_without_a_change(self):
        self.assertEqual(self.told("tended", "missing"), "rule_no_tended")
        self.assertEqual(self.told("tended", "missing", repository={"archived": True}), "rule_no_tended_archived")

    def test_every_language_has_every_sentence(self):
        keys = {quality_page.told({"id": rule, "status": status}, app(files=files, repository={"archived": archived}))
                for rule in quality.RULES for status in ("met", "missing", "unknown") for files in (({},), ({}, {})) for archived in (False, True)}
        # What a rule can never answer has no sentence: a fingerprint is never missing, a licence never unknown.
        keys -= {f"rule_no_{rule}{end}" for rule in ("fingerprint", "firmware") for end in ("", "_many")}
        keys -= {f"rule_unknown_{rule}" for rule in ("stable", "license", "notes")}
        keys -= {"rule_unknown_stable_many"}
        for path in sorted((pathlib.Path(__file__).parents[1] / "site" / "i18n").glob("*.json")):
            with self.subTest(language=path.stem):
                self.assertEqual(keys - set(json.loads(path.read_text(encoding="utf-8"))), set())


if __name__ == "__main__":
    unittest.main()
