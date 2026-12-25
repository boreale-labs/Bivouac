#!/usr/bin/env python3
"""Bivouac's website (site/README.md), made from the data branch.

    tools/build_site.py <out-dir> <data-dir>

<data-dir> holds index.json (docs/format.md). SITE_URL is where the site will be
served (its sites.json address by default), SITE_NOINDEX=1 keeps a preview out of
search engines, SITE_OFFLINE=1 asks nothing of GitHub about the menu's versions.

Python's standard library and library/boreale-site only.
"""
import json
import os
import re
import shutil
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "library" / "boreale-site"), str(ROOT / "tools")]
import boreale_site as boreale  # noqa: E402
import camp_page  # noqa: E402
import open_data  # noqa: E402
import own_source  # noqa: E402
import quality_page  # noqa: E402
import relations_page  # noqa: E402
import releases  # noqa: E402
import share  # noqa: E402
import site_art as art  # noqa: E402
import sheet_page  # noqa: E402
from boreale_site import CODES, LANGUAGES, attribute, fill, folder, html_lang, landscape  # noqa: E402
from site_parts import CONSOLES, GITHUB, MARKED, STATES, by_date, form, listing, lit, on, state, text  # noqa: E402

SITE = ROOT / "site"
SCHEMA = 1
ADDRESS = "https://bivouac.boreale.dev/"
ENTRY = {"key": "bivouac", "name": "Bivouac", "url": ADDRESS, "utm": "bivouac", "repo": None, "status": "preview"}
NEW = 3                     # homebrews of each console on the home page
# A need for each category, the plainest first (need_<category>).
NEEDS = ("saves", "emulators", "streaming", "media", "themes", "controllers", "files", "games", "overlays", "launchers", "mods", "network", "stores", "system")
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


# ---- The lists.

def categories(apps: list, catalog: dict) -> list:
    """[(category, its homebrews)] in the order of their names in the page's language."""
    found = {}
    for app in sorted(apps, key=lambda app: app["name"].lower()):
        found.setdefault(app["category"], []).append(app)
    return sorted(found.items(), key=lambda one: catalog.get(f"cat_{one[0]}", one[0]).lower())


def needs(apps: list, catalog: dict, home: str) -> str:
    """What a newcomer may want to do. Each leads to its category on the console chosen (site.js), the first one here."""
    first, lines = next(iter(CONSOLES)), []
    for category in NEEDS:
        counts = {console: sum(app["category"] == category for app in on(apps, console)) for console in CONSOLES}
        if any(counts.values()):
            lines.append(f'<li data-category="{category}" data-counts="{attribute(json.dumps(counts))}"{"" if counts[first] else " hidden"}><a href="{home}apps/?category={category}">'
                         f'{art.tile(category)}<span>{catalog[f"need_{category}"]}</span><small>{counts[first]}</small></a></li>')
    return f'<ul class="needs">{"".join(lines)}</ul>'


def rows_of_tents(apps: list, console: str, catalog: dict, home: str) -> str:
    """A console's camp: a place on the shore for each category, a tent for each homebrew."""
    places = []
    for category, inside in categories(apps, catalog):
        tents = "".join(art.small(lit(app, console), sum(map(ord, app["id"])) % 3) for app in inside)
        bright = catalog["camp_lit"].replace("{n}", str(sum(lit(app, console) for app in inside)))
        places.append(f'<li class="place n-{min(len(inside), 12)}"><a href="{home}apps/{console}/?category={category}"><span class="tents">{tents}</span>'
                      f'<strong>{catalog.get(f"cat_{category}", category)}</strong> <span class="count">{len(inside)}<span class="sr">, {bright}</span></span></a></li>')
    return f'<h3 class="camp-name">{CONSOLES[console]}</h3><ul class="camp">{"".join(places)}</ul>'


