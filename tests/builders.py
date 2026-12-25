"""Programs made up for the tests: headers only, nothing that runs."""
import gzip
import io
import struct
import sys
import tarfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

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
