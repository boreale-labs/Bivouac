"""What the site draws: the camp of its home page, a homebrew's tent, and the
tile that stands for its category (docs of the look: boreale-site's design.md).

Flat shapes, coloured by the classes of boreale-site's landscape.css and of
site/assets/site.css, so that they follow the visitor's theme.
"""
import motifs
import random

from boreale_site import landscape

import motifs

GROUND = landscape.HORIZON


def tent(x: float, width: float, height: float, lit: str = "lit") -> str:
    """A tent of the scene. `lit`: "lit", "dark", or "waking", whose light comes and goes where the scene moves."""
    top = GROUND - height
    light = ""
    if lit != "dark":
        light = (landscape.glow(x, round(GROUND - height * .35, 1), round(width * .85, 1)),
                 f'<path class="s-window" d="M{x - width * .17:.1f} {GROUND}Q{x - width * .05:.1f} {GROUND - height * .4:.1f} {x} {top + height * .2:.1f}'
                 f'Q{x + width * .05:.1f} {GROUND - height * .4:.1f} {x + width * .17:.1f} {GROUND}Z"/>')
        if lit == "waking":
            light = tuple(f'<g class="b-waking">{part}</g>' for part in light)
    glow, window = light or ("", "")
    return (f'{glow}<path class="s-build-2" d="M{x - width / 2} {GROUND}Q{x - width * .16:.1f} {GROUND - height * .55:.1f} {x} {top}'
            f'Q{x + width * .16:.1f} {GROUND - height * .55:.1f} {x + width / 2} {GROUND}Z"/>{window}'
            f'<path class="s-build" d="M{x - 1.6} {top - 9}h3.2v12h-3.2z"/>')


def camp() -> str:
    """The home page's place: tents round a fire, one of them dark until its homebrew is built again."""
    x = 690
    fire = (landscape.smoke(x, GROUND - 34) + landscape.glow(x, GROUND - 14, 80)
            + f'<path class="s-window s-flame" d="M{x - 11} {GROUND - 4}C{x - 17} {GROUND - 18} {x - 3} {GROUND - 22} {x - 2} {GROUND - 37}'
            f'C{x + 9} {GROUND - 27} {x + 16} {GROUND - 15} {x + 10} {GROUND - 4}Z"/><path class="s-build" d="M{x - 22} {GROUND - 5}h44v5h-44z"/>')
    pines = "".join(landscape.pine(at, height) for at, height in
                    ((330, 74), (366, 122), (404, 88), (958, 96), (996, 140), (1038, 104), (1078, 66)))
    return pines + tent(478, 96, 64) + tent(584, 122, 84) + fire + tent(790, 112, 76) + tent(888, 78, 50, "waking")


# ---- A homebrew's own tent, small, in a list or a row of the camp.

SMALL = ('<path class="b-tent" d="M1 30Q14 19 20 4Q26 19 39 30Z"/><path class="b-pole" d="M19.2 0h1.6v6h-1.6z"/>')
SMALL_LIGHT = '<path class="b-light" d="M13.4 30Q18.4 21 20 11Q21.6 21 26.6 30Z"/>'


def symbols() -> str:
    """The small tents, once in a page that repeats them."""
    return ('<svg class="defs" width="0" height="0" aria-hidden="true"><defs>'
            f'<symbol id="tent-lit" viewBox="0 0 40 30">{SMALL}{SMALL_LIGHT}</symbol>'
            f'<symbol id="tent-dark" viewBox="0 0 40 30">{SMALL}</symbol></defs></svg>')


def small(lit: bool, size: int = 1) -> str:
    """One of the camp's tents; `size` 0 to 2, only so that a row looks pitched by hand."""
    name = "lit" if lit else "dark"
    return f'<svg class="tent {name} size-{size}" viewBox="0 0 40 30" aria-hidden="true"><use href="#tent-{name}"/></svg>'


