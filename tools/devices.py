"""The devices, drawn: a flat silhouette each, ours, with no maker's mark, for the choice of a
console and the catalogue (site/README.md, "The devices"). All stand on one shelf, y=40 of 64 by
42, at a like size: what tells them apart is their shape. Their colours are variables, so that a
page lights the screen of the one chosen (.dv in site/assets/site.css).
"""
from boreale_site import attribute
from site_parts import CONSOLES, by_popularity, number, on, site_root, text, tile

BODY, SCREEN, PART = 'fill="var(--dv-body)"', 'fill="var(--dv-screen)"', 'fill="var(--dv-part)"'
# The grips, the feet, the back: a second plane, behind.
BACK = 'fill="var(--dv-back)"'


def sticks(*at) -> str:
    return "".join(f'<circle {PART} cx="{x}" cy="{y}" r="{r}"/>' for x, y, r in at)


DRAWN = {
    "switch": f'<path {BACK} d="M14 13H11a7 7 0 0 0-7 7v13a7 7 0 0 0 7 7h3zM50 13h3a7 7 0 0 1 7 7v13a7 7 0 0 1-7 7h-3z"/><path {BODY} d="M14 13h36v27H14z"/><path {SCREEN} d="M17 16h30v21H17z"/>'
              + sticks((9, 21, 2.4), (9, 31, 1.5), (55, 31, 2.4), (55, 21, 1.5)),
    "switch2": f'<path {BACK} d="M9 9H7a5 5 0 0 0-5 5v21a5 5 0 0 0 5 5h2zM55 9h2a5 5 0 0 1 5 5v21a5 5 0 0 1-5 5h-2z"/><path {BODY} d="M10 9h44v31H10z"/><path {SCREEN} d="M12.5 11.500h39v26h-39z"/>'
               + sticks((5.7, 18, 2), (5.7, 29, 1.3), (58.3, 29, 2), (58.3, 18, 1.3)),
    "n3ds": f'<path {BODY} d="M12 4h40a3 3 0 0 1 3 3v15H9V7a3 3 0 0 1 3-3Z"/><path {SCREEN} d="M15 7h34v12H15z"/><path {BACK} d="M9 23h46v14a3 3 0 0 1-3 3H12a3 3 0 0 1-3-3z"/><path {SCREEN} d="M21 25.500h22v12H21z"/>'
            + sticks((15, 29, 2.6), (15, 35, 1.4), (49, 30, 1.8), (49, 35, 1.2)),
    "nds": f'<path {BODY} d="M16 3h32a3 3 0 0 1 3 3v15H13V6a3 3 0 0 1 3-3Z"/><path {SCREEN} d="M22 5.500h20v13H22z"/><path {BACK} d="M13 22.500h38V37a3 3 0 0 1-3 3H16a3 3 0 0 1-3-3z"/><path {SCREEN} d="M22 25h20v12.500H22z"/>'
           f'<path {PART} d="M16.7 27h1.600v1.700H20v1.600h-1.700V32h-1.600v-1.700H15v-1.600h1.700z"/>' + sticks((46.5, 27.7, 1.1), (46.5, 31.5, 1.1)),
    "wiiu": f'<path {BODY} d="M10 12h44c5 0 7 4 7 9l-1 13c-.4 4-3 6-6 6H10c-3 0-5.6-2-6-6L3 21c0-5 2-9 7-9Z"/><path {SCREEN} d="M16 16h32v18H16z"/>' + sticks((9.5, 19, 2.5), (54.5, 19, 2.5), (9.5, 28, 1.7), (54.5, 28, 1.7))
            + f'<path {PART} d="M29 36.500h6v1.500h-6z"/>',
    "wii": f'<path {BACK} d="M17 36h22l3 4H14z"/><path {BODY} d="M21 4h14v33H21z"/><path {SCREEN} d="M23.8 7.500h2v20h-2z"/><path {PART} d="M29 30h3v3h-3z"/>'
           f'<path {BODY} d="M46 15h7a1.5 1.5 0 0 1 1.5 1.500V38a2 2 0 0 1-2 2h-6a2 2 0 0 1-2-2V16.500A1.5 1.5 0 0 1 46 15Z"/><path {PART} d="M48.8 18h1.400v1.500h1.500v1.400h-1.500v1.500h-1.400v-1.500h-1.500v-1.400h1.500z"/>' + sticks((49.5, 27, 1.5), (49.5, 34, 1)),
    "gamecube": f'<path {BACK} d="M25 10V5h14v5h-3V8h-8v2z"/><path {BODY} d="M17 10h30v30H17z"/><path {SCREEN} d="M20.500 13h23v2h-23z"/><path {PART} d="M21 24h9.500v2H21zM33.500 24H43v2h-9.500z"/>'
                + sticks((23, 33, 1.9), (29, 33, 1.9), (35, 33, 1.9), (41, 33, 1.9)),
    "ps2": f'<path {BACK} d="M10 20h44v9H10z"/><path {BODY} d="M4 28h56v12H4z"/><path {SCREEN} d="M9 31.500h23v2.500H9z"/><path {PART} d="M36 31.500h9v1.300h-9zM36 34.500h9v1.300h-9zM14 22.500h36v1.300H14zM14 25h36v1.300H14z"/>' + sticks((51, 33.5, 1.3), (55.5, 33.5, 1.3)),
    "ps3": f'<path {BACK} d="M6 34h52v6H6z"/><path {BODY} d="M4 33c0-9 11-15 29-15 17 0 27 4 27 11v5H4z"/><path {SCREEN} d="M12 30h27v1.800H12z"/>' + sticks((52, 30.5, 1.5)),
    "ps4": f'<path {BACK} d="M8 30h50l-3 10H5z"/><path {BODY} d="M11 20h50l-3 10H8z"/><path {SCREEN} d="M29.5 20h2.200l-3 10h-2.200z"/><path {PART} d="M36 25h16l-.4 1.400h-16z"/>',
    "ps5": f'<path {PART} d="M26 6h12v32H26z"/><path {BODY} d="M19 3c5 1 8 4 8 9v27h-6c-2 0-3-1-3-3zM45 3c-5 1-8 4-8 9v27h6c2 0 3-1 3-3z"/><path {SCREEN} d="M27.5 8h1.500v28h-1.500zM35 8h1.500v28H35z"/><path {BACK} d="M18 38h28v2H18z"/>',
    "psp": f'<path {BODY} d="M15 14h34c8 0 12 6 12 13s-4 13-12 13H15C7 40 3 34 3 27s4-13 12-13Z"/><path {SCREEN} d="M15 17.500h34v18H15z"/>' + sticks((9, 32.5, 1.9), (54.7, 23, 1.2), (54.7, 30, 1.2), (57.5, 26.5, 1.2), (52, 26.5, 1.2))
           + f'<path {PART} d="M8.2 20.500h1.600v2.200H12v1.600H9.800v2.200H8.200v-2.200H6v-1.600h2.200z"/>',
    "vita": f'<path {BODY} d="M14 10h36c8 0 13 7 13 15s-5 15-13 15H14C6 40 1 33 1 25s5-15 13-15Z"/><path {SCREEN} d="M14 13.500h36v23H14z"/>' + sticks((7.5, 28.5, 2.6), (56.5, 28.5, 2.6), (7.5, 20, 1.7), (56.5, 20, 1.7)),
    "xbox": f'<path {BACK} d="M8 37h48v3H8z"/><path {BODY} d="M7 16h50l3 4v17H4V20z"/><path {PART} d="M4 26h56v2.500H4z"/><circle {BODY} cx="32" cy="24" r="8"/><circle {SCREEN} cx="32" cy="24" r="5.5"/>' + sticks((13, 32.7, 1.6), (51, 32.7, 1.6)),
    "xbox360": f'<path {BODY} d="M21 3h22c-3 12-3 25 0 37H21c3-12 3-25 0-37Z"/><path {BACK} d="M37 3h6c-3 12-3 25 0 37h-6c-2-12-2-25 0-37Z"/><circle {SCREEN} cx="29.5" cy="31" r="3"/><path {PART} d="M28.7 8h1.600v15h-1.600z"/>',
    "xboxone": f'<path {BODY} d="M36 4h18v36H36z"/><path {PART} d="M39 7h12v3H39z"/><circle {SCREEN} cx="40.5" cy="35" r="1.6"/><path {BACK} d="M4 27h30v13H4z"/><path {PART} d="M7 31h14v1.800H7z"/><circle {SCREEN} cx="30" cy="32" r="1.6"/>',
    "webos": f'<path {BACK} d="M29 34h6v4h9v2H20v-2h9z"/><path {BODY} d="M4 4h56v31H4z"/><path {SCREEN} d="M6.5 6.500h51v26h-51z"/>',
    "tizen": f'<path {BACK} d="M13 34h3.500l-3 6H10zM51 34h-3.500l3 6H54z"/><path {BODY} d="M3 5h58v30H3z"/><path {SCREEN} d="M5 7h54v26H5z"/>',
}
# A console that has no drawing yet: a screen and two sticks.
OTHER = f'<path {BODY} d="M12 13h40c6 0 9 6 9 13s-3 14-9 14H12c-6 0-9-7-9-14s3-13 9-13Z"/><path {SCREEN} d="M17 17h30v19H17z"/>' + sticks((10, 26, 2.5), (54, 26, 2.5))

