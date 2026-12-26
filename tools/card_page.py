"""The page that reads a visitor's memory card (site/assets/card.js), and what it recognises homebrews by: card/known.json, the
programs of every homebrew of the consoles in READ, and card/icons-<console>.webp, their icons in one picture for each.

The browser reads the card, and nothing of it is sent. So the page asks for the same files whatever the card
holds: pictures with every icon, never one for each homebrew found, which would tell the server which they are.
known.json is the site's own, not a format to read: other programs have api/1/.
"""
import collections
import json
import re
from pathlib import Path

import cards
import devices
import lists
import site_art as art
from boreale_site import attribute, landscape
from content import TITLE
from site_parts import CONSOLES, MARKED, form, left, on

try:
    from PIL import Image
except ImportError:                     # Without it, each homebrew has its category's drawing.
    Image = None

SCHEMA = 2                              # known.json's own: 1 knew the Switch alone
READ = (*MARKED, "wiiu", "wii", "n3ds", "psp")          # the consoles whose card can be read, as the page shows them
ICON, ACROSS, QUALITY = 96, 24, 72      # an icon's side in its picture, how many to a line, and how light
COMMON = 3                              # a 3DS number that so many homebrews have is a tool's own example: it tells none of them
NAMELESS = re.compile(r"(boot\.(dol|elf)|[ep]boot\.pbp)$", re.IGNORECASE)      # every program of the console is called so
DIGEST = 16                             # hexadecimal digits of a SHA-256 kept: with the size, enough to tell a file

# What card.js says, besides what the page already holds.
WORDS = ("card_ready", "card_reading", "card_found", "card_found_text", "card_none", "card_none_text", "card_empty", "card_refused", "card_refused_text", "card_failed",
         "card_have", "card_late", "card_last", "card_newer", "card_other", "card_unsure", "card_risk", "card_risk_fixed", "card_twice", "card_alone", "card_missing",
         "card_either", "card_from", "card_installed", "card_or", "copied", "card_taken", "card_skipped", "card_broken", "camp_clash", "camp_after", "rel_too_quiet", "rel_camp", "state_risk")


def numbers(version: str) -> tuple:
    """The numbers a version starts with; card-reader.js reads them the same way."""
    found = [int(one) for one in re.findall(r"\d+", re.split(r"[-+ ]", re.sub(r"^\D*", "", version or ""))[0])]
    while found and not found[-1]:
        found.pop()
    return tuple(found)


def programs(app: dict, file: dict) -> list:
    """What each program of a file is known by: [its name on the card, the name, the author and the version it gives itself,
    its size, its SHA-256's first digits, whether that version follows the release's]. A background program has its
    folder's number for a name. Those a game loads, or that stay inside another program's folder, are left out."""
    found = []
    for program in file.get("programs") or []:
        path, said = program["path"], program.get("said") or {}
        if not said and program["path"].lower().endswith(".nro") and sum(one["path"].lower().endswith(".nro") for one in file["programs"]) == 1:
            said = (file.get("inside") or {}).get("said") or {}          # Read before each program was told apart.
        folder = TITLE.search(path)
        if path.lower().endswith((".nro", ".ovl")) and not folder:
            name = path.rsplit("/", 1)[-1]
        elif folder and path.lower().endswith("/exefs.nsp"):
            name = folder[1].upper()
        else:
            continue
        size, digest = program.get("size"), program.get("sha256")
        if not digest and path == file["name"]:                          # The file is the program.
            size, digest = file.get("size"), file.get("sha256")
        version = said.get("version") or ""
        follows = bool(version) and numbers(version) == numbers(file["version"]) != ()
        found.append([name, said.get("name") or "", said.get("author") or "", version, size or 0, (digest or "")[:DIGEST], int(follows)])
    return found


def elsewhere(file: dict, common: set) -> list:
    """The same of a file for another console (cards.py), and two things more: its kind, and the number a 3DS installs it under."""
    found = []
    for program in file.get("known_by") or []:
        *_, folder, name = ("", *program["path"].split("/"))
        told, title = program["said"] or {}, program["title"] or ""
        version = told.get("version") or ""
        found.append([f"{folder}." if NAMELESS.match(name) else name, told.get("name") or "", told.get("author") or "", version, program["size"], program["sha256"][:DIGEST],
                      int(numbers(version) == numbers(file["version"]) != ()), program["kind"], "" if title in common else title])
    return found


def origins(entries: list, apps: dict) -> dict:
    """{key: the homebrews it comes from}: what it is a fork of, as its sheet says; or, when both ship a program of the same name and author,
    the one whose repository was there first. A card where nothing tells them apart is said to hold that one, and the page names the other."""
    held = collections.defaultdict(set)
    for one in entries:
        for program in one["programs"]:
            if program[1] and program[2]:
                held[one["on"], program[1], program[2]].add(one["id"])
    found = {(one["id"], one["on"]): {to["id"] for to in (apps[one["id"]].get("links") or {}).get("fork_of", []) if to.get("id")} for one in entries}
    age = lambda name: apps[name]["repository"].get("id") or 0      # noqa: E731
    for (console, *_), those in held.items():
        for name in those:
            found[name, console] |= {other for other in those if 0 < age(other) < age(name) and name not in found.get((other, console), ())}
    return found


