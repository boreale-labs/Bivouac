"""What came out lately, told twice: the page of the news and the feeds (Atom,
RFC 4287) of the whole index, of each console and of each homebrew.

A release is dated by its author, a risk by its proof. An entry's id never
changes (a tag: address, RFC 4151), so that the site can move and a reader does
not show the same release again.
"""
from datetime import date, timedelta
from itertools import groupby
from urllib.parse import quote

import boreale_site as boreale
import quality
from boreale_site import attribute, folder, html_lang
from sheet_page import written
from site_parts import CONSOLES, by_date, day as shown_day, kept, link, newest, row, said, text

DAYS = 60                   # how far back the page goes
SHOWN = 120                 # homebrews of the page at most: the feeds and the lists have the others
KEPT = 60                   # entries of a feed
TAG = "tag:boreale.dev,2026:bivouac"


# ---- The facts.

def releases(app: dict, console: str = "") -> list:
    """A homebrew's releases, newest first, once each whatever the consoles."""
    found = {}
    for file in app["files"]:
        if console not in ("", file["console"]):
            continue
        for one in file.get("versions") or [file]:
            entry = found.setdefault(one["page"], {"version": one["version"], "date": one["date"], "prerelease": one["prerelease"], "page": one["page"],
                                                   "consoles": [], "updated": None, "blocks": []})
            entry["consoles"].append(file["console"])
            if one["page"] == file["page"]:
                entry["blocks"], entry["updated"] = file.get("notes_blocks") or [], file.get("updated")
    return sorted(found.values(), key=lambda one: one["date"], reverse=True)


def risks(app: dict) -> list:
    """The risks someone documented. The one read in the file is the file's own answer, on its sheet."""
    return [risk for risk in app.get("risks") or [] if risk["kind"] in quality.RISKS and not risk.get("read")]


# ---- The feeds.

def moment(day: str, updated: str = None) -> str:
    """A release's time where GitHub gave one of the same day, else that day at midnight: never a time made up."""
    return updated if updated and updated[:10] == day else f"{day}T00:00:00Z"


def release_entry(app: dict, one: dict, address: str, language: str, catalog: dict, known: dict) -> tuple:
    names = ", ".join(CONSOLES[key] for key in CONSOLES if key in one["consoles"])
    early = f' ({catalog["early"]})' if one["prerelease"] else ""
    content = (f'<p>{said(app, known, language)}</p>{written(one["blocks"])}'
               f'<p><a href="{address}">{catalog["own_see"]}</a> · <a href="{link(one["page"])}">{catalog["notes_link"]}</a></p>')
    return (moment(one["date"], one["updated"]), f'{TAG}/{app["id"]}/release/{quote(one["version"], safe="")}',
            f'{app["name"]} {one["version"]}{early} · {names}', address, one["page"], app["repository"]["name"].split("/")[0], content, app["category"])


def risk_entry(app: dict, risk: dict, address: str, language: str, catalog: dict, known: dict) -> tuple:
    tell = lambda field: said(risk, known, language, field)   # noqa: E731
    content = (f'<p><strong>{tell("what")}</strong></p><p>{catalog["risk_protect"]} {tell("protect")}</p>'
               f'<p><a href="{address}">{catalog["own_see"]}</a> · <a href="{link(risk["source"])}">{catalog["risk_source"]}</a></p>')
    return (moment(risk["date"]), f'{TAG}/{app["id"]}/risk/{risk["kind"]}/{risk["date"]}', f'{app["name"]} · {catalog[f"risk_{risk["kind"]}"]}',
            address, risk["source"], "Bivouac", content, app["category"])


def feed(site: boreale.Site, apps: list, language: str, catalog: dict, known: dict, path: str, page: str, title: str, console: str = "") -> str:
    """The feed of some homebrews, for the page `page` of the site; `path` is its own address."""
    entries = []
    for app in apps:
        address = site.address(language, f"app/{app['id']}/")
        entries += [release_entry(app, one, address, language, catalog, known) for one in releases(app, console)]
        entries += [risk_entry(app, risk, address, language, catalog, known) for risk in risks(app)]
    entries = sorted(sorted(entries, key=lambda one: one[2].lower()), key=lambda one: one[0], reverse=True)[:KEPT]
    lines = "".join(
        f'<entry><id>{text(key)}</id><title>{text(name)}</title><updated>{updated}</updated><author><name>{text(author)}</name></author>'
        f'<link rel="alternate" type="text/html" href="{text(address)}"/><link rel="related" href="{text(source)}"/><category term="{text(category)}"/>'
        f'<content type="html">{text(content)}</content></entry>\n'
        for updated, key, name, address, source, author, content, category in entries)
    return (f'<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="{html_lang(language)}">\n'
            f'<id>{TAG}/feed/{folder(language)}{path}</id><title>{text(title)}</title><updated>{entries[0][0] if entries else "2026-12-24T00:00:00Z"}</updated>\n'
            f'<link rel="self" type="application/atom+xml" href="{site.address(language, path)}"/><link rel="alternate" type="text/html" href="{site.address(language, page)}"/>\n'
            f'<icon>{site.url}assets/icon-192.png</icon>\n{lines}</feed>\n')


