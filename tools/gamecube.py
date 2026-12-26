"""What a release file for the GameCube is, and the icon beside it. Nothing is run, nor written.

A program (cube: a dol, or an elf, which the same loaders open) is started by Swiss or by what the console starts first. A file
for a memory card (gci) holds a program in a saved game's place. A disc image (iso) is burned, or opened by a loader.
Each comes alone or in an archive, where a program may have an icon.png beside it, as on a Wii.
"""
import struct
from posixpath import dirname

import handheld
import wii

CONSOLES = ("gamecube",)
ENDS = (".dol", ".elf", ".gci", ".iso", ".gcm")
DISC, DISC_AT = b"\xc2\x33\x9f\x3d", 0x1C                # what every disc of the console says, and where
GCI_HEADER, BLOCK = 0x40, 0x2000                         # a memory card's file: what it says of itself, then whole blocks
PNG = b"\x89PNG"


def is_gci(data: bytes) -> bool:
    """A file of a memory card has no mark: its length must be the blocks it says it fills, and its maker's code be letters."""
    if len(data) < GCI_HEADER + BLOCK:
        return False
    blocks, = struct.unpack_from(">H", data, 0x38)
    return len(data) == GCI_HEADER + blocks * BLOCK and data[:6].isalnum() and data[6:7] == b"\xff"


def one(data: bytes) -> str | None:
    """The kind of one file (None: not recognised)."""
    if data[DISC_AT:DISC_AT + 4] == DISC:
        return "iso"
    if wii.one(data, "dol")[0] == "dol":
        return "cube"
    return "gci" if is_gci(data) else None


def read(data: bytes, kind: str, deeper: bool = True) -> tuple[str | None, bytes | None]:
    """The kind of the file and its icon. In an archive, those of a file of the `kind` the sheet says, the one closest to
    its root; failing that, of the first of another kind; failing any, those of an archive inside it."""
    if not data.startswith((handheld.ZIP, handheld.SEVEN)):
        return one(data), None
    files = handheld.held(data, lambda name: name.lower().endswith((*ENDS, "icon.png")))
    beside = {dirname(name): held for name, held in files.items() if name.lower().endswith("icon.png") and held.startswith(PNG)}
    known = [(found, beside.get(dirname(name))) for name, held in sorted(files.items(), key=lambda file: (file[0].count("/"), file[0].lower()))
             if not name.lower().endswith("icon.png") and (found := one(held))]
    if deeper and not known:
        inside = handheld.held(data, lambda name: name.lower().endswith((".zip", ".7z")))
        return next((found for found in (read(inside[name], kind, deeper=False) for name in sorted(inside)) if found[0]), (None, None))
    same = [found for found in known if found[0] == kind]
    return next((found for found in same if found[1]), None) or next(iter(same or known), (None, None))
