"""The camps' gallery (tools/camps.py): what of an issue is shown, whose, and what the answer closes."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import camps  # noqa: E402

KNOWN = {("switch", name): name.title() for name in ("lamp", "map", "rope", "tent")} | {("ps5", "axe"): "Axe"}


def issue(number=1, said="switch=lamp,map,rope", user=1, **more) -> dict:
    return {"number": number, "body": f"### Camp\n\n{said}\n", "state": "open", "labels": [{"name": "camp"}], "created_at": "2027-01-02T10:00:00Z",
            "html_url": f"https://github.com/o/r/issues/{number}", "user": {"id": user, "login": f"u{user}", "type": "User"}, **more}


class Camps(unittest.TestCase):
    def test_only_listed_homebrews_are_read_and_nothing_else_written(self):
        body = "### Camp\n\nhttps://x/camp/#switch=lamp,gone,lamp&ps5=axe&zz=lamp\n\nbuy my thing\n"
        self.assertEqual(camps.recognised(body, KNOWN), [["switch", "lamp", "Lamp"], ["ps5", "axe", "Axe"]])
        self.assertEqual(camps.recognised("switch=lamp,map,rope", KNOWN), [])
        self.assertEqual(camps.recognised("### Camp\n\nswitch%3Dlamp%2Cmap%26ps5%3Daxe", KNOWN), [["switch", "lamp", "Lamp"], ["switch", "map", "Map"], ["ps5", "axe", "Axe"]])
        shown = camps.gather([issue(said="switch=lamp,map,rope\n\nrude words", title="rude")], KNOWN)
        self.assertNotIn("rude", str(shown))

    def test_one_camp_an_account_the_latest_and_never_too_small(self):
        found = camps.gather([issue(4, user=2), issue(3, "switch=lamp"), issue(2, "switch=lamp,map,tent"), issue(1)], KNOWN)
        self.assertEqual([camp["url"][-1] for camp in found["camps"]], ["4", "2"])
        self.assertEqual(camps.gather([issue(user=1, said="switch=lamp,map")], KNOWN)["camps"], [])
        bot = issue()
        bot["user"]["type"] = "Bot"
        self.assertEqual(camps.gather([bot], KNOWN)["camps"], [])

    def test_nothing_is_preferred_before_there_are_enough_camps(self):
        few = [issue(n, user=n) for n in range(1, camps.ENOUGH)]
        self.assertEqual(camps.gather(few, KNOWN)["preferred"], [])
        enough = [*few, issue(99, "switch=lamp,map,tent", user=99)]
        self.assertEqual(camps.gather(enough, KNOWN)["preferred"],
                         [["switch", "lamp", "Lamp", 10], ["switch", "map", "Map", 10], ["switch", "rope", "Rope", 9]])

    def answered(self, opened: dict, others=()):
        closed, said = [], {}

        def ask(url, data=None, method=None, **_):
            if method == "PATCH":
                closed.append((int(url.rsplit("/", 1)[1]), data["state_reason"]))
                return {}
            return [opened, *others] if "labels=camp" in url else opened

        camps.answer(opened["number"], KNOWN, ask, lambda number, text: said.__setitem__(number, text))
        return closed, said

    def test_the_answer_closes_what_is_not_shown_and_what_is_replaced(self):
        closed, said = self.answered(issue(5, "switch=lamp"))
        self.assertEqual(closed, [(5, "not_planned")])
        self.assertIn("not shown", said[5])
        closed, said = self.answered(issue(5), [issue(3), issue(4, user=2), issue(6)])
        self.assertEqual(closed, [(3, "completed")])
        self.assertIn("close this issue", said[5])
        self.assertEqual(said[3], "Replaced by #5.")

    def test_another_issue_is_left_alone(self):
        self.assertEqual(self.answered(issue(labels=[{"name": "bug"}])), ([], {}))
        self.assertEqual(self.answered(issue(state="closed")), ([], {}))

    def test_the_form_asks_what_is_read(self):
        form = (ROOT / ".github/ISSUE_TEMPLATE/camp.yml").read_text(encoding="utf-8")
        self.assertIn(f"labels: [{camps.LABEL}]", form)
        self.assertIn(f"label: {camps.FIELD}\n", form)
        self.assertIn("id: camp", form)


if __name__ == "__main__":
    unittest.main()
