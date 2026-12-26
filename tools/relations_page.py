"""What the site shows of how homebrews relate (tools/relations.py): what to use instead
of one that no longer keeps up, what it needs, its other consoles, those like it, and
the page of each author.

An index made before the relations has none of its fields: nothing is shown then.
"""
import json
import re
from pathlib import Path

import aside_page
import devices
import compare_page
import relations
import site_art as art
from boreale_site import attribute, landscape
from site_parts import CONSOLES, by_letter, day, fold, kept, left, level_mark, link, listing, marks, on, row, site_root, said, states, text, tile

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = 1
FORKS = 4                   # forks under a sheet; the rest opens
NAMED = 3                   # homebrews it works with, named while that part of its sheet is closed
SHOWN = 3                   # similar ones under a sheet; the rest opens
CARD = 5                    # icons on an author's card
MANY = 12                   # authors with a card; the letters have them all


def links(app: dict, kind: str) -> list:
    return (app.get("links") or {}).get(kind, [])


@kept
def by_id(index: dict) -> dict:
    return {app["id"]: app for app in index["apps"]}


# ---- One homebrew named in a line.

def mate(one: dict, apps: dict, home: str, root: str, more: str = "") -> str:
    """A homebrew with its icon, to its sheet; one without a sheet to its project, or only named."""
    if one.get("id") in apps:
        app = apps[one["id"]]
        return f'<a class="mate" href="{home}app/{app["id"]}/">{tile(app, root)}<span>{text(app["name"])}{f" <small>{more}</small>" if more else ""}</span></a>'
    if "id" in one:                       # Its sheet left since.
        return ""
    return f'<a href="{link(one["url"])}">{text(one["name"])}</a>' if one.get("url") else f'<span class="named">{text(one["name"])}</span>'


def proof(one: dict, catalog: dict, name: str) -> str:
    """Where its author says so."""
    return (f'<a class="proof" href="{link(one["source"])}" title="{attribute(one["quote"])}">{catalog["qual_proof"]}<span class="sr">: {text(name)}</span></a>'
            if one.get("quote") and one.get("source") else "")


def names_of(one: dict, apps: dict) -> str:
    return apps[one["id"]]["name"] if one.get("id") in apps else one.get("name", "")


def where(app: dict) -> str:
    return ", ".join(CONSOLES[file["console"]] for file in app["files"])


# ---- At the top of a sheet.

def versions(app: dict, index: dict, catalog: dict, home: str) -> str:
    """The same project's sheets for other consoles, beside its name."""
    apps = by_id(index)
    others = [apps[one["id"]] for one in links(app, "versions") if one["id"] in apps]
    if not others:
        return ""
    order = list(CONSOLES)
    all_ = sorted([app, *others], key=lambda one: order.index(one["files"][0]["console"]))
    inside = "".join(f'<a href="{home}app/{one["id"]}/"{" aria-current=\"page\"" if one is app else ""}>{where(one)}</a>' for one in all_)
    return f'<nav class="pick versions-pick" aria-label="{attribute(catalog["rel_versions"])}">{inside}</nav>'


def instead(app: dict, index: dict, language: str, catalog: dict, home: str) -> str:
    """Under its state, when nobody looks after it any more or it may crash: why, and what takes its place."""
    state, found, apps = app.get("upkeep") or {}, links(app, "replacements"), by_id(index)
    ended = left(app)
    if not ended and not found:
        return ""
    why = ""
    if ended:
        named = any(one["how"] == "successor" for one in found)
        key = "rel_archived" if state["state"] == "archived" else "rel_ended" if named else "rel_quiet"
        why = f'<p>{catalog[key].replace("{date}", day(app["repository"]["pushed"], language))}</p>'
    lines, root = [], site_root(home, language)
    for one in found:
        if f"rel_how_{one['how']}" not in catalog:
            continue
        other = apps.get(one.get("id"))
        if "id" in one and not other:
            continue
        how = f'<span>{catalog[f"rel_how_{one["how"]}"]}</span>{proof(one, catalog, names_of(one, apps))}'
        # What would be a reason not to take it is said here, not found out on its own sheet.
        known = f'{states(other, catalog) if one["how"] == "successor" else ""}{level_mark(other, catalog, drawn=False)}{marks(other, catalog)}' if other else ""
        too = f'<p class="left-too">{catalog["rel_too_archived" if other["upkeep"]["state"] == "archived" else "rel_too_quiet"]}</p>' if other and left(other) else ""
        lines.append(f'<li>{mate(one, apps, home, root)}<small>{how}{known}</small>{too}</li>')
    way = compare_page.way(app, [apps[one["id"]] for one in found if one.get("id") in apps])
    compare = f'<p><a class="textlink" href="{home}{way}">{catalog["cmp_do"]}</a></p>' if way else ""
    title = catalog["rel_left"] if ended else catalog["rel_instead"]
    body = (f'<h3>{catalog["rel_instead"]}</h3>' if ended else "") + f'<ul>{"".join(lines)}</ul>{compare}' if lines else f'<p>{catalog["rel_nothing"]}</p>'
    return f'<section class="instead" aria-labelledby="instead"><h2 id="instead">{title}</h2>{why}{body}</section>'


