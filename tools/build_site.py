#!/usr/bin/env python3
"""Bivouac's website (site/README.md), made from the data branch.

    tools/build_site.py <out-dir> <data-dir>

<data-dir> holds index.json (docs/format.md). SITE_URL is where the site will be
served (its sites.json address by default), SITE_NOINDEX=1 keeps a preview out of
search engines, SITE_OFFLINE=1 asks nothing of GitHub about the menu's versions.

Python's standard library and library/boreale-site only.
"""
import html
import json
import os
import re
import shutil
import sys
from datetime import date
from itertools import groupby
from pathlib import Path
from urllib.parse import quote, urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "library" / "boreale-site"), str(ROOT / "tools")]
import boreale_site as boreale  # noqa: E402
import site_art as art  # noqa: E402
from boreale_site import CODES, LANGUAGES, attribute, fill, folder, html_lang, landscape  # noqa: E402

SITE = ROOT / "site"
SCHEMA = 1
GITHUB = "https://github.com/boreale-labs/Bivouac"
ADDRESS = "https://bivouac.boreale.dev/"
ENTRY = {"key": "bivouac", "name": "Bivouac", "url": ADDRESS, "utm": "bivouac", "repo": None, "status": "preview"}
CONSOLES = {"switch": "Switch", "switch2": "Switch\u00a02"}
STATES = {"up-to-date": "up", "may-crash": "risk", "not-verifiable": "unknown"}
NEW, ALSO = 8, 4            # homebrews in "Released recently", and beside a sheet
# A catalogue's summaries come from another language's when it has none of its own.
CLOSEST = {"fr-CA": "fr", "es-419": "es", "pt-BR": "pt"}


def groups() -> list:
    """The menu of Boréale's sites, with this one in it: boreale-site's sites.json names Bivouac once
    bivouac.boreale.dev answers, and this adds nothing from then on."""
    found = boreale.read_sites()
    if any(site["key"] == ENTRY["key"] for _, sites in found for site in sites):
        return found
    return [(title, [*sites, ENTRY] if title == "sites_open" else sites) for title, sites in found]


def site_of(url: str = None) -> boreale.Site:
    return boreale.Site("bivouac", url or os.environ.get("SITE_URL") or None, groups())


def texts() -> dict:
    """Each language's texts: the site's and the common ones, whose sites_bivouac wins once it is there."""
    found = boreale.catalogs(SITE / "i18n")
    # Neither name is cut at the end of a line.
    return {code: {key: value.replace("Switch 2", "Switch\u00a02") for key, value in words.items()} for code, words in found.items()}


def summaries() -> dict:
    """What each homebrew does, by language: {the sheet's English text: its translation} (site/summaries/)."""
    own = {code: json.loads(path.read_text(encoding="utf-8")) if (path := SITE / "summaries" / f"{code}.json").exists() else {}
           for code in CODES}
    return {code: {**own.get(CLOSEST.get(code), {}), **own[code]} for code in CODES}


