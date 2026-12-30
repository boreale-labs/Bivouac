"""One thing for each category, left at the camp: a sheet's sky and a card's cover show it (site_art.py, showcase.css).

Each is drawn on a square of 56, standing on its line 45, in two parts: the thing itself, in the landscape's colour, and
what lights up on it when the homebrew is up to date. A part is one or more (stroke width, path); width 0 fills."""
import urllib.parse

GROUND = 45
FILL = 0

MOTIFS = {
    # A gamepad resting on a stump.
    "controllers": ([(FILL, "M20 45v-9h16v9z"), (FILL, "M18 20h20c6 0 9 8 9 13s-6 5-9 0l-2-2H20l-2 2c-3 5-9 5-9 0s3-13 9-13z")],
                    [(2.4, "M18 26h6M21 23v6"), (FILL, "M36 23.5a2 2 0 1 0 .1 0zM40 27.5a2 2 0 1 0 .1 0z")]),
    # A campfire and its two logs.
    "emulators": ([(3.4, "M18 40l20 4M38 40l-20 4"), (FILL, "M9 45v-7h6v7zM41 45v-7h6v7z")],
                  [(FILL, "M28 20c8 8 8 17 0 20c-7-2-8-11-2-16c0 3 1 5 2 5c2-3 2-6 0-9z")]),
    # A crate and its lid.
    "files": ([(FILL, "M13 29h30v16H13z"), (FILL, "M11 23h34v4H11z")],
              [(FILL, "M24 32h8v5h-8z")]),
    # A tent and its flag.
    "games": ([(FILL, "M9 45l19-27 19 27z"), (1.6, "M28 19v-9"), (FILL, "M28 10h11l-3 3 3 3H28z")],
              [(FILL, "M28 29l8 16H20z")]),
    # A signpost, a board each way.
    "launchers": ([(3, "M28 45V10"), (FILL, "M28 14h15l5 5-5 5H28z"), (FILL, "M28 27H14l-5 4.500 5 4.500h14z")],
                  [(2, "M32 19h9M17 31.500h8")]),
    # A lantern and a note.
    "media": ([(2.4, "M18 22a7 7 0 0 1 14 0"), (FILL, "M16 22h18v3H16zM16 42h18v3H16z"), (1.6, "M42 27V14l6 3"), (FILL, "M39 24a3 3 0 1 0 .1 0z")],
              [(FILL, "M19 26h12v15H19z")]),
    # A chopping block and its axe.
    "mods": ([(FILL, "M17 45V33h22v12z"), (3, "M29 33l13-20"), (FILL, "M37 11l10 6-4 7c-4-1-8-4-9-8z")],
             [(2, "M21 38h14M24 42h8")]),
    # A mast with its signal.
    "network": ([(2.6, "M28 45V22"), (2, "M28 30l-9 15M28 30l9 15")],
                [(FILL, "M28 16a4 4 0 1 0 .1 0z"), (2.2, "M21 14a9 9 0 0 0 0 12M35 14a9 9 0 0 1 0 12M16 10a15 15 0 0 0 0 20M40 10a15 15 0 0 1 0 20")]),
    # A tarp between two poles, a lamp under it.
    "overlays": ([(2.4, "M10 45V22M46 45V22"), (FILL, "M7 22l21-8 21 8v4l-21-6-21 6z"), (1.2, "M28 20v7")],
                 [(FILL, "M28 27a4.500 4.500 0 1 0 .1 0z")]),
    # A cabin with its chimney.
    "saves": ([(FILL, "M11 45V29l17-14 17 14v16z"), (FILL, "M36 14h5v12h-5z")],
              [(FILL, "M24 34h8v11h-8zM15 32h6v6h-6zM35 32h6v6h-6z")]),
    # A stall under its awning.
    "stores": ([(FILL, "M10 23l4-10h28l4 10c-2 4-7 4-9 0c-2 4-7 4-9 0c-2 4-7 4-9 0c-2 4-7 4-9 0z"), (2.2, "M14 27v18M42 27v18"), (FILL, "M11 37h34v8H11z")],
               [(FILL, "M20 30h5v6h-5zM28 32h9v4h-9z")]),
    # A screen on its stand.
    "streaming": ([(FILL, "M10 13h36v23H10z"), (2.4, "M28 36v5M28 40l-8 5M28 40l8 5")],
                  [(FILL, "M23 18v13l12-6.500z")]),
    # A mast and, at its foot, the hut that tends it.
    "system": ([(2.4, "M13 45l8-28 8 28M16 35h10M19 26h4"), (FILL, "M32 45V34l8-6 8 6v11z")],
               [(FILL, "M21 9a3.500 3.500 0 1 0 .1 0zM37 36h6v5h-6z"), (1.8, "M15 8a8 8 0 0 0 0 9M27 8a8 8 0 0 1 0 9")]),
    # An easel and its canvas.
    "themes": ([(2.4, "M19 24l-7 21M37 24l7 21M28 30v15"), (FILL, "M14 9h28v23H14z")],
               [(FILL, "M18 28l7-9 5 6 3-3 5 6zM35 13a2.500 2.500 0 1 0 .1 0z")]),
}


def shapes(parts: list, fill: str, line: str) -> str:
    """A part as SVG elements: `fill` the attributes of a filled shape, `line` those of a stroke."""
    return "".join(f'<path {line} stroke-width="{width}" d="{d}"/>' if width else f'<path {fill} d="{d}"/>' for width, d in parts)


def placed(x: float, ground: float, scale: float) -> str:
    """The transform that stands a motif at `x` on `ground`."""
    return f"translate({x - 28 * scale:g} {ground - GROUND * scale:g}) scale({scale:g})"


def picture(parts: list, colour: str) -> str:
    """A part as a picture for CSS, standing on a card's cover (320 by 180)."""
    drawn = shapes(parts, f"fill='{colour}'", f"fill='none' stroke='{colour}' stroke-linecap='round' stroke-linejoin='round'").replace('"', "'")
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 320 180' preserveAspectRatio='none'>"
           f"<g transform='{placed(250, 150, 1.6)}'>{drawn}</g></svg>")
    return f'url("data:image/svg+xml,{urllib.parse.quote(svg, safe=" =:/.-,")}")'


def styles() -> str:
    """What showcase.css needs of them, added to it when the site is built: the thing of each category, and its light."""
    return "".join(f".motif-{category} {{ --motif: {picture(thing, '#000')}; --motif-lit: {picture(light, '#ffc86a')}; }}\n"
                   for category, (thing, light) in MOTIFS.items())
