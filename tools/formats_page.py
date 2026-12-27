"""The page that says what each file of the catalogue is, and what its words mean (site/README.md, "The files and the words").

FORMATS holds what does not depend on a language: a file's ending, its devices, its place there. How it is put there and
opened is the text its sheets already say; what it is beside the others is said here. assets/formats.js finds one by its
ending, by a word, or by the first bytes of a file, which the browser reads by itself."""
import re
from typing import NamedTuple

import devices
import site_art as art
from boreale_site import attribute
from site_parts import CONSOLES, fold, kept, on, text


class Format(NamedTuple):
    name: str               # its anchor, and gf_<name>: what it is, beside the others
    ending: str
    do: str                 # what is done with it: gd_do_<do>
    on: tuple               # its devices; none, on all of them
    where: str              # the text that says how it is put there and opened
    place: str = ""
    using: tuple = ()       # the homebrews that open it: those Bivouac has are linked
    words: tuple = ()       # the words its text supposes
    others: tuple = ()      # the other endings it goes by


# The devices whose files are the same stand together.
GROUPS = (("switch", "switch2"), ("n3ds",), ("nds",), ("wiiu",), ("wii",), ("gamecube",), ("ps5", "ps4"), ("ps3",), ("ps2",), ("psp",), ("vita",), ("xboxone",), ("xbox360",), ("xbox",), ("webos",), ("tizen",), ())
_SWITCH, _PS = GROUPS[0], GROUPS[6]
FORMATS = (
    Format("nro", ".nro", "open", _SWITCH, "open_nro", "/switch/", ("nx-hbmenu", "sphaira"), ("homebrew", "launcher")),
    Format("ovl", ".ovl", "open", _SWITCH, "open_ovl", "/switch/.overlays/", ("tesla-menu", "ultrahand-overlay", "nx-ovlloader"), ("overlay",)),
    Format("nsp", ".nsp", "install", _SWITCH, "gf_nsp_place", "", ("goldleaf", "sphaira"), ("forwarder", "sysmodule", "titleid")),
    Format("bin", ".bin", "send", _SWITCH, "gf_bin_place", "", ("hekate",), ("payload", "bootloader")),
    Format("kip", ".kip", "start", _SWITCH, "gf_kip_place", "", ("atmosphere",), ("cfw",), (".kip1",)),
    Format("cia", ".cia", "install", ("n3ds",), "kind_cia_text", "", ("fbi", "universal-updater"), ("cfw",)),
    Format("3dsx", ".3dsx", "open", ("n3ds",), "kind_3dsx_text", "/3ds/", ("3ds-hbmenu",), ("launcher",)),
    Format("3gx", ".3gx", "add", ("n3ds",), "kind_3gx_text", "/luma/plugins/", ("luma3ds",), ("plugin", "titleid")),
    Format("firm", ".firm", "start", ("n3ds",), "kind_firm_text", "/luma/payloads/", ("luma3ds",), ("payload", "bootloader")),
    Format("nds", ".nds", "open", ("nds",), "kind_nds_text", "", ("twilight-menu",), ("flashcard",), (".dsi",)),
    Format("wuhb", ".wuhb", "open", ("wiiu",), "kind_wuhb_text", "/wiiu/apps/", ("aroma",), ("cfw",)),
    Format("rpx", ".rpx", "open", ("wiiu",), "kind_rpx_text", "/wiiu/apps/", ("aroma", "homebrew-launcher"), ("launcher",)),
    Format("wps", ".wps", "add", ("wiiu",), "kind_wps_text", "/wiiu/environments/aroma/plugins/", ("aroma",), ("plugin",)),
    Format("wms", ".wms", "add", ("wiiu",), "kind_wms_text", "/wiiu/environments/aroma/modules/", ("aroma",), ("cfw",)),
    Format("elf-wiiu", ".elf", "open", ("wiiu",), "kind_hbl_text", "/wiiu/apps/", ("homebrew-launcher",), ("launcher",)),
    Format("wup", "WUP", "install", ("wiiu",), "kind_wup_text", "", ("wup-installer-gx2",), ("cfw",), (".app", ".tik", ".tmd")),
    Format("dol", ".dol", "open", ("wii",), "kind_dol_text", "/apps/", (), ("launcher",)),
    Format("wad", ".wad", "install", ("wii",), "kind_wad_text", "", (), ("brick", "backup")),
    Format("cube", ".dol", "open", ("gamecube",), "kind_cube_text", "", ("swiss",), ("launcher", "modchip"), (".elf",)),
    Format("gci", ".gci", "copy", ("gamecube",), "kind_gci_text", "", ("gamecube-memory-manager",), ("memcard", "exploit")),
    Format("iso-gc", ".iso", "copy", ("gamecube",), "kind_iso_text", "", ("swiss",), ("modchip",), (".gcm",)),
    Format("pkg-ps4", ".pkg", "install", ("ps4",), "kind_pkg_text", "", (), ("jailbreak",)),
    Format("elf", ".elf", "send", _PS, "kind_elf_text", "", ("elfldr", "websrv", "elfldr-ps4"), ("payload", "exploit")),
    Format("bin-ps4", ".bin", "send", ("ps4",), "kind_elf_text", "", ("elfldr-ps4",), ("payload", "exploit")),
    Format("prx-ps4", ".prx", "add", ("ps4",), "kind_prx_text", "/data/GoldHEN/plugins/", ("goldhen-plugins",), ("plugin", "jailbreak")),
    Format("folder", "eboot.bin", "copy", ("ps5",), "kind_app_text", "", ("etahen", "websrv"), ("jailbreak",)),
    Format("ee", ".elf", "open", ("ps2",), "kind_ee_text", "", ("wlaunchelf", "open-ps2-loader"), ("launcher", "memcard")),
    Format("iso-ps2", ".iso", "copy", ("ps2",), "kind_iso_text", "", ("open-ps2-loader",), ("modchip", "exploit")),
    Format("pkg", ".pkg", "install", ("ps3",), "kind_pkg_text", "", (), ("cfw", "jailbreak")),
    Format("self", ".self", "open", ("ps3",), "kind_self_text", "", ("webman-mod",), ("cfw",)),
    Format("sprx", ".sprx", "add", ("ps3",), "kind_sprx_text", "", ("webman-mod",), ("plugin", "jailbreak")),
    Format("pbp", ".pbp", "open", ("psp",), "kind_pbp_text", "/PSP/GAME/", ("ark-4", "ark-5"), ("cfw",)),
    Format("prx", ".prx", "add", ("psp",), "kind_prx_text", "/seplugins/", ("ark-4", "ark-5"), ("plugin", "cfw")),
    Format("vpk", ".vpk", "install", ("vita",), "kind_vpk_text", "", ("vitashell",), ("cfw",)),
    Format("suprx", ".suprx", "add", ("vita",), "kind_suprx_text", "ur0:tai/", ("taihen", "autoplugin-2"), ("plugin",)),
    Format("skprx", ".skprx", "add", ("vita",), "kind_skprx_text", "ur0:tai/", ("taihen", "autoplugin-2"), ("plugin",)),
    Format("msix", ".msix", "install", ("xboxone",), "kind_msix_text", "", (), ("devmode",), (".appx", ".msixbundle", ".appxbundle")),
    Format("xex", ".xex", "open", ("xbox360",), "kind_xex_text", "", (), ("modchip",)),
    Format("xex-plugin", ".xex", "add", ("xbox360",), "kind_plugin_text", "", (), ("plugin",)),
    Format("stfs", "CON, LIVE", "install", ("xbox360",), "kind_stfs_text", "/Content/", (), ("titleid",)),
    Format("elf-360", ".elf", "open", ("xbox360",), "kind_xenon_text", "", ("xell-reloaded",), ("bootloader",)),
    Format("xbe", ".xbe", "open", ("xbox",), "kind_xbe_text", "", ("xbmc4xbox",), ("modchip",)),
    Format("iso", ".iso", "copy", ("xbox",), "kind_iso_text", "", (), ("modchip",)),
    Format("flash", ".bin", "write", ("xbox", "xbox360"), "kind_flash_text", "", (), ("backup", "brick")),
    Format("ipk", ".ipk", "install", ("webos",), "kind_ipk_text", "", ("webos-homebrew-channel",), ("devmode", "root")),
    Format("wgt", ".wgt", "install", ("tizen",), "kind_wgt_text", "", (), ("devmode",)),
    Format("tpk", ".tpk", "install", ("tizen",), "kind_tpk_text", "", (), ("devmode",)),
    Format("zip", ".zip", "unpack", (), "gf_zip_place", "", (), ("release",), (".7z", ".rar")),
)

