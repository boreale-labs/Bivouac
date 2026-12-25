"""What a release file for the PlayStation Vita is, and the icon it carries. Nothing is run, nor written.

An app (vpk) is a zip with its program, eboot.bin, and its description, sce_sys/param.sfo, at the root; it may come
inside another zip, beside its data. An app's folder (app) holds the same two in a folder of a zip. A plugin works in
the console's kernel (skprx) or in an app (suprx), and comes alone or in a zip.
"""
import io
import zipfile
import zlib

CONSOLES = ("vita",)
ZIP, PROGRAM, PNG = b"PK\x03\x04", b"SCE\x00", b"\x89PNG"
MAIN, ABOUT, ICON = "eboot.bin", "sce_sys/param.sfo", "sce_sys/icon0.png"
LARGEST = 8 * 1024 * 1024               # bytes of an icon
INSIDE = 256 * 1024 * 1024              # bytes of an app inside a zip, opened for its icon
BROKEN = (zipfile.BadZipFile, zlib.error, NotImplementedError, RuntimeError, OSError, EOFError, ValueError)


def icon(archive: zipfile.ZipFile, folder: str) -> bytes | None:
    entry = archive.NameToInfo.get(folder + ICON)
    if not entry or entry.file_size > LARGEST:
        return None
    with archive.open(entry) as file:
        found = file.read(LARGEST)
    return found if found.startswith(PNG) else None


def starts(archive: zipfile.ZipFile, name: str, magic: bytes) -> bool:
    with archive.open(name) as file:
        return file.read(len(magic)) == magic


def in_zip(data: bytes, deeper: bool = True) -> tuple[str | None, bytes | None]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = sorted((entry.filename for entry in archive.infolist() if not entry.is_dir()), key=lambda name: (name.count("/"), name))
        apps = [name[:-len(ABOUT)] for name in names if name.endswith(ABOUT) and name[:-len(ABOUT)] + MAIN in archive.NameToInfo]
        if "" in apps:
            return "vpk", icon(archive, "")
        for name in names if deeper else []:
            if name.lower().endswith(".vpk") and archive.getinfo(name).file_size <= INSIDE and starts(archive, name, ZIP):
                kind, found = in_zip(archive.read(name), deeper=False)
                if kind == "vpk":
                    return kind, found
        if apps:
            return "app", icon(archive, apps[0])
        for kind in ("skprx", "suprx"):             # With both, the one that goes deeper.
            if any(name.lower().endswith(f".{kind}") and starts(archive, name, PROGRAM) for name in names):
                return kind, None
    return None, None


def read(data: bytes, name: str = "") -> tuple[str | None, bytes | None]:
    """The kind of the file (None: not recognised) and its icon. Alone, both kinds of plugin start alike: its `name` tells."""
    if data.startswith(PROGRAM):
        return next((kind for kind in ("skprx", "suprx") if name.lower().endswith(f".{kind}")), None), None
    try:
        return in_zip(data) if data.startswith(ZIP) else (None, None)
    except BROKEN:
        return None, None
