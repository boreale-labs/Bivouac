"""A sheet's « Works for me » part (tools/works.py reads the reports): for each console, what was answered about
the version the sheet shows today, and apart from it what was answered about others. It counts and never concludes:
no percentage, no mark, nothing that the quality grade reads."""
from urllib.parse import quote

import works
from site_parts import CONSOLES, GITHUB, fold, link, number, text, when

SHOWN = 6           # the latest answers listed; those before are on GitHub
OLDER = 8           # the latest other versions shown
# A console also runs what was made for the ones before it.
RUNS = {"switch2": ("switch",), "wiiu": ("wii",), "wii": ("gamecube",), "ps5": ("ps4",), "n3ds": ("nds",),
        "xbox360": ("xbox",), "xboxone": ("xbox360", "xbox")}
MARKS = {"works": '<path d="M3.5 8.5l3 3 6-7"/>', "partly": '<path d="M8 3.5v5.5M8 12.2v.3"/>', "fails": '<path d="M4 4l8 8M12 4l-8 8"/>'}
# A flag on a flat hill, the same drawing for every sheet nobody answered about.
EMPTY = ('<svg class="talk-art" viewBox="0 0 160 72" aria-hidden="true" focusable="false">'
         '<path class="ta-far" d="M0 72V50l30-20 28 18 32-32 34 30 16-10 20 14v22z"/><path class="ta-near" d="M0 72V64l46-16 40 14 38-12 36 13v9z"/>'
         '<path class="ta-pole" d="M45 14h3v36h-3z"/><path class="ta-bubble" d="M48 14h30l-8 9 8 9H48z"/></svg>')


def current(app: dict, console: str) -> list | None:
    """The versions the sheet shows today for a report from this console; None when its programs do not run there."""
    mine = [file for file in app["files"] if file["console"] == console]
    if not mine:
        mine = [file for file in app["files"] if file["console"] in RUNS.get(console, ())]
    return list(dict.fromkeys(file["version"] for file in mine)) or None


def new_report(app: dict) -> str:
    return f'{GITHUB}/discussions/new?category={works.CATEGORY}&title={quote("app/" + app["id"], safe="")}'


def split(app: dict, found: list) -> tuple[list, list]:
    """(the reports about today's version, those about another), of the consoles its programs run on."""
    now, before = [], []
    for one in found:
        if (versions := current(app, one["console"])) is None:
            continue
        same = works.version_of(one["version"]) in [works.version_of(version) for version in versions]
        (now if same else before).append(one)
    return now, before


def mark(result: str) -> str:
    return f'<svg class="wk-mark wk-{result}" viewBox="0 0 16 16" aria-hidden="true" focusable="false">{MARKS[result]}</svg>'


def tally(reports: list, language: str, catalog: dict) -> str:
    """How many gave each answer: its mark, its words, its number and a bar of its share of them."""
    rows = []
    for result in works.RESULTS.values():
        count = sum(one["result"] == result for one in reports)
        wide = round(100 * count / len(reports))
        rows.append(f'<li class="wk-row{"" if count else " wk-zero"}">{mark(result)}<span class="wk-said">{catalog[f"works_{result}"]}</span>'
                    f'<b>{number(count, language)}</b><svg class="wk-bar" viewBox="0 0 100 6" preserveAspectRatio="none" aria-hidden="true" focusable="false">'
                    f'<rect class="wk-track" width="100" height="6"/><rect class="wk-{result}" width="{wide}" height="6"/></svg></li>')
    return f'<ul class="wk-tally">{"".join(rows)}</ul>'


def card(console: str, versions: list, reports: list, language: str, catalog: dict) -> str:
    one = f'<p class="wk-one">{catalog["works_one"]}</p>' if len(reports) == 1 else ""
    return (f'<li class="wk-card"><p class="wk-console"><b>{CONSOLES[console]}</b> <span>{catalog["version"].replace("{version}", text(", ".join(versions)))}</span></p>'
            f'<p class="wk-count">{catalog["works_count"].replace("{n}", number(len(reports), language))}</p>{tally(reports, language, catalog)}{one}</li>')


def line(one: dict, app: dict, language: str, catalog: dict) -> str:
    """One answer: how it went, who says so, on what, and the way to it on GitHub."""
    author = f'<span class="talk-badge">{catalog["com_author"]}</span>' if one["author"].lower() == app["repository"]["name"].split("/")[0].lower() else ""
    system = f' · {catalog["works_system"].replace("{version}", text(one["firmware"]))}' if one["firmware"] else ""
    return (f'<li>{mark(one["result"])}<div><p><a class="talk-name" href="{link(one["url"])}">{text(one["author"])}</a>{author} '
            f'<span class="wk-said">{catalog[f"""works_{one["result"]}"""]}</span></p>'
            f'<p class="wk-what">{CONSOLES[one["console"]]} · {catalog["version"].replace("{version}", text(one["version"]))}{system} · {when(one["at"][:10], language)}</p></div></li>')


def others(before: list, language: str, catalog: dict) -> str:
    """The other versions, one line for each console and version: never added to today's."""
    if not before:
        return ""
    groups = {}
    for one in sorted(before, key=lambda one: one["at"], reverse=True):
        groups.setdefault((one["console"], works.version_of(one["version"])), []).append(one)
    rows = "".join(f'<li class="wk-card"><p class="wk-console"><b>{CONSOLES[console]}</b> <span>{catalog["version"].replace("{version}", text(reports[0]["version"]))}</span></p>'
                   f'{tally(reports, language, catalog)}</li>' for (console, _), reports in list(groups.items())[:OLDER])
    title = catalog["works_others"].replace("{n}", number(len(before), language))
    return f'<details class="talk-earlier"><summary>{title}</summary><ul class="wk-cards">{rows}</ul></details>'


def part(app: dict, found: dict | None, language: str, catalog: dict) -> str:
    """The sheet's part; nothing when the reports were not read."""
    if found is None:
        return ""
    now, before = split(app, found.get(app["id"]) or [])
    if now:
        consoles = [console for console in CONSOLES if any(one["console"] == console for one in now)]
        cards = "".join(card(console, current(app, console), [one for one in now if one["console"] == console], language, catalog) for console in consoles)
        latest = "".join(line(one, app, language, catalog) for one in now[::-1][:SHOWN])
        more = (f'<p class="talk-more"><a href="{link(GITHUB + "/discussions?discussions_q=" + quote(f"app/{app['id']} in:title", safe=""))}">'
                f'{catalog["com_more"].replace("{n}", number(len(now) - SHOWN, language))}</a></p>' if len(now) > SHOWN else "")
        body = f'<ul class="wk-cards">{cards}</ul><ul class="wk-lines">{latest}</ul>{more}'
        gist = catalog["works_count"].replace("{n}", number(len(now), language))
    else:
        body = f'<div class="talk-none">{EMPTY}<p>{catalog["works_empty"]}</p></div>'
        gist = catalog["works_none"]
    way = f'<div class="talk-write"><div class="actions"><a class="button primary" href="{link(new_report(app))}">{catalog["works_write"]}</a></div><p class="talk-how">{catalog["works_how"]}</p></div>'
    return fold("works", catalog["works_title"], f'{body}{others(before, language, catalog)}{way}', gist, f'<p>{catalog["works_text"]}</p>')
