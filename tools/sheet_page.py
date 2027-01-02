"""A homebrew's sheet (site/sheet.html): its camp and what it does, then what it
touches on the console, its life, and what its file says. Everything comes from
the index (docs/format.md), and a block with nothing to say is not there.

The page's policy allows no style of its own (style-src 'self'): what depends on
the data is drawn in SVG, and a colour is one of sheet.css's classes.
"""
import json
import re
import zlib
from datetime import date
from itertools import groupby
from urllib.parse import quote

import comments_page
import compare_page
import works_page
import formats_page
import quality
import sheets
import quality_page
import month_page
import picks_page
import relations_page
import site_art as art
import threads
from boreale_site import attribute, html_lang, landscape
from site_parts import (CONSOLES, GITHUB, MARKED, STATES, author, by_date, by_popularity, day, fold, for_one, form, kept, left, level_mark, link, marked, model, newest, number, on, percent, pictured, said, said_of, site_root, size,
                        state, text, tile, tint, when)

GAME_CARDS = 3              # games shown with their cover; the others are named
ALSO = 4                    # other homebrews of its category, named for who has no script
NEAR = 3                    # its neighbours in the sky, on each side
NOTES = 8                   # blocks of an author's notes shown at once
PEAKS = 80                  # versions drawn, the most downloaded ones
HIGH, BASE = 150, 196       # the tallest peak and the ground, in pixels of a drawing 232 high
SYSTEM = 0x0100000000002000
TIGHT = 30                  # days: a life shorter than that is not drawn
# An archive with none of these folders does not say where on the card its files go.
ROOTS = ("atmosphere/", "switch/", "config/", "bootloader/", "saltysd/")
# What it can reach, the most telling first (tools/content.py, ACCESS).
REACH = ("network", "nearby", "titles", "programs", "accounts", "activity", "capture", "controllers", "usb", "nfc", "clocks", "brightness", "power")
OWN = {"ar": "العربية", "bg": "Български", "ca": "Català", "cs": "Čeština", "da": "Dansk", "de": "Deutsch", "el": "Ελληνικά", "en": "English", "es": "Español",
       "et": "Eesti", "eu": "Euskara", "fa": "فارسی", "fi": "Suomi", "fr": "Français", "gl": "Galego", "he": "עברית", "hi": "हिन्दी", "hr": "Hrvatski",
       "hu": "Magyar", "id": "Bahasa Indonesia", "it": "Italiano", "ja": "日本語", "ko": "한국어", "lt": "Lietuvių", "lv": "Latviešu", "ms": "Bahasa Melayu",
       "nb": "Norsk", "nl": "Nederlands", "no": "Norsk", "pl": "Polski", "pt": "Português", "pt-BR": "Português (Brasil)", "ro": "Română", "ru": "Русский",
       "sk": "Slovenčina", "sl": "Slovenščina", "sr": "Српски", "sv": "Svenska", "th": "ไทย", "tr": "Türkçe", "uk": "Українська", "vi": "Tiếng Việt",
       "zh-Hans": "简体中文", "zh-Hant": "繁體中文"}


def breakable(name: str) -> str:
    """A name a narrow screen can cut between its words: ShadowMountPlus gives ShadowMount and Plus, not a lone "s"."""
    return re.sub(r"(?<=[a-z])(?=[A-Z])", "<wbr>", text(name))


def section(name: str, title: str, body: str, lede: str = "", split: bool = True) -> str:
    return (f'<section class="section{" split" if split else ""}" id="{name}">\n    <div class="section-head"><h2>{title}</h2>{lede}</div>\n    '
            f'{body}\n  </section>')


# ---- The top: who it is, its answer, its file, three numbers.

def sky(app: dict) -> str:
    """The opening of the page's sky; sheet.js puts this homebrew's own land in it."""
    return f'<div class="sky sky-own {tint(app)}">'


def many(app: dict) -> bool:
    return len({file.get("url") for file in app["files"]}) > 2


def downloads(app: dict, catalog: dict) -> str:
    """The way to each file, at its author's: one button when both consoles have the same; from three files up, their
    consoles' names alone (hero() says once what they do)."""
    if not any(file.get("url") for file in app["files"]):    # Decky's store builds it: there is no file to take.
        return ""
    if many(app):
        return "".join(f'<a class="button primary" href="{link(file["url"])}" aria-label="{attribute(catalog["download_for"].replace("{console}", CONSOLES[file["console"]]))}">{CONSOLES[file["console"]]}</a>'
                       for file in app["files"])
    if len({file.get("url") for file in app["files"]}) == 1:
        return f'<a class="button primary" href="{link(app["files"][0]["url"])}">{catalog["download"]}</a>'
    return "".join(f'<a class="button primary" href="{link(file["url"])}">{catalog["download_for"].replace("{console}", CONSOLES[file["console"]])}</a>'
                   for file in app["files"])


def keep(app: dict, catalog: dict) -> str:
    """The way into the visitor's own camp (camp.js); for each console, the version shown today."""
    keys = " ".join(f'{app["id"]}@{file["console"]}' for file in app["files"])
    return (f'<button class="button keep" type="button" data-keys="{keys}" data-versions="{text(json.dumps([file["version"] for file in app["files"]]))}" data-in="{attribute(catalog["camp_in"])}" hidden>{art.alone()}'
            f'<span>{catalog["camp_add"]}</span></button>')


def alike(stations: list, catalog: dict) -> bool:
    """The same is said of each file: once is enough."""
    return len(stations) > 1 and len({(file["kind"], firmware_line(file, catalog), model_line(file, catalog)) for file in stations}) == 1


def answer(app: dict, language: str, catalog: dict, grade: str) -> str:
    """The one answer, or each console's, with `grade` beside the first; what it means when it is not good news. On a PlayStation, what the
    file is and the system versions its author gives: there is no other answer there."""
    files, stations = marked(app), [file for file in app["files"] if file["console"] not in MARKED]
    kinds = {file["status"] for file in files}
    lines = [(state(files[0]["status"], catalog, for_one(files[0]["console"], catalog) if stations else ""), files[0]["status"])] if len(kinds) == 1 else [
        (state(file["status"], catalog, for_one(file["console"], catalog)), file["status"]) for file in files]
    words = "".join(f'<p class="answer-state">{line}</p>' + (f'<p>{catalog[f"state_{STATES[status]}_text"]}</p>' if status != "up-to-date" else "")
                    for line, status in lines)
    # The same words once, when both consoles have them.
    same = alike(stations, catalog)
    for file in stations[:1] if same else () if many(app) else stations:       # Many: each is said beside its name (file_names).
        name = for_one(file["console"], catalog) if len(app["files"]) > 1 and not same else ""
        words += f'<p class="answer-state">{said_of(file, catalog, name)}</p>{model_line(file, catalog)}{firmware_line(file, catalog)}'
    if not words:
        return f'<div class="answer">{grade}</div>'
    first, end, others = words.partition("</p>")
    return f'<div class="answer">{first}{end}{grade}{others}</div>'


