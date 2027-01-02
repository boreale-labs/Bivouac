#!/usr/bin/env python3
"""Bivouac's website (site/README.md), made from the data branch.

    tools/build_site.py <out-dir> <data-dir> [<have.json>]

<data-dir> holds index.json (docs/format.md). <have.json> says which pictures are
published where they are served (docs/assets.md): the site names no other; without
it, all those of <data-dir>. SITE_URL is where the site will be
served (its sites.json address by default), SITE_NOINDEX=1 keeps a preview out of
search engines, SITE_OFFLINE=1 asks nothing of GitHub about the menu's versions.

Python's standard library and library/boreale-site only.
"""
import functools
import gzip
import html
import json
import multiprocessing
import os
import re
import shutil
import sys
from collections import ChainMap
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "library" / "boreale-site"), str(ROOT / "tools")]
import archive_page  # noqa: E402
import aside_page  # noqa: E402
import sheets  # noqa: E402
import assets  # noqa: E402
import boreale_site as boreale  # noqa: E402
import camp_page  # noqa: E402
import campers_page  # noqa: E402
import camps_page  # noqa: E402
import card_page  # noqa: E402
import comments  # noqa: E402
import comments_page  # noqa: E402
import announcements_page  # noqa: E402
import compare_page  # noqa: E402
import devices  # noqa: E402
import finds  # noqa: E402
import motifs  # noqa: E402
import formats_page  # noqa: E402
import how_page  # noqa: E402
import not_listed  # noqa: E402
import open_data  # noqa: E402
import own_source  # noqa: E402
import picks_page  # noqa: E402
import help_page  # noqa: E402
import month_page  # noqa: E402
import quality  # noqa: E402
import quality_page  # noqa: E402
import relations_page  # noqa: E402
import journal  # noqa: E402
import lists  # noqa: E402
import news_page  # noqa: E402
import pulse_page  # noqa: E402
import once  # noqa: E402
import releases  # noqa: E402
import search_index  # noqa: E402
import share  # noqa: E402
import site_art as art  # noqa: E402
import site_parts  # noqa: E402
import sheet_page  # noqa: E402
import works_page  # noqa: E402
import sky_page  # noqa: E402
import starting  # noqa: E402
from boreale_site import CODES, attribute, fill, folder, html_lang, landscape  # noqa: E402
from site_parts import CLOSEST, CONSOLES, GITHUB, MARKED, SHARED, VARIANTS, by_popularity, categories, day, followed, form, lately, listing, lit, number, on, text  # noqa: E402

SITE = ROOT / "site"
SCHEMA = 1
FIRST = 40                  # rows a console's list has in the page; the rest is in rows.json (lists.py)
BEGIN = 5                   # rows before "where to begin", which a list gives way to once something is asked of it
MANY = 60                   # homebrews from which the languages are built side by side
SOME = 200                  # the sheets a process writes at a time of what is written once
PATHS = 1500                # in one sitemap, each in every language
NEW = 4                     # homebrews of each console on the home page
# A need for each category, the plainest first (need_<category>).
NEEDS = ("saves", "emulators", "streaming", "media", "themes", "controllers", "files", "games", "overlays", "launchers", "mods", "network", "stores", "system")


def site_of(url: str = None) -> boreale.Site:
    return boreale.Site("bivouac", url or os.environ.get("SITE_URL") or None)


def texts() -> dict:
    """Each language's texts: the site's and the common ones."""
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
    index = once.clean(index)
    index["apps"] = [app for app in index["apps"] if app.get("files") and re.fullmatch(r"[a-z0-9-]+", app["id"])]
    for app in index["apps"]:
        quality.restate(app)
    listed = {app["id"] for app in index["apps"]}
    index["archived"] = [entry for entry in index.get("archived") or [] if entry["id"] not in listed and re.fullmatch(r"[a-z0-9-]+", entry["id"])]
    index["journal"] = journal.read(data, index)
    index["comments"] = once.clean(comments.read(data))
    # The answers of "Works for me" (branch `works`): out of reach, no mission asks for a try (help_page.py).
    try:
        index["works"] = once.clean(json.loads((data / "works.json").read_text(encoding="utf-8")))
    except (OSError, ValueError):
        index["works"] = None
    return index


# ---- The lists.

def needs(apps: list, language: str, catalog: dict, home: str) -> str:
    """What a newcomer may want to do. Each leads to its category on the console chosen (site.js), the first one here."""
    first, lines = next(iter(CONSOLES)), []
    for category in NEEDS:
        counts = {console: sum(app["category"] == category for app in on(apps, console)) for console in CONSOLES}
        if any(counts.values()):
            lines.append(f'<li data-category="{category}" data-counts="{attribute(json.dumps(counts))}"{"" if counts[first] else " hidden"}><a href="{home}apps/?category={category}">'
                         f'{art.tile(category)}<span>{catalog[f"need_{category}"]}</span><small>{number(counts[first], language)}</small></a></li>')
    return f'<ul class="needs">{"".join(lines)}</ul>'


def by_console(apps: list, language: str, catalog: dict, known: dict, home: str) -> str:
    """The consoles, each with what came out lately, and the way to its own list; site.js shows the chosen one's alone."""
    parts = []
    for console, name in CONSOLES.items():
        if inside := on(apps, console):
            parts.append(f'<section class="console" data-console="{console}"><h3><a href="{home}apps/{console}/">{name}</a> <small>{number(len(inside), language)}</small></h3>'
                         + listing(lately(inside, console)[:NEW], language, catalog, known, home, css=" short", level=4, console=console)
                         + f'<p><a class="button" href="{home}apps/{console}/?sort=date">{catalog["console_see"].replace("{console}", name)}</a></p></section>')
    return f'<div class="consoles-all">{"".join(parts)}</div>'


def search_field(catalog: dict) -> str:
    label = attribute(catalog["find_label"])
    return (f'<input type="search" name="q" data-audience="search" aria-label="{label}" placeholder="{label}" autocomplete="off" autocapitalize="off" '
            'spellcheck="false" enterkeyhint="search">')


# ---- The pages.

