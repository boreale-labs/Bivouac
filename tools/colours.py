"""The colours of a homebrew outside its sheet: a badge and a share image have no
stylesheet, so sheet.css's OKLCH values are worked out here.
"""
from math import cos, radians, sin

# site.css's, by category, for a homebrew with no icon of its own.
HUES = {"controllers": 300, "emulators": 275, "files": 85, "games": 20, "launchers": 200, "media": 340, "mods": 145, "network": 230,
        "overlays": 185, "saves": 165, "stores": 55, "streaming": 320, "system": 250, "themes": 35}
# sheet.css's camp at night: lightness and chroma of each part.
NIGHT = {"sky_top": (.19, .05), "sky_low": (.42, .105), "far": (.325, .08), "near": (.235, .058), "tent": (.52, .11), "tree": (.16, .035)}
GROUND, LIGHT, TEXT, SOFT = "#0b1424", "#ffc983", "#eef3fb", "#c3cee0"


def rgb(lightness: float, chroma: float, hue: float) -> tuple:
    """OKLCH to sRGB (https://bottosson.github.io/posts/oklab/), clipped to what a screen shows."""
    a, b = chroma * cos(radians(hue)), chroma * sin(radians(hue))
    long, medium, short = ((lightness + x * a + y * b) ** 3 for x, y in ((.3963377774, .2158037573), (-.1055613458, -.0638541728), (-.0894841775, -1.2914855480)))
    linear = (4.0767416621 * long - 3.3077115913 * medium + .2309699292 * short, -1.2684380046 * long + 2.6097574011 * medium - .3413193965 * short,
              -.0041960863 * long - .7034186147 * medium + 1.7076147010 * short)
    return tuple(round(255 * min(1, max(0, 12.92 * one if one <= .0031308 else 1.055 * one ** (1 / 2.4) - .055))) for one in linear)


def night(app: dict) -> dict:
    """The camp of one homebrew: {part: (red, green, blue)}, in its icon's hue or its category's."""
    icon = (app.get("pictures") or {}).get("icon")
    hue, soft = (HUES.get(app["category"], 250), 1) if not icon else (250, .15) if icon["hue"] is None else (icon["hue"], 1)
    return {part: rgb(lightness, chroma * soft, hue) for part, (lightness, chroma) in NIGHT.items()}


def written(colour: tuple) -> str:
    return "#{:02x}{:02x}{:02x}".format(*colour)
