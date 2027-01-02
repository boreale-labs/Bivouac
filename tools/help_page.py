"""« Help the camp »: small missions read from what the catalogue lacks (site/README.md, "Help the camp").

Nobody writes them: at each build, from the index, the answers of "Works for me" (works.json of the branch
`works`) and the translations. Each leads to the one gesture that closes it, filled in. Nothing asks to try
what unlocks a device or touches its system.
"""
import random
from datetime import date
from urllib.parse import quote

import devices
import quality
import works
from site_parts import CONSOLES, GITHUB, by_popularity, day, left, link, lit, on, rank, said, text, tile

SCHEMA = 1                  # of works.json (tools/works.py)
EACH = 3                    # missions of a kind for a device
POOL = 40                   # the most followed homebrews the day's are drawn from
CLEAR = 1                   # the level it takes to send someone to try one, in quality.LEVELS
# Files that are a program opened by hand: no plugin, module, payload, flash or system file.
PROGRAMS = {"nro", "cia", "3dsx", "nds", "wuhb", "rpx", "hbl", "dol", "pbp", "vpk", "pkg", "app", "ipk", "wgt", "tpk", "xbe", "xex", "msix", "exe", "cube", "ee"}
NOT_TRIED = ("system", "launchers", "mods", "overlays")  # categories that run beside the system, or change it


def answers(found) -> dict | None:
    """works.json as read; None when it is absent, closed or of another schema: then nobody is said to have said nothing."""
    good = isinstance(found, dict) and found.get("schema") == SCHEMA and found.get("open") and isinstance(found.get("sheets"), dict)
    return found if good else None


def opened(file: dict) -> bool:
    """A program a person opens: never something that loads with the system."""
    if file["console"] in ("switch", "switch2") and not file.get("kind"):
        return {program.get("format") for program in file.get("programs") or []} == {"nro"}
    return file["console"] == "deck" or file.get("kind") in PROGRAMS


def safe(app: dict, console: str) -> bool:
    """Looked after, up to date, its code read, and nothing of it that unlocks, touches the system or carries a warning."""
    files = [file for file in app["files"] if file["console"] == console]
    return (not left(app) and lit(app, console) and (rank(app) or 0) >= CLEAR and app.get("touches") is not None and not quality.deep(app)
            and not any(app.get(key) for key in ("unlocks", "warns", "risks", "root")) and app["category"] not in NOT_TRIED
            and all(opened(file) for file in files))


def missing(app: dict, console: str, found: dict) -> tuple | None:
    """What nobody has said of it on this device, as (the words' key, what fills them); None when it was said."""
    reports = [one for one in found["sheets"].get(app["id"], []) if one.get("console") == console]
    if not reports:
        return "help_try_none", ""
    current = list(dict.fromkeys(file["version"] for file in app["files"] if file["console"] == console and file.get("version")))
    today = [one for one in reports if works.version_of(str(one.get("version", ""))) in {works.version_of(version) for version in current}]
    if current and not today:
        return "help_try_old", current[0]
    systems = (found.get("systems") or {}).get(console) or []
    if systems and not any(one.get("firmware") == systems[0] for one in today):
        return "help_try_system", systems[0]
    return None


def days(apps: list, console: str, today: int, first=lambda app: False) -> list:
    """EACH of the pool, others the next day; those `first` names come before."""
    pool = apps[:POOL]
    ahead = [app for app in pool if first(app)][:EACH]
    rest = sorted((app for app in pool if app not in ahead), key=lambda app: random.Random(f"help/{console}/{app['id']}").random())
    at = today * EACH % len(rest) if rest else 0
    return (ahead + rest[at:] + rest[:at])[:EACH]


def pictureless(app: dict) -> bool:
    """A project under a licence, whose sheet shows no capture and points to none."""
    pictures = app.get("pictures") or {}
    return (bool(app["repository"].get("license")) and not left(app) and not app.get("unlocks") and not app.get("warns")
            and not pictures.get("shots") and not pictures.get("elsewhere"))


