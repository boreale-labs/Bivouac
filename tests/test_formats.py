"""The page of the files and the words: what it says of each, what a sheet leads to, and what a file is by its bytes."""
import io
import json
import shutil
import struct
import subprocess
import sys
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "library" / "boreale-site")]
import build_site  # noqa: E402
import formats_page  # noqa: E402
from site_parts import CONSOLES  # noqa: E402

NODE, READER = shutil.which("node"), ROOT / "site" / "assets" / "formats-reader.js"
RUN = """
import { readFileSync } from "node:fs";
const { reader, files } = JSON.parse(readFileSync(0));
const { recognise } = await import(reader);
const found = [];
for (const [name, held] of files) {
  const bytes = new Uint8Array(Buffer.from(held, "base64"));
  found.push(await recognise({ name, size: bytes.length, read: async (from, to) => bytes.slice(from, to) }));
}
console.log(JSON.stringify(found));
"""


def at(place: int, held: bytes, size: int = 0x2100) -> bytes:
    data = bytearray(size)
    data[place:place + len(held)] = held
    return bytes(data)


def elf(wide: int, order: int, kind: int, machine: int) -> bytes:
    return b"\x7fELF" + bytes([wide, order]) + bytes(10) + struct.pack("<HH" if order == 1 else ">HH", kind, machine) + bytes(40)


def archive(*names: str) -> bytes:
    held = io.BytesIO()
    with zipfile.ZipFile(held, "w") as one:
        for name in names:
            one.writestr(name, b"x")
    return held.getvalue()


class Page(unittest.TestCase):
    def test_every_format_and_word_has_its_texts_and_its_own_anchor(self):
        catalog = build_site.texts()["en-US"]
        words = [word for inside in formats_page.WORDS.values() for word in inside]
        anchors = [one.name for one in formats_page.FORMATS] + words + ["ask", "files", "words"]
        self.assertEqual(len(anchors), len(set(anchors)))
        for one in formats_page.FORMATS:
            for key in (one.where, f"gd_do_{one.do}", f"gf_{formats_page.TEXT.get(one.name, one.name)}", *(f"gw_{word}" for word in one.words)):
                self.assertIn(key, catalog, one.name)
            self.assertLessEqual(set(one.on), set(CONSOLES), one.name)
            self.assertLessEqual(set(one.words), set(words), one.name)
        for word in words:
            self.assertIn(f"gw_{word}_text", catalog)

    def test_each_text_of_the_page_is_used(self):
        used = {f"gf_{formats_page.TEXT.get(one.name, one.name)}" for one in formats_page.FORMATS} | {one.where for one in formats_page.FORMATS}
        used |= {f"gw_{word}{more}" for inside in formats_page.WORDS.values() for word in inside for more in ("", "_text")}
        self.assertEqual({key for key in build_site.texts()["en-US"] if key.startswith(("gf_", "gw_"))} - used, set())

    def test_a_format_is_in_one_family(self):
        shown = [one.name for group in formats_page.GROUPS for one in formats_page.FORMATS if (group and one.on and next(those for those in formats_page.GROUPS if set(those) & set(one.on)) == group) or (not group and not one.on)]
        self.assertEqual(sorted(shown), sorted(one.name for one in formats_page.FORMATS))

    def test_a_sheet_leads_to_its_file_and_its_words(self):
        catalog = build_site.texts()["en-US"]
        app = {"id": "lamp", "category": "emulators", "files": [{"console": "ps4", "kind": "pkg", "name": "Lamp.pkg"}]}
        said = formats_page.learn(app, catalog, "../../")
        self.assertIn('<a href="../../formats/#pkg-ps4">.pkg</a>', said)
        self.assertIn('<a href="../../formats/#emulator">Emulator</a>', said)
        app = {"id": "lamp", "category": "system", "files": [{"console": "switch", "name": "Lamp.7z", "inside": {"modules": [{"id": "1"}]}}], "links": {"fork_of": [{"id": "old"}]}}
        said = formats_page.learn(app, catalog, "../../")
        for name in ("zip", "sysmodule", "fork"):
            self.assertIn(f"formats/#{name}", said)
        # What the page does not explain is not named.
        self.assertEqual(formats_page.learn({"category": "games", "files": [{"console": "xbox", "kind": "data", "name": "Lamp.rom"}]}, catalog, ""), "")

    def test_the_search_leads_to_an_ending_and_to_a_word(self):
        found = {tuple(asked): where for where, _, _, asked in formats_page.guide(build_site.texts()["fr"])}
        where = lambda word: [place for asked, place in found.items() if word in asked]   # noqa: E731
        self.assertEqual(where("nro"), ["#nro"])
        self.assertEqual(where(".pkg"), ["?q=.pkg"])
        self.assertEqual(where("cfw"), ["#cfw"])
        self.assertEqual(where("custom firmware"), ["#cfw"])


