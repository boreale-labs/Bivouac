"""What a release file for an Xbox is, and the icon it carries. Nothing is run, nor written.

For the first Xbox: a program (xbe), most often default.xbe in a folder of its own, or a disc's image (iso) with one at its
root. For the Xbox 360: a program or a plugin (xex, plugin), a container the console installs (stfs), or a program for XeLL
(xenon). For the Xbox One and the Series: an app or a bundle of them (msix, whatever its name ends with), or a program (exe).
Each comes alone or in an archive. What is written to a chip (flash) has no mark.
"""
import io
import re
import struct
import zipfile
import zlib
from posixpath import basename, dirname

import handheld

CONSOLES = ("xbox", "xbox360", "xboxone")
APPS = (".appx", ".appxbundle", ".msix", ".msixbundle")
OPENED = {"xbox": (".xbe", ".iso", ".xiso", "icon.png", "titleimage.xbx"), "xbox360": (".xex", ".elf", ".elf32", ".elf64"), "xboxone": (*APPS, ".exe")}
PNG = b"\x89PNG"
XBE, XBE_HEADER, SECTION, TITLE = b"XBEH", 0x178, 56, b"$$XTIMAGE"         # a program, its header, one of its parts, the part with its icon
XPR, XPR_HEADER, DXT1, SIDES = b"XPR0", 32, 0x0C, (64, 128, 256)           # a picture as this console draws it
SECTOR, DISC = 2048, b"MICROSOFT*XBOX*MEDIA"                                # a disc's description is in its sector 32
XEX, LIBRARY = b"XEX2", 8                                                   # a program for the 360, and the flag of one that others load
CONTAINERS, STFS_HEADER, THUMBNAIL = (b"CON ", b"LIVE", b"PIRS"), 0x971A, 0x4000
POWERPC, X64 = (20, 21), 0x8664                                             # the machines of a 360 and of the later ones
LARGEST, NESTED = 1024 * 1024, 400 * 1024 * 1024                            # bytes of an icon or a description; of an app in a bundle
BROKEN = (zipfile.BadZipFile, zlib.error, NotImplementedError, RuntimeError, OSError, EOFError, ValueError)
FAMILY = re.compile(r"""TargetDeviceFamily\s[^>]*?Name\s*=\s*["']Windows\.(Universal|Xbox)["']""")
MACHINE = re.compile(r"""<Identity\s[^>]*?ProcessorArchitecture\s*=\s*["'](\w+)["']""")
LOGOS = (re.compile(r"""Square150x150Logo\s*=\s*["']([^"']+)["']"""), re.compile(r"<Logo>([^<]+)</Logo>"))


def colour(value: int) -> tuple[int, int, int]:
    red, green, blue = value >> 11, value >> 5 & 63, value & 31
    return red << 3 | red >> 2, green << 2 | green >> 4, blue << 3 | blue >> 2


