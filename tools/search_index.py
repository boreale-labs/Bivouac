"""What the search reads, once it is opened (site/assets/search.js): the facts of
every homebrew, the same in each language, and what each does in the page's own.
What a homebrew is for comes from its sheet's `purposes`; the words people ask for
each with are in site/purposes/<language>.json, so a new sheet needs none of its own.

search/index.json and search/<language>.json are the site's own, not a format to
read: other programs have api/1/ (docs/interoperability.md). An app is a list
here, not an object, and its place in both files is the same: `stamp` says that
they go together.
"""
import hashlib
import json
import re
from pathlib import Path

import devices
import formats_page
import not_listed
import quality
import site_art as art
from boreale_site import attribute, html_lang
from site_parts import CLOSEST, CONSOLES, STATES, left, on, order
from starting import STARTS

SCHEMA = 1
PURPOSES = Path(__file__).resolve().parent.parent / "site" / "purposes"
# What the search says, besides the names and the grades.
WORDS = ("find_consoles", "find_other", "find_close", "find_none", "find_order", "find_missing", "find_mean", "find_near", "find_all_needs",
         "find_move", "find_open", "find_leave", "found", "needs_title", "none_title", "s_rest", "console_all", "qual_word")

# What a homebrew changes on the console (a sheet's `touches`), where people ask for it by a word its author does not write: seek_<what>.
# Only for a tool of the console's upkeep: elsewhere it is a means, as a player that raises the clocks to play.
CHANGES = ("clocks",)


def purposes(language: str) -> dict:
    """{purpose: the words it is asked for with}: the language's, then English's, which gamers use everywhere."""
    read = lambda code: json.loads(path.read_text(encoding="utf-8")) if (path := PURPOSES / f"{code}.json").exists() else {}   # noqa: E731
    english, own = read("en-US"), {**read(CLOSEST.get(language, "")), **read(language)}
    return {key: split(", ".join(filter(None, (own.get(key), english[key])))) for key in english}


def split(words: str) -> list:
    return list(dict.fromkeys(word for one in re.split("[,、]", words) if (word := one.strip())))


def ordered(index: dict) -> list:
    return sorted(index["apps"], key=lambda app: app["name"].lower())


def stamp(apps: list) -> str:
    return hashlib.sha256("\n".join(f'{app["id"]} {app["summary"]}' for app in apps).encode()).hexdigest()[:12]


def picture(app: dict) -> str | int:
    """Its icon's address; 1 when it is where they all are, 0 when it has none."""
    icon = (app.get("pictures") or {}).get("icon")
    return 0 if not icon else 1 if icon["file"] == f'pictures/{app["id"]}/icon.webp' else icon["file"]


def facts(index: dict) -> dict:
    """Id, name, author, category, icon, the answer for each console, grade, 1 when it goes deep, what it can change (the least first), downloads, changes with words of their own,
    purposes (their places in `purposes`), 1 when nobody looks after it any more, its popularity (the sky's stars)."""
    apps = ordered(index)
    uses = sorted({one for app in apps for one in app.get("purposes") or []})
    kept = sorted({app["category"] for app in apps})
    return {"schema": SCHEMA, "stamp": stamp(apps), "out": [[one["id"], one["name"], one["author"]] for one in not_listed.load()], "consoles": {key: name for key, name in CONSOLES.items() if on(apps, key)},
            "devices": {"": devices.ALL, **{key: devices.DRAWN.get(key, devices.OTHER) for key in CONSOLES if on(apps, key)}},
            "categories": {key: art.TILES.get(key, art.TILES["system"]) for key in kept}, "purposes": uses,
            "apps": [[app["id"], app["name"], app["repository"]["name"].split("/")[0], app["category"], picture(app),
                      {file["console"]: STATES.get(file["status"], "") for file in app["files"]}, quality.grade(app), int(bool(quality.deep(app))), order(app) % 10,
                      (app.get("life") or {}).get("downloads", 0),
                      [one for one in CHANGES if app["category"] == "system" and any(change["what"] == one for change in (app.get("touches") or {}).get("changes") or [])],
                      [uses.index(one) for one in app.get("purposes") or []], int(left(app)), (app.get("popularity") or {}).get("points", 0)] for app in apps]}


def words(index: dict, language: str, catalog: dict, english: dict, known: dict, needs: tuple) -> dict:
    """What each does, in the page's language; a third item says that it is still in English."""
    apps = ordered(index)

    def told(app: dict) -> list:
        lines = [known.get(app["summary"], app["summary"]), [known.get(one, one) for one in app.get("features") or []]]
        return lines + ([1] if known and app["summary"] not in known else [])

    # The words a need is also asked with: the page's, and English's, which gamers use everywhere.
    near = lambda key: ", ".join(dict.fromkeys(one[f"{kind}_{key}"] for one in (catalog, english) for kind in ("cat", "seek") if f"{kind}_{key}" in one))   # noqa: E731
    asked = purposes(language)
    # The need a homebrew answers best is asked for in the words of the page's own button.
    for category, best in STARTS.items():
        for purpose in best if f"need_{category}" in catalog else ():
            asked[purpose] = [*asked.get(purpose, []), catalog[f"need_{category}"]]
    return {"schema": SCHEMA, "stamp": stamp(apps), "words": {key: catalog[key] for key in WORDS},
            "out": {"title": catalog["out_title"], "why": catalog["out_repo"]},
            "needs": {key: [catalog.get(f"need_{key}", ""), catalog.get(f"cat_{key}", key), near(key)]
                      for key in (*needs, *sorted({app["category"] for app in apps} - set(needs))) if any(app["category"] == key for app in apps)},
            "purposes": [asked.get(key, [key.replace("-", " ")]) for key in sorted({one for app in apps for one in app.get("purposes") or []})],
            "changes": {key: near(key) for key in CHANGES},
            "grades": [catalog[f"grade_{at}"] for at in range(quality.BEST + 1)], "deep": catalog["deep_mark"], "may": catalog["state_risk"],
            "guide": formats_page.guide(catalog), "apps": [told(app) for app in apps]}


def publish(out: Path, index: dict, catalogs: dict, known: dict, needs: tuple) -> None:
    out.mkdir(parents=True, exist_ok=True)
    write = lambda name, found: (out / f"{name}.json").write_text(json.dumps(found, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")   # noqa: E731
    write("index", facts(index))
    for language, catalog in catalogs.items():
        write(html_lang(language), words(index, language, catalog, catalogs["en-US"], known[language] if language != "en-US" else {}, needs))


_LENS = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.5 15.5 5 5"/></svg>'


def button(catalog: dict, home: str) -> str:
    """In every page's header. Without script it leads to the catalogue."""
    return (f'<a class="top-find" href="{home}apps/" aria-label="{attribute(catalog["find_all"])}" title="{attribute(catalog["find_all"])} ( / )" aria-keyshortcuts="/" '
            f'data-hint="{attribute(catalog["find_hint"])}" data-close="{attribute(catalog["s_close"])}" '
            f'data-failed="{attribute(catalog["find_failed"])}" data-retry="{attribute(catalog["find_retry"])}">{_LENS}</a>')


def into(header: str, found: str) -> str:
    """The button, first at the end of the header boreale-site draws."""
    done, times = re.subn(r'(<div class="top-end">)', lambda at: at[1] + found, header, count=1)
    if not times:
        raise ValueError("search_index: the header has no end to put the search in")
    return done