def home_page(index: dict, language: str, catalog: dict, known: dict, home: str) -> dict:
    apps = index["apps"]
    return {
        "hero": f'<section class="hero">\n    <h1>{catalog["hero_title"]}</h1>\n    <p class="lede">{catalog["hero_lede"]}</p>\n'
                f'    <form class="finder" role="search" data-audience="filter" action="{home}apps/">{devices.choice(apps, catalog)}'
                f'<div class="finder-words">{search_field(catalog)}<button class="button primary" type="submit">{catalog["find_button"]}</button></div></form>\n'
                f'    <p class="hero-note"><a class="early" href="{home}how/">{catalog["sites_preview"]}</a> <span>{catalog["hero_note"].replace("{n}", number(len(apps), language))}</span></p>\n  </section>\n  '
                + landscape.scene(art.camp(), catalog["scene_label"]),
        "devices": devices.symbols(), "find": finds.today(index, language, catalog, known, home),
        "picks": picks_page.section(index, language, catalog, known, home, site_parts.site_root(home, language)),
        "help": help_page.invite(catalog, home) + month_page.invite(catalog, home),
        "camps": camps_page.invite(catalog, home),
        "life": pulse_page.section(catalog, site_parts.site_root(home, language)),
        "facts": landscape.facts((catalog[f"fact_{key}"], catalog[f"fact_{key}_text"]) for key in ("host", "account", "same")),
        "new": by_console(apps, language, catalog, known, home),
        "needs": needs(apps, language, catalog, home), "mine": attribute(catalog["mine_new"]),
        "start": landscape.rows((catalog[f"start_{key}"], catalog[f"start_{key}_text"]) for key in ("open", "cost")),
        "answers": how_page.answers(catalog), "announcement": announcements_page.latest(catalog, home),
    }


def apps_page(index: dict, language: str, catalog: dict, known: dict, home: str) -> dict:
    """Every console, before any list."""
    lede = catalog["apps_lede"].replace("{date}", day(index["date"], language))
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["nav_apps"]}</h1>\n    <p class="lede">{lede}</p>\n  </section>',
        "to_sky": sky_page.banner(catalog, home),
        "consoles": devices.shelves(index["apps"], catalog, home, language),
        "beside": "".join(f'<li><a href="{home}{part}/"><strong>{catalog[f"{key}_title"]}</strong><span>{catalog[f"{key}_lede"]}</span></a></li>' for part, key in (("collections", "picks"), ("companions", "mates"), ("lab", "lab"), ("not-listed", "out"))),
    }


def list_page(index: dict, console: str, language: str, catalog: dict, known: dict, home: str) -> dict:
    """A console's homebrews, and the filters that make sense there."""
    apps = on(index["apps"], console)
    chips = [("", catalog["console_all"], len(apps))] + [(key, catalog.get(f"cat_{key}", key), len(inside)) for key, inside in categories(apps, catalog)]
    choice = "".join(f'<label class="chip"><input type="radio" name="category" value="{key}"{"" if key else " checked"}>'
                     f'<span>{name} <small>{number(many, language)}</small></span></label>' for key, name, many in chips)
    lede = " ".join(part for part in (catalog.get(f"system_{console}"), catalog["apps_lede"].replace("{date}", day(index["date"], language))) if part)
    root = site_parts.site_root(home, language)
    begin = starting.shelf(index["apps"], console, language, catalog, known, home, root) + starting.rise(index["apps"], console, language, catalog, known, home, root)
    rows = [site_parts.row(app, language, catalog, known, home, level=2, console=console, card=True) for app in by_popularity(apps)[:FIRST]]
    if begin:
        rows.insert(min(BEGIN, len(rows)), f'<li class="apps-break">{begin}</li>')
    only = f'<label class="only"><input type="checkbox" name="state" value="up"><span>{catalog["filter_up"]}</span></label>' if console in MARKED else ""
    if any(sheets.asks_game(app) for app in apps):
        only += f'<label class="only"><input type="checkbox" name="asks" value="game"><span>{catalog["filter_game"]}</span></label>'
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{heading(console, catalog)}</h1>\n    <p class="lede">{lede} <a class="lede-more" href="{home}formats/?console={console}">{catalog["gd_list"]}</a></p>\n    {devices.links(console, index["apps"], catalog, home)}\n    {picks_page.beside(index, console, language, catalog, known, home, root)}\n  </section>',
        "console": console, "only": only, "search_field": search_field(catalog), "chips": choice,
        "quality_filters": quality_page.models(apps, console, catalog) + quality_page.filters(apps, catalog), "quality_sorts": quality_page.sorts(apps, catalog),
        "found_all": catalog["found"].replace("{n}", f"<b>{number(len(apps), language)}</b>"),
        "found_words": attribute(catalog["found"]),
        "list": f'<ul class="apps showcase" data-begin="{BEGIN}">{"\n".join(rows)}</ul>',
        "total": str(len(apps)),
        "more": f'<p class="more-of"{"" if len(apps) > FIRST else " hidden"}><a class="button" href="{home}apps/{console}/all/">{catalog["s_rest"]}</a></p>',
    }


def heading(console: str, catalog: dict) -> str:
    """What a console's list is called: the Steam Deck's holds plugins, and says so."""
    return catalog["deck_title"] if console == sheets.DECK else catalog["apps_for"].replace("{console}", CONSOLES[console])


def all_page(index: dict, console: str, language: str, catalog: dict, home: str) -> dict:
    """Every homebrew of a console by name, for who has no script and for the search engines."""
    apps = sorted(on(index["apps"], console), key=lambda app: app["name"].lower())
    lines = [(app["name"], f'<li><a href="{home}app/{app["id"]}/">{text(app["name"])}</a></li>') for app in apps]
    return {
        "hero": f'<section class="hero hero-inner">\n    <p class="trail-line"><a href="{home}apps/{console}/">{catalog["apps_for"].replace("{console}", CONSOLES[console])}</a></p>\n'
                f'    <h1>{CONSOLES[console]}, A – Z</h1>\n    <p class="lede">{catalog["found"].replace("{n}", number(len(apps), language))}</p>\n  </section>',
        "names": site_parts.by_letter(lines, catalog, catalog["find_label"], catalog["found"]),
    }


