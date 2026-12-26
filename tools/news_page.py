"""The page of the news: day after day the releases, each on two lines, then the homebrews whose project
stopped or whose level moved (journal.py), then those that came in. The
latest week is open, those before it wait behind a button each. The authors' words are the same in every
language: they are written once (notes()), and news.js asks for them when one is opened. It also filters
the page by console and by the visitor's camp.
"""
import json
from collections import Counter
from datetime import date, timedelta

import boreale_site as boreale
import devices
import journal
import quality
import quality_page
import relations_page
import site_art as art
from boreale_site import attribute
from releases import address, releases, turned
from sheet_page import written
from site_parts import CONSOLES, by_date, by_use, kept, link, marks, newest, on, said, site_root, state, text, tile, when
from site_parts import day as shown_day

DAYS = 60                   # how far back the page goes
SHOWN = 120                 # homebrews of the page at most: the feeds and the lists have the others
WEEK = 7                    # days open at first, then behind each button
RISKS = 3                   # shown before the button that opens the others
ARRIVALS = 6
BULK = 12                   # past that many in one day, those that came in are one line, which opens by device, then by need
ARRIVED = 6                 # named for each device then, the most downloaded: hundreds can come in, and its list has the others
DRAWN = 6                   # devices drawn on that line
TURNS = 3
OUT = 3                     # releases of a day
FIRST = (journal.LEFT, journal.CLEARED, journal.BACK, journal.LEVEL)       # in a day


def since(index: dict) -> str:
    return str(date.fromisoformat(index["date"]) - timedelta(days=DAYS))


@kept
def latest(index: dict) -> list:
    """The homebrews of the page, the latest release first: whole days, no more than SHOWN homebrews."""
    recent = [app for app in by_date(index["apps"]) if newest(app)["date"] >= since(index)]
    if len(recent) > SHOWN:
        cut = newest(recent[SHOWN])["date"]
        recent = [app for app in recent if newest(app)["date"] > cut] or recent[:SHOWN]
    return recent


def start(index: dict) -> str:
    """The first day of the page: DAYS ago, or that of its oldest release where there are too many for that."""
    recent = latest(index)
    cut = len(recent) < sum(newest(app)["date"] >= since(index) for app in index["apps"])
    return newest(recent[-1])["date"] if cut else since(index)


def days(index: dict) -> int:
    """How far back the page goes, in days."""
    return max(1, (date.fromisoformat(index["date"]) - date.fromisoformat(start(index))).days)


def names(app: dict) -> str:
    return " ".join(dict.fromkeys(one["console"] for one in app["files"]))


def data(app: dict) -> str:
    """What camp.js filters by."""
    return f'data-id="{app["id"]}" data-consoles="{names(app)}"'


def folded(items: list, shown: int, css: str, catalog: dict) -> str:
    """A list, its first items open and the others behind a button. Under a filter, news.js shares them out again."""
    line = lambda those: f'<ul class="{css}">{"".join(those)}</ul>'   # noqa: E731
    if len(items) <= shown + 1:             # A button for one more would take its place.
        return line(items)
    words = catalog["s_more"]
    return (f'<div class="first-ones" data-first="{shown}">{line(items[:shown])}<details class="tucked"><summary data-words="{attribute(words)}">{words.replace("{n}", str(len(items) - shown))}</summary>'
            f'{line(items[shown:])}</details></div>')


# ---- The risks.

@kept
def dangers(index: dict) -> list:
    """[(day, homebrew, its risks of that day)]: the latest day first. A documented risk has its own day; the
    one read in a file, the day of the run that saw it."""
    found, first = {}, start(index)
    seen = {one["id"]: one["at"][:10] for one in reversed(index["journal"]["changes"]) if one["kind"] == journal.RISK and one.get("read")}
    for app in index["apps"]:
        for risk in app.get("risks") or []:
            day = seen.get(app["id"]) if risk.get("read") else risk["date"]
            if day and day >= first and risk["kind"] in quality.RISKS:
                found.setdefault((day, app["id"]), (day, app, []))[2].append(risk)
    return sorted(sorted(found.values(), key=lambda one: one[1]["name"].lower()), key=lambda one: one[0], reverse=True)


