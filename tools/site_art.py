"""What the site draws: the camp of its home page, a homebrew's tent, and the
tile that stands for its category (docs of the look: boreale-site's design.md).

Flat shapes, coloured by the classes of boreale-site's landscape.css and of
site/assets/site.css, so that they follow the visitor's theme.
"""
import random

from boreale_site import landscape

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


# ---- A level: a mountain in three slopes, filled up to the one reached. A grade: five crests, filled up to it.

def peak(level: int) -> str:
    """`level` 0 to 3: none filled is the valley."""
    slopes = ("M1 28L7 19.8L14 21.8L20 19.6L27 21.8L33.4 19.8L39 28Z", "M8.3 18L13 11.6L17 13.4L21 11.6L24.8 13.2L28 11L32.2 18L27 19.8L20 17.6L14 19.8Z",
              "M14.2 9.9L19.6 2L25 10.4L24.6 11.2L21 9.6L17 11.4Z")
    drawn = "".join(f'<path{" class=\"on\"" if at < level else ""} d="{slope}"/>' for at, slope in enumerate(slopes))
    return f'<svg class="peak" viewBox="0 0 40 30" aria-hidden="true">{drawn}</svg>'


def climb() -> str:
    """The four levels on one mountain: its slopes k-1 to k-3, a tent at each stop of the trail (t-0 to t-3), and the flag at the top.
    The page lights it up to the level that is open (site.css)."""
    tent = lambda at, x, y: (f'<path class="k-tent" d="M{x - 24} {y}Q{x - 8} {y - 17} {x} {y - 40}Q{x + 8} {y - 17} {x + 24} {y}Z"/>'   # noqa: E731
                             f'<path class="k-light t-{at}" d="M{x - 8} {y}Q{x - 2} {y - 14} {x} {y - 28}Q{x + 2} {y - 14} {x + 8} {y}Z"/>')
    stars = "".join(f'<circle class="k-star" cx="{x}" cy="{y}" r="{r}"/>' for x, y, r in
                    ((60, 60, 2), (142, 118, 1.5), (208, 44, 2), (300, 92, 1.5), (356, 36, 1.5), (560, 40, 2), (640, 104, 1.5), (716, 58, 2), (764, 142, 1.5), (92, 190, 1.5)))
    pines = "".join(landscape.pine(x, height) for x, height in ((76, 74), (112, 108), (150, 82), (664, 96), (700, 126), (738, 88)))
    return ('<svg viewBox="0 0 800 560" aria-hidden="true">' + stars
            + '<path class="k-far" d="M-10 480V330L70 262L128 304L214 214L296 300L520 280L610 196L690 268L742 226L810 296V480Z"/>'
            '<path class="k-1" d="M-10 500L40 452L110 404L164 384L222 300L276 322L330 292L388 326L446 296L506 328L566 298L622 324L684 306L728 380L776 408L830 470V500Z"/>'
            '<path class="k-2" d="M222 300L270 282L318 204L356 186L392 206L424 184L458 212L494 188L522 204L548 180L590 206L632 276L684 306L622 324L566 298L506 328L446 296L388 326L330 292L276 322Z"/>'
            '<path class="k-3" d="M356 186L392 128L418 112L452 58L482 104L512 118L548 180L522 204L494 188L458 212L424 184L392 206Z"/>'
            '<path class="k-shade" d="M452 58L482 104L512 118L548 180L590 206L632 276L684 306L728 380L776 408L830 470V500H560L520 408L546 336L486 256L500 178L462 128Z"/>'
            '<path class="k-pole" d="M452 60V22"/><path class="k-flag" d="M453 22l30 9l-30 10z"/>'
            '<path class="k-trail" d="M262 520C330 486 470 476 548 452S640 404 566 372S372 344 352 296S420 262 468 240S496 176 474 142S456 96 452 66"/>'
            '<path class="k-ground" d="M-10 570V478Q120 452 300 476T620 470T810 462V570Z"/>'
            + tent(3, 470, 150) + tent(2, 356, 280) + tent(1, 580, 380) + tent(0, 262, 522) + pines + "</svg>")