def alone() -> str:
    """A small tent by itself, where the page repeats none."""
    return f'<svg class="tent" viewBox="0 0 40 30" aria-hidden="true">{SMALL}{SMALL_LIGHT}</svg>'


# ---- A grade: five crests, filled up to it.

def crests(grade: int) -> str:
    """`grade` 0 to 5: each crest is higher than the one before; the full ones differ from the empty ones without their colour."""
    drawn = lambda at: f"M{at * 10 + 1} 17l4-{at * 2 + 7} 4 {at * 2 + 7}z"   # noqa: E731
    full, empty = ("".join(drawn(at) for at in those) for those in (range(grade), range(grade, 5)))
    return f'<svg class="crests" viewBox="0 0 50 18" aria-hidden="true">{f'<path class="on" d="{full}"/>' if full else ""}{f'<path d="{empty}"/>' if empty else ""}</svg>'


# What asks for care: the board of a console, and what a page wants to be read. Neither is an alarm.
DEEP = ('<svg class="deep-sign" viewBox="0 0 20 20" aria-hidden="true"><rect x="4.5" y="4.5" width="11" height="11" rx="2.5"/>'
        '<path d="M8 1.5v3M12 1.5v3M8 15.5v3M12 15.5v3M1.5 8h3M1.5 12h3M15.5 8h3M15.5 12h3"/></svg>')
# Two summits side by side: the way to compare.
BESIDE = '<svg viewBox="0 0 34 20" aria-hidden="true"><path d="M0 20 8.5 4 17 20Z M17 20 25.5 0 34 20Z"/></svg>'
NOTE = '<svg class="note-sign" viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="8"/><path d="M10 9v5M10 6v.1"/></svg>'


# ---- The top of a sheet: the homebrew's own camp, in the colour of its icon.

LAND = 306                  # where the tent stands, of 360


