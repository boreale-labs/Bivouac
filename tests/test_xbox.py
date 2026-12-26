import copy
import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.builders import PNG, archive, container, disc, windows_program, xbe, xbox_app, xex, xpr
from tests.test_collect import SHEET, asset, release, repository
from tests.test_handheld import points

import collect
import table
import xbox

RED, GREEN = (255, 0, 0, 255), (0, 255, 0, 255)


class First(unittest.TestCase):
    def test_a_program_and_its_picture(self):
        for side in (64, 128):
            kind, icon = xbox.read(xbe(xpr(side)), "xbox", "xbe")
            width, seen = points(icon)
            self.assertEqual((kind, width, seen["first"], seen["last"], seen["right"]), ("xbe", side, GREEN, RED, RED))
        for held in (b"", b"XPR0", xpr()[:-9], xpr().replace(struct.pack("<I", 0x06600C00), struct.pack("<I", 0x06600600))):
            self.assertEqual(xbox.read(xbe(held), "xbox", "xbe"), ("xbe", None))

    def test_a_disc_opens_on_a_program(self):
        kind, icon = xbox.read(disc(xbe(xpr())), "xbox", "iso")
        self.assertEqual((kind, points(icon)[0]), ("iso", 64))
        self.assertEqual(xbox.read(disc(xbe(), b"other.xbe"), "xbox", "iso"), (None, None))
        self.assertEqual(xbox.read(disc(b"not a program"), "xbox", "iso"), (None, None))

    def test_the_picture_beside_a_program(self):
        held = archive({"lamp/default.xbe": xbe(), "lamp/icon.png": PNG, "readme.txt": b"x"})
        self.assertEqual(xbox.read(held, "xbox", "xbe"), ("xbe", PNG))


class Second(unittest.TestCase):
    def test_programs_and_plugins(self):
        self.assertEqual([xbox.read(data, "xbox360", "xex")[0] for data in (xex(), xex(9), b"XEX2")], ["xex", "plugin", None])

    @unittest.skipUnless(shutil.which("7z"), "needs 7z")
    def test_a_7z(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "lamp.xex").write_bytes(xex())
            subprocess.run(["7z", "a", "lamp.7z", "lamp.xex"], cwd=folder, check=True, capture_output=True)
            self.assertEqual(xbox.read((Path(folder) / "lamp.7z").read_bytes(), "xbox360", "xex")[0], "xex")

    def test_a_program_for_xell(self):
        header = lambda size, machine: b"\x7fELF" + bytes((size, 2, 1)) + bytes(9) + struct.pack(">HH", 2, machine) + bytes(40)   # noqa: E731
        self.assertEqual([xbox.read(data, "xbox360", "xenon")[0] for data in (header(1, 20), header(2, 21), header(1, 40))], ["xenon", "xenon", None])

    def test_a_container_and_its_picture(self):
        self.assertEqual([xbox.read(data, "xbox360", "stfs") for data in (container(PNG), container())], [("stfs", PNG), ("stfs", None)])
        self.assertEqual(xbox.read(archive({"Content/584111F7/000D0000/0123ABCD": container(PNG)}), "xbox360", "stfs"), ("stfs", PNG))


class Later(unittest.TestCase):
    def test_an_app_these_consoles_take(self):
        self.assertEqual(xbox.read(xbox_app(icon=PNG), "xboxone", "msix"), ("msix", PNG))
        self.assertEqual(xbox.read(xbox_app("Xbox", "neutral"), "xboxone", "msix"), ("msix", None))
        for data in (xbox_app("Desktop"), xbox_app(machine="arm64"), xbox_app(machine="x86"), archive({"readme.txt": b"x"})):
            self.assertEqual(xbox.read(data, "xboxone", "msix"), (None, None))

    def test_a_bundle_has_one_for_them(self):
        bundle = lambda *machines: archive({"AppxMetadata/AppxBundleManifest.xml": b"x", **{f"lamp_{one}.appx": xbox_app(machine=one, icon=PNG) for one in machines}})   # noqa: E731
        self.assertEqual(xbox.read(bundle("arm", "x64"), "xboxone", "msix"), ("msix", PNG))
        self.assertEqual(xbox.read(bundle("arm", "x86"), "xboxone", "msix"), (None, None))
        self.assertEqual(xbox.read(archive({"lamp/lamp.msixbundle": bundle("x64"), "lamp/lamp.cer": b"x"}), "xboxone", "msix"), ("msix", PNG))

    def test_a_program(self):
        self.assertEqual([xbox.read(windows_program(machine), "xboxone", "exe")[0] for machine in (0x8664, 0x14C)], ["exe", None])


class All(unittest.TestCase):
    def test_a_file_is_for_one_of_them(self):
        for data, console in ((xbe(), "xbox360"), (xex(), "xbox"), (xbox_app(), "xbox"), (container(), "xboxone")):
            self.assertEqual(xbox.read(data, console, "xbe"), (None, None))

    def test_an_archive_answers_with_what_the_sheet_says(self):
        both = archive({"lamp.xex": xex(), "plugins/lamp.xex": xex(9)})
        self.assertEqual([xbox.read(both, "xbox360", kind)[0] for kind in ("xex", "plugin", "stfs")], ["xex", "plugin", "xex"])
        inside = archive({"lamp.zip": archive({"default.xbe": xbe()})})
        self.assertEqual(xbox.read(inside, "xbox", "xbe"), ("xbe", None))
        self.assertEqual(xbox.read(archive({"more.zip": inside}), "xbox", "xbe"), (None, None))

    def test_a_damaged_file_is_read_without_a_crash(self):
        for whole, console in ((xbe(xpr()), "xbox"), (disc(xbe(xpr())), "xbox"), (xex(), "xbox360"), (container(PNG), "xbox360"), (xbox_app(icon=PNG), "xboxone"), (windows_program(), "xboxone")):
            for end in range(0, len(whole), max(1, len(whole) // 60)):
                xbox.read(whole[:end], console, "xbe")
                xbox.read(whole[:end] + b"\xff" * 9 + whole[end + 9:], console, "xbe")


class Collect(unittest.TestCase):
    def look(self, data: bytes, console: str, kind: str) -> dict:
        sheet = {**copy.deepcopy(SHEET), "files": [{"console": console, "file": f"lamp-*.{kind}", "kind": kind}]}
        with mock.patch.object(collect, "download", return_value=data), mock.patch.object(collect, "attested", return_value=None):
            return collect.app(sheet, repository(release("v1", asset(f"lamp-1.{kind}", data))), None)

    def test_the_facts_and_the_table(self):
        for data, console, kind, title in ((xbe(), "xbox", "xbe", "Xbox"), (xex(), "xbox360", "xex", "Xbox 360"), (xbox_app(), "xboxone", "msix", "Xbox One and Xbox Series"), (b"x", "xbox", "flash", "Xbox")):
            app = self.look(data, console, kind)
            self.assertEqual((app["files"][0]["kind"], app["files"][0]["status"]), (kind, None))
            self.assertIn(f"## {title}\n\n| Homebrew | What it does | Kind of file |", table.page([app], "2026-12-26"))

    def test_the_file_is_what_the_sheet_says(self):
        with self.assertRaisesRegex(collect.Problem, "kind of file"):
            self.look(xex(9), "xbox360", "xex")


if __name__ == "__main__":
    unittest.main()
