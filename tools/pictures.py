"""The pictures of a sheet, made small: the icon a program carries, or its
project's logo, the captures a person chose among its author's, and Bivouac's
own (tools/capture.py), each with its source, its date and its version.

Needs Pillow; without it no picture is made and the site draws its own tile.
Each is credited on the sheet and removed when asked (docs/rules.md). The icon
is taken only from a repository with a license; captures are taken from any.
"""
import datetime
import email.utils
import io
import json
import math
import shutil
import urllib.request
from pathlib import Path
from urllib.parse import quote

try:
    from PIL import Image, ImageOps
except ImportError:
    Image = None

import sheets
from github import API, PROJECT, ask

ICON = 192                       # pixels: 96 on the page, on a screen of two pixels to one
SHOT, SMALL = 1120, 640          # a capture's width at most, and a phone's
WEIGHT, LIGHT = 120 * 1024, 40 * 1024        # what each may weigh: a console loads the small one over Wi-Fi
MOST = 4                         # captures on a sheet
LATE = 30                        # days after which a newer version may have changed what a dated picture shows
LARGEST = 20 * 1024 * 1024
BATCH = 15                       # sheets in one request


def fetch(url: str) -> tuple[bytes | None, str | None]:
    """What is at an address, and the day its server says it was put there."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "bivouac"}), timeout=60) as answer:
            data, sent = answer.read(LARGEST + 1), answer.headers.get("Last-Modified")
        day = email.utils.parsedate_to_datetime(sent).date().isoformat() if sent else None
        return (data, day) if len(data) <= LARGEST else (None, None)
    except (OSError, ValueError):
        return None, None


def download(url: str) -> bytes | None:
    return fetch(url)[0]


def dates(wanted: list[dict]) -> dict[str, dict[str, str]]:
    """The day each capture last changed in its repository, by sheet and path; what GitHub did not say is left out."""
    found = {}
    asked = [(sheet, paths) for sheet in wanted if (paths := [one["path"] for one in map(sheets.shot, sheet.get("shots", [])) if "path" in one])]
    for start in range(0, len(asked), BATCH):
        batch, parts = asked[start:start + BATCH], []
        for i, (sheet, paths) in enumerate(batch):
            owner, name = map(json.dumps, sheet["repository"]["name"].split("/"))
            days = " ".join(f"p{j}:history(first:1,path:{json.dumps(path)}){{nodes{{committedDate}}}}" for j, path in enumerate(paths))
            parts.append(f"r{i}:repository(owner:{owner},name:{name}){{object(expression:\"HEAD\"){{... on Commit{{{days}}}}}}}")
        try:
            answer = ask(f"{API}/graphql", {"query": "{" + " ".join(parts) + "}"}).get("data") or {}
        except (OSError, ValueError):
            continue
        for i, (sheet, paths) in enumerate(batch):
            commit = (answer.get(f"r{i}") or {}).get("object") or {}
            found[sheet["id"]] = {path: nodes[0]["committedDate"][:10] for j, path in enumerate(paths)
                                  if (nodes := (commit.get(f"p{j}") or {}).get("nodes"))}
    return found


def captured(folder: Path | None) -> dict[str, dict]:
    """Bivouac's own captures (tools/capture.py), by sheet; their files' paths made whole."""
    try:
        data = json.loads((folder / "captures.json").read_text(encoding="utf-8")) if folder else {}
    except (OSError, ValueError):
        return {}
    if data.get("schema") != 1:
        return {}
    return {name: {**one, "files": [folder / file for file in one["files"]]} for name, one in data["apps"].items()}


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


# The icons a toolkit gives a program whose author drew none, as 8×8 RGB pictures: they say nothing about the program,
# so Bivouac's own tile stands in their place.
TEMPLATES = tuple(bytes.fromhex(picture) for picture in (
    # devkitPro, 3DS
    "2121210000000000000000000000000000000000001d1d1d000000000000b0ededacf6f9b6fafab1edee000000000000"
    "00000000000029c8f20fcbfd60e5fd30c9f300000022222211111111111124404720424a20424a244047111111111111"
    "c23232c64646c33232c23232c23232c33232c33536c33232d11615e88e8e97435226b4e225b4e2964251e06866d21a19"
    "cf0b0adc51508b495b03c5fc02c5fd8b495ad11312cd0100cc1a19d0110fcd0706ce1111ce1111cd0706cd0100cc1a19",
    # libnx, Switch
    "ced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5de"
    "cad1db9fa6b28086928187938187938086929ea4b1cad1dbbbc2cc585c6d4246537578818d8f964347535b5f6fbbc1cc"
    "bdc3ce6c70815458686569786366765457686b6f7fbdc3cecbd2dbadb4bf9ba1ad9ba1ad9ba1ad9ba1adadb3bfcbd2db"
    "ced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5de",
    # devkitPro, DS
    "abababb9b9b9789ba0779ba47399a384a1a5b9b9b99b9b9bb0b5b5e4efee60a4c84284bd4284bd87bed1e5eeeeb0b5b4"
    "aeb4b3e0eeea5ba0c54284bd5199b783bdc6e1edebaeb5b3cacacaeeefe6b1d7dea8d3dbacd3dbb8d6daf9f9f9bbbbbb"
    "cbcbcbeeece4b7dbe0b7dce4b4d9e3cde5e6e3f0eea7b1b0a7b1b0c9e3e160a4c84284bc6298c693c5d5dfece9adb4b2"
    "adb4b2e0edea5ba0c4468abb5ea3b983bdc7eaf1efb7b8b7a0a6a5b7b8b873989f749aa37197a07e9aa0b9b9b99b9b9b",
    # BlocksDS, DS
    "a4a4a4dadadab8b4bbaba4afa49baab8b4bbdadadaa4a4a4cbcbcbd1d1d195859e47285b26053f8d7d99d1d1d1cbcbcb"
    "cbcbcbd2d2d28e7c992d0b45482a5a9a90a1d1d1d1cbcbcbcdcdcde1e1e1e1e1e1cfcfd0dddcdde1e0e0e0e0e0c1c9bd"
    "b2b2b2b6b6b6c3c3c3b3b3b3bebdbebcbcbcb6b6b6a9aea7b8b8b8a9a9a97b69872d0b464e3160756380b5b5b5b7b7b7"
    "cacacac6c6c67b69874e316134114b715f7dc0c0c0cacacaa0a0a0cececea5a2a88e86938b819199959cc0c0c0a0a0a0",
    # PSL1GHT, PS3
    "fffffffffffffffffffcf7eef6efe0fbf9f6ffffffffffffffffffffffffffffffe4d57bfce869e8dac1ffffffffffff"
    "fffffffffffffefefee4d7a4eadb95eeeae3ffffffffffffb6b6b6dcdcdcfffffff0f0f0dfdfdfb6b6b6eeeeeeebebeb"
    "878787989898e3e3e3d6d6d6b4b4b4a5a5a5a0a0a0888888cbcbcbe5e5e5c7c7c7c2c2c2dbdbdbcacacaf6f6f6f6f6f6"
    "ffffffffffffefefef959596cccccce6e6e6e5e5e5e6e6e6ffffffffffffffffffffffffffffffffffffffffffffffff",
    # Visual Studio, Xbox One
    "9b9b9b4242423c3c3c3c3c3c3c3c3c3c3c3c4242429b9b9b424242545454060606000000000000060606545454424242"
    "3c3c3c0606065454540606060606065454540606063c3c3c3c3c3c0000000606065454545454540606060000003c3c3c"
    "3c3c3c0000000606065454545454540606060000003c3c3c3c3c3c0606065454540606060606065454540606063c3c3c"
    "4242425454540606060000000000000606065454544242429b9b9b4242423c3c3c3c3c3c3c3c3c3c3c3c4242429b9b9b",
    # devkitPro, 3DS, the newer one
    "2121210000000000000000000000000000000000001d1d1d000000000000b0ededacf6f9b6fafab1edee000000000000"
    "00000000000029c8f20fcbfd60e5fd30c9f300000022222211111111111124404720424a20424a244047111111111111"
    "c23232c64646c33232c23232c23232c33232c33536c33232d11615e88e8e97435226b4e225b4e2964251e06866d21a19"
    "cf0b0adc51508b495b03c5fc02c5fd8b495ad11312cd0100cc1a19d0110fcd0706ce1111ce1111cd0706cd0100cc1a19",
    # libnx, Switch, the newer one
    "ced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5de"
    "cad1db9fa6b28086928187938187938086929ea4b1cad1dbbbc2cc585c6d4246537578818d8f964347535b5f6fbbc1cc"
    "bdc3ce6c70815458686569786366765457686b6f7fbdc3cecbd2dbadb4bf9ba1ad9ba1ad9ba1ad9ba1adadb3bfcbd2db"
    "ced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5deced5de",
    # devkitPro, DS, the newer one
    "abababb9b9b9789ba0779ba47399a384a1a5b9b9b99b9b9bb0b5b5e4efee60a4c84284bd4284bd87bed1e5eeeeb0b5b4"
    "aeb4b3e0eeea5ba0c54284bd5199b783bdc6e1edebaeb5b3cacacaeeefe6b1d7dea8d3dbacd3dbb8d6daf9f9f9bbbbbb"
    "cbcbcbeeece4b7dbe0b7dce4b4d9e3cde5e6e3f0eea7b1b0a7b1b0c9e3e160a4c84284bc6298c693c5d5dfece9adb4b2"
    "adb4b2e0edea5ba0c4468abb5ea3b983bdc7eaf1efb7b8b7a0a6a5b7b8b873989f749aa37197a07e9aa0b9b9b99b9b9b",
    # devkitPro, DS, the Lite
    "a4a4a4dadadab8b4bbaba4afa49baab8b4bbdadadaa4a4a4cbcbcbd1d1d195859e47285b26053f8d7d99d1d1d1cbcbcb"
    "cbcbcbd2d2d28e7c992d0b45482a5a9a90a1d1d1d1cbcbcbcdcdcde1e1e1e1e1e1cfcfd0dddcdde1e0e0e0e0e0c1c9bd"
    "b2b2b2b6b6b6c3c3c3b3b3b3bebdbebcbcbcb6b6b6a9aea7b8b8b8a9a9a97b69872d0b464e3160756380b5b5b5b7b7b7"
    "cacacac6c6c67b69874e316134114b715f7dc0c0c0cacacaa0a0a0cececea5a2a88e86938b819199959cc0c0c0a0a0a0",
    # PSL1GHT, PS3, the lamp
    "fffffffffffffffffffcf7eef6efe0fbf9f6ffffffffffffffffffffffffffffffe4d57bfce869e8dac1ffffffffffff"
    "fffffffffffffefefee4d7a4eadb95eeeae3ffffffffffffb6b6b6dcdcdcfffffff0f0f0dfdfdfb6b6b6eeeeeeebebeb"
    "878787989898e3e3e3d6d6d6b4b4b4a5a5a5a0a0a0888888cbcbcbe5e5e5c7c7c7c2c2c2dbdbdbcacacaf6f6f6f6f6f6"
    "ffffffffffffefefef959596cccccce6e6e6e5e5e5e6e6e6ffffffffffffffffffffffffffffffffffffffffffffffff",
    # Visual Studio UWP, the crossed box
    "9b9b9b4242423c3c3c3c3c3c3c3c3c3c3c3c4242429b9b9b424242545454060606000000000000060606545454424242"
    "3c3c3c0606065454540606060606065454540606063c3c3c3c3c3c0000000606065454545454540606060000003c3c3c"
    "3c3c3c0000000606065454545454540606060000003c3c3c3c3c3c0606065454540606060606065454540606063c3c3c"
    "4242425454540606060000000000000606065454544242429b9b9b4242423c3c3c3c3c3c3c3c3c3c3c3c4242429b9b9b",
))
NEAR_TEMPLATE = 5      # the mean difference of a byte, out of 255, under which a picture is that one


def squared(data: bytes):
    """The icon a picture makes: cropped to what it draws, square, at the size it is written."""
    image = opened(data)
    if box := image.getchannel("A").getbbox():
        image = image.crop(box)
    # A wide picture with no hole in it is cut to its middle: small, its sides would only make it smaller.
    if image.getchannel("A").getextrema()[0] == 255 and max(image.size) <= 2 * min(image.size):
        image = ImageOps.fit(image, (min(image.size),) * 2)
    side = max(image.size)
    square = Image.new("RGBA", (side, side))
    square.paste(image, ((side - image.width) // 2, (side - image.height) // 2))
    return square.resize((ICON, ICON), Image.LANCZOS)


def template(data: bytes) -> bool:
    """Whether a picture is a toolkit's default icon."""
    square = squared(data)
    flat = Image.alpha_composite(Image.new("RGBA", square.size, "black"), square).convert("RGB").resize((8, 8), Image.BOX).tobytes()
    return any(sum(abs(a - b) for a, b in zip(flat, one)) < NEAR_TEMPLATE * len(one) for one in TEMPLATES)


