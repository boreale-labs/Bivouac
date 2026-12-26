"""The page that reads a memory card: what it recognises homebrews by (tools/card_page.py), and the reading itself
(site/assets/card-reader.js, run by Node.js) over made-up cards."""
import base64
import hashlib
import json
import re
import shutil
import subprocess
import unittest

from tests.builders import LIBNX, cia, dol, luma_plugin, meta_xml, noted, nsp, param_sfo, pbp, psp_elf, smdh, threedsx, wuhb
from tests.test_content import program
from tests.test_site import LIBRARY, ROOT, Building, app, file

import card_page

NODE = shutil.which("node")
READER = ROOT / "site" / "assets" / "card-reader.js"
RUN = """
import { readFileSync } from "node:fs";
const { reader, known, card, versions } = JSON.parse(readFileSync(0));
const { fromFiles, look, compare, journal } = await import(reader);
const files = Object.entries(card).map(([path, held]) => {
  const one = new File([Buffer.from(held, "base64")], path.split("/").at(-1));
  Object.defineProperty(one, "webkitRelativePath", { value: path });
  return one;
});
const found = await look(fromFiles(files), known);
console.log(JSON.stringify({ ...found, text: journal(found, { catalogue: "2026-12-26" }), versions: versions.map(([one, other]) => compare(one, other)) }));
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
        asked = {"reader": READER.as_uri(), "known": {"schema": 2, "apps": list(apps)}, "versions": list(versions),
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
        pairs = [["v1.4", "1.4.0"], ["1.9", "1.10"], ["12.02.2025", "01.15.2026"], ["2.0-rc1", "2.0"], ["nightly", "1.0"], ["3.8 OQB", "12.02.2025"], ["2025.1", "2025.2"]]
        self.assertEqual(self.look({}, versions=pairs)["versions"], [0, -1, -1, 0, None, None, -1])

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

    def test_a_program_others_carry_along(self):
        """It is the homebrew that is that program alone, whichever files of the others are there."""
        shared = said("Kite", version="1.4.0")
        kite = entry("kite", of(shared, "kite.ovl", "Kite", "1.4.0"))
        pack = entry("pack", of(shared, "kite.ovl", "Kite", "1.4.0", follows=0), of(said("Pack"), "pack.ovl", "Pack", "1.2.0"))
        found = self.look({"SD/switch/.overlays/kite.ovl": shared, "SD/switch/.overlays/pack.ovl": said("Pack", version="1.0")}, kite, pack)
        self.assertEqual({one["id"]: (one["state"], one["paths"]) for one in found["homebrews"]},
                         {"kite": ("same", ["switch/.overlays/kite.ovl"]), "pack": ("late", ["switch/.overlays/pack.ovl"])})

    def test_the_file_named_is_the_one_whose_version_is(self):
        pack = entry("pack", of(said("Anchor"), "anchor.ovl", "Anchor", "1.2.0"), of(said("Pack", version="2.7.0"), "pack.ovl", "Pack", "2.7.0"))
        found = self.one({"SD/switch/.overlays/anchor.ovl": said("Anchor"), "SD/switch/.overlays/pack.ovl": said("Pack", version="2.6.2")}, pack)
        self.assertEqual((found["state"], found["version"], found["paths"][0]), ("late", "2.6.2", "switch/.overlays/pack.ovl"))

    def test_a_tool_that_comes_along_does_not_speak_for_the_homebrew(self):
        loader = entry("loader", of(nsp(), MODULE), of(said("Reload", version="1.0.1"), "reload.nro", "Reload", "1.0.1", follows=0))
        main = f"atmosphere/contents/{MODULE}/exefs.nsp"
        found = self.one({"SD/switch/reload.nro": said("Reload", version="1.0.1"), f"SD/{main}": nsp()}, loader)
        self.assertEqual((found["state"], found["version"], found["paths"]), ("same", "", [main, "switch/reload.nro"]))

    def test_a_fork_nothing_tells_apart(self):
        """The card holds the one the other comes from, and the page says it may be the other."""
        lamp = entry("lamp", of(said(), "lamp.nro", "Lamp", "1.2.0"))
        fork = entry("lamp-more", of(said(version="1.4.0"), "lamp.nro", "Lamp", "1.4.0"), of=["lamp"])
        for version, expected in (("1.1", ("lamp", ["lamp-more"], "late")), ("1.2.0", ("lamp", [], "same")), ("1.3", ("lamp-more", [], "late")), ("1.4.0", ("lamp-more", [], "same"))):
            found = self.one({"SD/switch/lamp.nro": said(version=version) + b"built again"}, lamp, fork)
            self.assertEqual((found["id"], found["maybe"], found["state"]), expected, version)

    def test_a_part_of_another_homebrew(self):
        lamp = said()
        found = self.look({"SD/switch/kite/kite.nro": said("Kite"), "SD/switch/kite/tools/helper.nro": lamp}, entry("lamp", of(lamp, "lamp.nro", "Lamp", "1.2.0")))
        self.assertEqual((found["homebrews"], [one["name"] for one in found["others"]]), ([], ["Kite"]))
        self.assertIn("a part of switch/kite/", found["text"])

    def test_a_menu_and_its_copy_at_the_root(self):
        menu = said()
        known = entry("lamp", of(menu, "lamp.nro", "Lamp", "1.2.0"))
        self.assertEqual(self.one({"SD/hbmenu.nro": menu, "SD/switch/lamp/lamp.nro": menu}, known)["twice"], [])
        self.assertEqual(len(self.one({"SD/hbmenu.nro": said(version="1.0"), "SD/switch/lamp/lamp.nro": menu}, known)["twice"]), 2)

    def test_the_log(self):
        """What was read in each file, and why it is that homebrew's."""
        text = self.look({"SD/switch/lamp.nro": said(version="1.1"), "SD/switch/broken.nro": b""}, entry("lamp", of(said(), "lamp.nro", "Lamp", "1.2.0")))["text"]
        for line in ("Catalogue of: 2026-12-26", "Console: switch", "switch/lamp.nro", 'says: "Lamp" by Someone version 1.1', "found: lamp, by the name it gives itself, its author, its file's name",
                     "says version 1.2.0", "result: late", "switch/broken.nro", "result: not a program, or damaged"):
            self.assertIn(line, text)
        self.assertNotIn("SD/", text)           # The card's own name is nobody's business.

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
        text = found.pop("text").lower()
        self.assertIn("00ff000000000001", text)         # A number names nothing.
        self.assertIn("never named, for docs/rules.md: 5.", text)
        numbers = found.pop("log")["lines"]
        self.assertNotRegex(json.dumps(found).lower(), r"patch|lockpick|firmware|prod|00ff")
        self.assertNotRegex(json.dumps([text, numbers]).lower(), r"patch|lockpick|firmware|prod")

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

    # ---- The other consoles.

    def test_a_wii(self):
        latest = entry("lamp", of(dol(), "lamp.", "Lamp", "1.2.0") + ("dol", ""), on="wii")
        for held, version, state in ((dol(), "1.2.0", "same"), (dol(more=b"before"), "1.1", "late"), (dol(more=b"after"), "1.3", "newer")):
            found = self.look({"SD/apps/lamp/boot.dol": held, "SD/apps/lamp/meta.xml": meta_xml(version=version)}, latest)
            self.assertEqual((found["consoles"], [(one["id"], one["state"], one["version"]) for one in found["homebrews"]]), (["wii"], [("lamp", state, version)]))

    def test_a_wii_program_that_says_nothing_is_named_by_its_folder(self):
        found = self.look({"SD/apps/old kite/boot.dol": dol()})
        self.assertEqual([one["name"] for one in found["others"]], ["old kite"])

    def test_a_wii_u(self):
        plugin, bundle = noted(b".wups.meta", small=True, name="Lamp", author="Someone", version="1.2.0"), wuhb(ini=b"[menu]\nlongname=Kite\nauthor=Someone\n")
        lamp = entry("lamp", of(plugin, "lamp.wps", "Lamp", "1.2.0") + ("wps", ""), on="wiiu")
        kite = entry("kite", of(b"another", "kite.wuhb", "Kite") + ("wuhb", ""), on="wiiu")
        module = noted(b".wums.meta", export_name="homebrew_inner")
        found = self.look({"SD/wiiu/environments/aroma/plugins/lamp.wps": plugin, "SD/wiiu/apps/kite.wuhb": bundle, "SD/wiiu/environments/aroma/modules/inner.wms": module}, lamp, kite)
        self.assertEqual(found["consoles"], ["wiiu"])
        self.assertEqual({one["id"]: one["state"] for one in found["homebrews"]}, {"lamp": "same", "kite": "unsure"})
        self.assertEqual((found["skipped"], found["others"]), (1, []))

    def test_a_3ds(self):
        """Its programs do not say their version: another file than the latest is one to check, never an old one."""
        latest = threedsx(smdh(name="Lamp", author="Someone"))
        known = entry("lamp", of(latest, "lamp.3dsx", "Lamp") + ("3dsx", ""), on="n3ds")
        self.assertEqual(self.one({"SD/3ds/lamp.3dsx": latest}, known)["state"], "same")
        found = self.look({"SD/3ds/lamp.3dsx": latest + b"built again"}, known)
        self.assertEqual((found["consoles"], [(one["state"], one["version"]) for one in found["homebrews"]]), (["n3ds"], [("unsure", "")]))

    def test_a_3ds_plugin_says_its_version(self):
        known = entry("lamp", of(luma_plugin(), "lamp.3gx", "Lamp", "1.2.0") + ("3gx", ""), on="n3ds")
        self.assertEqual(self.one({"SD/luma/plugins/0004000001234500/lamp.3gx": luma_plugin(version=(1, 1, 0))}, known)["state"], "late")

    def test_what_a_3ds_installed(self):
        """By its folder's number alone. The others there are games: nothing is said of them, not even how many."""
        inside = f"SD/Nintendo 3DS/{'a' * 32}/{'b' * 32}/title/00040000"
        known = entry("lamp", of(cia(title="0004000001234500"), "lamp.cia", "Lamp") + ("cia", "0004000001234500"), on="n3ds")
        found = self.look({f"{inside}/01234500/content/00000000.app": b"never read", f"{inside}/0abcde00/content/00000000.app": b"never read"}, known)
        self.assertEqual([(one["id"], one["state"], one["paths"]) for one in found["homebrews"]], [("lamp", "unsure", [])])
        self.assertEqual((found["consoles"], found["others"], found["either"], found["skipped"]), (["n3ds"], [], [], 0))
        self.assertNotIn("abcde", json.dumps(found).lower())
        self.assertIn("Installed titles Bivouac does not know, games among them: 1.", found["text"])

    def test_a_psp(self):
        latest = pbp(said=param_sfo(CATEGORY="MG", TITLE="Lamp", DISC_VERSION="1.00"))
        known = entry("lamp", of(latest, "lamp.", "Lamp", author="") + ("pbp", ""), on="psp")
        plugin = entry("kite", of(psp_elf(name="Kite"), "kite.prx", "Kite", author="") + ("prx", ""), on="psp")
        card = {"PSP/GAME/lamp/EBOOT.PBP": latest, "seplugins/kite.prx": psp_elf(name="Kite")}
        for top in ("SD", "psp"):       # A copy of the card may be in a folder that has the name of one of its own.
            found = self.look({f"{top}/{path}": held for path, held in card.items()}, known, plugin)
            self.assertEqual((found["consoles"], {one["id"]: (one["state"], one["version"]) for one in found["homebrews"]}), (["psp"], {"lamp": ("same", ""), "kite": ("same", "")}))

    def test_a_game_bought_is_left_there(self):
        """By its folder's number, or by what it says of itself."""
        bought = pbp(said=param_sfo(CATEGORY="EG", TITLE="Old Harbour"))
        found = self.look({"SD/PSP/GAME/NPEZ00000/EBOOT.PBP": bought, "SD/PSP/GAME/harbour/EBOOT.PBP": bought})
        self.assertEqual((found["others"], found["skipped"], found["homebrews"]), ([], 0, []))
        self.assertNotIn("arbour", json.dumps(found))

    def test_one_card_for_two_consoles(self):
        """A Wii U also starts the Wii's."""
        found = self.look({"SD/apps/lamp/boot.dol": dol(), "SD/wiiu/apps/kite.wuhb": wuhb(ini=b"[menu]\nlongname=Kite\n")})
        self.assertEqual(sorted(found["consoles"]), ["wii", "wiiu"])

    def test_the_same_name_on_two_consoles(self):
        lamp = threedsx(smdh(name="Lamp", author="Someone"))
        both = [entry("lamp", of(b"another", "lamp.nro", "Lamp", "1.2.0")), entry("lamp", of(lamp, "lamp.3dsx", "Lamp") + ("3dsx", ""), on="n3ds")]
        self.assertEqual(self.one({"SD/3ds/lamp.3dsx": lamp}, *both)["key"], "lamp@n3ds")

    def test_files_chosen_one_by_one(self):
        """All an iPhone of before can give."""
        lamp = threedsx(smdh(name="Lamp", author="Someone"))
        self.assertEqual(self.one({"lamp.3dsx": lamp}, entry("lamp", of(lamp, "lamp.3dsx", "Lamp") + ("3dsx", ""), on="n3ds"))["state"], "same")

    def test_a_damaged_file_of_each(self):
        for path in ("3ds/a.3dsx", "wiiu/apps/a.wuhb", "PSP/GAME/a/EBOOT.PBP", "seplugins/a.prx"):
            for held in (b"", b"junk" * 40):
                found = self.look({f"SD/{path}": held})
                self.assertEqual((found["broken"], found["homebrews"], found["others"]), (1, [], []), path)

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
        self.assertEqual(found["schema"], 2)
        self.assertEqual(found["apps"], [{"id": "lamp", "on": "switch", "programs": [
            ["lamp.nro", "Lamp", "Someone", "2.0", 9, "cd" * 8, 1], [MODULE, "", "", "", 9, "cd" * 8, 0]]}])

    def test_an_index_of_before(self):
        """Its programs are not told apart yet: a file that is the program has the release's own facts."""
        self.assertEqual(self.known(app())["apps"][0]["programs"], [["lamp.nro", "", "", "", 2_500_000, "ab" * 8, 0]])

    def test_a_playstation_5_has_no_card(self):
        self.assertEqual(self.known(app("lamp", file("ps5", None, kind="elf")))["apps"], [])

    def test_what_one_of_another_console_is_known_by(self):
        told = {"kind": "dol", "size": 9, "sha256": "cd" * 32, "said": {"name": "Lamp", "author": "Someone", "version": "2.0"}, "title": None}
        found = self.known(app("lamp", file("wii", None, kind="dol", known_by=[{"path": "apps/lamp/boot.dol", **told}])))
        self.assertEqual(found["apps"], [{"id": "lamp", "on": "wii", "programs": [["lamp.", "Lamp", "Someone", "2.0", 9, "cd" * 8, 1, "dol", ""]]}])

    def test_a_number_many_have_tells_none(self):
        """A tool's own example, that authors left as it was."""
        told = {"path": "lamp.cia", "kind": "cia", "size": 9, "sha256": "cd" * 32, "said": None}
        many = [app(f"lamp{at}", file("n3ds", None, kind="cia", known_by=[{**told, "title": "000400000FF3FF00"}])) for at in range(3)]
        found = self.known(*many, app("kite", file("n3ds", None, kind="cia", known_by=[{**told, "title": "0004000001234500"}])))
        self.assertEqual({one["id"]: one["programs"][0][8] for one in found["apps"]}, {"lamp0": "", "lamp1": "", "lamp2": "", "kite": "0004000001234500"})

    def test_what_a_homebrew_comes_from(self):
        """Its sheet says it; or both ship the same program, and the other's repository is the older."""
        inside = [{"path": "lamp.nro", "mark": "current", "size": 9, "sha256": "cd" * 32, "said": {"name": "Lamp", "author": "Someone", "version": "2.0"}}]
        old, new = app("old", file(programs=inside)), app("new", file(programs=inside))
        old["repository"]["id"], new["repository"]["id"] = 1, 2
        self.assertEqual({one["id"]: one.get("of") for one in self.known(old, new)["apps"]}, {"old": None, "new": ["old"]})

    def test_the_page_shows_each_console_it_reads(self):
        page = (self.build(app()) / "card" / "index.html").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r'<li data-on="(\w+)">', page), list(card_page.READ))

    def test_the_versions_are_read_as_the_browser_reads_them(self):
        self.assertEqual([card_page.numbers(one) for one in ("v1.2.0", "1.10-beta2", "release", "")], [(1, 2), (1, 10), (), ()])

    def test_the_page_asks_for_the_same_whatever_the_card_holds(self):
        page = (self.build(app()) / "card" / "index.html").read_text(encoding="utf-8")
        self.assertIn("assets/card.js", page)
        self.assertNotIn("known.json", page)
        self.assertNotIn("assets/card.js", (self.build(app()) / "index.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