def by_console(apps: list, language: str, catalog: dict, known: dict, home: str, level: int = 3) -> str:
    """The consoles, each with its latest releases and the way to its own list."""
    parts = []
    for console, name in CONSOLES.items():
        if inside := on(apps, console):
            parts.append(f'<section class="console" id="{console}"><h{level}><a href="{home}apps/{console}/">{name}</a> <small>{len(inside)}</small></h{level}>'
                         + listing(by_date(inside, console)[:NEW], language, catalog, known, home, css=" short", level=level + 1, console=console)
                         + f'<p><a class="button" href="{home}apps/{console}/">{catalog["console_see"].replace("{console}", name)}</a></p></section>')
    return f'<div class="consoles-all">{"".join(parts)}</div>'


def console_field(catalog: dict) -> str:
    """The choice of a console, before the words looked for; site.js keeps the last one."""
    inside = "".join(f'<label><input type="radio" name="console" value="{key}"{"" if at else " checked"}><span>{name}</span></label>' for at, (key, name) in enumerate(CONSOLES.items()))
    return f'<fieldset class="pick"><legend class="sr">{catalog["console_label"]}</legend>{inside}</fieldset>'


def console_links(console: str, apps: list, catalog: dict, home: str) -> str:
    """The same choice on a console's list: the others' lists."""
    links = "".join(f'<a href="{home}apps/{key}/" data-console="{key}"{" aria-current=\"page\"" if key == console else ""}>{name}</a>' for key, name in CONSOLES.items() if on(apps, key))
    return f'<nav class="pick" aria-label="{attribute(catalog["console_label"])}">{links}</nav>'


def search_field(catalog: dict) -> str:
    label = attribute(catalog["find_label"])
    return (f'<input type="search" name="q" aria-label="{label}" placeholder="{label}" autocomplete="off" autocapitalize="off" '
            'spellcheck="false" enterkeyhint="search">')


# ---- The pages.

def home_page(index: dict, language: str, catalog: dict, known: dict, home: str) -> dict:
    apps = index["apps"]
    outside = {"ds": '<a href="https://db.universal-team.net">Universal-DB</a>', "wii": '<a href="https://oscwii.org">Open Shop Channel</a>'}
    return {
        "hero": f'<section class="hero">\n    <h1>{catalog["hero_title"]}</h1>\n    <p class="lede">{catalog["hero_lede"]}</p>\n'
                f'    <form class="finder" role="search" action="{home}apps/">{console_field(catalog)}'
                f'<div class="finder-words">{search_field(catalog)}<button class="button primary" type="submit">{catalog["find_button"]}</button></div></form>\n'
                f'    <p class="hero-note"><a class="early" href="{home}how/">{catalog["sites_preview"]}</a> <span>{catalog["hero_note"].replace("{n}", str(len(apps)))}</span></p>\n  </section>\n  '
                + landscape.scene(art.camp(), catalog["scene_label"]),
        "facts": landscape.facts((catalog[f"fact_{key}"], catalog[f"fact_{key}_text"]) for key in ("host", "account", "same")),
        "new": by_console(apps, language, catalog, known, home),
        "needs": needs(apps, catalog, home), "mine": attribute(catalog["mine_new"]),
        "start": landscape.rows((catalog[f"start_{key}"], catalog[f"start_{key}_text"]) for key in ("open", "cost", "go")),
        "answers": answers(catalog),
        "other": fill(catalog["q_other_text"].replace("{ds}", "{{ds}}").replace("{wii}", "{{wii}}"), outside),
    }


def answers(catalog: dict) -> str:
    """The three words, each with its mark."""
    return landscape.rows((state(status, catalog), catalog[f"state_{kind}_text"]) for status, kind in STATES.items())


def apps_page(index: dict, language: str, catalog: dict, known: dict, home: str) -> dict:
    """Every console, before any list."""
    lede = catalog["apps_lede"].replace("{date}", boreale.day(date.fromisoformat(index["date"]), language))
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["nav_apps"]}</h1>\n    <p class="lede">{lede}</p>\n  </section>',
        "consoles": by_console(index["apps"], language, catalog, known, home, level=2),
    }


