"""The pages of the collections (picks.py): all of them, each one, and the ways to them.

A collection shows the homebrews of it that are still listed; one that is no longer
maintained says so on its line, as in every list, and one that is gone is left out."""
import random
from collections import Counter
from urllib.parse import quote

import motifs
import picks
import site_art
from site_parts import CONSOLES, GITHUB, row, said, tile

ICONS = 5           # homebrews whose icon is on a collection's card
HOME = 3            # collections on the home page
BESIDE = 3          # collections on a console's list, and under one collection
APART = 40          # degrees between the hues of two collections, so that two posters never look alike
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


def hues(found: list) -> dict:
    """{id: the class of its poster's colour}: its first homebrew's, turned until it stands apart from those before it."""
    taken, classes = [], {}
    for one, inside, _ in found:
        first = inside[0][0]
        hue = ((first.get("pictures") or {}).get("icon") or {}).get("hue")
        hue = site_art.HUES.get(first["category"], site_art.HUES["system"]) if hue is None else hue
        hue = round(hue / 10) * 10 % 360
        for _ in range(8):
            if all(min((hue - other) % 360, (other - hue) % 360) >= APART for other in taken):
                break
            hue = (hue + 100) % 360
        taken.append(hue)
        classes[one["id"]] = f"h-{hue}"
    return classes


def theme(inside: list) -> str:
    """The category most of a collection's homebrews are in, the first one when they tie: its thing is drawn at the camp."""
    return Counter(app["category"] for app, _ in inside).most_common(1)[0][0]


