"""The two pages beside the catalogue, the companions and the lab (aside.py), and what a sheet says of the companions of its homebrew.

A project is a line that opens. Each device shows its few most followed ones and keeps the others behind a button, so a page
stays short whatever their number; site/assets/aside.js adds the choice of a device and of a need."""
import devices
import sheets
import site_art as art
from boreale_site import attribute
from site_parts import CONSOLES, said, text, link, when

EACH = 2                    # projects a device shows at once
# The names that are the same in every language; the others are texts (runs_<system>).
SYSTEMS = {"windows": "Windows", "macos": "macOS", "linux": "Linux", "android": "Android", "ios": "iOS"}


def system(one: str, catalog: dict) -> str:
    return SYSTEMS.get(one) or catalog[f"runs_{one}"]


def listed(texts: list) -> str:
    return f'<ul class="aside-lines">{"".join(f"<li>{one}</li>" for one in texts)}</ul>'


def card(one: dict, part: str, names: dict, language: str, catalog: dict, known: dict, home: str) -> str:
    """One project: a line with what it does, for which console and where it runs; opened, how far it is and where its author has it."""
    repository, lines = one["repository"], lambda field: [text(known.get(line, line)) for line in one.get(field, [])]
    consoles = [CONSOLES[console] for console in one["serves" if part == "companions" else "consoles"]]
    facts, actions = [(catalog["mates_for"], ", ".join(consoles))] if len(consoles) > 1 else [], []     # one alone is the title above
    if part == "companions":
        if one.get("needs"):
            facts.append((catalog["mates_needs"], said(one, known, language, "needs")))
        if near := [f'<a href="{home}app/{name}/">{text(names[name])}</a>' for name in one.get("goes_with", []) if name in names]:
            facts.append((catalog["rel_works_with"], ", ".join(near)))
        files = [file for file in one["files"] if file.get("url")]
        if files:
            facts.append((catalog["mates_last"], f'{text(files[0]["version"])}, {when(files[0]["date"], language)}'))
        actions = [f'<a class="button" href="{link(file["url"])}">{catalog["download_for"].replace("{console}", system(file["runs_on"], catalog))}</a>' for file in files]
    else:
        facts += [(catalog[key], listed(lines(field))) for key, field in (("lab_works", "works"), ("lab_missing", "missing")) if one.get(field)]
        facts.append((catalog["lab_says"], f'<q lang="en">{text(one["quote"])}</q> <a href="{link(one["source"])}">{catalog["qual_proof"]}<span class="sr">: {text(one["name"])}</span></a>'))
        facts.append((catalog["cmp_changed"], when(repository["pushed"], language)))
        if one.get("released"):
            facts.append((catalog["mates_last"], f'<a href="{link(one["released"]["page"])}">{text(one["released"]["version"])}</a>, {when(one["released"]["date"], language)}'))
    actions.append(f'<a class="button" href="{link(repository["url"])}">{catalog["source"]}<span class="sr">: {text(one["name"])}</span></a>')
    if one.get("docs"):
        actions.append(f'<a href="{link(one["docs"])}">{catalog["mates_docs"]}<span class="sr">: {text(one["name"])}</span></a>')
    does = listed(lines("features")) if one.get("features") else ""
    warns = "".join(f'<p class="aside-know">{art.NOTE}<span><strong>{catalog[f"warns_{kind}_title"]}</strong><br>{catalog[f"warns_{kind}_text"]}</span></p>' for kind in one.get("warns", []) if kind in sheets.WARNS)
    know = f'<p class="aside-know">{said(one, known, language, "know")}</p>' if one.get("know") else ""
    left = f'<p class="aside-know">{art.NOTE}{catalog["rel_archived"]}</p>' if repository["archived"] else ""
    owner = catalog["by"].replace("{author}", text(repository["name"].split("/")[0]))
    runs = f'<small>{runs_on(one, catalog)}</small>' if part == "companions" else ""
    field = " ".join(one["serves" if part == "companions" else "consoles"])
    return (f'<li class="aside" id="{attribute(one["id"])}" data-for="{field}" data-need="{one.get("category", "")}"><details><summary>{art.tile(one.get("category", "system"))}'
            f'<div><h3>{text(one["name"])}</h3><p>{said(one, known, language)}</p><small class="aside-for">{", ".join(consoles)}</small>{runs}</div></summary>'
            f'<div class="aside-in"><p class="aside-by">{owner}</p>{left}{warns}{know}{does}'
            f'<dl>{"".join(f"<div><dt>{name}</dt><dd>{what}</dd></div>" for name, what in facts)}</dl><p class="aside-to">{"".join(actions)}</p></div></details></li>')


