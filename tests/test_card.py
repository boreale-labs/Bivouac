"""The page that reads an SD card: what it recognises homebrews by (tools/card_page.py), and the reading itself
(site/assets/card-reader.js, run by Node.js) over made-up cards."""
import base64
import hashlib
import json
import re
import shutil
import subprocess
import unittest

from tests.builders import LIBNX, nsp
from tests.test_content import program
from tests.test_site import LIBRARY, ROOT, Building, app, file

import card_page

NODE = shutil.which("node")
READER = ROOT / "site" / "assets" / "card-reader.js"
RUN = """
import { readFileSync } from "node:fs";
const { reader, known, card, versions } = JSON.parse(readFileSync(0));
const { fromFiles, look, compare } = await import(reader);
const files = Object.entries(card).map(([path, held]) => {
  const one = new File([Buffer.from(held, "base64")], path.split("/").at(-1));
  Object.defineProperty(one, "webkitRelativePath", { value: path });
  return one;
});
console.log(JSON.stringify({ ...await look(fromFiles(files), known), versions: versions.map(([one, other]) => compare(one, other)) }));
"""
MODULE = "4200000000000ABC"


def said(name="Lamp", version="1.2.0", author="Someone") -> bytes:
    """An .nro that gives itself that name, author and version."""
    data = program()
    at = data.index(b"Lamp\0")
    out = bytearray(data)
    for start, size, text in ((at, 0x200, name), (at + 0x200, 0x100, author), (at + 0x3060, 0x10, version)):
        out[start:start + size] = text.encode().ljust(size, b"\0")
    return bytes(out)


def entry(key: str, *programs, on="switch", **facts) -> dict:
    return {"id": key, "on": on, "programs": [list(one) for one in programs], **facts}


def of(data: bytes, name: str, title="", version="", author="Someone", follows=1) -> tuple:
    """One program as known.json has it."""
    return name, title, author if title else "", version, len(data), hashlib.sha256(data).hexdigest()[:card_page.DIGEST], follows


@unittest.skipUnless(NODE, "Node.js is not installed")
class Reading(unittest.TestCase):
    def look(self, card: dict, *apps, versions=()) -> dict:
        asked = {"reader": READER.as_uri(), "known": {"schema": 1, "apps": list(apps)}, "versions": list(versions),
                 "card": {path: base64.b64encode(data).decode() for path, data in card.items()}}
        ran = subprocess.run([NODE, "--input-type=module", "-e", RUN], input=json.dumps(asked), capture_output=True, text=True, check=False)
        self.assertEqual(ran.returncode, 0, ran.stderr)
        return json.loads(ran.stdout)

    def one(self, *args) -> dict:
        (found,) = self.look(*args)["homebrews"]
        return found

    def test_the_same_file_whatever_its_name(self):
        latest = said()
        found = self.one({"SD/switch/renamed.nro": latest}, entry("lamp", of(latest, "lamp.nro", "Lamp", "1.2.0")))
        self.assertEqual((found["id"], found["state"], found["version"], found["paths"]), ("lamp", "same", "1.2.0", ["switch/renamed.nro"]))

    def test_an_older_a_newer_and_another_build(self):
        latest = entry("lamp", of(said(), "lamp.nro", "Lamp", "1.2.0"))
        unsaid = entry("lamp", of(said(), "lamp.nro", "Lamp", "1.2.0", follows=0))
        for version, known, state in (("1.1.9", latest, "late"), ("1.10", latest, "newer"), ("1.2.0", latest, "same"), ("1.2.0", unsaid, "other"), ("beta", latest, "other")):
            data = said(version=version) + b"built again"
            self.assertEqual(self.one({"SD/switch/lamp/lamp.nro": data}, known)["state"], state, version)

    def test_a_file_name_alone_is_not_enough(self):
        known = entry("lamp", of(said(), "lamp.nro", "Lamp", "1.2.0"))
        found = self.look({"SD/switch/lamp.nro": said("Old Kite", author="Another")}, known)
        self.assertEqual((found["homebrews"], [one["name"] for one in found["others"]]), ([], ["Old Kite"]))

    def test_versions(self):
        pairs = [["v1.4", "1.4.0"], ["1.9", "1.10"], ["12.02.2025", "01.15.2026"], ["2.0-rc1", "2.0"], ["nightly", "1.0"]]
        self.assertEqual(self.look({}, versions=pairs)["versions"], [0, -1, -1, 0, None])

    def test_a_program_that_may_crash(self):
        old = bytearray(said(version="1.0"))
        at = old.index(b"LNY2")
        old[at:at + 12] = bytes(12)
        self.assertTrue(self.one({"SD/switch/lamp.nro": bytes(old)}, entry("lamp", of(said(), "lamp.nro", "Lamp", "1.2.0")))["risk"])
        self.assertFalse(self.one({"SD/switch/lamp.nro": said(version="1.0")}, entry("lamp", of(said(), "lamp.nro", "Lamp", "1.2.0")))["risk"])

    def test_a_module_by_its_number_and_its_marks(self):
        for packed in (True, False):
            old = nsp(LIBNX, packed)
            found = self.look({f"SD/atmosphere/contents/{MODULE.lower()}/exefs.nsp": old}, entry("lamp", of(nsp(), MODULE)))
            self.assertTrue(found["whole"])
            self.assertEqual([(one["id"], one["risk"], one["state"]) for one in found["homebrews"]], [("lamp", True, "other")])

    def test_two_that_share_a_number(self):
        latest, other = entry("lamp", of(nsp(), MODULE), of(said(), "lamp.nro", "Lamp", "1.2.0")), entry("torch", of(nsp(), MODULE))
        card = {f"SD/atmosphere/contents/{MODULE}/exefs.nsp": nsp(LIBNX)}
        self.assertEqual([one["ids"] for one in self.look(card, latest, other)["either"]], [["lamp", "torch"]])
        found = self.look({**card, "SD/switch/lamp.nro": said()}, latest, other)
        self.assertEqual((found["either"], [one["id"] for one in found["homebrews"]]), ([], ["lamp"]))

    def test_one_present_twice(self):
        found = self.one({"SD/switch/lamp.nro": said(version="1.0"), "SD/switch/lamp/lamp.nro": said()}, entry("lamp", of(said(), "lamp.nro", "Lamp", "1.2.0")))
        self.assertEqual([one["version"] for one in found["twice"]], ["1.0", "1.2.0"])
        self.assertEqual(found["state"], "same")

    def test_what_bivouac_does_not_speak_of_is_counted_and_never_named(self):
        """docs/rules.md, "Refused"."""
        hidden = {f"SD/switch/{name}.nro": said(name) for name in ("Sigpatch Updater", "sys-patch", "Lockpick_RCM", "Firmware Getter", "prod.keys reader")}
        hidden |= {"SD/atmosphere/contents/00FF000000000001/exefs.nsp": nsp(), "SD/switch/prod.keys": b"never read"}
        found = self.look({**hidden, "SD/switch/monkeys.nro": said("Monkeys")})
        self.assertEqual((found["skipped"], [one["name"] for one in found["others"]]), (6, ["Monkeys"]))
        self.assertNotRegex(json.dumps(found).lower(), r"patch|lockpick|firmware|prod|00ff")

    def test_only_the_homebrew_folders_are_looked_at(self):
        lamp = said()
        found = self.look({"SD/Nintendo/Contents/lamp.nro": lamp, "SD/switch/._lamp.nro": lamp, "SD/switch/.trash/lamp.nro": lamp, "SD/switch/notes.txt": b"mine",
                           "SD/switch/.overlays/lamp.ovl": lamp}, entry("lamp", of(lamp, "lamp.nro", "Lamp", "1.2.0")))
        self.assertEqual([one["paths"] for one in found["homebrews"]], [["switch/.overlays/lamp.ovl"]])

    def test_every_folder_one_may_choose(self):
        known = entry("lamp", of(said(), "lamp.nro", "Lamp", "1.2.0"))
        for path in ("switch/lamp.nro", "backup/card/switch/lamp.nro", "downloads/lamp.nro", "lamp.nro"):
            self.assertEqual(self.one({path: said()}, known)["state"], "same", path)

    def test_a_damaged_file_does_not_stop_the_others(self):
        found = self.look({"SD/switch/a.nro": b"", "SD/switch/b.nro": b"junk" * 40, "SD/switch/c.nro": said()[:0x60], "SD/switch/lamp.nro": said()},
                          entry("lamp", of(said(), "lamp.nro", "Lamp", "1.2.0")))
        self.assertEqual([one["id"] for one in found["homebrews"]], ["lamp"])
        self.assertEqual(found["broken"], 2)

    def test_it_has_no_way_to_send_or_to_write(self):
        code = READER.read_text(encoding="utf-8") + (ROOT / "site" / "assets" / "card.js").read_text(encoding="utf-8")
        self.assertNotRegex(code, r"createWritable|readwrite|removeEntry|sendBeacon|XMLHttpRequest|WebSocket|umami")
        self.assertEqual(re.findall(r"fetch\((.*?)\)", code), ["`${root}card/known.json`"])


