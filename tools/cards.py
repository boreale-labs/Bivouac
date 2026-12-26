"""What tells a program from the others on a visitor's own card, for the consoles whose card can be read beside the
Switch's (site/assets/card-reader.js reads the same in the browser). Nothing is run, nor written.

Each program of a release file gives its size, its SHA-256, and what it says of itself, where its console keeps that:

- Wii, and the Wii U's older programs: a meta.xml in the same folder, for the Homebrew Channel and the Homebrew Launcher;
- Wii U: a bundle's meta.ini (wuhb), which has no version, and the notes a plugin or a module of Aroma carries (wps, wms);
- 3DS: an SMDH, which has no version (3dsx, cia), and the number a title is installed under (cia); a plugin's header (3gx);
- PSP: a PARAM.SFO (pbp), whose version is left out: the tools write 1.00 whatever the author's; the name of a module (prx).
"""
import hashlib
import html
import re
import struct
import zlib
from posixpath import basename, dirname

import handheld
import psp
import wii

CONSOLES = ("wii", "wiiu", "n3ds", "psp")
ENDS = {"wii": (".dol", ".elf"), "wiiu": (".wuhb", ".rpx", ".elf", ".wps", ".wms"), "n3ds": (".3dsx", ".cia", ".3gx", ".firm"), "psp": (".pbp", ".prx")}
META = "meta.xml"
LONGEST = 128                                            # of what a program says of itself
SHOWN = 1                                                # an SMDH's second title is the English one


def said(name="", author="", version="") -> dict | None:
    """A name without which nothing is said, then an author and a version."""
    tidy = [" ".join(re.sub(r"[\x00-\x1f\x7f]", " ", one).split())[:LONGEST] for one in (name, author, version)]
    return dict(zip(("name", "author", "version"), (one or None for one in tidy), strict=True)) if tidy[0] else None


def meta(data: bytes) -> dict | None:
    """The meta.xml of a folder of apps/. Many are not quite XML: the first of each field is taken as it is written."""
    text = re.sub(r"<!--.*?-->", "", data.decode("utf-8", "replace"), flags=re.DOTALL)
    field = lambda name: html.unescape(found[1]) if (found := re.search(rf"<{name}>([^<]*)</{name}>", text, re.IGNORECASE)) else ""   # noqa: E731
    return said(field("name"), field("coder") or field("author"), field("version"))


def bundle(data: bytes) -> dict | None:
    """The meta.ini of a wuhb, found in the table of its files as wii.wuhb_icon() finds its icon."""
    if len(data) < wii.WUHB_HEADER:
        return None
    table, size, content = struct.unpack_from(">QQQ", data, 0x38)
    names = data[table:table + size]
    at = names.find(b"meta.ini") - 32
    if at < 0:
        return None
    start, length = struct.unpack_from(">QQ", names, at + 8)
    text = data[content + start:content + start + min(length, 4096)].decode("utf-8", "replace")
    field = lambda name: found[1] if (found := re.search(rf"^{name}\s*=\s*(.*)$", text, re.MULTILINE | re.IGNORECASE)) else ""   # noqa: E731
    return said(field("longname") or field("shortname"), field("author"))


def noted(data: bytes) -> dict | None:
    """The section a plugin or a module of Aroma describes itself in: `name=…`, `author=…`, `version=…`, each ended by a zero."""
    table, = struct.unpack_from(">I", data, 32)
    size, count, _ = struct.unpack_from(">HHH", data, 46)
    names, last = wii.sections(data), struct.unpack_from(">H", data, 50)[0]
    for at in range(count):
        header = data[table + size * at:table + size * at + 40]
        if len(header) < 40 or at == last:
            continue
        name, _, flags, _, start, length = struct.unpack_from(">IIIIII", header)
        if names[name:].split(b"\0")[0] not in (b".wups.meta", b".wums.meta"):
            continue
        held = data[start:start + length]
        try:
            held = zlib.decompressobj().decompress(held[4:], wii.NAMES) if flags & wii.DEFLATED else held
        except zlib.error:
            return None
        fields = dict(part.split("=", 1) for part in held.decode("utf-8", "replace").split("\0") if "=" in part)
        return said(fields.get("name") or fields.get("export_name") or fields.get("module_name", ""), fields.get("author", ""), fields.get("version", ""))
    return None


def smdh(data: bytes) -> dict | None:
    """The title and the publisher an SMDH shows, in English when it has it."""
    if not data.startswith(handheld.SMDH) or len(data) < 0x2008:
        return None
    text = lambda at, size: data[at:at + size].decode("utf-16-le", "replace").split("\0")[0]   # noqa: E731
    for language in (SHOWN, *range(16)):
        at = 8 + 0x200 * language
        if found := said(text(at, 0x80), text(at + 0x180, 0x80)):
            return found
    return None


