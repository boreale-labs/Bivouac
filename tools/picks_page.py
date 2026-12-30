"""The pages of the collections (picks.py): all of them, each one, and the ways to them.

A collection shows the homebrews of it that are still listed; one that is no longer
maintained says so on its line, as in every list, and one that is gone is left out."""
import random
from urllib.parse import quote

import picks
from site_parts import CONSOLES, GITHUB, row, said, tile, tint

ICONS = 5           # homebrews whose icon is on a collection's card
HOME = 3            # collections on the home page
# What "write one" opens at GitHub: a new file, already shaped.
BLANK = """{
  "schema": 1,
  "id": "my-collection",
  "title": "What it is for",
  "summary": "One line that says who it is for",
  "homebrews": [
    {"id": "first-id", "why": "Why this one"},
    {"id": "second-id", "why": "Why this one"}
  ],
  "reviewed": "2027-01-01"
}
"""


def devices(apps: list) -> list:
    """The devices a collection is for: those all its homebrews have a file for, or else any of them, in the site's order."""
    each = [{file["console"] for file in app["files"]} for app in apps]
    found = set.intersection(*each) or set.union(*each)
    return [console for console in CONSOLES if console in found]


def shown(index: dict, collections: list | None = None) -> list:
    """[(collection, [(homebrew, why)], devices)] of those with something to show: by first device, a first evening before the others, then by name."""
    listed = {app["id"]: app for app in index["apps"]}
    found = []
    for one in picks.load() if collections is None else collections:
        if inside := [(listed[entry["id"]], entry["why"]) for entry in one["homebrews"] if entry["id"] in listed]:
            found.append((one, inside, devices([app for app, _ in inside])))
    order = list(CONSOLES)
    return sorted(found, key=lambda held: (order.index(held[2][0]), not held[0]["id"].endswith("-first-evening"), held[0]["id"]))