def yours_page(index: dict, catalog: dict, home: str) -> dict:
    """For authors: the three requests, and how we know them. The field finds the sheet already there (site.js)."""
    label = attribute(catalog["own_label"])
    ways = [("add", "propose", "nav_add"), ("fix", "correct", "yours_fix"), ("remove", "withdraw", "yours_remove")]
    finder = (f'<form class="finder own" data-audience="private" hidden novalidate data-sheet="{home}app/" '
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


def takedown_page(catalog: dict, home: str) -> dict:
    """What can be asked to be removed, how, and how to contest it. Every request is an issue, or goes to GitHub."""
    guides = "https://docs.github.com/en/site-policy/content-removal-policies/guide-to-submitting-a-dmca-"
    said = lambda *keys: landscape.rows((catalog[f"tk_{key}"], catalog[f"tk_{key}_text"]) for key in keys)   # noqa: E731
    plain = {name: catalog[f"tk_{key}"] for name, key in (("holds_title", "holds_title"), ("can_title", "can_title"), ("ask_title", "ask_title"), ("ask_text", "ask_text"), ("ask_button", "ask_button"),
                                                          ("ask_public", "public"), ("next_title", "next_title"), ("next_text", "next_text"), ("dmca_title", "github_title"), ("dmca_text", "github_text"),
                                                          ("dmca_button", "github_button"), ("wrong_title", "wrong_title"), ("wrong_text", "wrong_text"), ("wrong_button", "wrong_button"), ("counter_button", "counter_button"))}
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["tk_title"]}</h1>\n    <p class="lede">{catalog["tk_lede"]}</p>\n  </section>',
        **plain,
        "holds": said("no_file", "sheet", "pictures"), "can": said("can", "cannot"), "ask": said("which", "what", "proof", "remove"),
        "ask_form": form("withdraw"), "notice": f"{guides}takedown-notice", "counter": f"{guides}counter-notice",
        "contest": f"{GITHUB}/issues/new?title=Contest%3A+",
    }


def data_page(index: dict, catalog: dict, site: boreale.Site, home: str, root: str) -> dict:
    """For those who write programs: every address, and an example of each badge."""
    url, api = site.url, site.url + open_data.API
    first = next((app for app in index["apps"] if (app.get("pictures") or {}).get("icon")), index["apps"][0])
    copy = lambda address: releases.address(address, catalog)   # noqa: E731
    lines = [("open_source", f"{api}source.json"), ("open_whole", f"{open_data.RAW}index.json"), ("open_light", f"{api}apps.json"), ("open_one", f"{api}app/{first['id']}.json"),
             ("open_versions", f"{api}versions.json"), ("open_changes", f"{api}changes.json"), ("open_schema", f"{api}schema/apps.json"), ("open_feeds", site.address("en-US", "feed.xml"))]
    badges = [("badge_small", ""), ("badge_large", "-card")]
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["data_title"]}</h1>\n    <p class="lede">{catalog["open_lede"]}</p>\n  </section>',
        "addresses": landscape.rows((catalog[key], f'<p>{catalog[f"{key}_text"]}</p>{copy(address)}') for key, address in lines),
        "badges": landscape.rows((catalog[key], f'<p><img src="{root}badge/{first["id"]}{css}.svg" alt="{attribute(catalog["badge_alt"].replace("{name}", text(first["name"])))}" loading="lazy"></p>{copy(f"{url}badge/{first["id"]}{css}.svg")}')
                                 for key, css in badges),
        "camp_link": copy(site.address("en-US", "camp/") + "#switch=" + ",".join(app["id"] for app in on(index["apps"], "switch")[:3])),
    }


def lost_page(catalog: dict, home: str) -> dict:
    """The search at hand: search.js puts the address's own word in it. Without a script, it leads to the catalogue."""
    return {"hero": f'<section class="hero">\n    <h1>{catalog["lost_title"]}</h1>\n    <p class="lede">{catalog["lost_text"]} {catalog["lost_find"]}</p>\n'
                    f'    <form class="finder lost" role="search" action="{home}apps/"><div class="finder-words">{search_field(catalog)}<button class="button primary" type="submit">{catalog["find_button"]}</button></div></form>\n'
                    f'    <p class="hero-note"><a class="early" href="{home}">{catalog["lost_back"]}</a></p>\n  </section>\n  ' + landscape.scene(art.lost(), catalog["lost_scene"])}


# ---- What they share.

SLIM = ("sheet", "author")  # the pages there are thousands of: site/slim.html, and frame.js brings what is around them
SLIM_PATHS = ("app/", "author/")


def chrome(site: boreale.Site, versions: dict, language: str, catalog: dict, root: str, home: str, path: str, page: str) -> tuple:
    """A page's header and footer."""
    return search_index.into(landscape.header(site, language, catalog, root, path, latest=versions, github=GITHUB,
                            links=[("nav_apps", f"{home}apps/"), ("nav_new", f"{home}news/"), ("nav_camp", f"{home}camp/", {"class": "nav-camp"}), ("nav_how", f"{home}how/")],
                            cta=("nav_add", f"{home}yours/"), current={"apps": "nav_apps", "list": "nav_apps", "all": "nav_apps", "compare": "nav_apps", "authors": "nav_apps", "aside": "nav_apps", "picks": "nav_apps", "pick": "nav_apps", "notlisted": "nav_apps", "sky": "nav_apps", "news": "nav_new", "camp": "nav_camp", "card": "nav_camp", "how": "nav_how", "formats": "nav_how"}.get(page)), search_index.button(catalog, home)), \
        landscape.footer(site, language, catalog, root, about=[catalog["footer_about"]], fine=catalog["footer_trademarks"],
                         takedown=(catalog["chrome_takedown"], f"{home}takedown/"), columns=[
            (catalog["footer_index"], [(catalog["nav_apps"], f"{home}apps/"), (catalog["sky_title"], f"{home}sky/"), (catalog["picks_title"], f"{home}collections/"), (catalog["help_title"], f"{home}help/"), (catalog["mo_title"], f"{home}month/"), (catalog["camps_title"], f"{home}camps/"), (catalog["mates_title"], f"{home}companions/"), (catalog["lab_title"], f"{home}lab/"), (catalog["out_title"], f"{home}not-listed/"), (catalog["cmp_title"], f"{home}compare/"), (catalog["nav_new"], f"{home}news/"), (catalog["nav_camp"], f"{home}camp/"), (catalog["nav_card"], f"{home}card/"), (catalog["nav_how"], f"{home}how/"), (catalog["gd_name"], f"{home}formats/"), (catalog["qual_title"], f"{home}quality/"), (catalog["aut_title"], f"{home}authors/"), (catalog["cp_title"], f"{home}campers/"), (catalog["arch_title"], f"{home}archive/"), (catalog["nav_add"], f"{home}yours/")]),
            (catalog["footer_project"], [("GitHub", GITHUB), (catalog["footer_rules"], f"{GITHUB}/blob/main/docs/rules.md"),
                                         (catalog["data_title"], f"{home}data/"), (catalog["footer_issue"], f"{GITHUB}/issues")])])


