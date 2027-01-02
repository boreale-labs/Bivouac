"""The sheets (apps/<family>/<console>/<range>/<id>.json): one homebrew each, accepted by a person.
Their format is in docs/format.md; tools/check.py says what is wrong with them.
"""
import json
import re
from pathlib import Path

import quality
import relations
import source
import threads

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = 1
CATEGORIES = ("controllers", "emulators", "files", "games", "launchers", "media", "mods",
              "network", "overlays", "saves", "stores", "streaming", "system", "themes")
# The folders of apps/: a family, then a console.
FAMILIES = {"nintendo": ("switch", "switch2", "n3ds", "nds", "wiiu", "wii", "gamecube"), "playstation": ("ps2", "ps3", "ps4", "ps5", "psp", "vita"), "microsoft": ("xbox", "xbox360", "xboxone"), "lg": ("webos",), "samsung": ("tizen",), "valve": ("deck",)}
CONSOLES = tuple(console for consoles in FAMILIES.values() for console in consoles)
# The consoles whose maker runs no online service any more: nothing is left to ban a console or an account from, so a sheet
# for these alone never speaks of a ban. A console whose maker still serves updates or past purchases is not here.
DECK = "deck"           # the Steam Deck: what is listed for it are plugins of Decky Loader, never programs of their own
OFFLINE = ("nds", "gamecube", "ps2", "xbox")
# GitHub lists the first 1,000 files of a folder and hides the rest. So on every console, a sheet goes in the folder
# of RANGES that holds the first character of its id, and `tools/check.py --move` puts it there. The ranges are the
# same everywhere and do not change with the counts: they were cut so that the longest consoles get folders of
# 50 to 350 sheets. tools/check.py warns from NEAR sheets in one folder and refuses more than MOST.
RANGES = ("0-c", "d-h", "i-o", "p-r", "s-u", "v-z")
NEAR, MOST = 900, 1000
# The models of a console a file can be for alone. One is added here when a sheet needs it.
MODELS = {"xboxone": {"one": "Xbox One", "series": "Xbox Series"}}
# What a file is, on the consoles where its name does not say it (tools/handheld.py, tools/playstation.py, tools/ps3.py, tools/psp.py, tools/vita.py, tools/television.py, tools/wii.py, tools/gamecube.py, tools/ps2.py and tools/xbox.py check it).
KINDS = {"n3ds": ("cia", "3dsx", "3gx", "firm"), "nds": ("nds",), "wiiu": ("wuhb", "rpx", "hbl", "wps", "wms", "wup"), "wii": ("dol", "wad"), "gamecube": ("cube", "gci", "iso", "data"),
         "ps2": ("ee", "iso", "data"), "ps3": ("pkg", "self", "sprx", "app", "bin", "data"), "psp": ("pbp", "prx", "data"),
         "ps4": ("pkg", "elf", "bin", "prx"), "ps5": ("pkg", "elf", "bin", "app"), "vita": ("vpk", "app", "skprx", "suprx"),
         "xbox": ("xbe", "iso", "flash", "data"), "xbox360": ("xex", "plugin", "stfs", "xenon", "flash", "data"), "xboxone": ("msix", "exe", "data"),
         "webos": ("ipk",), "tizen": ("wgt", "tpk")}
