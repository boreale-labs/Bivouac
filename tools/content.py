"""What a homebrew's file holds and what it may ask of the console, read from
its bytes: nothing is run (docs/format.md, `inside`).

- An .nro (or .ovl) ends with its assets: a 256-pixel icon, a NACP (name,
  author, version) and a RomFS (switchbrew.org/wiki/NRO, /wiki/NACP, /wiki/RomFS).
- A system module's `main.npdm` lists the services it may open and the oldest
  kernel it accepts (switchbrew.org/wiki/NPDM).
- An .nro lists none. libnx gives a service its name as a number written in the
  code (`smEncodeName`), so the numbers its instructions build are compared
  with the names known here. One found: the program holds the code that opens
  it, not that it does so each time.
"""
import hashlib
import re
import subprocess
import tempfile
import zipfile
import io
from pathlib import Path

from programs import Unreadable, nso_text, pfs0, word

ICON_LARGEST = 2 * 1024 * 1024
MAX_FILES = 20000          # of an archive or a RomFS

# What a person would want to know that a program can reach, and the services
# that say so. Left out: those any program made with libnx opens at its start
# (sm, fsp-srv, appletOE, hid, time, set:sys, apm, nvdrv, vi:m), which would tell nothing.
ACCESS = {
    "network": ("bsd:u", "bsd:s", "sfdnsres", "nsd:u", "nifm:u", "nifm:s", "nifm:a", "ssl", "ssl:s", "socket:u"),
    "nearby": ("ldn:u", "ldn:s", "ldn:m", "lp2p:app", "lp2p:sys", "wlan:inf", "wlan:lcl"),
    "accounts": ("acc:u0", "acc:u1", "acc:su", "acc:aa"),
    "titles": ("ncm", "ns:am2", "ns:su", "ns:ec", "ns:rid", "ns:web", "ns:ro", "lr"),
    "programs": ("pm:shell", "pm:dmnt", "pm:info", "ldr:dmnt", "ldr:shel", "ldr:pm", "dmnt:cht", "dmnt:-", "ro:dmnt", "pgl"),
    "clocks": ("pcv", "clkrst", "clkrst:i", "fan", "tc", "ts", "rgltr"),
    "power": ("bpc", "bpc:c", "bpc:ams", "spsm"),
    "controllers": ("hid:sys", "hid:dbg", "hid:server", "btdrv", "btm", "btm:sys", "btm:dbg", "bt", "btp:sys", "xcd:sys", "hidbus"),
    "usb": ("usb:ds", "usb:hs", "usb:hs:a", "usb:pm"),
    "capture": ("grc:c", "grc:d", "caps:u", "caps:a", "caps:c", "caps:sc", "caps:ss", "caps:su"),
    "activity": ("pdm:qry", "pdm:ntfy"),
    "brightness": ("lbl",),
    "nfc": ("nfp:user", "nfp:sys", "nfp:dbg", "nfc:user", "nfc:sys", "nfc:mf:u"),
}
# Two-letter names are left to NPDMs: in code, a number that short may be anything.
CODED = {int.from_bytes(name.encode(), "little"): group for group, names in ACCESS.items() for name in names if len(name) > 2}
NAMED = {name: group for group, names in ACCESS.items() for name in names}

LANGUAGE = re.compile(r"(?:strings?|lang|text|locale)?[_.-]?([a-z]{2,3})(?:[_-](hans|hant|[a-z]{2}|419))?(?:[_-][a-z]{2})?", re.IGNORECASE)
LANGUAGES = frozenset("ar bg ca cs da de el en es et eu fa fi fr gl he hi hr hu id it ja ko lt lv ms nb nl no pl pt ro ru sk sl sr sv th tr uk vi zh".split())
OTHER_NAMES = {"jp": "ja", "kr": "ko", "cn": "zh-Hans", "tw": "zh-Hant", "chs": "zh-Hans", "cht": "zh-Hant", "br": "pt-BR", "ua": "uk", "cz": "cs", "gr": "el"}
NAMES_IN_FULL = {"english": "en", "french": "fr", "german": "de", "italian": "it", "spanish": "es", "portuguese": "pt", "russian": "ru",
                 "japanese": "ja", "korean": "ko", "dutch": "nl", "polish": "pl", "turkish": "tr", "ukrainian": "uk", "vietnamese": "vi",
                 "simplifiedchinese": "zh-Hans", "traditionalchinese": "zh-Hant", "schinese": "zh-Hans", "tchinese": "zh-Hant",
                 "chinesesimplified": "zh-Hans", "chinesetraditional": "zh-Hant", "chinese": "zh-Hans", "brazilianportuguese": "pt-BR"}