def read_on(app: dict, index: dict, language: str, catalog: dict) -> str:
    """Under the buttons: where the answer comes from, the day it was last read in full, and that nobody tried it."""
    read = any(file.get("opened", True) for file in app["files"])
    return f'<p class="read">{catalog["answer_read"].replace("{date}", day(app.get("read") or index["date"], language))}</p>' if read else ""


def opens(app: dict, catalog: dict) -> str:
    """How its file is put on the device and opened, from what the file is. Nothing is said of an archive whose folders
    do not say where they go, nor of so many files that nobody would read it."""
    found = {}
    for file in app["files"]:
        kind = file.get("kind")
        if file["console"] == sheets.DECK:      # What loads them is said at the top of the sheet.
            continue
        if file["console"] not in MARKED:
            key = "kind_elf_text" if kind == "bin" else f"kind_{kind}_text"
        else:
            name, places = file["name"].lower(), [place["path"].lower() for place in (file.get("inside") or {}).get("places", [])]
            folders = [path for path in places if not re.fullmatch(r"[^/]+\.(md|txt)", path)]
            key = "open_nro" if name.endswith(".nro") else "open_ovl" if name.endswith(".ovl") else "open_root" if folders and all(path.startswith(ROOTS) for path in folders) else ""
        if key:
            found.setdefault(key, []).append(CONSOLES[file["console"]])
    if len(found) > 2:
        return ""
    return "".join(f'<p class="opens">{f"<b>{', '.join(names)}</b> " if len(found) > 1 else ""}{catalog[key]}</p>' for key, names in found.items())


