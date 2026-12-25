"""What the site's pages share (build_site.py, sheet_page.py): how a size, a day
or a number is written, a homebrew's icon and answer, and the list of homebrews.
"""
import html
import sys
from datetime import date
from urllib.parse import quote, urlparse

import boreale_site as boreale
import quality
import site_art as art
from boreale_site import folder

GITHUB = "https://github.com/boreale-labs/Bivouac"
# The consoles, in the order shown: each has its own list. One more is a line here, and one in sheets.py.
CONSOLES = {"switch": "Switch", "switch2": "Switch\u00a02", "ps4": "PS4", "ps5": "PS5"}
MARKED = ("switch", "switch2")          # those whose programs say whether they were built for today's system
STATES = {"up-to-date": "up", "may-crash": "risk", "not-verifiable": "unknown"}


def text(value) -> str:
    return html.escape(str(value), quote=True)


def size(number: int, language: str) -> str:
    """A file's size as the language writes it."""
    units = {"fr": ("Ko", "Mo"), "fr-CA": ("Ko", "Mo"), "ru": ("КБ", "МБ")}.get(language, ("KB", "MB"))
    amount, unit = (number / 1024, units[0]) if number < 1024 * 1024 else (number / 1024 / 1024, units[1])
    written = f"{amount:.0f}" if amount >= 100 or unit == units[0] else f"{amount:.1f}"
    return (written if language in ("en-US", "es-419", "ja", "ko", "zh-Hans", "zh-Hant") else written.replace(".", ",")) + f"\u00a0{unit}"


def number(value: int, language: str) -> str:
    """A whole number, its thousands apart as the language does."""
    mark = {"en-US": ",", "es-419": ",", "ja": ",", "ko": ",", "zh-Hans": ",", "zh-Hant": ",",
            "fr": "\u202f", "fr-CA": "\u00a0", "ru": "\u00a0", "es": "\u00a0"}.get(language, ".")
    return f"{value:,}".replace(",", mark)


def when(day: str, language: str) -> str:
    """A day, which site.js says from today where it is close."""
    return f'<time datetime="{text(day)}">{boreale.day(date.fromisoformat(day), language)}</time>'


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
    """Its files that can be up to date or not: a PlayStation has nothing of the kind."""
    return [file for file in app["files"] if file["console"] in MARKED]


def by_date(apps: list, console: str = "") -> list:
    """The latest release first, then by name; Boréale's own like the others."""
    return sorted(sorted(apps, key=lambda app: app["name"].lower()), key=lambda app: newest(app, console)["date"], reverse=True)


def lit(app: dict, console: str = "") -> bool:
    """A tent is lit when all its files are up to date, or have no such answer to give."""
    return all(file["status"] == "up-to-date" for file in marked(app) if console in ("", file["console"]))


def author_address(app: dict, login: str, home: str) -> str:
    """Their page here, or their account when this is their only homebrew (`paged`, build_site.py)."""
    return f"{home}author/{login.lower()}/" if login.lower() in app.get("paged", ()) else f"https://github.com/{text(login)}"


def author(app: dict, catalog: dict, home: str) -> str:
    """Whose it is, and the way to their other homebrews."""
    login = app["repository"]["name"].split("/")[0]
    address = author_address(app, login, home)
    return f'<a href="{address}">{catalog["by_us"]}</a>' if app.get("ours") else catalog["by"].replace("{author}", f'<a href="{address}">{text(login)}</a>')


def said(app: dict, known: dict, language: str, field: str = "summary") -> str:
    """What the sheet says, in the page's language, or in English and marked so."""
    english = app[field]
    if language == "en-US" or english in known:
        return text(known.get(english, english))
    return f'<span lang="en">{text(english)}</span>'


def state(status: str, catalog: dict, before: str = "") -> str:
    kind = STATES.get(status, "unknown")
    if kind == "risk":          # A documented one: the mark every risk has.
        return f'<span class="danger crash">{art.WARNING}{before}{catalog["state_risk"]}</span>'
    return f'<span class="state {kind}"><i aria-hidden="true"></i>{before}{catalog[f"state_{kind}"]}</span>'


def limits(file: dict, catalog: dict) -> str:
    """The system versions its author gives, in two words."""
    found = file.get("firmware") or {}
    low, high = text(found.get("min", "")), text(found.get("max", ""))
    if not low and not high:
        return ""
    return catalog["fw_short"].replace("{range}", f"{low} – {high}" if low and high else f"≥\u00a0{low}" if low else f"≤\u00a0{high}")


def said_of(file: dict, catalog: dict, before: str = "") -> str:
    """What a list says of one file: whether it is up to date, or on a PlayStation what it is."""
    if file["console"] in MARKED:
        return state(file["status"], catalog, before)
    return f'<span class="kind">{before}{catalog[f"kind_{file["kind"]}"]}</span>'


def states(app: dict, catalog: dict, console: str = "") -> str:
    """A homebrew's answer on a console; without one, each console's when they differ."""
    files = [file for file in app["files"] if console in ("", file["console"])]
    if len({(file["status"], file.get("kind")) for file in files}) == 1:
        return said_of(files[0], catalog)
    return "".join(said_of(file, catalog, f"{CONSOLES[file['console']]}: ") for file in files)


# ---- The quality scale, on a card (the rest is in quality_page.py).