def read(data: Path) -> dict:
    """The index; one that is not there, or of another schema, stops the build: an empty site would replace the real one."""
    try:
        index = json.loads((data / "index.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        sys.exit(f"build_site: no index in {data} ({error})")
    if index.get("schema") != SCHEMA or not index.get("apps"):
        sys.exit(f"build_site: {data}/index.json is not of schema {SCHEMA}, or is empty")
    index["apps"] = [app for app in index["apps"] if app.get("files") and re.fullmatch(r"[a-z0-9-]+", app["id"])]
    return index


# ---- Small things.

def text(value) -> str:
    return html.escape(str(value), quote=True)


def size(number: int, language: str) -> str:
    """A file's size as the language writes it."""
    units = {"fr": ("Ko", "Mo"), "fr-CA": ("Ko", "Mo"), "ru": ("КБ", "МБ")}.get(language, ("KB", "MB"))
    amount, unit = (number / 1024, units[0]) if number < 1024 * 1024 else (number / 1024 / 1024, units[1])
    written = f"{amount:.0f}" if amount >= 100 or unit == units[0] else f"{amount:.1f}"
    return (written if language in ("en-US", "es-419", "ja", "ko", "zh-Hans", "zh-Hant") else written.replace(".", ",")) + f"\u00a0{unit}"


def when(day: str, language: str) -> str:
    """A day, which site.js says from today where it is close."""
    return f'<time datetime="{text(day)}">{boreale.day(date.fromisoformat(day), language)}</time>'


def link(address: str) -> str:
    """An address of the index, only if it is GitHub's: nothing else is ever linked from a sheet."""
    if urlparse(address).scheme != "https" or urlparse(address).hostname != "github.com":
        sys.exit(f"build_site: {address} is not GitHub's")
    return text(address)


def newest(app: dict) -> dict:
    return max(app["files"], key=lambda file: file["date"])


def by_date(apps: list) -> list:
    """The latest release first, then by name; Boréale's own like the others."""
    return sorted(sorted(apps, key=lambda app: app["name"].lower()), key=lambda app: newest(app)["date"], reverse=True)


def lit(app: dict) -> bool:
    """A tent is lit when all its files are up to date."""
    return all(file["status"] == "up-to-date" for file in app["files"])


def author(app: dict, catalog: dict) -> str:
    return catalog["by_us"] if app.get("ours") else catalog["by"].replace("{author}", text(app["repository"]["name"].split("/")[0]))


def said(app: dict, known: dict, language: str, field: str = "summary") -> str:
    """What the sheet says, in the page's language, or in English and marked so."""
    english = app[field]
    if language == "en-US" or english in known:
        return text(known.get(english, english))
    return f'<span lang="en">{text(english)}</span>'


def state(status: str, catalog: dict, before: str = "") -> str:
    kind = STATES.get(status, "unknown")
    return f'<span class="state {kind}"><i aria-hidden="true"></i>{before}{catalog[f"state_{kind}"]}</span>'


def states(app: dict, catalog: dict) -> str:
    """A homebrew's answer; one for each console when they differ."""
    if len({file["status"] for file in app["files"]}) == 1:
        return state(app["files"][0]["status"], catalog)
    return "".join(state(file["status"], catalog, f"{CONSOLES[file['console']]}: ") for file in app["files"])


# ---- The lists.

def row(app: dict, language: str, catalog: dict, known: dict, home: str, level: int = 3) -> str:
    file = newest(app)
    consoles = "".join(f"<span>{CONSOLES[one['console']]}</span>" for one in app["files"])
    data = {"id": app["id"], "category": app["category"], "date": file["date"],
            "words": " ".join([app["name"], app["repository"]["name"], app["summary"], known.get(app["summary"], "")]).lower(),
            **{one["console"]: STATES.get(one["status"], "unknown") for one in app["files"]}}
    attributes = "".join(f' data-{key}="{text(value)}"' for key, value in data.items())
    return (f'<li class="app"{attributes}>{art.tile(app["category"])}'
            f'<div class="app-what"><h{level}><a href="{home}app/{app["id"]}/">{text(app["name"])}</a></h{level}>'
            f'<p>{said(app, known, language)}</p></div>'
            f'<div class="app-state">{states(app, catalog)}<small class="consoles">{consoles}</small></div>'
            f'<small class="app-version"><b>{text(file["version"])}</b> {when(file["date"], language)}</small></li>')


def listing(apps: list, *arguments, css: str = "", level: int = 3) -> str:
    return f'<ul class="apps{css}">' + "\n".join(row(app, *arguments, level=level) for app in apps) + "</ul>"


def categories(apps: list, catalog: dict) -> list:
    """[(category, its homebrews)] in the order of their names in the page's language."""
    found = {}
    for app in sorted(apps, key=lambda app: app["name"].lower()):
        found.setdefault(app["category"], []).append(app)
    return sorted(found.items(), key=lambda one: catalog.get(f"cat_{one[0]}", one[0]).lower())


def rows_of_tents(apps: list, catalog: dict, home: str) -> str:
    """The camp: a place on the shore for each category, a tent for each homebrew."""
    places = []
    for category, inside in categories(apps, catalog):
        tents = "".join(art.small(lit(app), sum(map(ord, app["id"])) % 3) for app in inside)
        bright = catalog["camp_lit"].replace("{n}", str(sum(map(lit, inside))))
        places.append(f'<li class="place n-{min(len(inside), 12)}"><a href="{home}apps/?category={category}"><span class="tents">{tents}</span>'
                      f'<strong>{catalog.get(f"cat_{category}", category)}</strong> <span class="count">{len(inside)}<span class="sr">, {bright}</span></span></a></li>')
    return f'<ul class="camp">{"".join(places)}</ul>'


def console_field(catalog: dict) -> str:
    """The choice of a console, a row of three; site.js keeps the last one."""
    options = [("", catalog["console_all"]), *CONSOLES.items()]
    inside = "".join(f'<label><input type="radio" name="console" value="{key}"{"" if key else " checked"}><span>{name}</span></label>' for key, name in options)
    return f'<fieldset class="pick"><legend class="sr">{catalog["console_label"]}</legend>{inside}</fieldset>'


def search_field(catalog: dict) -> str:
    label = attribute(catalog["find_label"])
    return (f'<input type="search" name="q" aria-label="{label}" placeholder="{label}" autocomplete="off" autocapitalize="off" '
            'spellcheck="false" enterkeyhint="search">')


# ---- The pages.

def home_page(index: dict, language: str, catalog: dict, known: dict, home: str) -> dict:
    apps = index["apps"]
    ready = sum(map(lit, apps))
    outside = {"ds": '<a href="https://db.universal-team.net">Universal-DB</a>', "wii": '<a href="https://oscwii.org">Open Shop Channel</a>'}
    return {
        "hero": f'<section class="hero">\n    <h1>{catalog["hero_title"]}</h1>\n    <p class="lede">{catalog["hero_lede"]}</p>\n'
                f'    <form class="finder" role="search" action="{home}apps/">{console_field(catalog)}'
                f'<div class="finder-words">{search_field(catalog)}<button class="button primary" type="submit">{catalog["find_button"]}</button></div></form>\n'
                f'    <p class="hero-note"><a class="early" href="{home}how/">{catalog["sites_preview"]}</a> <span>{catalog["hero_note"].replace("{n}", str(len(apps)))}</span></p>\n  </section>\n  '
                + landscape.scene(art.camp(), catalog["scene_label"]),
        "facts": landscape.facts((catalog[f"fact_{key}"], catalog[f"fact_{key}_text"]) for key in ("host", "account", "same")),
        "new": listing(by_date(apps)[:NEW], language, catalog, known, home),
        "camp_words": catalog["camp_text"].replace("{n}", f"<b>{ready}</b>").replace("{total}", str(len(apps))),
        "camp": art.symbols() + rows_of_tents(apps, catalog, home),
        "answers": answers(catalog),
        "other": fill(catalog["q_other_text"].replace("{ds}", "{{ds}}").replace("{wii}", "{{wii}}"), outside),
    }


def answers(catalog: dict) -> str:
    """The three words, each with its mark."""
    return landscape.rows((state(status, catalog), catalog[f"state_{kind}_text"]) for status, kind in STATES.items())


def apps_page(index: dict, language: str, catalog: dict, known: dict, home: str) -> dict:
    apps = index["apps"]
    chips = [("", catalog["console_all"], len(apps))] + [(key, catalog.get(f"cat_{key}", key), len(inside)) for key, inside in categories(apps, catalog)]
    choice = "".join(f'<label class="chip"><input type="radio" name="category" value="{key}"{"" if key else " checked"}>'
                     f'<span>{name} <small>{number}</small></span></label>' for key, name, number in chips)
    lede = catalog["apps_lede"].replace("{date}", boreale.day(date.fromisoformat(index["date"]), language))
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["nav_apps"]}</h1>\n    <p class="lede">{lede}</p>\n  </section>',
        "console_field": console_field(catalog), "search_field": search_field(catalog), "chips": choice,
        "found_all": catalog["found"].replace("{n}", f"<b>{len(apps)}</b>"),
        "found_words": attribute(catalog["found"]),
        "list": listing(by_date(apps), language, catalog, known, home, level=2),
    }


