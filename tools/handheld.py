"""What a release file for the Nintendo 3DS or the Nintendo DS is, and the icon it carries. Nothing is run, nor written.

For the 3DS: a title to install (cia), a program for the Homebrew Launcher (3dsx), a plugin of Luma3DS (3gx), or what starts
before the system (firm). A cia and a 3dsx carry an SMDH, whose icon is not encrypted. For the DS: a ROM (nds), the DSi's
own included, whose header has a checksum. Each comes alone or in an archive, often with others: the one the sheet names is
looked for first.
"""
import io
import struct
import zipfile
import zlib

import programs

CONSOLES = ("n3ds", "nds")
ENDS = {"cia": (".cia",), "3dsx": (".3dsx",), "3gx": (".3gx",), "firm": (".firm",), "nds": (".nds", ".dsi", ".srl")}
ZIP, SEVEN = b"PK\x03\x04", b"7z\xbc\xaf\x27\x1c"
SMDH, SMDH_SIZE, SMDH_ICON = b"SMDH", 0x36C0, 0x24C0
CIA_HEADER, CIA_META, CIA_META_ICON = 0x2020, 0x3AC0, 0x400
NDS_HEADER, NDS_BANNER = 0x160, 0x240                    # bytes: a header up to its checksum; a banner up to its palette's end
MOST, LARGEST = 40, 400 * 1024 * 1024                    # files looked at in one archive; bytes of one


def png(side: int, pixels: list[tuple[int, int, int, int]], scale: int) -> bytes:
    """A square picture, each point drawn `scale` times: these icons are small, and stay sharp."""
    return packed(side * scale, [b"".join(bytes(pixels[y * side + x]) * scale for x in range(side)) for y in range(side) for _ in range(scale)])


def packed(side: int, rows: list[bytes]) -> bytes:
    """A square picture as a PNG, from its rows of red, green, blue and how solid each point is."""
    part = lambda name, data: struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))   # noqa: E731
    return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", side, side, 8, 6, 0, 0, 0)) + part(b"IDAT", zlib.compress(b"".join(b"\0" + row for row in rows))) + part(b"IEND", b"")


def smdh_icon(data: bytes) -> bytes | None:
    """The large icon of an SMDH: 48 points a side, RGB565, in tiles of 8 whose points follow a Z."""
    if not data.startswith(SMDH) or len(data) < SMDH_SIZE:
        return None
    points, pixels = struct.unpack_from("<2304H", data, SMDH_ICON), [(0, 0, 0, 255)] * 2304
    if len(set(points)) == 1:                            # Nothing was drawn.
        return None
    for at, point in enumerate(points):
        tile, inside = divmod(at, 64)
        x = tile % 6 * 8 + (inside & 1 | inside >> 1 & 2 | inside >> 2 & 4)
        y = tile // 6 * 8 + (inside >> 1 & 1 | inside >> 2 & 2 | inside >> 3 & 4)
        red, green, blue = point >> 11, point >> 5 & 63, point & 31
        pixels[y * 48 + x] = (red << 3 | red >> 2, green << 2 | green >> 4, blue << 3 | blue >> 2, 255)
    return png(48, pixels, 4)


def nds_icon(data: bytes) -> bytes | None:
    """The icon of a DS program's banner: 32 points a side, sixteen colours, the first one clear."""
    banner, = struct.unpack_from("<I", data, 0x68)
    held = data[banner:banner + NDS_BANNER] if banner else b""
    if len(held) < NDS_BANNER or not any(held[0x20:0x220]):
        return None
    colours = [(*((colour >> shift & 31) << 3 | (colour >> shift & 31) >> 2 for shift in (0, 5, 10)), 255) for colour in struct.unpack_from("<16H", held, 0x220)]
    pixels = [(0, 0, 0, 0)] * 1024
    for at in range(1024):
        tile, inside = divmod(at, 64)
        colour = held[0x20 + at // 2] >> (at % 2 * 4) & 15
        if colour:
            pixels[(tile // 4 * 8 + inside // 8) * 32 + tile % 4 * 8 + inside % 8] = colours[colour]
    return png(32, pixels, 6)


def crc16(data: bytes) -> int:
    value = 0xFFFF
    for byte in data:
        value ^= byte
        for _ in range(8):
            value = value >> 1 ^ (0xA001 if value & 1 else 0)
    return value


def cia_icon(data: bytes, sizes: tuple[int, ...]) -> bytes | None:
    """The icon kept after a title's content, or the one inside it when that part is missing and the content is not encrypted."""
    at = 0
    for size in (CIA_HEADER, *sizes[:3], sizes[4]):      # header, certificates, ticket, description, content: each fills 64 bytes
        at = (at + size + 63) // 64 * 64
    if sizes[3] >= CIA_META and (icon := smdh_icon(data[at + CIA_META_ICON:at + CIA_META_ICON + SMDH_SIZE])):
        return icon
    found = data.find(SMDH)
    return smdh_icon(data[found:found + SMDH_SIZE]) if found >= 0 else None


def one(data: bytes) -> tuple[str | None, bytes | None]:
    """The kind of one file (None: not recognised), and its icon."""
    if data.startswith(b"3DSX") and len(data) >= 0x20:
        header, = struct.unpack_from("<H", data, 4)
        at, size = struct.unpack_from("<II", data, 0x20) if header >= 0x2C and len(data) >= 0x2C else (0, 0)
        return "3dsx", smdh_icon(data[at:at + size]) if at else None
    if data.startswith(b"3GX$"):
        return "3gx", None
    if data.startswith(b"FIRM"):
        return "firm", None
    if len(data) > CIA_HEADER and struct.unpack_from("<IH", data) == (CIA_HEADER, 0):
        return "cia", cia_icon(data, struct.unpack_from("<IIIIQ", data, 8))
    if len(data) > NDS_HEADER and struct.unpack_from("<H", data, 0x15E)[0] == crc16(data[:0x15E]) and any(data[:0x15E]):
        return "nds", nds_icon(data)
    return None, None


def held(data: bytes, wanted) -> dict[str, bytes]:
    """The files of an archive whose name `wanted` accepts."""
    if data.startswith(SEVEN):
        try:
            return programs.seven(data, wanted)
        except programs.Unreadable:
            return {}
    found = {}
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for entry in [entry for entry in archive.infolist() if wanted(entry.filename) and not entry.is_dir() and entry.file_size <= LARGEST][:MOST]:
                found[entry.filename] = archive.read(entry)
    except (zipfile.BadZipFile, zlib.error, NotImplementedError, RuntimeError, OSError, EOFError, ValueError):
        pass
    return found


def read(data: bytes, kind: str) -> tuple[str | None, bytes | None]:
    """The kind of the file and its icon. In an archive, those of a program of the `kind` the sheet says, the one closest to
    its root; failing that, of the first of another kind."""
    if not data.startswith((ZIP, SEVEN)):
        return one(data)
    ends = tuple(end for several in ENDS.values() for end in several)
    inside = [one(program) for _, program in sorted(held(data, lambda name: name.lower().endswith(ends)).items(), key=lambda file: (file[0].count("/"), file[0].lower()))]
    known = [found for found in inside if found[0]]
    same = [found for found in known if found[0] == kind]
    return next((found for found in same if found[1]), None) or next(iter(same or known), (None, None))
