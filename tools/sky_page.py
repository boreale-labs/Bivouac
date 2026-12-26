"""The sky (site/README.md, "The sky"): every homebrew of a device is a star, and each need a constellation. The page has its
frame and its words; site/assets/sky.js draws it from what the search already reads. The lists hold the same homebrews for
who does not see the canvas, or has no script."""
import devices
from boreale_site import attribute
from site_parts import CONSOLES, on

WORDS = {"count": "found", "list": "sky_list", "sheet": "sky_sheet", "before": "sky_before", "next": "sky_next", "close": "s_close", "by": "by", "left": "rel_left"}
LAND = ('<svg class="sky-land" viewBox="0 0 1200 120" preserveAspectRatio="xMidYMax slice" aria-hidden="true">'
        '<path class="far" d="M0 120V74L70 52 132 70 214 34 292 66 360 48 430 72 512 30 596 68 660 54 730 76 806 26 884 64 940 50 1010 72 1088 38 1150 62 1200 48V120Z"/>'
        '<path class="near" d="M0 120V96L90 84 190 100 300 86 420 102 540 92 640 100 760 94 880 102 990 88 1100 100 1200 90V120Z"/>'
        '<path class="tent" d="M566 101Q590 88 600 64h2.400Q612 88 636 101Z"/><path class="light" d="M590 101Q599 88 601.200 74 603.400 88 612 101Z"/></svg>')


def page(index: dict, language: str, catalog: dict, home: str) -> dict:
    """What the page has before anything is drawn."""
    there = [(key, name) for key, name in CONSOLES.items() if on(index["apps"], key)]
    choice = "".join(f'<label><input type="radio" name="console" value="{key}"{"" if key else " checked"}><span>{devices.drawn(key or "all")}{name}</span></label>'
                     for key, name in [("", catalog["console_all"]), *there])
    words = "".join(f' data-{name}="{attribute(catalog[key])}"' for name, key in WORDS.items())
    label = attribute(catalog["sky_label"].replace("{n}", str(len(index["apps"]))))
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["sky_title"]}</h1>\n    <p class="lede">{catalog["sky_lede"]}</p>\n  </section>',
        "drawings": devices.symbols("all"), "choice": choice, "words": words, "sky_label": label, "land": LAND,
        "lists": "".join(f'<a href="{home}apps/{key}/"><span>{devices.drawn(key)}{name}</span></a>' for key, name in there),
    }


# The banner that leads there, from the catalogue: a few constellations over the same land.
BANNER = ('<svg viewBox="0 0 600 220" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><path class="lines" d="M96 92 132 60 168 92 154 138 110 138ZM250 40 300 74 292 128 232 132 214 78ZM396 118 430 62 478 50 516 88M430 62 452 130"/>'
          '<path class="dust" d="M40 40h2v2h-2zM70 150h2v2h-2zM186 34h2v2h-2zM196 160h2v2h-2zM340 36h2v2h-2zM352 100h2v2h-2zM372 160h2v2h-2zM550 40h2v2h-2zM566 128h2v2h-2zM500 150h2v2h-2zM18 104h2v2h-2zM262 96h2v2h-2zM136 108h2v2h-2zM334 142h2v2h-2zM410 28h2v2h-2z"/>'
          + "".join(f'<circle class="glow" cx="{x}" cy="{y}" r="{r * 3.4}"/><circle class="star" cx="{x}" cy="{y}" r="{r}"/>' for x, y, r in
                    ((96, 92, 2.4), (132, 60, 4), (168, 92, 2.6), (154, 138, 2), (110, 138, 2.8), (250, 40, 3), (300, 74, 2.2), (292, 128, 4.2), (232, 132, 2.2), (214, 78, 2.6), (396, 118, 3), (430, 62, 4.4), (478, 50, 2.4), (516, 88, 3), (452, 130, 2.2)))
          + '</svg>')


def banner(catalog: dict, home: str) -> str:
    return f'<a class="to-sky" href="{home}sky/">{BANNER}<strong>{catalog["sky_title"]}</strong><span>{catalog["sky_invite"]}</span></a>'
