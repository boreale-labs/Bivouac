"""What the site's pages share (build_site.py, sheet_page.py): how a size, a day
or a number is written, a homebrew's icon and answer, and the list of homebrews.
"""
import html
import sys
import unicodedata
from datetime import date, timedelta
from urllib.parse import quote, urlparse

import boreale_site as boreale
import quality
import site_art as art
from boreale_site import folder
from assets import ADDRESS as ASSETS
from once import EVERY, ROOT, Mark
from sheets import MODELS

GITHUB = "https://github.com/boreale-labs/Bivouac"
# The consoles, in the order shown: each has its own list. One more is a line here, and one in sheets.py.
CONSOLES = {"switch": "Switch", "switch2": "Switch\u00a02", "n3ds": "3DS", "nds": "DS", "wiiu": "Wii\u00a0U", "wii": "Wii", "gamecube": "GameCube", "ps2": "PS2", "ps3": "PS3", "ps4": "PS4", "ps5": "PS5", "psp": "PSP", "vita": "PS\u00a0Vita", "xbox": "Xbox\u00a0(2001)", "xbox360": "Xbox\u00a0360", "xboxone": "Xbox\u00a0One/Series", "webos": "webOS", "tizen": "Tizen", "deck": "Steam\u00a0Deck"}
DECK = "deck"                          # the Steam Deck, whose homebrew are all plugins of Decky Loader
SCREENS = ("webos", "tizen")            # the televisions among them
MARKED = ("switch", "switch2")          # those whose programs say whether they were built for today's system
# What a homebrew does, and what it is asked for with, come from another language's when one has none of its own.
CLOSEST = {"fr-CA": "fr", "es-419": "es", "pt-BR": "pt"}
# The setting of how many languages have sheets and authors' pages of their own (site/README.md, "Weight"): every one
# but these. Those of the language named stand for them, and frame.js gives them the variant's menus and words. Their
# other pages are their own. Only a regional variant, read in its closest language (CLOSEST): build_site.py stops on
# anything else. Nothing else is to change: the browser's languages a variant is known by are VARIANTS, for all three.
SHARED = {"fr-CA": "fr", "es-419": "es"}
# A browser's language that is a variant's, among those of its closest language (lang.js chooses the same way).
VARIANTS = {"fr-CA": "^fr-ca\\b", "es-419": "^es-(?!es\\b)", "pt-BR": "^pt-br\\b"}
LATELY = 7                  # days in which a release is a recent one, on the home page
STATES = {"up-to-date": "up", "may-crash": "risk", "not-verifiable": "unknown"}


def text(value) -> str:
    return html.escape(str(value), quote=True)


def units(language: str) -> list:
    return {"fr": ["Ko", "Mo"], "fr-CA": ["Ko", "Mo"], "ru": ["КБ", "МБ"]}.get(language, ["KB", "MB"])


def size(number: int, language: str) -> str:
    """A file's size as the language writes it."""
    if language == EVERY:
        return Mark(f"%{number}")
    small, large = units(language)
    amount, unit = (number / 1024, small) if number < 1024 * 1024 else (number / 1024 / 1024, large)
    written = f"{amount:.0f}" if amount >= 100 or unit == small else f"{amount:.1f}"
    return (written if language in ("en-US", "es-419", "ja", "ko", "zh-Hans", "zh-Hant") else written.replace(".", ",")) + f"\u00a0{unit}"


def number(value: int, language: str) -> str:
    """A whole number, its thousands apart as the language does."""
    if language == EVERY:
        return Mark(f"#{value}")
    mark = {"en-US": ",", "es-419": ",", "ja": ",", "ko": ",", "zh-Hans": ",", "zh-Hant": ",",
            "fr": "\u202f", "fr-CA": "\u00a0", "ru": "\u00a0", "es": "\u00a0"}.get(language, ".")
    return f"{value:,}".replace(",", mark)


def percent(language: str) -> str:
    """What stands between a number and its percent sign."""
    return Mark("&") if language == EVERY else "\u00a0" if language in ("fr", "de", "es", "ru", "fr-CA") else ""


