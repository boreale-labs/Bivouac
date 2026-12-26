"""What a homebrew's file says about itself, read from its bytes: nothing is run.

A program linked with libnx carries, after its MOD0 header, blocks of a magic
and two words: LNY0 and LNY1, then LNY2 since libnx 4.10 (switchbrew/libnx
2779011, "add marker for programs compiled after 21.x tls abi change").
libounce, the Switch 2's, adds OUN0, whose first word is the platform: 2 is
Switch 2 (ouncebrew/libounce, nx/source/runtime/nro_ounce.c).

Atmosphère 1.10.0's notes say why it matters: system 21.0.0 writes to space
homebrew used, so a program that was not recompiled with libnx 4.10 may crash.
"""
import io
import struct
import subprocess
import tempfile
import zipfile
from pathlib import Path

CURRENT, OLD, UNKNOWN = "current", "old", "unknown"
PROGRAMS = (".nro", ".ovl", ".nsp")
MAX_PROGRAM = 256 * 1024 * 1024   # a program larger than this is not read
MAX_PROGRAMS = 40                 # nor more than this many of one archive

MOD0_HEADER, BLOCK, MAX_BLOCKS = 0x1C, 0xC, 12


class Unreadable(Exception):
    """The file is not one this module knows how to read."""


def word(data: bytes, at: int) -> int:
    if at < 0 or at + 4 > len(data):
        raise Unreadable("cut short")
    return struct.unpack_from("<I", data, at)[0]


def blocks(image: bytes) -> dict[bytes, tuple[int, int]]:
    """The blocks after the MOD0 header of a program's image, by magic."""
    mod0 = word(image, 4)
    if image[mod0:mod0 + 4] != b"MOD0":
        raise Unreadable("no MOD0 header")
    found = {}
    for at in range(mod0 + MOD0_HEADER, mod0 + MOD0_HEADER + BLOCK * MAX_BLOCKS, BLOCK):
        magic = image[at:at + 4]
        # The program's code follows the last block: only known ones are stepped over.
        if magic[:3] not in (b"LNY", b"OUN", b"OTL") or at + BLOCK > len(image):
            break
        found[magic] = (word(image, at + 4), word(image, at + 8))
    return found


def lz4(data: bytes, size: int) -> bytes:
    """An LZ4 block of `size` bytes once open (an NSO's segments are such blocks)."""
    out, at = bytearray(), 0
    try:
        while at < len(data):
            token = data[at]
            at += 1
            length = token >> 4
            if length == 15:
                while True:
                    more = data[at]
                    at += 1
                    length += more
                    if more != 255:
                        break
            out += data[at:at + length]
            at += length
            if at >= len(data):
                break
            offset = data[at] | data[at + 1] << 8
            at += 2
            length = (token & 15) + 4
            if length == 19:
                while True:
                    more = data[at]
                    at += 1
                    length += more
                    if more != 255:
                        break
            if not 0 < offset <= len(out) or len(out) + length > size:
                raise Unreadable("bad LZ4 block")
            start = len(out) - offset
            if offset >= length:
                out += out[start:start + length]
            else:
                piece = bytes(out[start:])
                out += (piece * (length // offset + 1))[:length]
    except IndexError:
        raise Unreadable("bad LZ4 block") from None
    if len(out) != size:
        raise Unreadable("bad LZ4 block")
    return bytes(out)


def nso_text(data: bytes) -> bytes:
    """The code segment of an NSO, where libnx puts its MOD0 header."""
    if data[:4] != b"NSO0":
        raise Unreadable("not an NSO")
    flags, at, size, packed = word(data, 0xC), word(data, 0x10), word(data, 0x18), word(data, 0x60)
    if size > MAX_PROGRAM:
        raise Unreadable("too large")
    return lz4(data[at:at + packed], size) if flags & 1 else data[at:at + size]


def pfs0(data: bytes, name: str) -> bytes:
    """One file of a PFS0 archive (exefs.nsp, a system module's program)."""
    if data[:4] != b"PFS0":
        raise Unreadable("not a PFS0")
    count, strings = word(data, 4), word(data, 8)
    if count > 64:
        raise Unreadable("not a system module")
    names = 0x10 + 0x18 * count
    body = names + strings
    for i in range(count):
        entry = 0x10 + 0x18 * i
        if entry + 0x18 > len(data):
            break
        offset, size, at = struct.unpack_from("<QQI", data, entry)
        end = data.find(b"\0", names + at)
        if data[names + at:end] == name.encode():
            return data[body + offset:body + offset + size]
    raise Unreadable(f"no {name} in it")


def read(data: bytes) -> dict:
    """{format, mark, switch2} of one program. `mark` is CURRENT (LNY2 is
    there), OLD (a libnx program without it) or UNKNOWN (not built with libnx's
    start code, or not readable): only the first two say something."""
    kind = {b"NRO0": "nro", b"PFS0": "nsp"}.get(data[0x10:0x14] if data[0x10:0x14] == b"NRO0" else data[:4])
    if not kind:
        return {"format": None, "mark": UNKNOWN, "switch2": None}
    try:
        found = blocks(data if kind == "nro" else nso_text(pfs0(data, "main")))
    except Unreadable:
        return {"format": kind, "mark": UNKNOWN, "switch2": None}
    if found.get(b"LNY2", (0, 0))[0] >= 1:
        mark = CURRENT
    else:
        mark = OLD if b"LNY0" in found else UNKNOWN
    switch2 = found[b"OUN0"][0] == 2 if b"OUN0" in found else False if b"LNY0" in found else None
    return {"format": kind, "mark": mark, "switch2": switch2}


def is_program(path: str) -> bool:
    return path.lower().endswith(PROGRAMS)


def inside(name: str, data: bytes) -> dict[str, bytes]:
    """The programs of a release file: itself, or those of the archive it is."""
    if is_program(name):
        return {name: data}
    if name.lower().endswith(".7z"):
        return seven(data)
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise Unreadable("not an archive this reads") from None
    entries = [e for e in archive.infolist() if is_program(e.filename) and not e.is_dir()]
    found = {}
    for entry in entries[:MAX_PROGRAMS]:
        if entry.file_size > MAX_PROGRAM:
            continue
        try:
            with archive.open(entry) as f:
                found[entry.filename] = f.read(MAX_PROGRAM)
        except (zipfile.BadZipFile, NotImplementedError, RuntimeError, OSError):
            raise Unreadable(f"{entry.filename} cannot be opened") from None
    return found


def seven(data: bytes, wanted=is_program) -> dict[str, bytes]:
    """The programs of a .7z (or the files whose name `wanted` accepts), through the `7z` command. Each is written to its
    standard output, never to a path the archive chose."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "file.7z"
        path.write_bytes(data)
        try:
            listing = subprocess.run(["7z", "l", "-slt", "-ba", "--", str(path)], capture_output=True, timeout=60, check=True)
            found = {}
            for part in listing.stdout.decode("utf-8", "replace").split("\n\n"):
                facts = dict(line.split(" = ", 1) for line in part.splitlines() if " = " in line)
                name = facts.get("Path", "")
                if not name or not wanted(name) or int(facts.get("Size") or 0) > MAX_PROGRAM or len(found) >= MAX_PROGRAMS:
                    continue
                found[name.replace("\\", "/")] = subprocess.run(
                    ["7z", "e", "-so", "-spd", "--", str(path), name], capture_output=True, timeout=120, check=True).stdout
            return found
        except (OSError, ValueError, subprocess.SubprocessError):
            raise Unreadable("the .7z cannot be opened") from None
