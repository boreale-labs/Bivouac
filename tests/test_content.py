import struct
import unittest

from tests.builders import archive, nro, nsp

import content
import sheets


def moves(name: bytes, register: int = 3) -> bytes:
    """The instructions that build a service's name in a register."""
    halves = [int.from_bytes(name[at:at + 2], "little") for at in range(0, len(name), 2)]
    return b"".join(struct.pack("<I", (0xF2800000 if at else 0xD2800000) | at << 21 | half << 5 | register) for at, half in enumerate(halves))


def program(code: bytes = b"", icon: bytes = b"", files: tuple[str, ...] = ()) -> bytes:
    """An .nro with that code and its assets."""
    data = bytearray(nro() + code)
    data += bytes(-len(data) % 4)
    struct.pack_into("<I", data, 0x18, len(data))
    struct.pack_into("<II", data, 0x20, 0, len(data))
    nacp = bytearray(0x4000)
    nacp[:4], nacp[0x200:0x207], nacp[0x3060:0x3065] = b"Lamp", b"Someone", b"1.2.0"
    parts, at = [icon, bytes(nacp), romfs(files) if files else b""], 0x38
    header = b"ASET" + bytes(4)
    for part in parts:
        header += struct.pack("<QQ", at, len(part))
        at += len(part)
    return bytes(data) + header + b"".join(parts)


def romfs(files: tuple[str, ...]) -> bytes:
    """Files in one folder, `i18n`."""
    folder = b"".join(struct.pack("<IIIIII", 0, 0, 0, 0, 0, len(name)) + name.ljust(len(name) + 3 & ~3, b"\0") for name in (b"", b"i18n"))
    table = b"".join(struct.pack("<IIQQII", 0x18, 0, 0, 0, 0, len(name)) + name.encode().ljust(len(name) + 3 & ~3, b"\0") for name in files)
    return struct.pack("<10Q", 0x50, 0, 0, 0x50, len(folder), 0, 0, 0x50 + len(folder), len(table), 0) + folder + table


class Program(unittest.TestCase):
    def test_what_tells_it_from_another(self):
        self.assertEqual(content.named(program())["said"], {"name": "Lamp", "author": "Someone", "version": "1.2.0"})
        self.assertIsNone(content.named(nsp())["said"])

    def test_what_an_nro_carries(self):
        data = program(icon=b"\xff\xd8icon", files=("fr.json", "pt-BR.json", "logo.png"))
        facts, icon = content.inside("lamp.nro", data, {"lamp.nro": data})
        self.assertEqual(icon, b"\xff\xd8icon")
        self.assertEqual(facts["said"], {"name": "Lamp", "author": "Someone", "version": "1.2.0"})
        self.assertEqual(facts["languages"], ["fr", "pt-BR"])
        self.assertEqual((facts["files"], facts["places"], facts["modules"]), (1, [], []))

    def test_a_plain_or_damaged_one_carries_nothing(self):
        for data in (nro(), b"", program()[:-0x3000]):
            facts, icon = content.inside("lamp.nro", data, {"lamp.nro": data})
            self.assertEqual((facts["said"], icon, facts["access"]), (None, None, []))

    def test_the_services_its_code_names(self):
        data = program(moves(b"bsd:u") + moves(b"usb:hs", 9))
        self.assertEqual(content.inside("lamp.nro", data, {"lamp.nro": data})[0]["access"], ["network", "usb"])
        # Another register, or a name cut short, is no name.
        self.assertEqual(content.coded(moves(b"bs") + moves(b"xxd:u", 4)), set())

    def test_an_unreadable_module_is_skipped(self):
        data = archive({"atmosphere/contents/0100000000000001/exefs.nsp": nsp()})
        self.assertEqual(content.inside("lamp.zip", data, {"a": nsp()})[0]["modules"], [])


class Files(unittest.TestCase):
    def test_where_they_go(self):
        found = content.places([("Lamp 1.0/atmosphere/contents/42/exefs.nsp", 5), ("Lamp 1.0/atmosphere/contents/42/flags/boot2.flag", 0),
                                ("switch/lamp.nro", 3), ("switch/.overlays/lamp.ovl", 2), ("README.md", 1)])
        self.assertEqual([(place["path"], place["files"]) for place in found],
                         [("atmosphere/contents/42/", 2), ("README.md", 1), ("switch/.overlays/", 1), ("switch/lamp.nro", 1)])

    def test_the_language_of_a_name(self):
        for name, code in {"fr": "fr", "zh-CN": "zh-Hans", "zh_TW": "zh-Hant", "strings_de": "de", "Japanese": "ja", "pt-br": "pt-BR",
                           "jp": "ja", "main": None, "icons": None, "xx": None}.items():
            self.assertEqual(content.language(name), code, name)

    def test_one_language_says_nothing(self):
        self.assertEqual(content.languages(["lang/en.json"]), [])
        self.assertEqual(content.languages(["data/fr.json", "data/en.json"]), [])

    def test_services_a_module_declares(self):
        self.assertEqual(content.access(["usb:*", "bsd:u", "sm:"]), ({"usb", "network"}, False))
        self.assertTrue(content.access(["*"])[1])


class Sheet(unittest.TestCase):
    GOOD = {"id": "lamp", "repository": {"id": 1, "name": "someone/lamp"}, "know": "It lights.", "features": ["Lights", "Dims"], "controls": [{"press": "A", "does": "Lights"}],
            "docs": "https://github.com/lamp/lamp/wiki", "purposes": ["overlay-menu"],
            "logo": False, "shots": ["docs/a b.png"]}

    def test_the_optional_fields(self):
        self.assertEqual(sheets.more(self.GOOD), [])
        for field, value in {"know": "x" * 400, "features": ["One"], "controls": [{"press": "A"}], "docs": "https://example.org/docs", "purposes": ["to-shine"],
                             "logo": "../a.png", "shots": ["a.svg"], "shots_elsewhere": "https://github.com/someone/lamp2#readme"}.items():
            self.assertEqual(len(sheets.more({**self.GOOD, field: value})), 1, field)

    def test_the_captures_it_names(self):
        self.assertEqual(sheets.more({**self.GOOD, "shots_elsewhere": "https://github.com/someone/lamp#readme"}), [])
        for value, right in (("a.png", True), ({"path": "a.png", "version": "v2"}, True), ({"url": "https://github.com/user-attachments/assets/12-ab"}, True),
                             ({"url": "https://example.org/a.png"}, False), ({"path": "a.png", "url": "https://i.imgur.com/a.png"}, False), ({"version": "v2"}, False), (3, False)):
            self.assertEqual(sheets.picture(value), right, value)

    def test_the_system_versions(self):
        for value, right in (({"min": "9.0.0"}, True), ({"min": "9.0", "max": "12.70"}, True), ({}, False), ({"min": "9"}, False), ({"from": "9.0.0"}, False)):
            self.assertEqual(sheets.firmware(value), right)

    def test_what_is_translated(self):
        self.assertEqual(sheets.told({**self.GOOD, "summary": "A lamp"}), ["A lamp", "It lights.", "Lights", "Dims", "Lights"])


if __name__ == "__main__":
    unittest.main()
