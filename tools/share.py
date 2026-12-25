"""The picture shown for a link to a sheet: the homebrew's camp, its icon, its name
and its consoles. No sentence, so one picture serves every language.

Needs Pillow. Without it the site is built all the same, and a sheet's link shows
the site's own picture.
"""
import functools
import io
from pathlib import Path

import boreale_site as boreale
import site_art as art
from boreale_site import attribute
from colours import GROUND, LIGHT, SOFT, TEXT, night
from site_parts import CONSOLES, lit, text

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = None

WIDE, HIGH = boreale.SHARE_SIZE
SHOWN = (1024, 512)         # what is written, from what is drawn: a card is no wider on a phone or on a screen
QUALITY = 68                # of the JPEG: flat colours stand it, and there is one for each homebrew
LAND = 470                  # where the ground starts
FONTS = Path(boreale.__file__).resolve().parent.parent / "assets" / "fonts"


def meta(site: boreale.Site, app: dict) -> str:
    """The <meta>s, like Site.share_image()'s."""
    return "\n".join(f'<meta {kind}="{key}" content="{value}">' for kind, key, value in (
        ("property", "og:image", f"{site.url}share/{app['id']}.jpg"),
        ("property", "og:image:width", SHOWN[0]), ("property", "og:image:height", SHOWN[1]),
        ("property", "og:image:alt", attribute(text(f"{app['name']} · {', '.join(CONSOLES[one['console']] for one in app['files'])}"))), ("name", "twitter:card", "summary_large_image")))


@functools.lru_cache(maxsize=None)
def badge(out: Path):
    """The site's own mark."""
    return Image.open(out / "assets" / "icon-192.png").convert("RGBA").resize((52, 52), Image.LANCZOS)


@functools.lru_cache(maxsize=None)
def font(name: str, size: int, weight: int):
    found = ImageFont.truetype(io.BytesIO((FONTS / f"{name}.woff2").read_bytes()), size)
    found.set_variation_by_axes([weight])
    return found


def fitted(name: str, size: int, room: int):
    """The largest letters that hold a name on one line."""
    while size > 40 and font("sora", size, 650).getlength(name) > room:
        size -= 4
    return font("sora", size, 650)


def picture(app: dict, icon: Path, mark):
    colours, twice = night(app), 2
    # The land is drawn at twice the size and brought down: its slopes are smooth.
    sky = Image.new("RGB", (1, HIGH))
    for y in range(HIGH):
        part = min(1, y / (LAND * .95))
        sky.putpixel((0, y), tuple(round(a + (b - a) * part) for a, b in zip(colours["sky_top"], colours["sky_low"])))
    image = sky.resize((WIDE * twice, HIGH * twice))
    draw = ImageDraw.Draw(image, "RGBA")
    stars, far, near, _ = art.mountains(app["id"])
    place = lambda x, y, scale=1.0: (x * twice * scale, (LAND + (y - art.LAND) * 1.25) * twice)   # noqa: E731
    for x, y, r in stars:
        at_x, at_y = place(x, y)
        draw.ellipse((at_x - r * 2.4, at_y - 200 - r * 2.4, at_x + r * 2.4, at_y - 200 + r * 2.4), fill=(255, 255, 255, 120))
    draw.polygon([place(x, y) for x, y in far], fill=colours["far"])
    draw.polygon([place(x, y) for x, y in near], fill=colours["near"])
    tent, foot, bright = 1010 * twice, (LAND + 6) * twice, lit(app)
    if bright:
        glow = Image.new("L", (WIDE // 2, HIGH // 2))
        spot = ImageDraw.Draw(glow)
        for step in range(60):
            r = 85 * (1 - step / 60)
            spot.ellipse((505 - r, (LAND - 34) / 2 - r, 505 + r, (LAND - 34) / 2 + r), fill=round(130 * (step / 60) ** 1.6))
        image.paste(Image.new("RGB", image.size, "#ffb45e"), mask=glow.resize(image.size))
        draw = ImageDraw.Draw(image, "RGBA")
    slope = lambda half, high, bend: ([(tent - half * (1 - t) ** bend, foot - high * t) for t in (at / 20 for at in range(21))]   # noqa: E731
                                      + [(tent + half * t ** bend, foot - high * (1 - t)) for t in (at / 20 for at in range(21))])
    draw.polygon(slope(108 * twice, 128 * twice, 1.7), fill=colours["tent"])
    draw.rectangle((tent - 3 * twice, foot - 146 * twice, tent + 3 * twice, foot - 122 * twice), fill=colours["tree"])
    if bright:
        draw.polygon(slope(28 * twice, 98 * twice, 1.5), fill=LIGHT)
    draw.polygon([(0, HIGH * twice), (0, (LAND + 22) * twice), (260 * twice, (LAND + 12) * twice), (820 * twice, LAND * twice), (WIDE * twice, (LAND + 14) * twice), (WIDE * twice, HIGH * twice)], fill=GROUND)
    image = image.resize((WIDE, HIGH), Image.LANCZOS)
    draw, left = ImageDraw.Draw(image), 80
    if icon.is_file():
        logo = Image.open(icon).convert("RGBA").resize((176, 176), Image.LANCZOS)
        mask = Image.new("L", (704, 704))
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, 703, 703), 160, fill=255)
        rounded = Image.new("RGBA", logo.size)
        rounded.paste(logo, mask=mask.resize(logo.size, Image.LANCZOS))
        image.paste(rounded, (left, 74), rounded)
        left += 216
    letters = fitted(app["name"], 92, WIDE - left - 70)
    draw.text((left, 148), app["name"], font=letters, fill=TEXT, anchor="ls")
    draw.text((left, 204), " · ".join(CONSOLES[one["console"]] for one in app["files"]), font=font("figtree", 38, 500), fill=TEXT, anchor="ls")
    draw.text((left, 248), app["repository"]["name"].split("/")[0], font=font("figtree", 30, 400), fill=SOFT, anchor="ls")
    image.paste(mark, (80, 530), mark)
    draw.text((146, 571), "Bivouac", font=font("sora", 36, 600), fill=TEXT, anchor="ls")
    return image


def drawn(work: tuple) -> None:
    """One homebrew's picture, share/<id>.jpg."""
    out, app = work
    icon = (app.get("pictures") or {}).get("icon")
    try:
        found = picture(app, out / icon["file"] if icon else Path("none"), badge(out))
    except OSError:                      # An icon Pillow cannot read: the picture goes without it.
        found = picture(app, Path("none"), badge(out))
    found.resize(SHOWN, Image.LANCZOS).save(out / "share" / f"{app['id']}.jpg", quality=QUALITY, optimize=True, progressive=True)


def draw(out: Path, index: dict, run=map) -> set:
    """share/<id>.jpg for each homebrew; the ids of those drawn. `run` is map, or one that works side by side."""
    if Image is None:
        return set()
    (out / "share").mkdir()
    list(run(drawn, [(out, app) for app in index["apps"]]))
    return {app["id"] for app in index["apps"]}