def rank(app: dict) -> int | None:
    found = (app.get("quality") or {}).get("level")
    return quality.LEVELS.index(found) if found in quality.LEVELS else None


def level_mark(app: dict, catalog: dict) -> str:
    """A level: a mountain filled up to it, and its name."""
    at = rank(app)
    if at is None:
        return ""
    return f'<span class="level">{art.peak(at)}<span class="sr">{catalog["qual_word"]}: </span>{catalog[f"qual_{quality.LEVELS[at]}"]}</span>'


def marks(app: dict, catalog: dict, without_read: bool = False) -> str:
    """On a card: one mark for each kind of risk. The one read in a file is already the file's answer there."""
    kinds = [risk["kind"] for risk in app.get("risks") or [] if risk["kind"] in quality.RISKS and not (without_read and risk.get("read"))]
    return "".join(f'<span class="danger {kind}">{art.WARNING}{catalog[f"risk_{kind}"]}</span>' for kind in dict.fromkeys(kinds))


def order(app: dict) -> int:
    """For the sort by risk, the least first: a documented one outweighs whatever the homebrew changes."""
    kinds = [risk["kind"] for risk in app.get("risks") or []]
    graves = {"brick": 30, "crash": 20, "security": 10}
    far = (app.get("touches") or {}).get("reach")
    return max((graves.get(kind, 0) for kind in kinds), default=0) + {"files": 0, "running": 1, "data": 3, "storage": 4}.get(far, 2)


def site_root(home: str, language: str) -> str:
    """The way to the site's root, from the way to the language's own pages."""
    return home.removesuffix(folder(language))


def tint(app: dict) -> str:
    """The class of a homebrew's colour: its icon's, or its category's."""
    icon = (app.get("pictures") or {}).get("icon")
    if not icon:
        return f"c-{app['category']}"
    return "h-grey" if icon["hue"] is None else f"h-{icon['hue']}"


def tile(app: dict, root: str, css: str = "") -> str:
    """A homebrew's icon, or its category's drawing when it has none to show."""
    icon = (app.get("pictures") or {}).get("icon")
    if not icon:
        return art.tile(app["category"], css)
    side, late = (128, "") if css else (56, ' loading="lazy"')
    return f'<img class="tile logo{" " + css if css else ""}" src="{root}{text(icon["file"])}" width="{side}" height="{side}" alt=""{late} decoding="async">'


def looked_for(app: dict, catalog: dict, known: dict) -> str:
    """The words a search finds it by: its name, its author, what it does and the need it answers, in English and in the page's language."""
    said_ = [app["summary"], *app.get("features", [])]
    return " ".join([app["name"], app["repository"]["name"], *said_, *(known.get(one, "") for one in said_), app["category"],
                     catalog.get(f"cat_{app['category']}", ""), catalog.get(f"need_{app['category']}", "")]).lower()


def rivals(app: dict, apps: list, console: str) -> list:
    """The homebrews of a console that cannot stay with this one: a background program of each has the same number."""
    numbers = lambda one: {module["id"] for file in one["files"] if file["console"] == console and file.get("inside") for module in file["inside"]["modules"]}   # noqa: E731
    mine = numbers(app)
    return [one for one in apps if one["id"] != app["id"] and mine & numbers(one)]


def row(app: dict, language: str, catalog: dict, known: dict, home: str, level: int = 3, console: str = "", more: str = "", data: dict = None) -> str:
    """A homebrew in a list: in a console's own, only what is said of its file for that console. `more` comes under it,
    `data` with its attributes; camp.js keeps it by its `key`."""
    file, extra = newest(app, console), data or {}
    under = limits(file, catalog) if console else "".join(f"<span>{CONSOLES[one['console']]}</span>" for one in app["files"])
    data = {"id": app["id"], "category": app["category"], "date": file["date"],
            "words": looked_for(app, catalog, known), "key": f'{app["id"]}@{file["console"]}', "version": file["version"],
            "downloads": (app.get("life") or {}).get("downloads", 0), "state": STATES.get(file["status"], ""), "level": rank(app) or 0, "risk": order(app),
            "reach": (app.get("touches") or {}).get("reach", ""), **extra}
    attributes = "".join(f' data-{key}="{text(value)}"' for key, value in data.items())
    return (f'<li class="app"{attributes}>{tile(app, site_root(home, language))}'
            f'<div class="app-what"><h{level}><a href="{home}app/{app["id"]}/">{text(app["name"])}</a></h{level}>'
            f'<p>{said(app, known, language)}</p></div>'
            f'<div class="app-state">{marks(app, catalog, without_read=True)}{states(app, catalog, console)}{level_mark(app, catalog)}{f'<small class="consoles">{under}</small>' if under else ""}</div>'
            f'<small class="app-version"><b>{text(file["version"])}</b> {when(file["date"], language)}</small>{f'<div class="app-more">{more}</div>' if more else ""}</li>')


def listing(apps: list, *arguments, css: str = "", level: int = 3, console: str = "") -> str:
    return f'<ul class="apps{css}">' + "\n".join(row(app, *arguments, level=level, console=console) for app in apps) + "</ul>"


def form(template: str, **fields) -> str:
    """One of the repository's issue forms, already told which homebrew."""
    return f"{GITHUB}/issues/new?template={template}.yml" + "".join(f"&amp;{key}={quote(value)}" for key, value in fields.items())