def downloads(app: dict, catalog: dict) -> str:
    """The way to each file, at its author's: one button when both consoles have the same."""
    if len({file["url"] for file in app["files"]}) == 1:
        return f'<a class="button primary" href="{link(app["files"][0]["url"])}">{catalog["download"]}</a>'
    return "".join(f'<a class="button primary" href="{link(file["url"])}">{catalog["download_for"].replace("{console}", CONSOLES[file["console"]])}</a>'
                   for file in app["files"])


def hash_row(file: dict, catalog: dict, name: str = "") -> str:
    digest = text(file["sha256"])
    return (f'<div class="hash">{f"<strong>{name}</strong>" if name else ""}<code>{digest}</code>'
            f'<button class="copy" type="button" data-copy="{digest}" data-done="{attribute(catalog["copied"])}" hidden>{catalog["copy"]}</button></div>')


def facts_of(app: dict, language: str, catalog: dict) -> list:
    """What the sheet says of the file, each with where it comes from."""
    files, repository = app["files"], app["repository"]
    different = {file["url"]: file for file in files}
    name = lambda file: CONSOLES[file["console"]] if len(different) > 1 else ""   # noqa: E731
    built = {file["status"]: catalog[f'built_{STATES.get(file["status"], "unknown")}'] for file in files}
    found = [(catalog["built"], "".join(f"<p>{line}</p>" for line in built.values()) + programs(files, catalog)),
             (catalog["console"], catalog["console_both" if len(files) > 1 else f'console_{files[0]["console"]}'])]
    same = all(file["digest_published"] for file in files)
    found.append((catalog["hash"].replace("SHA-256", '<span class="whole">SHA-256</span>'), "".join(hash_row(file, catalog, name(file)) for file in different.values())
                  + f'<p>{catalog["hash_same" if same else "hash_own"]}</p>'))
    if all(file.get("attested") for file in files):
        found.append((catalog["attested"], catalog["attested_text"]))
    licence = repository["license"]
    found.append((catalog["licence"], text(licence) if licence and licence != "other" else catalog["licence_other" if licence else "licence_none"]))
    upkeep = catalog["upkeep_text"].replace("{release}", when(newest(app)["date"], language)).replace("{code}", when(repository["pushed"], language))
    found.append((catalog["upkeep"], f"<p>{upkeep}</p>" + (f'<p>{catalog["upkeep_archived"]}</p>' if repository["archived"] else "")))
    return found