LANGUAGE_FOLDERS = frozenset("i18n l10n lang langs language languages locale locales localization translations translation strings text".split())


def quad(data: bytes, at: int) -> int:
    return word(data, at) | word(data, at + 4) << 32


def assets(data: bytes) -> dict[str, bytes]:
    """The icon, NACP and RomFS an .nro carries after its program."""
    if data[0x10:0x14] != b"NRO0":
        return {}
    start = word(data, 0x18)
    if data[start:start + 4] != b"ASET":
        return {}
    found = {}
    for number, name in enumerate(("icon", "nacp", "romfs")):
        at, size = quad(data, start + 8 + 16 * number), quad(data, start + 16 + 16 * number)
        if size and start + at + size <= len(data):
            found[name] = data[start + at:start + at + size]
    if found.get("icon", b"")[:2] != b"\xff\xd8" or len(found["icon"]) > ICON_LARGEST:
        found.pop("icon", None)
    return found


def nacp(data: bytes) -> dict:
    """The name, author and version a program gives itself; its first language that has any."""
    text = lambda at, size: data[at:at + size].split(b"\0")[0].decode("utf-8", "replace").strip()   # noqa: E731
    for language in range(16):
        name, author = text(0x300 * language, 0x200), text(0x300 * language + 0x200, 0x100)
        if name:
            return {"name": name, "author": author or None, "version": text(0x3060, 0x10) or None}
    return {}


def named(program: bytes) -> dict:
    """What tells one program from the others, on a visitor's own card: its size, its SHA-256, and the
    name, author and version it gives itself."""
    try:
        kept = assets(program).get("nacp")
    except Unreadable:
        kept = None
    return {"size": len(program), "sha256": hashlib.sha256(program).hexdigest(), "said": nacp(kept) or None if kept else None}


def romfs(data: bytes) -> list[str]:
    """The paths a RomFS holds."""
    if len(data) < 0x50 or quad(data, 0) != 0x50:
        return []
    folders_at, folders_size, files_at, files_size = quad(data, 0x18), quad(data, 0x20), quad(data, 0x38), quad(data, 0x40)
    folders, paths = {}, []
    try:
        at = 0
        while at < folders_size and len(folders) < MAX_FILES:
            here = folders_at + at
            parent, length = word(data, here), word(data, here + 0x14)
            name = data[here + 0x18:here + 0x18 + length].decode("utf-8", "replace")
            folders[at] = f"{folders.get(parent, '')}{name}/" if name else ""
            at += 0x18 + (length + 3 & ~3)
        at = 0
        while at < files_size and len(paths) < MAX_FILES:
            here = files_at + at
            parent, length = word(data, here), word(data, here + 0x1C)
            paths.append(folders.get(parent, "") + data[here + 0x20:here + 0x20 + length].decode("utf-8", "replace"))
            at += 0x20 + (length + 3 & ~3)
    except Unreadable:
        return []
    return paths


def language(name: str) -> str | None:
    """The language a file or folder is named after: fr, fr-FR, strings_fr, french."""
    name = name.lower()
    plain = re.sub(r"[^a-z]", "", name)
    if plain in NAMES_IN_FULL:
        return NAMES_IN_FULL[plain]
    match = LANGUAGE.fullmatch(name)
    if not match:
        return None
    code, region = match[1], match[2]
    if code in OTHER_NAMES and not region:
        return OTHER_NAMES[code]
    code = {"jp": "ja", "kr": "ko", "cn": "zh", "ua": "uk", "cz": "cs"}.get(code, code)
    if code not in LANGUAGES:
        return None
    if code == "zh":
        return "zh-Hant" if region in ("hant", "tw", "hk", "mo") else "zh-Hans"
    return "pt-BR" if (code, region) == ("pt", "br") else code


