"""The month's meet-up: a few homebrews of each device to try together (site/README.md, "The month's meet-up").

Nobody writes it: at each build, from the index and the answers of "Works for me" (works.json of the branch
`works`). A month's homebrews hang on the month and their own id, so they hold from its first day to its last,
and none comes back the month after. What was tried is said only when someone did: no count is ever shown empty.
Only those the campers list names (tools/campers.py) are named.
"""
import zlib
from datetime import date

import devices
import help_page
from site_parts import CONSOLES, by_popularity, day, link, on, said, text

EACH = 3                    # homebrews of a device in a month
POOL = 60                   # the most followed it is drawn from
TURNS = 6                   # a homebrew has its turn one month in TURNS
PAST = 6                    # homebrews of last month said again, for a device


def months(today: date) -> tuple[str, str, date]:
    """(this month, the one before, the first day of the next), from a day of it."""
    at = today.year * 12 + today.month - 1
    written = lambda one: f"{one // 12}-{one % 12 + 1:02d}"      # noqa: E731
    return written(at), written(at - 1), date((at + 1) // 12, (at + 1) % 12 + 1, 1)


def mixed(*words: str) -> int:
    return zlib.crc32("/".join(words).encode())


def picks(apps: list, console: str, month: str) -> list:
    """EACH of the month: those whose turn it is, then others when a device has too few."""
    pool = [app for app in by_popularity(on(apps, console)) if help_page.safe(app, console)][:POOL]
    turn = (int(month[:4]) * 12 + int(month[5:])) % TURNS
    order = sorted(pool, key=lambda app: (mixed(console, app["id"]) % TURNS != turn, mixed(month, console, app["id"])))
    return order[:EACH]


def tried(found: dict | None, app: dict, console: str, month: str) -> list:
    """The answers given on this device in this month."""
    reports = (found or {}).get("sheets", {}).get(app["id"], [])
    return [one for one in reports if one.get("console") == console and str(one.get("at", "")).startswith(month)]


def named(found: dict, app: dict, answers: list) -> list:
    """Who of them asked to be named: the campers list says it, which also knows who took their name off."""
    may = {one["login"].lower() for one in found.get("campers") or [] if app["id"] in one.get("tested", [])}
    return sorted({one["author"] for one in answers if str(one.get("author", "")).lower() in may}, key=str.lower)


def open_to_all(index: dict) -> dict | None:
    """The answers, when there is somewhere to give one: a sheet has its « Works for me » part with its comments."""
    return help_page.answers(index.get("works")) if index.get("comments") else None


def heard(found: dict, app: dict, answers: list, catalog: dict) -> str:
    if not answers:
        return ""
    names = ", ".join(f'<a href="{link("https://github.com/" + login)}" rel="noreferrer">{text(login)}</a>' for login in named(found, app, answers))
    by = f' · {catalog["mo_by"]} {names}' if names else ""
    return f' <span class="month-heard">{catalog["mo_heard"].replace("{n}", str(len(answers)))}{by}</span>'


def month_name(month: str, catalog: dict) -> str:
    return catalog["mo_months"].split("|")[int(month[5:]) - 1]


def titled(key: str, month: str, catalog: dict) -> str:
    return catalog[key].replace("{month}", month_name(month, catalog)).replace("{year}", month[:4])


def now(index: dict, console: str, month: str, language: str, catalog: dict, known: dict, home: str, root: str) -> str:
    found = open_to_all(index)
    rows = []
    for app in picks(index["apps"], console, month) if found else []:
        rows.append(help_page.item(app, said(app, known, language) + heard(found, app, tried(found, app, console, month), catalog),
                                   help_page.button(f'{home}app/{app["id"]}/?tried={console}', catalog["help_try_button"], app), root, home))
    return help_page.kind("try", catalog, rows) if rows else ""


def before(index: dict, console: str, month: str, language: str, catalog: dict, known: dict, home: str, root: str) -> str:
    """What was tried last month; nothing when nobody did."""
    found = open_to_all(index)
    if not found:
        return ""
    held = [(app, tried(found, app, console, month)) for app in by_popularity(on(index["apps"], console)) if not any(app.get(key) for key in ("unlocks", "warns", "risks"))]
    held = sorted(((app, answers) for app, answers in held if answers), key=lambda one: -len(one[1]))[:PAST]
    if not held:
        return ""
    rows = [help_page.item(app, said(app, known, language) + heard(found, app, answers, catalog), "", root, home) for app, answers in held]
    return f'<section class="missions"><h3>{titled("mo_past", month, catalog)}</h3><ul>{"".join(rows)}</ul></section>'


def page(index: dict, language: str, catalog: dict, known: dict, home: str, root: str) -> dict:
    month, last, following = months(date.fromisoformat(index["date"]))
    blocks = {}
    for console in CONSOLES:
        inside = now(index, console, month, language, catalog, known, home, root).replace(catalog["help_try_title"], catalog["mo_try_title"], 1)
        inside += before(index, console, last, language, catalog, known, home, root)
        if inside:
            blocks[console] = f'<div class="help-of" data-console="{console}"><h2>{CONSOLES[console]}</h2>{inside}</div>'
    choice = devices.choice([{"files": [{"console": console} for console in blocks]}], catalog) if blocks else ""
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["mo_title"]}</h1>\n    <p class="lede">{titled("mo_lede", month, catalog)}</p>\n  </section>',
        "missions": (f'{devices.symbols()}<form class="help-devices" data-audience="filter">{choice}</form>' if blocks else "") + "".join(blocks.values()),
        "more": f'<div class="section-head"><h2>{catalog["mo_next"].replace("{date}", day(following.isoformat(), language))}</h2><p>{catalog["mo_how"]}</p></div>'
                f'<div class="actions"><a class="button" href="{home}help/">{catalog["help_title"]}</a><a class="button" href="{home}campers/">{catalog["cp_title"]}</a></div>',
    }


def chosen(index: dict) -> set:
    """The ids of this month's homebrews: their sheets lead to the page."""
    if not open_to_all(index):
        return set()
    month = months(date.fromisoformat(index["date"]))[0]
    return {app["id"] for console in CONSOLES for app in picks(index["apps"], console, month)}


def invite(catalog: dict, home: str) -> str:
    """The way to the page from the home page."""
    return f'<a class="read-card" href="{home}month/"><strong>{catalog["mo_title"]}</strong><span>{catalog["mo_invite"]}</span></a>'