def fork_of(app: dict, index: dict, language: str, catalog: dict, known: dict, home: str) -> str:
    """On a fork's sheet, under what it does: what it was made from, and what it adds to it."""
    apps, lines = by_id(index), []
    for one in links(app, "fork_of"):
        name = names_of(one, apps)
        way = f"{home}app/{one['id']}/" if one.get("id") in apps else link(one["url"]) if one.get("url") else ""
        if not name:                      # Its original's sheet left since.
            continue
        origin = f'<a href="{way}">{text(name)}</a>' if way else text(name)
        lines.append(f'<p class="fork-of"><strong>{catalog["rel_fork_of"].replace("{name}", origin)}</strong> <span>{said(one, known, language, "adds")}</span> {proof(one, catalog, name)}</p>')
    return "".join(lines)


def forks(app: dict, index: dict, language: str, catalog: dict, known: dict, home: str) -> str:
    """On the original's sheet: its forks, each with who makes it, what it adds and its state. The index gives the order."""
    apps, root, lines = by_id(index), site_root(home, language), []
    for one in links(app, "forks"):
        if not (other := apps.get(one["id"])):
            continue
        facts = f'{states(other, catalog)}{level_mark(other, catalog, drawn=False)}{marks(other, catalog)}{proof(one, catalog, other["name"])}'
        lines.append(f'<li>{mate(one, apps, home, root, text(login_of(other)))}<p>{said(one, known, language, "adds")}</p><small>{facts}</small></li>')
    if not lines:
        return ""
    shown, rest = lines[:FORKS], lines[FORKS:]
    folded = f'<details class="more-apps"><summary>{catalog["s_more"].replace("{n}", str(len(rest)))}</summary><ul class="forks">{"".join(rest)}</ul></details>' if rest else ""
    return (f'<section class="section split" id="forks">\n    <div class="section-head"><h2>{catalog["s_forks"]}</h2><p>{catalog["rel_forks_text"]}</p></div>\n    '
            f'<div><ul class="forks">{"".join(shown)}</ul>{folded}</div>\n  </section>')


def after(app: dict, names: dict) -> dict:
    """What the camp says of one that is no longer kept up: its author's successor, or else what can take its place.
    `names`: {id: homebrew}. `too`: that successor is no longer kept up either."""
    found = [(one["how"], names[one["id"]] if one.get("id") in names else {"name": one.get("name", "")}) for one in links(app, "replacements")]
    named = [one for how, one in found if how == "successor" and one["name"]]
    return {"after": named[0]["name"] if named else "", "too": bool(named) and left(named[0]), "instead": "" if named else ", ".join(one["name"] for _, one in found if one["name"])}


# ---- What it needs, and what goes with it.

