import sys
import unittest
import xml.dom.minidom
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "library" / "boreale-site"), str(ROOT / "tools")]


@unittest.skipUnless((ROOT / "library" / "boreale-site" / "boreale_site").is_dir(), "library/boreale-site is not checked out")
class Standins(unittest.TestCase):
    """The camp a homebrew without an icon shows: one drawing for each category, everywhere it is named."""

    def test_every_category_has_its_camp(self):
        import site_art
        css = (ROOT / "site" / "assets" / "site.css").read_text(encoding="utf-8")
        offline = (ROOT / "site" / "assets" / "offline.js").read_text(encoding="utf-8")
        self.assertEqual(set(site_art.motifs.MOTIFS), set(site_art.TILES))
        for category, hue in site_art.HUES.items():
            self.assertRegex(css, rf"\.c-{category} \{{ --hue: {hue}; \}}")
            self.assertIn(f'"assets/standin/{category}.svg"', offline)
            self.assertTrue(category == "system" or f'url("standin/{category}.svg")' in css)
            xml.dom.minidom.parseString(site_art.standin(category))