def danger(day: str, app: dict, risks: list, language: str, catalog: dict, known: dict, home: str) -> str:
    """One homebrew and what is said of it: what can happen, then how to be safe. Its day is the one it was written down here,
    and says so: the risk itself is often older."""
    stop = quality_page.stop(language)
    what = "".join(f'<p>{said(risk, known, language, "what")}{stop}</p>' for risk in risks)
    safe = "".join(f'<p>{said(risk, known, language, "protect")}{stop}</p>' for risk in risks)
    consoles = "".join(f"<span>{CONSOLES[one['console']]}</span>" for one in app["files"])
    kinds = "".join(f'<span class="noted">{art.NOTE}{catalog[f"risk_{kind}"]}</span>' for kind in dict.fromkeys(risk["kind"] for risk in risks))
    return (f'<li class="app" {data(app)}>{tile(app, site_root(home, language))}<div class="app-what"><h3><a href="{home}app/{app["id"]}/">{text(app["name"])}</a></h3>{what}</div>'
            f'<div class="app-state">{kinds}<small class="consoles">{consoles}</small></div><small class="app-version"><span>{catalog["news_noted"].replace("{date}", when(day, language))}</span></small>'
            f'<div class="app-more safe"><strong>{catalog["risk_protect"]}</strong>{safe}</div></li>')


# ---- A day.

def notes(index: dict) -> dict:
    """{homebrew: its author's words on the latest release}, for news/notes.json."""
    return {app["id"]: written(newest(app)["notes_blocks"]) for app in latest(index) if newest(app).get("notes_blocks")}


def entry(app: dict, index: dict, language: str, catalog: dict, known: dict, home: str) -> str:
    """A homebrew's latest release: what it is, what there is to be careful of, and behind its version its author's words
    and the ones just before it. The rest (its level, its upkeep) is on its sheet."""
    file, first = newest(app), since(index)
    before = "".join(f'<a href="{link(one["page"])}">{text(one["version"])}</a>' for one in releases(app)[1:] if one["date"] >= first)
    before = f'<p class="news-before">{catalog["news_before"].replace("{versions}", before)}</p>' if before else ""
    own = f' data-notes="{app["id"]}"' if file.get("notes_blocks") else ""
    crash = [one["console"] for one in app["files"] if one["status"] == "may-crash"]
    where = "" if len(crash) == len(app["files"]) else ", ".join(CONSOLES[one] for one in crash) + ": "
    risky = marks(app, catalog) + (state("may-crash", catalog, where) if crash else "")
    consoles = "".join(f"<span>{CONSOLES[one['console']]}</span>" for one in app["files"])
    return (f'<li class="app brief" {data(app)} data-key="{app["id"]}@{file["console"]}" data-version="{text(file["version"])}">{tile(app, site_root(home, language))}'
            f'<div class="app-what"><h4><a href="{home}app/{app["id"]}/">{text(app["name"])}</a></h4><p>{said(app, known, language)}</p></div>'
            f'{f'<div class="app-state">{risky}</div>' if risky else ""}'
            f'<details class="news-notes"{own}><summary>{catalog["notes_title"].replace("{version}", f"<b>{text(file["version"])}</b>")} <small class="consoles">{consoles}</small></summary>'
            f'<div>{before}<p><a href="{link(file["page"])}">{catalog["notes_link"]}</a></p></div></details></li>')