def needs(app: dict, index: dict, language: str, catalog: dict, home: str) -> str:
    apps, root, rows = by_id(index), site_root(home, language), []

    def line(key: str, kind: str, more=lambda one: "") -> None:
        items = [f'<li>{said}{proof(one, catalog, names_of(one, apps))}</li>' for one in links(app, kind) if (said := mate(one, apps, home, root, more(one)))]
        if items:
            shown, rest = items[:8], items[8:]
            folded = f'<details><summary>{catalog["s_more"].replace("{n}", str(len(rest)))}</summary><ul class="mates">{"".join(rest)}</ul></details>' if rest else ""
            rows.append((catalog[key], f'<ul class="mates">{"".join(shown)}</ul>{folded}'))

    wanted = []
    for need in links(app, "needs"):
        any_of = [said for one in need["any"] if (said := mate(one, apps, home, root))]
        if any_of:
            between = f' <span class="or">{catalog["rel_or"]}</span> '
            wanted.append(f'<li>{between.join(any_of)}{proof(need, catalog, names_of(need["any"][0], apps))}</li>')
    if wanted:
        rows.append((catalog["rel_needs"], f'<ul class="mates needs-list">{"".join(wanted)}</ul>'))
    line("rel_needed_by", "needed_by")
    line("rel_works_with", "works_with")
    same = [one for one in links(app, "conflicts") if one.get("same_module") and one["id"] in apps]
    others = [one for one in links(app, "conflicts") if not one.get("same_module")]
    if same or others:
        clash = "".join(f'<li>{mate(one, apps, home, root)}{proof(one, catalog, names_of(one, apps))}</li>' for one in [*same, *others])
        why = f'<p class="section-text">{catalog["rel_same_module"]}</p>' if same else ""
        rows.append((f'<span class="noted">{art.NOTE}{catalog["rel_conflicts"]}</span>', f'<ul class="mates">{clash}</ul>{why}'))
    line("rel_port_of", "port_of")
    line("rel_ports", "ports", lambda one: where(apps[one["id"]]))
    if near := aside_page.beside(app, index, catalog, home):
        rows.append((catalog["mates_sheet"], f'<ul class="mates">{near}</ul>'))
    if not rows:
        return ""
    names = [name for kind in ("needed_by", "works_with", "port_of", "ports") for one in links(app, kind) if (name := names_of(one, apps))]
    names = [name for need in links(app, "needs") if need["any"] and (name := names_of(need["any"][0], apps))] + names
    return fold("around", catalog["rel_title"], landscape.rows(rows), ", ".join(map(text, dict.fromkeys(names).keys() if len(set(names)) <= NAMED else list(dict.fromkeys(names))[:NAMED])))


# ---- Those like it.

def alike(app: dict, index: dict) -> list:
    """The best rated first, then the closest: the index gives the order."""
    apps = by_id(index)
    return [apps[one["id"]] for one in links(app, "similar") if one["id"] in apps]


def similar(app: dict, index: dict, language: str, catalog: dict, known: dict, home: str) -> str:
    found = alike(app, index)
    if not found:
        return ""
    consoles = {file["console"] for file in app["files"]}
    console = next(iter(consoles)) if len(consoles) == 1 else ""
    show = lambda some: listing(some, language, catalog, known, home, console=console)   # noqa: E731
    rest = f'<details class="more-apps"><summary>{catalog["s_more"].replace("{n}", str(len(found) - SHOWN))}</summary>{show(found[SHOWN:])}</details>' if len(found) > SHOWN else ""
    return (f'<section class="section" id="also">\n    <div class="section-head"><h2>{catalog["rel_similar"]}</h2><p>{catalog["rel_similar_text"]}</p>'
            f'<p><a class="button" href="{home}{compare_page.way(app, found)}">{catalog["cmp_do"]}</a></p></div>\n    '
            f'{show(found[:SHOWN])}{rest}\n  </section>')


# ---- The authors.

def slug(login: str) -> str:
    return login.lower()


def former(path: Path = ROOT / "authors.json") -> dict:
    """The names an account had before, by its name of today (authors.json)."""
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    return {slug(one["login"]): one["was"] for one in data["authors"]} if data.get("schema") == SCHEMA else {}


def login_of(app: dict) -> str:
    return app["repository"]["name"].split("/")[0]