def discover(home: str, path: str, title: str) -> str:
    """How a reader finds a page's feed."""
    return f'<link rel="alternate" type="application/atom+xml" title="{attribute(text(title))}" href="{home}{path}">'


def address(where: str, catalog: dict) -> str:
    """A feed's address, to copy: a phone shows the file itself as code."""
    return (f'<div class="hash feed"><code>{text(where)}</code><button class="copy" type="button" data-copy="{text(where)}" '
            f'data-done="{attribute(catalog["copied"])}" hidden>{catalog["copy"]}</button></div>')


# ---- The page.

def entry(app: dict, index: dict, language: str, catalog: dict, known: dict, home: str) -> str:
    """A homebrew's latest release, its author's words folded, and the ones just before it."""
    file, since = newest(app), str(date.fromisoformat(index["date"]) - timedelta(days=DAYS))
    before = [one for one in releases(app)[1:] if one["date"] >= since]
    names = ", ".join(f'<a href="{link(one["page"])}">{text(one["version"])}</a>' for one in before)
    more = f'<p class="news-before">{catalog["news_before"].replace("{versions}", names)}</p>' if before else ""
    if file.get("notes_blocks"):
        more = (f'<details class="news-notes"><summary>{catalog["notes_title"].replace("{version}", text(file["version"]))}</summary>'
                f'<blockquote class="notes" lang="und" translate="yes">{written(file["notes_blocks"])}</blockquote>{more}</details>')
    consoles = " ".join(dict.fromkeys(one["console"] for one in app["files"]))
    return row(app, language, catalog, known, home, level=3, more=more, data={"consoles": consoles})


@kept
def latest(index: dict) -> list:
    """The homebrews of the page, the latest release first: whole days, no more than SHOWN homebrews."""
    since = str(date.fromisoformat(index["date"]) - timedelta(days=DAYS))
    recent = [app for app in by_date(index["apps"]) if newest(app)["date"] >= since]
    if len(recent) > SHOWN:
        cut = newest(recent[SHOWN])["date"]
        recent = [app for app in recent if newest(app)["date"] > cut] or recent[:SHOWN]
    return recent


def days(index: dict) -> int:
    """How far back the page goes, in days."""
    recent = latest(index)
    cut = len(recent) < sum(newest(app)["date"] >= str(date.fromisoformat(index["date"]) - timedelta(days=DAYS)) for app in index["apps"])
    return max(1, (date.fromisoformat(index["date"]) - date.fromisoformat(newest(recent[-1])["date"])).days) if cut else DAYS


def page(index: dict, language: str, catalog: dict, known: dict, home: str, site: boreale.Site) -> dict:
    recent = latest(index)
    told = "".join(f'<li class="day"><h2><time datetime="{day}">{shown_day(day, language)}</time></h2>'
                   f'<ul class="apps">{"".join(entry(app, index, language, catalog, known, home) for app in inside)}</ul></li>'
                   for day, inside in groupby(recent, key=lambda app: newest(app)["date"]))
    there = [key for key in CONSOLES if any(file["console"] == key for app in index["apps"] for file in app["files"])]
    picks = "".join(f'<label><input type="radio" name="console" value="{key}"{"" if key else " checked"}><span>{name}</span></label>'
                    for key, name in [("", catalog["flt_all"]), *((key, CONSOLES[key]) for key in there)])
    feeds = "".join(f'<div><dt>{name}</dt><dd>{address(site.address(language, path), catalog)}</dd></div>'
                    for name, path in [(catalog["flt_all"], "feed.xml"), *((CONSOLES[key], f"apps/{key}/feed.xml") for key in there)])
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["nav_new"]}</h1>\n    <p class="lede">{catalog["news_lede"].replace("{n}", str(days(index)))}</p>\n  </section>',
        "news_picks": f'<fieldset class="pick"><legend class="sr">{catalog["console_label"]}</legend>{picks}</fieldset>',
        "days": f'<ol class="days">{told}</ol>', "feeds": f'<dl class="rows feeds">{feeds}</dl>',
    }
