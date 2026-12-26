"""Which sheets the CI collects again."""

import json
import unittest

import tests.builders  # noqa: F401  (it finds tools/)

import reread


def sheet(**more: object) -> str:
    return json.dumps({"id": "lamp", "name": "Lamp", **more})


READ = {"touches": {"read": "a" * 40, "changes": []}}


class Reread(unittest.TestCase):
    def test_a_new_or_changed_sheet_is_read(self) -> None:
        sheets = {"new": (None, sheet()), "changed": (sheet(), sheet(license="MIT")), "both": (sheet(), sheet(license="MIT", **READ))}
        self.assertEqual(reread.chosen(sheets), ["both", "changed", "new"])

    def test_of_those_whose_code_was_read_a_few_are(self) -> None:
        light = {f"app-{one}": (sheet(), sheet(**READ)) for one in range(reread.SAMPLE + 30)}
        chosen = reread.chosen(light | {"new": (None, sheet())})
        self.assertEqual(len(chosen), reread.SAMPLE + 1)
        self.assertIn("new", chosen)
        self.assertEqual(chosen, reread.chosen({"new": (None, sheet())} | light))

    def test_a_sheet_that_does_not_parse_is_read(self) -> None:
        self.assertFalse(reread.same_but_touches("{", sheet()))
        self.assertFalse(reread.same_but_touches("[]", "[]"))


if __name__ == "__main__":
    unittest.main()