def arrivals(apps: list, catalog: dict, home: str, root: str) -> str:
    """Those that came in that day, the most downloaded first; an icon each. Many of them are one line. The title counts
    them all, for each console too."""
    each = {key: those for key in CONSOLES if (those := on(apps, key))}
    words, counts = catalog["news_arrived"], {"": len(apps), **{key: len(those) for key, those in each.items()}}
    title = f'<h4 data-words="{attribute(words)}" data-counts="{attribute(json.dumps(counts))}">{words.replace("{n}", str(len(apps)))}</h4>'
    item = lambda app: f'<li {data(app)}><a href="{home}app/{app["id"]}/">{tile(app, root)}<span>{text(app["name"])}</span></a></li>'   # noqa: E731
    if len(apps) <= BULK:
        return f'<div class="arrivals">{title}{folded([item(app) for app in apps], ARRIVALS, "arrived", catalog)}</div>'
    most = sorted(each, key=lambda key: -len(each[key]))
    drawn = "".join(devices.drawn(key) for key in most[:DRAWN]) + (f"<small>+{len(most) - DRAWN}</small>" if len(most) > DRAWN else "")
    lines = []
    for key in most:
        needs = Counter(app["category"] for app in each[key]).most_common()
        ways = "".join(f'<li><a href="{home}apps/{key}/?category={need}">{catalog.get(f"cat_{need}", need)} <small>{many}</small></a></li>' for need, many in needs)
        lines.append(f'<li data-device="{key}"><details><summary>{devices.drawn(key)}<span>{CONSOLES[key]}</span> <small>{len(each[key])}</small></summary>'
                     f'<div class="wave-in"><ul class="arrived">{"".join(map(item, each[key][:ARRIVED]))}</ul><ul class="wave-needs">{ways}</ul>'
                     f'<p><a class="button" href="{home}apps/{key}/">{catalog["console_see"].replace("{console}", CONSOLES[key])}</a></p></div></details></li>')
    return f'<div class="arrivals"><details class="wave"><summary>{title}<span class="wave-on" aria-hidden="true">{drawn}</span></summary><ul class="wave-devices">{"".join(lines)}</ul></details></div>'


def turn(one: dict, app: dict, index: dict, catalog: dict, home: str, root: str) -> str:
    """A change that is not a release: what it is, and for a project that stopped, what to take in its place."""
    line = turned(one, catalog)
    if one["kind"] == journal.LEVEL:
        name = lambda level: f'<span class="level">{art.peak(quality.LEVELS.index(level))}{catalog[f"qual_{level}"]}</span>'   # noqa: E731
        line = catalog["news_level"].replace("{from}", name(one["from"])).replace("{to}", name(one["to"]))
    if one["kind"] == journal.LEFT:
        found = relations_page.after(app, relations_page.by_id(index))
        instead = catalog["camp_after"].replace("{name}", text(found["after"])) if found["after"] else catalog["rel_camp"].replace("{names}", text(found["instead"])) if found["instead"] else ""
        line = f'<span class="left"><i aria-hidden="true"></i>{line}</span> {instead}'
    return f'<li {data(app)}>{tile(app, root)}<p><a href="{home}app/{app["id"]}/">{text(app["name"])}</a> <span class="turn-what">{line}</span></p></li>'


@kept
def by_day(index: dict) -> list:
    """[(day, the homebrews that came in, the changes, the releases)], the latest day first."""
    found, first, apps = {}, start(index), relations_page.by_id(index)
    at = lambda day: found.setdefault(day, ([], [], []))   # noqa: E731
    for one in index["journal"]["changes"]:
        if one["at"][:10] >= first and one["kind"] != journal.RISK:         # The risks have their own place.
            if one["kind"] == journal.ARRIVED:
                at(one["at"][:10])[0].append(apps[one["id"]])
            else:
                at(one["at"][:10])[1].append((one, apps[one["id"]]))
    for app in latest(index):
        at(newest(app)["date"])[2].append(app)
    for new, turns, _ in found.values():
        new[:] = by_use(new)
        turns.sort(key=lambda one: (FIRST.index(one[0]["kind"]), one[1]["name"].lower()))
    return [(day, new, turns, by_use(out)) for day, (new, turns, out) in sorted(found.items(), reverse=True)]


