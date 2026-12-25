import copy
import hashlib
import unittest
from unittest import mock

from tests.builders import PNG, archive, package
from tests.test_collect import SHEET, asset, release, repository

import collect
import playstation
import table

APP = {"Lamp/eboot.bin": b"x", "Lamp/sce_sys/param.json": b"{}", "Lamp/sce_sys/icon0.png": PNG}


class Read(unittest.TestCase):
    def test_kinds(self):
        for data, kind, icon in (
                (package(), "pkg", PNG), (package(None), "pkg", None), (package(b"GIF8"), "pkg", None), (b"\x7fFIH" + bytes(64), "pkg", None),
                (b"\x7fELF" + bytes(64), "elf", None), (b"\x4f\x15\x3d\x1d" + bytes(64), "prx", None),
                (archive(APP), "app", PNG), (archive({name[5:]: data for name, data in APP.items()}), "app", PNG),
                (archive({"plugins/lamp.prx": b"x"}), "prx", None), (archive({"eboot.bin": b"x"}), None, None),
                (archive({"Lamp/lamp.elf": b"\x7fELF" + bytes(64), "config.ini": b"x"}), "elf", None), (archive({"lamp.elf": b"x"}), None, None),
                (archive({"readme.txt": b"x"}), None, None), (bytes(64), None, None), (b"", None, None)):
            self.assertEqual(playstation.read(data), (kind, icon), data[:8])

    def test_a_damaged_file_is_read_without_a_crash(self):
        for whole in (package(), archive(APP)):
            for end in range(0, len(whole), 7):
                playstation.read(whole[:end])
        self.assertEqual(playstation.read(b"\x7fCNT" + b"\xff" * 64), ("pkg", None))


class Collect(unittest.TestCase):
    def look(self, data: bytes, kind="pkg", **changes) -> dict:
        self.sheet = {**copy.deepcopy(SHEET), "files": [{"console": "ps4", "file": "lamp-*.pkg", "kind": kind, "firmware": {"source": "Tested on 9.00."}}]}
        self.facts = repository(release("v1", {**asset("lamp-1.pkg", data), **changes}))
        with mock.patch.object(collect, "download", return_value=data) as self.download, mock.patch.object(collect, "attested", return_value=None):
            return collect.app(self.sheet, self.facts, None)

    def test_the_facts_of_a_file(self):
        file = self.look(package())["files"][0]
        self.assertEqual((file["kind"], file["status"], file["programs"], file["inside"], file["opened"]), ("pkg", None, [], None, True))
        self.assertEqual((file["sha256"], file["firmware"]), (hashlib.sha256(package()).hexdigest(), {"source": "Tested on 9.00."}))

    def test_the_file_is_what_the_sheet_says(self):
        for data, kind in ((b"\x7fELF", "pkg"), (b"nothing", "elf")):
            with self.assertRaisesRegex(collect.Problem, "kind of file"):
                self.look(data, kind)
        self.assertEqual(self.look(b"nothing", "bin")["files"][0]["kind"], "bin")
        with self.assertRaisesRegex(collect.Problem, "SHA-256"):
            self.look(package(), digest="sha256:" + "0" * 64)

    def test_a_file_too_large_is_not_downloaded(self):
        file = self.look(package(), size=collect.LARGEST + 1)["files"][0]
        self.download.assert_not_called()
        self.assertEqual((file["opened"], file["sha256"]), (False, hashlib.sha256(package()).hexdigest()))
        with self.assertRaisesRegex(collect.Problem, "too large"):
            self.look(package(), size=collect.LARGEST + 1, digest=None)

    def test_the_table(self):
        page = table.page([self.look(package())], "2026-12-25")
        self.assertIn("## PlayStation 4\n\n| Homebrew | What it does | Kind of file |", page)
        self.assertIn("| package | [v1]", page)


if __name__ == "__main__":
    unittest.main()
