import copy
import unittest
from unittest import mock

from tests.builders import PNG, archive, pbp, ps3_package, psp_elf, signed
from tests.test_collect import SHEET, asset, release, repository

import collect
import ps3
import psp
import table

APP = {"PS3_GAME/PARAM.SFO": b"\0PSF", "PS3_GAME/ICON0.PNG": PNG, "PS3_GAME/USRDIR/EBOOT.BIN": signed()}


class Psp(unittest.TestCase):
    def test_an_app_and_its_icon(self):
        self.assertEqual([psp.read(data, "pbp") for data in (pbp(PNG), pbp(), pbp(b"GIF89a"))], [("pbp", PNG), ("pbp", None), ("pbp", None)])

    def test_a_plugin(self):
        self.assertEqual([psp.read(data, "prx")[0] for data in (psp_elf(), b"~PSP" + bytes(64), psp_elf(sort=2), psp_elf(machine=3), b"PSP")], ["prx", "prx", None, None, None])

    def test_an_archive_answers_with_what_the_sheet_says(self):
        both = archive({"PSP/GAME/Lamp/EBOOT.PBP": pbp(PNG), "seplugins/lamp.prx": psp_elf(), "readme.txt": b"x"})
        self.assertEqual([psp.read(both, kind) for kind in ("pbp", "prx")], [("pbp", PNG), ("prx", None)])
        self.assertEqual(psp.read(archive({"readme.txt": b"x", "lamp.prx": b"x"}), "prx"), (None, None))


class Ps3(unittest.TestCase):
    def test_a_package_and_its_icon(self):
        held = {"PARAM.SFO": b"\0PSF", "ICON0.PNG": PNG + bytes(40), "USRDIR/EBOOT.BIN": signed()}
        self.assertEqual(ps3.read(ps3_package(held), "pkg"), ("pkg", PNG + bytes(40)))
        self.assertEqual(ps3.read(ps3_package({"USRDIR/EBOOT.BIN": signed()}), "pkg"), ("pkg", None))
        self.assertEqual(ps3.read(ps3_package(held, revision=0x8000), "pkg"), ("pkg", None))         # hidden by the maker's key: not opened
        self.assertEqual(ps3.read(ps3_package(held, console=2), "pkg"), (None, None))                # for a PSP or a PS Vita

    def test_a_program_and_a_plugin(self):
        self.assertEqual([ps3.read(data, "self")[0] for data in (signed(), signed(0xFFA4), signed(magic=b"\x7fELF\x01\x01"), b"SCE\0\x03" + bytes(200))], ["self", "sprx", None, None])

    def test_an_archive_answers_with_what_the_sheet_says(self):
        many = archive({"lamp.pkg": ps3_package({"ICON0.PNG": PNG}), "tools/lamp.self": signed(), "lamp.sprx": signed(0xFFA4), **APP})
        self.assertEqual([ps3.read(many, kind) for kind in ("pkg", "self", "sprx", "app")], [("pkg", PNG), ("self", None), ("sprx", None), ("app", PNG)])
        self.assertEqual(ps3.read(archive({"readme.txt": b"x", "PARAM.SFO": b"x"}), "pkg"), (None, None))
        self.assertEqual(ps3.read(archive({name.removeprefix("PS3_GAME/"): data for name, data in APP.items()}), "app"), ("app", PNG))


class Collect(unittest.TestCase):
    def look(self, data: bytes, console: str, kind: str) -> dict:
        sheet = {**copy.deepcopy(SHEET), "files": [{"console": console, "file": f"lamp-*.{kind}", "kind": kind}]}
        with mock.patch.object(collect, "download", return_value=data), mock.patch.object(collect, "attested", return_value=None):
            return collect.app(sheet, repository(release("v1", asset(f"lamp-1.{kind}", data))), None)

    def test_the_facts_and_the_table(self):
        for data, console, kind, title in ((pbp(PNG), "psp", "pbp", "PlayStation Portable"), (ps3_package({"ICON0.PNG": PNG}), "ps3", "pkg", "PlayStation 3")):
            app = self.look(data, console, kind)
            self.assertEqual((app["files"][0]["kind"], app["files"][0]["status"]), (kind, None))
            self.assertIn(f"## {title}\n\n| Homebrew | What it does | Kind of file |", table.page([app], "2026-12-25"))

    def test_the_file_is_what_the_sheet_says(self):
        with self.assertRaisesRegex(collect.Problem, "kind of file"):
            self.look(pbp(), "psp", "prx")

    def test_data_is_what_its_author_says(self):
        for data in (archive({"SAVE/SECURE.BIN": b"x"}), archive({"flash0/kd/lamp.prx": psp_elf()})):
            self.assertEqual(self.look(data, "psp", "data")["files"][0]["kind"], "data")

    def test_a_damaged_file_is_read_without_a_crash(self):
        for whole, reader in ((pbp(PNG), psp), (psp_elf(), psp), (ps3_package({"ICON0.PNG": PNG}), ps3), (signed(), ps3), (archive(APP), ps3)):
            for end in range(0, len(whole), max(1, len(whole) // 60)):
                reader.read(whole[:end], "pkg")
                reader.read(whole[:end] + b"\xff" * 9 + whole[end + 9:], "pkg")


if __name__ == "__main__":
    unittest.main()
