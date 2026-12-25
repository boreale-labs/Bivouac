import copy
import hashlib
import json
import struct
import unittest
from unittest import mock

from tests.builders import PNG, archive, ipk
from tests.test_collect import SHEET, asset, release, repository

import collect
import table
import television

PLACE = "usr/palm/applications/org.example.lamp/"
INFO = {"id": "org.example.lamp", "icon": "small.png", "largeIcon": "large.png"}


def picture(width: int, height: int) -> bytes:
    return PNG + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", width, height) + bytes(8)


def lamp(info=None, **files) -> bytes:
    said = json.dumps(INFO if info is None else info).encode()
    return ipk({f"{PLACE}appinfo.json": said, f"{PLACE}small.png": picture(80, 80), f"{PLACE}large.png": picture(130, 130), **files})


def widget(*icons: str) -> bytes:
    return b'<?xml version="1.0"?><widget id="lamp">' + b"".join(f'<icon src="{icon}"/>'.encode() for icon in icons) + b"</widget>"


class Read(unittest.TestCase):
    def test_a_webos_app_and_its_large_icon(self):
        self.assertEqual(television.read(lamp()), ("ipk", picture(130, 130)))
        self.assertEqual(television.read(lamp({"icon": "small.png"})), ("ipk", picture(80, 80)))
        for info in ({}, [], {"icon": 3}, {"icon": "../../../../../etc/passwd"}, {"icon": "none.png"}):
            self.assertEqual(television.read(lamp(info)), ("ipk", None), info)
        self.assertEqual(television.read(ipk({"usr/lib/lamp": b"x"})), ("ipk", None))

    def test_a_tizen_app_and_its_squarest_icon(self):
        wide, square = picture(1920, 1080), picture(512, 512)
        web = {"config.xml": widget("wide.png", "square.png"), "wide.png": wide, "square.png": square}
        self.assertEqual(television.read(archive(web)), ("wgt", square))
        self.assertEqual(television.read(archive({"config.xml": widget("icon.svg"), "icon.svg": b"<svg/>"})), ("wgt", None))
        native = {"tizen-manifest.xml": b"<manifest><ui-application><icon>lamp.png</icon></ui-application></manifest>", "shared/res/lamp.png": square}
        self.assertEqual(television.read(archive(native)), ("tpk", square))
        self.assertEqual(television.read(archive(web | native)), ("wgt", square))   # a web app with a native part

    def test_another_file_is_not_one(self):
        for data in (b"", bytes(64), b"!<arch>\n", archive({"readme.txt": b"x"}), archive({"config.xml": b"<other/>"}), b"\x7fELF" + bytes(64)):
            self.assertEqual(television.read(data), (None, None), data[:8])

    def test_a_damaged_file_is_read_without_a_crash(self):
        for whole in (lamp(), archive({"config.xml": widget("a.png"), "a.png": PNG})):
            for end in range(0, len(whole), 7):
                television.read(whole[:end])
                television.read(whole[:end] + b"\xff" * 9 + whole[end + 9:])


class Collect(unittest.TestCase):
    def look(self, data: bytes, console="webos", kind="ipk") -> dict:
        sheet = {**copy.deepcopy(SHEET), "files": [{"console": console, "file": f"lamp-*.{kind}", "kind": kind}]}
        with mock.patch.object(collect, "download", return_value=data), mock.patch.object(collect, "attested", return_value=None):
            return collect.app(sheet, repository(release("v1", asset(f"lamp-1.{kind}", data))), None)

    def test_the_facts_of_a_file(self):
        file = self.look(lamp())["files"][0]
        self.assertEqual((file["kind"], file["status"], file["programs"], file["sha256"]), ("ipk", None, [], hashlib.sha256(lamp()).hexdigest()))

    def test_the_file_is_what_the_sheet_says(self):
        with self.assertRaisesRegex(collect.Problem, "kind of file"):
            self.look(archive({"config.xml": widget()}), "tizen", "tpk")

    def test_the_table(self):
        page = table.page([self.look(lamp())], "2026-12-25")
        self.assertIn("## LG webOS\n\n| Homebrew | What it does | Kind of file |", page)


if __name__ == "__main__":
    unittest.main()