def list_page(index: dict, console: str, language: str, catalog: dict, known: dict, home: str) -> dict:
    """A console's homebrews, and the filters that make sense there."""
    apps = on(index["apps"], console)
    chips = [("", catalog["console_all"], len(apps))] + [(key, catalog.get(f"cat_{key}", key), len(inside)) for key, inside in categories(apps, catalog)]
    choice = "".join(f'<label class="chip"><input type="radio" name="category" value="{key}"{"" if key else " checked"}>'
                     f'<span>{name} <small>{number}</small></span></label>' for key, name, number in chips)
    lede = catalog["apps_lede"].replace("{date}", boreale.day(date.fromisoformat(index["date"]), language))
    only = f'<label class="only"><input type="checkbox" name="state" value="up"><span>{catalog["filter_up"]}</span></label>' if console in MARKED else ""
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["apps_for"].replace("{console}", CONSOLES[console])}</h1>\n    <p class="lede">{lede}</p>\n    {console_links(console, index["apps"], catalog, home)}\n  </section>',
        "console": console, "only": only, "search_field": search_field(catalog), "chips": choice,
        "quality_filters": quality_page.filters(apps, catalog), "quality_sorts": quality_page.sorts(apps, catalog),
        "found_all": catalog["found"].replace("{n}", f"<b>{len(apps)}</b>"),
        "found_words": attribute(catalog["found"]),
        "list": listing(by_date(apps, console), language, catalog, known, home, level=2, console=console),
    }


def how_page(index: dict, catalog: dict, home: str) -> dict:
    apps = index["apps"]
    camps = [(console, on(apps, console)) for console in MARKED if on(apps, console)]
    tents = [lit(app, console) for console, inside in camps for app in inside]
    return {
        "camp_words": catalog["camp_text"].replace("{n}", f"<b>{sum(tents)}</b>").replace("{total}", str(len(tents))),
        "camp": art.symbols() + "".join(rows_of_tents(inside, console, catalog, home) for console, inside in camps),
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


def data_page(index: dict, catalog: dict, site: boreale.Site, home: str, root: str) -> dict:
    """For those who write programs: every address, and an example of each badge."""
    url, api = site.url, site.url + open_data.API
    first = next((app for app in index["apps"] if (app.get("pictures") or {}).get("icon")), index["apps"][0])
    copy = lambda address: releases.address(address, catalog)   # noqa: E731
    lines = [("open_source", f"{api}source.json"), ("open_whole", f"{open_data.RAW}index.json"), ("open_light", f"{api}apps.json"), ("open_one", f"{api}app/{first['id']}.json"),
             ("open_versions", f"{api}versions.json"), ("open_schema", f"{api}schema/apps.json"), ("open_feeds", site.address("en-US", "feed.xml"))]
    badges = [("badge_small", ""), ("badge_large", "-card")]
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["data_title"]}</h1>\n    <p class="lede">{catalog["open_lede"]}</p>\n  </section>',
        "addresses": landscape.rows((catalog[key], f'<p>{catalog[f"{key}_text"]}</p>{copy(address)}') for key, address in lines),
        "badges": landscape.rows((catalog[key], f'<p><img src="{root}badge/{first["id"]}{css}.svg" alt="{attribute(catalog["badge_alt"].replace("{name}", text(first["name"])))}" loading="lazy"></p>{copy(f"{url}badge/{first["id"]}{css}.svg")}')
                                 for key, css in badges),
        "camp_link": copy(site.address("en-US", "camp/") + "#switch=" + ",".join(app["id"] for app in on(index["apps"], "switch")[:3])),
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
        "og_locale": boreale.OG_LOCALES[language], "share_image": values.get("share_image") or site.share_image(language, catalog["title_home"]),
        "indexing": site.indexing(language, path, hidden), "theme": landscape.theme(root if page == "home" else None),
        "skip": site.skip(catalog), "sky": values.get("sky") or (landscape.sky() if page == "home" else site.sky()), "audience": site.audience(root, exclude_hash="true"),
        "styles": (f'<link rel="stylesheet" href="{root}assets/sheet.css">' if page == "sheet" else "") + (f'<link rel="stylesheet" href="{root}assets/camp.css">' if page in ("camp", "news") else ""),
        "extra": values.get("extra", ""), "camp_toggle": attribute(catalog["camp_toggle"]), "camp_dot": attribute(catalog["camp_dot"]),
        "header": landscape.header(site, language, catalog, root, "" if lost else path, latest=versions, github=GITHUB,
                                   links=[("nav_apps", f"{home}apps/"), ("nav_new", f"{home}news/"), ("nav_camp", f"{home}camp/", {"class": "nav-camp"}), ("nav_how", f"{home}how/")],
                                   cta=("nav_add", f"{home}yours/"), current={"apps": "nav_apps", "list": "nav_apps", "author": "nav_apps", "authors": "nav_apps", "news": "nav_new", "camp": "nav_camp", "how": "nav_how"}.get(page)),
        "footer": landscape.footer(site, language, catalog, root, about=[catalog["footer_about"]], fine=catalog["footer_trademarks"], columns=[
            (catalog["footer_index"], [(catalog["nav_apps"], f"{home}apps/"), (catalog["nav_new"], f"{home}news/"), (catalog["nav_camp"], f"{home}camp/"), (catalog["nav_how"], f"{home}how/"), (catalog["qual_title"], f"{home}quality/"), (catalog["aut_title"], f"{home}authors/"), (catalog["nav_add"], f"{home}yours/")]),
            (catalog["footer_project"], [("GitHub", GITHUB), (catalog["footer_rules"], f"{GITHUB}/blob/main/docs/rules.md"),
                                         (catalog["data_title"], f"{home}data/"), (catalog["footer_issue"], f"{GITHUB}/issues")])]),
    }
    body = SITE / f"{page}.html"
    everything["body"] = fill(body.read_text(encoding="utf-8"), everything) if body.exists() else ""
    return site.links_out(fill(template, everything))