def day(written: str, language: str) -> str:
    """A day of the index (2026-12-25) as the language writes it."""
    return Mark(f"@{written}") if language == EVERY else boreale.day(date.fromisoformat(written), language)


def when(written: str, language: str) -> str:
    """The same, which site.js says from today where it is close."""
    return f'<time datetime="{text(written)}">{day(written, language)}</time>'


def followed(app: dict) -> str:
    """Where one homebrew is followed: the feed GitHub makes for every repository, of its releases or of its tags."""
    return f'https://github.com/{app["repository"]["name"]}/releases.atom'


def link(address: str) -> str:
    """An address of the index, only if it is GitHub's: nothing else is ever linked from a sheet."""
    if urlparse(address).scheme != "https" or urlparse(address).hostname != "github.com":
        sys.exit(f"build_site: {address} is not GitHub's")
    return text(address)


def newest(app: dict, console: str = "") -> dict:
    """Its latest file, or the one for a console."""
    return max((file for file in app["files"] if console in ("", file["console"])), key=lambda file: file["date"])


def on(apps: list, console: str) -> list:
    """The homebrews that have a file for a console."""
    return [app for app in apps if any(file["console"] == console for file in app["files"])]


def marked(app: dict) -> list:
    """Its files that can be up to date or not: the other devices have nothing of the kind."""
    return [file for file in app["files"] if file["console"] in MARKED]


def by_date(apps: list, console: str = "") -> list:
    """The latest release first, then by name; Boréale's own like the others."""
    return sorted(sorted(apps, key=lambda app: app["name"].lower()), key=lambda app: newest(app, console)["date"], reverse=True)


def lately(apps: list, console: str = "") -> list:
    """The most popular of what came out in the last days first: by day alone, the first of a busy day are those whose name
    starts with an A. Then the others, the latest first."""
    latest = by_date(apps, console)
    since = str(date.fromisoformat(newest(latest[0], console)["date"]) - timedelta(days=LATELY)) if latest else ""
    recent = [app for app in latest if newest(app, console)["date"] >= since]
    return by_popularity(recent) + latest[len(recent):]


def categories(apps: list, catalog: dict) -> list:
    """[(category, its homebrews)] in the order of their names in the page's language."""
    found = {}
    for app in sorted(apps, key=lambda app: app["name"].lower()):
        found.setdefault(app["category"], []).append(app)
    return sorted(found.items(), key=lambda one: catalog.get(f"cat_{one[0]}", one[0]).lower())


def downloads(app: dict) -> int:
    return (app.get("life") or {}).get("downloads") or 0


def by_use(apps: list) -> list:
    """The most downloaded first, then by name; Boréale's own like the others."""
    return sorted(apps, key=lambda app: (-downloads(app), app["name"].lower()))


def by_popularity(apps: list) -> list:
    """The most followed and downloaded first (tools/popularity.py); before the index says it, the most downloaded."""
    return sorted(by_use(apps), key=lambda app: -(app.get("popularity") or {}).get("points", 0))


def rising(app: dict) -> float:
    """How fast it gains stars for its size; 0 when it does not stand out."""
    return (app.get("popularity") or {}).get("rising") or 0


def lit(app: dict, console: str = "") -> bool:
    """A tent is lit when all its files are up to date, or have no such answer to give."""
    return all(file["status"] == "up-to-date" for file in marked(app) if console in ("", file["console"]))


def kept(make):
    """What is worked out once from an index, however many pages ask for it: build() gives them all the same one."""
    last = {}

    def get(index: dict):
        if last.get("of") is not index:
            last.update(of=index, got=make(index))
        return last["got"]
    return get


def author(app: dict, catalog: dict, address: str) -> str:
    """Whose it is, and the way to their other homebrews."""
    login = app["repository"]["name"].split("/")[0]
    return f'<a href="{address}">{catalog["by_us"]}</a>' if app.get("ours") else catalog["by"].replace("{author}", f'<a href="{address}">{text(login)}</a>')


def row_author(app: dict, catalog: dict) -> str:
    """Whose it is, without a link: where the whole card leads to the sheet."""
    return catalog["by_us"] if app.get("ours") else catalog["by"].replace("{author}", text(app["repository"]["name"].split("/")[0]))