def missions(index: dict, language: str, known: dict) -> dict:
    """{console: {"try": [(app, key, value)], "shot": [app], "translate": [app]}}, without what is empty."""
    today, found = date.fromisoformat(index["date"]).toordinal(), answers(index.get("works"))
    # A sheet has its « Works for me » part with its comments: without them there is nowhere to answer.
    found = found if index.get("comments") else None
    result = {}
    for console in CONSOLES:
        apps = by_popularity(on(index["apps"], console))
        kinds = {}
        if found:
            wanted = [app for app in apps if safe(app, console) and missing(app, console, found)]
            picked = days(wanted, console, today, first=lambda app: app["id"] in found["sheets"])
            kinds["try"] = [(app, *missing(app, console, found)) for app in picked]
        kinds["shot"] = days([app for app in apps if pictureless(app)], console, today)
        if language != "en-US":
            kinds["translate"] = days([app for app in apps if app["summary"] not in known and not left(app)], console, today)
        if kinds := {kind: held for kind, held in kinds.items() if held}:
            result[console] = kinds
    return result


def correction(app: dict, what: str) -> str:
    """GitHub's form of a correction (.github/ISSUE_TEMPLATE/correct.yml), filled in."""
    return f'{GITHUB}/issues/new?template=correct.yml&title={quote("Correct: " + app["name"])}&id={quote(app["id"])}&what={quote(what)}'


def item(app: dict, why: str, ways: str, root: str, home: str) -> str:
    return (f'<li class="mission">{tile(app, root)}<div><h4><a href="{home}app/{app["id"]}/">{text(app["name"])}</a></h4>'
            f'<p>{why}</p></div><div class="mission-to">{ways}</div></li>')


def button(address: str, said_: str, app: dict) -> str:
    """`address`: one of the site's own, or what link() accepted."""
    return f'<a class="button" href="{address}">{said_}<span class="sr">: {text(app["name"])}</span></a>'


def kind(name: str, catalog: dict, rows: list) -> str:
    return (f'<section class="missions"><h3>{catalog[f"help_{name}_title"]}</h3><p class="missions-how">{catalog[f"help_{name}_text"]}</p>'
            f'<ul>{"".join(rows)}</ul></section>')


def block(console: str, kinds: dict, language: str, catalog: dict, known: dict, home: str, root: str) -> str:
    inside = []
    if held := kinds.get("try"):
        inside.append(kind("try", catalog, [
            item(app, text(catalog[key].replace("{version}", value)),
                 button(f'{home}app/{app["id"]}/?tried={console}', catalog["help_try_button"], app), root, home)
            for app, key, value in held]))
    if held := kinds.get("shot"):
        inside.append(kind("shot", catalog, [
            item(app, said(app, known, language),
                 button(link(app["repository"]["url"]), catalog["help_shot_look"], app)
                 + button(link(correction(app, "A screenshot published by the project, without a commercial game or personal data, can be read here: ")), catalog["help_shot_button"], app), root, home)
            for app in held]))
    if held := kinds.get("translate"):
        inside.append(kind("translate", catalog, [
            item(app, f'<span lang="en">{text(app["summary"])}</span>',
                 button(link(correction(app, f'Translation into {language} of "{app["summary"]}": ')), catalog["help_translate_button"], app), root, home)
            for app in held]))
    return f'<div class="help-of" data-console="{console}"><h2>{CONSOLES[console]}</h2>{"".join(inside)}</div>'


def page(index: dict, language: str, catalog: dict, known: dict, home: str, root: str) -> dict:
    found = missions(index, language, known)
    # The devices that have a mission, and no other.
    choice = devices.choice([{"files": [{"console": console} for console in found]}], catalog) if found else ""
    lede = catalog["help_lede"].replace("{date}", day(index["date"], language))
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["help_title"]}</h1>\n    <p class="lede">{lede}</p>\n  </section>',
        "missions": (f'{devices.symbols()}<form class="help-devices" data-audience="filter">{choice}</form>' if found else "")
                    + "".join(block(console, kinds, language, catalog, known, home, root) for console, kinds in found.items()),
        "more": f'<div class="section-head"><h2>{catalog["help_more_title"]}</h2><p>{catalog["help_more_text"]}</p></div>'
                f'<div class="actions"><a class="button primary" href="{GITHUB}/issues/new?template=propose.yml">{catalog["help_more_propose"]}</a>'
                f'<a class="button" href="{home}collections/">{catalog["help_more_collection"]}</a></div>',
    }


def invite(catalog: dict, home: str) -> str:
    """The way to the page from the home page."""
    return f'<a class="read-card" href="{home}help/"><strong>{catalog["help_title"]}</strong><span>{catalog["help_invite"]}</span></a>'