def land(name: str) -> str:
    """A collection's landscape, always the same for the same name: the sun or the moon, two lines of mountains, pines and a lit tent."""
    rolls = random.Random(name)

    def ridge(step: int, low: int, high: int) -> str:
        points, x, up = [], -step, bool(rolls.randint(0, 1))
        while x < 720 + 2 * step:
            height = rolls.randint((low + high) // 2, high) if up else rolls.randint(low, (low + high) // 2)
            points.append(f"{x} {200 - height}")
            x, up = x + rolls.randint(step * 7 // 10, step * 13 // 10), not up
        return f"M-200 200L-200 {200 - low}L{'L'.join(points)}L920 {200 - low}L920 200Z"

    def pine(x: int, high: int) -> str:
        foot, wide = 188, high // 4
        return f"M{x} {foot - high}L{x + wide} {foot - high // 3}H{x + wide // 3}L{x + wide + 2} {foot}H{x - wide - 2}L{x - wide // 3} {foot - high // 3}H{x - wide}Z"
    far, near, at = ridge(92, 56, 128), ridge(70, 22, 62), rolls.randint(470, 540)
    pines = "".join(pine(at + aside, rolls.randint(34, 58)) for aside in (-58, -38, 62))
    return ('<svg class="coll-art" viewBox="0 0 720 200" preserveAspectRatio="xMidYMax slice" aria-hidden="true">'
            f'<circle class="l-sun" cx="{rolls.randint(230, 420)}" cy="{rolls.randint(46, 66)}" r="{rolls.randint(13, 18)}"/>'
            f'<path class="l-far" d="{far}"/><path class="l-near" d="{near}"/><path class="l-front" d="M-200 200V182Q180 192 {at} 186T920 180V200Z"/>'
            f'<path class="l-front" d="{pines}M{at - 24} 188L{at} {150}L{at + 24} 188Z"/><path class="l-lamp" d="M{at - 7} 188L{at} 170L{at + 7} 188Z"/></svg>')


def cover(one: dict, inside: list, root: str) -> str:
    """A collection's drawing: its own mountains, at the hue of its first homebrew, and the icons of the first ones."""
    icons = "".join(tile(app, root) for app, _ in inside[:ICONS])
    return f'<span class="coll-cover">{land(one["id"])}<span class="coll-icons">{icons}</span></span>'


def card(held: tuple, language: str, catalog: dict, known: dict, home: str, root: str, level: int = 2) -> str:
    one, inside, consoles = held
    facts = f'{", ".join(CONSOLES[console] for console in consoles)} · {catalog["found"].replace("{n}", str(len(inside)))}'
    return (f'<li class="coll {tint(inside[0][0])}"><a href="{home}collections/{one["id"]}/">{cover(one, inside, root)}'
            f'<span class="coll-said"><h{level}>{said(one, known, language, "title")}</h{level}><span class="coll-what">{said(one, known, language)}</span>'
            f'<small>{facts}</small></span></a></li>')


def cards(found: list, language: str, catalog: dict, known: dict, home: str, root: str, level: int = 2) -> str:
    return f'<ul class="colls">{"".join(card(held, language, catalog, known, home, root, level) for held in found)}</ul>'


def section(index: dict, language: str, catalog: dict, known: dict, home: str, root: str) -> str:
    """On the home page: a few, one for each device first."""
    found = shown(index)
    if not found:
        return ""
    firsts = list({held[2][0]: held for held in reversed(found)}.values())[::-1]
    chosen = (firsts + [held for held in found if held not in firsts])[:HOME]
    return (f'<section class="section" id="collections">\n    <div class="section-head"><h2>{catalog["picks_title"]}</h2><p>{catalog["picks_home_text"]}</p></div>\n'
            f'    {cards(chosen, language, catalog, known, home, root, level=3)}\n    <div class="actions"><a class="button" href="{home}collections/">{catalog["picks_all"]}</a></div>\n  </section>')


def links(index: dict, console: str, language: str, catalog: dict, known: dict, home: str) -> str:
    """Under the title of a console's list: the collections for it."""
    found = [f'<a href="{home}collections/{one["id"]}/">{said(one, known, language, "title")}</a>' for one, _, consoles in shown(index) if console in consoles]
    return f'<p class="coll-links"><span>{catalog["picks_title"]}</span> {" ".join(found)}</p>' if found else ""


def all_page(index: dict, language: str, catalog: dict, known: dict, home: str, root: str) -> dict:
    found = shown(index)
    write = f"{GITHUB}/new/main/collections?filename=my-collection.json&amp;value={quote(BLANK)}"
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["picks_title"]}</h1>\n    <p class="lede">{catalog["picks_lede"]}</p>\n  </section>',
        "cards": cards(found, language, catalog, known, home, root),
        "propose": f'<div class="section-head"><h2>{catalog["picks_propose_title"]}</h2><p>{catalog["picks_propose_text"]}</p></div>'
                   f'<div class="actions"><a class="button primary" href="{write}">{catalog["picks_propose_write"]}</a>'
                   f'<a class="button" href="{GITHUB}/blob/main/docs/collections.md">{catalog["picks_propose_guide"]}</a></div>',
    }


def page(held: tuple, language: str, catalog: dict, known: dict, home: str, root: str) -> dict:
    one, inside, consoles = held
    console = consoles[0] if len(consoles) == 1 else ""
    rows = "".join(row(app, language, catalog, known, home, level=2, console=console, more=f'<p class="coll-why">{said({"why": why}, known, language, "why")}</p>') for app, why in inside)
    return {
        "hero": f'<section class="hero hero-inner coll-hero">\n    <p class="trail-line"><a href="{home}collections/">{catalog["picks_title"]}</a></p>\n'
                f'    <h1>{said(one, known, language, "title")}</h1>\n    <p class="lede">{said(one, known, language)}</p>\n'
                f'    <p class="coll-for">{", ".join(CONSOLES[one_] for one_ in consoles)}</p>\n  </section>',
        "tint": tint(inside[0][0]),
        "land": land(one["id"]),
        "rows": rows,
    }
