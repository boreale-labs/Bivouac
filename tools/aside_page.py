"""The pages beside the catalogue, the companions, the Steam Deck's plugins and the lab (aside.py), and what a sheet says of the companions of its homebrew.

A project is a line that opens. The companions' page has the few most followed of each device, and the lab's all it has, the
others behind a button. Each device has a page with all its companions: site/assets/aside.js takes from there those that a
choice asks for, so the first page stays light whatever their number."""
import json

import aside
import devices
import sheets
import site_art as art
from boreale_site import attribute
from site_parts import CONSOLES, by_letter, said, text, link, when

EACH = 2                    # projects a device shows at once
FEW = 5                     # devices that show some on the companions' page; the others are a line each, which leads to their page
# The names that are the same in every language; the others are texts (runs_<system>).
SYSTEMS = {"windows": "Windows", "macos": "macOS", "linux": "Linux", "android": "Android", "ios": "iOS", aside.DECK: "Steam\u00a0Deck"}
LOADER = "decky-loader"     # the sheet of what loads the Steam Deck's plugins


def is_plugin(one: dict) -> bool:
    """The Steam Deck's have pages of their own: they are too many for the companions' page."""
    return aside.DECK in one.get("serves", [])


def system(one: str, catalog: dict) -> str:
    return SYSTEMS.get(one) or catalog[f"runs_{one}"]


def listed(texts: list) -> str:
    return f'<ul class="aside-lines">{"".join(f"<li>{one}</li>" for one in texts)}</ul>'


def place(one: dict) -> str:
    """The page that has a companion: its first device's, or its purpose's for a plugin of the Steam Deck."""
    return f'companions/{aside.DECK}/{one["category"]}/' if is_plugin(one) else f'companions/{one["serves"][0]}/'


def card(one: dict, part: str, names: dict, language: str, catalog: dict, known: dict, home: str) -> str:
    """One project: a line with what it does, for which console and where it runs; opened, how far it is and where its author has it."""
    repository, lines = one["repository"], lambda field: [text(known.get(line, line)) for line in one.get(field, [])]
    consoles, plugin = [CONSOLES.get(console) or SYSTEMS[console] for console in one["serves" if part == "companions" else "consoles"]], is_plugin(one)
    facts, actions = [(catalog["mates_for"], ", ".join(consoles))] if len(consoles) > 1 else [], []     # one alone is the title above
    if part == "companions":
        if one.get("needs"):
            facts.append((catalog["mates_needs"], said(one, known, language, "needs")))
        if near := [f'<a href="{home}app/{name}/">{text(names[name])}</a>' for name in one.get("goes_with", []) if name in names]:
            facts.append((catalog["rel_works_with"], ", ".join(near)))
        files = [file for file in one["files"] if file.get("url")]
        if one["id"] != LOADER and (one.get("store") or plugin and files):
            facts.append((catalog["deck_install"], catalog["deck_store" if one.get("store") else "deck_file"]))
        if one.get("root"):
            facts.append((catalog["deck_rights"], catalog["deck_root"]))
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
    where = f'<small class="aside-for">{", ".join(consoles)}</small>'
    runs = f'<small>{runs_on(one, catalog)}</small>' if part == "companions" else ""
    if plugin:      # All of them are for the Steam Deck and run there: who made it says more.
        where, runs = "", f"<small>{owner}</small>"
    field = " ".join(one["serves" if part == "companions" else "consoles"])
    return (f'<li class="aside" id="{attribute(one["id"])}" data-for="{field}" data-need="{one.get("category", "")}" data-stars="{repository.get("stars", 0)}"><details><summary>{art.tile(one.get("category", "system"))}'
            f'<div><h3>{text(one["name"])}</h3><p>{said(one, known, language)}</p>{where}{runs}</div></summary>'
            f'<div class="aside-in">{"" if plugin else f'<p class="aside-by">{owner}</p>'}{left}{warns}{know}{does}'
            f'<dl>{"".join(f"<div><dt>{name}</dt><dd>{what}</dd></div>" for name, what in facts)}</dl><p class="aside-to">{"".join(actions)}</p></div></details></li>')


def runs_on(one: dict, catalog: dict) -> str:
    return ", ".join(dict.fromkeys(system(file["runs_on"], catalog) for file in one["files"]))


