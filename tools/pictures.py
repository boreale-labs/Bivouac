"""The pictures of a sheet, made small: the icon a program carries, or its
project's logo, and the captures a person chose in its repository.

Needs Pillow; without it no picture is made and the site draws its own tile.
Taken only from a repository with a license, credited on the sheet, removed
when its author asks (docs/rules.md).
"""
import io
import math
import shutil
import urllib.request
from pathlib import Path
from urllib.parse import quote

try:
    from PIL import Image, ImageOps
except ImportError:
    Image = None

ICON = 192                       # pixels: 96 on the page, on a screen of two pixels to one
SHOT, SMALL = 1120, 640          # a capture's width at most, and a phone's
LARGEST = 20 * 1024 * 1024


def download(url: str) -> bytes | None:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "bivouac"}), timeout=60) as answer:
            data = answer.read(LARGEST + 1)
        return data if len(data) <= LARGEST else None
    except (OSError, ValueError):
        return None


def opened(data: bytes):
    """The picture, upright; the middle one of a moving picture."""
    image = Image.open(io.BytesIO(data))
    if getattr(image, "n_frames", 1) > 1:
        image.seek(image.n_frames // 2)
    return ImageOps.exif_transpose(image).convert("RGBA")


def oklch(red: int, green: int, blue: int) -> tuple[float, float, float]:
    """A colour's lightness, chroma and hue in OKLCH, the wheel the site's look is written in."""
    r, g, b = ((v / 255 / 12.92) if v <= 10 else ((v / 255 + .055) / 1.055) ** 2.4 for v in (red, green, blue))
    l, m, s = (math.cbrt(x) for x in (.4122214708 * r + .5363325363 * g + .0514459929 * b,
                                      .2119034982 * r + .6806995451 * g + .1073969566 * b,
                                      .0883024619 * r + .2817188376 * g + .6299787005 * b))
    a, b = 1.9779984951 * l - 2.428592205 * m + .4505937099 * s, .0259040371 * l + .7827717662 * m - .808675766 * s
    return .2104542553 * l + .793617785 * m - .0040720468 * s, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def hue(image) -> int | None:
    """The colour a picture is remembered by, in tens of degrees; None when it is grey."""
    wheel, seen = [0.0] * 36, 0
    small = image.resize((40, 40)).tobytes()
    for at in range(0, len(small), 4):
        if small[at + 3] < 128:
            continue
        seen += 1
        lightness, chroma, angle = oklch(*small[at:at + 3])
        if chroma > .05 and .2 < lightness < .97:
            wheel[int(angle // 10) % 36] += chroma
    if not seen or sum(wheel) / seen < .008:
        return None
    # With its two neighbours: the halves of one colour count together.
    return 10 * max(range(36), key=lambda i: wheel[i - 1] + 2 * wheel[i] + wheel[(i + 1) % 36])


def icon(data: bytes, path: Path) -> int | None:
    """Writes the icon, square, and gives its hue."""
    image = opened(data)
    if box := image.getchannel("A").getbbox():
        image = image.crop(box)
    # A wide picture with no hole in it is cut to its middle: small, its sides would only make it smaller.
    if image.getchannel("A").getextrema()[0] == 255 and max(image.size) <= 2 * min(image.size):
        image = ImageOps.fit(image, (min(image.size),) * 2)
    side = max(image.size)
    square = Image.new("RGBA", (side, side))
    square.paste(image, ((side - image.width) // 2, (side - image.height) // 2))
    square = square.resize((ICON, ICON), Image.LANCZOS)
    path.parent.mkdir(parents=True, exist_ok=True)
    square.save(path, "WEBP", quality=84, method=6)
    return hue(square)


def shot(data: bytes, path: Path) -> dict:
    """Writes a capture in two sizes: `path`, and the same with -small."""
    image = opened(data)
    image = Image.alpha_composite(Image.new("RGBA", image.size, "#0b1424"), image).convert("RGB")
    path.parent.mkdir(parents=True, exist_ok=True)
    size = None
    for width, name in ((SHOT, path), (SMALL, path.with_stem(path.stem + "-small"))):
        small = image.resize((width, round(image.height * width / image.width)), Image.LANCZOS) if image.width > width else image
        small.save(name, "WEBP", quality=78, method=6)
        size = size or small.size
    return {"width": size[0], "height": size[1]}


def make(sheet: dict, app: dict, carried: bytes | None, commit: str | None, out: Path, last: Path | None, before: dict | None) -> dict | None:
    """The sheet's pictures, written in <out>/pictures/<id>/: {icon, shots}, None when it has none.
    One that cannot be read today is the last run's."""
    if not app["repository"]["license"]:
        return None
    folder, name = f"pictures/{sheet['id']}", app["repository"]["name"]
    kept = before or {}

    def again(entry: dict | None) -> dict | None:
        """The last run's picture, when its files are still there."""
        if not entry or not last:
            return None
        for path in {entry["file"], entry.get("small", entry["file"])}:
            if not (last / path).is_file():
                return None
            (out / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(last / path, out / path)
        return entry

    def there(path: str) -> bytes | None:
        return download(f"https://raw.githubusercontent.com/{name}/{commit or 'HEAD'}/{quote(path)}")

    if not Image:
        found = {"icon": again(kept.get("icon")), "shots": [entry for entry in map(again, kept.get("shots", [])) if entry]}
        return found if found["icon"] or found["shots"] else None
    logo, chosen = sheet.get("logo"), None
    if logo is not False:
        data = there(logo) if logo else carried
        source = logo or None                                # None: the program's own.
        old = kept.get("icon")
        try:
            chosen = {"file": f"{folder}/icon.webp", "source": source, "hue": icon(data, out / folder / "icon.webp")} if data else None
        except (OSError, ValueError, Image.DecompressionBombError):
            chosen = None
        chosen = chosen or (again(old) if old and old.get("source") == source else None)
    shots = []
    for number, path in enumerate(sheet.get("shots", []), 1):
        file = f"{folder}/{number}.webp"
        data = there(path)
        try:
            entry = {"file": file, "small": f"{folder}/{number}-small.webp", "source": path, **shot(data, out / file)} if data else None
        except (OSError, ValueError, Image.DecompressionBombError):
            entry = None
        entry = entry or again(next((one for one in kept.get("shots", []) if one["source"] == path and one["file"] == file), None))
        if entry:
            shots.append(entry)
    return {"icon": chosen, "shots": shots} if chosen or shots else None
