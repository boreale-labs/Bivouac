"""Programs made up for the tests: headers only, nothing that runs."""
import gzip
import hashlib
import io
import struct
import zlib
import sys
import tarfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

# What each word of the fixtures stands for: the rules that are not followed, which gives 5, 4, 3 and 1 out of five.
LACKS = {"summit": (), "ridge": ("notes",), "trail": ("answers",), "valley": ("tended", "answers", "license", "notes")}


def graded(word: str) -> dict:
    """A homebrew's `quality`, as quality.py writes it, with the grade the word stands for."""
    import quality
    rules = [{"id": rule, "level": quality.FORMER[rule], "area": area, "weight": weight, "status": "missing" if rule in LACKS[word] else "met"}
             for rule, (weight, area) in quality.RULES.items()]
    return {"level": word, "grade": quality.grade({"quality": {"rules": rules}}), "rules": rules}


LIBNX = (b"LNY0", b"LNY1")
CURRENT = LIBNX + (b"LNY2",)
SWITCH2 = CURRENT + (b"OUN0",)


def image(blocks=CURRENT, mod0=0x80) -> bytes:
    """A program's first bytes, its MOD0 header at `mod0`."""
    words = {b"LNY2": (1, 0), b"OUN0": (2, 1)}
    body = b"MOD0" + bytes(0x18) + b"".join(magic + struct.pack("<II", *words.get(magic, (8, 16))) for magic in blocks)
    return struct.pack("<II", 0x14000000, mod0) + bytes(mod0 - 8) + body + b"\xc0\x03\x5f\xd6" * 8


def nro(blocks=CURRENT) -> bytes:
    data = bytearray(image(blocks))
    data[0x10:0x14] = b"NRO0"
    return bytes(data)