# The words, by what they are about; each has its anchor.
WORDS = {
    "base": ("homebrew", "firmware", "cfw", "exploit", "jailbreak", "launcher", "devmode", "root"),
    "parts": ("payload", "bootloader", "overlay", "sysmodule", "plugin", "forwarder", "emulator", "port", "mod", "flashcard", "titleid"),
    "care": ("backup", "emummc", "brick", "ban", "modchip", "memcard", "sigpatch", "keys"),
    "sheet": ("release", "prerelease", "repository", "opensource", "licence", "fork", "fingerprint", "libnx"),
}

# What the words of a sheet come to here: what its file is, by the index's `kind`.
KINDS = {("wiiu", "hbl"): "elf-wiiu", ("gamecube", "iso"): "iso-gc", ("ps2", "iso"): "iso-ps2", ("ps4", "pkg"): "pkg-ps4", ("ps4", "bin"): "bin-ps4", ("ps4", "prx"): "prx-ps4", ("ps5", "app"): "folder", ("xbox360", "plugin"): "xex-plugin", ("xbox360", "xenon"): "elf-360"}
BY_NAME = {one.name: one for one in FORMATS}
TEXT = {"elf-wiiu": "hbl", "iso-gc": "isogc", "iso-ps2": "isops2", "pkg-ps4": "pkg4", "bin-ps4": "bin4", "prx-ps4": "prx4", "folder": "app5", "pkg": "pkg3", "xex-plugin": "plugin", "elf-360": "xenon"}
SHOWN = 4                   # links a sheet gives at most