def said(app: dict, known: dict, language: str, field: str = "summary") -> str:
    """What the sheet says, in the page's language, or in English and marked so."""
    if language == EVERY:
        return Mark(f"~{app['id']}")              # Of a homebrew, only its summary is in what is written once.
    english = app[field]
    if language == "en-US" or english in known:
        return text(known.get(english, english))
    return f'<span lang="en">{text(english)}</span>'


def state(status: str, catalog: dict, before: str = "") -> str:
    kind = STATES.get(status, "unknown")
    return f'<span class="state {kind}"><i aria-hidden="true"></i>{before}{catalog[f"state_{kind}"]}</span>'


def limits(file: dict, catalog: dict) -> str:
    """The system versions its author gives, in two words."""
    found = file.get("firmware") or {}
    low, high = text(found.get("min", "")), text(found.get("max", ""))
    if not low and not high:
        return ""
    return catalog["fw_short"].replace("{range}", f"{low} – {high}" if low and high else f"≥\u00a0{low}" if low else f"≤\u00a0{high}")


def model(file: dict, catalog: dict) -> str:
    """The one model of its console it is for, in a few words."""
    found = file.get("model")
    return catalog[f"model_{found['how']}"].replace("{model}", MODELS[file["console"]][found["name"]]) if found else ""


def fold(name: str, title: str, body: str, gist: str = "", lede: str = "", wide: bool = False, opened: bool = False, level: int = 2, among: str = "") -> str:
    """A part of a page: one line, its name and `gist`, what it comes to; it opens on the rest. Of those with the same `among`, one is open at a time."""
    said_first = f'<div class="fold-lede">{lede}</div>' if lede else ""
    return (f'<details class="leaf" id="{name}"{f' name="{among}"' if among else ""}{" open" if opened else ""}><summary><h{level}>{title}</h{level}>{f"""<span class="gist">{gist}</span>""" if gist else ""}</summary>'
            f'<div class="fold-in{" wide" if wide else ""}">{said_first}<div class="fold-body">{body}</div></div></details>')


def for_one(console: str, catalog: dict) -> str:
    """A console's name before what is said of it, with the colon as the language writes it."""
    return f'{CONSOLES[console]}{catalog["colon"]}'


def said_of(file: dict, catalog: dict, before: str = "") -> str:
    """What a list says of one file: whether it is up to date, or elsewhere what it is."""
    if file["console"] in MARKED:
        return state(file["status"], catalog, before)
    # A plugin of the Steam Deck is a zip whatever it does: what it is says more.
    return f'<span class="kind">{before}{catalog["kind_deck" if file["console"] == DECK else f"kind_{file["kind"]}"]}</span>'


def states(app: dict, catalog: dict, console: str = "") -> str:
    """A homebrew's answer on a console; without one, each console's when they differ."""
    files = [file for file in app["files"] if console in ("", file["console"])]
    if len({(file["status"], file.get("kind")) for file in files}) == 1:
        return said_of(files[0], catalog)
    return "".join(said_of(file, catalog, for_one(file["console"], catalog)) for file in files)


# ---- The quality scale, on a card (the rest is in quality_page.py).

def rank(app: dict) -> int | None:
    """Its place among the grades, for the sorts and the filters: 0 below 3 out of 5 or not rated, then 1, 2 and 3 for 3, 4 and 5."""
    given = quality.grade(app)
    return None if given is None else max(0, given - 2)


def level_mark(app: dict, catalog: dict, drawn: bool = True) -> str:
    """Its grade: crests filled up to it, and one word."""
    at = quality.grade(app)
    if at is None:
        return ""
    mark = "" if drawn else f' data-draw="crests-{at}"'
    return f'<span class="level{"" if at else " unrated"}"{mark}>{art.crests(at) if drawn else ""}<span class="sr">{catalog["qual_word"]}{catalog["colon"]}</span><span>{catalog[f"grade_{at}"]}{f'<span class="sr">, {out_of(at, catalog)}</span>' if at else ""}</span></span>'


