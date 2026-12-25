"""What the search reads, once it is opened (site/assets/search.js): the facts of
every homebrew, the same in each language, and what each does in the page's own.

search/index.json and search/<language>.json are the site's own, not a format to
read: other programs have api/1/ (docs/interoperability.md). An app is a list
here, not an object, and its place in both files is the same: `stamp` says that
they go together.
"""
import hashlib
import json
import re
from pathlib import Path

import quality
import site_art as art
from boreale_site import attribute, html_lang
from site_parts import CONSOLES, STATES, on, order, rank

SCHEMA = 1
# What the search says, besides the names, the levels and the risks.
WORDS = ("find_consoles", "find_other", "find_close", "find_none", "find_order", "find_missing",
         "find_move", "find_open", "find_leave", "found", "needs_title", "none_title", "s_rest", "console_all", "qual_word")

# What a homebrew changes on the console (a sheet's `touches`), where people ask for it by a word its author does not write: seek_<what>.
# Only for a tool of the console's upkeep: elsewhere it is a means, as a player that raises the clocks to play.
CHANGES = ("clocks",)


def ordered(index: dict) -> list:
    return sorted(index["apps"], key=lambda app: app["name"].lower())


def stamp(apps: list) -> str:
    return hashlib.sha256("\n".join(f'{app["id"]} {app["summary"]}' for app in apps).encode()).hexdigest()[:12]


def documented(app: dict) -> list:
    """The kinds of risk somebody wrote about. The one read in a file goes with its console's answer."""
    kinds = {risk["kind"] for risk in app.get("risks") or [] if not risk.get("read")}
    return [kind for kind in quality.RISKS if kind in kinds]


def picture(app: dict) -> str | int:
    """Its icon's address; 1 when it is where they all are, 0 when it has none."""
    icon = (app.get("pictures") or {}).get("icon")
    return 0 if not icon else 1 if icon["file"] == f'pictures/{app["id"]}/icon.webp' else icon["file"]


def facts(index: dict) -> dict:
    """Id, name, author, category, icon, the answer for each console, level, documented risks, what it can change (the least first), downloads, changes with words of their own."""
    apps = ordered(index)
    kept = sorted({app["category"] for app in apps})
    return {"schema": SCHEMA, "stamp": stamp(apps), "consoles": {key: name for key, name in CONSOLES.items() if on(apps, key)},
            "categories": {key: art.TILES.get(key, art.TILES["system"]) for key in kept},
            "apps": [[app["id"], app["name"], app["repository"]["name"].split("/")[0], app["category"], picture(app),
                      {file["console"]: STATES.get(file["status"], "") for file in app["files"]}, rank(app), documented(app), order(app) % 10,
                      (app.get("life") or {}).get("downloads", 0),
                      [one for one in CHANGES if app["category"] == "system" and any(change["what"] == one for change in (app.get("touches") or {}).get("changes") or [])]] for app in apps]}


def words(index: dict, catalog: dict, english: dict, known: dict, needs: tuple) -> dict:
    """What each does, in the page's language; a third item says that it is still in English."""
    apps = ordered(index)

    def told(app: dict) -> list:
        lines = [known.get(app["summary"], app["summary"]), [known.get(one, one) for one in app.get("features") or []]]
        return lines + ([1] if known and app["summary"] not in known else [])

    # The words a need is also asked with: the page's, and English's, which gamers use everywhere.
    near = lambda key: ", ".join(dict.fromkeys(one[f"{kind}_{key}"] for one in (catalog, english) for kind in ("cat", "seek") if f"{kind}_{key}" in one))   # noqa: E731
    return {"schema": SCHEMA, "stamp": stamp(apps), "words": {key: catalog[key] for key in WORDS},
            "needs": {key: [catalog.get(f"need_{key}", ""), catalog.get(f"cat_{key}", key), near(key)]
                      for key in (*needs, *sorted({app["category"] for app in apps} - set(needs))) if any(app["category"] == key for app in apps)},
            "changes": {key: near(key) for key in CHANGES},
            "levels": [catalog[f"qual_{level}"] for level in quality.LEVELS],
            "risks": {**{kind: catalog[f"risk_{kind}"] for kind in quality.RISKS}, "may": catalog["state_risk"]},
            "apps": [told(app) for app in apps]}


def publish(out: Path, index: dict, catalogs: dict, known: dict, needs: tuple) -> None:
    out.mkdir(parents=True, exist_ok=True)
    write = lambda name, found: (out / f"{name}.json").write_text(json.dumps(found, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")   # noqa: E731
    write("index", facts(index))
    for language, catalog in catalogs.items():
        write(html_lang(language), words(index, catalog, catalogs["en-US"], known[language] if language != "en-US" else {}, needs))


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
