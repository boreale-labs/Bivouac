"""« Life around the camp », on the home page: what visitors did lately (site/README.md). The browser reads and draws
it (site/assets/pulse.js) from the files of "Works for me" and of the recommendations: nothing of it is written here,
and the part stays hidden while there is not enough to show."""
import json

import works_page
from site_parts import text

# The texts pulse.js puts in; {name} is its to fill.
WORDS = ("works", "partly", "fails", "commented", "liked", "added", "by")
LIKES = f"{works_page.HOST}/boreale-labs/Bivouac/likes/likes.json"


def section(catalog: dict, home: str, root: str) -> str:
    words = "".join(f'<span data-w="{key}">{catalog[f"life_{key}"]}</span>' for key in WORDS)
    consoles = text(json.dumps(works_page.answers()["consoles"], ensure_ascii=False, separators=(",", ":")))
    return (f'<div class="pulse-at"></div><section class="section pulse" id="life" hidden data-answers="{works_page.ANSWERS}" data-likes="{LIKES}" '
            f'data-names="{root}apps/repositories.json" data-consoles="{consoles}">'
            f'<div class="section-head"><h2>{catalog["life_title"]}</h2><p>{catalog["life_text"]}</p></div>'
            f'<template class="pulse-words">{words}</template><ul class="pulse-list"></ul>'
            f'<div class="actions"><a class="button" href="{home}help/">{catalog["life_join"]}</a></div></section>')
