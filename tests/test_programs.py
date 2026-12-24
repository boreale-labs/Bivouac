import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.builders import CURRENT, LIBNX, SWITCH2, archive, nro, nsp

import programs


class Read(unittest.TestCase):
    def test_the_mark(self):
        self.assertEqual(programs.read(nro()), {"format": "nro", "mark": "current", "switch2": False})
        self.assertEqual(programs.read(nro(LIBNX))["mark"], "old")

    def test_another_toolchain_says_nothing(self):
        self.assertEqual(programs.read(nro(())), {"format": "nro", "mark": "unknown", "switch2": None})

    def test_switch2(self):
        self.assertEqual(programs.read(nro(SWITCH2)), {"format": "nro", "mark": "current", "switch2": True})

    def test_a_mark_further_in_the_file_is_not_its_own(self):
        self.assertEqual(programs.read(nro(LIBNX) + b"LNY2" + b"\1\0\0\0" * 2)["mark"], "old")

    def test_system_modules(self):
        for packed in (True, False):
            self.assertEqual(programs.read(nsp(CURRENT, packed)), {"format": "nsp", "mark": "current", "switch2": False})
            self.assertEqual(programs.read(nsp(LIBNX, packed))["mark"], "old")

    def test_broken_files(self):
        self.assertEqual(programs.read(b""), {"format": None, "mark": "unknown", "switch2": None})
        for whole in (nro(), nsp()):
            for cut in range(0, len(whole), 7):
                self.assertIn(programs.read(whole[:cut])["mark"], ("unknown", "old", "current"))

    def test_lz4_matches(self):
        # 4 letters, then 8 more copied from 4 back
        self.assertEqual(programs.lz4(b"\x44abcd\x04\x00", 12), b"abcd" * 3)
        for bad in (b"\x44abcd\x09\x00", b"\x44ab", b"\x44abcd\x00\x00"):
            with self.assertRaises(programs.Unreadable):
                programs.lz4(bad, 12)


class Inside(unittest.TestCase):
    def test_a_program_is_itself(self):
        self.assertEqual(list(programs.inside("a.nro", b"x")), ["a.nro"])

    def test_an_archive(self):
        data = archive({"switch/a.nro": nro(), "README.md": b"x", "atmosphere/contents/01/exefs.nsp": nsp()})
        self.assertEqual(sorted(programs.inside("a.zip", data)), ["atmosphere/contents/01/exefs.nsp", "switch/a.nro"])

    def test_not_an_archive(self):
        with self.assertRaises(programs.Unreadable):
            programs.inside("a.zip", b"<html>")

    @unittest.skipUnless(shutil.which("7z"), "needs 7z")
    def test_a_7z(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "a.nro").write_bytes(nro())
            (Path(folder) / "note.txt").write_text("x")
            subprocess.run(["7z", "a", "a.7z", "a.nro", "note.txt"], cwd=folder, check=True, capture_output=True)
            self.assertEqual(programs.inside("a.7z", (Path(folder) / "a.7z").read_bytes()), {"a.nro": nro()})


if __name__ == "__main__":
    unittest.main()