@kept
def authors(index: dict) -> dict:
    """{address: {login, kind, own, others, shared}}: their projects, those made from someone else's, those they had a hand in."""
    found = {}
    entry = lambda login: found.setdefault(slug(login), {"login": login, "kind": None, "own": [], "others": [], "shared": []})   # noqa: E731
    for app in index["apps"]:
        one = entry(login_of(app))
        one["kind"] = (app.get("owner") or {}).get("kind")
        made_from = links(app, "fork_of") or links(app, "port_of") or (app.get("life") or {}).get("origin")
        one["others" if made_from else "own"].append(app)
        for other in app.get("authors", []):
            if slug(other["login"]) != slug(login_of(app)):
                entry(other["login"])["shared"].append(app)
    for one in found.values():
        for kind in ("own", "others", "shared"):
            one[kind].sort(key=lambda app: (*relations.merit({"upkeep": {"state": "", "crashes": False}, **app}), app["name"].lower()))
    return {name: one for name, one in sorted(found.items(), key=lambda pair: pair[1]["login"].lower()) if re.fullmatch(r"[a-z0-9-]+", name)}


def all_of(one: dict) -> list:
    return [*one["own"], *one["others"], *one["shared"]]


@kept
def paged(index: dict) -> dict:
    """The authors with a page: those of several homebrews. One homebrew is what its sheet already says."""
    return {name: one for name, one in authors(index).items() if len(all_of(one)) > 1}


def moves(index: dict) -> dict:
    """{an account's former name: the author who has a page under today's}."""
    everyone = authors(index)
    return {slug(old): one for name, one in paged(index).items() for old in former().get(name, []) if slug(old) not in everyone}


def to(login: str, index: dict, home: str) -> str:
    """Where an author's name leads: their page, or their account."""
    return f"{home}author/{slug(login)}/" if slug(login) in paged(index) else f"https://github.com/{text(login)}"


def co_authors(app: dict, index: dict, catalog: dict, home: str) -> str:
    """Those the project names beside its owner."""
    named = [f'<a href="{to(one["login"], index, home)}">{text(one["login"])}</a>' for one in app.get("authors", []) if slug(one["login"]) != slug(login_of(app))]
    return f' <span class="with">{catalog["rel_with"].replace("{names}", ", ".join(named))}</span>' if named else ""


SORTED = 4                  # homebrews from which an author's page can be put in another order


def author_lists(one: dict, language: str, catalog: dict, known: dict, home: str) -> str:
    """An author's homebrews as a list shows them; written once for every language (once.py). With enough of them, the orders
    a console's list has (sheet.js): each row says its points for that."""
    orders = "".join(f'<option value="{value}">{catalog[words]}</option>' for value, words in (("", "sort_level"), ("popularity", "s_sort"), ("date", "sort_date"), ("name", "sort_name")))
    sort = f'<form class="author-sort"><label class="sort"><span>{catalog["sort_label"]}</span><select name="sort">{orders}</select></label></form>' if len(all_of(one)) >= SORTED else ""
    parts = []
    for key in ("own", "others", "shared"):
        if one[key]:
            lede = f'<p>{catalog[f"aut_{key}_text"]}</p>' if key != "own" else ""
            rows = "\n".join(row(app, language, catalog, known, home, data={"points": (app.get("popularity") or {}).get("points", 0)}) for app in one[key])
            parts.append(f'<section class="section" id="{key}">\n    <div class="section-head"><h2>{catalog[f"aut_{key}"]}</h2>{lede}</div>\n    '
                         f'{sort if not parts else ""}<ul class="apps">{rows}</ul>\n  </section>')
    return "\n  ".join(parts)


def author_page(one: dict, index: dict, language: str, catalog: dict, known: dict, home: str) -> dict:
    """What an author's page holds in its own language: who it is, and what each homebrew does. sheet.js brings author_lists()."""
    was = former().get(slug(one["login"]), [])
    count = catalog["found"].replace("{n}", f"<b>{len(all_of(one))}</b>")
    consoles = ", ".join(name for key, name in CONSOLES.items() if on(all_of(one), key))
    kind = f'{catalog["aut_group"]} · ' if one["kind"] == "organisation" else ""
    parts = []
    for key in ("own", "others", "shared"):
        if one[key]:
            names = "".join(f'<li><a href="{home}app/{app["id"]}/">{text(app["name"])}</a> <span>{said(app, known, language)}</span></li>' for app in one[key])
            parts.append(f'<section class="section others"><h2>{catalog[f"aut_{key}"]}</h2><ul>{names}</ul></section>')
    return {
        "hero": f'<section class="hero hero-inner author">\n    <p class="trail-line"><a href="{home}authors/">{catalog["aut_title"]}</a></p>\n    <h1>{text(one["login"])}</h1>\n'
                f'    <p class="lede">{kind}{count} · {consoles}</p>\n'
                + (f'    <p class="was">{catalog["aut_was"].replace("{names}", ", ".join(map(text, was)))}</p>\n' if was else "")
                + f'    <div class="actions"><a class="button" href="https://github.com/{text(one["login"])}">{catalog["aut_github"]}</a></div>\n  </section>',
        "others": "\n  ".join(parts),
    }