def ridge(rolls: random.Random, step: int, low: int, high: int) -> list:
    """The summits and the valleys of a line of mountains over the whole drawing, between `low` and `high`."""
    points, x, up = [], -step, True
    while x < 1440 + 2 * step:
        height = rolls.randint(*((low + high) // 2, high) if up else (low, (low + high) // 2))
        points.append((x, LAND - height))
        x, up = x + rolls.randint(step * 7 // 10, step * 13 // 10), not up
    return [(-200, 360), (-200, LAND - low), *points, (1640, 360)]


def path(points: list) -> str:
    return "M" + "L".join(f"{x} {y}" for x, y in points) + "Z"


def mountains(name: str) -> tuple:
    """What is drawn of one homebrew, always the same for the same name: its stars, its far mountains, its near ones, and the rest of the dice."""
    rolls = random.Random(name)
    stars = [(rolls.randint(0, 1440), rolls.randint(8, 190), rolls.choice((.8, 1, 1.4))) for _ in range(46)]
    return stars, ridge(rolls, 112, 70, 178), ridge(rolls, 88, 18, 74), rolls


def ridges(name: str) -> tuple:
    """Its two lines of mountains, to draw elsewhere than on its sheet."""
    _, far, near, _ = mountains(name)
    return path(far), path(near)


def land(name: str, bright: bool, category: str) -> str:
    """The mountains of one homebrew, always the same for the same name, and the thing of its category (motifs.py):
    lit when it is up to date."""
    stars, far, near, rolls = mountains(name)
    stars = "".join(f'<circle cx="{x}" cy="{y}" r="{r}"/>' for x, y, r in stars)
    pines = "".join(landscape.pine(x, height).replace("s-build-2", "l-tree").replace("s-build", "l-tree") for x, height in
                    ((774 - rolls.randint(0, 14), rolls.randint(46, 62)), (798, rolls.randint(28, 38)), (972 + rolls.randint(0, 16), rolls.randint(38, 56))))
    pines = f'<g transform="translate(0 {LAND - GROUND})">{pines}</g>'
    thing, light = motifs.MOTIFS[category]
    line = 'class="{}" stroke-linecap="round" stroke-linejoin="round"'
    camp = motifs.shapes(thing, 'class="l-camp"', line.format("l-camp-line"))
    # Unlit, what would shine stays there, as cold as the rest.
    camp += motifs.shapes(light, f'class="{"l-lit" if bright else "l-camp"}"', line.format("l-lit-line" if bright else "l-camp-line"))
    halo = f'<circle class="b-halo" cx="884" cy="{LAND - 26}" r="96" fill="url(#l-glow)"/>' if bright else ""
    return ('<svg class="land" viewBox="0 0 1440 360" preserveAspectRatio="xMidYMax slice" aria-hidden="true">'
            '<defs><radialGradient id="l-glow"><stop class="s-glow-in"/><stop class="s-glow-out" offset="1"/></radialGradient></defs>'
            f'<g class="l-stars">{stars}</g><path class="l-far" d="{path(far)}"/><path class="l-near" d="{path(near)}"/>{pines}{halo}'
            f'<g transform="{motifs.placed(884, LAND + 4, 2.8)}">{camp}</g>'
            f'<path class="l-ground" d="M-200 360V{LAND + 16}Q60 {LAND + 26} 330 {LAND + 14}T884 {LAND}T1640 {LAND + 22}V360Z"/></svg>')


def postcard(name: str) -> str:
    """The same homebrew's mountains, smaller, behind its picture on the home page: a few summits, a moon or a sun, no tent."""
    rolls = random.Random(f"{name} card")

    def line(step: int, low: int, high: int) -> str:
        points, x, up = [], 0, bool(rolls.randint(0, 1))
        while x < 720 + step:
            points.append((x, 320 - rolls.randint(*((low + high) // 2, high) if up else (low, (low + high) // 2))))
            x, up = x + rolls.randint(step * 7 // 10, step * 13 // 10), not up
        return path([(-60, 330), (-60, 320 - low), *points, (820, 330)])
    return ('<svg class="trove-land" viewBox="0 0 720 320" preserveAspectRatio="xMidYMax slice" aria-hidden="true">'
            f'<circle class="l-sun" cx="{rolls.randint(200, 520)}" cy="{rolls.randint(50, 110)}" r="{rolls.randint(18, 30)}"/>'
            f'<path class="l-far" d="{line(96, 90, 210)}"/><path class="l-near" d="{line(80, 24, 96)}"/></svg>')


# The five camps of the quality grade, from 1 to 5, each higher than the one before: where each stands.
CAMPS = ((34, 150), (102, 126), (170, 101), (238, 73), (310, 38))


def camps(grade: int = 0, counts: list | None = None, label: str = "", gone: bool = False) -> str:
    """One mountain, its five camps and their numbers. A sheet pitches a tent at its `grade`, a flag left on the summit
    above it; the page of the scale says how many are at each (`counts`); an archived sheet has a cold fire (`gone`)."""
    inside = ""
    if gone:
        inside = ('<ellipse class="pit" cx="170" cy="101" rx="20" ry="4"/><path class="log" d="M162 96l17 5M179 95l-17 6"/>'
                  '<g class="stone"><circle cx="156" cy="100" r="4"/><circle cx="166" cy="103" r="4"/><circle cx="177" cy="102" r="4"/><circle cx="185" cy="99" r="3"/></g>'
                  '<path class="smoke" d="M171 90c-5-10 7-16 0-28"/>')
    elif grade:
        x, y = CAMPS[grade - 1]
        flag = '<path class="pole" d="M310 38V16"/><path class="flag" d="M311 16l16 6-16 6z"/>' if grade < len(CAMPS) else ""
        inside = f'{flag}<path class="tent" d="M{x - 17} {y}L{x} {y - 24}L{x + 17} {y}z"/><path class="door" d="M{x - 6} {y}L{x} {y - 14}L{x + 6} {y}z"/>'
    numbers = "" if gone else "".join(f'<text class="camp{" on" if at == grade else ""}" x="{x}" y="{y + (34 if at == len(CAMPS) else 22)}">{at}</text>' for at, (x, y) in enumerate(CAMPS, 1))
    numbers += "".join(f'<text class="many" x="{x}" y="{y - 10}">{many}</text>' for (x, y), many in zip(CAMPS, counts or ()))
    said = f'role="img" aria-label="{label}"' if label else 'aria-hidden="true"'
    return (f'<svg class="camps" viewBox="0 0 350 190" {said}><path class="night" d="M0 0h350v190H0z"/>'
            '<path class="back" d="M0 118L48 84l44 28 58-46 56 38 56-52 38 32 50-26v132H0z"/>'
            '<path class="front" d="M0 162l34-12h34l34-24h34l34-25h34l34-28h34l38-35 40 24v128H0z"/>'
            '<path class="snow" d="M294 55l16-17 19 11-11-1-8 8-7-6z"/>'
            '<g class="star"><circle cx="52" cy="30" r="1.5"/><circle cx="120" cy="18" r="1"/><circle cx="196" cy="36" r="1.5"/><circle cx="90" cy="56" r="1"/></g>'
            f'{inside}{numbers}</svg>')


def clearing() -> str:
    """The night behind a visitor's own camp: camp.js pitches their tents in front."""
    stars, far, near, _ = mountains("bivouac")
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="{r}"/>' for x, y, r in stars)
    return (f'<svg class="clearing" viewBox="0 0 1440 360" preserveAspectRatio="xMidYMax slice" aria-hidden="true"><g class="k-stars">{dots}</g>'
            f'<path class="k-far" d="{path(far)}"/><path class="k-near" d="{path(near)}"/></svg>')


def card() -> str:
    """The visitor's own card, standing in that night like a stone: its label holds a small camp, lit while it is read."""
    return ('<svg class="card-drawn" viewBox="0 0 200 236" aria-hidden="true">'
            '<path class="d-pine" d="M22 226v-14H6l12-18h-8l12-18 12 18h-8l12 18H26v14zM176 226v-10h-12l9-14h-6l10-15 10 15h-6l9 14h-10v10z"/>'
            '<path class="d-body" d="M62 18h62a10 10 0 0 1 7.5 3.400l9 10.200a10 10 0 0 1 2.5 6.600V68l9 9v13l-9 8v130H48V32a14 14 0 0 1 14-14Z"/>'
            '<path class="d-metal" d="M62 30h7v26h-7zM75 30h7v26h-7zM88 30h7v26h-7zM101 30h7v26h-7zM114 30h7v26h-7z"/>'
            '<clipPath id="d-label"><rect x="60" y="106" width="71" height="96" rx="10"/></clipPath><g clip-path="url(#d-label)">'
            '<path class="d-sky" d="M60 106h71v96H60z"/><g class="d-star"><circle cx="74" cy="120" r="1.200"/><circle cx="92" cy="128" r="1"/><circle cx="118" cy="118" r="1.300"/><circle cx="106" cy="137" r=".9"/></g>'
            '<path class="d-far" d="M60 168l18-24 13 15 15-21 25 30v34H60z"/><path class="d-near" d="M60 180l16-11 18 10 17-13 20 13v23H60z"/>'
            '<circle class="d-halo" cx="95" cy="184" r="22"/><path class="d-tent" d="M75 192Q88 182 95 162Q102 182 115 192Z"/><path class="d-light" d="M90 192Q94 184 95 172Q96 184 100 192Z"/>'
            '<path class="d-ground" d="M60 191h71v11H60z"/></g></svg>')


def signpost(label: str) -> str:
    """The post at a fork in the path, its boards holding endings: formats.js writes on the first one what was asked, and lights the lantern."""
    boards = (("M70 66h118l18 17-18 17H70z", 78, 90, ".nro"), ("M54 114h112v32H54l-16-16z", 60, 136, ".cia"), ("M70 160h98l16 15-16 15H70z", 78, 181, ".vpk"), ("M62 204h90v28H62l-14-14z", 68, 224, ".pkg"))
    drawn = "".join(f'<path class="s-board{" s-first" if not at else ""}" d="{shape}"/><text x="{x}" y="{y}">{ending}</text>' for at, (shape, x, y, ending) in enumerate(boards))
    return (f'<svg class="signpost" viewBox="0 0 260 330" role="img" aria-label="{label}">'
            '<path class="s-pine" d="M222 316v-16h-20l15-22h-10l15-23 15 23h-10l15 22h-20v16z"/><path class="s-pine" d="M16 316v-10H4l9-14H7l9-14 9 14h-6l9 14H20v10z"/>'
            '<circle class="s-halo" cx="112" cy="36" r="34"/><path class="s-post" d="M106 48h12v270h-12z"/>'
            '<path class="s-frame" d="M102 48h20v5h-20zM103 22h18l-4-7h-10zM111 7h2v8h-2z"/><path class="s-lamp" d="M104 24h16v22h-16z"/>'
            f'{drawn}<path class="s-stone" d="M88 322q4-14 18-12 4-8 14-3 14-1 16 15z"/></svg>')


# ---- What a homebrew can reach, drawn on a console.

_THIN = 'fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"'
# In the screen, two rows of three; round the console, where the thing is.
REACH = {
    "titles": f'<path {_THIN} d="M170 98h24v24h-24zM176 128h12"/>',
    "programs": f'<path {_THIN} d="M226 96h28v20h-28zM226 102h28M234 126h20v-14"/>',
    "accounts": f'<circle {_THIN} cx="298" cy="103" r="7"/><path {_THIN} d="M285 126c1-12 25-12 26 0"/>',
    "activity": f'<circle {_THIN} cx="182" cy="172" r="13"/><path {_THIN} d="M182 164v8l6 4"/>',
    "capture": f'<path {_THIN} d="M225 163h7l4-5h9l4 5h7v21h-31z"/><circle {_THIN} cx="240.5" cy="173" r="5"/>',
    "clocks": f'<path {_THIN} d="M285 181a14 14 0 1 1 26 0M298 175l6-8"/>',
    "brightness": f'<rect {_THIN} x="128" y="66" width="224" height="148" rx="9"/>',
    "network": f'<path {_THIN} d="M210 26a42 42 0 0 1 60 0M222 37a26 26 0 0 1 36 0"/><circle cx="240" cy="46" r="3.5" fill="currentColor"/>',
    "nearby": f'<path {_THIN} d="M28 116a34 34 0 0 0 0 48M14 104a52 52 0 0 0 0 72"/>',
    "controllers": ('<path class="r-fill" fill="currentColor" d="M112 58H82a34 34 0 0 0-34 34v96a34 34 0 0 0 34 34h30zM368 58h30a34 34 0 0 1 34 34v96a34 34 0 0 1-34 34h-30z"/>'
                    f'<circle {_THIN} cx="81" cy="100" r="12"/><circle {_THIN} cx="399" cy="164" r="12"/>'
                    '<g fill="currentColor"><circle cx="81" cy="148" r="4"/><circle cx="81" cy="172" r="4"/><circle cx="69" cy="160" r="4"/><circle cx="93" cy="160" r="4"/>'
                    '<circle cx="399" cy="88" r="4"/><circle cx="399" cy="112" r="4"/><circle cx="387" cy="100" r="4"/><circle cx="411" cy="100" r="4"/></g>'),
    "power": f'<path {_THIN} d="M140 46h26"/><path {_THIN} d="M147 23a8.5 8.5 0 1 0 12 0M153 17v10"/>',
    "nfc": f'<path {_THIN} d="M452 152a18 18 0 0 1 0 24M463 144a32 32 0 0 1 0 40"/>',
    "usb": f'<path {_THIN} d="M226 234h28M240 234v32M240 252l-10-7v-4M240 258l10-7v-4"/><circle cx="240" cy="268" r="4" fill="currentColor"/>',
    "card": f'<path {_THIN} d="M322 234v28a5 5 0 0 0 5 5h20a5 5 0 0 0 5-5v-28M329 243v7M337 243v7M345 243v7"/>',
}


def console(reached: set, label: str) -> str:
    """A console whose lit parts are those of `reached`. Not any maker's: two grips, a screen."""
    parts = "".join(f'<g class="r r-{key}{" on" if key in reached else ""}">{REACH[key]}</g>' for key in REACH)
    return (f'<svg class="reach" viewBox="0 0 480 280" role="img" aria-label="{label}">'
            '<path class="r-body" d="M82 54h316a38 38 0 0 1 38 38v96a38 38 0 0 1-38 38H82a38 38 0 0 1-38-38V92a38 38 0 0 1 38-38Z"/>'
            f'<rect class="r-screen" x="128" y="66" width="224" height="148" rx="9"/>{parts}</svg>')


# ---- The tiles: one drawing a category, ours, since a homebrew's icon is its author's.

_LINE = 'fill="none" stroke="currentColor" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"'
TILES = {
    "controllers": f'<path {_LINE} d="M19 19h18c6 0 9 7 9 14 0 7-6 7-9 2l-2-3H21l-2 3c-3 5-9 5-9-2 0-7 3-14 9-14Z"/><path {_LINE} d="M20 23.5v5M17.5 26h5M34.5 26h.1"/>',
    "emulators": f'<path {_LINE} d="M17 9h22v38H17z"/><path {_LINE} d="M23 15h10v9H23zM23 34h6M26 31v6M34.5 34h.1"/>',
    "files": f'<path {_LINE} d="M10 41V16h12l4 5h20v20Z"/><path {_LINE} d="M10 27h36"/>',
    "games": f'<path {_LINE} d="M14 12h28v28H14z"/><path fill="currentColor" d="M24 19.5v13l11-6.5z"/><path {_LINE} d="M20 46h16"/>',
    "launchers": f'<path {_LINE} d="M12 12h12v12H12zM32 12h12v12H32zM12 32h12v12H12z"/><path {_LINE} d="M38 32v12M32 38h12"/>',
    "media": f'<path {_LINE} d="M22 39V17l20-5v22"/><circle cx="17.5" cy="39" r="4.5" fill="currentColor"/><circle cx="37.5" cy="34" r="4.5" fill="currentColor"/>',
    "mods": f'<path {_LINE} d="M12 22h7c-3-9 9-9 6 0h9v8c9-3 9 9 0 6v8H12z"/>',
    "network": f'<path {_LINE} d="M12 24a23 23 0 0 1 32 0M18 31a14 14 0 0 1 20 0"/><circle cx="28" cy="39" r="3.5" fill="currentColor"/>',
    "overlays": f'<path {_LINE} d="M10 36V12h28"/><path {_LINE} d="M18 20h28v24H18z"/><path {_LINE} d="M25 29h14M25 36h8"/>',
    "saves": f'<path {_LINE} d="M28 11v20m-9-8 9 9 9-9M13 43h30"/>',
    "stores": f'<path {_LINE} d="M12 24v20h32V24M10 23l4-11h28l4 11c0 5-9 5-9 0 0 5-9 5-9 0 0 5-9 5-9 0 0 5-9 5-9 0Z"/>',
    "streaming": f'<path {_LINE} d="M10 13h36v24H10zM20 45h16"/><path fill="currentColor" d="M25 19.5v11l9-5.5z"/>',
    "system": f'<path {_LINE} d="M10 18h14M34 18h12M10 38h8M28 38h18"/><circle {_LINE} cx="29" cy="18" r="5"/><circle {_LINE} cx="23" cy="38" r="5"/>',
    "themes": f'<path {_LINE} d="M28 10c-10 0-18 8-18 18s8 18 18 18c5 0 3-5 2-8 0-4 3-5 6-5 6 0 10-2 10-7 0-9-8-16-18-16Z"/><path {_LINE} d="M20 25h.1M27 18.5h.1M36 22h.1"/>',
}


def tile(category: str, css: str = "") -> str:
    drawing = TILES.get(category, TILES["system"])
    return f'<svg class="tile c-{category}{" " + css if css else ""}" viewBox="0 0 56 56" aria-hidden="true">{drawing}</svg>'


# ---- The stand-ins: a homebrew without an icon gets a small camp of its category, a picture of its own that its frame
# shows (.tile.standin in site.css, which adds the stitched edge and the initial). Flat, day and night.

# The hue of each category, the one of its .c-<category> in site.css.
HUES = {"controllers": 300, "emulators": 275, "files": 85, "games": 20, "launchers": 200, "media": 340, "mods": 145,
        "network": 230, "overlays": 185, "saves": 165, "stores": 55, "streaming": 320, "system": 250, "themes": 35}

def _pine(x: float, y: float, height: float) -> str:
    return (f'<path class="near" d="M{x} {y - height}l{height * .32:.1f} {height * .5:.1f}h{-height * .12:.1f}l{height * .2:.1f} {height * .42:.1f}'
            f'h{-height * .8:.1f}l{height * .2:.1f} {-height * .42:.1f}h{-height * .12:.1f}Z"/>')


def standin(category: str) -> str:
    """The stand-in of a category, an SVG file that follows the visitor's light or dark, with the category's thing in
    it (motifs.py)."""
    thing, light = motifs.MOTIFS.get(category, motifs.MOTIFS["system"])
    hue = HUES.get(category, HUES["system"])

    def colours(sky: float, chroma: float, far: float, near: float, ink: float, lit: str, orb: str) -> str:
        return (f".sk{{fill:oklch({sky} {chroma} {hue})}}.far{{fill:oklch({far} .07 {hue})}}.near{{fill:oklch({near} .075 {hue})}}"
                f".i{{fill:oklch({ink} .07 {hue})}}.s{{stroke:oklch({ink} .07 {hue})}}.l{{fill:{lit}}}.sl{{stroke:{lit}}}.orb{{fill:{orb}}}")

    stars = "".join(f'<circle cx="{x}" cy="{y}" r=".8"/>' for x, y in ((9, 10), (19, 6), (36, 9), (49, 23), (8, 24)))
    style = (f"{colours(.86, .065, .76, .60, .30, '#fff0b8', '#fff6cf')}.stars{{display:none}}.s,.sl{{fill:none;stroke-linecap:round;stroke-linejoin:round}}"
             f"@media (prefers-color-scheme:dark){{{colours(.30, .055, .38, .21, .80, '#ffc86a', '#e8eef7')}.stars{{display:inline;fill:#e8eef7}}}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 56 56" width="112" height="112"><style>{style}</style>'
            f'<path class="sk" d="M0 0h56v56H0z"/><g class="stars">{stars}</g><circle class="orb" cx="45" cy="11" r="4.500"/>'
            '<path class="far" d="M0 36l13-13 9 8 12-12 22 19v18H0z"/><path class="near" d="M0 43q28-7 56 0v13H0z"/>'
            f'{_pine(7, 45, 15)}{_pine(50, 44, 12)}'
            f'<g transform="{motifs.placed(25, 44, .9)}">{motifs.shapes(thing, 'class="i"', 'class="s"')}{motifs.shapes(light, 'class="l"', 'class="sl"')}</g></svg>')


def lost() -> str:
    """The place of a page that is not there: a signpost whose arms point nowhere, and a tent with nobody in it."""
    x = 690
    post = (f'<path class="s-build" d="M{x - 4} {GROUND - 132}h8v132h-8z"/><path class="s-build" d="M{x - 62} {GROUND - 122}h104l16 13l-16 13h-104z"/>'
            f'<path class="s-build-2" d="M{x + 56} {GROUND - 86}h-92l-15 12l15 12h92z"/>')
    pines = "".join(landscape.pine(at, height) for at, height in ((486, 96), (524, 138), (566, 82), (962, 110), (1004, 76)))
    return pines + post + tent(842, 112, 74, "dark")
