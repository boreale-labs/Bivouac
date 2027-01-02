"""What a list loads when it is asked for more than its first rows (site/README.md, "Weight"):
each console's homebrews once for every language, apps/<console>/rows.json, and for each
language their summaries (texts.json) and the other words a search finds them by (found.json).
They are the site's own, not a format to read: other programs have api/1/.
"""
import gzip
import json

import quality
import sheets
import relations_page
from once import EVERY, HOME, ROOT, Words
from quality_page import stop
from site_parts import STATES, by_popularity, cover, facts_row, newest, on, order, rank, rising, said, tile

SCHEMA = 1


def write(path, document: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"schema": SCHEMA, **document}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def write_small(path, document: dict) -> None:
    """The same, compressed (<name>.json.gz): GitHub Pages serves such a file as it is, and frame.js opens it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps({"schema": SCHEMA, **document}, ensure_ascii=False, separators=(",", ":")).encode(), mtime=0))


def rivals(apps: list, console: str) -> dict:
    """{id: the homebrews of a console that cannot stay with it}: a background program of each has the same number."""
    numbers = {app["id"]: {module["id"] for file in app["files"] if file["console"] == console and file.get("inside") for module in file["inside"]["modules"]} for app in apps}
    users = {}
    for name, own in numbers.items():
        for one in own:
            users.setdefault(one, []).append(name)
    return {name: [other for other in dict.fromkeys(user for one in sorted(own) for user in users[one]) if other != name] for name, own in numbers.items()}


def english(app: dict) -> str:
    """The words a search finds it by, whatever the page's language."""
    return " ".join([app["name"], app["repository"]["name"], app["summary"], *app.get("features", []), app["category"]]).lower()


def rows(index: dict, console: str, catalog: Words) -> list:
    """Every homebrew of a console, the most popular first: its facts, then its row in two parts, its icon and the rest."""
    apps, names = on(index["apps"], console), {app["id"]: app for app in index["apps"]}
    apart, lines = rivals(apps, console), []
    for app in by_popularity(apps):
        file = newest(app, console)
        facts = {
            "id": app["id"], "name": app["name"], "repo": app["repository"]["name"], "version": file["version"], "category": app["category"], "words": english(app),
            "date": file["date"], "downloads": (app.get("life") or {}).get("downloads"), "state": STATES.get(file["status"]), "level": rank(app), "grade": quality.grade(app), "depth": order(app), "rising": rising(app),
            "reach": (app.get("touches") or {}).get("reach"), "rivals": apart[app["id"]], "asks": sheets.asks_game(app), "model": (file.get("model") or {}).get("name"), "only": (file.get("model") or {}).get("how") == "only", **relations_page.after(app, names),
        }
        lines.append({**{key: value for key, value in facts.items() if value}, "cover": cover(app), "tile": tile(app, ROOT), "row": facts_row(app, EVERY, catalog, {}, HOME, level=2, console=console)})
    return lines


def texts(index: dict, language: str, known: dict) -> dict:
    return {app["id"]: said(app, known, language) for app in index["apps"]}


def risks(index: dict, language: str, known: dict) -> dict:
    """What can happen with each homebrew that has a documented risk, and how to be safe, for the camp's page. The one read
    in a file is not there: it is the same for all, and the row says it."""
    found = {app["id"]: [[f'{said(risk, known, language, field)}{stop(language)}' for field in ("what", "protect")]
                         for risk in app.get("risks") or [] if risk["kind"] in quality.RISKS and not risk.get("read")] for app in index["apps"]}
    return {name: one for name, one in found.items() if one}


def found(index: dict, language: str, known: dict) -> dict:
    """What its features say in the language; in English, the rows have them."""
    if language == "en-US":
        return {}
    return {app["id"]: " ".join(known[one] for one in app["features"] if one in known).lower() for app in index["apps"] if app.get("features")}
