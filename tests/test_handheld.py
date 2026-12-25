import copy
import hashlib
import shutil
import struct
import subprocess
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest import mock

from tests.builders import archive, cia, nds, smdh, threedsx
from tests.test_collect import SHEET, asset, release, repository

import collect
import handheld
import table

RED, GREEN, CLEAR = (255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 0, 0)


def points(png: bytes) -> tuple[int, dict]:
    """A picture's side, and the colours of its corners."""
    side, = struct.unpack_from(">I", png, 16)
    at = png.index(b"IDAT")
    size, = struct.unpack_from(">I", png, at - 4)
    rows = zlib.decompress(png[at + 4:at + 4 + size])
    point = lambda x, y: tuple(rows[y * (side * 4 + 1) + 1 + x * 4:][:4])   # noqa: E731
    return side, {"first": point(0, 0), "last": point(side - 1, side - 1), "right": point(side - 1, 0)}


class Read(unittest.TestCase):
    def test_a_program_for_the_launcher(self):
        self.assertEqual(handheld.read(threedsx(), "3dsx"), ("3dsx", None))
        kind, icon = handheld.read(threedsx(smdh()), "3dsx")
        self.assertEqual((kind, points(icon)), ("3dsx", (192, {"first": GREEN, "last": RED, "right": RED})))

    def test_a_title_and_where_its_icon_is(self):
        for data in (cia(smdh()), cia(inside=smdh())):
            kind, icon = handheld.read(data, "cia")
            self.assertEqual((kind, points(icon)[1]["first"]), ("cia", GREEN))
        self.assertEqual(handheld.read(cia(), "cia"), ("cia", None))
        self.assertEqual(handheld.read(cia(smdh(0x07E0)), "cia"), ("cia", None))         # one colour: nothing was drawn

    def test_a_ds_program(self):
        kind, icon = handheld.read(nds(), "nds")
        self.assertEqual((kind, points(icon)), ("nds", (192, {"first": CLEAR, "last": RED, "right": RED})))
        self.assertEqual(handheld.read(nds(drawn=False), "nds"), ("nds", None))
        self.assertEqual(handheld.read(b"M" + nds()[1:], "nds"), (None, None))             # its checksum is another's

    def test_a_plugin_and_what_starts_first(self):
        self.assertEqual(handheld.read(b"3GX$0002" + bytes(64), "3gx"), ("3gx", None))
        self.assertEqual(handheld.read(b"FIRM" + bytes(0x200), "firm"), ("firm", None))

    def test_an_archive_answers_with_what_the_sheet_says(self):
        both = archive({"lamp.cia": cia(smdh()), "3ds/lamp/lamp.3dsx": threedsx(smdh()), "readme.txt": b"x"})
        self.assertEqual([handheld.read(both, kind)[0] for kind in ("cia", "3dsx", "firm")], ["cia", "3dsx", "cia"])
        self.assertEqual(handheld.read(archive({"readme.txt": b"x", "fake.nds": b"x"}), "nds"), (None, None))

    @unittest.skipUnless(shutil.which("7z"), "7z is not there")
    def test_a_7z(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "lamp.NDS").write_bytes(nds())
            subprocess.run(["7z", "a", "lamp.7z", "lamp.NDS"], cwd=folder, check=True, capture_output=True)
            self.assertEqual(handheld.read((Path(folder) / "lamp.7z").read_bytes(), "nds")[0], "nds")

    def test_a_damaged_file_is_read_without_a_crash(self):
        for whole in (threedsx(smdh()), cia(smdh()), nds(), archive({"lamp.nds": nds()})):
            for end in range(0, len(whole), 997):
                handheld.read(whole[:end], "cia")
                handheld.read(whole[:end] + b"\xff" * 9 + whole[end + 9:], "nds")


class Collect(unittest.TestCase):
    def look(self, data: bytes, console="n3ds", kind="cia") -> dict:
        sheet = {**copy.deepcopy(SHEET), "files": [{"console": console, "file": f"lamp-*.{kind}", "kind": kind}]}
        with mock.patch.object(collect, "download", return_value=data), mock.patch.object(collect, "attested", return_value=None):
            return collect.app(sheet, repository(release("v1", asset(f"lamp-1.{kind}", data))), None)

    def test_the_facts_of_a_file(self):
        file = self.look(cia())["files"][0]
        self.assertEqual((file["kind"], file["status"], file["programs"], file["sha256"]), ("cia", None, [], hashlib.sha256(cia()).hexdigest()))

    def test_the_file_is_what_the_sheet_says(self):
        with self.assertRaisesRegex(collect.Problem, "kind of file"):
            self.look(threedsx())

    def test_the_table(self):
        self.assertIn("## Nintendo DS\n\n| Homebrew | What it does | Kind of file |", table.page([self.look(nds(), "nds", "nds")], "2026-12-25"))


if __name__ == "__main__":
    unittest.main()