def programs(files: list, catalog: dict) -> str:
    """The programs read, when there are several: which one has the mark, which does not."""
    marks = {"current": "up", "old": "risk"}
    found = {program["path"]: marks.get(program["mark"], "unknown") for file in files for program in file["programs"]}
    if len(found) < 2:
        return ""
    lines = "".join(f'<li><span class="state {kind}"><i aria-hidden="true"></i><span class="sr">{catalog[f"state_{kind}"]}</span></span><code>{text(path)}</code></li>'
                    for path, kind in found.items())
    return f'<details class="programs"><summary>{catalog["programs"].replace("{n}", str(len(found)))}</summary><ul>{lines}</ul></details>'


def pieces(block: dict) -> str:
    """A block's text: ours are the only tags in it, whatever the index holds."""
    tags = {"strong": "strong", "code": "code"}
    return "".join(f"<{tag}>{text(span['text'])}</{tag}>" if (tag := tags.get(span.get("style"))) else text(span["text"]) for span in block["spans"])


def notes_of(file: dict, catalog: dict) -> str:
    page = f'<p><a href="{link(file["page"])}">{catalog["notes_link"]}</a></p>'
    if not file.get("notes_blocks"):
        return f'<p class="section-text">{catalog["notes_none"]}</p>{page}'
    parts = []
    # The points that follow each other are one list, and so are the steps.
    for kind, inside in groupby(file["notes_blocks"], key=lambda block: block["kind"]):
        blocks = list(inside)
        lines = [pieces(block) for block in blocks]
        if kind == "point":
            parts.append(f'<ul>{"".join(f"<li>{line}</li>" for line in lines)}</ul>')
        elif kind == "step":
            items = "".join(f'<li value="{int(block["number"])}">{line}</li>' for block, line in zip(blocks, lines))
            parts.append(f"<ol>{items}</ol>")
        else:
            parts += [f'<p class="notes-title">{line}</p>' if kind == "title" else f"<p>{line}</p>" for line in lines]
    # In whatever language its author wrote it.
    return f'<blockquote class="notes" lang="und" translate="yes">{"".join(parts)}</blockquote>{page}'


