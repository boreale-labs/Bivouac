"""What a release file for a television is, and the icon it carries. Nothing is run, nor written.

An app for LG's webOS (ipk) is an `ar` archive like Debian's: a description, then the app's files in a tar.
An app for Samsung's Tizen is a zip: a web app (wgt) has config.xml at its root, a native one (tpk) has
tizen-manifest.xml. A web app with a native part has both, and is a wgt.
"""
import io
import json
import re
import struct
import tarfile
import zipfile
import zlib
from posixpath import basename, dirname, normpath

CONSOLES = ("webos", "tizen")
AR, MEMBER, ZIP = b"!<arch>\n", b"`\n", b"PK\x03\x04"
PICTURE = (b"\x89PNG", b"\xff\xd8\xff")          # the icons the site can make small
LARGEST = 8 * 1024 * 1024                        # bytes of an icon, or of a description
ICONS = 10                                       # looked at in one app
FILES = 20000                                    # looked at in a tar
BROKEN = (tarfile.TarError, zipfile.BadZipFile, zlib.error, NotImplementedError, RuntimeError, OSError, EOFError, ValueError)


def members(data: bytes) -> dict[str, bytes]:
    """The files of an `ar` archive, by name; those before the damage when it is cut."""
    found, at = {}, len(AR)
    while at + 60 <= len(data) and data[at + 58:at + 60] == MEMBER:
        name, size = data[at:at + 16].decode("latin-1").strip().rstrip("/"), data[at + 48:at + 58].strip()
        if not size.isdigit() or at + 60 + int(size) > len(data):
            break
        found[name] = data[at + 60:at + 60 + int(size)]
        at += 60 + int(size) + int(size) % 2
    return found


def drawn(icon: bytes | None) -> bytes | None:
    return icon if icon and icon.startswith(PICTURE) else None


def squarest(icons) -> bytes | None:
    """Of several icons, the closest to a square, then the first: a Samsung app often has a wide one before."""
    def wide(icon: bytes) -> float:
        width, height = struct.unpack_from(">II", icon, 16) if icon.startswith(PICTURE[0]) and len(icon) >= 24 else (1, 1)
        return max(width, height) / max(min(width, height), 1)
    return min(filter(None, map(drawn, icons)), key=wide, default=None)


def webos_icon(packed: bytes) -> bytes | None:
    """The icon its appinfo.json names: the large one first."""
    try:
        with tarfile.open(fileobj=io.BytesIO(packed)) as tar:
            files = {}
            for entry, _ in zip(tar, range(FILES), strict=False):
                if entry.isfile() and entry.size <= LARGEST:
                    files[normpath(entry.name).lstrip("/")] = entry
            found = sorted((name for name in files if re.fullmatch(r"usr/palm/applications/[^/]+/appinfo\.json", name)), key=len)
            if not found:
                return None
            said = json.loads(tar.extractfile(files[found[0]]).read().decode("utf-8-sig"))
            for key in ("extraLargeIcon", "largeIcon", "icon"):
                name = said.get(key) if isinstance(said, dict) else None
                entry = files.get(normpath(f"{dirname(found[0])}/{name}")) if isinstance(name, str) and name else None
                if entry and (icon := drawn(tar.extractfile(entry).read())):
                    return icon
    except BROKEN:
        pass
    return None


def webos(data: bytes) -> tuple[str | None, bytes | None]:
    inside = members(data)
    packed = next((held for name, held in inside.items() if name.startswith("data.tar")), None)
    if packed is None or not any(name.startswith("control.tar") for name in inside):
        return None, None
    return "ipk", webos_icon(packed)


def tizen(data: bytes) -> tuple[str | None, bytes | None]:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            files = {entry.filename: entry for entry in archive.infolist() if not entry.is_dir() and entry.file_size <= LARGEST}
            read = lambda name: archive.read(files[name]) if name in files else None   # noqa: E731
            if (said := read("config.xml")) is not None and b"<widget" in said:   # first: a web app can carry a native part
                kind, places = "wgt", re.findall(r"<icon\b[^>]*\bsrc\s*=\s*[\"']([^\"']+)[\"']", said.decode("utf-8", "replace"))
            elif (said := read("tizen-manifest.xml")) is not None:
                names = [basename(one) for one in re.findall(r"<icon\b[^>]*>\s*([^<]+?)\s*</icon>", said.decode("utf-8", "replace"))]
                kind, places = "tpk", [path for name in names for path in sorted(files) if basename(path) == name]
            else:
                return None, None
            try:
                return kind, squarest(read(normpath(place)) for place in places[:ICONS])
            except BROKEN:
                return kind, None
    except BROKEN:
        return None, None


def read(data: bytes) -> tuple[str | None, bytes | None]:
    """The kind of the file (None: not recognised) and its icon."""
    if data.startswith(AR):
        return webos(data)
    return tizen(data) if data.startswith(ZIP) else (None, None)