def format_of(file: dict) -> Format | None:
    """What a file of the index is, when the page says it. One in an archive is what the archive holds, not the archive."""
    if file["console"] == "deck":       # A plugin's zip: Decky Loader takes it as it is, the sheet says how.
        return None
    console, kind, ending = file["console"], file.get("kind"), file["name"].rsplit(".", 1)[-1].lower()
    name = KINDS.get((console, kind)) or kind or {"kip1": "kip", "7z": "zip", "rar": "zip"}.get(ending, ending)
    found = BY_NAME.get(name)
    return found if found and (not found.on or console in found.on) else None


def words_of(app: dict) -> list:
    """The words a sheet uses that a newcomer does not know, the most useful first."""
    found = [word for file in app["files"] if (one := format_of(file)) for word in one.words if word not in ("homebrew", "release")]
    if any((file.get("inside") or {}).get("modules") for file in app["files"]):
        found.insert(0, "sysmodule")
    if app["category"] == "emulators":
        found.insert(0, "emulator")
    if (app.get("links") or {}).get("fork_of"):
        found.append("fork")
    return list(dict.fromkeys(found))


def learn(app: dict, catalog: dict, home: str) -> str:
    """Under how a sheet's file is opened: what that file is, and the words that go with it."""
    files = {one.name: one.ending for file in app["files"] if (one := format_of(file))}
    ways = [(name, ending) for name, ending in files.items()][:2]
    ways += [(word, catalog[f"gw_{word}"]) for word in words_of(app)][:SHOWN - len(ways)]
    return f'<p class="learn">{catalog["gd_learn"]} {", ".join(f"""<a href="{home}formats/#{name}">{said}</a>""" for name, said in ways)}</p>' if files else ""


def guide(catalog: dict) -> list:
    """For the site's search: [where, the name, what it is, the words that ask for it alone]. An ending that several devices have leads to them all."""
    found = []
    for ending in dict.fromkeys(one.ending for one in FORMATS):
        those = [one for one in FORMATS if one.ending == ending]
        does = {one.do: [CONSOLES[key] for each in those if each.do == one.do for key in each.on] or [catalog["gd_any"]] for one in those}
        said = "; ".join(f'{catalog[f"gd_do_{do}"]} ({", ".join(dict.fromkeys(there))})' for do, there in does.items())
        asked = [word.strip(" .").lower() for one in those for word in (*ending.split(","), *one.others)]
        found.append([f"#{those[0].name}" if len(those) == 1 else f"?q={ending}", ending, said, sorted({*asked, *(f".{word}" for word in asked)})])
    for word in (word for inside in WORDS.values() for word in inside):
        name = catalog[f"gw_{word}"]
        found.append([f"#{word}", name, catalog[f"gw_{word}_text"], list(dict.fromkeys(part.strip().lower() for part in (name, *re.split(r"[(),、（）]", name), word) if part.strip()))])
    return found


# ---- The page.

@kept
def names(index: dict) -> dict:
    return {app["id"]: app["name"] for app in index["apps"]}


