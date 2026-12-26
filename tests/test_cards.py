"""What tells a program on a visitor's own card, for the Wii, the Wii U, the 3DS and the PSP (tools/cards.py)."""
import hashlib
import unittest
from unittest import mock

from tests.builders import archive, cia, dol, elf, luma_plugin, meta_xml, noted, param_sfo, pbp, psp_elf, smdh, threedsx, wuhb
from tests.test_collect import SHEET, asset, release, repository

import cards
import collect

TITLE = "000400000ABC1200"
INI = b"[menu]\nlongname=Lamp for Wii U\nshortname=Lamp\nauthor=Someone\n"


def lamp(name="Lamp", author="Someone", version=None) -> dict:
    return {"name": name, "author": author, "version": version}


class Said(unittest.TestCase):
    def only(self, console: str, name: str, data: bytes) -> tuple:
        (found,) = cards.read(console, name, data)
        return found["kind"], found["said"], found["title"]

    def test_what_is_written_beside_a_program(self):
        held = {"apps/lamp/boot.dol": dol(), "apps/lamp/meta.xml": meta_xml("Lamp &amp; Co"), "apps/meta.xml": meta_xml("Another")}
        self.assertEqual(self.only("wii", "lamp.zip", archive(held)), ("dol", lamp("Lamp & Co", version="1.2.0"), None))
        held = {"wiiu/apps/lamp/lamp.rpx": elf(0xFE01), "wiiu/apps/lamp/meta.xml": meta_xml()}
        self.assertEqual(self.only("wiiu", "lamp.zip", archive(held)), ("rpx", lamp(version="1.2.0"), None))
        self.assertEqual(self.only("wii", "lamp.dol", dol()), ("dol", None, None))

    def test_a_bundle_gives_no_version(self):
        self.assertEqual(self.only("wiiu", "lamp.wuhb", wuhb(ini=INI)), ("wuhb", lamp("Lamp for Wii U"), None))

    def test_the_notes_of_a_plugin_and_of_a_module(self):
        for small in (False, True):
            self.assertEqual(self.only("wiiu", "lamp.wps", noted(b".wups.meta", small, name="Lamp", author="Someone", version="v1.2")), ("wps", lamp(version="v1.2"), None))
            self.assertEqual(self.only("wiiu", "lamp.wms", noted(b".wums.meta", small, export_name="homebrew_lamp"))[1], lamp("homebrew_lamp", None))

    def test_a_3ds_program_and_a_title(self):
        for language in (1, 5):
            told = smdh(name="Lamp", author="Someone", language=language)
            self.assertEqual(self.only("n3ds", "lamp.3dsx", threedsx(told)), ("3dsx", lamp(), None))
            for data in (cia(told, title=TITLE), cia(inside=told, title=TITLE)):
                self.assertEqual(self.only("n3ds", "lamp.cia", data), ("cia", lamp(), TITLE))
        self.assertEqual(self.only("n3ds", "lamp.3gx", luma_plugin()), ("3gx", lamp(version="1.2.0"), None))

    def test_a_psp_app_gives_a_name_and_never_its_version(self):
        """The tools write 1.00 there, whatever the author's version is."""
        self.assertEqual(self.only("psp", "EBOOT.PBP", pbp(said=param_sfo(CATEGORY="MG", DISC_VERSION="1.00", TITLE="Lamp"))), ("pbp", lamp(author=None), None))
        for data in (psp_elf(name="Lamp"), b"~PSP" + bytes(6) + b"Lamp".ljust(64, b"\0")):
            self.assertEqual(self.only("psp", "lamp.prx", data), ("prx", lamp(author=None), None))

    def test_the_program_s_own_facts_in_an_archive_of_an_archive(self):
        inner = archive({"apps/lamp/boot.dol": dol(), "apps/lamp/readme.txt": b"x", "__MACOSX/apps/lamp/._boot.dol": dol()})
        (found,) = cards.read("wii", "lamp.zip", archive({"lamp-1.zip": inner}))
        self.assertEqual((found["path"], found["size"], found["sha256"]), ("apps/lamp/boot.dol", len(dol()), hashlib.sha256(dol()).hexdigest()))

    def test_a_damaged_file_is_read_without_a_crash(self):
        whole = {"wii": [archive({"boot.dol": dol(), "meta.xml": meta_xml()})], "wiiu": [wuhb(ini=INI), noted(b".wups.meta", True, name="Lamp")],
                 "n3ds": [threedsx(smdh(name="Lamp")), cia(smdh(name="Lamp"), title=TITLE), luma_plugin()], "psp": [pbp(said=param_sfo(TITLE="Lamp")), psp_elf(name="Lamp")]}
        for console, files in whole.items():
            for data in files:
                for end in range(0, len(data), max(1, len(data) // 80)):
                    cards.read(console, "lamp", data[:end])
                    cards.read(console, "lamp", data[:end] + b"\xff" * 9 + data[end + 9:])


class Collected(unittest.TestCase):
    def look(self, data: bytes) -> dict:
        sheet = {**SHEET, "files": [{"console": "wii", "kind": "dol", "file": "lamp-*.zip"}]}
        with mock.patch.object(collect, "download", return_value=data), mock.patch.object(collect, "attested", return_value=False):
            return collect.app(sheet, repository(release("v1", asset("lamp-1.zip", data))), None)

    def test_it_is_in_the_index(self):
        found = self.look(archive({"apps/lamp/boot.dol": dol(), "apps/lamp/meta.xml": meta_xml()}))["files"][0]
        self.assertEqual([(one["path"], one["said"]) for one in found["known_by"]], [("apps/lamp/boot.dol", lamp(version="1.2.0"))])

    def test_a_file_read_before_it_was_is_completed(self):
        data = archive({"apps/lamp/boot.dol": dol()})
        whole = self.look(data)
        before = {"files": [{key: value for key, value in whole["files"][0].items() if key != "known_by"}]}
        for held, left in ((b"another file", 1), (data, 0)):
            with mock.patch.object(collect, "download", return_value=held):
                self.assertEqual(collect.fill([before], 60), left)
        self.assertEqual(before["files"], whole["files"])
        with mock.patch.object(collect, "download") as download:
            self.assertEqual(collect.fill([before], 60), 0)
        download.assert_not_called()


if __name__ == "__main__":
    unittest.main()