def frame_script(site: boreale.Site, versions: dict, language: str, catalog: dict) -> str:
    """frame.js, the same around every slim page of a language: site/frame.js with its header and its footer."""
    header, footer = chrome(site, versions, language, catalog, "@root@", f"@root@{folder(language)}", "@path@", "sheet")
    # The menu of the languages leads to this page in each: a variant with no such page reads its closest language's.
    for code, near in SHARED.items():
        header = header.replace(f'href="@root@{folder(code)}@path@"', f'href="@root@{folder(near)}@path@"')
    # `sheets`: the folder of the pages this frame goes around. `near`: the variant that reads this language's, by its
    # folder and by what a browser's language looks like when it is that one.
    variant = next((code for code, near in SHARED.items() if near == language), None)
    own = {"folder": folder(language), "sheets": folder(SHARED.get(language, language)), **({"near": {"folder": folder(variant), "is": VARIANTS[variant]}} if variant else {}), "header": header, "footer": footer, "data": {"assets": site_parts.ASSETS, "lang": html_lang(language), "keep": catalog["camp_toggle"], "dot": catalog["camp_dot"], "dotRisk": catalog["camp_dot_risk"], "aged": catalog["camp_kept"], "again": catalog["camp_kept_again"], "thousands": number(1000, language)[1:-3]},
           "drawn": {**{f"crests-{at}": art.crests(at) for at in range(quality.BEST + 1)}, **{f"tile-{name}": drawing for name, drawing in art.TILES.items()}, **{f"dv-{console}": devices.whole(console) for console in CONSOLES}}, "audience": site.audience("@root@"),
           "head": f'{landscape.theme()}\n<link rel="icon" href="@root@assets/favicon.svg" type="image/svg+xml">',
           # In English the page has lang.js itself: it may send the visitor to another language before anything shows.
           "scripts": [*(["lang.js"] if folder(language) else []), "boreale.js", "chrome.js", "once.js", "site.js", "camp.js", "search.js", "works.js", "talk.js", "likes.js", "sheet.js"]}
    morph = (SITE / "assets" / "morph.js").read_text(encoding="utf-8")       # once for a language, not a line in each page
    return morph + (SITE / "frame.js").read_text(encoding="utf-8").replace("{{frame}}", json.dumps(own, ensure_ascii=False, separators=(",", ":")))


# The looks a page has of its own, after the site's.
STYLES = {"picks": ("picks",), "pick": ("picks",), "home": ("home", "picks", "announcements"), "apps": ("home",), "camp": ("camp", "camps"), "camps": ("camps",), "news": ("camp", "announcements"), "card": ("camp", "card"), "formats": ("camp", "formats"), "compare": ("camp", "compare"), "list": ("compare", "picks", "showcase"), "sheet": ("sheet",), "archived": ("home", "sheet"), "aside": ("aside",), "notlisted": ("aside",), "sky": ("sky",), "help": ("help",), "month": ("help",), "campers": ("campers",)}


# What a slim page loads in one file, slim.css, in this order.
SLIM_STYLES = ("boreale", "landscape", "site", "search", "sheet")


@functools.lru_cache(maxsize=None)
def template(name: str) -> str:
    return (SITE / name).read_text(encoding="utf-8") if (SITE / name).exists() else ""


# The pages that show the announcements: what their policy may reach for it, and their scripts.
ANNOUNCING = {"home": "", "news": " frame-src https://giscus.app;"}


def frame(site: boreale.Site, versions: dict, page: str, path: str, language: str, catalog: dict, values: dict, title: str, description: str) -> str:
    """A whole page: site/template.html, or slim.html, around site/<page>.html."""
    lost, slim = page == "lost", page in SLIM
    # GitHub Pages serves the root's 404.html at any address: its links start from the site's root.
    root = urlparse(site.url).path if lost else "../" * (path.count("/") + (1 if folder(language) else 0))
    # A slim page, never at a language's root, names that root by the shortest way.
    home = "../" * path.count("/") if slim else root + folder(language)
    first = {("home", "en-US"): ' data-first-visit=""', ("lost", "en-US"): f' data-lost="{root}"'}.get((page, language), "")
    hidden = lost or os.environ.get("SITE_NOINDEX") == "1"
    # The other languages of a slim page are in the sitemap. In English they are in the page too: lang.js reads them there.
    indexing = site.indexing(language, path, hidden) if hidden or not path.startswith(SLIM_PATHS) else alternates(site, path) if language == "en-US" else f'<link rel="canonical" href="{site.address(language, path)}">'
    image = values.get("share_image") or (share.card(f"{site.url}assets/social/{language}.jpg") if slim else site.share_image(language, catalog["title_home"]))
    own = {
        **values, "assets": site_parts.ASSETS, "assets_host": urlparse(site_parts.ASSETS).netloc, "lang": html_lang(language), "thousands": number(1000, language)[1:-3], "root": root,
        "home": home, "sheets": site_parts.sheets_home(home, language), "page": page, "first": first, "github": GITHUB,
        "title": text(title), "description": text(description), "url": site.address(language, "" if lost else path),
        "og_locale": boreale.OG_LOCALES[language], "share_image": image,
        "indexing": indexing, "theme": landscape.theme(root if page in ("home", "lost") else None),
        "skip": site.skip(catalog), "hero": values["hero"], "sky": values.get("sky") or (landscape.sky() if page in ("home", "lost") else site.sky()), "audience": site.audience(root),
        "styles": "".join(f'<link rel="stylesheet" href="{root}assets/{name}.css">' for name in STYLES.get(page, ())),
        # What was asked for, before lang.js leads to the same page in the visitor's language.
        # lost.js is told which variants read another language's sheets (SHARED), by their folders.
        "before": f'<script src="{root}assets/lost.js" data-shared="{" ".join(f"{folder(code)[:-1]}={folder(near)[:-1]}" for code, near in SHARED.items())}"></script>\n' if lost and not folder(language) else "",
        # A sheet reads the answers of "Works for me" (assets/works.js) and, as a list does, the recommendations
        # (assets/likes.js); a page of ANNOUNCING, the announcements.
        "answers": f" {works_page.HOST}" if page in ("sheet", "list", "campers") else f" {announcements_page.HOST}" if page in ANNOUNCING else f" {camps_page.HOST}" if page == "camps" else "", "framed": ANNOUNCING.get(page, ""),
        "extra": values.get("extra", "") + "".join(f'\n<script src="{root}assets/{name}.js" defer></script>' for name in (["talk", "announcements"] if page == "news" else ["pulse", "announcements"] if page == "home" else ["likes"] if page in ("list", "sheet") else ["campers"] if page == "campers" else [])), "lang_script": f'<script src="{root}assets/lang.js"></script>' if slim and language == "en-US" else "",
        # The visitor's own camp and card: nothing done there is counted (boreale-site's umami.js).
        "main_audience": ' data-audience="private"' if page in ("camp", "card") else "", "camp_toggle": attribute(catalog["camp_toggle"]), "camp_dot": attribute(catalog["camp_dot"]), "camp_dot_risk": attribute(catalog["camp_dot_risk"]), "camp_kept": attribute(catalog["camp_kept"]), "camp_kept_again": attribute(catalog["camp_kept_again"]),
    }
    if not slim:
        own["header"], own["footer"] = chrome(site, versions, language, catalog, root, home, "" if lost else path, page)
    everything = ChainMap(own, catalog)
    body = template(f"{page}.html")
    own["body"] = fill(body, everything) if body else ""
    whole = site.links_out(fill(template("slim.html" if slim else "template.html"), everything))
    # Thousands of pages: no indent and no empty line.
    if not slim:
        return site_parts.nearest(whole, home, language)
    # A category's drawing is the same on thousands of pages: frame.js puts it in its tile.
    for name, drawing in art.TILES.items():
        whole = whole.replace(f' viewBox="0 0 56 56" aria-hidden="true">{drawing}</svg>', f' viewBox="0 0 56 56" aria-hidden="true" data-draw="tile-{name}"></svg>')
    return re.sub(r"\s*\n\s*", "\n", whole)


