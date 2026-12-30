"""The homebrews whose repository is gone, renamed or taken (tools/collect.py, archived()): the list of them, and the
sheet of each, which says why and offers no file."""
import quality
import site_art as art
from site_parts import CONSOLES, day, listing, on, said, text

REASONS = ("gone", "renamed", "taken")
ALIKE = 3           # others offered in its place


def reason(entry: dict, catalog: dict) -> str:
    return catalog[f"arch_{entry['reason'] if entry.get('reason') in REASONS else 'gone'}"]


def consoles(entry: dict) -> list[str]:
    return [console for console in entry["consoles"] if console in CONSOLES]


def alike(entry: dict, index: dict) -> tuple[str, list]:
    """(the console, the homebrews of it that do the same): those of the most purposes first, then the best graded and followed."""
    purposes = set(entry.get("purposes") or [])
    for console in consoles(entry):
        found = [app for app in on(index["apps"], console) if purposes & set(app.get("purposes") or [])]
        if found:
            found.sort(key=lambda app: (len(purposes & set(app.get("purposes") or [])), quality.grade(app) or 0, app["repository"]["stars"]), reverse=True)
            return console, found[:ALIKE]
    return "", []


def sheet(entry: dict, index: dict, language: str, catalog: dict, known: dict, home: str) -> dict:
    console, others = alike(entry, index)
    instead = (f'<section class="section"><div class="section-head"><h2>{catalog["arch_instead"]}</h2></div>'
               f'{listing(others, language, catalog, known, home, level=3, console=console)}</section>') if others else ""
    names = ", ".join(CONSOLES[one] for one in consoles(entry))
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{text(entry["name"])}</h1>\n    <p class="lede">{said(entry, known, language)}</p>\n'
                f'    <p class="hero-note">{names}</p>\n  </section>',
        "mountain": art.camps(gone=True), "why_title": catalog["arch_sheet_title"], "why": reason(entry, catalog),
        "since": catalog["arch_since"].replace("{date}", day(entry["since"], language)), "note": catalog["arch_note"], "instead": instead,
    }


def page(index: dict, language: str, catalog: dict, known: dict, home: str) -> dict:
    lines = "".join(f'<li><p><a href="{home}app/{entry["id"]}/">{text(entry["name"])}</a><br><small>{", ".join(CONSOLES[one] for one in consoles(entry))}</small></p>'
                    f'<p>{reason(entry, catalog)} <small>{catalog["arch_since"].replace("{date}", day(entry["since"], language))}</small></p></li>'
                    for entry in sorted(index.get("archived", []), key=lambda one: (one["since"], one["name"].lower()), reverse=True))
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["arch_title"]}</h1>\n    <p class="lede">{catalog["arch_lede"]}</p>\n  </section>',
        "list": f'<ul class="criteria archive">{lines}</ul>' if lines else f'<p class="section-text">{catalog["arch_none"]}</p>',
    }
