"""What a release file for the Wii U or the Wii is, and the icon it carries. Nothing is run, nor written.

For the Wii: a program for the Homebrew Channel (dol, or an elf, which it opens as well), or a title to install (wad). For the
Wii U: a bundle (wuhb), which carries its icon, a program for the Homebrew Launcher (rpx; hbl, an elf, for the older ones), a
plugin or a module of Aroma (wps, wms), or a title to install (wup, a folder of files around a title.tmd). Each comes alone or
in an archive, where the first two consoles' programs often have an icon.png beside them.
"""
import struct
import zlib
from posixpath import dirname

import handheld

CONSOLES = ("wiiu", "wii")
ENDS = (".wuhb", ".rpx", ".wps", ".wms", ".elf", ".dol", ".wad", "title.tmd")
ZIP, SEVEN = handheld.ZIP, handheld.SEVEN
SPLIT = b"PK00"                                                    # some tools begin so an archive they could have cut
PNG, GZIP, ELF = b"\x89PNG", b"\x1f\x8b", b"\x7fELF\x01\x02"         # an elf of 32 bits, the highest byte first
POWERPC, PROGRAM, CAFE = 20, 2, 0xFE01                              # its machine; its type, a plain one or the Wii U's own
DEFLATED, NAMES = 0x08000000, 1024 * 1024                           # a section kept small; the most its names may weigh
DOL_HEADER, DOL_SECTIONS = 0xE4, 18                                 # what its header says; most fill it up to 0x100
MEMORY = (range(0x80000000, 0x81800000), range(0x90000000, 0x94000000))         # the two parts of a Wii's
WUHB_HEADER, WUHB_ICON, ICON_SIDE = 0x50, b"iconTex.tga.gz", 128
TGA_HEADER, LARGEST_ICON = 18, 4 * 1024 * 1024


def tga(data: bytes) -> bytes | None:
    """A bundle's icon, a TGA of 128 points a side in 32 bits, as a PNG."""
    if len(data) < TGA_HEADER:
        return None
    named, _, packed = data[:3]
    width, height, depth, said = struct.unpack_from("<HHBB", data, 12)
    at, wanted = TGA_HEADER + named, ICON_SIDE * ICON_SIDE * 4
    if packed not in (2, 10) or (width, height, depth) != (ICON_SIDE, ICON_SIDE, 32):
        return None
    points = bytearray(data[at:at + wanted]) if packed == 2 else bytearray()
    while packed == 10 and len(points) < wanted and at < len(data):         # runs: a point repeated, or several in a row
        count = (data[at] & 127) + 1
        size = 4 if data[at] & 128 else 4 * count
        points += data[at + 1:at + 1 + size] * (count if data[at] & 128 else 1)
        at += 1 + size
    if len(points) != wanted or len(set(struct.unpack(f"<{wanted // 4}I", points))) == 1:       # Cut, or nothing was drawn.
        return None
    points[0::4], points[2::4] = points[2::4], points[0::4]
    line = ICON_SIDE * 4
    rows = [bytes(points[start:start + line]) for start in range(0, wanted, line)]
    return handheld.packed(ICON_SIDE, rows if said & 0x20 else rows[::-1])


def wuhb_icon(data: bytes) -> bytes | None:
    """The icon in a bundle's `meta` folder, found in the table of its files."""
    table, size, content = struct.unpack_from(">QQQ", data, 0x38)
    names = data[table:table + size]
    at = names.find(WUHB_ICON) - 32
    if at < 0:
        return None
    start, length = struct.unpack_from(">QQ", names, at + 8)
    held = data[content + start:content + start + min(length, LARGEST_ICON)]
    try:
        return tga(zlib.decompressobj(wbits=31).decompress(held, LARGEST_ICON)) if held.startswith(GZIP) else None
    except zlib.error:
        return None


def sections(data: bytes) -> bytes:
    """The names of an elf's sections: a plugin's and a module's say what it is."""
    table, = struct.unpack_from(">I", data, 32)
    size, _, at = struct.unpack_from(">HHH", data, 46)
    header = data[table + size * at:table + size * at + 40]
    if len(header) < 40:
        return b""
    _, _, flags, _, start, length = struct.unpack_from(">IIIIII", header)
    held = data[start:start + length]
    try:
        return zlib.decompressobj().decompress(held[4:], NAMES) if flags & DEFLATED else held[:NAMES]
    except zlib.error:
        return b""


def in_memory(address: int) -> bool:
    return any(address in part for part in MEMORY)


def is_dol(data: bytes) -> bool:
    """A dol has no mark of its own: its header must describe parts that are in the file, and go to the console's memory."""
    if len(data) <= DOL_HEADER:
        return False
    words = struct.unpack_from(">57I", data)
    parts = [(words[i], words[i + DOL_SECTIONS]) for i in range(DOL_SECTIONS) if words[i + 2 * DOL_SECTIONS]]
    return bool(parts) and in_memory(words[56]) and all(DOL_HEADER <= start < len(data) and in_memory(address) for start, address in parts)


def one(data: bytes, kind: str) -> tuple[str | None, bytes | None]:
    """The kind of one file (None: not recognised), and its icon. A plain elf is for the console the sheet says."""
    if data.startswith(b"WUHB") and len(data) >= WUHB_HEADER:
        return "wuhb", wuhb_icon(data)
    if data.startswith(ELF) and len(data) >= 52:
        sort, machine = struct.unpack_from(">HH", data, 16)
        if machine != POWERPC or sort not in (PROGRAM, CAFE):
            return None, None
        if sort == PROGRAM:
            return "dol" if kind in ("dol", "wad") else "hbl", None
        names = sections(data)
        return "wps" if b".wups." in names else "wms" if b".wums." in names else "rpx", None
    if data[:8] in (b"\0\0\0\x20Is\0\0", b"\0\0\0\x20ib\0\0"):
        return "wad", None
    if len(data) > 0x1E4 and data.startswith(b"\0\1\0\4") and data[0x140:0x144] == b"Root" and data[0x18C:0x18E] in (b"\0\5", bytes(2)):      # a title of the console, or one without a number
        return "wup", None
    return ("dol", None) if is_dol(data) else (None, None)


def read(data: bytes, kind: str, deeper: bool = True) -> tuple[str | None, bytes | None]:
    """The kind of the file and its icon. In an archive, those of a program of the `kind` the sheet says, the one closest to
    its root; failing that, of the first of another kind; failing any, those of an archive inside it."""
    data = data.removeprefix(SPLIT)
    if not data.startswith((ZIP, SEVEN)):
        return one(data, kind)
    files = handheld.held(data, lambda name: name.lower().endswith((*ENDS, "icon.png")))
    if deeper and not files:
        inside = handheld.held(data, lambda name: name.lower().endswith((".zip", ".7z")))
        return next((found for found in (read(inside[name], kind, deeper=False) for name in sorted(inside)) if found[0]), (None, None))
    beside = {dirname(name): held for name, held in files.items() if name.lower().endswith("icon.png") and held.startswith(PNG)}
    known = []
    for name, program in sorted(files.items(), key=lambda file: (file[0].count("/"), file[0].lower())):
        found, icon = one(program, kind)
        if found:
            known.append((found, icon or beside.get(dirname(name))))
    same = [found for found in known if found[0] == kind]
    return next((found for found in same if found[1]), None) or next(iter(same or known), (None, None))