def alternates(site: boreale.Site, path: str) -> str:
    """A slim page's address in English and in each language, for search engines and for lang.js: a variant with no
    such page (SHARED) is answered by its closest language's."""
    lines = [f'<link rel="canonical" href="{site.address("en-US", path)}">']
    lines += [f'<link rel="alternate" hreflang="{html_lang(code)}" href="{site_parts.sheet_address(site, code, path)}">' for code in CODES]
    return "\n".join([*lines, f'<link rel="alternate" hreflang="x-default" href="{site.address("en-US", path)}">'])


def pictures(out: Path, index: dict, data: Path, held: dict | None) -> set:
    """The icons and captures the index names: only those that are in `data` and that `held`, the have.json of where
    they are served (docs/assets.md), says are published. One that is not is not shown. The ids of the homebrews
    whose shared link has its picture there. Without `held`, all of `data` is taken as published.

    The pages take them from there, and api/1/source.json names that address (own_source.publish): the site has
    none of its own."""
    assets.published(index, data, held)
    return {app["id"] for app in index["apps"]} if held is None else assets.shared(held)


def sitemap(site: boreale.Site, paths: list) -> str:
    """One sitemap, as boreale-site's: each page in each language, with every language's. A variant with no sheets
    (SHARED) has no page for one, and its language is answered there by its closest's."""
    urls = []
    for path in paths:
        slim = path.startswith(SLIM_PATHS)
        where = {code: site_parts.sheet_address(site, code, path) if slim else site.address(code, path) for code in CODES}
        others = "".join(f'    <xhtml:link rel="alternate" hreflang="{html_lang(code)}" href="{address}"/>\n' for code, address in where.items())
        others += f'    <xhtml:link rel="alternate" hreflang="x-default" href="{where["en-US"]}"/>\n'
        urls += [f"  <url>\n    <loc>{address}</loc>\n{others}  </url>\n" for code, address in where.items() if not (slim and code in SHARED)]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'
            f' xmlns:xhtml="http://www.w3.org/1999/xhtml">\n{"".join(urls)}</urlset>\n')


def sitemaps(out: Path, site: boreale.Site, paths: list) -> None:
    """sitemap.xml, the list of the others: each page in each language, with every language's, some paths at a time (a
    sitemap holds 50,000 addresses and 50 MB) and compressed, being the same words over and over."""
    names = []
    for at in range(0, len(paths), PATHS):
        names.append(f"sitemap-{len(names) + 1}.xml.gz")
        (out / names[-1]).write_bytes(gzip.compress(sitemap(site, paths[at:at + PATHS]).encode(), mtime=0))
    (out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     + "".join(f"  <sitemap><loc>{site.url}{name}</loc></sitemap>\n" for name in names) + "</sitemapindex>\n", encoding="utf-8")


def sheets_once(part: tuple) -> set:
    """What every language shares of some sheets, those of WORK's index from one place to another; the keys of the texts they ask for."""
    out, index, site, catalog, known = (WORK[key] for key in ("out", "index", "site", "catalog", "known"))
    words = once.Words(catalog)
    # links_out() reads what comes before <main> as the menu.
    linked = lambda html: site.links_out(f"<main>{html}").removeprefix("<main>")   # noqa: E731
    for app in index["apps"][slice(*part)]:
        path = f"app/{app['id']}/"
        (out / path).mkdir(parents=True, exist_ok=True)
        parts = sheet_page.rest(app, index, once.EVERY, words, once.HOME, site.url, releases.address(followed(app), words))
        rest = fill(template("rest.html"), ChainMap({**parts, "home": once.HOME, "root": once.ROOT}, words))
        lists.write_small(out / path / "sheet.json.gz", {"land": art.land(app["id"], lit(app), app["category"]), "top": {name: linked(parts[name]) for name in sheet_page.TOP if parts[name]}, "rest": linked(rest), "said": sheet_page.told(app, index, known)})
    return words.used


