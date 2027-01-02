"""A sheet's « Works for me » part, as the site writes it: its texts, what site/assets/works.js needs to know of
the homebrew, and the way to answer. The answers themselves are read and counted by the browser (works.js),
so that one shows without the site being published again."""
import json
from urllib.parse import quote

import comments_page
import works
from site_parts import CONSOLES, GITHUB, link, text

# Where the branch `works` is read (.github/workflows/works.yml writes it).
HOST = "https://raw.githubusercontent.com"
ANSWERS = f"{HOST}/boreale-labs/Bivouac/works/works.json"
# The texts works.js puts in: {n} and {version} are its to fill.
WORDS = ("count", "empty", "one", "works", "partly", "fails", "system", "others", "unversioned", "choose", "unknown",
         "ask_console", "ask_version", "ask_system", "ask_tried", "ask_result", "tried_opened", "tried_used", "tried_changed", "continue", "see", "author_said")
# And of the campers (tools/campers.py): who asked to be named for this homebrew.
THANKED = ("tested_by", "proposed_by")
# A flag on a flat hill, the same drawing for every sheet nobody answered about.
EMPTY = ('<svg class="wk-flag" viewBox="0 0 160 72" aria-hidden="true" focusable="false">'
         '<path class="wk-far" d="M0 72V50l30-20 28 18 32-32 34 30 16-10 20 14v22z"/><path class="wk-near" d="M0 72V64l46-16 40 14 38-12 36 13v9z"/>'
         '<path class="wk-pole" d="M45 14h3v36h-3z"/><path class="wk-cloth" d="M48 14h30l-8 9 8 9H48z"/></svg>')


def current(app: dict, console: str) -> list | None:
    """The versions the sheet shows today for a report from this console; None when its programs do not run there."""
    mine = works.files_for(app, console)
    return list(dict.fromkeys(file["version"] for file in mine)) or None


def new_report(app: dict) -> str:
    return f'{GITHUB}/discussions/new?category={works.CATEGORY}&title={quote("app/" + app["id"], safe="")}'


def answers() -> dict:
    """What the form of GitHub takes, by the name works.js knows it by: the consoles, then its two choices."""
    return {"consoles": {console: name for name, console in works.NAMES.items()},
            "result": {result: said for said, result in works.RESULTS.items()}, "tried": {tried: said for said, tried in works.TRIED.items()}}


def facts(app: dict) -> dict:
    """What the browser counts with and offers: the consoles its programs run on, in the site's order, today's
    versions there and every version released for it."""
    return {"id": app["id"], "authors": comments_page.authors(app),
            "consoles": [{"id": console, "name": name, "versions": versions, "released": works.released(app, console)}
                         for console, name in CONSOLES.items() if (versions := current(app, console))]}


def block(app: dict, catalog: dict, home: str) -> str:
    """The block, hidden until the answers are read and there is somewhere to answer. sheet.js puts it with the card that
    leads to the file: beside the sheet on a wide screen, after what it does on a narrow one."""
    words = "".join(f'<span data-w="{key}">{catalog[f"works_{key}"]}</span>' for key in WORDS)
    words += "".join(f'<span data-w="{key}">{catalog[f"cp_{key}"]}</span>' for key in THANKED)
    words += f'<span data-w="version">{catalog["version"]}</span><span data-w="author">{catalog["com_author"]}</span>'
    # works.js puts the choices in the form, then opens GitHub's, filled in, at `data-new`.
    way = (f'<div class="wk-write"><details class="wk-say"><summary class="button primary">{catalog["works_write"]}</summary>'
           f'<p class="talk-how">{catalog["works_how"]} {catalog["works_soon"]}</p>'
           f'<form class="wk-form" data-new="{link(new_report(app))}" data-said="{text(json.dumps(answers(), ensure_ascii=False, separators=(",", ":")))}"></form></details></div>')
    return (f'<div class="wk" id="works" hidden data-app="{text(json.dumps(facts(app), ensure_ascii=False, separators=(",", ":")))}" data-answers="{ANSWERS}">'
            f'<h2>{catalog["works_title"]}</h2><p class="wk-lede">{catalog["works_text"]}</p>'
            f'<template class="wk-words">{words}</template><template class="wk-art">{EMPTY}</template><div class="wk-found" aria-live="polite"></div>{way}<p class="wk-help"><a href="{home}help/">{catalog["help_sheet"]}</a></p></div>')