def versions_of(app: dict, language: str, catalog: dict) -> str:
    found = {one["page"]: one for file in app["files"] for one in file.get("versions") or [file]}
    lines = sorted(found.values(), key=lambda one: one["date"], reverse=True)[:5]
    return '<ol class="versions">' + "".join(
        f'<li><a href="{link(one["page"])}">{text(one["version"])}</a>{f" <em>{catalog["early"]}</em>" if one["prerelease"] else ""}'
        f'{when(one["date"], language)}</li>' for one in lines) + "</ol>"


def form(template: str, **fields) -> str:
    """One of the repository's issue forms, already told which homebrew."""
    return f"{GITHUB}/issues/new?template={template}.yml" + "".join(f"&amp;{key}={quote(value)}" for key, value in fields.items())


def sheet_page(app: dict, index: dict, language: str, catalog: dict, known: dict, home: str) -> dict:
    file, files = newest(app), app["files"]
    different = {one["url"]: one for one in files}
    kinds = {one["status"] for one in files}
    worst = next(status for status in ("may-crash", "not-verifiable", "up-to-date") if status in kinds)
    consoles = ", ".join(CONSOLES[one["console"]] for one in files)
    read_on = catalog["answer_read"].replace("{date}", boreale.day(date.fromisoformat(index["date"]), language))
    needs = f'<p class="needs">{catalog["needs"].replace("{what}", said({**app, "needs": app["needs"]}, known, language, "needs"))}</p>' if app.get("needs") else ""
    early = f' <em>{catalog["early"]}</em>' if file["prerelease"] else ""
    # The one answer, or each console's.
    if len(kinds) == 1:
        words = f'<h2>{state(worst, catalog)}</h2><p class="on">{consoles}</p><p>{catalog[f"state_{STATES[worst]}_text"]}</p>'
    else:
        words = "".join(f'<h2>{state(one["status"], catalog, CONSOLES[one["console"]] + ": ")}</h2><p>{catalog[f"state_{STATES[one["status"]]}_text"]}</p>' for one in files)
    also = [one for one in by_date(index["apps"]) if one["category"] == app["category"] and one["id"] != app["id"]][:ALSO]
    category = catalog.get(f'cat_{app["category"]}', app["category"])
    return {
        "hero": f'''<section class="hero hero-inner sheet">
    <div class="sheet-who">
      <p class="trail"><a href="{home}apps/">{catalog["nav_apps"]}</a> <span aria-hidden="true">/</span> <a href="{home}apps/?category={app["category"]}">{category}</a></p>
      <div class="who">{art.tile(app["category"], "large")}<div><h1>{text(app["name"])}</h1>
        <p>{author(app, catalog)}, {catalog["version"].replace("{version}", text(file["version"]))}{early}</p></div></div>
      <p class="lede">{said(app, known, language)}</p>
      {needs}
      <div class="actions">{downloads(app, catalog)}<a class="button" href="{link(app["repository"]["url"])}">{catalog["source"]}</a></div>
      <ul class="files">{"".join(f'<li><code>{text(one["name"])}</code> {size(one["size"], language)}</li>' for one in different.values())}</ul>
    </div>
    <div class="answer {STATES[worst]}">{art.answer(worst)}<div class="answer-words">{words}<p class="read">{read_on}</p></div></div>
  </section>''',
        "file_facts": landscape.rows(facts_of(app, language, catalog)),
        "notes_heading": catalog["notes_title"].replace("{version}", text(file["version"])),
        "notes_lede": f'<p>{catalog["notes_text"]}</p>' if file.get("notes_blocks") else "",
        "notes": notes_of(file, catalog), "versions": versions_of(app, language, catalog),
        "also": f'<section class="section" id="also">\n    <div class="section-head"><h2>{catalog["also_title"]}</h2></div>\n    '
                f'{listing(also, language, catalog, known, home)}\n  </section>' if also else "",
        "fix": form("correct", title=f"Correct: {app['name']}", id=app["id"]), "remove": form("withdraw", title=f"Withdraw: {app['name']}", id=app["id"]),
    }


def how_page(catalog: dict) -> dict:
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["nav_how"]}</h1>\n    <p class="lede">{catalog["how_lede"]}</p>\n  </section>',
        "steps": landscape.steps((catalog[f"step_{key}"], catalog[f"step_{key}_text"]) for key in ("take", "open", "compare", "again")),
        "answers": answers(catalog),
        "rules": landscape.rows((catalog[f"rule_{key}"], catalog[f"rule_{key}_text"]) for key in ("in", "out", "same")),
    }