def pale(square) -> bool:
    """Whether a picture draws in white on nothing, which the white of the site's frame would hide."""
    small = square.resize((40, 40)).tobytes()
    drawn = [small[at:at + 3] for at in range(0, len(small), 4) if small[at + 3] > 128]
    light = sum(.3 * red + .6 * green + .1 * blue > 225 for red, green, blue in drawn)
    return len(drawn) < .9 * 1600 and light > .7 * len(drawn)


def icon(data: bytes, path: Path) -> int | None:
    """Writes the icon, square, and gives its hue. One drawn in white on nothing gets the night behind it."""
    square = squared(data)
    colour = hue(square)
    if pale(square):
        square = Image.alpha_composite(Image.new("RGBA", square.size, "#14233f"), square)
    path.parent.mkdir(parents=True, exist_ok=True)
    square.save(path, "WEBP", quality=84, method=6)
    return colour


def shot(data: bytes, path: Path) -> dict:
    """Writes a capture in two sizes: `path`, and the same with -small; in one when it is no wider than the small one."""
    image = opened(data)
    image = Image.alpha_composite(Image.new("RGBA", image.size, "#0b1424"), image).convert("RGB")
    path.parent.mkdir(parents=True, exist_ok=True)
    size, small_path = None, path.with_stem(path.stem + "-small") if image.width > SMALL else path
    for width, heaviest, name in ((SHOT, WEIGHT, path), (SMALL, LIGHT, small_path))[small_path == path:]:
        small = image.resize((width, round(image.height * width / image.width)), Image.LANCZOS) if image.width > width else image
        for quality in (78, 66, 54, 42, 30):
            small.save(name, "WEBP", quality=quality, method=6)
            if name.stat().st_size <= heaviest:
                break
        size = size or small.size
    return {"small": small_path.name, "width": size[0], "height": size[1]}


