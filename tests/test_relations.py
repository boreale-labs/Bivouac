"""What homebrews are to one another: worked out both ways, never supposed."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import relations  # noqa: E402

TODAY = "2026-12-25"
SAID = {"quote": "It says so.", "source": f"https://github.com/example/lamp/blob/{'a' * 40}/README.md?plain=1#L3"}


def app(name, purposes=("light",), level="trail", tended="met", pushed="2026-12-01", status="up-to-date", console="switch", archived=False, **more) -> dict:
    return {"id": name, "name": name, "purposes": list(purposes), "files": [{"console": console, "status": status, "inside": {"modules": more.pop("modules", [])}}],
            "repository": {"name": f"example/{name}", "url": f"https://github.com/example/{name}", "archived": archived, "pushed": pushed},
            "quality": {"level": level, "rules": [{"id": "tended", "status": tended}]}, "risks": [], **more}


def said(kind, to) -> dict:
    return {"kind": kind, "to": to, **SAID}


def worked(*apps, **written) -> dict:
    relations.add(list(apps), {name: {"relations": some} for name, some in written.items()}, TODAY)
    return {one["id"]: one for one in apps}


def ids(entries) -> list:
    return [one["id"] for one in entries]


class Upkeep(unittest.TestCase):
    def test_a_finished_project_is_not_abandoned(self):
        old = "2023-01-01"
        found = worked(app("a"), app("b", pushed=old), app("c", pushed=old, tended="missing"), app("d", archived=True), app("e", tended="unknown"))
        self.assertEqual([one["upkeep"]["state"] for one in found.values()], ["active", "finished", "unmaintained", "archived", "unknown"])
        self.assertNotIn("replacements", found["b"]["links"])


class Links(unittest.TestCase):
    def test_similar_puts_the_scale_before_closeness(self):
        found = worked(app("lamp", ("light", "torch")), app("near", ("light", "torch")), app("best", level="summit"), app("crash", level="summit", status="may-crash"),
                       app("a-risky", level="summit", risks=[{"kind": "brick"}]), app("else", ("sound",)), app("ps5", console="ps5"))
        self.assertEqual(ids(found["lamp"]["links"]["similar"]), ["a-risky", "best", "near", "crash"])

    def test_one_of_two_is_enough_and_both_know_it(self):
        found = worked(app("menu"), app("one", ()), app("two", ()), menu=[said("needs", ["one", "two"])])
        self.assertEqual(ids(found["menu"]["links"]["needs"][0]["any"]), ["one", "two"])
        self.assertEqual(found["two"]["links"]["needed_by"], [{"id": "menu", "one_of": True}])

    def test_what_stands_in_for_what_is_needed_is_offered_too(self):
        found = worked(app("game", ()), app("old", archived=True), app("new"), game=[said("needs", ["old"])], new=[said("stands_in_for", ["old"])])
        self.assertEqual(ids(found["game"]["links"]["needs"][0]["any"]), ["new", "old"])
        self.assertEqual(found["old"]["links"]["replacements"][0]["how"], "stand_in")
        self.assertEqual(found["new"]["links"]["replaces"], [{"id": "old", "how": "stand_in"}])

    def test_the_successor_then_the_fork_then_the_alternative(self):
        found = worked(app("old", archived=True), app("fork", life={"origin": {"name": "Example/Old"}}), app("other"), app("far", ("light", "a", "b", "c")),
                       app("dead", archived=True), old=[said("successor", {"name": "New"})])
        self.assertEqual([(one.get("id", one.get("name")), one["how"]) for one in found["old"]["links"]["replacements"]],
                         [("New", "successor"), ("fork", "fork"), ("other", "alternative")])

    def test_a_fork_says_what_it_adds_on_both_sheets(self):
        adds = said("fork_of", ["lamp"]) | {"adds": "Keeps its settings"}
        found = worked(app("lamp"), app("plain", level="valley"), app("bright", level="summit"), app("other"), plain=[adds], bright=[adds])
        self.assertEqual(found["lamp"]["links"]["forks"], [{"id": name, "adds": "Keeps its settings", **SAID} for name in ("bright", "plain")])
        self.assertEqual(found["plain"]["links"]["fork_of"], [{"id": "lamp", "adds": "Keeps its settings", **SAID}])
        self.assertEqual(ids(found["lamp"]["links"]["similar"]), ["other"])
        self.assertNotIn("replacements", found["lamp"]["links"])

    def test_a_fork_of_one_that_ended_takes_its_place(self):
        adds = said("fork_of", ["lamp"]) | {"adds": "Keeps its settings"}
        found = worked(app("lamp", archived=True), app("bright"), app("left", archived=True), bright=[adds], left=[adds])
        self.assertEqual(found["lamp"]["links"]["replacements"], [{"id": "bright", "how": "fork", "adds": "Keeps its settings", **SAID}])
        self.assertEqual(ids(found["lamp"]["links"]["forks"]), ["bright", "left"])
        self.assertEqual([(one["id"], one["how"]) for one in found["left"]["links"]["replacements"]], [("bright", "alternative")])

    def test_two_modules_of_one_number_conflict(self):
        found = worked(app("a", modules=[{"id": "42"}]), app("b", modules=[{"id": "42"}]), app("c", console="switch2", modules=[{"id": "42"}]))
        self.assertEqual(ids(found["a"]["links"]["conflicts"]), ["b"])
        self.assertNotIn("conflicts", found["c"]["links"])

    def test_a_version_is_the_same_project_and_a_port_is_not(self):
        found = worked(app("four", console="ps4"), app("five", console="ps5"), app("port"), four=[said("same_project", ["five"])], port=[said("port_of", ["four"])])
        self.assertEqual(ids(found["five"]["links"]["versions"]), ["four"])
        self.assertEqual(ids(found["four"]["links"]["ports"]), ["port"])
        self.assertEqual(ids(found["port"]["links"]["port_of"]), ["four"])
        self.assertNotIn("versions", found["port"]["links"])

    def test_one_that_left_is_not_named(self):
        self.assertEqual(worked(app("a", ()), a=[said("needs", ["gone"])])["a"]["links"], {})

    def test_a_project_named_by_its_address_is_its_sheet(self):
        found = worked(app("a", ()), app("b", ()), a=[said("works_with", {"name": "B", "url": "https://github.com/Example/B"})])
        self.assertEqual(ids(found["b"]["links"]["works_with"]), ["a"])


class Written(unittest.TestCase):
    def test_a_fork_says_what_it_adds(self):
        good = said("fork_of", ["torch"]) | {"adds": "Keeps its settings"}
        self.assertTrue(relations.relation(good, "lamp"))
        self.assertTrue(relations.relation(good | {"source": f"https://github.com/example/lamp/commit/{'a' * 40}"}, "lamp"))
        for wrong in ({"adds": ""}, {"adds": "It ends with a stop."}, {"adds": "a" * 101}, {"kind": "port_of"}, {"source": "https://github.com/example/lamp/commit/abc"}):
            self.assertFalse(relations.relation(good | wrong, "lamp"), wrong)
        self.assertFalse(relations.relation(said("fork_of", ["torch"]), "lamp"))

    def test_a_relation_has_its_proof(self):
        good = said("needs", ["torch"])
        self.assertTrue(relations.relation(good, "lamp"))
        for wrong in ({"quote": ""}, {"source": "https://example.org/a"}, {"source": "https://github.com/a/b/blob/main/README.md"}, {"kind": "likes"}, {"to": ["lamp"]}, {"to": []},
                      {"to": {"name": "x", "url": "https://example.org/x"}}):
            self.assertFalse(relations.relation({**good, **wrong}, "lamp"), wrong)

    def test_between_sheets(self):
        sheet = lambda owner, *some: {"repository": {"name": f"{owner}/x"}, "relations": list(some)}   # noqa: E731
        self.assertEqual(relations.between({"a": sheet("me", said("same_project", ["b"])), "b": sheet("Me")}), [])
        self.assertEqual(len(relations.between({"a": sheet("me", said("same_project", ["b"])), "b": sheet("you")})), 1)
        self.assertEqual(len(relations.between({"a": sheet("me", said("needs", ["none"]))})), 1)


if __name__ == "__main__":
    unittest.main()