def title(data: bytes) -> tuple[str | None, dict | None]:
    """The number a cia is installed under, from its ticket, and its SMDH, where handheld.cia_icon() looks for it."""
    sizes, at, starts = struct.unpack_from("<IIIIQ", data, 8), 0, []
    for size in (handheld.CIA_HEADER, *sizes[:3], sizes[4]):
        starts.append(at)
        at = (at + size + 63) // 64 * 64
    ticket = data[starts[2]:starts[2] + sizes[1]]
    number = ticket[0x1DC:0x1E4].hex().upper() if ticket.startswith(b"\0\1\0\4") and len(ticket) >= 0x1E4 else None
    kept = smdh(data[at + handheld.CIA_META_ICON:at + handheld.CIA_META_ICON + handheld.SMDH_SIZE]) if sizes[3] >= handheld.CIA_META else None
    if not kept and (found := data.find(handheld.SMDH)) >= 0:
        kept = smdh(data[found:found + handheld.SMDH_SIZE])
    return number, kept


def plugin(data: bytes) -> dict | None:
    """The header of a 3gx: its version in its three highest bytes, then where its author and its title are."""
    if len(data) < 0x20:
        return None
    version, _, author_size, author, title_size, name = struct.unpack_from("<6I", data, 8)
    text = lambda at, size: data[at:at + min(size, 512)].split(b"\0")[0].decode("utf-8", "replace")   # noqa: E731
    return said(text(name, title_size), text(author, author_size), ".".join(str(version >> shift & 255) for shift in (24, 16, 8)) if version else "")


def sfo(data: bytes) -> dict[str, str]:
    """The texts of the PARAM.SFO that an EBOOT.PBP begins with."""
    start, end = struct.unpack_from("<II", data, 8)
    held = data[start:end]
    if not held.startswith(b"\0PSF") or len(held) < 20:
        return {}
    keys, values, count = struct.unpack_from("<III", held, 8)
    found = {}
    for at in range(20, min(20 + 16 * count, len(held) - 15), 16):
        key, form, size, _, value = struct.unpack_from("<HHIII", held, at)
        if form == 0x0204:
            found[held[keys + key:].split(b"\0")[0].decode("ascii", "replace")] = held[values + value:values + value + size].split(b"\0")[0].decode("utf-8", "replace")
    return found


def module(data: bytes) -> dict | None:
    """The name of a PSP module: in the header of one made small, or in the part its first segment points at."""
    if data.startswith(psp.SMALL):
        at = 0x0A
    else:
        segments, = struct.unpack_from("<I", data, 28)
        if segments + 16 > len(data):
            return None
        at = (struct.unpack_from("<I", data, segments + 12)[0] & 0x7FFFFFFF) + 4
    return said(data[at:at + 28].split(b"\0")[0].decode("ascii", "replace"))


def one(console: str, data: bytes, beside: bytes | None) -> tuple[str | None, dict | None, str | None]:
    """The kind of a program, what it says of itself, and its number when it is a title to install."""
    if console == "psp":
        kind, _ = psp.one(data)
        if kind == "pbp":
            held = sfo(data)
            return kind, said(held.get("TITLE", "")), None
        return kind, module(data) if kind else None, None
    if console == "n3ds":
        kind, _ = handheld.one(data)
        if kind == "3dsx":
            at = struct.unpack_from("<I", data, 0x20)[0] if struct.unpack_from("<H", data, 4)[0] >= 0x2C else 0
            return kind, smdh(data[at:at + handheld.SMDH_SIZE]) if at else None, None
        if kind == "cia":
            number, held = title(data)
            return kind, held, number
        return kind, plugin(data) if kind == "3gx" else None, None
    kind, _ = wii.one(data, "dol" if console == "wii" else "hbl")
    if kind == "wuhb":
        return kind, bundle(data), None
    if kind in ("wps", "wms"):
        return kind, noted(data), None
    return kind, meta(beside) if beside else None, None


def read(console: str, name: str, data: bytes, deeper: bool = True) -> list[dict]:
    """[{path, kind, size, sha256, said, title}] of the programs of a release file, alone or in an archive."""
    data = data.removeprefix(wii.SPLIT)
    files = {name: data}
    if data.startswith((handheld.ZIP, handheld.SEVEN)):
        files = handheld.held(data, lambda path: path.lower().endswith(ENDS[console]) or basename(path).lower() == META)
        if deeper and not files:
            inside = handheld.held(data, lambda path: path.lower().endswith((".zip", ".7z")))
            return [found for path in sorted(inside) for found in read(console, path, inside[path], deeper=False)]
    metas, found = {dirname(path): held for path, held in files.items() if basename(path).lower() == META}, []
    for path, program in sorted(files.items()):
        if basename(path).lower() == META or path.startswith("__MACOSX/"):
            continue
        try:
            kind, says, number = one(console, program, metas.get(dirname(path)))
        except struct.error:
            continue
        if kind:
            found.append({"path": path, "kind": kind, "size": len(program), "sha256": hashlib.sha256(program).hexdigest(), "said": says, "title": number})
    return found