def written_once(out: Path, index: dict, site: boreale.Site, catalog: dict, known: dict, run=map) -> set:
    """What every language shares (once.py): the rest of each sheet and the rows of the lists; the keys of the texts they ask for.
    `run` is map, or one that works side by side: the sheets are the long part, some for each process (it reads WORK)."""
    words = once.Words(catalog)
    linked = lambda html: site.links_out(f"<main>{html}").removeprefix("<main>")   # noqa: E731
    WORK.update(out=out, index=index, site=site, catalog=catalog, known=known)
    count = len(index["apps"])
    for used in run(sheets_once, [(at, at + SOME) for at in range(0, count, SOME)]):
        words.used |= used
    for name, one in relations_page.paged(index).items():
        lists.write_small(out / "author" / name / "sheet.json.gz", {"rest": linked(relations_page.author_lists(one, once.EVERY, words, {}, once.HOME))})
    for console in CONSOLES:
        if on(index["apps"], console):
            lists.write(out / "apps" / console / "rows.json", {"apps": lists.rows(index, console, words)})
            lists.write(out / "authors" / f"{console}.json", {key: linked(value) if key == "cards" else value for key, value in relations_page.authors_on(index, console, words, once.HOME, once.ROOT).items()})
    lists.write(out / "news" / "notes.json", {"notes": news_page.notes(index)})
    lists.write(out / "apps" / "repositories.json", {"apps": {app["repository"]["name"].lower(): [app["id"], app["name"]] for app in index["apps"]}})
    # A search finds a homebrew by its category and its need too.
    return words.used | {f"{kind}_{category}" for kind in ("cat", "need") for category in {app["category"] for app in index["apps"]} if f"{kind}_{category}" in catalog}


def in_language(language: str) -> None:
    """Every page of a language, from what build() put in WORK."""
    out, index, site, versions, catalogs, known, shared, used = (WORK[key] for key in ("out", "index", "site", "versions", "catalogs", "known", "shared", "used"))
    catalog, words, own = catalogs[language], known[language], out / folder(language)
    consoles = [console for console in CONSOLES if on(index["apps"], console)]
    # The shortest way to the language's root; at that root itself, by the site's.
    up = lambda path: "../" * path.count("/") or ("../" if folder(language) else "") + folder(language)   # noqa: E731

    def write(page: str, path: str, make, title: str, description: str, name: str = "index.html", extra: str = "", image: str = "") -> None:
        # A sheet's links to the others climb out of its folder.
        home = urlparse(site.url).path + folder(language) if page == "lost" else up(path)
        target = own / path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        values = {"extra": extra, "share_image": image, **make(home)}
        # What `make` wrote leads to a sheet by `home`, the shortest way; frame() has seen to what goes by the language's folder.
        target.write_text(site_parts.nearest(frame(site, versions, page, path, language, catalog, values, title, description), home, language), encoding="utf-8")

    def follow(path: str, page: str, title: str, apps: list, console: str = "") -> str:
        """Writes a page's feed, and says where it is to the readers that look for it."""
        (own / path).parent.mkdir(parents=True, exist_ok=True)
        (own / path).write_text(releases.feed(site, apps, language, catalog, words, path, page, title, console, index["journal"]["changes"]), encoding="utf-8")
        return releases.discover(up(page), path, title)

    head = lambda path: f'<link rel="search" type="application/opensearchdescription+xml" title="Bivouac" href="{up(path)}opensearch.xml">'   # noqa: E731
    lists.write(own / "words.json", once.words(language, catalog, used, site_parts))
    lists.write(own / "texts.json", {"said": lists.texts(index, language, words)})
    lists.write(own / "found.json", {"words": lists.found(index, language, words)})
    lists.write(own / "risks.json", {"risks": lists.risks(index, language, words)})
    (own / "camp.webmanifest").write_text(camp_page.manifest(language, catalog), encoding="utf-8")
    (own / "frame.js").write_text(frame_script(site, versions, language, catalog), encoding="utf-8")
    for console, held in finds.files(index, language, catalog, words, up("")).items():
        lists.write(own / "finds" / f"{console}.json", held)
    news = follow("feed.xml", "news/", f'{catalog["nav_new"]} · Bivouac', index["apps"])
    (own / "opensearch.xml").write_text(open_data.opensearch(site, language, catalog), encoding="utf-8")
    write("home", "", lambda home: home_page(index, language, catalog, words, home), catalog["title_home"], catalog["description_home"],
          extra=head("") + releases.discover(up(""), "feed.xml", f'{catalog["nav_new"]} · Bivouac') + open_data.website(language, catalog, site))
    write("apps", "apps/", lambda home: apps_page(index, language, catalog, words, home), catalog["title_apps"], catalog["description_apps"], extra=head("apps/"))
    for console in consoles:
        words_of = lambda key: catalog[key].replace("{console}", CONSOLES[console])   # noqa: B023, E731
        path, title = f"apps/{console}/", f'{heading(console, catalog)} · Bivouac'
        about = " ".join(part for part in (catalog["deck_lede"] if console == sheets.DECK else words_of("description_list"), catalog.get(f"system_{console}")) if part)      # its maker, whom people look for
        found = follow(f"{path}feed.xml", path, title, on(index["apps"], console), console)
        write("list", path, lambda home: list_page(index, console, language, catalog, words, home), title, about, extra=head(path) + found)
        write("all", f"{path}all/", lambda home: all_page(index, console, language, catalog, home), f"{CONSOLES[console]}, A – Z · Bivouac", words_of("description_list"))
    for part, key in (("companions", "mates"), ("lab", "lab")):
        write("aside", f"{part}/", lambda home: aside_page.page(index, part, language, catalog, words, home), f'{catalog[f"{key}_title"]} · Bivouac', catalog[f"{key}_lede"])   # noqa: B023
    for console in aside_page.served(index):
        write("aside", f"companions/{console}/", lambda home: aside_page.device_page(index, console, language, catalog, words, home), f'{CONSOLES[console]} · {catalog["mates_title"]} · Bivouac', catalog["mates_lede"])   # noqa: B023
    write("notlisted", "not-listed/", lambda home: not_listed.page(language, catalog, words, home), f'{catalog["out_title"]} · Bivouac', catalog["out_lede"])
    root = lambda home: site_parts.site_root(home, language)   # noqa: E731
    write("picks", "collections/", lambda home: picks_page.all_page(index, language, catalog, words, home, root(home)), f'{catalog["picks_title"]} · Bivouac', catalog["picks_lede"])
    for held in picks_page.shown(index):
        one = held[0]
        write("pick", f"collections/{one['id']}/", lambda home: picks_page.page(index, held, language, catalog, words, home, root(home)),   # noqa: B023
              f'{words.get(one["title"], one["title"])} · Bivouac', words.get(one["summary"], one["summary"]))   # noqa: B023
    write("help", "help/", lambda home: help_page.page(index, language, catalog, words, home, root(home)), f'{catalog["help_title"]} · Bivouac', catalog["help_invite"])
    write("camps", "camps/", lambda home: camps_page.page(catalog), f'{catalog["camps_title"]} · Bivouac', catalog["camps_invite"])
    write("month", "month/", lambda home: month_page.page(index, language, catalog, words, home, root(home)), f'{catalog["mo_title"]} · Bivouac', catalog["mo_invite"])
    write("sky", "sky/", lambda home: sky_page.page(index, language, catalog, home), f'{catalog["sky_title"]} · Bivouac', catalog["sky_invite"])
    write("campers", "campers/", lambda home: campers_page.page(catalog, home, root(home)), f'{catalog["cp_title"]} · Bivouac', catalog["cp_lede"])
    write("news", "news/", lambda home: news_page.page(index, language, catalog, words, home, site), f'{catalog["nav_new"]} · Bivouac', catalog["news_lede"], extra=news)
    write("card", "card/", lambda home: card_page.page(catalog, home), f'{catalog["nav_card"]} · Bivouac', catalog["card_lede"])
    write("formats", "formats/", lambda home: formats_page.page(index, language, catalog, home), f'{catalog["gd_name"]} · Bivouac', catalog["gd_lede"])
    write("compare", "compare/", lambda home: compare_page.page(index, language, catalog), f'{catalog["cmp_title"]} · Bivouac', catalog["cmp_lede"])
    write("camp", "camp/", lambda home: {**camp_page.page(index, catalog), "publish": camps_page.publish(catalog, home)}, f'{catalog["nav_camp"]} · Bivouac', catalog["camp_lede"],
          extra=f'<link rel="manifest" href="{up("camp/")}camp.webmanifest">')
    write("how", "how/", lambda home: how_page.page(index, language, catalog, words, home), catalog["title_how"], catalog["how_lede"])
    write("quality", "quality/", lambda home: quality_page.page(index, language, catalog, home), catalog["qual_page_title"], catalog["qual_lede"])
    write("archive", "archive/", lambda home: archive_page.page(index, language, catalog, words, home), f'{catalog["arch_title"]} · Bivouac', catalog["arch_lede"])
    # An archived homebrew keeps the address of its sheet. In every language: these pages are few.
    for entry in index.get("archived", []):
        write("archived", f"app/{entry['id']}/", lambda home: archive_page.sheet(entry, index, language, catalog, words, home),   # noqa: B023
              f'{entry["name"]} · Bivouac', f'{words.get(entry["summary"], entry["summary"])}. {archive_page.reason(entry, catalog)}')
    write("data", "data/", lambda home: data_page(index, catalog, site, home, site_parts.site_root(home, language)), f'{catalog["data_title"]} · Bivouac', catalog["open_lede"],
          extra=open_data.dataset(index, language, catalog, site))
    write("yours", "yours/", lambda home: yours_page(index, catalog, home), catalog["title_own"], catalog["own_lede"])
    write("takedown", "takedown/", lambda home: takedown_page(catalog, home), f'{catalog["tk_title"]} · Bivouac', catalog["tk_lede"])
    write("lost", "", lambda home: lost_page(catalog, home), catalog["lost_page_title"], catalog["lost_text"], "404.html")
    write("authors", "authors/", lambda home: relations_page.authors_page(index, language, catalog, home), f'{catalog["aut_title"]} · Bivouac', catalog["aut_lede"])
    # A variant with no sheets of its own: its closest language's are read in it (near_pages).
    if language in SHARED:
        return
    for path, page in slim_pages(index):
        target = own / path / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page(language), encoding="utf-8")
    for old, one in relations_page.moves(index).items():
        target = own / "author" / old / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(relations_page.moved(one["login"]), encoding="utf-8")