@unittest.skipUnless(NODE, "Node.js is not installed")
class Reading(unittest.TestCase):
    def read(self, *files: tuple) -> list:
        import base64
        asked = {"reader": READER.as_uri(), "files": [(name, base64.b64encode(data).decode()) for name, data in files]}
        ran = subprocess.run([NODE, "--input-type=module", "-e", RUN], input=json.dumps(asked), capture_output=True, text=True, check=False)
        self.assertEqual(ran.returncode, 0, ran.stderr)
        return json.loads(ran.stdout)

    def test_a_file_is_known_by_its_first_bytes(self):
        cases = {
            "nro": ("a.txt", at(16, b"NRO0")), "ovl": ("a.ovl", at(16, b"NRO0")), "nsp": ("a", b"PFS0" + bytes(20)), "kip": ("a.bin", b"KIP1" + bytes(20)),
            "cia": ("a.bin", at(0, b"\x20\x20\0\0", 0x2200)), "3dsx": ("a", b"3DSX" + bytes(20)), "firm": ("a.bin", b"FIRM" + bytes(20)), "nds": ("a.dsi", at(0x15C, b"\x56\xcf")),
            "wuhb": ("a", b"WUHB" + bytes(20)), "rpx": ("a.elf", elf(1, 2, 0xFE01, 20)), "wps": ("a.wps", elf(1, 2, 0xFE01, 20)), "elf-wiiu": ("a.elf", elf(1, 2, 2, 20)),
            "elf-360": ("a.elf", elf(2, 2, 2, 21)), "elf": ("a.elf", elf(2, 1, 2, 62)), "prx-ps4": ("a.prx", bytes.fromhex("4f153d1d") + bytes(20)), "prx": ("a.prx", b"~PSP" + bytes(20)),
            "wad": ("a.wad", bytes.fromhex("00000020") + b"Is" + bytes(20)), "pkg": ("a.pkg", b"\x7fPKG\x80\0\0\x01" + bytes(20)), "pkg-ps4": ("a.pkg", b"\x7fCNT" + bytes(20)),
            "sprx": ("a.sprx", b"SCE\0\0\0\0\x02" + bytes(20)), "skprx": ("a.skprx", b"SCE\0\x03\0\0\0" + bytes(20)), "pbp": ("a", b"\0PBP" + bytes(20)), "xbe": ("a", b"XBEH" + bytes(20)),
            "xex": ("a.xex", b"XEX2\0\0\0\x01" + bytes(20)), "xex-plugin": ("a.xex", b"XEX2\0\0\0\x08" + bytes(20)), "stfs": ("0A1B", b"LIVE" + bytes(20)),
            "iso": ("a.iso", at(0x10000, b"MICROSOFT*XBOX*MEDIA", 0x10100)), "vpk": ("a.vpk", archive("eboot.bin")), "wgt": ("a.wgt", archive("config.xml")), "ipk": ("a.ipk", b"!<arch>\n" + bytes(20)),
            "iso-gc": ("a.iso", at(0x1C, bytes.fromhex("c2339f3d"), 0x40)), "ee": ("a.elf", elf(1, 1, 2, 8)), "iso-ps2": ("a.iso", at(0x8000, b"\x01CD001", 0x8100)),
        }
        for name, one in zip(cases, self.read(*cases.values())):
            self.assertEqual(one, {"found": [name], "inside": []}, name)
        self.assertLessEqual(set(cases), set(formats_page.BY_NAME))

    def test_an_archive_says_what_it_holds(self):
        lamp, folder, plain = self.read(("a.zip", archive("switch/lamp.nro", "readme.txt")), ("b.zip", archive("Lamp/eboot.bin", "Lamp/sce_sys/icon0.png")), ("c.zip", archive("readme.txt")))
        self.assertEqual(lamp, {"found": ["zip"], "inside": ["nro"]})
        self.assertEqual(folder["inside"], ["folder"])
        self.assertEqual(plain, {"found": ["zip"], "inside": []})

    def test_what_nothing_marks_is_told_by_its_ending(self):
        several, stranger, disc, empty = self.read(("a.bin", bytes(64)), ("a.txt", b"Hello, night."), ("a.iso", bytes(64)), ("a.nro", b""))
        self.assertEqual(several["found"], ["bin", "bin-ps4", "flash"])
        self.assertEqual(stranger["found"], [])
        self.assertEqual(disc["found"], [])
        self.assertEqual(empty["found"], ["nro"])

    def test_every_name_it_gives_is_on_the_page(self):
        ends = [("a." + ending.strip("."), b"") for one in formats_page.FORMATS for ending in (one.ending, *one.others) if ending.startswith(".") and ending not in (".app", ".iso")]
        for (name, _), one in zip(ends, self.read(*ends)):
            self.assertTrue(one["found"], name)
            self.assertLessEqual(set(one["found"]), set(formats_page.BY_NAME), name)


if __name__ == "__main__":
    unittest.main()