@kept
def places(index: dict) -> dict:
    """{console: {id: its place by popularity}}, for the first quarter of each: further down, a place says little and helps nobody."""
    return {console: {app["id"]: at for at, app in enumerate(by_popularity(inside)[:len(inside) // 4], 1) if (app.get("popularity") or {}).get("points")}
            for console in CONSOLES if (inside := on(index["apps"], console))}


def place(app: dict, console: str, index: dict, language: str) -> str:
    at = places(index).get(console, {}).get(app["id"])
    return f'{number(at, language)}\u00a0/\u00a0{number(len(on(index["apps"], console)), language)}' if at else ""


def figures(app: dict, index: dict, language: str, catalog: dict) -> str:
    """Its numbers, under the buttons."""
    file, life = newest(app), app.get("life") or {}
    found = [(catalog["s_downloads"], number(life["downloads"], language))] if life.get("downloads") else []
    if app["repository"].get("stars") is not None:
        found.append((catalog["s_stars"], number(app["repository"]["stars"], language)))
    if at := place(app, app["files"][0]["console"], index, language):
        found.append((catalog["pop_title"], at))
    found += [(catalog["version"].replace("{version}", text(file["version"])), when(file["date"], language))]
    return '<dl class="figures">' + "".join(f"<div><dt>{name}</dt><dd>{value}</dd></div>" for name, value in found) + "</dl>"


def caption(shot: dict, language: str, catalog: dict) -> str:
    """Who made a capture, when, and of which version; and that a newer one is out, when it is known. An index of
    before these facts gives none; one with a maker this page does not know is not captioned."""
    who = {"author": "s_by_author", "bivouac": "s_by_us"}.get(shot.get("by"))
    if not who:
        return ""
    facts = [f'<a href="{link(shot["page"])}">{catalog[who]}</a>']
    facts += [catalog["version"].replace("{version}", text(shot["version"]))] if shot.get("version") else []
    facts += [when(shot["taken"], language)] if shot.get("taken") else []
    late = f'<span class="late">{catalog["s_behind"]}</span>' if shot.get("behind") else ""
    return f'<p>{" · ".join(facts)}{late}</p>'


def shots(app: dict, root: str, language: str, catalog: dict) -> str:
    """Its captures: a row, each opening whole (site.js), or its file without script; and where its author shows others."""
    pictures = app.get("pictures") or {}
    found, elsewhere = pictures.get("shots") or [], pictures.get("elsewhere")
    if not found and not elsewhere:
        return ""
    lines = []
    for at, shot in enumerate(found, 1):
        label = catalog["s_shot"].replace("{name}", text(app["name"])).replace("{n}", str(at))
        file, small = pictured(shot["file"]), pictured(shot["small"])
        sizes = f'srcset="{small} 640w, {file} {shot["width"]}w" sizes="(max-width: 900px) 92vw, 720px" ' if small != file else ""
        # The first is on the phone's first screen; the others come as one swipes.
        late = "" if at == 1 else ' loading="lazy"'
        lines.append(f'<li><a class="shot" href="{file}"><img src="{small}" {sizes}'
                     f'width="{shot["width"]}" height="{shot["height"]}" alt="{attribute(label)}"{late} decoding="async"></a>{caption(shot, language, catalog)}</li>')
    row = f'    <ul class="shots-{len(found)}">{"".join(lines)}</ul>\n' if found else ""
    more = f'    <p class="elsewhere"><a class="textlink" href="{link(elsewhere)}">{catalog["s_elsewhere"]}</a></p>\n' if elsewhere else ""
    said = " ".join(f'data-{name}="{attribute(catalog[key])}"' for name, key in (("close", "s_close"), ("before", "s_before"), ("next", "s_next"), ("pause", "s_pause"), ("play", "s_play")))
    return f'<section class="section shots" id="shots" {said}>\n    <h2 class="sr">{catalog["s_shots"]}</h2>\n{row}{more}  </section>'


def no_shot(app: dict, catalog: dict) -> str:
    """In the captures' place on a sheet with none; nothing for one nobody looks after: none will come."""
    return "" if left(app) else f'<p class="no-shot">{catalog["s_no_shot"]}</p>'


def own_level(app: dict, catalog: dict, home: str) -> str:
    """Its grade, to what the grades mean; once the rest of the sheet is there, to its rules (sheet.js).
    Its crests are frame.js's to draw: the same few on every sheet."""
    found = level_mark(app, catalog, drawn=False)
    return f'<p class="own-level"><a href="{home}quality/">{found}</a></p>' if found else ""


LOADER = "decky-loader"     # the sheet of what loads the Steam Deck's plugins
STAR = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 1.500Q13 11 22.500 12 13 13 12 22.500 11 13 1.500 12 11 11 12 1.500Z"/></svg>'


def star(app: dict, home: str) -> str:
    """Its star, in the sky of its first console; sheet.js names the one the visitor comes from."""
    return f'{home}sky/?console={app["files"][0]["console"]}&amp;category={app["category"]}#{app["id"]}'


def hand(app: dict, catalog: dict) -> str:
    """The download, at hand once its own button is out of sight: straight to the file when there is one, and nothing to know before it."""
    alone = len({file.get("url") for file in app["files"]}) == 1 and app["files"][0].get("url") and not quality_page.before(app, "en-US", dict(catalog), {})
    return f'<a class="button primary" href="{link(app["files"][0]["url"]) if alone else "#opening"}">{catalog["get_short"]}</a>'


def trail(app: dict, catalog: dict, home: str) -> str:
    """The way back to its list."""
    console, category = app["files"][0]["console"], catalog.get(f'cat_{app["category"]}', app["category"])
    return (f'<a href="{home}apps/">{catalog["nav_apps"]}</a> <span aria-hidden="true">/</span> <a href="{home}apps/{console}/">{CONSOLES[console]}</a> '
            f'<span aria-hidden="true">/</span> <a href="{home}apps/{console}/?category={app["category"]}">{category}</a>'
            f'<a class="to-star" href="{star(app, home)}">{STAR}<span>{catalog["near_sky"]}</span></a>')


def file_names(app: dict, language: str, catalog: dict) -> str:
    """Each file, by its name; from three up, with its console and what it is, which the answer leaves to it."""
    if many(app):
        told = not alike([one for one in app["files"] if one["console"] not in MARKED], catalog)
        kind = lambda one: f' · {catalog[f"kind_{one["kind"]}"]}{model_line(one, catalog)}{firmware_line(one, catalog)}' if told and one["console"] not in MARKED else ""   # noqa: E731
        return f'<ul class="files each">{"".join(f"<li><b>{CONSOLES[one["console"]]}</b><div><code>{text(one["name"])}</code> {size(one["size"], language)}{kind(one)}</div></li>" for one in app["files"])}</ul>'
    different = {one["url"]: one for one in app["files"] if one.get("url")}
    return "" if not different else f'<ul class="files">{"".join(f"<li><code>{text(one["name"])}</code> {size(one["size"], language)}</li>" for one in different.values())}</ul>'


def provenance(app: dict) -> list:
    """The files whose build GitHub signed, the signature checked when they were read (collect.py)."""
    return [file for file in app["files"] if file.get("url") and file.get("provenance")]


def built_mark(app: dict, catalog: dict) -> str:
    """Beside the download, only when it holds for every file offered: where it comes from, and that it says no more."""
    offered = [file for file in app["files"] if file.get("url")]
    if not offered or len(provenance(app)) < len(offered):
        return ""
    code = f'{app["repository"]["url"]}/tree/{offered[0]["provenance"]["commit"]}'
    return (f'<p class="built"><a href="{link(code)}">{catalog["built_mark"]}</a> <span>{catalog["built_mark_text"]}</span></p>')


def origin(app: dict, catalog: dict) -> str:
    """What the signature says, then for each file the code it was built from and the run that built it."""
    signed = provenance(app)
    different = {file["url"]: file for file in signed}
    named = len({file["url"] for file in app["files"]}) > 1
    rows = "".join(
        f'<p>{f"<strong>{CONSOLES[file['console']]}</strong> " if named else ""}'
        f'<a href="{link(app["repository"]["url"] + "/tree/" + file["provenance"]["commit"])}">{catalog["built_code"]}</a> · '
        f'<a href="{link(file["provenance"]["run"])}">{catalog["built_run"]}</a></p>' for file in different.values())
    return f'<p>{catalog["attested_text"]}</p>{rows}'


def hero(app: dict, index: dict, language: str, catalog: dict, known: dict, home: str) -> str:
    """The top, less what sheet.js puts in it: the trail (its place is there), the captures, the camp's button, the numbers. Who it is,
    then what it is, then one card with all that leads to its file, then its captures and what it does: the order of a phone, and on a
    wider screen the card stands to the right of the others (sheet.css)."""
    file, root = newest(app), site_root(home, language)
    early = f' <em>{catalog["early"]}</em>' if file["prerelease"] else ""
    needs = f'<p class="wanted">{catalog["needs"].replace("{what}", said(app, known, language, "needs"))}</p>' if app.get("needs") else ""
    if app["files"][0]["console"] == sheets.DECK and app["id"] != LOADER:      # A plugin: what loads it comes first.
        where = f'{home}app/{LOADER}/' if any(one["id"] == LOADER for one in index["apps"]) else "https://decky.xyz/"
        needs = f'<p class="wanted">{catalog["deck_first"].replace("{loader}", f'<a href="{where}">Decky Loader</a>')}</p>{needs}'
    instead = relations_page.instead(app, index, language, catalog, home)
    # That nobody looks after it is said before its download; another choice for one that is, after.
    before, after = (instead, "") if left(app) else ("", instead)
    return f'''<section class="hero hero-inner sheet">
    <p class="trail"></p>
    <div class="who">{tile(app, root, "large")}<div><h1>{breakable(app["name"])}</h1>
      <p>{author(app, catalog, relations_page.to(relations_page.login_of(app), index, home))}{relations_page.co_authors(app, index, catalog, home)}{early} <span class="who-for">{" ".join(f"""<b data-draw="dv-{one["console"]}">{CONSOLES[one["console"]]}</b>""" for one in app["files"])}</span></p>{relations_page.versions(app, index, catalog, home)}</div></div>
    <div class="sheet-what"><p class="lede">{said(app, known, language)}</p>{relations_page.fork_of(app, index, language, catalog, known, home)}{needs}{games(app, catalog)}{answer(app, language, catalog, own_level(app, catalog, home))}{in_collections(app, index, language, catalog, known, home)}{this_month(app, index, catalog, home)}{after}</div>
    <div class="sheet-get">{before}{quality_page.before(app, language, catalog, known)}{f"""<p class="get-for">{catalog["download"]}</p>""" if many(app) else ""}<div class="actions">{downloads(app, catalog)}<a class="button" href="{link(app["repository"]["url"])}">{catalog["source"]}</a></div>{file_names(app, language, catalog) if many(app) else ""}{built_mark(app, catalog)}{read_on(app, index, language, catalog)}</div>
    <div class="sheet-main"><div class="sheet-media{" has" if (app.get("pictures") or {}).get("shots") else ""}"></div>{does(app, known, language, catalog, split=False)}</div>
  </section>'''


# ---- What it does.

def key_caps(press: str, catalog: dict) -> str:
    """`+ and −`, `ZL / ZR`, `Hold A`: the buttons as buttons, the words in the page's language."""
    hold = press.startswith("Hold ")
    names = {"Left stick": catalog["s_stick_left"], "stick": catalog["s_stick"], "Left": "←", "Right": "→", "Up": "↑", "Down": "↓"}
    parts = re.split(r"( and | / | \+ )", press.removeprefix("Hold "))
    caps = "".join(f"<kbd>{text(names.get(part, part))}</kbd>" if at % 2 == 0 else f'<span>{"/" if part == " / " else "+"}</span>' for at, part in enumerate(parts))
    return catalog["s_hold"].replace("{key}", caps) if hold else caps


def does(app: dict, known: dict, language: str, catalog: dict, split: bool = True) -> str:
    """Its features, what to know first, its buttons and its manual."""
    tell = lambda line: said({"line": line}, known, language, "line")   # noqa: E731
    parts = []
    if app.get("features"):
        parts.append(f'<ul class="features">{"".join(f"<li>{tell(line)}</li>" for line in app["features"])}</ul>')
    if app.get("know"):
        parts.append(f'<div class="know"><h3>{catalog["questions_title"]}</h3><p>{tell(app["know"])}</p></div>')
    if app.get("controls"):
        keys = "".join(f'<div><dt>{key_caps(one["press"], catalog)}</dt><dd>{tell(one["does"])}</dd></div>' for one in app["controls"])
        parts.append(f'<div><h3>{catalog["s_controls"]}</h3><dl class="keys">{keys}</dl></div>')
    if app.get("docs"):
        parts.append(f'<p><a class="button" href="{link(app["docs"])}">{catalog["s_manual"]}</a></p>')
    return section("does", catalog["s_does"], f'<div class="does">{"".join(parts)}</div>', split=split) if parts else ""


# ---- What it touches on the console.

def insides(app: dict) -> list:
    """What was read in each different file."""
    return list({file["url"]: file["inside"] for file in app["files"] if file.get("inside")}.values())


def on_device(app: dict, language: str, catalog: dict) -> str:
    """What it changes there, then what it can reach: one part, whichever of the two is known."""
    (changed, few), reached = quality_page.changes(app, language, catalog), touches(app, language, catalog)
    return fold("changes", catalog["chg_title"], changed + reached, few, wide=bool(reached)) if changed or reached else ""


def touches(app: dict, language: str, catalog: dict) -> str:
    read = insides(app)
    if not read:
        return ""
    found = {group for one in read for group in one["access"]}
    modules = [module for one in read for module in one["modules"]]
    lines = [f'<li class="on-{group}">{catalog[f"s_reach_{group}"]}</li>' for group in REACH if group in found]
    parts = [f'<ul class="reached">{"".join(lines)}</ul>' if lines else f'<p>{catalog["s_reach_none"]}</p>']
    if any(one["everything"] for one in read):
        parts.append(f'<p class="reach-note">{catalog["s_reach_all"]}</p>')
    if modules:
        # The console's own programs have the first numbers: one of them is replaced, not joined.
        kind = "boot" if any(module["boot"] for module in modules) else "replaces" if any(int(module["id"], 16) < SYSTEM for module in modules) else "background"
        parts.append(f'<p class="reach-note">{catalog[f"s_{kind}"]}</p>')
    # The archive of the console asked for first; the other one goes to the same places.
    first = next((one for one in read if any(place["path"].lower().startswith(ROOTS) for place in one["places"])), None)
    card = ""
    if first:
        total = catalog["s_card_files"].replace("{n}", number(first["files"], language)).replace("{size}", size(first["unpacked"], language))
        rows = [f'<li><code>{text(place["path"])}</code> <span>{size(place["size"], language)}</span></li>' for place in first["places"] if not re.fullmatch(r"[^/]+\.(md|txt)", place["path"], re.IGNORECASE)]
        shown, rest = rows[:6], rows[6:]
        more = f'<details><summary>{catalog["s_more"].replace("{n}", str(len(rest)))}</summary><ul>{"".join(rest)}</ul></details>' if rest else ""
        card = f'<div class="card-files"><h3>{catalog["s_card"]}</h3><p>{total}</p><ul>{"".join(shown)}</ul>{more}</div>'
    names = [catalog[f"s_reach_{group}"] for group in REACH if group in found] + ([catalog["s_card"]] if first else [])
    drawing = art.console(found | ({"card"} if first else set()), attribute(f'{catalog["s_drawing"]} {", ".join(names)}.'))
    # Only what is read in a Switch file: said when there is another one.
    title = catalog["s_touch"] + (" (Switch)" if len(marked(app)) < len(app["files"]) else "")
    return (f'<div class="reaches" id="touch"><h3>{title}</h3><p class="reach-note">{catalog["s_touch_text"]}</p>'
            f'<div class="touch">{drawing}<div class="touch-words">{"".join(parts)}</div>{card}</div></div>')


# ---- Its life.

def chart(points: list, start: date, end: date, catalog: dict, language: str) -> str:
    """Its versions as mountains: when each came out, and how often its files were downloaded. The words keep
    their size on any screen: places are in parts of the width, heights in pixels."""
    span = (end - start).days or 1
    place = lambda day: 3 + 94 * (day - start).days / span   # noqa: E731
    most = max(points, key=lambda point: point["downloads"] or 0)
    top = most["downloads"] or 1
    drawn = sorted(sorted(points, key=lambda point: point["downloads"] or 0)[-PEAKS:], key=lambda point: -(point["downloads"] or 0))
    peaks = []
    for point in drawn:
        high = max(5, round(HIGH * ((point["downloads"] or 0) / top) ** .5))
        half = round(7 + high * .3)
        css = " top" if point is most and point["downloads"] else " last" if point is points[-1] else ""
        counted = f': {number(point["downloads"], language)}' if point["downloads"] else ""
        peaks.append(f'<svg x="{place(date.fromisoformat(point["date"])):.1f}%" y="{BASE}"><path class="peak{css}" d="M-{half} 0L0-{high}L{half} 0z">'
                     f'<title>{text(point["version"])}, {day(point["date"], language)}{counted}</title></path></svg>')
    years = [date(year, 1, 1) for year in range(start.year + 1, end.year + 1)]
    years = years[::max(1, -(-len(years) // 5))]
    ticks = "".join(f'<svg x="{place(day):.1f}%" y="{BASE}"><path class="tick" d="M0 1v7"/><text y="27" text-anchor="{"end" if place(day) > 93 else "start" if place(day) < 7 else "middle"}">{day.year}</text></svg>' for day in years)
    label = ""
    if most["downloads"]:
        x = place(date.fromisoformat(most["date"]))
        side, shift = ("start", 0) if x < 30 else ("end", 0) if x > 70 else ("middle", 0)
        label = (f'<svg x="{x:.1f}%" y="{BASE - HIGH}"><text class="most" x="{shift}" y="-14" text-anchor="{side}">{text(most["version"])[:24]}'
                 f'<tspan> {number(most["downloads"], language)}</tspan></text></svg>')
    return (f'<svg class="life-line" width="100%" height="232" role="img" aria-label="{attribute(catalog["s_life_text"])}">{"".join(peaks)}'
            f'<line class="tick" x2="100%" y1="{BASE}" y2="{BASE}"/>{ticks}{label}</svg>')


def versions_of(app: dict, language: str, catalog: dict) -> str:
    found = {one["page"]: one for file in app["files"] for one in file.get("versions") or [file]}
    counted = {point["version"]: point["downloads"] for point in (app.get("life") or {}).get("releases", [])}
    lines = sorted(found.values(), key=lambda one: one["date"], reverse=True)[:5]
    many = lambda one: f'<span>{catalog["s_counted"].replace("{n}", number(counted[one["version"]], language))}</span>' if counted.get(one["version"]) else ""   # noqa: E731
    return '<ol class="versions">' + "".join(
        f'<li><a href="{link(one["page"])}">{text(one["version"])}</a>{f" <em>{catalog["early"]}</em>" if one["prerelease"] else ""}'
        f'{many(one)}{when(one["date"], language)}</li>' for one in lines) + "</ol>"


def lives(app: dict, index: dict, language: str, catalog: dict, follow: str = "") -> str:
    life, versions = app.get("life"), versions_of(app, language, catalog)
    if not life:
        return fold("life", catalog["versions_title"], f"{versions}{follow}", text(newest(app)["version"]))
    points, end = life["releases"], date.fromisoformat(index["date"])
    start = min(date.fromisoformat(day) for day in [life["created"], *(point["date"] for point in points)])
    drawn = len(points) > 1 and (end - start).days >= TIGHT
    shares = ", ".join(f'{text(one["name"])} {round(one["share"] * 100)}{percent(language)}%' for one in life["languages"])
    facts = [(catalog["s_born"], when(life["created"], language)), (catalog["s_versions"], number(len(points), language) if points else ""),
             (catalog["s_people"], number(life["people"], language) if life["people"] else ""),
             (catalog["s_commits"], number(life["commits_year"], language) if life["commits_year"] is not None else ""),
             (catalog["s_forks"], number(life["forks"], language)), (catalog["s_code"], shares),
             (catalog["s_origin"], f'<a href="{link(life["origin"]["url"])}">{text(life["origin"]["name"])}</a>' if life["origin"] else "")]
    told = "".join(f"<div><dt>{name}</dt><dd>{value}</dd></div>" for name, value in facts if value)
    since, last = life["created"][:4], points[-1]["date"][:4] if points else ""
    return fold("life", catalog["s_life"], (f'<div class="life">{chart(points, start, end, catalog, language)}</div>' if drawn else "")
                   + f'<dl class="life-facts">{told}</dl><details class="tight" open><summary>{catalog["versions_title"]}</summary>{versions}</details>{follow}',
                f"{since} – {last}" if last > since else since, f'<p>{catalog["s_life_text"]}</p>' if drawn else "", wide=True)


def popularity(app: dict, index: dict, language: str, catalog: dict) -> str:
    """How followed it is, and how that is worked out; nothing for one nobody has starred nor downloaded."""
    known, consoles = app.get("popularity") or {}, [file["console"] for file in app["files"]]
    if not known.get("points"):
        return ""
    facts = [(catalog["pop_place"].replace("{console}", CONSOLES[console]), place(app, console, index, language)) for console in consoles]
    facts += [(catalog["s_stars"], number(app["repository"]["stars"], language)),
              (catalog["pop_new"], number(known["recent"], language) if known.get("recent") is not None else ""),
              (catalog["s_downloads"], number((app.get("life") or {}).get("downloads") or 0, language))]
    told = "".join(f"<div><dt>{name}</dt><dd>{value}</dd></div>" for name, value in facts if value)
    part = max(1, round(known["share"] * 100))
    shared = f'<p class="section-text">{catalog["pop_shared"].replace("{n}%", f"{part}{percent(language)}%")}</p>' if part < 95 else ""
    first = consoles[0]
    gist = place(app, first, index, language) or f'{number(app["repository"]["stars"], language)} <small>{catalog["s_stars"]}</small>'
    return fold("popularity", catalog["pop_title"], f'<div class="popularity"><dl class="life-facts">{told}</dl>{shared}<p><a href="{GITHUB}/blob/main/docs/popularity.md">{catalog["pop_how"]}</a></p></div>', gist,
                f'<p>{catalog["pop_text"]}</p>')


# ---- Its last version's notes.

def pieces(block: dict) -> str:
    """A block's text: ours are the only tags in it, whatever the index holds."""
    tags = {"strong": "strong", "code": "code"}
    return "".join(f"<{tag}>{text(span['text'])}</{tag}>" if (tag := tags.get(span.get("style"))) else text(span["text"]) for span in block["spans"])


def written(blocks: list) -> str:
    parts = []
    # The points that follow each other are one list, and so are the steps.
    for kind, inside in groupby(blocks, key=lambda block: block["kind"]):
        same = list(inside)
        lines = [pieces(block) for block in same]
        if kind == "point":
            parts.append(f'<ul>{"".join(f"<li>{line}</li>" for line in lines)}</ul>')
        elif kind == "step":
            items = "".join(f'<li value="{int(block["number"])}">{line}</li>' for block, line in zip(same, lines))
            parts.append(f"<ol>{items}</ol>")
        else:
            parts += [f'<p class="notes-title">{line}</p>' if kind == "title" else f"<p>{line}</p>" for line in lines]
    return "".join(parts)


def notes_of(app: dict, language: str, catalog: dict) -> str:
    """The latest notes. Where the sheet has no feature nor capture to show, they are what says the most of it: open."""
    file = newest(app)
    out = when(file["date"], language)
    bare = not app.get("features") and not (app.get("pictures") or {}).get("shots")
    page, blocks = f'<p><a href="{link(file["page"])}">{catalog["notes_link"]}</a></p>', file.get("notes_blocks")
    title = catalog["notes_title"].replace("{version}", text(file["version"]))
    if not blocks:
        return fold("notes", title, f'<p class="section-text">{catalog["notes_none"]}</p>{page}', out)
    # A long one opens on its first lines; never for a line or two more.
    cut = NOTES if len(blocks) > NOTES + 3 else len(blocks)
    rest = f'<details><summary>{catalog["s_rest"]}</summary><div class="notes">{written(blocks[cut:])}</div></details>' if blocks[cut:] else ""
    # In whatever language its author wrote it.
    return fold("notes", title, f'<blockquote class="notes" lang="und" translate="yes">{written(blocks[:cut])}{rest}</blockquote>{page}', out,
                f'<p>{catalog["notes_text"]}</p>', opened=bare)


# ---- What its file says.

def hash_row(file: dict, catalog: dict, name: str = "") -> str:
    digest = text(file["sha256"])
    return (f'<div class="hash">{f"<strong>{name}</strong>" if name else ""}<code>{digest}</code>'
            f'<button class="copy" type="button" data-copy="{digest}" data-done="{attribute(catalog["copied"])}" hidden>{catalog["copy"]}</button></div>')


def model_line(file: dict, catalog: dict) -> str:
    """The one model it is for, and the sentence that says so."""
    found = file.get("model")
    return (f'<p><b>{model(file, catalog)}</b>. {catalog[f"model_{found["how"]}_text"]}</p><blockquote class="fw-said" lang="en">“{text(found["source"])}”</blockquote>'
            if found else "")


def firmware_line(file: dict, catalog: dict, name: str = "") -> str:
    """The system versions its author gives, and the sentence they come from. Where no file carries a mark, that none is given
    is said too: it is the first thing to know there, unless the system no longer changes."""
    limits = file.get("firmware") or {}
    line = ""
    if "min" in limits or "max" in limits:
        key = "s_from" if "max" not in limits else "s_until" if "min" not in limits else "s_between"
        line = f'<p>{name}{catalog[key].replace("{min}", text(limits.get("min", ""))).replace("{max}", text(limits.get("max", "")))}</p>'
    if limits.get("source"):
        return line + f'<blockquote class="fw-said" lang="en">“{text(limits["source"])}”</blockquote>'
    return line or (f'<p>{name}{catalog["fw_none"]}</p>' if file["console"] not in MARKED + quality.SETTLED else "")


def firmware(files: list, catalog: dict) -> str:
    return "".join(firmware_line(file, catalog, for_one(file["console"], catalog) if len(files) > 1 else "") for file in files)


def kinds_of(files: list, catalog: dict) -> str:
    """What each file is, on a device other than a Switch, and how we know."""
    lines = []
    for file in files:
        how = "kind_large" if not file.get("opened", True) else "kind_told" if file["kind"] in ("bin", "data", "flash") else "kind_read"
        lines.append(f'<p>{for_one(file["console"], catalog) if len(files) > 1 else ""}<b>{catalog[f"kind_{file["kind"]}"]}</b>. {catalog["kind_elf_text" if file["kind"] == "bin" else f"kind_{file["kind"]}_text"]} <small>{catalog[how]}</small></p>')
    return "".join(lines)


def programs(files: list, catalog: dict) -> str:
    """The programs read, when there are several: which one has the mark, which does not."""
    marks = {"current": "up", "old": "risk"}
    found = {program["path"]: marks.get(program["mark"], "unknown") for file in files for program in file["programs"]}
    if len(found) < 2:
        return ""
    lines = "".join(f'<li><span class="state {kind}"><i aria-hidden="true"></i><span class="sr">{catalog[f"state_{kind}"]}</span></span><code>{text(path)}</code></li>'
                    for path, kind in found.items())
    return f'<details class="programs"><summary>{catalog["programs"].replace("{n}", str(len(found)))}</summary><ul>{lines}</ul></details>'


def facts_of(app: dict, language: str, catalog: dict) -> list:
    """What the sheet says of the file, each with where it comes from."""
    files, repository = app["files"], app["repository"]
    different = {file.get("url"): file for file in files}
    name = lambda file: CONSOLES[file["console"]] if len(different) > 1 else ""   # noqa: E731
    marks, stations = marked(app), [file for file in files if file["console"] not in MARKED + (sheets.DECK,)]
    built = {file["status"]: catalog[f'built_{STATES.get(file["status"], "unknown")}'] for file in marks}
    found = []
    if marks:
        found += [(catalog["built"], "".join(f"<p>{line}</p>" for line in built.values()) + programs(marks, catalog)),
                  (catalog["console"], f'<p>{catalog["console_both" if len(marks) > 1 else f"""console_{marks[0]["console"]}"""]}</p>' + firmware(marks, catalog))]
    if stations:
        versions = firmware(stations, catalog)
        found += [(catalog["kind_title"], kinds_of(stations, catalog)), *([(catalog["fw_title"], versions)] if versions else [])]
    if any(file["console"] == sheets.DECK for file in files):
        if app["id"] != LOADER:
            found.append((catalog["deck_install"], catalog["deck_store" if app.get("store") else "deck_file"]))
        if app.get("root"):
            found.append((catalog["deck_rights"], catalog["deck_root"]))
    spoken = sorted({code for one in insides(app) for code in one["languages"]}, key=lambda code: OWN.get(code, code).lower())
    if spoken:
        found.append((catalog["s_languages"], ", ".join(f'<span lang="{code}">{OWN.get(code, code)}</span>' for code in spoken)))
    stored = not any(file.get("url") for file in files)     # nothing published: no kind, no fingerprint
    same, closed = all(file["digest_published"] for file in files), any(not file.get("opened", True) for file in files)
    if not stored:
        found.append((catalog["hash"].replace("SHA-256", '<span class="whole">SHA-256</span>'), "".join(hash_row(file, catalog, name(file)) for file in different.values())
                  + f'<p>{catalog["hash_given" if closed else "hash_same" if same else "hash_own"]}</p>'))
    if provenance(app):
        found.append((catalog["attested"], origin(app, catalog)))
    licence = repository["license"]
    found.append((catalog["licence"], text(licence) if licence and licence != "other" else catalog["licence_other" if licence else "licence_none"]))
    upkeep = catalog["upkeep_text"].replace("{release}", when(newest(app)["date"], language)).replace("{code}", when(repository["pushed"], language))
    found.append((catalog["upkeep"], f"<p>{upkeep}</p>" + (f'<p>{catalog["upkeep_archived"]}</p>' if repository["archived"] else "")))
    if any((app.get("pictures") or {}).get(kind) for kind in ("icon", "shots")):
        found.append((catalog["s_pictures"], catalog["s_credit"]))
    return found


def file_facts(app: dict, language: str, catalog: dict, home: str) -> str:
    return fold("file", catalog["check_title"], f'<div class="file-facts">{landscape.rows(facts_of(app, language, catalog))}</div>', size(newest(app)["size"], language) if newest(app).get("size") else "",
                f'<p><a href="{home}how/">{catalog["nav_how"]}</a></p>')


def badge(app: dict, home: str, language: str, catalog: dict, url: str) -> str:
    """For its author's README: the picture, and the line of Markdown to paste."""
    line = f'[![{app["name"]} on Bivouac]({url}badge/{app["id"]}-card.svg)]({url}app/{app["id"]}/)'
    return (f'<details class="badge-fold tight" open><summary>{catalog["badge_title"]}</summary><div class="badge"><img src="{site_root(home, language)}badge/{app["id"]}-card.svg" width="400" height="112" alt="{attribute(catalog["badge_alt"].replace("{name}", text(app["name"])))}" loading="lazy">'
            f'<div><p>{catalog["badge_text"]}</p><div class="actions"><button class="button copy" type="button" data-copy="{text(line)}" data-done="{attribute(catalog["copied"])}" hidden>{catalog["badge_copy"]}</button>'
            f'<a class="button" href="{home}data/#badges">{catalog["badge_more"]}</a></div></div></div></details>')


@kept
def shelves(index: dict) -> dict:
    """{(console, category): its homebrews, the latest release first}."""
    found = {}
    for console in CONSOLES:
        for app in by_date(on(index["apps"], console), console):
            found.setdefault((console, app["category"]), []).append(app)
    return found


@kept
def collected(index: dict) -> dict:
    """{id: the collections that show it, in the order of their page}."""
    found = {}
    for one, inside, _ in picks_page.shown(index):
        for app, _ in inside:
            found.setdefault(app["id"], []).append(one)
    return found


def in_collections(app: dict, index: dict, language: str, catalog: dict, known: dict, home: str) -> str:
    """At the end of what it is: the ways to the collections that picked it."""
    ways = "".join(f'<a href="{home}collections/{one["id"]}/">{said(one, known, language, "title")}</a>' for one in collected(index).get(app["id"], []))
    return f'<p class="in-colls"><span>{catalog["picks_in"]}</span>{ways}</p>' if ways else ""


@kept
def monthly(index: dict) -> dict:
    return {"ids": month_page.chosen(index)}


def this_month(app: dict, index: dict, catalog: dict, home: str) -> str:
    """After the collections: the way to the month's meet-up, on the sheets of its homebrews."""
    if app["id"] not in monthly(index)["ids"]:
        return ""
    return f'<p class="in-colls"><span>{catalog["mo_in"]}</span><a href="{home}month/">{catalog["mo_title"]}</a></p>'


@kept
def alikes(index: dict) -> dict:
    return {}


def also(app: dict, index: dict) -> list:
    """What likes() finds, worked out once for a homebrew."""
    found = alikes(index)
    if app["id"] not in found:
        found[app["id"]] = likes(app, index)
    return found[app["id"]]


def likes(app: dict, index: dict) -> list:
    """Those like it; before the index says which, others of its category, for the same console."""
    if found := relations_page.alike(app, index):
        return found
    console = app["files"][0]["console"]
    found = [one for one in shelves(index)[console, app["category"]] if one["id"] != app["id"]]
    # Not always the same ones on every sheet of a category: they start from this homebrew's own place.
    turn = zlib.crc32(app["id"].encode()) % len(found) if found else 0
    return by_date((found[turn:] + found[:turn])[:ALSO], console)


def game_card(one: dict, catalog: dict) -> str:
    """One game as a card: its cover through wsrv.nl, as Atlas draws them, over its first letter for when none comes."""
    cover = one.get("cover")
    picture = (f'<img src="{text("https://wsrv.nl/?url=" + quote(cover, safe="") + "&w=144&h=192&fit=cover&output=webp&q=75")}" width="72" height="96" alt="" loading="lazy" decoding="async">'
               if cover else "")
    year = f' <span>{text(one["year"])}</span>' if one.get("year") else ""
    return (f'<li><a href="{text(one["url"])}"><span class="game-cover" aria-hidden="true"><b>{text(one["name"][:1])}</b>{picture}</span>'
            f'<span class="game-what"><strong>{text(one["name"])}</strong><span>{catalog["game_" + one["kind"]]}{year}</span></span>'
            f'<span class="game-go" aria-hidden="true">↗</span></a></li>')


def games(app: dict, catalog: dict) -> str:
    """The games it was made for (tools/atlas.py), each a card to its sheet in Atlas; past the first ones, their names."""
    found = app.get("games") or []
    if not found:
        return ""
    cards, more = found[:GAME_CARDS], found[GAME_CARDS:]
    names = ", ".join(f'<a href="{text(one["url"])}">{text(one["name"])}</a>' for one in more)
    covers = f'<p class="games-from">{catalog["game_covers"]}</p>' if any(one.get("cover") for one in cards) else ""
    return (f'<div class="games"><h2>{catalog["game_one" if len(found) == 1 else "game_many"]}</h2>'
            f'<ul>{"".join(game_card(one, catalog) for one in cards)}</ul>{f"""<p class="games-more">{names}</p>""" if more else ""}{covers}</div>')


def talk(app: dict, language: str, catalog: dict) -> str:
    """The forum threads about it: their title, whose they are, and the day a person opened them. No text of theirs, no count."""
    # An address that is not a known forum's is never linked, whatever the index holds.
    found = [(one, known) for one in app.get("threads") or [] if (known := threads.forum(one["url"]))]
    line = lambda one, known: (f'<li><a href="{text(one["url"])}" lang="und">{text(one["title"])}</a> '    # noqa: E731
                               f'<span class="proof">{known[0]} · {catalog["thr_read"].replace("{date}", day(one["read"], language))}</span></li>')
    rows = [(catalog[f"thr_{kind}"], f'<ul class="mates">{"".join(those)}</ul>') for kind in threads.KINDS
            if (those := [line(one, known) for one, known in found if one["kind"] == kind])]
    return fold("threads", catalog["thr_title"], landscape.rows(rows), ", ".join(dict.fromkeys(known[0] for _, known in found)), f'<p>{catalog["thr_text"]}</p>') if rows else ""


@kept
def constellations(index: dict) -> dict:
    """{(console, category): its homebrews, in the sky's order}: the most popular first (site/assets/sky-map.js)."""
    found = {}
    for console in CONSOLES:
        there = sorted(on(index["apps"], console), key=lambda app: (-((app.get("popularity") or {}).get("points") or 0), -((app.get("life") or {}).get("downloads") or 0), app["id"]))
        for app in there:
            found.setdefault((console, app["category"]), []).append(app)
    return found


HEIGHT, STEP = 184, 18      # a neighbour's place in pixels, and how much lower the next of its four heights is


def near(app: dict, index: dict, language: str, catalog: dict, home: str) -> str:
    """Those beside it in the sky, joined as its constellation is: the more popular before it, the less popular after."""
    console, root = app["files"][0]["console"], site_root(home, language)
    those = constellations(index)[console, app["category"]]
    if len(those) < 2:
        return ""
    at = those.index(app)
    shown = those[max(0, at - NEAR):at + NEAR + 1]
    # Always the same height for the same homebrew: it does not move from one sheet to the next.
    low = [zlib.crc32(one["id"].encode()) % 4 for one in shown]
    line = "L".join(f"{place * 10 + 5} {46 + down * STEP}" for place, down in enumerate(low))
    stars = "".join(f'<li class="low-{down}"{" aria-current=\"page\"" if one is app else ""}>' + (f'{tile(one, root)}<span>{text(one["name"])}</span>' if one is app else
                    f'<a href="{home}app/{one["id"]}/">{tile(one, root)}<span>{text(one["name"])}</span></a>') + "</li>" for one, down in zip(shown, low))
    lede = catalog["near_text"].replace("{category}", catalog[f'cat_{app["category"]}']).replace("{console}", CONSOLES[console])
    return (f'<section class="section near" id="near">\n    <div class="section-head"><h2>{catalog["near_title"]}</h2><p>{lede}</p></div>\n    <div class="near-sky sky-own {tint(app)}"><div class="near-scroll"><div class="near-row">'
            f'<svg viewBox="0 0 {len(shown) * 10} {HEIGHT}" preserveAspectRatio="none" aria-hidden="true"><path d="M{line}"/></svg><ol>{stars}</ol></div></div></div>\n'
            f'    <p><a class="button" href="{star(app, home)}">{STAR}{catalog["near_sky"]}</a></p>\n  </section>')


# ---- The two halves of a sheet (site/README.md, "Weight").

TOP = ("trail", "keep", "numbers", "compare", "shots", "works", "hand")

def page(app: dict, index: dict, language: str, catalog: dict, known: dict, home: str) -> dict:
    """What a page holds in its own language, for site/sheet.html: what it is, its grade, what to know first, its file, what it does
    and, in English, the way to those like it. It reads without a script."""
    names = "".join(f'<li><a href="../{one["id"]}/">{text(one["name"])}</a> <span>{said(one, known, language)}</span></li>'
                    for one in also(app, index)[:relations_page.SHOWN])
    title = catalog["rel_similar" if relations_page.alike(app, index) else "also_title"]
    return {
        "sky": sky(app),
        "hero": hero(app, index, language, catalog, known, home),
        "forks": relations_page.forks(app, index, language, catalog, known, home),
        # In English alone: the others get what these do from sheet.json (told()).
        "others": f'<section class="section others"><h2>{title}</h2><ul>{names}</ul></section>' if names and language == "en-US" else "",
    }


def told(app: dict, index: dict, known: dict) -> dict:
    """What those like it do, in each language but English, for sheet.js: {id: {the page's lang: the text}}."""
    return {one["id"]: {html_lang(code): said(one, words, code) for code, words in known.items() if code != "en-US"} for one in also(app, index)[:relations_page.SHOWN]}


def rest(app: dict, index: dict, language: str, catalog: dict, home: str, url: str = "", follow: str = "") -> dict:
    """What is written once for every language (once.py): TOP, the parts that sheet.js puts in the page's own half, then those
    of site/rest.html: the scale, what it changes and touches, its life, its notes, its comments, its file. `url` is the site's address,
    `follow` its feed's."""
    return {
        "trail": trail(app, catalog, home),
        "keep": keep(app, catalog),
        "compare": compare_page.start(app, index, home, catalog),
        "hand": hand(app, catalog),
        # « Works for me » has somewhere to be answered where the comments do.
        "works": works_page.block(app, catalog, home) if index.get("comments") else "",
        "numbers": ("" if many(app) else file_names(app, language, catalog)) + opens(app, catalog) + formats_page.learn(app, catalog, home) + figures(app, index, language, catalog),
        "shots": shots(app, site_root(home, language), language, catalog) or no_shot(app, catalog),
        "quality": quality_page.scale(app, language, catalog, home),
        "device": on_device(app, language, catalog),
        "life": lives(app, index, language, catalog, follow and f'<details class="follow tight" open><summary>{catalog["follow_title"]}</summary><p>{catalog["follow_text"]}</p>{follow}</details>'),
        "popularity": popularity(app, index, language, catalog),
        "badge": badge(app, home, language, catalog, url),
        "notes": notes_of(app, language, catalog),
        "around": relations_page.needs(app, index, language, catalog, home),
        "comments": comments_page.part(app, index.get("comments"), catalog),
        "threads": talk(app, language, catalog),
        "file_facts": file_facts(app, language, catalog, home),
        "also": relations_page.similar(app, index, language, catalog, {}, home),
        "near": near(app, index, language, catalog, home),
        "takedown": f"{home}takedown/",
        "fix": form("correct", title=f"Correct: {app['name']}", id=app["id"]), "remove": form("withdraw", title=f"Withdraw: {app['name']}", id=app["id"]),
    }