@unittest.skipUnless(LIBRARY, "library/boreale-site is not checked out")
class Page(Building):
    def known(self, *apps) -> dict:
        out = self.build(*apps)
        self.assertTrue((out / "fr" / "card" / "index.html").is_file())
        return json.loads((out / "card" / "known.json").read_text(encoding="utf-8"))

    def test_what_a_homebrew_is_known_by(self):
        told = {"size": 9, "sha256": "cd" * 32, "said": {"name": "Lamp", "author": "Someone", "version": "2.0"}}
        inside = [{"path": "switch/lamp.nro", "mark": "current", **told}, {"path": f"atmosphere/contents/{MODULE.lower()}/exefs.nsp", "mark": "old", **told, "said": None},
                  {"path": "atmosphere/contents/0100000000001000/romfs/inner.nro", "mark": "current", **told}]
        found = self.known(app("lamp", file(programs=inside)))
        self.assertEqual(found["schema"], 1)
        self.assertEqual(found["apps"], [{"id": "lamp", "on": "switch", "programs": [
            ["lamp.nro", "Lamp", "Someone", "2.0", 9, "cd" * 8, 1], [MODULE, "", "", "", 9, "cd" * 8, 0]]}])

    def test_an_index_of_before(self):
        """Its programs are not told apart yet: a file that is the program has the release's own facts."""
        self.assertEqual(self.known(app())["apps"][0]["programs"], [["lamp.nro", "", "", "", 2_500_000, "ab" * 8, 0]])

    def test_a_playstation_has_no_card(self):
        self.assertEqual(self.known(app("lamp", file("ps5", None, kind="elf")))["apps"], [])

    def test_the_versions_are_read_as_the_browser_reads_them(self):
        self.assertEqual([card_page.numbers(one) for one in ("v1.2.0", "1.10-beta2", "release", "")], [(1, 2), (1, 10), (), ()])

    def test_the_page_asks_for_the_same_whatever_the_card_holds(self):
        page = (self.build(app()) / "card" / "index.html").read_text(encoding="utf-8")
        self.assertIn("assets/card.js", page)
        self.assertNotIn("known.json", page)
        self.assertNotIn("assets/card.js", (self.build(app()) / "index.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
