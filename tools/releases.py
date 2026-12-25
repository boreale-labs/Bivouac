"""The releases of a homebrew, and the feeds (Atom, RFC 4287) of the whole index, of each
console and of each homebrew. The page of the news is news_page.py's.

A release is dated by its author, a risk by the day we wrote it down, any other change
(journal.py) by the run that saw it. An entry's id never changes (a tag: address, RFC 4151), so that the site can move and a reader does
not show the same release again.
"""
from itertools import groupby
from urllib.parse import quote

import boreale_site as boreale
import journal
import quality
from boreale_site import attribute, folder, html_lang
from sheet_page import written
from site_parts import CONSOLES, link, on, said, text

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


def turned(one: dict, catalog: dict) -> str:
    """A change of the journal, in a few words."""
    if one["kind"] == journal.RISK:
        return catalog[f"risk_{one['risk']}"]
    if one["kind"] == journal.LEVEL:
        return catalog["news_level"].replace("{from}", catalog[f"qual_{one['from']}"]).replace("{to}", catalog[f"qual_{one['to']}"])
    if one["kind"] == journal.CLEARED:
        return catalog["news_cleared"].replace("{risk}", catalog[f"risk_{one['risk']}"])
    return catalog["rel_left" if one["kind"] == journal.LEFT else "news_back"]


def change_entries(changes: list, apps: dict, console: str, site: boreale.Site, language: str, catalog: dict, alone: bool) -> list:
    """The journal's, but the documented risks (risk_entry). What comes in numbers, the arrivals and the levels, is one entry a day:
    a feed keeps the last KEPT, and a day of them would push the releases out. A homebrew's own feed tells its levels one by one."""
    entries, many = [], (journal.ARRIVED, journal.LEVEL)
    sheet = lambda app: site.address(language, f"app/{app['id']}/")   # noqa: E731
    for one in changes:
        if one["kind"] in (journal.LEFT, journal.BACK, journal.CLEARED) or one["kind"] == journal.RISK and one.get("read") or alone and one["kind"] == journal.LEVEL:
            app = apps[one["id"]]
            entries.append((one["at"], f'{TAG}/{app["id"]}/{one["kind"]}/{one["at"][:10]}{f"/{one["risk"]}" if "risk" in one else ""}', f'{app["name"]} · {turned(one, catalog)}',
                            sheet(app), sheet(app), "Bivouac", f'<p>{turned(one, catalog)}</p><p><a href="{sheet(app)}">{catalog["own_see"]}</a></p>', app["category"]))
    where = f"apps/{console}/" if console else "news/"
    for (kind, day), those in groupby([] if alone else sorted((one for one in changes if one["kind"] in many), key=lambda one: (one["kind"], one["at"][:10])), key=lambda one: (one["kind"], one["at"][:10])):
        those = sorted(those, key=lambda one: apps[one["id"]]["name"].lower())
        lines = "".join(f'<li><a href="{sheet(apps[one["id"]])}">{text(apps[one["id"]]["name"])}</a>{f" · {turned(one, catalog)}" if kind == journal.LEVEL else ""}</li>' for one in those)
        entries.append((max(one["at"] for one in those), f"{TAG}/{kind}/{console or 'all'}/{day}", catalog["news_arrived" if kind == journal.ARRIVED else "news_levels"].replace("{n}", str(len(those))),
                        site.address(language, where), site.address(language, where), "Bivouac", f"<ul>{lines}</ul>", "index"))
    return entries


def feed(site: boreale.Site, apps: list, language: str, catalog: dict, known: dict, path: str, page: str, title: str, console: str = "", changes: list = ()) -> str:
    """The feed of some homebrews, for the page `page` of the site; `path` is its own address, `changes` the journal's."""
    names = {app["id"]: app for app in (on(apps, console) if console else apps)}
    entries = change_entries([one for one in changes if one["id"] in names], names, console, site, language, catalog, alone=page.startswith("app/"))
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
