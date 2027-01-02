"""The campers page: who asked to be named, and how to be. The names are read and drawn by the browser
(site/assets/campers.js), from the file of "Works for me" (tools/campers.py)."""
import works_page
from boreale_site import attribute, landscape
from site_parts import GITHUB, link

# The texts campers.js puts in.
WORDS = ("tested", "proposed", "corrected", "collections", "translated")


def page(catalog: dict, home: str, root: str) -> dict:
    words = "".join(f'<span data-w="{key}">{catalog[f"cp_{key}"]}</span>' for key in WORDS)
    new = lambda form: link(f"{GITHUB}/issues/new?template={form}.yml")   # noqa: E731
    ways = (("try", f"{home}apps/"), ("add", f"{home}yours/"), ("write", f"{home}collections/"))
    join = landscape.rows((catalog[f"cp_{key}"], f'<p>{catalog[f"cp_{key}_text"]}</p><p><a href="{to}">{catalog[f"cp_{key}_go"]}</a></p>') for key, to in ways)
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["cp_title"]}</h1>\n    <p class="lede">{catalog["cp_lede"]}</p>\n  </section>',
        "campers": f'<div class="cp" data-answers="{works_page.ANSWERS}" data-names="{root}apps/repositories.json" data-none="{attribute(catalog["cp_none"])}">'
                   f'<template class="cp-words">{words}</template><template class="cp-art">{works_page.EMPTY}</template>'
                   f'<div class="cp-found" aria-live="polite"></div><noscript><p>{catalog["cp_script"]}</p></noscript></div>',
        "join_title": catalog["cp_join"], "join_text": catalog["cp_join_text"], "join": join,
        "leave_title": catalog["cp_leave"], "leave_text": catalog["cp_leave_text"], "leave_button": catalog["cp_leave_button"], "leave": new("unname"),
    }