def group(console: str, cards: list, catalog: dict, apart: str = "") -> str:
    """A device's projects: the first ones, then the others when they are asked for, or the page they are on. Without a script too."""
    first = EACH if len(cards) > EACH + 1 else len(cards)       # No button for a single one.
    more = (f'<details class="aside-rest"><summary class="button">{catalog["s_more"].replace("{n}", str(len(cards) - first))}</summary><ul class="asides">{"".join(cards[first:])}</ul></details>'
            if len(cards) > first else "")
    if more and apart:
        more = f'<p class="aside-more"><a class="button" href="{apart}">{catalog["s_more"].replace("{n}", str(len(cards) - first))}<span class="sr">: {CONSOLES[console]}</span></a></p>'
    return (f'<section class="aside-of"><h2>{devices.drawn(console)}<span>{CONSOLES[console]} <small>{len(cards)}</small></span></h2>'
            f'<ul class="asides">{"".join(cards[:first])}</ul>{more}</section>')


def way_to(console: str, many: int, home: str) -> str:
    """A device further down: its name and how many it has, to its own page."""
    return f'<li><a href="{home}companions/{console}/">{devices.drawn(console)}<span>{CONSOLES[console]}</span> <small>{many}</small></a></li>'


def counts(those: list, field: str) -> str:
    """{device: {need: how many}}, "" for any: the page does not have them all to count."""
    found = {}
    for one in those:
        for console in ("", *one[field]):
            for need in {"", one.get("category", "")}:
                held = found.setdefault(console, {})
                held[need] = held.get(need, 0) + 1
    return attribute(json.dumps(found, separators=(",", ":"), sort_keys=True))


def filters(those: list, field: str, catalog: dict, apart: bool = False) -> str:
    """The device, then the need. Shown by aside.js. `apart`: the others are on each device's page."""
    served = [(key, name) for key, name in CONSOLES.items() if any(key in one[field] for one in those)]
    choice = "".join(f'<label><input type="radio" name="console" value="{key}"{"" if key else " checked"}><span>{devices.drawn(key or "all")}{name}</span></label>'
                     for key, name in [("", catalog["console_all"]), *served])
    needs = sorted({one["category"] for one in those if one.get("category")}, key=lambda key: catalog[f"cat_{key}"].lower())
    chips = "".join(f'<label class="chip"><input type="radio" name="category" value="{key}"{"" if key else " checked"}><span>{name} <small></small></span></label>'
                    for key, name in [("", catalog["console_all"]), *((key, catalog[f"cat_{key}"]) for key in needs)])
    return (f'<form class="aside-filters" data-audience="filter" aria-label="{attribute(catalog["filters_label"])}" data-counts="{counts(those, field)}"{" data-apart" if apart else ""} hidden>'
            f'<fieldset class="devices"><legend class="sr">{catalog["console_label"]}</legend><div class="devices-row">{choice}</div></fieldset>'
            + (f'<fieldset class="chips"><legend class="sr">{catalog["filter_category"]}</legend>{chips}</fieldset>' if needs else "") + "</form>")


def followed(index: dict, part: str) -> list:
    """A part's projects without the plugins, the most followed first."""
    return sorted((one for one in index.get(part, []) if not is_plugin(one)), key=lambda one: (-one["repository"].get("stars", 0), one["name"].lower()))


def served(index: dict) -> dict:
    """{device: its companions, the most followed first}, in the site's order."""
    found = followed(index, "companions")
    return {console: those for console in CONSOLES if (those := [one for one in found if console in one["serves"]])}


def device_page(index: dict, console: str, language: str, catalog: dict, known: dict, home: str) -> dict:
    """Every companion for one device, those that serve another first too."""
    those, names = served(index)[console], {app["id"]: app["name"] for app in index["apps"]}
    return {
        "hero": f'<section class="hero hero-inner">\n    <p class="trail-line"><a href="{home}companions/">{catalog["mates_title"]}</a></p>\n    <h1>{CONSOLES[console]}</h1>\n    <p class="lede">{catalog["mates_lede"]}</p>\n  </section>',
        "drawings": "", "note": "", "filters": "",
        "all": f'<ul class="asides">{"".join(card(one, "companions", names, language, catalog, known, home) for one in those)}</ul>',
    }


def page(index: dict, part: str, language: str, catalog: dict, known: dict, home: str) -> dict:
    """Every project of a part, under the first console each is for, the most followed first."""
    names, field = {app["id"]: app["name"] for app in index["apps"]}, "serves" if part == "companions" else "consoles"
    key, found, apart = {"companions": "mates", "lab": "lab"}[part], followed(index, part), part == "companions"
    under = {console: cards for console in CONSOLES if (cards := [card(one, part, names, language, catalog, known, home) for one in found if one[field][0] == console])}
    open_ = list(under)[:FEW] if apart else list(under)
    others = "".join(way_to(console, len(those), home) for console, those in served(index).items() if console not in open_) if apart else ""
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog[f"{key}_title"]}</h1>\n    <p class="lede">{catalog[f"{key}_lede"]}</p>\n  </section>',
        "note": f'<p class="aside-note">{art.NOTE}<span>{catalog["lab_note"]}</span></p>' if part == "lab" else way_in(index, catalog, home),
        "drawings": devices.symbols("all"), "filters": filters(found, field, catalog, apart) if found else "",
        "all": "".join(group(console, under[console], catalog, f"{home}companions/{console}/" if apart else "") for console in open_)
               + (f'<ul class="aside-devices">{others}</ul>' if others else ""),
    }