def author_line(one: dict, page: bool, home: str) -> str:
    """An author among all of them: the way to their page, or to their only homebrew. The field finds them by the name of each of
    their homebrews and by the names they had before too."""
    if not page:
        app = all_of(one)[0]
        return f'<li><span>{text(one["login"])}</span> <a class="made" href="{home}app/{app["id"]}/">{text(app["name"])}</a></li>'
    words = attribute(" ".join([*(text(app["name"]) for app in all_of(one)), *map(text, former().get(slug(one["login"]), []))]))
    return f'<li data-find="{words}"><a href="{home}author/{slug(one["login"])}/">{text(one["login"])}</a> <small>{len(all_of(one))}</small></li>'


def cards(those: list, catalog: dict, home: str, root: str, console: str = "") -> str:
    """Those with the most homebrews, for a console when one is named: their icons, their name, how many."""
    made = [(one, on(all_of(one), console) if console else all_of(one)) for one in those]
    many = sorted(((one, apps) for one, apps in made if len(apps) > 1), key=lambda pair: (-len(pair[1]), pair[0]["login"].lower()))[:MANY]
    return "".join(f'<li><a href="{home}author/{slug(one["login"])}/"><span class="icons">{"".join(tile(app, root) for app in apps[:CARD])}</span>'
                   f'<strong>{text(one["login"])}</strong> <span>{catalog["found"].replace("{n}", str(len(apps)))}</span></a></li>' for one, apps in many)


def authors_on(index: dict, console: str, catalog: dict, home: str, root: str) -> dict:
    """What the authors' page shows of one console, written once for every language (authors/<console>.json): how many
    homebrews each author has for it, and the cards of those with the most."""
    found = {name: len(on(all_of(one), console)) for name, one in authors(index).items()}
    return {"authors": {name: many for name, many in found.items() if many}, "cards": cards(list(paged(index).values()), catalog, home, root, console)}


def authors_page(index: dict, language: str, catalog: dict, home: str) -> dict:
    """Everyone by letter, with a field to find one and the devices to keep those of one; and those with the most homebrews,
    with their icons."""
    everyone, root, own = authors(index), site_root(home, language), paged(index)
    shown = cards(list(own.values()), catalog, home, root)
    lines = [(one["login"], author_line(one, name in own, home)) for name, one in everyone.items()]
    choice = devices.symbols("all") + devices.choice(index["apps"], catalog, every=True)
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["aut_title"]}</h1>\n    <p class="lede">{catalog["aut_lede"]}</p>\n  </section>',
        "all": f'<section class="section" id="all">\n    <div class="section-head"><h2>{catalog["aut_all"]}</h2></div>\n    {by_letter(lines, catalog, catalog["aut_find"], catalog["aut_found"], choice, f"{root}authors/")}\n  </section>',
        "many": f'<section class="section" id="many">\n    <div class="section-head"><h2>{catalog["aut_many"]}</h2></div>\n    <ul class="author-cards">{shown}</ul>\n  </section>' if shown else "",
    }


def moved(login: str) -> str:
    """The page at an account's former name: it sends to today's."""
    to = f"../{slug(login)}/"
    return (f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><title>{text(login)} · Bivouac</title><meta name="robots" content="noindex">'
            f'<meta name="referrer" content="no-referrer"><meta http-equiv="refresh" content="0; url={to}"></head><body><p><a href="{to}">{text(login)}</a></p></body></html>\n')