# What people use it for, finer than its category: two sheets with one in common are similar (docs/relations.md).
PURPOSES = ("account-activation", "achievements", "ambient-lighting", "android-games", "arcade-game", "archive-extractor", "battery", "benchmark", "bluetooth-audio",
            "bluetooth-controllers", "book-reader", "boot-logos", "bootloader", "bootloader-settings", "button-remapping", "calculator", "chat",
            "cheats", "clocks", "cloud-gaming", "cloud-storage", "console-details", "console-language", "console-lights",
            "controller-lights", "controller-tester", "cryptocurrency", "custom-firmware", "debugger", "demo", "desktop-pets", "dictionary", "discord-status",
            "dns-server", "dns-tester", "docked-mode", "drawing", "emulator-3ds", "emulator-amiga", "emulator-arcade",
            "emulator-atari", "emulator-chip-8", "emulator-commodore", "emulator-dreamcast", "emulator-ds", "emulator-flash", "emulator-game-boy",
            "emulator-gamecube", "emulator-intellivision", "emulator-java-phone", "emulator-mega-drive", "emulator-msx", "emulator-n64",
            "emulator-nes", "emulator-pc-98", "emulator-pc-engine", "emulator-pico-8", "emulator-playstation", "emulator-ps2",
            "emulator-ps3", "emulator-psp", "emulator-saturn", "emulator-snes", "emulator-switch", "emulator-tamagotchi", "emulator-virtual-boy",
            "emulator-vita", "emulator-wii", "emulator-wii-u", "emulator-xbox", "emulator-xbox-360", "exploit-launcher", "fan-control",
            "fighting-game", "figure-emulation", "file-manager", "file-server", "file-transfer", "for-children", "frame-rate", "ftp-server",
            "game-dumper", "game-engine", "game-hiding", "game-images", "game-language", "game-map", "game-mods", "game-mounter",
            "game-news", "game-patches", "game-picker", "game-plugins", "game-translation", "game-updates", "home-automation",
            "home-replacement", "home-shortcuts", "home-themes", "homebrew-enabler", "homebrew-loader", "homebrew-menu",
            "homebrew-store", "image-generator", "input-display", "internet-radio", "joy-con-camera", "kernel-patches",
            "language-model", "linux", "live-broadcast", "live-tv", "local-play", "media-requests", "media-server-client",
            "memory-editor", "message-blocker", "mii-editor", "module-manager", "motion-aiming", "motion-cues", "music-maker",
            "music-player", "overlay-loader", "overlay-menu", "package-installer", "parental-control", "payload-launcher",
            "payload-loader", "pc-streaming", "picture-viewer", "platform-game", "play-times", "pokemon-tools", "power-menu",
            "profile-pictures", "programming", "puzzle-game", "racing-game", "remote-control", "remote-play", "remote-shell",
            "rhythm-game", "role-playing-game", "rom-library", "sandbox-game", "save-editor", "save-manager", "screen-capture",
            "screen-colours", "screen-lights", "screen-test", "screensaver", "screenshot-sharing", "shooter-game", "storage-space",
            "strategy-game", "system-libraries", "system-log", "system-monitor", "system-settings", "text-editor", "timer",
            "title-manager", "torrent-client", "tv-privacy", "update-blocker", "usb-controllers", "usb-keyboard", "usb-transfer", "video-player",
            "video-sites", "visual-novels", "volume", "vpn", "weather", "web-browser", "windows", "windows-games", "youtube")
# What unlocks a console or starts it another way. Such a sheet says `unlocks`: it warns, and no app installs its file.
UNLOCKING = ("bootloader", "custom-firmware", "exploit-launcher", "homebrew-enabler")
# What a sheet warns of before its download, in the site's own words (site/i18n/, `warns_*`): what it may fetch, read or
# hold that belongs to others. No app installs the file of such a homebrew.
WARNS = ("game", "copies", "emulates", "fetches", "firmware", "keys", "borrowed", "others", "discs", "sources", "channels")
# A game whose `needs` names the game's own files asks for the user's copy of it: it says `game`, or one of the warns that
# already say whose files they are. What is free to get is no one's copy to bring.
OWN_COPY = re.compile(r"\b(?:data |original game's )?files? (?:of|from) (?!a solarus)|\b(?:data files|your (?:own )?(?:pc )?copy)\b", re.IGNORECASE)
FREE = re.compile(r"\bfree\b|its page links to", re.IGNORECASE)
COPIED = ("game", "copies", "discs", "borrowed")


