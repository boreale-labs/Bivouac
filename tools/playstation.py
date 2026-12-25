"""What a release file for the PS4 or the PS5 is, and the icon it carries. Nothing is run, nor written.

A package (pkg) names its entries in a table that is not encrypted; an app for the PS5 (app) is a zip whose
folder holds eboot.bin and sce_sys/; a plugin (prx) comes alone or in a zip; a payload is an ELF program (elf),
alone or in a zip too, or raw code (bin), which nothing marks.
"""
import io
import struct
import zipfile

CONSOLES = ("ps4", "ps5")
PACKAGE, PACKAGE_5, ELF, ZIP = b"\x7fCNT", b"\x7fFIH", b"\x7fELF", b"PK\x03\x04"
SIGNED = (b"\x4f\x15\x3d\x1d", b"\x54\x14\xf5\xee")     # a signed program of the PS4, of the PS5
ICON, PNG = 0x1200, b"\x89PNG"
ENTRIES, LARGEST = 4096, 8 * 1024 * 1024                 # of a package's table; bytes of an icon


def package_icon(data: bytes) -> bytes | None:
    """icon0.png of a PS4 package."""
    if len(data) < 0x20:
        return None
    count, = struct.unpack_from(">I", data, 0x10)
    table, = struct.unpack_from(">I", data, 0x18)
    for start in range(table, min(table + 32 * min(count, ENTRIES), len(data) - 31), 32):
        name, offset, size = struct.unpack_from(">I12xII", data, start)
        if name == ICON and 0 < size <= LARGEST:
            icon = data[offset:offset + size]
            return icon if len(icon) == size and icon.startswith(PNG) else None
    return None


def starts(archive: zipfile.ZipFile, entry: zipfile.ZipInfo, magic: bytes) -> bool:
    with archive.open(entry) as file:
        return file.read(len(magic)) == magic


def in_zip(data: bytes) -> tuple[str | None, bytes | None]:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries = {entry.filename: entry for entry in archive.infolist() if not entry.is_dir()}
            folders = {name[:-len("eboot.bin")] for name in entries if name.rsplit("/", 1)[-1] == "eboot.bin"}
            apps = sorted((folder for folder in folders if any(name.startswith(f"{folder}sce_sys/") for name in entries)), key=lambda one: (one.count("/"), one))
            if not apps:
                if any(name.lower().endswith(".prx") for name in entries):
                    return "prx", None
                return ("elf" if any(starts(archive, entry, ELF) for name, entry in entries.items() if name.lower().endswith(".elf")) else None), None
            icon = entries.get(f"{apps[0]}sce_sys/icon0.png")
            if not icon or icon.file_size > LARGEST:
                return "app", None
            with archive.open(icon) as file:
                found = file.read(LARGEST)
            return "app", found if found.startswith(PNG) else None
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError, OSError, EOFError, ValueError):
        return None, None


def read(data: bytes) -> tuple[str | None, bytes | None]:
    """The kind of the file (None: not recognised) and its icon."""
    if data.startswith(PACKAGE):
        return "pkg", package_icon(data)
    if data.startswith(PACKAGE_5):
        return "pkg", None
    if data.startswith(ELF):
        return "elf", None
    if data.startswith(ZIP):
        return in_zip(data)
    return ("prx" if data.startswith(SIGNED) else None), None