def behind(entry: dict, app: dict) -> bool | None:
    """Whether a newer stable version came since the picture. The version it shows says it; failing that, its date,
    a month allowed: an author takes the captures of a version some days before it is out. None: not known."""
    stable = [file for file in app.get("files", []) if not file["prerelease"]]
    if entry["version"] and entry["version"].lstrip("v") in {file["version"].lstrip("v") for file in app.get("files", [])}:
        return False
    if not stable:
        return None
    if entry["version"]:
        return True
    if not entry["taken"]:
        return None
    last = max(datetime.date.fromisoformat(file["date"]) for file in stable)
    return last > datetime.date.fromisoformat(entry["taken"]) + datetime.timedelta(days=LATE)


def make(sheet: dict, app: dict, carried: bytes | None, commit: str | None, out: Path, last: Path | None, before: dict | None,
         days: dict | None = None, own: dict | None = None) -> dict | None:
    """The sheet's pictures, written in <out>/pictures/<id>/: {icon, shots} and maybe `elsewhere`, None when it has none.
    One that cannot be read today is the last run's. `days` are dates() of this sheet, `own` its captured()."""
    elsewhere = {"elsewhere": sheet["shots_elsewhere"]} if "shots_elsewhere" in sheet else {}
    licensed = app["repository"]["license"]                  # Only the icon asks for one.
    folder, name = f"pictures/{sheet['id']}", app["repository"]["name"]
    kept, days = before or {}, days or {}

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

    def written(data: bytes | None, file: str) -> dict | None:
        """A capture in its two sizes; None when it is no picture."""
        try:
            made = shot(data, out / folder / f"{file}.webp") if data else None
            return {"file": f"{folder}/{file}.webp", **made, "small": f"{folder}/{made['small']}"} if made else None
        except (OSError, ValueError, Image.DecompressionBombError):
            return None

    def published(number: int, one: dict) -> dict | None:
        """A capture its author published: in the repository, or shown by its README and kept by a host of pictures."""
        source = one.get("path") or one["url"]
        old = next((entry for entry in kept.get("shots", []) if entry["source"] == source and entry["file"] == f"{folder}/{number}.webp"), None)
        data = day = None
        if "path" in one:
            data, day = there(source), days.get(source)
        elif Image and source.encode() in (there("README.md") or b""):
            data, day = fetch(source)
        made = written(data, str(number)) if Image else None
        if not made and not (made := again(old)):
            return None
        page = f"https://github.com/{name}/blob/HEAD/{quote(source)}" if "path" in one else f"https://github.com/{name}#readme"
        return {**made, "source": source, "page": page, "by": "author", "version": one.get("version"), "taken": day or (old or {}).get("taken")}

    logo, chosen = sheet.get("logo"), None
    if not licensed:
        pass
    elif not Image:
        chosen = again(kept.get("icon"))
    elif logo is not False:
        data = there(logo) if logo else carried
        source = logo or None                                # None: the program's own.
        old = kept.get("icon")
        try:
            if data and template(data):
                data, old = None, None
            chosen = {"file": f"{folder}/icon.webp", "source": source, "hue": icon(data, out / folder / "icon.webp")} if data else None
        except (OSError, ValueError, Image.DecompressionBombError):
            chosen = None
        # The last run's, unless it was a default icon.
        if not chosen and old and old.get("source") == source and last and (last / old["file"]).is_file() and not template((last / old["file"]).read_bytes()):
            chosen = again(old)
    shots = [entry for number, one in enumerate(map(sheets.shot, sheet.get("shots", [])), 1) if (entry := published(number, one))]
    if own is not None and Image:
        for number, path in enumerate(own["files"], 1):
            if path.is_file() and (made := written(path.read_bytes(), f"own-{number}")):
                shots.append({**made, "source": None, "page": f"https://github.com/{PROJECT}/blob/main/tools/captures/{sheet['id']}.sh",
                              "by": "bivouac", "version": own["version"], "taken": own["taken"]})
    else:
        shots += [entry for entry in map(again, (one for one in kept.get("shots", []) if one.get("by") == "bivouac")) if entry]
    # Those of the current version first; its author's before Bivouac's.
    shots = sorted(({**entry, "behind": behind(entry, app)} for entry in shots), key=lambda entry: entry["behind"] is True)
    for entry in shots[MOST:]:
        for path in (entry["file"], entry["small"]):
            (out / path).unlink(missing_ok=True)
    return {"icon": chosen, "shots": shots[:MOST], **elsewhere} if chosen or shots or elsewhere else None
