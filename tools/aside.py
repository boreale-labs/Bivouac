"""What stands beside the catalogue (docs/format.md): the companions, programs that serve a
console without running on it, and the lab, projects their author has not finished. The
Steam Deck's plugins (Decky Loader) are companions too: it is no console of the catalogue.

Their sheets are in companions/ (the Steam Deck's in companions/deck/) and lab/, never in apps/: no list, count, search or
comparison of homebrew holds them, and no app is offered to install them (own_source.py).
"""
import json
import re
from fnmatch import fnmatchcase
from pathlib import Path

import sheets

PARTS = ("companions", "lab")
DECK = "deck"           # the Steam Deck: what its plugins serve, where they run, and the folder of their sheets
# Where a companion runs. A board is a card of one's own: an ESP32, a Pico, an Arduino.
SYSTEMS = ("windows", "macos", "linux", "android", "ios", "web", "board", DECK)
FOR = {"companions": (*sheets.CONSOLES, DECK), "lab": sheets.CONSOLES}
COMMON = {"schema", "id", "name", "summary", "repository", "reviewed"}
REQUIRED = {"companions": COMMON | {"serves", "files"}, "lab": COMMON | {"consoles", "missing", "quote", "source"}}
FIELDS = {"companions": REQUIRED["companions"] | {"needs", "know", "features", "docs", "goes_with", "warns", "category", "root", "store"}, "lab": REQUIRED["lab"] | {"works", "know", "warns", "category"}}
LINES = {"features": 5, "works": 5, "missing": 5}      # at most, each a text to translate
QUOTE = 200
RELEASES, BATCH = 10, 10        # what is asked of each repository at GitHub, and how many of them at once


def load(part: str, root: Path = sheets.ROOT) -> list[dict]:
    """The sheets of a part, by id. One of a newer schema counts as absent."""
    found = [json.loads(path.read_text(encoding="utf-8")) for path in sorted((root / part).rglob("*.json"))]
    return [sheet for sheet in found if sheet.get("schema") == sheets.SCHEMA]


def told(sheet: dict) -> list[str]:
    """Its texts, which are translated in site/summaries/."""
    return [sheet[field] for field in ("summary", "needs", "know") if sheet.get(field)] + [line for field in LINES for line in sheet.get(field, [])]


def problems(part: str, name: str, sheet: object) -> list[str]:
    """What is wrong with a sheet, in words."""
    if not isinstance(sheet, dict):
        return ["is not an object"]
    wrong = [f"misses `{field}`" for field in sorted(REQUIRED[part] - set(sheet))] + [f"has an unknown field `{field}`" for field in sorted(set(sheet) - FIELDS[part])]
    if wrong:
        return wrong
    if sheet["schema"] != sheets.SCHEMA:
        wrong.append(f"`schema` must be {sheets.SCHEMA}")
    if sheet["id"] != name or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", str(sheet["id"])):
        wrong.append("`id` must be the file's name, in lowercase letters, digits and hyphens")
    for field, most in (("name", sheets.SUMMARY), ("summary", sheets.SUMMARY), ("needs", sheets.SUMMARY), ("know", sheets.KNOW), ("quote", QUOTE)):
        if field in sheet and not line(sheet[field], most):
            wrong.append(f"`{field}` must be a text of {most} characters at most, without an e-mail address")
    if str(sheet["summary"]).endswith("."):
        wrong.append("`summary` is a line, without a full stop")
    for field, most in LINES.items():
        if field in sheet and not (isinstance(sheet[field], list) and 0 < len(sheet[field]) <= most and all(line(one, sheets.FEATURE) and not one.endswith(".") for one in sheet[field])):
            wrong.append(f"`{field}` holds one to {most} lines of {sheets.FEATURE} characters at most, without a full stop")
    if not re.fullmatch(r"20\d\d-[01]\d-[0-3]\d", str(sheet["reviewed"])):
        wrong.append("`reviewed` must be a day, YYYY-MM-DD")
    repository = sheet["repository"]
    if not isinstance(repository, dict) or set(repository) != {"id", "name"} or type(repository["id"]) is not int or not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", str(repository["name"])):
        wrong.append("`repository` must be {id, name}: GitHub's number and owner/name")
    for field in ("serves", "consoles"):
        if field in sheet and (not isinstance(sheet[field], list) or not sheet[field] or len(set(map(str, sheet[field]))) != len(sheet[field]) or set(map(str, sheet[field])) - set(FOR[part])):
            wrong.append(f"`{field}` is a list of {', '.join(FOR[part])}")
    for field in ("docs", "source"):
        if field in sheet and not re.fullmatch(r"https://github\.com/[^\s\"<>]+", str(sheet[field])):
            wrong.append(f"`{field}` is an address on GitHub")
    if part == "companions":
        wrong += plugin(sheet)
    if "goes_with" in sheet and (not isinstance(sheet["goes_with"], list) or not all(isinstance(one, str) for one in sheet["goes_with"])):
        wrong.append("`goes_with` is a list of ids of homebrews")
    if "warns" in sheet and not sheets.warned(sheet["warns"]):
        wrong.append(f"`warns` is a list of {', '.join(sheets.WARNS)}, each once")
    if "category" in sheet and sheet["category"] not in sheets.CATEGORIES:
        wrong.append(f"`category` is one of {', '.join(sheets.CATEGORIES)}")
    if part == "companions" and (not isinstance(sheet["files"], list) or not sheet["files"] or not all(good(file) for file in sheet["files"])):
        wrong.append(f"`files` is a list of {{runs_on, file}}: `runs_on` is {', '.join(SYSTEMS)}; `file`, a pattern, is left out when no file is published")
    return wrong