def out_of(grade: int, catalog: dict) -> str:
    return catalog["grade_of"].replace("{n}", str(grade))


def marks(app: dict, catalog: dict) -> str:
    """On a card: one quiet sign when what it does goes deep. What its author documents is on its sheet, and marks nobody."""
    return f'<span class="deep">{art.DEEP}{catalog["deep_mark"]}</span>' if quality.deep(app) else ""


def left(app: dict) -> bool:
    """Nobody looks after it any more."""
    return (app.get("upkeep") or {}).get("state") in ("archived", "unmaintained")


def order(app: dict) -> int:
    """For the sort by what it changes on the device, the least first; 10 or more when it goes deep. A documented risk counts for nothing."""
    far = (app.get("touches") or {}).get("reach")
    return (10 if quality.deep(app) else 0) + {"files": 0, "running": 1, "data": 3, "storage": 4}.get(far, 2)


def site_root(home: str, language: str) -> str:
    """The way to the site's root, from the way to the language's own pages."""
    if language == EVERY:
        return ROOT
    own = folder(language)
    return home if not own else home.removesuffix(own) if home.endswith(own) else f"{home}../"


def unfit() -> list:
    """What SHARED asks for that the site cannot do: a language that is no variant, or read in another than its closest."""
    return sorted(code for code, near in SHARED.items() if CLOSEST.get(code) != near or code not in VARIANTS)


def sheets_home(home: str, language: str) -> str:
    """The way to the sheets and the authors' pages a language reads, from the way to its own pages: its closest
    language's, for a variant that has none (SHARED)."""
    return f"{site_root(home, language)}{folder(SHARED[language])}" if language in SHARED else home


def nearest(page: str, home: str, language: str) -> str:
    """A page of a variant with no sheets of its own, its links to a sheet or to an author leading to those it reads.
    once.js does the same to what is written once."""
    if language not in SHARED:
        return page
    sheets = sheets_home(home, language)
    return page.replace(f'"{home}app/', f'"{sheets}app/').replace(f'"{home}author/', f'"{sheets}author/')


def sheet_address(site, language: str, path: str) -> str:
    """The address of a sheet or of an author's page as a language reads it."""
    return site.address(SHARED.get(language, language), path)


def tint(app: dict) -> str:
    """The class of a homebrew's colour: its icon's, or its category's."""
    icon = (app.get("pictures") or {}).get("icon")
    if not icon:
        return f"c-{app['category']}"
    return "h-grey" if icon["hue"] is None else f"h-{icon['hue']}"


def pictured(path: str) -> str:
    """Where a picture is: they are served apart from the site (docs/assets.md)."""
    return ASSETS + text(path)


def tile(app: dict, root: str, css: str = "") -> str:
    """A homebrew's icon, or when it has none to show a stand-in that looks like one: the camp of its category, stitched
    round, with the initial of its name (standin() in site_art.py, .tile.standin in site.css)."""
    icon = (app.get("pictures") or {}).get("icon")
    if not icon:
        return f'<span class="tile standin c-{app["category"]}{" " + css if css else ""}" data-initial="{text(app["name"][:1].upper())}" aria-hidden="true"></span>'
    side, late = (128, "") if css else (56, ' loading="lazy"')
    return f'<img class="tile logo{" " + css if css else ""}" src="{pictured(icon["file"])}" width="{side}" height="{side}" alt=""{late} decoding="async">'


def cover(app: dict) -> str:
    """The top of a homebrew's card in a console's list: its first capture, or else a landscape in its colour, which
    showcase.css draws with the thing of its category (motifs.py), lit when it is up to date. The list shows neither when
    it is read as rows."""
    shots = (app.get("pictures") or {}).get("shots")
    if not shots:
        light = "<i></i>" if lit(app) else ""
        return f'<span class="app-cover {tint(app)} motif-{app["category"]}" aria-hidden="true">{light}</span>'
    return f'<img class="app-cover" src="{pictured(shots[0].get("small") or shots[0]["file"])}" alt="" loading="lazy" decoding="async">'