def runs_on(one: dict, catalog: dict) -> str:
    return ", ".join(dict.fromkeys(system(file["runs_on"], catalog) for file in one["files"]))


def group(console: str, cards: list, catalog: dict) -> str:
    """A device's projects: the first ones, then the others when they are asked for. Without a script too."""
    first = EACH if len(cards) > EACH + 1 else len(cards)       # No button for a single one.
    more = (f'<details class="aside-rest"><summary class="button">{catalog["s_more"].replace("{n}", str(len(cards) - first))}</summary><ul class="asides">{"".join(cards[first:])}</ul></details>'
            if len(cards) > first else "")
    return (f'<section class="aside-of"><h2>{devices.drawn(console)}<span>{CONSOLES[console]} <small>{len(cards)}</small></span></h2>'
            f'<ul class="asides">{"".join(cards[:first])}</ul>{more}</section>')


def filters(those: list, field: str, catalog: dict) -> str:
    """The device, then the need. Shown by aside.js, which works out how many each leaves."""
    served = [(key, name) for key, name in CONSOLES.items() if any(key in one[field] for one in those)]
    choice = "".join(f'<label><input type="radio" name="console" value="{key}"{"" if key else " checked"}><span>{devices.drawn(key or "all")}{name}</span></label>'
                     for key, name in [("", catalog["console_all"]), *served])
    needs = sorted({one["category"] for one in those if one.get("category")}, key=lambda key: catalog[f"cat_{key}"].lower())
    chips = "".join(f'<label class="chip"><input type="radio" name="category" value="{key}"{"" if key else " checked"}><span>{name} <small></small></span></label>'
                    for key, name in [("", catalog["console_all"]), *((key, catalog[f"cat_{key}"]) for key in needs)])
    return (f'<form class="aside-filters" data-audience="filter" aria-label="{attribute(catalog["filters_label"])}" hidden>'
            f'<fieldset class="devices"><legend class="sr">{catalog["console_label"]}</legend><div class="devices-row">{choice}</div></fieldset>'
            + (f'<fieldset class="chips"><legend class="sr">{catalog["filter_category"]}</legend>{chips}</fieldset>' if needs else "") + "</form>")


def page(index: dict, part: str, language: str, catalog: dict, known: dict, home: str) -> dict:
    """Every project of a part, under the first console each is for, the most followed first."""
    names, field = {app["id"]: app["name"] for app in index["apps"]}, "serves" if part == "companions" else "consoles"
    key, found = {"companions": "mates", "lab": "lab"}[part], sorted(index.get(part, []), key=lambda one: (-one["repository"].get("stars", 0), one["name"].lower()))
    under = [(console, [card(one, part, names, language, catalog, known, home) for one in found if one[field][0] == console]) for console in CONSOLES]
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog[f"{key}_title"]}</h1>\n    <p class="lede">{catalog[f"{key}_lede"]}</p>\n  </section>',
        "note": f'<p class="aside-note">{art.NOTE}<span>{catalog["lab_note"]}</span></p>' if part == "lab" else "",
        "drawings": devices.symbols("all"), "filters": filters(found, field, catalog) if found else "",
        "all": "".join(group(console, cards, catalog) for console, cards in under if cards),
    }


def beside(app: dict, index: dict, catalog: dict, home: str) -> str:
    """On a homebrew's sheet: the companions that go with it."""
    return "".join(f'<li><a href="{home}companions/#{one["id"]}">{text(one["name"])}</a> <small>{runs_on(one, catalog)}</small></li>'
                   for one in index.get("companions", []) if app["id"] in one.get("goes_with", []))