def languages(paths: list[str]) -> list[str]:
    """The languages found under a folder made for them; fewer than two say nothing."""
    found = set()
    for path in paths:
        *folders, file = [part for part in path.split("/") if part]
        lower = [folder.lower() for folder in folders]
        for depth, folder in enumerate(lower):
            if folder in LANGUAGE_FOLDERS:
                name = folders[depth + 1] if depth + 1 < len(folders) else file.split(".")[0]
                if code := language(name):
                    found.add(code)
                break
    return sorted(found) if len(found) > 1 else []


def coded(text: bytes) -> set[str]:
    """The services whose name a program's instructions build (MOVZ, then MOVK in the same register)."""
    words = memoryview(text[:len(text) & ~3]).cast("I")
    starts = {name & 0xFFFF for name in CODED}
    found = set()
    for at, first in enumerate(words):
        # MOVZ Xd or Wd, #imm16, its lowest half.
        if first & 0x7FE00000 != 0x52800000 or (first >> 5 & 0xFFFF) not in starts:
            continue
        register, value = first & 31, first >> 5 & 0xFFFF
        for step in range(at + 1, min(at + 24, len(words))):
            other = words[step]
            if other & 31 != register:
                continue
            if other & 0x7F800000 == 0x72800000:             # MOVK: one more half.
                value |= (other >> 5 & 0xFFFF) << 16 * (other >> 21 & 3)
            elif other & 0x7F800000 == 0x52800000:           # Another number starts there.
                break
        if value in CODED:
            found.add(CODED[value])
    return found


def nro_text(data: bytes) -> bytes:
    at, size = word(data, 0x20), word(data, 0x24)
    return data[at:at + size]


def npdm(data: bytes) -> dict:
    """What a system module declares: its number, the services it may open, the oldest kernel it accepts."""
    if data[:4] != b"META":
        raise Unreadable("not an NPDM")
    aci = word(data, 0x70)
    if data[aci:aci + 4] != b"ACI0":
        raise Unreadable("no ACI0")
    at, size = aci + word(data, aci + 0x28), word(data, aci + 0x2C)
    services, end = [], min(at + size, len(data))
    while at < end:
        control = data[at]
        length = (control & 7) + 1
        name = data[at + 1:at + 1 + length].decode("ascii", "replace")
        if not control & 0x80:                               # Not one it offers itself.
            services.append(name)
        at += 1 + length
    kernel = None
    at, size = aci + word(data, aci + 0x30), word(data, aci + 0x34)
    for where in range(at, min(at + size, len(data) - 3), 4):
        entry = word(data, where)
        if entry & 0x7FFF == 0x3FFF:                         # Fourteen ones, a zero: the kernel's version.
            kernel = f"{entry >> 19}.{entry >> 15 & 15}"
    return {"id": f"{quad(data, aci + 0x10):016X}", "services": services, "kernel": kernel}


def access(services: list[str]) -> tuple[set[str], bool]:
    """The groups of ACCESS a list of services opens, and whether it asks for all of them (`*`)."""
    found = set()
    for service in services:
        if service.endswith("*") and len(service) > 1:
            found |= {group for name, group in NAMED.items() if name.startswith(service[:-1])}
        elif service in NAMED:
            found.add(NAMED[service])
    return found, "*" in services