_GLYPHS = {
    "open": '<path d="M9 6.500v11l9-5.500z"/>',
    "install": '<path d="M12 4v10M8 10.500l4 4 4-4M5 19.500h14"/>',
    "add": '<path d="M12 5.500v13M5.500 12h13"/>',
    "send": '<path d="M6 18 18 6M9.500 6H18v8.500"/>',
    "start": '<path d="M12 4.500v7M7.500 7.300a6.800 6.800 0 1 0 9 0"/>',
    "copy": '<path d="M9 9h10v10H9zM15 5H5v10"/>',
    "write": '<path d="M8 8h8v8H8zM10 4.500V8M14 4.500V8M10 16v3.500M14 16v3.500M4.500 10H8M4.500 14H8M16 10h3.500M16 14h3.500"/>',
    "unpack": '<path d="M5 11h14v8.500H5zM12 8.500v-5M9 6l3-3 3 3"/>',
}


def glyph(do: str) -> str:
    return f'<svg class="do" viewBox="0 0 24 24" aria-hidden="true">{_GLYPHS[do]}</svg>'


def entry(one: Format, there: dict, catalog: dict, home: str, group: tuple) -> str:
    """A format: its ending and what is done with it, which open on the rest."""
    fewer = " / ".join(CONSOLES[key] for key in one.on) if one.on and one.on != group else ""
    ways = lambda links: ", ".join(f'<a href="{address}">{said}</a>' for address, said in links)   # noqa: E731
    facts = [(catalog["gd_place"], f"<code>{one.place}</code>")] if one.place else []
    if one.others:
        facts.insert(0, (catalog["gd_named"], f'<code>{" ".join(one.others)}</code>'))
    if using := [(f"{home}app/{key}/", text(there[key])) for key in one.using if key in there]:
        facts.append((catalog["gd_with"], ways(using)))
    facts.append((catalog["gd_also"], ways((f"#{word}", catalog[f"gw_{word}"]) for word in one.words)))
    ends = " ".join((one.ending.lower().replace(",", ""), *one.others))
    return (f'<details class="kind do-{one.do}" id="{one.name}" name="kind" data-ends="{ends}" data-on="{" ".join(one.on)}"><summary><h4>{one.ending}</h4>'
            f'<span class="kind-do">{glyph(one.do)}{catalog[f"gd_do_{one.do}"]}</span>{f"""<span class="kind-on">{fewer}</span>""" if fewer else ""}</summary>'
            f'<div class="kind-in"><div class="kind-says"><p class="kind-how">{catalog[one.where]}</p><p>{catalog[f"gf_{TEXT.get(one.name, one.name)}"]}</p></div>'
            f'<dl>{"".join(f"<div><dt>{name}</dt><dd>{said}</dd></div>" for name, said in facts)}</dl></div></details>')


def files(index: dict, language: str, catalog: dict, home: str) -> str:
    """Each family of devices, its drawing and its formats."""
    there, parts = names(index), []
    for group in GROUPS:
        if group and not any(on(index["apps"], key) for key in group):
            continue
        inside = [one for one in FORMATS if (set(one.on) & set(group) if group else not one.on)]
        # What two families share is with the first, and opens there.
        inside = [one for one in inside if not one.on or next(those for those in GROUPS if set(those) & set(one.on)) == group]
        title = " / ".join(CONSOLES[key].removeprefix("PlayStation ") if at else CONSOLES[key] for at, key in enumerate(group)) or catalog["gd_any"]
        parts.append(f'<section class="kinds-of" data-on="{" ".join(sorted({key for one in inside for key in one.on}))}"><h3>{devices.drawn(group[0]) if group else ""}{title}</h3>'
                     f'<div class="kinds">{"".join(entry(one, there, catalog, home, group) for one in inside)}</div></section>')
    return "".join(parts)


def glossary(catalog: dict) -> str:
    return "".join(fold(f"words-{theme}", catalog[f"gd_{theme}"],
                        f'<dl class="rows">{"".join(f"""<div id="{word}"><dt>{catalog[f"gw_{word}"]}</dt><dd>{catalog[f"gw_{word}_text"]}</dd></div>""" for word in inside)}</dl>',
                        ", ".join(catalog[f"gw_{word}"] for word in inside), wide=True, level=3) for theme, inside in WORDS.items())


def page(index: dict, language: str, catalog: dict, home: str) -> dict:
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["gd_title"]}</h1>\n    <p class="lede">{catalog["gd_lede"]}</p>\n  </section>',
        "clearing": art.clearing(), "signpost": art.signpost(catalog["gd_scene"]), "field": attribute(catalog["gd_field"]),
        "symbols": devices.symbols("all"), "devices": devices.choice(index["apps"], catalog, every=True),
        "files": files(index, language, catalog, home), "words": glossary(catalog),
    }
