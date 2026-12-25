"""What a release file for the PlayStation Portable is, and the icon it carries. Nothing is run, nor written.

An app (pbp) is one file, EBOOT.PBP, which holds its description, its pictures and its program one after the other; it goes in
a folder of PSP/GAME. A plugin (prx) is a program without any of that, for the console's kernel or for a game. Each comes alone
or in an archive, often with others: the one the sheet names is looked for first.
"""
import struct

import handheld

CONSOLES = ("psp",)
ENDS = (".pbp", ".prx")
PBP, PBP_HEADER, PNG = b"\0PBP", 40, b"\x89PNG"
SMALL, LARGEST = b"~PSP", 1024 * 1024                    # a program made small or signed; bytes of an icon
ELF, MIPS, PLUGIN = b"\x7fELF\x01\x01", 8, 0xFFA0        # an elf of 32 bits, the lowest byte first; its machine; its type


def icon(data: bytes) -> bytes | None:
    """The picture an app shows in the console's menu: the second of its eight parts."""
    start, end = struct.unpack_from("<II", data, 12)
    found = data[start:min(end, start + LARGEST)]
    return found if PBP_HEADER <= start < end and found.startswith(PNG) else None


def one(data: bytes) -> tuple[str | None, bytes | None]:
    """The kind of one file (None: not recognised), and its icon."""
    if data.startswith(PBP) and len(data) >= PBP_HEADER:
        return "pbp", icon(data)
    if data.startswith(ELF) and len(data) >= 52:
        return ("prx" if struct.unpack_from("<HH", data, 16) == (PLUGIN, MIPS) else None), None
    return ("prx" if data.startswith(SMALL) and len(data) > len(SMALL) else None), None


def read(data: bytes, kind: str) -> tuple[str | None, bytes | None]:
    """The kind of the file and its icon. In an archive, those of a program of the `kind` the sheet says, the one closest to
    its root; failing that, of the first of another kind."""
    if not data.startswith((handheld.ZIP, handheld.SEVEN)):
        return one(data)
    files = handheld.held(data, lambda name: name.lower().endswith(ENDS))
    known = [found for _, program in sorted(files.items(), key=lambda file: (file[0].count("/"), file[0].lower())) if (found := one(program))[0]]
    same = [found for found in known if found[0] == kind]
    return next((found for found in same if found[1]), None) or next(iter(same or known), (None, None))