def known(index: dict) -> list:
    """[{id, on, programs}] for each homebrew and console whose card can be read, and when there is something to say: `left`, its author no
    longer looks after it; `after`, the one its author names in its place (`too`, when that one is left as well), or `instead`, those that can take it; `of`, those it comes from (origins); `needs`, each a list of
    which one is enough."""
    names, found = {app["id"]: app for app in index["apps"]}, []
    titles = collections.Counter(title for app in index["apps"] for title in {one["title"] for file in app["files"] for one in file.get("known_by") or []} if title)
    common = {title for title, count in titles.items() if count >= COMMON}
    for console in READ:
        for app in on(index["apps"], console):
            file = next(file for file in app["files"] if file["console"] == console)
            own = elsewhere(file, common) if console in cards.CONSOLES else programs(app, file)
            if not own:
                continue
            links = app.get("links") or {}
            others = [one for one in links.get("replacements", []) if one.get("id") in names]
            facts = {
                "left": int(left(app)),
                "after": [one["id"] for one in others if one["how"] == "successor"][:1], "instead": [one["id"] for one in others if one["how"] != "successor"],
                "too": int(any(one["how"] == "successor" and left(names[one["id"]]) for one in others)),
                # One that is not in Bivouac cannot be looked for: nothing is said of that need.
                "needs": [[one["id"] for one in need["any"]] for need in links.get("needs", []) if all(one.get("id") in names for one in need["any"])],
            }
            found.append({"id": app["id"], "on": console, "programs": own, **{key: value for key, value in facts.items() if value}})
    before = origins(found, names)
    for one in found:
        if of := sorted(before[one["id"], one["on"]]):
            one["of"] = of
    return found


def publish(out: Path, index: dict, data: Path) -> None:
    """card/known.json, and the pictures of the icons when Pillow is there to make them: one for each console, the Switch's two together."""
    apps, folder = known(index), out / "card"
    folder.mkdir(exist_ok=True)
    pictures, sheets, done = {app["id"]: (app.get("pictures") or {}).get("icon") for app in index["apps"]}, {}, set()
    for console in ("switch", *(one for one in READ if one not in MARKED)) if Image else ():
        there = []
        for name in dict.fromkeys(app["id"] for app in apps if (app["on"] == console or console == "switch" and app["on"] in MARKED) and pictures[app["id"]] and app["id"] not in done):
            try:
                with Image.open(data / pictures[name]["file"]) as icon:
                    there.append((name, icon.convert("RGBA").resize((ICON, ICON), Image.LANCZOS)))
            except OSError:
                continue
        if not there:
            continue
        sheet = Image.new("RGBA", (ICON * ACROSS, ICON * -(-len(there) // ACROSS)))
        for at, (_, icon) in enumerate(there):
            sheet.paste(icon, (at % ACROSS * ICON, at // ACROSS * ICON))
        sheet.save(folder / f"icons-{console}.webp", quality=QUALITY, method=4)
        sheets[console] = [name for name, _ in there]
        done |= set(sheets[console])
    lists.write(folder / "known.json", {"schema": SCHEMA, "date": index.get("date"), "icons": {"side": ICON, "across": ACROSS, "sheets": sheets}, "apps": apps})


def page(catalog: dict, home: str) -> dict:
    words = {key: catalog[key] for key in WORDS}
    picks = "".join(f'<button class="button{css}" type="button" data-do="{do}" hidden>{catalog[key]}</button>'
                    for do, key, css in (("folder", "card_choose", " primary"), ("files", "card_files", "")))
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["card_title"]}</h1>\n    <p class="lede">{catalog["card_lede"]}</p>\n  </section>',
        "words": attribute(json.dumps(words, ensure_ascii=False)), "clearing": art.clearing(), "drawn": art.card(),
        "reads": attribute(catalog["card_consoles"]), "consoles": "".join(f'<li data-on="{key}">{devices.whole(key)}<span>{CONSOLES[key]}</span></li>' for key in READ),
        "tent": art.alone(), "picks": picks,
        "facts": landscape.facts((catalog[f"card_{key}"], catalog[f"card_{key}_text"]) for key in ("stays", "reads", "folders")),
        "ways": landscape.rows((catalog[f"card_{key}"], f'<p>{catalog[f"card_{key}_text"]}</p>{more}') for key, more in (
            ("phone", ""), ("copy", ""), ("tap", f'<p><a class="button" href="{home}camp/">{catalog["nav_camp"]}</a></p>'))),
        "propose": form("propose"),
    }
