"""The pages beside the catalogue, the companions, the Steam Deck's plugins and the lab (aside.py), and what a sheet says of the companions of its homebrew."""
import aside
import sheets
import site_art as art
from boreale_site import attribute
from site_parts import CONSOLES, by_letter, said, text, link, when

# The names that are the same in every language; the others are texts (runs_<system>).
SYSTEMS = {"windows": "Windows", "macos": "macOS", "linux": "Linux", "android": "Android", "ios": "iOS", aside.DECK: "Steam\u00a0Deck"}
LOADER = "decky-loader"         # the sheet of what loads the others


def system(one: str, catalog: dict) -> str:
    return SYSTEMS.get(one) or catalog[f"runs_{one}"]


def listed(texts: list) -> str:
    return f'<ul class="aside-lines">{"".join(f"<li>{one}</li>" for one in texts)}</ul>'


def card(one: dict, part: str, names: dict, language: str, catalog: dict, known: dict, home: str) -> str:
    """One project: what it does, for which console, where it runs or how far it is, and where its author has it."""
    repository, lines = one["repository"], lambda field: [text(known.get(line, line)) for line in one.get(field, [])]
    consoles, plugin = [CONSOLES.get(console) or SYSTEMS[console] for console in one["serves" if part == "companions" else "consoles"]], "category" in one
    facts, actions = [(catalog["mates_for"], ", ".join(consoles))] if len(consoles) > 1 else [], []     # one alone is the section's title
    if part == "companions":
        if not plugin:      # They all run on the Steam Deck.
            facts.insert(0, (catalog["mates_runs"], ", ".join(dict.fromkeys(system(file["runs_on"], catalog) for file in one["files"]))))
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
    return (f'<li class="aside" id="{attribute(one["id"])}"><h3>{text(one["name"])}</h3><p class="aside-by">{owner}</p><p>{said(one, known, language)}</p>{left}{warns}{know}{does}'
            f'<dl>{"".join(f"<div><dt>{name}</dt><dd>{what}</dd></div>" for name, what in facts)}</dl><p class="aside-to">{"".join(actions)}</p></li>')


def page(index: dict, part: str, language: str, catalog: dict, known: dict, home: str) -> dict:
    """Every project of a part, under the first console each is for."""
    names, field = {app["id"]: app["name"] for app in index["apps"]}, "serves" if part == "companions" else "consoles"
    key, found = {"companions": "mates", "lab": "lab"}[part], sorted((one for one in index.get(part, []) if "category" not in one), key=lambda one: one["name"].lower())
    under = [(name, [one for one in found if one[field][0] == console]) for console, name in CONSOLES.items()]
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog[f"{key}_title"]}</h1>\n    <p class="lede">{catalog[f"{key}_lede"]}</p>\n  </section>',
        "note": f'<p class="aside-note">{art.NOTE}<span>{catalog["lab_note"]}</span></p>' if part == "lab" else way_in(index, catalog, home),
        "all": "".join(f'<section class="section"><div class="section-head"><h2>{name}</h2></div><ul class="asides">'
                       f'{"".join(card(one, part, names, language, catalog, known, home) for one in those)}</ul></section>' for name, those in under if those),
    }


def plugins(index: dict) -> dict:
    """{what they are for: the Steam Deck's plugins, by name}, in the catalogue's order."""
    found = sorted((one for one in index.get("companions", []) if "category" in one), key=lambda one: (one["name"].lower(), one["id"]))
    return {category: those for category in sheets.CATEGORIES if (those := [one for one in found if one["category"] == category])}


def counted(those: list, catalog: dict) -> str:
    """How many plugins these are; what loads them is not one."""
    return catalog["deck_count"].replace("{n}", str(sum(one["id"] != LOADER for one in those)))


def way_in(index: dict, catalog: dict, home: str) -> str:
    """On the companions' page: the way to the Steam Deck's plugins, which are too many for it."""
    if not (all_of := [one for those in plugins(index).values() for one in those]):
        return ""
    return (f'<section class="section"><ul class="kinds"><li><a href="{home}companions/{aside.DECK}/"><strong>{catalog["deck_title"]}</strong><span>{catalog["deck_lede"]}</span>'
            f'<small>{counted(all_of, catalog)}</small></a></li></ul></section>')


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
        "note": first,
        "kinds": f'<section class="section"><div class="section-head"><h2>{catalog["deck_by"]}</h2></div><ul class="kinds">{cards}</ul></section>' if cards else "",
        "names": f'<section class="section plugins" id="all"><div class="section-head"><h2>{catalog["deck_all"]}</h2></div>{by_letter(lines, catalog, catalog["deck_find"], catalog["deck_count"])}</section>',
    }


def kind_page(index: dict, category: str, language: str, catalog: dict, known: dict, home: str) -> dict:
    """The Steam Deck's plugins for one purpose, each with all its sheet says."""
    those = plugins(index)[category]
    return {
        "hero": f'<section class="hero hero-inner">\n    <p class="trail-line"><a href="{home}companions/{aside.DECK}/">{catalog["deck_title"]}</a></p>\n    <h1>{catalog[f"cat_{category}"]}</h1>\n  </section>',
        "note": "",
        "all": f'<section class="section"><div class="section-head"><h2>{counted(those, catalog)}</h2></div><ul class="asides">{"".join(card(one, "companions", {}, language, catalog, known, home) for one in those)}</ul></section>',
    }


def beside(app: dict, index: dict, catalog: dict, home: str) -> str:
    """On a homebrew's sheet: the companions that go with it."""
    return "".join(f'<li><a href="{home}companions/#{one["id"]}">{text(one["name"])}</a> <small>{", ".join(dict.fromkeys(system(file["runs_on"], catalog) for file in one["files"]))}</small></li>'
                   for one in index.get("companions", []) if app["id"] in one.get("goes_with", []))