def land(name: str, category: str) -> str:
    """A collection's poster, always the same for the same name: the sun or the moon, stars at night, two lines of
    mountains, pines, a lit tent and, beside it, the thing of its category (motifs.py). Its ground is deep enough for
    icons to stand on. It is drawn far past its box, which shows its middle at any width."""
    rolls = random.Random(name)

    def ridge(step: int, low: int, high: int) -> str:
        points, x, up = [], -900, bool(rolls.randint(0, 1))
        while x < 1620 + step:
            height = rolls.randint((low + high) // 2, high) if up else rolls.randint(low, (low + high) // 2)
            points.append(f"{x} {190 - height}")
            x, up = x + rolls.randint(step * 7 // 10, step * 13 // 10), not up
        return f"M-900 264L-900 {190 - low}L{'L'.join(points)}L1700 {190 - low}L1700 264Z"

    def pine(x: int, high: int) -> str:
        foot, wide = 192, high // 4
        return f"M{x} {foot - high}L{x + wide} {foot - high // 3}H{x + wide // 3}L{x + wide + 2} {foot}H{x - wide - 2}L{x - wide // 3} {foot - high // 3}H{x - wide}Z"

    def stars() -> str:
        return "".join(f'<circle cx="{rolls.randint(40, 680)}" cy="{rolls.randint(8, 82)}" r="{rolls.choice((1, 1.4, 1.8))}"/>' for _ in range(22))
    far, near, night = ridge(92, 56, 122), ridge(70, 22, 62), stars()
    pines = "".join(pine(x + rolls.randint(-8, 8), rolls.randint(34, 62)) for x in (-230, -190, 40, 76, 196, 232, 566, 700, 742, 930, 968))
    thing, light = motifs.MOTIFS.get(category, motifs.MOTIFS["system"])
    line = 'class="{}" stroke-linecap="round" stroke-linejoin="round"'
    camp = (motifs.shapes(thing, 'class="l-thing"', line.format("l-thing-line")) + motifs.shapes(light, 'class="l-lamp"', line.format("l-lamp-line")))
    # The thing of the games is a tent already.
    tent = "" if category == "games" else '<path class="l-thing" d="M300 192L340 122L380 192Z"/><path class="l-lamp" d="M326 192L340 150L354 192Z"/>'
    return ('<svg class="coll-art" viewBox="0 0 720 264" aria-hidden="true">'
            f'<g class="l-stars">{night}</g><circle class="l-sun" cx="{rolls.randint(215, 270)}" cy="{rolls.randint(40, 62)}" r="{rolls.randint(15, 20)}"/>'
            f'<path class="l-far" d="{far}"/><path class="l-near" d="{near}"/><path class="l-front" d="{pines}"/>{tent}'
            f'<g transform="{motifs.placed(462, 193, 2.1)}">{camp}</g>'
            '<path class="l-front" d="M-900 264V190Q-300 182 180 192T720 188T1700 192V264Z"/></svg>')


def cover(one: dict, inside: list, root: str) -> str:
    """A collection's drawing: its own mountains and camp, and the icons of the first ones on its ground."""
    icons = "".join(tile(app, root) for app, _ in inside[:ICONS])
    return f'<span class="coll-cover">{land(one["id"], theme(inside))}<span class="coll-icons">{icons}</span></span>'


def facts(inside: list, consoles: list, catalog: dict) -> str:
    """The devices a collection is for, and how many homebrews it holds."""
    return f'{", ".join(CONSOLES[console] for console in consoles)} · {catalog["found"].replace("{n}", str(len(inside)))}'


def card(held: tuple, colour: str, language: str, catalog: dict, known: dict, home: str, root: str, level: int = 2) -> str:
    one, inside, consoles = held
    return (f'<li class="coll {colour}"><a href="{home}collections/{one["id"]}/">'
            f'<span class="coll-said"><h{level}>{said(one, known, language, "title")}</h{level}><span class="coll-what">{said(one, known, language)}</span>'
            f'<small>{facts(inside, consoles, catalog)}</small></span>{cover(one, inside, root)}</a></li>')


def cards(found: list, colours: dict, language: str, catalog: dict, known: dict, home: str, root: str, level: int = 2, css: str = "") -> str:
    return f'<ul class="colls{css}">{"".join(card(held, colours[held[0]["id"]], language, catalog, known, home, root, level) for held in found)}</ul>'


def section(index: dict, language: str, catalog: dict, known: dict, home: str, root: str) -> str:
    """On the home page: a few, one for each device first."""
    found = shown(index)
    if not found:
        return ""
    firsts = list({held[2][0]: held for held in reversed(found)}.values())[::-1]
    chosen = (firsts + [held for held in found if held not in firsts])[:HOME]
    return (f'<section class="section" id="collections">\n    <div class="section-head"><h2>{catalog["picks_title"]}</h2><p>{catalog["picks_home_text"]}</p></div>\n'
            f'    {cards(chosen, hues(found), language, catalog, known, home, root, level=3)}\n    <div class="actions"><a class="button" href="{home}collections/">{catalog["picks_all"]}</a></div>\n  </section>')


def beside(index: dict, console: str, language: str, catalog: dict, known: dict, home: str, root: str) -> str:
    """Under the title of a console's list: the collections for it."""
    every = shown(index)
    found = [held for held in every if console in held[2]]
    if not found:
        return ""
    return (f'<div class="coll-beside" role="group" aria-label="{catalog["picks_title"]}">{cards(found[:BESIDE], hues(every), language, catalog, known, home, root, css=" colls-row")}'
            f'<a class="coll-every" href="{home}collections/">{catalog["picks_all"]}</a></div>')


def all_page(index: dict, language: str, catalog: dict, known: dict, home: str, root: str) -> dict:
    found = shown(index)
    write = f"{GITHUB}/new/main/collections?filename=my-collection.json&amp;value={quote(BLANK)}"
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["picks_title"]}</h1>\n    <p class="lede">{catalog["picks_lede"]}</p>\n  </section>',
        "cards": cards(found, hues(found), language, catalog, known, home, root),
        "propose": f'<div class="section-head"><h2>{catalog["picks_propose_title"]}</h2><p>{catalog["picks_propose_text"]}</p></div>'
                   f'<div class="actions"><a class="button primary" href="{write}">{catalog["picks_propose_write"]}</a>'
                   f'<a class="button" href="{GITHUB}/blob/main/docs/collections.md">{catalog["picks_propose_guide"]}</a></div>',
    }


def page(index: dict, held: tuple, language: str, catalog: dict, known: dict, home: str, root: str) -> dict:
    one, inside, consoles = held
    console = consoles[0] if len(consoles) == 1 else ""
    rows = "".join(row(app, language, catalog, known, home, level=2, console=console, more=f'<p class="coll-why">{said({"why": why}, known, language, "why")}</p>') for app, why in inside)
    every = shown(index)
    colours = hues(every)
    others = [other for other in every if other[0]["id"] != one["id"] and consoles[0] in other[2]][:BESIDE]
    return {
        "hero": f'<section class="hero hero-inner coll-hero">\n    <p class="trail-line"><a href="{home}collections/">{catalog["picks_title"]}</a></p>\n'
                f'    <div class="coll-poster {colours[one["id"]]}"><div class="coll-said"><h1>{said(one, known, language, "title")}</h1>'
                f'<p class="coll-what">{said(one, known, language)}</p><p class="coll-for">{facts(inside, consoles, catalog)}</p></div>{cover(one, inside, root)}</div>\n  </section>',
        "rows": rows,
        "others": f'<section class="section" id="others">\n    <div class="section-head"><h2>{catalog["picks_other"]}</h2></div>\n'
                  f'    {cards(others, colours, language, catalog, known, home, root, level=3)}\n  </section>' if others else "",
    }