def slim_pages(index: dict) -> list:
    """[(its path, what gives it in a language)]: each author's page, then each sheet, from what build() put in WORK."""
    site, versions, catalogs, known, shared = (WORK[key] for key in ("site", "versions", "catalogs", "known", "shared"))

    def whole(page: str, path: str, language: str, values: dict, title: str, description: str, extra: str = "", image: str = "") -> str:
        return frame(site, versions, page, path, language, catalogs[language], {"extra": extra, "share_image": image, **values}, title, description)

    def author(name: str, one: dict, language: str) -> str:
        catalog, path = catalogs[language], f"author/{name}/"
        return whole("author", path, language, relations_page.author_page(one, index, language, catalog, known[language], "../" * path.count("/")),
                     f"{one['login']} · Bivouac", catalog["aut_description"].replace("{name}", one["login"]))

    def sheet(app: dict, language: str) -> str:
        catalog, words, path = catalogs[language], known[language], f"app/{app['id']}/"
        summary = words.get(app["summary"], app["summary"])
        return whole("sheet", path, language, sheet_page.page(app, index, language, catalog, words, "../" * path.count("/")),
                     f"{app['name']} · Bivouac", f"{summary}. {', '.join(CONSOLES[one['console']] for one in app['files'])}.",
                     # Its project's feed and its facts for search engines are the same whatever the page: they are said once.
                     extra="" if folder(language) else releases.discover("", followed(app), f"{app['name']} · GitHub") + open_data.program(app, summary, language, catalog, site),
                     image=share.meta(app) if app["id"] in shared else "")

    return ([(f"author/{name}/", functools.partial(author, name, one)) for name, one in relations_page.paged(index).items()]
            + [(f"app/{app['id']}/", functools.partial(sheet, app)) for app in index["apps"]])


PARTS = re.compile(r"(<[^>]+>)")


def differing(read: str, own: str) -> dict:
    """{a text of the page `read`: what `own` says there}, in what a visitor sees of both, for sheet.js to say the second in
    the first. Two pages that are not made of the same parts have nothing to exchange: the page read stays as it is."""
    one, other = (PARTS.split(page[page.index("<body"):]) for page in (read, own))
    if one[1::2] != other[1::2]:
        return {}
    return {html.unescape(before): html.unescape(after) for before, after in zip(one[::2], other[::2]) if before != after}


def near_pages(part: tuple) -> int:
    """For some sheets and authors' pages, from one place to another: what each variant with no page of its own (SHARED)
    says otherwise than the page it reads, put with what is written once (`near` in sheet.json.gz); how many have some."""
    out, index, many = WORK["out"], WORK["index"], 0
    for path, page in slim_pages(index)[slice(*part)]:
        found = {html_lang(code): words for code, near in SHARED.items()
                 if (words := differing((out / folder(near) / path / "index.html").read_text(encoding="utf-8"), page(code)))}
        if found:
            written = json.loads(gzip.decompress((out / path / "sheet.json.gz").read_bytes()))
            lists.write_small(out / path / "sheet.json.gz", {**written, "near": found})
            many += 1
    return many


