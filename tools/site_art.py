"""What the site draws: the camp of its home page, a homebrew's tent, and the
tile that stands for its category (docs of the look: boreale-site's design.md).

Flat shapes, coloured by the classes of boreale-site's landscape.css and of
site/assets/site.css, so that they follow the visitor's theme.
"""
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


def answer(status: str) -> str:
    """The drawing over a sheet's answer: one tent by the water, lit when its homebrew is up to date."""
    lit = status == "up-to-date"
    light = ('<circle class="b-halo" cx="200" cy="96" r="92" fill="url(#b-glow)"/>' if lit else "")
    window = '<path class="s-window" d="M186 118Q197 92 200 66Q203 92 214 118Z"/>' if lit else ""
    here = (f'<path class="s-build-2" d="M138 118Q184 84 200 40Q216 84 262 118Z"/><path class="s-build" d="M198.6 30h2.8v14h-2.8z"/>{window}')
    return ('<svg class="b-answer" viewBox="0 0 400 160" preserveAspectRatio="xMidYMax slice" aria-hidden="true">'
            '<defs><radialGradient id="b-glow"><stop class="s-glow-in"/><stop class="s-glow-out" offset="1"/></radialGradient></defs>'
            '<path class="b-far" d="M-200 118V84L-120 60L-60 82L10 48L62 78L96 66L150 96L236 62L276 82L330 40L392 80L460 56L600 96V118Z"/>'
            '<path class="b-near" d="M-200 118V100Q-60 78 60 102T300 98T600 92V118Z"/>'
            f'{light}<path class="b-lake" d="M-200 118H600V160H-200Z"/>'
            f'<g class="b-mirror" transform="matrix(1 0 0 -.5 0 180)">{here}</g>'
            f'{here}<path class="s-land" d="M70 121Q110 114 150 116H260Q300 114 336 121Q200 128 70 121Z"/></svg>')


# ---- The tiles: one drawing a category, ours, since a homebrew's icon is its author's.

_LINE = 'fill="none" stroke="currentColor" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"'
TILES = {
    "controllers": f'<path {_LINE} d="M19 19h18c6 0 9 7 9 14 0 7-6 7-9 2l-2-3H21l-2 3c-3 5-9 5-9-2 0-7 3-14 9-14Z"/><path {_LINE} d="M20 23.5v5M17.5 26h5M34.5 26h.1"/>',
    "emulators": f'<path {_LINE} d="M17 9h22v38H17z"/><path {_LINE} d="M23 15h10v9H23zM23 34h6M26 31v6M34.500 34h.1"/>',
    "files": f'<path {_LINE} d="M10 41V16h12l4 5h20v20Z"/><path {_LINE} d="M10 27h36"/>',
    "games": f'<path {_LINE} d="M14 12h28v28H14z"/><path fill="currentColor" d="M24 19.500v13l11-6.500z"/><path {_LINE} d="M20 46h16"/>',
    "launchers": f'<path {_LINE} d="M12 12h12v12H12zM32 12h12v12H32zM12 32h12v12H12z"/><path {_LINE} d="M38 32v12M32 38h12"/>',
    "media": f'<path {_LINE} d="M22 39V17l20-5v22"/><circle cx="17.500" cy="39" r="4.500" fill="currentColor"/><circle cx="37.500" cy="34" r="4.500" fill="currentColor"/>',
    "mods": f'<path {_LINE} d="M12 22h7c-3-9 9-9 6 0h9v8c9-3 9 9 0 6v8H12z"/>',
    "network": f'<path {_LINE} d="M12 24a23 23 0 0 1 32 0M18 31a14 14 0 0 1 20 0"/><circle cx="28" cy="39" r="3.500" fill="currentColor"/>',
    "overlays": f'<path {_LINE} d="M10 36V12h28"/><path {_LINE} d="M18 20h28v24H18z"/><path {_LINE} d="M25 29h14M25 36h8"/>',
    "saves": f'<path {_LINE} d="M28 11v20m-9-8 9 9 9-9M13 43h30"/>',
    "stores": f'<path {_LINE} d="M12 24v20h32V24M10 23l4-11h28l4 11c0 5-9 5-9 0 0 5-9 5-9 0 0 5-9 5-9 0 0 5-9 5-9 0Z"/>',
    "streaming": f'<path {_LINE} d="M10 13h36v24H10zM20 45h16"/><path fill="currentColor" d="M25 19.500v11l9-5.500z"/>',
    "system": f'<path {_LINE} d="M10 18h14M34 18h12M10 38h8M28 38h18"/><circle {_LINE} cx="29" cy="18" r="5"/><circle {_LINE} cx="23" cy="38" r="5"/>',
    "themes": f'<path {_LINE} d="M28 10c-10 0-18 8-18 18s8 18 18 18c5 0 3-5 2-8 0-4 3-5 6-5 6 0 10-2 10-7 0-9-8-16-18-16Z"/><path {_LINE} d="M20 25h.1M27 18.500h.1M36 22h.1"/>',
}


def tile(category: str, css: str = "") -> str:
    drawing = TILES.get(category, TILES["system"])
    return f'<svg class="tile c-{category}{" " + css if css else ""}" viewBox="0 0 56 56" aria-hidden="true">{drawing}</svg>'