def picture(data: bytes) -> bytes | None:
    """A title's picture: a square in blocks of 4 points a side, each with two colours and those between them (DXT1)."""
    if not data.startswith(XPR) or len(data) < XPR_HEADER:
        return None
    start, said = struct.unpack_from("<I", data, 8)[0], struct.unpack_from("<I", data, 24)[0]
    side, high = 1 << (said >> 20 & 15), 1 << (said >> 24 & 15)
    held = data[start:start + side * side // 2]
    if said >> 8 & 0xFF != DXT1 or side != high or side not in SIDES or len(held) != side * side // 2 or len(set(held)) == 1:
        return None
    rows = [bytearray(side * 4) for _ in range(side)]
    for block in range(len(held) // 8):
        first, last, points = struct.unpack_from("<HHI", held, block * 8)
        one, two = colour(first), colour(last)
        if first > last:
            colours = (one, two, *(tuple((a * x + b * y) // 3 for a, b in zip(one, two, strict=True)) for x, y in ((2, 1), (1, 2))))
        else:
            colours = (one, two, tuple((a + b) // 2 for a, b in zip(one, two, strict=True)), None)
        for at in range(16):
            found = colours[points >> 2 * at & 3]
            x = block % (side // 4) * 4 + at % 4
            rows[block // (side // 4) * 4 + at // 4][x * 4:x * 4 + 4] = bytes((*found, 255)) if found else bytes(4)
    return handheld.packed(side, [bytes(row) for row in rows])


def xbe_icon(data: bytes) -> bytes | None:
    """The picture a program shows in the console's menu, found by the name of its part."""
    base, = struct.unpack_from("<I", data, 0x104)
    count, table = struct.unpack_from("<II", data, 0x11C)
    for at in range(table - base, table - base + min(count, 64) * SECTION, SECTION):
        if not 0 < at <= len(data) - SECTION:
            return None
        start, size, name = struct.unpack_from("<III", data, at + 12)
        if data[max(name - base, 0):][:len(TITLE)] == TITLE:
            return picture(data[start:start + size])
    return None


def on_disc(data: bytes) -> bytes | None:
    """default.xbe at the root of a disc's image."""
    said = data[32 * SECTOR:33 * SECTOR]
    if not said.startswith(DISC) or len(said) < 28:
        return None
    root, size = struct.unpack_from("<II", said, 20)
    folder, at = data[root * SECTOR:root * SECTOR + min(size, LARGEST)], 0
    while at + 14 <= len(folder):
        start, length = struct.unpack_from("<II", folder, at + 4)
        named = folder[at + 13]
        if folder[at + 14:at + 14 + named].lower() == b"default.xbe":
            return data[start * SECTOR:start * SECTOR + length]
        at = (at + 14 + named + 3) // 4 * 4 if named != 0xFF else (at // SECTOR + 1) * SECTOR       # a sector is filled up when a name does not fit
    return None


def container_icon(data: bytes) -> bytes | None:
    """The picture of a container's title, or else its own."""
    own, title = struct.unpack_from(">II", data, 0x1712)
    found = [data[at:at + size] for at, size in ((0x571A, title), (0x171A, own)) if 0 < size <= THUMBNAIL]
    return next((one for one in found if one.startswith(PNG)), None)


def app(data: bytes, deeper: bool = True) -> tuple[str | None, bytes | None]:
    """An app these consoles take: made for every Windows device or for them, and for their processor. In a bundle, one that is."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as held:
            sizes = {one.filename: one.file_size for one in held.infolist()}
            if "AppxManifest.xml" not in sizes:
                inside = [name for name in sizes if name.lower().endswith((".appx", ".msix")) and sizes[name] <= NESTED]
                known = [app(held.read(name), deeper=False) for name in inside] if deeper and "AppxMetadata/AppxBundleManifest.xml" in sizes else []
                return max((one for one in known if one[0]), key=lambda one: bool(one[1]), default=(None, None))
            said = held.read("AppxManifest.xml").decode("utf-8-sig", "replace") if sizes["AppxManifest.xml"] <= LARGEST else ""
            machine = MACHINE.search(said)
            if not FAMILY.search(said) or (machine and machine[1].lower() not in ("x64", "neutral")):
                return None, None
            for logo in LOGOS:
                if found := logo.search(said):
                    name = found[1].replace("\\", "/").rpartition(".")[0].lower()
                    drawn = [one for one in sizes if one.lower().startswith(name) and one.lower().endswith(".png") and re.fullmatch(r"(\.[\w-]+)*\.png", one[len(name):].lower()) and sizes[one] <= LARGEST]
                    if drawn:
                        icon = held.read(max(drawn, key=sizes.get))
                        return "msix", icon if icon.startswith(PNG) else None
            return "msix", None
    except BROKEN:
        return None, None


def one(data: bytes, console: str) -> tuple[str | None, bytes | None]:
    """The kind of one file for a console (None: not recognised), and its icon."""
    if console == "xbox":
        if data.startswith(XBE) and len(data) >= XBE_HEADER:
            return "xbe", xbe_icon(data)
        program = on_disc(data)
        return ("iso", xbe_icon(program) if len(program) >= XBE_HEADER else None) if program and program.startswith(XBE) else (None, None)
    if console == "xbox360":
        if data.startswith(XEX) and len(data) >= 24:
            return "plugin" if struct.unpack_from(">I", data, 4)[0] & LIBRARY else "xex", None
        if data.startswith(CONTAINERS) and len(data) >= STFS_HEADER:
            return "stfs", container_icon(data)
        return ("xenon" if data.startswith(b"\x7fELF") and data[5:6] == b"\2" and len(data) >= 52 and struct.unpack_from(">H", data, 18)[0] in POWERPC else None), None
    if data.startswith(b"MZ") and len(data) >= 0x40:
        at, = struct.unpack_from("<I", data, 0x3C)
        return ("exe" if data[at:at + 6] == b"PE\0\0" + struct.pack("<H", X64) else None), None
    return app(data) if data.startswith(handheld.ZIP) else (None, None)


def read(data: bytes, console: str, kind: str, deeper: bool = True) -> tuple[str | None, bytes | None]:
    """The kind of the file and its icon. In an archive, those of a program of the `kind` the sheet says, the one closest to
    its root; failing that, of the first of another kind; failing any, those of an archive inside it."""
    alone = one(data, console)
    if alone[0] or not data.startswith((handheld.ZIP, handheld.SEVEN)):
        return alone
    # A container of the 360 has no ending: its name is a number, or anything.
    files = handheld.held(data, lambda name: name.lower().endswith(OPENED[console]) or (console == "xbox360" and "." not in basename(name)))
    known, beside = [], {}
    for name, held in files.items():
        icon = held if held.startswith(PNG) else picture(held)
        if icon:
            beside.setdefault(dirname(name), icon)
    for name, program in sorted(files.items(), key=lambda file: (file[0].count("/"), not file[0].lower().endswith("default.xbe"), file[0].lower())):
        found, icon = one(program, console)
        if found:
            known.append((found, icon or beside.get(dirname(name))))
    if deeper and not known:
        inside = handheld.held(data, lambda name: name.lower().endswith((".zip", ".7z")))
        return next((found for found in (read(inside[name], console, kind, deeper=False) for name in sorted(inside)) if found[0]), (None, None))
    same = [found for found in known if found[0] == kind]
    return next((found for found in same if found[1]), None) or next(iter(same or known), (None, None))
