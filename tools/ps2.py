"""What a release file for the PlayStation 2 is. Nothing is run, nor written.

A program (ee, an elf for the console's Emotion Engine) is opened from a memory card, a USB stick or the hard drive by a launcher such as wLaunchELF, or started
by what the console starts first. A disc image (iso) names its program in SYSTEM.CNF. Each comes alone or in an archive.
A PlayStation 2 program carries no icon.
"""
import struct

import handheld

CONSOLES = ("ps2",)
ENDS = (".elf", ".iso")
ELF, MIPS, PROGRAM = b"\x7fELF\x01\x01", 8, 2            # an elf of 32 bits, the lowest byte first; its machine; its type
SECTOR, VOLUME, ROOT = 2048, b"\x01CD001", 156           # of a disc; what its description begins with; where that names its root
NAMES = 16 * SECTOR                                      # the most a root's list of names is read
SETTINGS = b"SYSTEM.CNF;1"                               # the file a PlayStation 2 disc names its program in


def is_disc(data: bytes) -> bool:
    """A disc image whose root has the file the console looks for. A disc for another machine does not."""
    at = 16 * SECTOR
    if data[at:at + len(VOLUME)] != VOLUME or len(data) < at + ROOT + 34:
        return False
    start, size = struct.unpack_from("<I4xI", data, at + ROOT + 2)
    return SETTINGS in data[start * SECTOR:start * SECTOR + min(size, NAMES)]


def one(data: bytes) -> str | None:
    """The kind of one file (None: not recognised)."""
    if data.startswith(ELF) and len(data) >= 52:
        return "ee" if struct.unpack_from("<HH", data, 16) == (PROGRAM, MIPS) else None
    return "iso" if is_disc(data) else None


def read(data: bytes, kind: str, deeper: bool = True) -> tuple[str | None, bytes | None]:
    """The kind of the file; no icon. In an archive, that of a file of the `kind` the sheet says, failing that of the one
    closest to its root; failing any, that of an archive inside it."""
    if not data.startswith((handheld.ZIP, handheld.SEVEN)):
        return one(data), None
    files = handheld.held(data, lambda name: name.lower().endswith(ENDS))
    known = [found for _, held in sorted(files.items(), key=lambda file: (file[0].count("/"), file[0].lower())) if (found := one(held))]
    if deeper and not known:
        inside = handheld.held(data, lambda name: name.lower().endswith((".zip", ".7z")))
        return next((found for found in (read(inside[name], kind, deeper=False) for name in sorted(inside)) if found[0]), (None, None))
    return (kind if kind in known else next(iter(known), None)), None