def asks_game(sheet: dict) -> bool:
    """Whether it is a port, an engine or a mod that does nothing without the files of the game it was made for: it says
    `game`, or its `needs` asks for them and another warn already says whose they are. False says nothing is known."""
    warns, needs = sheet.get("warns") or [], sheet.get("needs") or ""
    return "game" in warns or (sheet.get("category") in ("games", "mods") and any(kind in COPIED for kind in warns)
                               and bool(OWN_COPY.search(needs)) and not FREE.search(needs))
SUMMARY = 120
REQUIRED = {"schema", "id", "name", "summary", "category", "repository", "files", "reviewed"}
# What a sheet may say besides, read in its project's repository; `told` lists what is translated.
MORE = ("know", "features", "controls", "docs", "purposes", "authors", "threads")
FIELDS = REQUIRED | {"needs", "ours", "unlocks", "warns", "root", "store", "logo", "shots", "shots_elsewhere", "touches", "risks", "relations", "gone", "copy", *MORE}
SHOWN = ("id", "name", "summary", "category", "needs", "ours", "unlocks", "warns", "root", "store", *MORE, "reviewed")      # What the index repeats.
KNOW, FEATURE, DOES, RISK = 200, 100, 70, 130         # characters
HOSTS = r"user-images\.githubusercontent\.com|github\.com/user-attachments/assets|i\.imgur\.com"     # where a README keeps its pictures
ADDRESS = re.compile(r"[\w.+-]+@[\w-]+\.\w+")


def place(sheet: dict) -> str:
    """Where a sheet goes: the folder of the first console of its `files`, then of the range
    of its id's first character. A homebrew for several consoles has one sheet,
    and a console added later does not move it."""
    console = sheet["files"][0]["console"]
    family = next(family for family, consoles in FAMILIES.items() if console in consoles)
    return f"apps/{family}/{console}/{span(sheet['id'])}/{sheet['id']}.json"


def span(name: str) -> str:
    """The folder of an id among those of its console: the range its first character is in. Digits come before letters."""
    return next((one for one in RANGES if name[0] <= one[-1]), RANGES[-1])


def paths(folder: Path = ROOT / "apps") -> list[Path]:
    """Every sheet's file, by id, whatever its folder."""
    return sorted(folder.rglob("*.json"), key=lambda path: path.name)


def load(folder: Path = ROOT / "apps") -> list[dict]:
    """Every sheet, by id. One of a newer schema counts as absent."""
    found = [json.loads(path.read_text(encoding="utf-8")) for path in paths(folder)]
    return [sheet for sheet in found if sheet.get("schema") == SCHEMA]


def warned(value: object) -> bool:
    """Whether it is a good `warns`: at least one of the kinds, none twice."""
    return isinstance(value, list) and bool(value) and all(isinstance(one, str) and one in WARNS for one in value) and len(set(value)) == len(value)


def told(sheet: dict) -> list[str]:
    """Every English text of a sheet that the site translates."""
    lines = [sheet["summary"], *(sheet[field] for field in ("needs", "know") if sheet.get(field)), *sheet.get("features", [])]
    lines += [control["does"] for control in sheet.get("controls", [])]
    lines += [one["adds"] for one in sheet.get("relations", []) if one["kind"] == "fork_of"]
    return lines + [risk[field] for risk in sheet.get("risks", []) for field in ("what", "protect")]


def withdrawn(root: Path = ROOT) -> set[int]:
    """The repositories whose author asked to be left out."""
    data = json.loads((root / "withdrawn.json").read_text(encoding="utf-8"))
    return {entry["repository"] for entry in data["withdrawn"]} if data.get("schema") == SCHEMA else set()


def line(value, longest: int) -> bool:
    return isinstance(value, str) and 0 < len(value) <= longest and value == value.strip() and "\n" not in value and not ADDRESS.search(value)


def model(value, console: str) -> bool:
    return (isinstance(value, dict) and set(value) == {"name", "how", "source"} and value["name"] in MODELS.get(console, {})
            and value["how"] in ("only", "made") and line(value["source"], KNOW))