def pictures(out: Path, index: dict, data: Path) -> None:
    """The icons and captures the index names, from beside it; one that is not there is not shown."""
    for app in index["apps"]:
        found = app.get("pictures") or {}
        there = lambda one: one and all(re.fullmatch(r"pictures/[\w-]+/[\w-]+\.webp", one[key]) and (data / one[key]).is_file()   # noqa: E731
                                        for key in ("file", "small") if key in one)
        kept = {"icon": found.get("icon") if there(found.get("icon")) else None, "shots": [shot for shot in found.get("shots") or [] if there(shot)],
                "elsewhere": found.get("elsewhere")}
        app["pictures"] = kept if any(kept.values()) else None
        for one in filter(None, [kept["icon"], *kept["shots"]]):
            for path in {one["file"], one.get("small", one["file"])}:
                (out / path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(data / path, out / path)


def build(out: Path, index: dict, data: Path, url: str = None) -> list:
    """The whole site in `out`, from the index and the pictures of `data`; the paths of its pages, in each language."""
    site, catalogs, known = site_of(url), texts(), summaries()
    versions = boreale.latest_versions(sites=site.groups)
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(SITE / "assets", out / "assets")
    boreale.copy_assets(out)
    pictures(out, index, data)
    own_source.publish(out / "api" / "1", index, {code: words for code, words in known.items() if code != "en-US"}, site.url)
    shutil.copytree(SITE / "api", out / "api" / "1" / "schema")
    open_data.publish(out, index, site)
    shared = share.draw(out, index)
    consoles = [console for console in CONSOLES if on(index["apps"], console)]
    authors = relations_page.with_pages(relations_page.authors(index))
    for app in index["apps"]:
        app["paged"] = {login.lower() for login in (relations_page.login_of(app), *(one["login"] for one in app.get("authors", []))) if login.lower() in authors}
    paths = ["", "apps/", *(f"apps/{console}/" for console in consoles), "news/", "camp/", "how/", "quality/", "data/", "yours/", "authors/", *(f"author/{name}/" for name in authors), *(f"app/{app['id']}/" for app in index["apps"])]
    was = {old.lower(): name for name, olds in relations_page.former().items() if name in authors for old in olds if old.lower() not in authors}
    for language, _, _, _ in LANGUAGES:
        catalog, words = catalogs[language], known[language]

        def write(page: str, path: str, make, title: str, description: str, name: str = "index.html", extra: str = "", image: str = "") -> None:
            # A sheet's links to the others climb out of its folder.
            home = (urlparse(site.url).path if page == "lost" else "../" * (path.count("/") + (1 if folder(language) else 0))) + folder(language)
            target = out / folder(language) / path / name
            target.parent.mkdir(parents=True, exist_ok=True)
            values = {"extra": extra, "share_image": image, **make(home)}
            target.write_text(frame(site, versions, page, path, language, catalog, values, title, description), encoding="utf-8")

        def follow(path: str, page: str, title: str, apps: list, console: str = "") -> str:
            """Writes a page's feed, and says where it is to the readers that look for it."""
            (out / folder(language) / path).parent.mkdir(parents=True, exist_ok=True)
            (out / folder(language) / path).write_text(releases.feed(site, apps, language, catalog, words, path, page, title, console), encoding="utf-8")
            return releases.discover("../" * (page.count("/") + (1 if folder(language) else 0)) + folder(language), path, title)

        def head(path: str) -> str:
            up = "../" * (path.count("/") + (1 if folder(language) else 0)) + folder(language)
            return f'<link rel="search" type="application/opensearchdescription+xml" title="Bivouac" href="{up}opensearch.xml">'

        news = follow("feed.xml", "news/", f'{catalog["nav_new"]} · Bivouac', index["apps"])
        (out / folder(language) / "opensearch.xml").write_text(open_data.opensearch(site, language, catalog), encoding="utf-8")
        write("home", "", lambda home: home_page(index, language, catalog, words, home), catalog["title_home"], catalog["description_home"],
              extra=head("") + releases.discover(folder(language) and "../" + folder(language), "feed.xml", f'{catalog["nav_new"]} · Bivouac') + open_data.website(language, catalog, site))
        write("apps", "apps/", lambda home: apps_page(index, language, catalog, words, home), catalog["title_apps"], catalog["description_apps"], extra=head("apps/"))
        for console in consoles:
            words_of = lambda key: catalog[key].replace("{console}", CONSOLES[console])   # noqa: B023, E731
            path, title = f"apps/{console}/", f'{words_of("apps_for")} · Bivouac'
            found = follow(f"{path}feed.xml", path, title, on(index["apps"], console), console)
            write("list", path, lambda home: list_page(index, console, language, catalog, words, home), title, words_of("description_list"), extra=head(path) + found)
        write("news", "news/", lambda home: releases.page(index, language, catalog, words, home, site), f'{catalog["nav_new"]} · Bivouac', catalog["news_lede"].replace("{n}", str(releases.DAYS)), extra=news)
        write("camp", "camp/", lambda home: camp_page.page(index, language, catalog, words, home), f'{catalog["nav_camp"]} · Bivouac', catalog["camp_lede"])
        (out / folder(language) / "camp" / "rows.json").write_text(camp_page.rows(index, language, catalog, words, "../" * (2 if folder(language) else 1) + folder(language)), encoding="utf-8")
        write("how", "how/", lambda home: how_page(index, catalog, home), catalog["title_how"], catalog["how_lede"])
        write("quality", "quality/", lambda home: quality_page.page(index, catalog, home), catalog["qual_page_title"], catalog["qual_lede"])
        write("data", "data/", lambda home: data_page(index, catalog, site, home, home.removesuffix(folder(language))), f'{catalog["data_title"]} · Bivouac', catalog["open_lede"],
              extra=open_data.dataset(index, language, catalog, site))
        write("yours", "yours/", lambda home: yours_page(index, catalog, home), catalog["title_own"], catalog["own_lede"])
        write("lost", "", lambda home: lost_page(catalog, home), catalog["lost_page_title"], catalog["lost_text"], "404.html")
        write("authors", "authors/", lambda home: relations_page.authors_page(index, language, catalog, home), f'{catalog["aut_title"]} · Bivouac', catalog["aut_lede"])
        for name, one in authors.items():
            write("author", f"author/{name}/", lambda home: relations_page.author_page(one, index, language, catalog, words, home),   # noqa: B023
                  f"{one['login']} · Bivouac", catalog["aut_description"].replace("{name}", one["login"]))
        for old, name in was.items():
            target = out / folder(language) / "author" / old / "index.html"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(relations_page.moved(authors[name]["login"]), encoding="utf-8")
        for app in index["apps"]:
            path, summary = f"app/{app['id']}/", words.get(app["summary"], app["summary"])
            title = f"{app['name']} · Bivouac"
            found = follow(f"{path}feed.xml", path, title, [app])
            feed = releases.address(site.address(language, f"{path}feed.xml"), catalog)
            write("sheet", path, lambda home: sheet_page.page(app, index, language, catalog, words, home, site.url, feed),
                  title, f"{summary}. {', '.join(CONSOLES[one['console']] for one in app['files'])}.",
                  extra=found + open_data.program(app, summary, language, catalog, site), image=share.meta(site, app) if app["id"] in shared else "")
    (out / "sitemap.xml").write_text(site.sitemap(paths), encoding="utf-8")
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {site.url}sitemap.xml\n", encoding="utf-8")
    (out / "llms.txt").write_text(site.llms(
        catalogs["en-US"]["title_home"], catalogs["en-US"]["description_home"], {code: catalogs[code]["description_home"] for code in CODES},
        [("index.json", f"{open_data.RAW}index.json", "the whole index, made again every day"),
         ("source.json", f"{site.url}api/1/source.json", "the same facts for an app: a list for each console, a file for each homebrew"),
         ("The open format", f"{GITHUB}/blob/main/docs/source.md", "how to read source.json, and how to publish a source of one's own"),
         ("apps.json", f"{site.url}{open_data.API}apps.json", "a light list: names, versions, files, levels, risks"),
         ("versions.json", f"{site.url}{open_data.API}versions.json", "the latest version of each homebrew, by console"),
         ("feed.xml", f"{site.url}feed.xml", "the latest releases, an Atom feed"),
         ("For other programs", f"{GITHUB}/blob/main/docs/interoperability.md", "every address, the badges, the feeds and the link of a camp"),
         ("Its format", f"{GITHUB}/blob/main/docs/format.md", "the fields of index.json"),
         ("The quality scale", f"{GITHUB}/blob/main/docs/quality.md", "the levels, their rules and the risks"),
         ("The rules", f"{GITHUB}/blob/main/docs/rules.md", "what is listed, what is not, and what a sheet claims")]), encoding="utf-8")
    shutil.copy(SITE / "assets" / "favicon.ico", out / "favicon.ico")      # asked for at the root by old browsers
    (out / ".nojekyll").write_text("", encoding="utf-8")
    return paths


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    out, data = map(Path, sys.argv[1:])
    index = read(data)
    paths = build(out, index, data)
    total = sum(path.stat().st_size for path in out.rglob("*") if path.is_file())
    print(f"build_site: {len(paths) * len(CODES)} pages, {len(index['apps'])} homebrews of {index['date']}, {total / 1e6:.1f} MB in {out}")


if __name__ == "__main__":
    main()
