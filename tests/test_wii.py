import copy
import unittest
from unittest import mock

from tests.builders import archive, dol, elf, tga, wuhb
from tests.test_collect import SHEET, asset, release, repository
from tests.test_handheld import GREEN, RED, points

import collect
import wii

PICTURE = b"\x89PNG and the rest"
WAD = b"\0\0\0\x20Is\0\0" + bytes(64)


class Read(unittest.TestCase):
    def test_a_program_for_the_wii(self):
        self.assertEqual([wii.read(data, "dol") for data in (dol(), elf())], [("dol", None)] * 2)
        self.assertEqual(wii.read(dol(address=0x90010000), "dol"), ("dol", None))      # the second part of its memory
        for data in (dol(start=0x9000), dol(address=0x1000), bytes(0x200), elf(machine=40), b"DOL"):
            self.assertEqual(wii.read(data, "dol"), (None, None))

    def test_a_title_for_the_wii(self):
        self.assertEqual(wii.read(WAD, "wad"), ("wad", None))

    def test_the_programs_of_the_wii_u(self):
        self.assertEqual(wii.read(elf(), "hbl"), ("hbl", None))
        self.assertEqual(wii.read(elf(0xFE01, b".text"), "rpx"), ("rpx", None))
        for small in (False, True):
            self.assertEqual(wii.read(elf(0xFE01, b".wups.meta", small=small), "wps"), ("wps", None))
            self.assertEqual(wii.read(elf(0xFE01, b".wums.meta", small=small), "wms"), ("wms", None))

    def test_a_title_for_the_wii_u(self):
        title = b"\0\1\0\4" + bytes(0x13C) + b"Root" + bytes(0x48) + b"\0\5" + bytes(0x100)
        self.assertEqual(wii.read(archive({"lamp/title.tmd": title, "lamp/00000000.app": b"x"}), "wup"), ("wup", None))

    def test_a_bundle_and_its_icon(self):
        for runs in (False, True):
            kind, icon = wii.read(wuhb(tga(runs)), "wuhb")
            self.assertEqual((kind, points(icon)), ("wuhb", (128, {"first": GREEN, "last": RED, "right": GREEN})))
        self.assertEqual(wii.read(wuhb(), "wuhb"), ("wuhb", None))
        self.assertEqual(wii.read(wuhb(b"not a picture"), "wuhb"), ("wuhb", None))

    def test_an_archive_answers_with_what_the_sheet_says(self):
        both = archive({"wiiu/apps/lamp/lamp.rpx": elf(0xFE01), "wiiu/apps/lamp/icon.png": PICTURE, "apps/lamp/boot.dol": dol(), "readme.txt": b"x"})
        self.assertEqual([wii.read(both, kind) for kind in ("rpx", "dol", "wad")], [("rpx", PICTURE), ("dol", None), ("dol", None)])
        self.assertEqual(wii.read(archive({"readme.txt": b"x", "icon.png": PICTURE}), "dol"), (None, None))

    def test_an_archive_in_an_archive_and_one_a_tool_could_have_cut(self):
        inner = archive({"apps/lamp/boot.dol": dol(), "apps/lamp/icon.png": PICTURE})
        self.assertEqual(wii.read(archive({"lamp_2.0.zip": inner, "readme.txt": b"x"}), "dol"), ("dol", PICTURE))
        self.assertEqual(wii.read(b"PK00" + inner, "dol"), ("dol", PICTURE))
        self.assertEqual(wii.read(archive({"a.zip": archive({"b.zip": inner})}), "dol"), (None, None))

    def test_a_damaged_file_is_read_without_a_crash(self):
        for whole in (wuhb(tga()), wuhb(tga(True)), elf(0xFE01, b".wups.meta", small=True), dol(), WAD, archive({"lamp.dol": dol()})):
            for end in range(0, len(whole), max(1, len(whole) // 60)):
                wii.read(whole[:end], "rpx")
                wii.read(whole[:end] + b"\xff" * 9 + whole[end + 9:], "dol")


class Collect(unittest.TestCase):
    def look(self, data: bytes, console: str, kind: str) -> dict:
        sheet = {**copy.deepcopy(SHEET), "files": [{"console": console, "file": f"lamp-*.{kind}", "kind": kind}]}
        with mock.patch.object(collect, "download", return_value=data), mock.patch.object(collect, "attested", return_value=None):
            return collect.app(sheet, repository(release("v1", asset(f"lamp-1.{kind}", data))), None)

    def test_the_file_is_what_the_sheet_says(self):
        self.assertEqual((self.look(wuhb(), "wiiu", "wuhb")["files"][0]["kind"], self.look(dol(), "wii", "dol")["files"][0]["status"]), ("wuhb", None))
        with self.assertRaisesRegex(collect.Problem, "kind of file"):
            self.look(elf(0xFE01), "wiiu", "wuhb")


if __name__ == "__main__":
    unittest.main()