def plugin(sheet: dict) -> list[str]:
    """What is wrong with what only a plugin of the Steam Deck says: what it is for, its rights and where it is installed from."""
    if not isinstance(sheet["serves"], list) or DECK not in sheet["serves"]:
        return [f"`{field}` is for the Steam Deck's plugins" for field in ("root", "store") if field in sheet]
    wrong = [f"`{field}` is `true`, or is left out" for field in ("root", "store") if sheet.get(field, True) is not True]
    if sheet["serves"] != [DECK]:
        wrong.append(f"`serves` names `{DECK}` alone")
    if "category" not in sheet:
        wrong.append("`category` is needed: its page is made by it")
    return wrong


def line(value: object, most: int) -> bool:
    return isinstance(value, str) and bool(value.strip()) and value == value.strip() and len(value) <= most and not sheets.ADDRESS.search(value)


def good(file: object) -> bool:
    return isinstance(file, dict) and {"runs_on"} <= set(file) <= {"runs_on", "file"} and file["runs_on"] in SYSTEMS and isinstance(file.get("file", ""), str)


def check(repositories: dict, homebrews: set, root: Path = sheets.ROOT) -> list[str]:
    """What is wrong in both folders. `repositories` are those that have a sheet, by number: the ones read here are added."""
    wrong, refused, ids = [], sheets.withdrawn(), set()
    for part in PARTS:
        for path in sorted(path for path in (root / part).rglob("*") if path.is_file()):
            name = path.relative_to(root)
            try:
                text = path.read_text(encoding="utf-8")
                sheet = json.loads(text)
            except ValueError as error:
                wrong.append(f"{name}: {error}")
                continue
            found = problems(part, path.stem, sheet)
            if not found:
                number = sheet["repository"]["id"]
                if path.parent != (home := root / part / DECK if DECK in sheet.get("serves", []) else root / part):
                    found.append(f"goes in {home.relative_to(root)}/")
                if (part, path.stem) in ids:
                    found.append("has the id of another sheet")
                ids.add((part, path.stem))
                if text != json.dumps(sheet, indent=2, ensure_ascii=False) + "\n":
                    found.append("is not written as `json.dumps(indent=2)` writes it")
                if number in refused:
                    found.append("its author asked to be left out (withdrawn.json)")
                if number in repositories:
                    found.append(f"is the same repository as {repositories[number]}")
                repositories[number] = str(name)
                found += [f"goes with {one}, which has no sheet" for one in sheet.get("goes_with", []) if one not in homebrews]
            wrong += [f"{name}: {problem}" for problem in found]
    return wrong


