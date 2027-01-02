"""The campers: who helped build Bivouac and asked to be named (site/README.md, "Campers").

Nobody is named unless the box NAMED was ticked on the contribution itself: an issue made with the form to
propose or correct, an answer of "Works for me", or a merged pull request. An issue made with the form
unname.yml takes its account off, for everything opened before it. A homebrew's author is not thanked for
their own: their sheet already says who they are. Names come in alphabetical order, with no count of points.

.github/workflows/works.yml adds them to works.json (`campers`), which the browser reads: the campers page
(site/assets/campers.js) and each sheet (site/assets/works.js).

Usage: tools/campers.py <works.json> --index index.json
(GITHUB_TOKEN must read this repository's issues and pull requests)
"""
import argparse
import json
import re
from pathlib import Path

import github
import issues

NAMED = re.compile(r"(?m)^\s*- \[[xX]\] Name me on Bivouac")       # the forms' and the PR template's box
LEAVE = "unname"                                                   # the label of unname.yml
LOGIN = re.compile(r"[A-Za-z0-9-]{3,39}")
ARRIVED = 12                # of the sheets that came thanks to someone, the last ones kept
KINDS = ("tested", "proposed", "corrected", "collections")
TRANSLATIONS = ("site/summaries/", "site/i18n/", "site/purposes/")
SHEET = re.compile(r"apps/[\w/-]+/([a-z0-9-]+)\.json")
COLLECTION = re.compile(r"collections/([a-z0-9-]+)\.json")


def owner(app: dict) -> str:
    """Who owns the repository the sheet is read from: the homebrew's author, as GitHub knows them."""
    return app["repository"]["name"].split("/")[0]


def authors(app: dict) -> list:
    """The accounts shown as the homebrew's authors, in lower case: the repository's owner, those its sheet names beside
    them with the project's own words (`authors`) and, for an organisation, which answers nothing itself, the accounts
    its programs name as their author. Someone who only contributed is none of these."""
    found = [owner(app), *(one["login"] for one in app.get("authors", []))]
    if (app.get("owner") or {}).get("kind") == "organisation":
        signed = [(program.get("said") or {}).get("author") or "" for file in app["files"] for program in file.get("programs") or []]
        found += [name.strip() for line in signed for name in re.split(r"[,&/]| and ", line) if LOGIN.fullmatch(name.strip())]
    return sorted({name.lower() for name in found})


def named(body: str | None) -> bool:
    return bool(NAMED.search((body or "").replace("\r\n", "\n")))


def gather(entries: list, apps: dict, reports: dict, files, collections: dict, arrived: list | None = None) -> list:
    """[{login, tested?, proposed?, corrected?, collections?, translated?}], by login. `entries` is the issues and
    pull requests as GitHub lists them, `apps` {id: its entry of index.json}, `reports` works.json's `sheets`,
    `files` gives a pull request's files by its number, `collections` is {id: its title}. `arrived` receives
    {sheet, login, at} for each sheet that came thanks to one of them, `at` being when its request was done."""
    entries = sorted(entries, key=lambda one: one.get("created_at") or "")
    left = {one["user"]["login"].lower(): one["created_at"] for one in entries
            if one.get("user") and any(label["name"] == LEAVE for label in one.get("labels", []))}
    found = {}

    def add(login: str, at: str, kind: str, name: str = "", done: str | None = None) -> None:
        low = login.lower()
        if at <= left.get(low, "") or (name in apps and low in authors(apps[name])):
            return
        one = found.setdefault(low, {"login": login})
        if kind == "translated":
            one[kind] = True
        elif name in (collections if kind == "collections" else apps):
            one.setdefault(kind, set()).add(name)
            if done and kind == "proposed" and arrived is not None:
                arrived.append({"sheet": name, "login": login, "at": done})

    for name, answers in reports.items():
        for answer in answers:
            if answer.get("named"):
                add(answer["author"], answer["at"], "tested", name)
    known = [app for app in apps.values() if app.get("repository")]
    for one in entries:
        user = one.get("user") or {}
        if user.get("type") == "Bot" or not user.get("login") or not named(one.get("body")):
            continue
        login, at = user["login"], one["created_at"]
        if "pull_request" in one:
            if not one["pull_request"].get("merged_at"):
                continue
            for file in files(one["number"]):
                path, new = file["filename"], file["status"] == "added"
                if sheet := SHEET.fullmatch(path):
                    add(login, at, "proposed" if new else "corrected", sheet[1], one["pull_request"]["merged_at"])
                elif collection := COLLECTION.fullmatch(path):
                    add(login, at, "collections", collection[1])
                elif path.startswith(TRANSLATIONS):
                    add(login, at, "translated")
            continue
        labels = {label["name"] for label in one.get("labels", [])}
        said = issues.answers(one.get("body"))
        if "proposal" in labels:
            repository = (issues.repository_of(said.get(issues.REPOSITORY, "")) or "").lower()
            for app in known:
                if app["repository"]["name"].lower() == repository:
                    done = one.get("closed_at") if one.get("state_reason") == "completed" else None
                    add(login, at, "proposed", app["id"], done)
        elif "correction" in labels and one.get("state_reason") == "completed":
            if app := issues.sheet_of(said.get(issues.HOMEBREW, ""), known):
                add(login, at, "corrected", app["id"])
    people = [{key: sorted(value) if key in KINDS else value for key, value in one.items()} for one in found.values() if len(one) > 1]
    return sorted(people, key=lambda one: one["login"].lower())


def listed(path: str, ask=github.ask) -> list:
    """Every page of a list of this repository."""
    found, page = [], 1
    while True:
        batch = ask(f"{github.API}/repos/{github.PROJECT}/{path}{'&' if '?' in path else '?'}per_page=100&page={page}")
        found += batch
        if len(batch) < 100:
            return found
        page += 1


def titles(root: Path = Path("collections")) -> dict:
    return {path.stem: json.loads(path.read_text(encoding="utf-8"))["title"] for path in sorted(root.glob("*.json"))}


def main() -> None:
    parser = argparse.ArgumentParser(usage=__doc__)
    parser.add_argument("works")
    parser.add_argument("--index", required=True)
    options = parser.parse_args()
    held = json.loads(Path(options.works).read_text(encoding="utf-8"))
    index = json.loads(Path(options.index).read_text(encoding="utf-8"))
    if held.get("schema") != 1:
        print("campers: the file there is newer, left as it is")
        return
    apps = {one["id"]: one for one in [*index.get("archived", []), *index.get("apps", [])] if "files" in one}
    chosen = titles()
    arrived = []
    people = gather(listed("issues?state=all"), apps, held.get("sheets", {}), lambda number: listed(f"pulls/{number}/files"), chosen, arrived)
    held["campers"] = people
    held["arrived"] = sorted(arrived, key=lambda one: one["at"], reverse=True)[:ARRIVED]
    held["collections"] = {name: chosen[name] for one in people for name in one.get("collections", [])}
    Path(options.works).write_text(json.dumps(held, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
    print(f"campers: {len(people)}")


if __name__ == "__main__":
    main()