def plugins(index: dict) -> dict:
    """{what they are for: the Steam Deck's plugins, the most followed first}, in the catalogue's order."""
    found = sorted((one for one in index.get("companions", []) if is_plugin(one)), key=lambda one: (-one["repository"].get("stars", 0), one["name"].lower(), one["id"]))
    return {category: those for category in sheets.CATEGORIES if (those := [one for one in found if one["category"] == category])}


def counted(those: list, catalog: dict) -> str:
    """How many plugins these are; what loads them is not one."""
    return catalog["deck_count"].replace("{n}", str(sum(one["id"] != LOADER for one in those)))


def way_in(index: dict, catalog: dict, home: str) -> str:
    """On the companions' page: the way to the Steam Deck's plugins, which are too many for it."""
    if not (all_of := [one for those in plugins(index).values() for one in those]):
        return ""
    return (f'<ul class="kinds"><li><a href="{home}companions/{aside.DECK}/"><strong>{catalog["deck_title"]}</strong><span>{catalog["deck_lede"]}</span>'
            f'<small>{counted(all_of, catalog)}</small></a></li></ul>')


def plugins_page(index: dict, language: str, catalog: dict, known: dict, home: str) -> dict:
    """The Steam Deck's plugins: by what they are for, then every name with a field to find one."""
    kinds, here = plugins(index), f"{home}companions/{aside.DECK}/"
    where = {one["id"]: f"{here}{category}/#{one['id']}" for category, those in kinds.items() for one in those}
    found = sorted((one for those in kinds.values() for one in those), key=lambda one: (one["name"].lower(), one["id"]))
    first = f'<p class="aside-note">{art.NOTE}<span>{catalog["deck_first"].replace("{loader}", f'<a href="{where[LOADER]}">Decky Loader</a>')}</span></p>' if LOADER in where else ""
    cards = "".join(f'<li><a href="{here}{category}/"><strong>{catalog[f"cat_{category}"]}</strong><small>{counted(those, catalog)}</small></a></li>' for category, those in kinds.items())
    lines = [(one["name"], f'<li><a href="{where[one["id"]]}">{text(one["name"])}</a><p>{said(one, known, language)}</p></li>') for one in found]
    return {
        "hero": f'<section class="hero hero-inner">\n    <p class="trail-line"><a href="{home}companions/">{catalog["mates_title"]}</a></p>\n    <h1>{catalog["deck_title"]}</h1>\n    <p class="lede">{catalog["deck_lede"]}</p>\n  </section>',
        "kinds": f'<section class="section" id="projects">{first}<div class="section-head"><h2>{catalog["deck_by"]}</h2></div><ul class="kinds">{cards}</ul></section>' if cards else "",
        "names": f'<section class="section plugins" id="all"><div class="section-head"><h2>{catalog["deck_all"]}</h2></div>{by_letter(lines, catalog, catalog["deck_find"], catalog["deck_count"])}</section>',
    }


def kind_page(index: dict, category: str, language: str, catalog: dict, known: dict, home: str) -> dict:
    """The Steam Deck's plugins for one purpose, each with all its sheet says."""
    those = plugins(index)[category]
    return {
        "hero": f'<section class="hero hero-inner">\n    <p class="trail-line"><a href="{home}companions/{aside.DECK}/">{catalog["deck_title"]}</a></p>\n    <h1>{catalog[f"cat_{category}"]}</h1>\n    <p class="lede">{counted(those, catalog)}</p>\n  </section>',
        "drawings": "", "note": "", "filters": "",
        "all": f'<ul class="asides">{"".join(card(one, "companions", {}, language, catalog, known, home) for one in those)}</ul>',
    }


def beside(app: dict, index: dict, catalog: dict, home: str) -> str:
    """On a homebrew's sheet: the companions that go with it."""
    return "".join(f'<li><a href="{home}{place(one)}#{one["id"]}">{text(one["name"])}</a> <small>{runs_on(one, catalog)}</small></li>'
                   for one in index.get("companions", []) if app["id"] in one.get("goes_with", []))
