"""A sheet's « Works for me » part, as the site writes it: its texts, what site/assets/works.js needs to know of
the homebrew, and the way to answer. The answers themselves are read and counted by the browser (works.js),
so that one shows without the site being published again."""
import json
from urllib.parse import quote

import works
from site_parts import CONSOLES, GITHUB, link, text

# Where the branch `works` is read (.github/workflows/works.yml writes it).
HOST = "https://raw.githubusercontent.com"
ANSWERS = f"{HOST}/boreale-labs/Bivouac/works/works.json"
# A console also runs what was made for the ones before it.
RUNS = {"switch2": ("switch",), "wiiu": ("wii",), "wii": ("gamecube",), "ps5": ("ps4",), "n3ds": ("nds",),
        "xbox360": ("xbox",), "xboxone": ("xbox360", "xbox")}
# The texts works.js puts in: {n} and {version} are its to fill.
WORDS = ("count", "empty", "one", "works", "partly", "fails", "system", "others")
# A flag on a flat hill, the same drawing for every sheet nobody answered about.
EMPTY = ('<svg class="talk-art" viewBox="0 0 160 72" aria-hidden="true" focusable="false">'
         '<path class="ta-far" d="M0 72V50l30-20 28 18 32-32 34 30 16-10 20 14v22z"/><path class="ta-near" d="M0 72V64l46-16 40 14 38-12 36 13v9z"/>'
         '<path class="ta-pole" d="M45 14h3v36h-3z"/><path class="ta-bubble" d="M48 14h30l-8 9 8 9H48z"/></svg>')


def current(app: dict, console: str) -> list | None:
    """The versions the sheet shows today for a report from this console; None when its programs do not run there."""
    mine = [file for file in app["files"] if file["console"] == console]
    if not mine:
        mine = [file for file in app["files"] if file["console"] in RUNS.get(console, ())]
    return list(dict.fromkeys(file["version"] for file in mine)) or None


def new_report(app: dict) -> str:
    return f'{GITHUB}/discussions/new?category={works.CATEGORY}&title={quote("app/" + app["id"], safe="")}'


def facts(app: dict) -> dict:
    """What the browser counts with: the consoles its programs run on, in the site's order, and today's versions there."""
    return {"id": app["id"], "owner": app["repository"]["name"].split("/")[0].lower(),
            "consoles": [{"id": console, "name": name, "versions": versions} for console, name in CONSOLES.items() if (versions := current(app, console))]}


def block(app: dict, catalog: dict) -> str:
    """The block, hidden until the answers are read and there is somewhere to answer. It has its own heading and no
    fold: it goes at the top of the part where visitors speak."""
    words = "".join(f'<span data-w="{key}">{catalog[f"works_{key}"]}</span>' for key in WORDS)
    words += f'<span data-w="version">{catalog["version"]}</span><span data-w="author">{catalog["com_author"]}</span>'
    way = (f'<div class="talk-write"><div class="actions"><a class="button primary" href="{link(new_report(app))}">{catalog["works_write"]}</a></div>'
           f'<p class="talk-how">{catalog["works_how"]} {catalog["works_soon"]}</p></div>')
    return (f'<div class="wk" id="works" hidden data-app="{text(json.dumps(facts(app), ensure_ascii=False, separators=(",", ":")))}" data-answers="{ANSWERS}">'
            f'<h3>{catalog["works_title"]}</h3><p class="wk-lede">{catalog["works_text"]}</p>'
            f'<template class="wk-words">{words}</template><template class="wk-art">{EMPTY}</template><div class="wk-found" aria-live="polite"></div>{way}</div>')
