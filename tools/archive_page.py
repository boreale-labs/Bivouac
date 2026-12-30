"""The homebrews whose repository is gone, renamed or taken (tools/collect.py, archived()): the list of them, and the
sheet of each, which says why and offers no file."""
import quality
import sheet_page
from boreale_site import landscape
import site_art as art
from site_parts import CONSOLES, day, fold, listing, newest, on, said, site_root, size, text, tile

REASONS = ("gone", "renamed", "taken")
ALIKE = 3           # others offered in its place


def reason(entry: dict, catalog: dict) -> str:
    return catalog[f"arch_{entry['reason'] if entry.get('reason') in REASONS else 'gone'}"]


def consoles(entry: dict) -> list[str]:
    return [console for console in entry["consoles"] if console in CONSOLES]


def alike(entry: dict, index: dict) -> tuple[str, list, str]:
    """(the console, the homebrews of it offered in its place, the words that head them): those that do the same, else those
    of its kind; those of the most purposes first, then the best graded and followed."""
    purposes = set(entry.get("purposes") or [])
    for console in consoles(entry):
        found = [app for app in on(index["apps"], console) if purposes & set(app.get("purposes") or [])]
        if found:
            found.sort(key=lambda app: (len(purposes & set(app.get("purposes") or [])), quality.grade(app) or 0, app["repository"]["stars"]), reverse=True)
            return console, found[:ALIKE], "arch_instead"
    for console in consoles(entry):
        found = [app for app in on(index["apps"], console) if app["category"] == entry["category"]]
        if found:
            found.sort(key=lambda app: (quality.grade(app) or 0, app["repository"].get("stars", 0)), reverse=True)
            return console, found[:ALIKE], "arch_near"
    return "", [], ""


def elsewhere(entry: dict, catalog: dict) -> str:
    """Where its code can still be read: the archives that hold it, and a copy someone kept, which a person has matched."""
    ways = [(one["name"], one["url"]) for one in entry.get("archives") or []]
    copy = entry.get("copy")
    ways += [(catalog["arch_copy"].replace("{name}", copy["name"]), copy["url"])] if copy else []
    if not ways:
        return ""
    buttons = "".join(f'<a class="button" href="{text(url)}" rel="noreferrer">{text(name)}</a>' for name, url in ways)
    warning = f'<p class="section-text">{catalog["arch_copy_note"]}</p>' if copy else ""
    return (f'<section class="section"><div class="section-head"><h2>{catalog["arch_elsewhere"]}</h2></div>'
            f'<div class="actions">{buttons}</div>{warning}</section>')


def last_version(app: dict, language: str, catalog: dict) -> str:
    """The notes of the last version read, and what tells a copy of its files that someone still has."""
    file, licence = newest(app), app["repository"].get("license")
    blocks = file.get("notes_blocks")
    notes = f'<blockquote class="notes" lang="und" translate="yes">{sheet_page.written(blocks)}</blockquote>' if blocks else ""
    rows = [(catalog["hash"], "".join(sheet_page.hash_row(one, catalog, text(one.get("name", ""))) for one in app["files"] if one.get("sha256")))]
    rows += [(catalog["licence"], text(licence) if licence and licence != "other" else catalog["licence_other" if licence else "licence_none"])]
    facts = f'<div class="file-facts">{landscape.rows([row for row in rows if row[1]])}</div>'
    return fold("notes", catalog["notes_title"].replace("{version}", text(file["version"])), notes + facts,
                           size(file["size"], language) if file.get("size") else "", day(file["date"], language), opened=True)


def sheet(entry: dict, index: dict, language: str, catalog: dict, known: dict, home: str) -> dict:
    console, others, head = alike(entry, index)
    instead = (f'<section class="section"><div class="section-head"><h2>{catalog[head]}</h2></div>'
               f'{listing(others, language, catalog, known, home, level=3, console=console)}</section>') if others else ""
    # Kept as it was last read, less what led to the repository: its manual, the pages of its captures.
    app = {key: value for key, value in (entry.get("kept") or {}).items() if key != "docs"}
    if pictures := app.get("pictures"):
        app["pictures"] = {"icon": pictures.get("icon"), "shots": [{key: value for key, value in shot.items() if key != "by"} for shot in pictures.get("shots") or []]}
    root = site_root(home, language)
    names = ", ".join(CONSOLES[one] for one in consoles(entry))
    title = f'<h1>{text(entry["name"])}</h1>\n    <p class="lede">{said(entry, known, language)}</p>\n    <p class="hero-note">{names}</p>'
    if app:
        chips = " ".join(f'<b data-draw="dv-{one}">{CONSOLES[one]}</b>' for one in consoles(entry))
        title = (f'<div class="who">{tile(app, root, "large")}<div><h1>{text(entry["name"])}</h1>\n      <p><span class="who-for">{chips}</span></p></div></div>\n'
                 f'    <div class="sheet-what"><p class="lede">{said(entry, known, language)}</p></div>')
    return {
        "does": sheet_page.does(app, known, language, catalog) if app else "",
        "shots": sheet_page.shots(app, root, language, catalog) if app else "",
        "last": last_version(app, language, catalog) if app.get("files") else "",
        "elsewhere": elsewhere(entry, catalog),
        "hero": f'<section class="hero hero-inner{" sheet" if app else ""}">\n    {title}\n  </section>',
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