def firmware(value) -> bool:
    return (isinstance(value, dict) and bool(value) and set(value) <= {"min", "max", "source"}
            and all(isinstance(one, str) and re.fullmatch(r"\d+\.\d+(\.\d+)?", one) for key, one in value.items() if key != "source")
            and ("source" not in value or line(value["source"], KNOW)))


def more(sheet: dict) -> list[str]:
    """What is wrong with the optional fields."""
    wrong = []
    if "know" in sheet and not line(sheet["know"], KNOW):
        wrong.append(f"`know` is one or two sentences, {KNOW} characters at most")
    features = sheet.get("features", ["-", "-"])
    if not isinstance(features, list) or not 2 <= len(features) <= 5 or not all(line(one, FEATURE) and one[-1] != "." for one in features):
        wrong.append(f"`features` is two to five lines of {FEATURE} characters at most, without a full stop")
    controls = sheet.get("controls", [{"press": "-", "does": "-"}])
    if (not isinstance(controls, list) or not 1 <= len(controls) <= 8
            or not all(isinstance(one, dict) and set(one) == {"press", "does"} and line(one["press"], 30) and line(one["does"], DOES) for one in controls)):
        wrong.append("`controls` is a list of {press, does}, eight at most")
    if "docs" in sheet and not (line(sheet["docs"], 200) and re.fullmatch(r"https://github\.com/\S+", sheet["docs"])):
        wrong.append("`docs` is an address on GitHub: the site links nothing else")
    purposes = sheet.get("purposes", ["-"])
    if not isinstance(purposes, list) or not purposes or len(set(map(str, purposes))) != len(purposes) or ("purposes" in sheet and not set(map(str, purposes)) <= set(PURPOSES)):
        wrong.append("`purposes` is a list of what it is used for, among PURPOSES (tools/sheets.py)")
    if "relations" in sheet and not (isinstance(sheet["relations"], list) and sheet["relations"] and all(relations.relation(one, sheet["id"]) for one in sheet["relations"])):
        wrong.append("each of `relations` is {kind, to, quote, source} (docs/relations.md)")
    if "authors" in sheet and not (isinstance(sheet["authors"], list) and sheet["authors"] and all(relations.author(one) for one in sheet["authors"])):
        wrong.append("each of `authors` is {login, quote, source}: a co-author, besides the repository's owner")
    wrong += threads.wrong(sheet)
    shots, logo = sheet.get("shots", []), sheet.get("logo", False)
    if not isinstance(shots, list) or len(shots) > 4 or not all(picture(one) for one in shots):
        wrong.append("`shots` is four pictures at most, each a path in the repository, or {path or url, version} (docs/format.md)")
    if not (logo is False or path(logo)):
        wrong.append("`logo` is a picture's path in the repository, or false")
    if "shots_elsewhere" in sheet and not (isinstance(sheet["repository"], dict) and re.fullmatch(
            rf"https://github\.com/{re.escape(str(sheet['repository'].get('name')))}[/#]\S+", str(sheet["shots_elsewhere"]))):
        wrong.append("`shots_elsewhere` is the address of a page of its repository that shows pictures")
    if "touches" in sheet and not touches(sheet["touches"]):
        wrong.append("`touches` is {read, changes, listens} (docs/format.md)")
    if "risks" in sheet and not (isinstance(sheet["risks"], list) and sheet["risks"] and all(risk(one) for one in sheet["risks"])):
        wrong.append("each of `risks` is {kind, what, protect, quote, source, date} and maybe `system` (docs/format.md)")
    return wrong


def touches(value) -> bool:
    """What a person read in the code, at one commit: each thing it changes on the console, and the line that does it."""
    place = lambda one: isinstance(one, str) and bool(re.fullmatch(r"[\w. /()+-]+(#L\d+)?", one)) and ".." not in one and one[0] != "/"   # noqa: E731
    if not isinstance(value, dict) or not {"read"} < set(value) <= {"read", "changes", "listens"} or not re.fullmatch(r"[0-9a-f]{40}", str(value["read"])):
        return False
    changes, listens = value.get("changes", []), value.get("listens", {"how": "no"})
    if (not isinstance(changes, list) or not all(isinstance(one, dict) and set(one) == {"what", "where"} and one["what"] in quality.CHANGES and place(one["where"]) for one in changes)
            or len({one["what"] for one in changes}) != len(changes)):
        return False
    return isinstance(listens, dict) and (listens == {"how": "no"} or (set(listens) == {"how", "where"} and listens["how"] in ("guarded", "open") and place(listens["where"])))