def yours_page(index: dict, catalog: dict, home: str) -> dict:
    """For authors: the three requests, and how we know them. The field finds the sheet already there (site.js)."""
    apps = {app["repository"]["name"].lower(): [app["id"], app["name"]] for app in index["apps"]}
    label = attribute(catalog["own_label"])
    ways = [("add", "propose", "nav_add"), ("fix", "correct", "yours_fix"), ("remove", "withdraw", "yours_remove")]
    finder = (f'<form class="finder own" hidden novalidate data-apps="{text(json.dumps(apps, ensure_ascii=False, separators=(",", ":")))}" data-sheet="{home}app/" '
              f'data-add="{form("propose")}" data-fix="{form("correct")}" data-remove="{form("withdraw")}">'
              f'<div class="finder-words"><input type="text" inputmode="url" name="repository" aria-label="{label}" aria-describedby="own-said" placeholder="github.com/owner/name" '
              f'autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="go"><button class="button primary" type="submit">{catalog["own_button"]}</button></div>'
              f'<p class="own-said" id="own-said" role="status" data-known="{attribute(catalog["own_known"])}" data-wrong="{attribute(catalog["own_wrong"])}">{catalog["own_note"]}</p>'
              f'<div class="actions own-known" hidden><a class="button primary" data-way="sheet" href="{home}apps/">{catalog["own_see"]}</a>'
              f'<a class="button" data-way="fix" href="{form("correct")}">{catalog["yours_fix"]}</a>'
              f'<a class="button" data-way="remove" href="{form("withdraw")}">{catalog["yours_remove"]}</a></div></form>')
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["own_title"]}</h1>\n    <p class="lede">{catalog["own_lede"]}</p>\n    {finder}\n  </section>',
        "ways": landscape.rows((catalog[f"way_{key}"], f'<p>{catalog[f"way_{key}_text"]}</p><p><a class="button" href="{form(template)}">{catalog[name]}</a></p>')
                               for key, template, name in ways),
        "who": landscape.rows((catalog[f"who_{key}"], catalog[f"who_{key}_text"]) for key in ("account", "group", "other", "rights")),
    }


def lost_page(catalog: dict, home: str) -> dict:
    return {"hero": f'<section class="hero hero-inner">\n    <h1>{catalog["lost_title"]}</h1>\n    <p class="lede">{catalog["lost_text"]}</p>\n'
                    f'    <div class="actions"><a class="button primary" href="{home}">{catalog["lost_back"]}</a></div>\n  </section>'}


# ---- What they share.

def frame(site: boreale.Site, versions: dict, page: str, path: str, language: str, catalog: dict, values: dict, title: str, description: str) -> str:
    """A whole page: site/template.html around site/<page>.html."""
    lost = page == "lost"
    # GitHub Pages serves the root's 404.html at any address: its links start from the site's root.
    root = urlparse(site.url).path if lost else "../" * (path.count("/") + (1 if folder(language) else 0))
    home = root + folder(language)
    template = (SITE / "template.html").read_text(encoding="utf-8")
    first = {("home", "en-US"): ' data-first-visit=""', ("lost", "en-US"): f' data-lost="{root}"'}.get((page, language), "")
    hidden = lost or os.environ.get("SITE_NOINDEX") == "1"
    everything = {
        **catalog, **values, "lang": html_lang(language), "root": root, "home": home, "page": page, "first": first, "github": GITHUB,
        "title": text(title), "description": text(description), "url": site.address(language, "" if lost else path),
        "og_locale": boreale.OG_LOCALES[language], "share_image": site.share_image(language, catalog["title_home"]),
        "indexing": site.indexing(language, path, hidden), "theme": landscape.theme(root if page == "home" else None),
        "skip": site.skip(catalog), "sky": landscape.sky() if page == "home" else site.sky(), "audience": site.audience(root),
        "header": landscape.header(site, language, catalog, root, "" if lost else path, latest=versions, github=GITHUB,
                                   links=[("nav_apps", f"{home}apps/"), ("nav_new", f"{home}#new"), ("nav_how", f"{home}how/")],
                                   cta=("nav_add", f"{home}yours/"), current={"apps": "nav_apps", "how": "nav_how"}.get(page)),
        "footer": landscape.footer(site, language, catalog, root, about=[catalog["footer_about"]], fine=catalog["footer_trademarks"], columns=[
            (catalog["footer_index"], [(catalog["nav_apps"], f"{home}apps/"), (catalog["nav_new"], f"{home}#new"), (catalog["nav_how"], f"{home}how/"), (catalog["nav_add"], f"{home}yours/")]),
            (catalog["footer_project"], [("GitHub", GITHUB), (catalog["footer_rules"], f"{GITHUB}/blob/main/docs/rules.md"),
                                         (catalog["footer_data"], f"{GITHUB}/blob/main/docs/format.md"), (catalog["footer_issue"], f"{GITHUB}/issues")])]),
    }
    body = SITE / f"{page}.html"
    everything["body"] = fill(body.read_text(encoding="utf-8"), everything) if body.exists() else ""
    return site.links_out(fill(template, everything))