# ---- What the daily run reads.

def published(repository: dict, pattern: str = "*") -> dict | None:
    """The newest release with a file of that name; a pre-release only when no other has one."""
    for early in (False, True):
        for release in repository["releases"]["nodes"]:
            if release["isDraft"] or release["isPrerelease"] != early:
                continue
            for asset in release["releaseAssets"]["nodes"]:
                if fnmatchcase(asset["name"], pattern):
                    digest = asset.get("digest") or ""
                    return {"name": asset["name"], "url": asset["downloadUrl"], "page": release["url"], "version": release["tagName"], "date": release["publishedAt"][:10],
                            "prerelease": early, "size": asset["size"], "sha256": digest.removeprefix("sha256:") if digest.startswith("sha256:") else None}
    return None


def facts(part: str, sheet: dict, repository: dict) -> tuple[dict, list[str]]:
    """What the index says of it, and what a person should look at. No file is opened."""
    said = {key: value for key, value in sheet.items() if key not in ("schema", "files", "repository")}
    one = {**said, "repository": {**sheet["repository"], "url": repository["url"], "license": (repository["licenseInfo"] or {}).get("spdxId"),
                                  "stars": repository["stargazerCount"], "pushed": repository["pushedAt"][:10], "archived": repository["isArchived"]}}
    wrong = []
    if part == "companions":
        one["files"] = []
        for file in sheet["files"]:
            found = published(repository, file["file"]) if "file" in file else None
            if "file" in file and not found:
                wrong.append(f"no release has a file `{file['file']}`")
            one["files"].append({"runs_on": file["runs_on"], **(found or {})})
    elif (found := published(repository)) and not found["prerelease"]:
        one["released"] = {key: found[key] for key in ("version", "date", "page")}
        if found["date"] > sheet["reviewed"]:
            wrong.append(f"published {found['version']} since its sheet was read: is it ready for the catalogue?")
    return one, wrong


def collect(ask, last: dict, refused: set, root: Path = sheets.ROOT, due=lambda wanted, had: wanted, gone=lambda sheet: True) -> tuple[dict, list[dict], list[dict], list[dict]]:
    """({part: its projects}, the problems met, the sheets asked for, those GitHub answered for). `ask` is collect.repositories; `last` is
    the last run's index: what GitHub did not say is kept from it. `due(sheets, those the last run had)` picks the sheets to ask
    for: the others keep their facts. `gone(sheet)` asks a second time before one the last run had is hidden. Out of here, in what comes back as in what `due` is given, a sheet's id is `part/id`."""
    wanted = {f"{part}/{sheet['id']}": (part, sheet) for part in PARTS for sheet in load(part, root) if sheet["repository"]["id"] not in refused}
    before = {f"{part}/{one['id']}": one for part in PARTS for one in last.get(part, [])}
    asked = due([{**sheet, "id": name} for name, (_, sheet) in wanted.items()], before)
    answers, now = ask([sheet["repository"]["name"] for sheet in asked]), {sheet["id"] for sheet in asked}
    index, wrong, read = {part: [] for part in PARTS}, [], set()
    for name, (part, sheet) in wanted.items():
        kept, met = before.get(name), []
        if name in now:
            place = sheet["repository"]["name"]
            repository = answers.get(place)
            if place not in answers:
                pass                                    # Not answered: it keeps its facts, and is asked for by the next run.
            elif not repository or repository["databaseId"] != sheet["repository"]["id"] or repository["nameWithOwner"].lower() != place.lower():
                if kept and not gone(sheet):
                    pass                                # An answer GitHub could not finish: the same.
                else:
                    kept, met = None, ["its repository is gone, or has another name or owner"]
            else:
                kept, met = facts(part, sheet, repository)
                read.add(name)
        if kept:
            index[part].append(kept)
        wrong += [{"id": name, "problem": problem, "shown": bool(kept)} for problem in met]
    return index, wrong, asked, [sheet for sheet in asked if sheet["id"] in read]