def literal(data: bytes) -> bytes:
    """`data` as an LZ4 block of literals only."""
    rest = len(data) - 15
    return b"\xf0" + b"\xff" * (rest // 255) + bytes([rest % 255]) + data


def nsp(blocks=CURRENT, packed=True) -> bytes:
    text = image(blocks)
    stored = literal(text) if packed else text
    header = bytearray(0x100)
    header[:4] = b"NSO0"
    struct.pack_into("<IIII", header, 0xC, int(packed), 0x100, 0, len(text))
    struct.pack_into("<I", header, 0x60, len(stored))
    main = bytes(header) + stored
    names = b"main\0main.npdm\0"
    entries = struct.pack("<QQII", 0, len(main), 0, 0) + struct.pack("<QQII", len(main), 4, 5, 0)
    return b"PFS0" + struct.pack("<III", 2, len(names), 0) + entries + names + main + b"META"


def archive(files: dict[str, bytes]) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return out.getvalue()


PNG = b"\x89PNG\r\n\x1a\n"


def package(icon: bytes | None = PNG) -> bytes:
    """A PS4 package: its header, and a table that names its icon."""
    entries = [(0x1000, b"params")] + ([(0x1200, icon)] if icon else [])
    table, body = b"", b""
    for name, data in entries:
        table += struct.pack(">I12xII8x", name, 0x40 + 32 * len(entries) + len(body), len(data))
        body += data
    return b"\x7fCNT" + bytes(12) + struct.pack(">I4xI", len(entries), 0x40) + bytes(0x24) + table + body


def ipk(files: dict[str, bytes]) -> bytes:
    """A webOS app: an `ar` archive with its files in a tar."""
    def packed(inside: dict[str, bytes]) -> bytes:
        out = io.BytesIO()
        with tarfile.open(fileobj=out, mode="w") as tar:
            for name, data in inside.items():
                entry = tarfile.TarInfo(name)
                entry.size = len(data)
                tar.addfile(entry, io.BytesIO(data))
        return gzip.compress(out.getvalue(), mtime=0)
    out = b"!<arch>\n"
    for name, data in (("debian-binary", b"2.0\n"), ("control.tar.gz", packed({"control": b"Package: lamp\n"})), ("data.tar.gz", packed(files))):
        out += f"{name:<16}{0:<12}{0:<6}{0:<6}{100644:<8}{len(data):<10}".encode() + b"`\n" + data + b"\n" * (len(data) % 2)
    return out


def smdh(colour=0xF800, name="", author="", language=1) -> bytes:
    """What names a 3DS program: its large icon in one colour but for its first point, which is green."""
    data = bytearray(0x36C0)
    data[:4] = b"SMDH"
    for at, text in ((0, name), (0x180, author)):
        data[8 + 0x200 * language + at:8 + 0x200 * language + at + 2 * len(text)] = text.encode("utf-16-le")
    struct.pack_into("<2304H", data, 0x24C0, 0x07E0, *[colour] * 2303)
    return bytes(data)


def threedsx(icon: bytes | None = None) -> bytes:
    """A program for the 3DS's Homebrew Launcher."""
    if icon is None:
        return b"3DSX" + struct.pack("<HH", 0x20, 8) + bytes(24)
    return b"3DSX" + struct.pack("<HH", 0x2C, 8) + bytes(24) + struct.pack("<III", 0x2C, len(icon), 0) + icon


def cia(icon: bytes | None = None, inside: bytes = b"", title: str = "") -> bytes:
    """A 3DS title: `icon` in the part kept after its content, `inside` in the content itself, `title` its number."""
    even = lambda data: data + bytes(-len(data) % 64)   # noqa: E731
    meta = bytes(0x400) + icon if icon else b""
    content = bytes(100) + inside
    ticket = (b"\0\1\0\4" + bytes(0x1D8) + bytes.fromhex(title)).ljust(0x350, b"\0") if title else bytes(20)
    header = struct.pack("<IHHIIIIQ", 0x2020, 0, 0, 10, len(ticket), 30, len(meta), len(content)) + bytes(0x2000)
    return even(header) + even(bytes(10)) + even(ticket) + even(bytes(30)) + even(content) + meta


def nds(drawn=True) -> bytes:
    """A DS program: its header with its checksum, and a banner whose icon is red but for its first point, which is clear."""
    import handheld
    header = bytearray(0x200)
    header[:12] = b"LAMP".ljust(12, b"\0")
    struct.pack_into("<I", header, 0x68, 0x200 if drawn else 0)
    struct.pack_into("<H", header, 0x15E, handheld.crc16(bytes(header[:0x15E])))
    return bytes(header) + bytes(0x20) + b"\x10" + b"\x11" * 511 + struct.pack("<16H", 0x7FFF, 0x001F, *[0] * 14)


def elf(sort=2, section=b"", machine=20, small=False) -> bytes:
    """A program for a PowerPC; `section`: the name of one of its parts, which can be made small as the Wii U does."""
    names = b"\0" + section + b"\0"
    held = struct.pack(">I", len(names)) + zlib.compress(names) if small else names
    header = b"\x7fELF\x01\x02\x01" + bytes(9) + struct.pack(">HHIIIIIHHHHHH", sort, machine, 1, 0x02000000, 0, 52, 0, 52, 0, 0, 40, 1, 0)
    return header + struct.pack(">IIIIIIIIII", 1, 3, 0x08000000 if small else 0, 0, 92, len(held), 0, 0, 1, 0) + held


def noted(section: bytes, small=False, **fields) -> bytes:
    """A plugin (`.wups.meta`) or a module (`.wums.meta`) of Aroma that describes itself."""
    names, text = b"\0" + section + b"\0.names\0", b"\0".join(f"{key}={value}".encode() for key, value in fields.items()) + b"\0"
    held = [struct.pack(">I", len(part)) + zlib.compress(part) if small else part for part in (text, names)]
    header = b"\x7fELF\x01\x02\x01" + bytes(9) + struct.pack(">HHIIIIIHHHHHH", 0xFE01, 20, 1, 0x02000000, 0, 52, 0, 52, 0, 0, 40, 2, 1)
    table = b"".join(struct.pack(">IIIIIIIIII", name, 1, 0x08000000 if small else 0, 0, at, len(part), 0, 0, 1, 0)
                     for name, at, part in ((1, 132, held[0]), (2 + len(section), 132 + len(held[0]), held[1])))
    return header + table + b"".join(held)


def meta_xml(name="Lamp", author="Someone", version="1.2.0") -> bytes:
    """What the Homebrew Channel and the Homebrew Launcher read beside a program."""
    return f'<?xml version="1.0"?>\n<app version="1">\n<!-- <name>Not this one</name> -->\n<name>{name}</name><coder>{author}</coder>\n<version>{version}</version></app>'.encode()


def luma_plugin(name="Lamp", author="Someone", version=(1, 2, 0)) -> bytes:
    """A plugin of Luma3DS."""
    one, other = author.encode() + b"\0", name.encode() + b"\0"
    major, minor, revision = version
    return b"3GX$0002" + struct.pack("<6I", major << 24 | minor << 16 | revision << 8, 0, len(one), 0x40, len(other), 0x40 + len(one)) + bytes(0x20) + one + other


def dol(start=0x100, address=0x80004000, more=b"") -> bytes:
    """A program for the Wii, in one part."""
    words = [start, *[0] * 17, address, *[0] * 17, 64, *[0] * 17, 0, 0, address, *[0] * 7]
    return struct.pack(">64I", *words) + bytes(64) + more


def wuhb(icon: bytes | None = None, ini: bytes = b"") -> bytes:
    """A bundle for the Wii U, and its icon in the folder `meta`; without one, its description there."""
    held = gzip.compress(icon) if icon else ini
    name = b"iconTex.tga.gz" if icon else b"meta.ini"
    table = struct.pack(">IIQQII", 0, 0xFFFFFFFF, 0, len(held), 0xFFFFFFFF, len(name)) + name
    return b"WUHB" + struct.pack(">IQQQQQQQQQ", 0x50, 0, 0, 0, 0, 0, 0, 0x200 + len(held), len(table), 0x200) + bytes(0x200 - 0x50) + held + table


def tga(runs=False) -> bytes:
    """An icon of 128 points a side, its lowest line first: red, but for the last line drawn, which is green."""
    red, green, count = b"\0\0\xff\xff", b"\0\xff\0\xff", 128 * 127
    points = (b"\xff" + red) * 127 + b"\x7f" + green * 128 if runs else red * count + green * 128
    return struct.pack("<BBBHHBHHHHBB", 0, 0, 10 if runs else 2, 0, 0, 0, 0, 0, 128, 128, 32, 8) + points


def pbp(icon: bytes = b"", said: bytes = b"") -> bytes:
    """An app for the PSP: its eight parts one after the other, with only a description, a picture and a program."""
    first = 40 + len(said)
    starts = [40, first, *[first + len(icon)] * 5, first + len(icon) + 8]
    return b"\0PBP" + struct.pack("<9I", 0x10000, *starts) + said + icon + b"~PSP" + bytes(4)


def param_sfo(**fields) -> bytes:
    """The description an app of the PSP begins with."""
    keys = b"".join(key.encode() + b"\0" for key in fields)
    values = [value.encode() + b"\0" for value in fields.values()]
    start, table, key_at, at = 20 + 16 * len(fields) + len(keys), b"", 0, 0
    for key, value in zip(fields, values, strict=True):
        table += struct.pack("<HHIII", key_at, 0x0204, len(value), len(value), at)
        key_at, at = key_at + len(key) + 1, at + len(value)
    return b"\0PSF" + struct.pack("<IIII", 0x101, 20 + 16 * len(fields), start, len(fields)) + table + keys + b"".join(values)


def psp_elf(sort=0xFFA0, machine=8, name="") -> bytes:
    """A program for the PSP, or one of its plugins, whose first part names it."""
    header = b"\x7fELF\x01\x01\x01" + bytes(9) + struct.pack("<HH", sort, machine)
    if not name:
        return header + bytes(32)
    return header + struct.pack("<III", 1, 0, 52) + bytes(20) + struct.pack("<IIII", 1, 84, 0, 0x80000000 | 84) + bytes(16) + bytes(4) + name.encode().ljust(28, b"\0")


def signed(sort=2, magic=b"\x7fELF\x02\x02") -> bytes:
    """A program for the PS3, or one of its plugins: the header that comes before what is hidden."""
    return b"SCE\0" + struct.pack(">IHHIQQQQQ", 2, 0, 1, 0, 0, 0, 3, 0x70, 0x80) + bytes(0x80 - 0x38) + magic + bytes(10) + struct.pack(">H", sort) + bytes(64)


def ps3_package(files: dict[str, bytes], revision=0, console=1) -> bytes:
    """A package for the PS3 made without its maker's key, hidden as they are."""
    digest, names, held = bytes(range(16)), b"", b""
    table, start = b"", 32 * len(files)
    for name in files:
        names += name.encode().ljust(-len(name) % 16 + len(name), b"\0")
    at, content = start, start + len(names)
    for name, data in files.items():
        table += struct.pack(">IIQQII", at, len(name), content + len(held), len(data), 0x80000003, 0)
        at += -len(name) % 16 + len(name)
        held += data.ljust(-len(data) % 16 + len(data), b"\0")
    clear = table + names + held
    hidden = b""
    for block in range(0, len(clear), 16):
        mask = hashlib.sha1(digest[:8] * 2 + digest[8:] * 2 + bytes(24) + struct.pack(">Q", block // 16)).digest()
        hidden += bytes(one ^ other for one, other in zip(clear[block:block + 16], mask, strict=False))
    header = b"\x7fPKG" + struct.pack(">HHIIIIQQQ", revision, console, 0xC0, 0, 0x80, len(files), 0x80 + len(clear), 0x80, len(clear)) + bytes(0x30) + digest + bytes(16)
    return header + hidden


def xpr(side=64) -> bytes:
    """A title's picture for the first Xbox: red, but for its first block, which is green."""
    red, green = struct.pack("<HHI", 0xF800, 0, 0), struct.pack("<HHI", 0x07E0, 0, 0)
    said = 0x0C << 8 | (side.bit_length() - 1) << 20 | (side.bit_length() - 1) << 24
    held = green + red * (side * side // 16 - 1)
    return b"XPR0" + struct.pack("<7I", 2048 + len(held), 2048, 0x40001, 0, 0, said, 0) + bytes(2048 - 32) + held


def xbe(icon: bytes = b"") -> bytes:
    """A program for the first Xbox, with the part that holds its picture."""
    base, header = 0x10000, bytearray(0x200)
    header[:4] = b"XBEH"
    struct.pack_into("<I", header, 0x104, base)
    struct.pack_into("<II", header, 0x11C, 1, base + 0x178)
    struct.pack_into("<6I", header, 0x178, 0, 0, len(icon), 0x200, len(icon), base + 0x1C0)
    header[0x1C0:0x1CB] = b"$$XTIMAGE\0\0"
    return bytes(header) + icon


def disc(program: bytes, name=b"default.xbe") -> bytes:
    """A disc's image for the first Xbox, with a file before its program."""
    entry = lambda at, size, said: (struct.pack("<HHIIBB", 0, 0, at, size, 0x20, len(said)) + said).ljust(-(14 + len(said)) % 4 + 14 + len(said), b"\xff")   # noqa: E731
    folder = entry(40, 1, b"a.txt") + entry(34, len(program), name)
    return bytes(32 * 2048) + (b"MICROSOFT*XBOX*MEDIA" + struct.pack("<II", 33, 2048)).ljust(2048, b"\0") + folder.ljust(2048, b"\xff") + program


def xex(flags=1) -> bytes:
    """A program for the Xbox 360, or one that others load."""
    return b"XEX2" + struct.pack(">5I", flags, 0x1000, 0, 0x80, 0) + bytes(64)


def container(icon: bytes = b"") -> bytes:
    """What an Xbox 360 installs, with its title's picture."""
    data = bytearray(0x971A)
    data[:4] = b"LIVE"
    struct.pack_into(">II", data, 0x1712, 0, len(icon))
    data[0x571A:0x571A + len(icon)] = icon
    return bytes(data)


def xbox_app(family="Universal", machine="x64", icon: bytes = b"") -> bytes:
    """An app for Windows' devices, the later Xboxes among them."""
    said = (f'<Package><Identity Name="Lamp" ProcessorArchitecture="{machine}" /><Properties><Logo>Assets\\Store.png</Logo></Properties>'
            f'<Dependencies><TargetDeviceFamily Name="Windows.{family}" MinVersion="10.0.0.0" /></Dependencies></Package>')
    return archive({"AppxManifest.xml": said.encode(), "Assets/Store.scale-100.png": icon, "Assets/StoreLarge.png": b"x" * 999})


def windows_program(machine=0x8664) -> bytes:
    return b"MZ" + bytes(0x3A) + struct.pack("<I", 0x40) + b"PE\0\0" + struct.pack("<H", machine) + bytes(64)
