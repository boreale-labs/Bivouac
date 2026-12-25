"""The visitor's own camp: the homebrews they keep, what came out since their last
look and what deserves their attention. It lives in their browser (camp.js,
docs/interoperability.md): the script loads every homebrew from rows.json and takes
theirs. Nothing is sent, and there is no account.
"""
import json

import relations_page
import site_art as art
from boreale_site import attribute
from site_parts import CONSOLES, by_date, on, rivals, row, text, tile, site_root

# What camp.js says, besides what the page already holds.
WORDS = ("camp_lit_of", "camp_new_for", "camp_seen", "camp_out", "camp_clash", "camp_after", "rel_camp", "camp_shared_title", "camp_shared_text", "copied", "none_title")


def every(index: dict, language: str, catalog: dict, known: dict, home: str) -> str:
    """One row for each homebrew of each console, with the version of the day."""
    lines, names = [], {app["id"]: app["name"] for app in index["apps"]}
    for console in CONSOLES:
        apps = on(index["apps"], console)
        for app in by_date(apps, console):
            more = {"console": console, "name": app["name"], "rivals": " ".join(f'{one["id"]}@{console}' for one in rivals(app, apps, console)),
                    **relations_page.after(app, names), "danger": " ".join(dict.fromkeys(risk["kind"] for risk in app.get("risks") or []))}
            lines.append(row(app, language, catalog, known, home, level=3, console=console, data=more))
    return "\n".join(lines)


def picker(index: dict, language: str, catalog: dict, home: str) -> str:
    """Every homebrew of a console as a tile to press: a camp is pitched in a few taps."""
    root, parts = site_root(home, language), []
    choice = "".join(f'<label><input type="radio" name="camp-console" value="{key}"{"" if at else " checked"}><span>{name}</span></label>'
                     for at, (key, name) in enumerate((key, name) for key, name in CONSOLES.items() if on(index["apps"], key)))
    for console in CONSOLES:
        inside = "".join(f'<li><button type="button" class="pick-one" aria-pressed="false" data-key="{app["id"]}@{console}">{tile(app, root)}<span>{text(app["name"])}</span></button></li>'
                         for app in sorted(on(index["apps"], console), key=lambda app: app["name"].lower()))
        if inside:
            parts.append(f'<ul class="pick-all" data-console="{console}" aria-label="{CONSOLES[console]}">{inside}</ul>')
    label = attribute(catalog["find_label"])
    return (f'<div class="pick-top"><fieldset class="pick"><legend class="sr">{catalog["console_label"]}</legend>{choice}</fieldset>'
            f'<div class="filters-words"><input type="search" id="pick-find" aria-label="{label}" placeholder="{label}" autocomplete="off" autocapitalize="off" spellcheck="false"></div></div>'
            f'{"".join(parts)}<p class="pick-none" role="status"></p>')


def page(index: dict, language: str, catalog: dict, known: dict, home: str) -> dict:
    words = {key: catalog[key] for key in WORDS}
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1 id="camp-title">{catalog["nav_camp"]}</h1>\n    <p class="lede" id="camp-lede">{catalog["camp_lede"]}</p>\n  </section>',
        "words": attribute(json.dumps(words, ensure_ascii=False)), "symbols": art.symbols(), "clearing": art.clearing(),
    }


def rows(index: dict, language: str, catalog: dict, known: dict, home: str) -> str:
    """What camp.js loads after the page, rows.json: every homebrew as a row and as a tile."""
    return json.dumps({"schema": 1, "rows": every(index, language, catalog, known, home), "picker": picker(index, language, catalog, home)}, ensure_ascii=False, separators=(",", ":"))
