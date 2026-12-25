"""The two pages beside the catalogue, the companions and the lab (aside.py), and what a sheet says of the companions of its homebrew."""
import sheets
import site_art as art
from boreale_site import attribute
from site_parts import CONSOLES, said, text, link, when

# The names that are the same in every language; the others are texts (runs_<system>).
SYSTEMS = {"windows": "Windows", "macos": "macOS", "linux": "Linux", "android": "Android", "ios": "iOS"}


def system(one: str, catalog: dict) -> str:
    return SYSTEMS.get(one) or catalog[f"runs_{one}"]


def listed(texts: list) -> str:
    return f'<ul class="aside-lines">{"".join(f"<li>{one}</li>" for one in texts)}</ul>'


def card(one: dict, part: str, names: dict, language: str, catalog: dict, known: dict, home: str) -> str:
    """One project: what it does, for which console, where it runs or how far it is, and where its author has it."""
    repository, lines = one["repository"], lambda field: [text(known.get(line, line)) for line in one.get(field, [])]
    consoles = [CONSOLES[console] for console in one["serves" if part == "companions" else "consoles"]]
    facts, actions = [(catalog["mates_for"], ", ".join(consoles))] if len(consoles) > 1 else [], []     # one alone is the section's title
    if part == "companions":
        facts.insert(0, (catalog["mates_runs"], ", ".join(dict.fromkeys(system(file["runs_on"], catalog) for file in one["files"]))))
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
    warns = "".join(f'<p class="aside-know">{art.WARNING}<span><strong>{catalog[f"warns_{kind}_title"]}</strong><br>{catalog[f"warns_{kind}_text"]}</span></p>' for kind in one.get("warns", []) if kind in sheets.WARNS)
    know = f'<p class="aside-know">{said(one, known, language, "know")}</p>' if one.get("know") else ""
    left = f'<p class="aside-know">{art.WARNING}{catalog["rel_archived"]}</p>' if repository["archived"] else ""
    owner = catalog["by"].replace("{author}", text(repository["name"].split("/")[0]))
    return (f'<li class="aside" id="{attribute(one["id"])}"><h3>{text(one["name"])}</h3><p class="aside-by">{owner}</p><p>{said(one, known, language)}</p>{left}{warns}{know}{does}'
            f'<dl>{"".join(f"<div><dt>{name}</dt><dd>{what}</dd></div>" for name, what in facts)}</dl><p class="aside-to">{"".join(actions)}</p></li>')


def page(index: dict, part: str, language: str, catalog: dict, known: dict, home: str) -> dict:
    """Every project of a part, under the first console each is for."""
    names, field = {app["id"]: app["name"] for app in index["apps"]}, "serves" if part == "companions" else "consoles"
    key, found = {"companions": "mates", "lab": "lab"}[part], sorted(index.get(part, []), key=lambda one: one["name"].lower())
    under = [(name, [one for one in found if one[field][0] == console]) for console, name in CONSOLES.items()]
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog[f"{key}_title"]}</h1>\n    <p class="lede">{catalog[f"{key}_lede"]}</p>\n  </section>',
        "note": f'<p class="aside-note">{art.WARNING}<span>{catalog["lab_note"]}</span></p>' if part == "lab" else "",
        "all": "".join(f'<section class="section"><div class="section-head"><h2>{name}</h2></div><ul class="asides">'
                       f'{"".join(card(one, part, names, language, catalog, known, home) for one in those)}</ul></section>' for name, those in under if those),
    }


def beside(app: dict, index: dict, catalog: dict, home: str) -> str:
    """On a homebrew's sheet: the companions that go with it."""
    return "".join(f'<li><a href="{home}companions/#{one["id"]}">{text(one["name"])}</a> <small>{", ".join(dict.fromkeys(system(file["runs_on"], catalog) for file in one["files"]))}</small></li>'
                   for one in index.get("companions", []) if app["id"] in one.get("goes_with", []))