# Not one of the catalogue's: its plugins have pages of their own (aside_page.py).
DECK = (f'<path {BODY} d="M8 11h48c4 0 7 4 7 10s-2 17-7 17c-3 0-4-2-6-2H14c-2 0-3 2-6 2-5 0-7-11-7-17s3-10 7-10Z"/><path {SCREEN} d="M16 14h32v19H16z"/><path {BACK} d="M4 26h6v6H4zM54 26h6v6h-6z"/>'
        + sticks((11, 18, 2.6), (53, 18, 2.6), (5, 17, 1.3), (59, 17, 1.3)))

# All of them at once, where a choice may be left open.
ALL = f'<path {BACK} d="M4 17h20a3 3 0 0 1 3 3v17a3 3 0 0 1-3 3H4a3 3 0 0 1-3-3V20a3 3 0 0 1 3-3Z"/><path {BODY} d="M23 5h38v26H23z"/><path {SCREEN} d="M26 8h32v20H26z"/><path {BACK} d="M38 31h8v7h7v2H31v-2h7z"/><path {SCREEN} d="M5 21h14v15H5z"/>'

# The catalogue's shelves. A maker's name is the same in every language; the televisions have a text.
FAMILIES = (("Nintendo", ("switch", "switch2", "n3ds", "nds", "wiiu", "wii", "gamecube")), ("PlayStation", ("ps2", "ps3", "ps4", "ps5", "psp", "vita")), ("Xbox", ("xbox", "xbox360", "xboxone")), ("", ("webos", "tizen")))
SHOWN = 4                   # icons on a console's card