def listing(name: str, data: bytes) -> list[tuple[str, int]]:
    """[(path, size)] of the files of an archive; none for a lone program."""
    if name.lower().endswith(".7z"):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "file.7z"
            path.write_bytes(data)
            try:
                out = subprocess.run(["7z", "l", "-slt", "-ba", "--", str(path)], capture_output=True, timeout=60, check=True).stdout
            except (OSError, subprocess.SubprocessError):
                return []
        found = []
        for part in out.decode("utf-8", "replace").split("\n\n"):
            facts = dict(line.split(" = ", 1) for line in part.splitlines() if " = " in line)
            if facts.get("Path") and not facts.get("Attributes", "").startswith("D"):
                found.append((facts["Path"].replace("\\", "/"), int(facts.get("Size") or 0)))
        return found[:MAX_FILES]
    try:
        entries = zipfile.ZipFile(io.BytesIO(data)).infolist()
    except zipfile.BadZipFile:
        return []
    return [(entry.filename.replace("\\", "/"), entry.file_size) for entry in entries if not entry.is_dir()][:MAX_FILES]


TITLE = re.compile(r"(?:^|/)atmosphere/(?:contents|titles)/([0-9a-f]{16})/", re.IGNORECASE)
ROOTS = ("atmosphere", "switch", "config", "bootloader", "themes", "saltysd", "ultrahand", "ulaunch", "kaihen", "mods")


def places(files: list[tuple[str, int]]) -> list[dict]:
    """Where an archive's files go on the SD card, by folder: {path, files, size}."""
    found = {}
    for path, size in files:
        parts = [part for part in path.split("/") if part not in ("", ".")]
        if "__MACOSX" in parts or not parts:
            continue
        # An archive may hold the card's root in a folder of its own.
        start = next((i for i, part in enumerate(parts[:-1][:3]) if part.lower() in ROOTS), 0)
        parts = parts[start:]
        folders = parts[:-1]
        depth = 3 if [folder.lower() for folder in folders[:2]] in (["atmosphere", "contents"], ["atmosphere", "titles"]) else 2
        place = "/".join(folders[:depth]) + "/" if len(folders) > 1 else parts[0] + "/" if folders else ""
        # A file right under switch/ is said by its name; so is one at the root.
        if len(folders) <= 1 and (not folders or folders[0].lower() == "switch"):
            place = "/".join(parts)
        entry = found.setdefault(place, {"path": place, "files": 0, "size": 0})
        entry["files"] += 1
        entry["size"] += size
    return sorted(found.values(), key=lambda entry: entry["path"].lower())


def inside(name: str, data: bytes, programs: dict[str, bytes]) -> tuple[dict, bytes | None]:
    """All of the above for a release file, and the icon it carries. `programs` are those read of it."""
    files = listing(name, data)
    reached, everything, modules, said, icons, texts = set(), False, [], None, [], [path for path, _ in files]
    # The .nro named like the file or its folder first: an archive may carry other people's.
    for path, program in sorted(programs.items(), key=lambda one: (not one[0].lower().endswith(".nro"), one[0].count("/"), one[0])):
        try:
            if program[0x10:0x14] == b"NRO0":
                kept = assets(program)
                if "nacp" in kept and not said and path.lower().endswith(".nro"):
                    said = nacp(kept["nacp"]) or None
                if "icon" in kept:
                    icons.append(kept["icon"])
                if "romfs" in kept:
                    texts += romfs(kept["romfs"])
                reached |= coded(nro_text(program))
            elif program[:4] == b"PFS0":
                module = npdm(pfs0(program, "main.npdm"))
                groups, all_of_them = access(module["services"])
                reached |= groups
                if all_of_them:
                    everything = True
                    reached |= coded(nso_text(pfs0(program, "main")))
                modules.append({"id": module["id"], "path": path, "kernel": module["kernel"]})
        except Unreadable:
            continue
    boot = {match[1].upper() for path, _ in files if path.lower().endswith("/flags/boot2.flag") and (match := TITLE.search(path))}
    for module in modules:
        module["boot"] = module["id"] in boot or bool((match := TITLE.search(module["path"])) and match[1].upper() in boot)
    return {
        "said": said, "languages": languages(texts), "access": sorted(reached), "everything": everything, "modules": modules,
        "places": places(files), "files": len(files) or 1, "unpacked": sum(size for _, size in files) or len(data),
    }, icons[0] if icons else None