def one_day(day: str, new: list, turns: list, out: list, index: dict, language: str, catalog: dict, known: dict, home: str) -> str:
    root = site_root(home, language)
    parts = [folded([entry(app, index, language, catalog, known, home) for app in out], OUT, "apps", catalog)] if out else []
    parts += [f'<div class="turned">{folded([turn(one, app, index, catalog, home, root) for one, app in turns], TURNS, "turns", catalog)}</div>'] if turns else []
    parts += [arrivals(new, catalog, home, root)] if new else []
    return f'<li class="day"><h3><time datetime="{day}">{shown_day(day, language)}</time></h3><div class="day-what">{"".join(parts)}</div></li>'


def weeks(index: dict) -> list:
    """The days by seven, counted back from the index's: [[a day of by_day(), …]], without the weeks nothing happened in."""
    found, today = {}, date.fromisoformat(index["date"])
    for one in by_day(index):
        found.setdefault(max(0, (today - date.fromisoformat(one[0])).days) // WEEK, []).append(one)
    return [found[at] for at in sorted(found)]


def one_week(those: list, index: dict, language: str, catalog: dict, known: dict, home: str, opened: bool) -> str:
    """A week's days; but for the latest, behind its dates and the number of its releases."""
    inside = f'<ol class="days">{"".join(one_day(*one, index, language, catalog, known, home) for one in those)}</ol>'
    if opened:
        return f'<div class="week">{inside}</div>'
    first, last = shown_day(those[-1][0], language), shown_day(those[0][0], language)
    out = sum(len(one[3]) for one in those)
    count = f' <small>{catalog["news_out"].replace("{n}", str(out))}</small>' if out else ""
    return f'<details class="week"><summary><span>{first if first == last else f"{first} – {last}"}</span>{count}</summary>{inside}</details>'


def page(index: dict, language: str, catalog: dict, known: dict, home: str, site: boreale.Site) -> dict:
    there = [key for key in CONSOLES if on(index["apps"], key)]
    picks = "".join(f'<label><input type="radio" name="console" value="{key}"{"" if key else " checked"}><span>{devices.drawn(key or "all")}{name}</span></label>'
                    for key, name in [("", catalog["console_all"]), *((key, CONSOLES[key]) for key in there)])
    feed = lambda name, path: f'<div><dt>{name}</dt><dd>{address(site.address(language, path), catalog)}</dd></div>'   # noqa: E731
    each = "".join(feed(CONSOLES[key], f"apps/{key}/feed.xml") for key in there)
    feeds = (f'<div><dl class="rows feeds">{feed(catalog["flt_all"], "feed.xml")}</dl>'
             f'<details class="tucked"><summary>{catalog["s_more"].replace("{n}", str(len(there)))}</summary><dl class="rows feeds">{each}</dl></details></div>')
    risks = folded([danger(*one, language, catalog, known, home) for one in dangers(index)], RISKS, "apps", catalog)
    days_told = "".join(one_week(those, index, language, catalog, known, home, not at) for at, those in enumerate(weeks(index)))
    drawings, risks, days_told = art.shared(risks, days_told)   # A tile weighs 380 bytes, hundreds of times over.
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["nav_new"]}</h1>\n    <p class="lede">{catalog["news_lede"]}</p>\n  </section>',
        "news_picks": f'<fieldset class="devices"><legend class="sr">{catalog["console_label"]}</legend><div class="devices-row">{picks}</div></fieldset>',
        "risks": f'<section class="section" id="risks">\n    <div class="section-head"><h2>{catalog["news_risks"]}</h2><p>{catalog["news_risks_text"]}</p></div>\n    {risks}\n  </section>' if dangers(index) else "",
        "days": days_told, "feeds": feeds, "drawings": devices.symbols("all") + drawings,
    }
