"""The page of the news: the risks first, then day after day the homebrews that came in, those
whose project stopped or whose level moved (journal.py), and the releases, with their authors'
words. camp.js filters it by console and by the visitor's camp.
"""
from datetime import date, timedelta

import boreale_site as boreale
import journal
import quality
import quality_page
import relations_page
import site_art as art
from boreale_site import attribute
from releases import address, releases, turned
from sheet_page import written
from site_parts import CONSOLES, by_date, kept, link, marks, newest, on, row, said, site_root, text, tile, when
from site_parts import day as shown_day

DAYS = 60                   # how far back the page goes
SHOWN = 120                 # homebrews of the page at most: the feeds and the lists have the others
RISKS = 4                   # shown before the button that opens the others
ARRIVALS = 8
TURNS = 6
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
    """A list, its first items open and the others behind a button."""
    line = lambda those: f'<ul class="{css}">{"".join(those)}</ul>'   # noqa: E731
    if len(items) <= shown + 1:             # A button for one more would take its place.
        return line(items)
    return f'{line(items[:shown])}<details class="tucked"><summary>{catalog["s_more"].replace("{n}", str(len(items) - shown))}</summary>{line(items[shown:])}</details>'


# ---- The risks.

@kept
def dangers(index: dict) -> list:
    """[(day, homebrew, its risks of that day)]: the latest day first, then the gravest. A documented risk has its own day; the
    one read in a file, the day of the run that saw it."""
    found, first = {}, start(index)
    seen = {one["id"]: one["at"][:10] for one in reversed(index["journal"]["changes"]) if one["kind"] == journal.RISK and one.get("read")}
    for app in index["apps"]:
        for risk in app.get("risks") or []:
            day = seen.get(app["id"]) if risk.get("read") else risk["date"]
            if day and day >= first and risk["kind"] in quality.RISKS:
                found.setdefault((day, app["id"]), (day, app, []))[2].append(risk)
    grave = lambda one: min(quality.RISKS.index(risk["kind"]) for risk in one[2])   # noqa: E731
    return sorted(sorted(found.values(), key=lambda one: (grave(one), one[1]["name"].lower())), key=lambda one: one[0], reverse=True)


def danger(day: str, app: dict, risks: list, language: str, catalog: dict, known: dict, home: str) -> str:
    """One homebrew and what is said of it: what can happen, then how to be safe."""
    stop = quality_page.stop(language)
    what = "".join(f'<p>{said(risk, known, language, "what")}{stop}</p>' for risk in risks)
    safe = "".join(f'<p>{said(risk, known, language, "protect")}{stop}</p>' for risk in risks)
    consoles = "".join(f"<span>{CONSOLES[one['console']]}</span>" for one in app["files"])
    return (f'<li class="app" {data(app)}>{tile(app, site_root(home, language))}<div class="app-what"><h3><a href="{home}app/{app["id"]}/">{text(app["name"])}</a></h3>{what}</div>'
            f'<div class="app-state">{marks({"risks": risks}, catalog)}<small class="consoles">{consoles}</small></div><small class="app-version">{when(day, language)}</small>'
            f'<div class="app-more safe"><strong>{catalog["risk_protect"]}</strong>{safe}</div></li>')


# ---- A day.

def entry(app: dict, index: dict, language: str, catalog: dict, known: dict, home: str) -> str:
    """A homebrew's latest release, its author's words folded, and the ones just before it."""
    file, first = newest(app), since(index)
    before = [one for one in releases(app)[1:] if one["date"] >= first]
    others = ", ".join(f'<a href="{link(one["page"])}">{text(one["version"])}</a>' for one in before)
    more = f'<p class="news-before">{catalog["news_before"].replace("{versions}", others)}</p>' if before else ""
    if file.get("notes_blocks"):
        more = (f'<details class="news-notes"><summary>{catalog["notes_title"].replace("{version}", text(file["version"]))}</summary>'
                f'<blockquote class="notes" lang="und" translate="yes">{written(file["notes_blocks"])}</blockquote>{more}</details>')
    return row(app, language, catalog, known, home, level=4, more=more, data={"consoles": names(app)})


def arrivals(apps: list, catalog: dict, home: str, root: str) -> str:
    """Those that came in that day, by name; an icon each."""
    items = [f'<li {data(app)}><a href="{home}app/{app["id"]}/">{tile(app, root)}<span>{text(app["name"])}</span></a></li>' for app in apps]
    words = catalog["news_arrived"]
    return f'<div class="arrivals"><h4 data-words="{attribute(words)}">{words.replace("{n}", str(len(apps)))}</h4>{folded(items, ARRIVALS, "arrived", catalog)}</div>'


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
        new.sort(key=lambda app: app["name"].lower())
        turns.sort(key=lambda one: (FIRST.index(one[0]["kind"]), one[1]["name"].lower()))
    return [(day, *found[day]) for day in sorted(found, reverse=True)]


def one_day(day: str, new: list, turns: list, out: list, index: dict, language: str, catalog: dict, known: dict, home: str) -> str:
    root = site_root(home, language)
    parts = [arrivals(new, catalog, home, root)] if new else []
    parts += [f'<div class="turned">{folded([turn(one, app, index, catalog, home, root) for one, app in turns], TURNS, "turns", catalog)}</div>'] if turns else []
    parts += [f'<ul class="apps">{"".join(entry(app, index, language, catalog, known, home) for app in out)}</ul>'] if out else []
    return f'<li class="day"><h3><time datetime="{day}">{shown_day(day, language)}</time></h3><div class="day-what">{"".join(parts)}</div></li>'


def page(index: dict, language: str, catalog: dict, known: dict, home: str, site: boreale.Site) -> dict:
    there = [key for key in CONSOLES if on(index["apps"], key)]
    picks = "".join(f'<label><input type="radio" name="console" value="{key}"{"" if key else " checked"}><span>{name}</span></label>'
                    for key, name in [("", catalog["flt_all"]), *((key, CONSOLES[key]) for key in there)])
    feeds = "".join(f'<div><dt>{name}</dt><dd>{address(site.address(language, path), catalog)}</dd></div>'
                    for name, path in [(catalog["flt_all"], "feed.xml"), *((CONSOLES[key], f"apps/{key}/feed.xml") for key in there)])
    risks = folded([danger(*one, language, catalog, known, home) for one in dangers(index)], RISKS, "apps", catalog)
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["nav_new"]}</h1>\n    <p class="lede">{catalog["news_lede"].replace("{n}", str(days(index)))}</p>\n  </section>',
        "news_picks": f'<fieldset class="pick"><legend class="sr">{catalog["console_label"]}</legend>{picks}</fieldset>',
        "risks": f'<section class="section" id="risks">\n    <div class="section-head"><h2>{catalog["news_risks"]}</h2><p>{catalog["news_risks_text"]}</p></div>\n    {risks}\n  </section>' if dangers(index) else "",
        "days": f'<ol class="days">{"".join(one_day(*one, index, language, catalog, known, home) for one in by_day(index))}</ol>', "feeds": f'<dl class="rows feeds">{feeds}</dl>',
    }