def crests(grade: int) -> str:
    """`grade` 0 to 5: each crest is higher than the one before; the full ones differ from the empty ones without their colour."""
    drawn = lambda at: f"M{at * 10 + 1} 17l4-{at * 2 + 7} 4 {at * 2 + 7}z"   # noqa: E731
    full, empty = ("".join(drawn(at) for at in those) for those in (range(grade), range(grade, 5)))
    return f'<svg class="crests" viewBox="0 0 50 18" aria-hidden="true">{f'<path class="on" d="{full}"/>' if full else ""}{f'<path d="{empty}"/>' if empty else ""}</svg>'


# What asks for care: the board of a console, and what a page wants to be read. Neither is an alarm.
DEEP = ('<svg class="deep-sign" viewBox="0 0 20 20" aria-hidden="true"><rect x="4.5" y="4.5" width="11" height="11" rx="2.5"/>'
        '<path d="M8 1.5v3M12 1.5v3M8 15.5v3M12 15.5v3M1.5 8h3M1.5 12h3M15.5 8h3M15.5 12h3"/></svg>')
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


def land(name: str, bright: bool) -> str:
    """The mountains of one homebrew, always the same for the same name, and its tent: lit when it is up to date."""
    stars, far, near, rolls = mountains(name)
    stars = "".join(f'<circle cx="{x}" cy="{y}" r="{r}"/>' for x, y, r in stars)
    pines = "".join(landscape.pine(x, height).replace("s-build-2", "l-tree").replace("s-build", "l-tree") for x, height in
                    ((774 - rolls.randint(0, 14), rolls.randint(46, 62)), (798, rolls.randint(28, 38)), (972 + rolls.randint(0, 16), rolls.randint(38, 56))))
    pines = f'<g transform="translate(0 {LAND - GROUND})">{pines}</g>'
    light = (f'<circle class="b-halo" cx="884" cy="{LAND - 26}" r="96" fill="url(#l-glow)"/>', f'<path class="s-window" d="M871 {LAND}Q881 {LAND - 26} 884 {LAND - 50}Q887 {LAND - 26} 897 {LAND}Z"/>') if bright else ("", "")
    return ('<svg class="land" viewBox="0 0 1440 360" preserveAspectRatio="xMidYMax slice" aria-hidden="true">'
            '<defs><radialGradient id="l-glow"><stop class="s-glow-in"/><stop class="s-glow-out" offset="1"/></radialGradient></defs>'
            f'<g class="l-stars">{stars}</g><path class="l-far" d="{path(far)}"/><path class="l-near" d="{path(near)}"/>{pines}{light[0]}'
            f'<path class="l-tent" d="M832 {LAND + 4}Q868 {LAND - 28} 884 {LAND - 66}Q900 {LAND - 28} 936 {LAND + 4}Z"/>'
            f'<path class="l-tree" d="M882.800 {LAND - 74}h2.400v11h-2.400z"/>{light[1]}'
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


def shared(*parts: str) -> tuple:
    """The parts of a page that repeats the categories' tiles, each drawing in it once: (the drawings, *the parts)."""
    met = [name for name in TILES if any(tile(name).split(">", 1)[1] in part for part in parts)]
    done = []
    for part in parts:
        for name in met:
            part = part.replace(f"{TILES[name]}</svg>", f'<use href="#tile-{name}"/></svg>')
        done.append(part)
    symbols = "".join(f'<symbol id="tile-{name}" viewBox="0 0 56 56">{TILES[name]}</symbol>' for name in met)
    return (f'<svg class="defs" width="0" height="0" aria-hidden="true"><defs>{symbols}</defs></svg>' if met else "", *done)


def lost() -> str:
    """The place of a page that is not there: a signpost whose arms point nowhere, and a tent with nobody in it."""
    x = 690
    post = (f'<path class="s-build" d="M{x - 4} {GROUND - 132}h8v132h-8z"/><path class="s-build" d="M{x - 62} {GROUND - 122}h104l16 13l-16 13h-104z"/>'
            f'<path class="s-build-2" d="M{x + 56} {GROUND - 86}h-92l-15 12l15 12h92z"/>')
    pines = "".join(landscape.pine(at, height) for at, height in ((486, 96), (524, 138), (566, 82), (962, 110), (1004, 76)))
    return pines + post + tent(842, 112, 74, "dark")
