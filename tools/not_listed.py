"""What Bivouac names and does not list (not-listed.json): homebrew for which no source code was found.

Each one has a name, what it does and why it is not in the index, and no link: not to its project, not to a file.
No app reads it: it is in no list, count or comparison, and the open source does not hold it. What is refused for
what it holds (keys, firmware, sigpatches, copied games, malware) is not named at all, but for DBI, on the
maintainer's decision and with a warning (docs/rules.md).

`stated`: the author writes that the source is not public. Without it, the page speaks only of the repository."""
import datetime
import json
import re

import sheets

SCHEMA = 1
FILE = sheets.ROOT / "not-listed.json"
FIELDS = {"id", "name", "author", "repository", "consoles", "why", "summary", "unlocks", "shop", "stated", "read"}
WHY = ("no-source",)        # the only reason a refused project is named
ADDRESS = re.compile(r"://|www\.|github\.com", re.IGNORECASE)


def load() -> list:
    """Every project named, by name. A file of a newer schema counts as absent."""
    found = json.loads(FILE.read_text(encoding="utf-8"))
    return sorted(found["projects"], key=lambda one: one["name"].lower()) if found.get("schema") == SCHEMA else []


def problems(projects: list, listed: set, left_out: list) -> list:
    """What is wrong with the file. `listed`: the repositories that have a sheet; `left_out`: left-out.json's entries."""
    wrong, seen, reasons = [], set(), {entry.get("repository"): entry.get("why") for entry in left_out}
    for one in projects:
        name = one.get("id")
        if set(one) != FIELDS:
            wrong.append(f"{name}: has not exactly {', '.join(sorted(FIELDS))}")
            continue
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", one["id"]) or one["id"] in seen:
            wrong.append(f"{name}: not an id of its own")
        seen.add(one["id"])
        if one["why"] not in WHY or reasons.get(one["repository"]) != one["why"]:
            wrong.append(f"{name}: `why` is one of {', '.join(WHY)}, and what left-out.json says of its repository")
        if one["repository"] in listed:
            wrong.append(f"{name}: has a sheet")
        if not one["consoles"] or set(one["consoles"]) - set(sheets.CONSOLES):
            wrong.append(f"{name}: unknown console")
        if not all(isinstance(one[flag], bool) for flag in ("unlocks", "shop", "stated")):
            wrong.append(f"{name}: `unlocks`, `shop` and `stated` are true or false")
        if any(ADDRESS.search(str(value)) for value in one.values()):
            wrong.append(f"{name}: no address, a project named here gets no link")
        try:
            datetime.date.fromisoformat(one["read"])
        except (TypeError, ValueError):
            wrong.append(f"{name}: `read` is a date")
    return wrong


# Every card has the same tile: drawn once on the page and repeated by name, so that a long page stays light.
TILE = '<svg class="tile c-system" viewBox="0 0 56 56" aria-hidden="true"><use href="#out-tile"/></svg>'


def symbol() -> str:
    """The tile the cards repeat."""
    import site_art as art

    drawing = art.tile("system")
    inside = drawing[drawing.index(">") + 1:drawing.rindex("</svg>")]
    return f'<svg width="0" height="0" aria-hidden="true" focusable="false"><symbol id="out-tile" viewBox="0 0 56 56">{inside}</symbol></svg>'


def card(one: dict, language: str, catalog: dict, known: dict) -> str:
    # What draws a page needs library/boreale-site, which the check of the file must do without.
    import site_art as art
    from boreale_site import attribute
    from site_parts import CONSOLES, text

    consoles = ", ".join(CONSOLES[console] for console in one["consoles"])
    warns = "".join(f'<p class="aside-know">{art.NOTE}<span>{catalog[f"out_{flag}"]}</span></p>' for flag in ("shop", "unlocks") if one[flag])
    why, note = ("out_why", "out_note") if one["stated"] else ("out_repo", "out_repo_note")
    return (f'<li class="aside" id="{attribute(one["id"])}"><details><summary>{TILE}'
            f'<div><h3>{text(one["name"])}</h3><p>{text(known.get(one["summary"], one["summary"]))}</p><small class="aside-for">{consoles}</small></div></summary>'
            f'<div class="aside-in"><p class="aside-by">{catalog["by"].replace("{author}", text(one["author"]))}</p>'
            f'<p class="aside-know">{art.NOTE}<span><strong>{catalog[why]}</strong><br>{catalog[note]}</span></p>{warns}<p class="aside-by">{catalog["out_read"].replace("{date}", text(one["read"]))}</p></div></details></li>')


def page(language: str, catalog: dict, known: dict, home: str) -> dict:
    import aside_page
    import devices
    from site_parts import CONSOLES

    projects = load()
    under = {console: cards for console in CONSOLES if (cards := [card(one, language, catalog, known) for one in projects if one["consoles"][0] == console])}
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["out_title"]}</h1>\n    <p class="lede">{catalog["out_lede"]}</p>\n    <p class="hero-note"><a class="early" href="{home}takedown/#wrong">{catalog["out_contest"]}</a></p>\n  </section>',
        "drawings": devices.symbols("all") + symbol(),
        "all": "".join(aside_page.group(console, cards, catalog) for console, cards in under.items()),
    }