def build(out: Path, index: dict, url: str = None) -> list:
    """The whole site in `out`; the paths of its pages, in each language."""
    site, catalogs, known = site_of(url), texts(), summaries()
    versions = boreale.latest_versions(sites=site.groups)
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(SITE / "assets", out / "assets")
    boreale.copy_assets(out)
    paths = ["", "apps/", "how/", "yours/", *(f"app/{app['id']}/" for app in index["apps"])]
    for language, _, _, _ in LANGUAGES:
        catalog, words = catalogs[language], known[language]

        def write(page: str, path: str, make, title: str, description: str, name: str = "index.html") -> None:
            # A sheet's links to the others climb out of its folder.
            home = (urlparse(site.url).path if page == "lost" else "../" * (path.count("/") + (1 if folder(language) else 0))) + folder(language)
            target = out / folder(language) / path / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(frame(site, versions, page, path, language, catalog, make(home), title, description), encoding="utf-8")

        write("home", "", lambda home: home_page(index, language, catalog, words, home), catalog["title_home"], catalog["description_home"])
        write("apps", "apps/", lambda home: apps_page(index, language, catalog, words, home), catalog["title_apps"], catalog["description_apps"])
        write("how", "how/", lambda home: how_page(catalog), catalog["title_how"], catalog["how_lede"])
        write("yours", "yours/", lambda home: yours_page(index, catalog, home), catalog["title_own"], catalog["own_lede"])
        write("lost", "", lambda home: lost_page(catalog, home), catalog["lost_page_title"], catalog["lost_text"], "404.html")
        for app in index["apps"]:
            summary = words.get(app["summary"], app["summary"])
            write("sheet", f"app/{app['id']}/", lambda home: sheet_page(app, index, language, catalog, words, home),
                  f"{app['name']} · Bivouac", f"{summary}. {', '.join(CONSOLES[one['console']] for one in app['files'])}.")
    (out / "sitemap.xml").write_text(site.sitemap(paths), encoding="utf-8")
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {site.url}sitemap.xml\n", encoding="utf-8")
    (out / "llms.txt").write_text(site.llms(
        catalogs["en-US"]["title_home"], catalogs["en-US"]["description_home"], {code: catalogs[code]["description_home"] for code in CODES},
        [("index.json", "https://cdn.jsdelivr.net/gh/boreale-labs/Bivouac@data/index.json", "the whole index, made again every day"),
         ("Its format", f"{GITHUB}/blob/main/docs/format.md", "the fields of index.json"),
         ("The rules", f"{GITHUB}/blob/main/docs/rules.md", "what is listed, what is not, and what a sheet claims")]), encoding="utf-8")
    shutil.copy(SITE / "assets" / "favicon.ico", out / "favicon.ico")      # asked for at the root by old browsers
    (out / ".nojekyll").write_text("", encoding="utf-8")
    return paths


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    out, index = Path(sys.argv[1]), read(Path(sys.argv[2]))
    paths = build(out, index)
    total = sum(path.stat().st_size for path in out.rglob("*") if path.is_file())
    print(f"build_site: {len(paths) * len(CODES)} pages, {len(index['apps'])} homebrews of {index['date']}, {total / 1e6:.1f} MB in {out}")


if __name__ == "__main__":
    main()