def facts_row(app: dict, language: str, catalog: dict, known: dict, home: str, level: int = 3, console: str = "") -> str:
    """A homebrew's row after its icon."""
    file = newest(app, console)
    under = "".join(f"<span>{one}</span>" for one in (limits(file, catalog), model(file, catalog)) if one) if console else "".join(f"<span>{CONSOLES[one['console']]}</span>" for one in app["files"])
    return (f'<div class="app-what"><h{level}><a href="{home}app/{app["id"]}/">{text(app["name"])}</a></h{level}>'
            f'<p>{said(app, known, language)}</p></div>'
            f'<div class="app-state">{states(app, catalog, console)}{f'<span class="left"><i aria-hidden="true"></i>{catalog["rel_left"]}</span>' if left(app) else ""}{level_mark(app, catalog)}{marks(app, catalog)}{f'<small class="consoles">{under}</small>' if under else ""}</div>'
            f'<small class="app-version"><b>{text(file["version"])}</b> {when(file["date"], language)}</small>')


def row(app: dict, language: str, catalog: dict, known: dict, home: str, level: int = 3, console: str = "", more: str = "", data: dict = None, card: bool = False) -> str:
    """A homebrew in a list: in a console's own, only what is said of its file for that console. `more` comes under it,
    `data` with its attributes, `card` gives it the top of a card (cover); camp.js keeps it by its `key`. What a list is sorted and searched by is in rows.json (lists.py)."""
    file = newest(app, console)
    data = {"id": app["id"], "key": f'{app["id"]}@{file["console"]}', "version": file["version"], **(data or {})}
    attributes = "".join(f' data-{key}="{text(value)}"' for key, value in data.items())
    return (f'<li class="app"{attributes}>{cover(app) if card else ""}{tile(app, site_root(home, language))}{facts_row(app, language, catalog, known, home, level, console)}'
            f'{f'<div class="app-more">{more}</div>' if more else ""}</li>')


def listing(apps: list, *arguments, css: str = "", level: int = 3, console: str = "") -> str:
    return f'<ul class="apps{css}">' + "\n".join(row(app, *arguments, level=level, console=console) for app in apps) + "</ul>"


def letter(name: str) -> str:
    """The place of a name from A to Z: its first letter without its accent, or "0 – 9" for all that is not one."""
    first = unicodedata.normalize("NFKD", name)[:1].upper()
    return first if "A" <= first <= "Z" else "0 – 9"


def by_letter(names: list, catalog: dict, looking: str, count: str, choice: str = "", facts: str = "") -> str:
    """Many names, [(name, its line)] in their order: a field that looks among them (names.js), then a tile for each letter,
    which opens on its own. Each line is in the page: it reads without a script. `looking` is what the field asks for,
    `count` how what it finds is counted. `choice`: the devices to keep the names of one of them, which `facts` says
    (<facts><console>.json, written once for every language)."""
    letters = {}
    for name, line in names:
        letters.setdefault(letter(name), []).append(line)
    tiles = "".join(f'<details><summary>{key} <small>{len(lines)}</small></summary><ul class="names">{"".join(lines)}</ul></details>' for key, lines in sorted(letters.items()))
    label = html.escape(looking, quote=True)
    return (f'<div class="by-letter"{f' data-facts="{facts}"' if facts else ""}><form class="names-find" role="search" hidden>{choice}<div class="filters-words"><input type="search" name="q" data-audience="search" aria-label="{label}" placeholder="{label}" autocomplete="off" autocapitalize="off" '
            f'spellcheck="false" enterkeyhint="search"></div></form><p class="names-said" role="status" data-found="{html.escape(count, quote=True)}" data-none="{html.escape(catalog["names_none"], quote=True)}"></p>'
            f'<ol class="names names-found" hidden></ol><p class="more-of" hidden><button class="button" type="button">{catalog["s_rest"]}</button></p><div class="letters">{tiles}</div></div>')


def form(template: str, **fields) -> str:
    """One of the repository's issue forms, already told which homebrew."""
    return f"{GITHUB}/issues/new?template={template}.yml" + "".join(f"&amp;{key}={quote(value)}" for key, value in fields.items())
