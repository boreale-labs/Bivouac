"""Bivouac's own captures: which recipes run, and what is left when one fails."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import tests.builders  # noqa: F401  (it finds tools/)

try:
    import capture
except ImportError:
    capture = None


@unittest.skipUnless(capture, "Pillow is not installed")
class Captures(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "lamp.sh").write_text("# packages: make xvfb\n")
        (self.root / "torch.sh").write_text("# packages: xvfb zip\n")
        for patch in (mock.patch.object(capture, "RECIPES", self.root), mock.patch("builtins.print")):
            self.said = patch.start()
            self.addCleanup(patch.stop)

    def take(self, version: str, out: str, *more, fails=False) -> tuple[int, dict]:
        """One run over an index where both are at that version."""
        (self.root / "index.json").write_text(json.dumps({"schema": 1, "apps": [
            {"id": name, "repository": {"name": f"someone/{name}"}, "files": [{"version": version}]} for name in ("lamp", "torch")]}))

        def run(recipe, repository, version, folder):
            if fails:
                raise subprocess.CalledProcessError(1, "make")
            (folder / "1.png").write_bytes(version.encode())

        with mock.patch.object(capture, "run", side_effect=run) as self.ran, mock.patch.object(sys, "argv", ["capture.py", *([str(self.root / out)] if out else []), "--data", str(self.root), *more]):
            code = capture.main()
        return code, json.loads((self.root / out / "captures.json").read_text())["apps"] if out else {}

    def test_only_a_new_version_or_another_recipe_runs(self):
        self.take("v1", "a")
        self.assertEqual(self.ran.call_count, 2)
        _, made = self.take("v1", "b", "--last", str(self.root / "a"))
        self.assertEqual((self.ran.call_count, made["lamp"]["files"]), (0, ["lamp/1.png"]))
        self.assertTrue((self.root / "b" / "lamp" / "1.png").is_file())
        (self.root / "lamp.sh").write_text("# packages: make zip\n")
        self.take("v1", "", "--last", str(self.root / "a"), "--packages")
        self.said.assert_called_with("make zip")
        self.take("v1", "c", "--last", str(self.root / "a"))
        self.assertEqual(self.ran.call_count, 1)

    def test_one_that_fails_leaves_the_last_captures(self):
        self.take("v1", "a")
        code, made = self.take("v2", "b", "--last", str(self.root / "a"), fails=True)
        self.assertEqual((code, made["lamp"]["version"], (self.root / "b" / "lamp" / "1.png").read_bytes()), (0, "v1", b"v1"))
        code, made = self.take("v2", "c", "--only", "lamp", fails=True)               # A pull request's: it says so.
        self.assertEqual((code, made), (1, {}))

    def test_a_screen_with_nothing_on_it(self):
        image = capture.Image.new("RGB", (1280, 720), "#101010")
        image.save(self.root / "a.png")
        self.assertTrue(capture.blank(self.root / "a.png"))
        image.paste("#ffffff", (0, 0, 640, 360))
        image.save(self.root / "b.png")
        self.assertFalse(capture.blank(self.root / "b.png"))

    def test_where_it_leaves_its_pictures_does_not_depend_on_where_it_runs(self):
        with mock.patch.object(capture.subprocess, "run") as ran, self.assertRaises(ValueError):
            capture.run(self.root / "lamp.sh", "someone/lamp", "v1", Path("out/lamp"))
        self.assertTrue(Path(ran.call_args.kwargs["env"]["OUT"]).is_absolute())

    def test_a_blank_screen_or_none_is_no_capture(self):
        with mock.patch.object(capture.subprocess, "run"), self.assertRaises(ValueError):
            capture.run(self.root / "lamp.sh", "someone/lamp", "v1", self.root / "none")


if __name__ == "__main__":
    unittest.main()