WORK = {}                   # what the processes of the languages share, read only


def build(out: Path, index: dict, data: Path, url: str = None, held: dict | None = None) -> list:
    """The whole site in `out`, from the index and the pictures of `data`; the paths of its pages, in each language.
    `held` is the have.json of the pictures served apart."""
    if unfit := site_parts.unfit():
        sys.exit(f"build_site: {', '.join(unfit)} cannot read another language's sheets: only a regional variant reads its closest language's (SHARED in tools/site_parts.py)")
    index = dict(index)              # An index of its own: what is worked out from it is kept (site_parts.kept).
    site, catalogs, known = site_of(url), texts(), summaries()
    versions = boreale.latest_versions(sites=site.groups)
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(SITE / "assets", out / "assets")
    boreale.copy_assets(out)
    (out / "assets" / "standin").mkdir(exist_ok=True)
    for category in art.HUES:
        (out / "assets" / "standin" / f"{category}.svg").write_text(art.standin(category), encoding="utf-8")
    comments_page.looks(out / "assets", index["apps"], {comments_page.FRAMED.get(boreale.html_lang(code), boreale.html_lang(code)): catalog for code, catalog in catalogs.items()})
    with (out / "assets" / "showcase.css").open("a", encoding="utf-8") as sheet:
        sheet.write(motifs.styles())
    (out / "assets" / "slim.css").write_text("\n".join((out / "assets" / f"{name}.css").read_text(encoding="utf-8") for name in SLIM_STYLES), encoding="utf-8")
    shutil.copy(SITE / "sw.js", out / "sw.js")       # at the root: a worker only sees the pages under it
    shared = pictures(out, index, data, held)
    card_page.publish(out, index, data)
    own_source.publish(out / "api" / "1", index, {code: words for code, words in known.items() if code != "en-US"}, site.url)
    shutil.copytree(SITE / "api", out / "api" / "1" / "schema")
    open_data.publish(out, index, site)
    search_index.publish(out / "search", index, catalogs, known, NEEDS)
    # Many homebrews: one process for each processor, which starts with all of this in memory. A new set of them
    # for each step, since each reads what the step before left in WORK.
    many = len(index["apps"]) >= MANY
    side = lambda: ProcessPoolExecutor(mp_context=multiprocessing.get_context("fork"))   # noqa: E731

    def beside(step, *given):
        if not many:
            return step(*given, map)
        with side() as pool:
            return step(*given, pool.map)
    used = beside(written_once, out, index, site, catalogs["en-US"], known)
    WORK.update(out=out, index=index, site=site, versions=versions, catalogs=catalogs, known=known, shared=shared, used=used)
    if many:
        with side() as pool:
            list(pool.map(in_language, CODES))
    else:
        for language in CODES:
            in_language(language)
    # Once every language has its pages: what the variants say otherwise than those they read.
    count = len(slim_pages(index))
    beside(lambda run: sum(run(near_pages, [(at, at + SOME) for at in range(0, count, SOME)])))
    consoles = [console for console in CONSOLES if on(index["apps"], console)]
    paths = ["", "apps/", *(f"apps/{console}/" for console in consoles), *(f"apps/{console}/all/" for console in consoles), "companions/", *(f"companions/{console}/" for console in aside_page.served(index)), "lab/", "not-listed/", "help/", "month/", "camps/", "collections/", *(f"collections/{held[0]['id']}/" for held in picks_page.shown(index)), "sky/", "news/", "camp/", "card/", "compare/", "how/", "formats/", "quality/", "data/", "yours/", "takedown/", "authors/", "campers/", "archive/",
             *(f"author/{name}/" for name in relations_page.paged(index)), *(f"app/{entry['id']}/" for entry in [*index["apps"], *index.get("archived", [])])]
    sitemaps(out, site, paths)
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {site.url}sitemap.xml\n", encoding="utf-8")
    (out / "llms.txt").write_text(site.llms(
        catalogs["en-US"]["title_home"], catalogs["en-US"]["description_home"], {code: catalogs[code]["description_home"] for code in CODES},
        [("index.json", f"{open_data.RAW}index.json", "the whole index, made again every day"),
         ("source.json", f"{site.url}api/1/source.json", "the same facts for an app: a list for each console, a file for each homebrew"),
         ("The open format", f"{GITHUB}/blob/main/docs/source.md", "how to read source.json, and how to publish a source of one's own"),
         ("apps.json", f"{site.url}{open_data.API}apps.json", "a light list: names, versions, files, levels, risks"),
         ("versions.json", f"{site.url}{open_data.API}versions.json", "the latest version of each homebrew, by console"),
         ("changes.json", f"{site.url}{open_data.API}changes.json", "what changed lately: homebrew that came in, risks, projects that stopped, levels"),
         ("feed.xml", f"{site.url}feed.xml", "the latest releases, risks and changes, an Atom feed"),
         ("For other programs", f"{GITHUB}/blob/main/docs/interoperability.md", "every address, the badges, the feeds and the link of a camp"),
         ("Its format", f"{GITHUB}/blob/main/docs/format.md", "the fields of index.json"),
         ("The quality grade", f"{GITHUB}/blob/main/docs/quality.md", "the points, the rules and the risks"),
         ("The rules", f"{GITHUB}/blob/main/docs/rules.md", "what is listed, what is not, and what a sheet claims")]), encoding="utf-8")
    shutil.copy(SITE / "assets" / "favicon.ico", out / "favicon.ico")      # asked for at the root by old browsers
    (out / ".nojekyll").write_text("", encoding="utf-8")
    return paths


def main() -> None:
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    out, data = map(Path, sys.argv[1:3])
    index = read(data)
    paths = build(out, index, data, held=json.loads(Path(sys.argv[3]).read_text(encoding="utf-8")) if len(sys.argv) == 4 else None)
    total = sum(path.stat().st_size for path in out.rglob("*") if path.is_file())
    slim = sum(path.startswith(SLIM_PATHS) for path in paths)
    print(f"build_site: {len(paths) * len(CODES) - slim * len(SHARED)} pages, {len(index['apps'])} homebrews of {index['date']}, {total / 1e6:.1f} MB in {out}")


if __name__ == "__main__":
    main()
