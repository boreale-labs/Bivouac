import copy
import hashlib
import unittest
from unittest import mock

from tests.builders import PNG, archive
from tests.test_collect import SHEET, asset, release, repository

import collect
import table
import vita

PROGRAM = b"SCE\x00" + bytes(64)
APP = {"eboot.bin": PROGRAM, "sce_sys/param.sfo": b"x", "sce_sys/icon0.png": PNG}


class Read(unittest.TestCase):
    def test_an_app_alone_or_in_a_zip(self):
        lamp = archive(APP)
        for data, kind, icon in (
                (lamp, "vpk", PNG), (archive({**APP, "sce_sys/icon0.png": b"GIF8"}), "vpk", None), (archive({**APP, "module/lamp.suprx": PROGRAM}), "vpk", PNG),
                (archive({"readme.txt": b"x", "Lamp/lamp.vpk": lamp, "Lamp/data/a.bin": b"x"}), "vpk", PNG), (archive({"lamp.vpk": b"x"}), None, None),
                (archive({"lamp.vpk": archive({"inside.vpk": lamp})}), None, None),
                (archive({f"app/LAMP00001/{name}": data for name, data in APP.items()}), "app", PNG),
                (archive({"eboot.bin": PROGRAM}), None, None), (archive({"readme.txt": b"x"}), None, None), (bytes(64), None, None), (b"", None, None)):
            self.assertEqual(vita.read(data), (kind, icon), data[:8])

    def test_a_plugin_and_how_deep_it_goes(self):
        for name in ("lamp.skprx", "Lamp.SUPRX"):
            self.assertEqual(vita.read(PROGRAM, name), (name[-5:].lower(), None))
        self.assertEqual(vita.read(PROGRAM, "lamp.self"), (None, None))
        self.assertEqual(vita.read(archive({"tai/lamp.suprx": PROGRAM})), ("suprx", None))
        self.assertEqual(vita.read(archive({"a.suprx": PROGRAM, "b.skprx": PROGRAM})), ("skprx", None))
        self.assertEqual(vita.read(archive({"b.skprx": b"<html>"})), (None, None))

    def test_a_damaged_file_is_read_without_a_crash(self):
        for whole in (archive(APP), archive({"lamp.vpk": archive(APP)})):
            for end in range(0, len(whole), 7):
                vita.read(whole[:end])
                vita.read(whole[:end] + b"\xff" * 9 + whole[end + 9:])


class Collect(unittest.TestCase):
    def look(self, data: bytes, kind="vpk") -> dict:
        sheet = {**copy.deepcopy(SHEET), "files": [{"console": "vita", "file": f"lamp-*.{kind}", "kind": kind}]}
        with mock.patch.object(collect, "download", return_value=data), mock.patch.object(collect, "attested", return_value=None):
            return collect.app(sheet, repository(release("v1", asset(f"lamp-1.{kind}", data))), None)

    def test_the_facts_of_a_file(self):
        data = archive(APP)
        file = self.look(data)["files"][0]
        self.assertEqual((file["kind"], file["status"], file["programs"], file["sha256"]), ("vpk", None, [], hashlib.sha256(data).hexdigest()))
        self.assertEqual(self.look(PROGRAM, "suprx")["files"][0]["kind"], "suprx")

    def test_the_file_is_what_the_sheet_says(self):
        with self.assertRaisesRegex(collect.Problem, "kind of file"):
            self.look(archive(APP), "skprx")

    def test_the_table(self):
        page = table.page([self.look(archive(APP))], "2026-12-25")
        self.assertIn("## PlayStation Vita\n\n| Homebrew | What it does | Kind of file |", page)


if __name__ == "__main__":
    unittest.main()
