"""What a release file for the PlayStation 3 is, and the icon it carries. Nothing is run, nor written.

A package (pkg) is installed; its content is hidden by a key, but for those made without the maker's, whose own header is
enough to read it. A program (self) is opened by a file manager or sent over the network, a plugin (sprx) is loaded by a
custom firmware, and an app's folder (app) has PARAM.SFO beside USRDIR/EBOOT.BIN. Each comes alone or in an archive. A payload
(bin) is raw code, which nothing marks.
"""
import struct
from hashlib import sha1
from posixpath import dirname

import handheld

CONSOLES = ("ps3",)
ENDS = (".pkg", ".self", ".sprx", "eboot.bin", "param.sfo", "icon0.png")
PACKAGE, HEADER, OPEN, HERE = b"\x7fPKG", 0x80, 0, 1     # a package's mark and header; one made without the maker's key; for a PS3
PROGRAM, SIGNED, PLUGIN = b"SCE\0\0\0\0\x02", 0x70, 0xFFA4     # a PS3's program, the highest byte first; its header; a plugin's type
PNG, ICON = b"\x89PNG", b"ICON0.PNG"
ENTRIES, LARGEST = 4096, 1024 * 1024                     # of a package's table; bytes of an icon


def shown(data: bytes, content: int, start: int, size: int) -> bytes:
    """A part of what an open package holds, hidden sixteen bytes at a time by the SHA-1 of its header's digest and a count."""
    first, last = data[0x60:0x68], data[0x68:0x70]
    begin, end = start // 16, (start + size + 15) // 16
    held = data[content + begin * 16:content + end * 16]
    mask = b"".join(sha1(first * 2 + last * 2 + bytes(24) + struct.pack(">Q", count)).digest()[:16] for count in range(begin, begin + (len(held) + 15) // 16))
    clear = (int.from_bytes(held) ^ int.from_bytes(mask[:len(held)])).to_bytes(len(held))
    return clear[start % 16:start % 16 + size]


def package_icon(data: bytes) -> bytes | None:
    """ICON0.PNG of a package made without the maker's key."""
    revision, = struct.unpack_from(">H", data, 4)
    count, _, content = struct.unpack_from(">IQQ", data, 0x14)
    if revision != OPEN or content >= len(data):
        return None
    table = shown(data, content, 0, 32 * min(count, ENTRIES))
    for at in range(0, len(table) - 31, 32):
        name, length, start, size = struct.unpack_from(">IIQQ", table, at)
        if length == len(ICON) and 0 < size <= LARGEST and max(name, start) < len(data) and shown(data, content, name, length) == ICON:
            found = shown(data, content, start, size)
            return found if len(found) == size and found.startswith(PNG) else None
    return None


def one(data: bytes) -> tuple[str | None, bytes | None]:
    """The kind of one file (None: not recognised), and its icon."""
    if data.startswith(PACKAGE) and len(data) >= HEADER:
        return ("pkg", package_icon(data)) if struct.unpack_from(">H", data, 6)[0] == HERE else (None, None)
    if data.startswith(PROGRAM) and len(data) >= SIGNED:
        elf, = struct.unpack_from(">Q", data, 0x30)
        said = data[elf:elf + 18] if elf < len(data) else b""
        if said.startswith(b"\x7fELF\x02\x02") and len(said) == 18:
            return ("sprx" if struct.unpack_from(">H", said, 16)[0] == PLUGIN else "self"), None
    return None, None


def read(data: bytes, kind: str) -> tuple[str | None, bytes | None]:
    """The kind of the file and its icon. In an archive, those of what the sheet says, the closest to its root; failing that,
    of the first of another kind."""
    if not data.startswith((handheld.ZIP, handheld.SEVEN)):
        return one(data)
    files = {name.lower(): held for name, held in handheld.held(data, lambda name: name.lower().endswith(ENDS)).items()}
    known = []
    for name, program in sorted(files.items(), key=lambda file: (file[0].count("/"), file[0])):
        found, icon = one(program)
        folder = dirname(dirname(name))
        beside = f"{folder}/" if folder else ""
        if found == "self" and name.endswith("usrdir/eboot.bin") and f"{beside}param.sfo" in files:
            picture = files.get(f"{beside}icon0.png", b"")
            found, icon = "app", picture if picture.startswith(PNG) else None
        if found:
            known.append((found, icon))
    same = [found for found in known if found[0] == kind]
    return next((found for found in same if found[1]), None) or next(iter(same or known), (None, None))