def risk(value) -> bool:
    """A documented risk: what can happen, how to protect oneself, and where its author or an advisory says so."""
    needed = {"kind", "what", "protect", "quote", "source", "date"}
    return (isinstance(value, dict) and needed <= set(value) <= needed | {"system"} and value["kind"] in quality.RISKS
            and all(line(value[field], longest) and value[field][-1] != "." for field, longest in (("what", RISK), ("protect", RISK)))
            and line(value["quote"], KNOW) and firmware(value.get("system", {"min": "1.0.0"})) and "source" not in value.get("system", {})
            and bool(re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+/(blob|issues|security/advisories|releases/tag)/\S+", str(value["source"])))
            and bool(re.fullmatch(r"20\d\d-[01]\d-[0-3]\d", str(value["date"]))))


def path(value) -> bool:
    return isinstance(value, str) and bool(re.fullmatch(r"[\w. /()-]+\.(png|jpe?g|webp|gif)", value, re.IGNORECASE)) and ".." not in value and value[0] != "/"


def plain(install):
    """An `install` whose `from` may have a `*`, for a folder named after the version."""
    return {**install, "from": str(install["from"]).replace("*", "x")} if isinstance(install, dict) and "from" in install else install


def shot(value: str | dict) -> dict:
    """A capture as a sheet names it: {path} in the repository or {url} its README shows, and maybe the `version` it shows."""
    return value if isinstance(value, dict) else {"path": value}


def picture(value) -> bool:
    if isinstance(value, str):
        return path(value)
    if not isinstance(value, dict) or set(value) - {"version"} not in ({"path"}, {"url"}) or not line(value.get("version", "-"), 40):
        return False
    return path(value["path"]) if "path" in value else bool(re.fullmatch(rf"https://({HOSTS})/[\w./-]+", str(value["url"])))


def stored(sheet: dict, entry: dict) -> bool:
    """Whether a file may name no release file: a plugin that Decky's store builds from the repository."""
    return entry.get("console") == DECK and sheet.get("store") is True


def problems(name: str, sheet: dict) -> list[str]:
    """What is wrong with one sheet, in words; `name` is its file's, without .json."""
    if not isinstance(sheet, dict):
        return ["is not an object"]
    wrong = [f"misses `{field}`" for field in sorted(REQUIRED - set(sheet))]
    wrong += [f"has an unknown field `{field}`" for field in sorted(set(sheet) - FIELDS)]
    if wrong:
        return wrong
    if sheet["schema"] != SCHEMA:
        wrong.append(f"`schema` must be {SCHEMA}")
    if sheet["id"] != name or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", str(sheet["id"])):
        wrong.append("`id` must be the file's name, in lowercase letters, digits and hyphens")
    for field in ("name", "summary", "needs"):
        value = sheet.get(field, "-")
        if not isinstance(value, str) or not value.strip() or value != value.strip():
            wrong.append(f"`{field}` must be a text")
        elif len(value) > SUMMARY:
            wrong.append(f"`{field}` is over {SUMMARY} characters")
        elif ADDRESS.search(value):
            wrong.append(f"`{field}` holds an e-mail address")
    if isinstance(sheet["summary"], str) and sheet["summary"].endswith("."):
        wrong.append("`summary` is a line, without a full stop")
    wrong += more(sheet)
    if sheet["category"] not in CATEGORIES:
        wrong.append(f"`category` must be one of {', '.join(CATEGORIES)}")
    if sheet.get("ours", True) is not True:
        wrong.append("`ours` is true or absent")
    if sheet.get("unlocks", True) is not True:
        wrong.append("`unlocks` is true or absent")
    if "warns" in sheet and not warned(sheet["warns"]):
        wrong.append(f"`warns` is a list of {', '.join(WARNS)}, each once")
    needs = sheet.get("needs")
    if (sheet["category"] == "games" and isinstance(needs, str) and OWN_COPY.search(needs) and not FREE.search(needs)
            and not any(kind in COPIED for kind in sheet.get("warns") or [])):
        wrong.append("`warns` must say `game`: its `needs` asks for a game's own files")
    purposes = sheet.get("purposes")
    if "unlocks" not in sheet and isinstance(purposes, list) and any(purpose in UNLOCKING for purpose in purposes):
        wrong.append("`unlocks` is missing: what its `purposes` say needs the warning on its sheet")
    if not re.fullmatch(r"20\d\d-[01]\d-[0-3]\d", str(sheet["reviewed"])):
        wrong.append("`reviewed` must be a day, YYYY-MM-DD")
    if "copy" in sheet and not ("gone" in sheet and re.fullmatch(r"[\w.-]+/[\w.-]+", str(sheet["copy"]))):
        wrong.append("`copy` is `owner/name`, on a sheet whose repository is `gone`")
    if "gone" in sheet and not re.fullmatch(r"20\d\d-[01]\d-[0-3]\d", str(sheet["gone"])):
        wrong.append("`gone` is the day its repository was seen to be gone, YYYY-MM-DD, or absent")
    repository = sheet["repository"]
    if (not isinstance(repository, dict) or set(repository) != {"id", "name"} or type(repository["id"]) is not int
            or not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", str(repository["name"]))):
        wrong.append("`repository` must be {id, name}: GitHub's number and owner/name")
    files = sheet["files"]
    if not isinstance(files, list) or not files:
        return wrong + ["`files` must name at least one release file"]
    for entry in files:
        if not isinstance(entry, dict) or not {"console", *(() if stored(sheet, entry) else ("file",))} <= set(entry) <= {"console", "file", "kind", "programs", "firmware", "model", "install"}:
            wrong.append("each of `files` is {console, file} and maybe `kind`, `programs`, `firmware`, `model` and `install`")
        elif entry["console"] not in CONSOLES or not isinstance(entry.get("file", ""), str) or not isinstance(entry.get("programs", ""), str):
            wrong.append(f"a file's `console` is {', '.join(CONSOLES)}, its `file` and `programs` are patterns")
        elif not firmware(entry.get("firmware", {"min": "1.0.0"})):
            wrong.append("a file's `firmware` is {min, max, source}, one at least: versions such as 9.0.0, and the author's sentence")
        elif "model" in entry and not model(entry["model"], entry["console"]):
            wrong.append("a file's `model` is {name, how, source}: one of its console's MODELS (tools/sheets.py), `only` or `made`, and the author's sentence")
        elif "install" in entry and (entry["console"] not in source.CARDS or source.install(plain(entry["install"]), entry["console"]) or entry["install"]["how"] not in source.WAYS):
            wrong.append("a file's `install` is {how, to} or {how, from, to, take} (docs/source.md), for a Switch only, and as its author's manual says")
        elif entry.get("kind") not in KINDS.get(entry["console"], (None,)):
            kinds = KINDS.get(entry["console"])
            wrong.append(f"a file for {entry['console']} has a `kind`: {', '.join(kinds)}" if kinds else "a Switch file has no `kind`")
    consoles = [entry.get("console") for entry in files if isinstance(entry, dict)]
    if len(set(map(str, consoles))) != len(consoles):
        wrong.append("`files` has two entries for one console")
    plugin = any(isinstance(entry, dict) and entry.get("console") == DECK for entry in files)
    for field in ("root", "store"):
        if field in sheet and (not plugin or sheet[field] is not True):
            wrong.append(f"`{field}` is `true` on a plugin of the Steam Deck, or is left out")
    return wrong
