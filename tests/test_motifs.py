"""Each category has its thing at the camp (tools/motifs.py), and the cards' stylesheet names it."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import motifs  # noqa: E402
import sheets  # noqa: E402


class Motifs(unittest.TestCase):
    def test_each_category_has_one(self):
        self.assertEqual(sorted(motifs.MOTIFS), sorted(sheets.CATEGORIES))

    def test_the_stylesheet_names_each(self):
        styles = motifs.styles()
        for category in sheets.CATEGORIES:
            self.assertIn(f".motif-{category} {{ --motif: url(", styles)


if __name__ == "__main__":
    unittest.main()