def symbols(*more: str) -> str:
    """The drawings, once in a page that shows them; `all` is one more."""
    inside = "".join(f'<symbol id="dv-{key}" viewBox="0 0 64 42">{ALL if key == "all" else DRAWN.get(key, OTHER)}</symbol>' for key in (*more, *CONSOLES))
    return f'<svg class="defs" width="0" height="0" aria-hidden="true"><defs>{inside}</defs></svg>'


def drawn(console: str) -> str:
    return f'<svg class="dv" viewBox="0 0 64 42" aria-hidden="true"><use href="#dv-{console}"/></svg>'


def named(console: str) -> str:
    """Its name in a narrow column, which a long one ("Xbox One/Series") may break in two."""
    return CONSOLES[console].replace("/", "/<wbr>")


def whole(console: str) -> str:
    """One by itself, where the page has no set of them."""
    return f'<svg class="dv" viewBox="0 0 64 42" aria-hidden="true">{DECK if console == "deck" else DRAWN.get(console, OTHER)}</svg>'


def shelves(apps: list, catalog: dict, home: str, language: str) -> str:
    """The catalogue: each console with its number of homebrews and the icons of its most popular ones, by family."""
    left = [key for key in CONSOLES if not any(key in inside for _, inside in FAMILIES)]
    parts, root = [], site_root(home, language)
    for name, inside in (*FAMILIES, ("", tuple(left))):
        cards = []
        for console in inside:
            if console not in CONSOLES or not (those := by_popularity(on(apps, console))):
                continue
            icons = [app for app in those if (app.get("pictures") or {}).get("icon")][:SHOWN]
            names = ", ".join(text(app["name"]) for app in those[:3])
            cards.append(f'<li id="{console}"><a href="{home}apps/{console}/">{drawn(console)}<h3>{named(console)} <small>{number(len(those), language)}</small></h3>'
                         f'<p>{names}</p><span class="icons">{"".join(tile(app, root) for app in icons)}</span></a></li>')
        if cards:
            title = name or (catalog["family_tv"] if set(inside) & {"webos", "tizen"} else catalog["family_other"])
            parts.append(f'<section class="family"><h2>{title}</h2><ul class="device-cards">{"".join(cards)}</ul></section>')
    return symbols() + "".join(parts)


def choice(apps: list, catalog: dict, name: str = "console", every: bool = False, field: str = "") -> str:
    """The choice of a device, the same wherever one is made. `every`: all of them at once is the first choice, else the first
    device is. `field`: of what is not in the catalogue, where each names its devices. On the home page site.js keeps the last
    one, and says it above what depends on it."""
    there = [(key, called) for key, called in CONSOLES.items() if (any(key in one[field] for one in apps) if field else on(apps, key))]
    inside = "".join(f'<label><input type="radio" name="{name}" value="{key}"{"" if at else " checked"}><span>{drawn(key or "all")}{called}</span></label>'
                     for at, (key, called) in enumerate([("", catalog["flt_all"]), *there] if every else there))
    return f'<fieldset class="devices"><legend class="sr">{catalog["console_label"]}</legend><div class="devices-row">{inside}</div></fieldset>'


def links(console: str, apps: list, catalog: dict, home: str) -> str:
    """The same choice on a console's list: the others' lists."""
    inside = "".join(f'<a href="{home}apps/{key}/" data-console="{key}"{" aria-current=\"page\"" if key == console else ""}><span>{drawn(key)}{name}</span></a>' for key, name in CONSOLES.items() if on(apps, key))
    return f'<nav class="devices" aria-label="{attribute(catalog["console_label"])}">{symbols()}<div class="devices-row">{inside}</div></nav>'
