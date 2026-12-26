#!/usr/bin/env python3
"""The facts of every homebrew of apps/, read at their source: the repository
and its releases from GitHub, then each release file, downloaded and read
(tools/programs.py), never run nor kept.

    tools/collect.py <out-dir> [--last <data-dir>] [--captures <dir>] [--only <id> ...]

Writes index.json, report.json, history.json, README.md and pictures/
(docs/format.md; the pictures need Pillow), and new.md: the
problems the last run did not have, for tools/alert.sh. --last is the data
branch: a file it already describes, unchanged on GitHub, is not downloaded
again. --captures is the captures branch (tools/capture.py). Needs GITHUB_TOKEN (public access is enough).

Exits 1 when a sheet asked for with --only has a problem, or when so many
sheets failed that the source, not they, is at fault: nothing is written then.
"""
import argparse
import datetime
import hashlib
import json
import re
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from fnmatch import fnmatchcase
from pathlib import Path
from urllib.parse import quote

import aside
import atlas
import cards
import content
import handheld
import issues
import journal
import life
import notes
import own_source
import pictures
import playstation
import popularity
import programs
import ps3
import psp
import quality
import relations
import sheets
import table
import television
import threads
import vita
import wii
import xbox
from github import API, ask, room

SCHEMA = 1
READER = 1                          # raised when more is read of a file: each is then opened again
BATCH = 5                           # repositories in one request: with more, GitHub leaves files out ("Resource limits for this query exceeded")
RELEASES = 20                       # the last ones looked at, to find a file for each console
LARGEST = 400 * 1024 * 1024         # a release file larger than this is not downloaded
VERSIONS = 5                        # the last ones named, for each console
LIVES = 200                         # repositories whose life is asked for in one run (life.py)
FRESH = 3                           # days before it is asked for again
FILLING = 12 * 60                   # seconds a run gives to the files read before `known_by` was (fill())
REREAD = (120, 300)                    # seconds waited before each new reading of the sheets that failed in a pull request
FEW = 30                               # above so many that failed, the fault is elsewhere: they are not read again
SLICE = 100                         # sheets whose repositories are asked for before the clock is looked at
SHEETS = 1500                       # the most a run reads: with their lives, some 560 of the thousand points GitHub gives in an hour
AGED = 20                           # hours after which one is read again by the day's runs
SECONDS = 35 * 60                   # after which a run stops reading and writes what it has (daily.yml is stopped at 60 minutes)
KEEP = 0.7                          # the share of sheets that must be read for a run to count
UNMARKED = ("bin", "data", "flash")  # the kinds nothing in a file tells: the sheet says so
UP_TO_DATE, MAY_CRASH, NOT_VERIFIABLE = "up-to-date", "may-crash", "not-verifiable"

QUERY = """r%d:repository(owner:%s,name:%s){databaseId nameWithOwner owner{__typename login ... on User{databaseId} ... on Organization{databaseId}} url isArchived pushedAt stargazerCount
licenseInfo{spdxId} releases(first:%d,orderBy:{field:CREATED_AT,direction:DESC}){nodes{tagName url publishedAt
isPrerelease isDraft description releaseAssets(first:60){nodes{name size downloadUrl digest updatedAt downloadCount}}}}}"""


class Problem(Exception):
    """A homebrew whose facts cannot be read; `gone` when its sheet needs a person."""

    def __init__(self, text: str, gone: bool = False):
        super().__init__(text)
        self.gone = gone


def holes(repository: dict) -> bool:
    """Whether GitHub answered null for one of its releases or files, as it does in an answer it could not finish."""
    releases = repository["releases"]["nodes"]
    return None in releases or any(None in release["releaseAssets"]["nodes"] for release in releases if "releaseAssets" in release)


def without_holes(repository: dict) -> dict:
    releases = [{**release, "releaseAssets": {**release["releaseAssets"], "nodes": [asset for asset in release["releaseAssets"]["nodes"] if asset]}}
                if "releaseAssets" in release else release for release in repository["releases"]["nodes"] if release]
    return {**repository, "releases": {**repository["releases"], "nodes": releases}}


def repositories(names: list[str], what: str = QUERY, releases: int = RELEASES, size: int = BATCH) -> dict[str, dict | None]:
    """GitHub's facts on each repository; None for one that is gone. One answered with a hole is asked for again, alone, so that
    its newest file is not missed; what is still null then is what GitHub cannot show."""
    found = {}
    for start in range(0, len(names), size):
        batch = names[start:start + size]
        query = "{" + " ".join(what % (i, *map(json.dumps, name.split("/")), releases) for i, name in enumerate(batch)) + "}"
        answer = ask(f"{API}/graphql", {"query": query})
        missing = {str(error.get("path", [""])[0]) for error in answer.get("errors", []) if error.get("type") == "NOT_FOUND"}
        for i, name in enumerate(batch):
            repository = (answer.get("data") or {}).get(f"r{i}")
            if repository and holes(repository):
                if len(batch) > 1:
                    found |= repositories([name], what, releases, size)
                    continue
                repository = without_holes(repository)
            if repository or f"r{i}" in missing:
                found[name] = repository
    return found


def pick(releases: list[dict], pattern: str) -> tuple[dict, dict]:
    """The newest release with a file of that name, and the file. A
    pre-release only counts when no other release has one."""
    for early in (False, True):
        for release in releases:
            if release["isDraft"] or release["isPrerelease"] != early:
                continue
            for asset in release["releaseAssets"]["nodes"]:
                if fnmatchcase(asset["name"], pattern):
                    return release, asset
    raise Problem(f"no release has a file `{pattern}`")


def versions(releases: list[dict], pattern: str) -> list[dict]:
    """The last releases that have a file of that name, newest first."""
    found = [release for release in releases if not release["isDraft"]
             and any(fnmatchcase(asset["name"], pattern) for asset in release["releaseAssets"]["nodes"])]
    return [{"version": release["tagName"], "date": release["publishedAt"][:10], "prerelease": release["isPrerelease"],
             "page": release["url"]} for release in found[:VERSIONS]]


def newest(repository: dict) -> str:
    """When the last of its release files was sent; empty without any."""
    return max((asset["updatedAt"] for release in repository["releases"]["nodes"] for asset in release["releaseAssets"]["nodes"]), default="")


def download(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "bivouac"})
    for left in (1, 0):
        try:
            with urllib.request.urlopen(request, timeout=120) as answer:
                data = answer.read(LARGEST + 1)
            if len(data) > LARGEST:
                raise Problem("a file is too large to be read")
            return data
        except OSError as error:
            if not left:
                raise Problem(f"a file could not be downloaded ({error})") from None
            time.sleep(10)
    raise AssertionError


def attested(repository: str, digest: str) -> bool | None:
    """Whether GitHub holds a build attestation for the file; None when it did not say, or was not asked."""
    if not room():
        return None
    try:
        return bool(ask(f"{API}/repos/{repository}/attestations/sha256:{digest}", tries=1).get("attestations"))
    except urllib.error.HTTPError as error:
        return False if error.code == 404 else None
    except (OSError, ValueError):
        return None


def by_workflow(repository: str, tag: str, name: str) -> bool | None:
    """Whether GitHub's own machines sent the file, not a person; None when GitHub did not say, or was not asked."""
    if not room():
        return None
    try:
        assets = ask(f"{API}/repos/{repository}/releases/tags/{quote(tag, safe='')}", tries=1)["assets"]
        return next((asset["uploader"]["login"] == "github-actions[bot]" for asset in assets if asset["name"] == name), None)
    except (OSError, ValueError, KeyError, TypeError):
        return None


def unsaid(sheet: dict) -> list[str]:
    """The risks, relations, co-authors and threads no longer written where they were read: a person looks again at whether they still stand."""
    gone, pages = [], {}

    def page(repository: str, path: str) -> str | None:
        address = f"https://raw.githubusercontent.com/{repository}/HEAD/{path}"
        if address not in pages:
            try:
                pages[address] = download(address).decode("utf-8", "replace")
            except Problem as problem:
                pages[address] = "" if "404" in str(problem) else None
        return pages[address]

    written = [(f"the {risk['kind']} risk", risk) for risk in sheet.get("risks", [])]
    written += [(f"the relation `{one['kind']}`", one) for one in sheet.get("relations", [])] + [(f"the co-author {one['login']}", one) for one in sheet.get("authors", [])]
    for what, one in written:
        found = re.fullmatch(r"https://github\.com/([^/]+/[^/]+)/blob/[0-9a-f]{40}/([^?#]+)(\?plain=1)?(#.*)?", one["source"])
        if not found:
            continue
        now = page(found[1], found[2])
        if now is None:                             # Not read today: nothing to conclude.
            continue
        flat = lambda words: " ".join(re.sub(r"[*_`>]", "", words).split()).lower()   # noqa: E731
        if flat(one["quote"]) not in flat(now) and what not in gone:
            gone.append(what)
    return gone + threads.unnamed(sheet, page)


def status(found: list[dict]) -> str:
    """One program without the mark is enough to crash; all must have it to be up to date."""
    marks = {program["mark"] for program in found}
    if programs.OLD in marks:
        return MAY_CRASH
    return UP_TO_DATE if marks == {programs.CURRENT} else NOT_VERIFIABLE


def opener(entry: dict, name: str):
    """What tells the kind of a file for a device other than a Switch, and its icon."""
    for reader in (handheld, ps3, psp, wii):                       # these look, in an archive, for the program the sheet names
        if entry["console"] in reader.CONSOLES:
            return lambda data: reader.read(data, entry["kind"])
    if entry["console"] in vita.CONSOLES:
        return lambda data: vita.read(data, name)
    if entry["console"] in xbox.CONSOLES:
        return lambda data: xbox.read(data, entry["console"], entry["kind"])
    return television.read if entry["console"] in television.CONSOLES else playstation.read


def station(entry: dict, repository: dict, asset: dict, published: str | None, icons: list[bytes]) -> dict:
    """What is read in a file for a device other than a Switch. The mark that tells a Switch homebrew that may crash has no
    equal there: no status. A file too large to be downloaded has the SHA-256 GitHub gives, and is not opened."""
    digest, opened, known = published, asset["size"] <= LARGEST, {}
    if opened:
        data = download(asset["downloadUrl"])
        digest = hashlib.sha256(data).hexdigest()
        if published and published != digest:
            raise Problem(f"`{asset['name']}` is not the file GitHub published (its SHA-256 differs)")
        kind, icon = opener(entry, asset["name"])(data)
        if kind and kind != entry["kind"] and entry["kind"] not in UNMARKED:
            raise Problem(f"`{asset['name']}` is not the kind of file the sheet says ({kind})")
        if not kind and entry["kind"] not in UNMARKED:
            raise Problem(f"`{asset['name']}` is not the kind of file the sheet says")
        if icon:
            icons.append(icon)
        if entry["console"] in cards.CONSOLES:
            known = {"known_by": cards.read(entry["console"], asset["name"], data)}
    elif not published:
        raise Problem("a file is too large to be read, and GitHub gives no SHA-256 for it")
    return {"sha256": digest, "digest_published": bool(published), "attested": attested(repository["nameWithOwner"], digest),
            "wanted": None, "status": None, "programs": [], "inside": None, "opened": opened, "reader": READER, **known}


def look(entry: dict, repository: dict, before: dict | None, icons: list[bytes]) -> dict:
    """The facts of one release file. The icon it carries goes to `icons`, when it had to be opened."""
    release, asset = pick(repository["releases"]["nodes"], entry["file"])
    written = notes.blocks(release.get("description"))
    published = (asset["digest"] or "").removeprefix("sha256:") or None
    facts = {"console": entry["console"], "kind": entry.get("kind"), "firmware": entry.get("firmware"), "install": entry.get("install"), "version": release["tagName"], "date": release["publishedAt"][:10],
             "prerelease": release["isPrerelease"], "page": release["url"], "name": asset["name"],
             "url": asset["downloadUrl"], "size": asset["size"], "updated": asset["updatedAt"],
             "described": bool((release.get("description") or "").strip()), "notes": notes.plain(written), "notes_blocks": written,
             "versions": versions(repository["releases"]["nodes"], entry["file"]), **({"model": entry["model"]} if "model" in entry else {})}
    same = ("url", "size", "updated")
    if before and before.get("reader") == READER and before.get("wanted") == entry.get("programs") and all(before.get(key) == facts[key] for key in same):
        known, proof = before.get("by_workflow"), before.get("attested")         # None: GitHub did not say, it is asked again.
        return {**{key: value for key, value in before.items() if key != "model"}, **facts, "attested": attested(repository["nameWithOwner"], before["sha256"]) if proof is None else proof,
                "by_workflow": by_workflow(repository["nameWithOwner"], release["tagName"], asset["name"]) if known is None else known}
    facts["by_workflow"] = by_workflow(repository["nameWithOwner"], release["tagName"], asset["name"])
    if entry["console"] in handheld.CONSOLES + playstation.CONSOLES + ps3.CONSOLES + psp.CONSOLES + vita.CONSOLES + television.CONSOLES + wii.CONSOLES + xbox.CONSOLES:
        return {**facts, **station(entry, repository, asset, published, icons)}
    if asset["size"] > LARGEST:       # Its mark is not read: whether it may crash is not known.
        if not published:
            raise Problem("a file is too large to be read, and GitHub gives no SHA-256 for it")
        return {**facts, "sha256": published, "digest_published": True, "attested": attested(repository["nameWithOwner"], published),
                "wanted": entry.get("programs"), "status": NOT_VERIFIABLE, "programs": [], "inside": None, "opened": False, "reader": READER}
    data = download(asset["downloadUrl"])
    digest = hashlib.sha256(data).hexdigest()
    if published and published != digest:
        raise Problem(f"`{asset['name']}` is not the file GitHub published (its SHA-256 differs)")
    try:
        inside = programs.inside(asset["name"], data)
    except programs.Unreadable:
        inside = {}
    wanted = entry.get("programs")
    found = [{"path": path, **programs.read(program), **content.named(program)} for path, program in sorted(inside.items())
             if not wanted or fnmatchcase(path, wanted)]
    if wanted and inside and not found:
        raise Problem(f"`{asset['name']}` has no program `{wanted}`")
    for program in found:
        if program["switch2"] is not None and program["switch2"] != (entry["console"] == "switch2"):
            raise Problem(f"`{program['path']}` is not built for the console the sheet says")
    held, icon = content.inside(asset["name"], data, {path: program for path, program in inside.items() if not wanted or fnmatchcase(path, wanted)})
    if icon:
        icons.append(icon)
    return {**facts, "sha256": digest, "digest_published": bool(published),
            "attested": attested(repository["nameWithOwner"], digest), "wanted": wanted,
            "status": status(found), "programs": found, "inside": held, "reader": READER}


def fill(found: list[dict], seconds: float) -> int:
    """Opens again the files read before `known_by` was, the lightest first, until the time is spent: how many are left.
    It only downloads them: GitHub is asked nothing, so its allowance is left alone. To be removed once every file has it."""
    began, some = time.monotonic(), [file for one in found for file in one["files"] if file["console"] in cards.CONSOLES and file["opened"] and "known_by" not in file]

    def again(file: dict) -> bool:
        if time.monotonic() - began > seconds:
            return False
        try:
            data = download(file["url"])
        except Problem:                                 # Tried again by the next run.
            return False
        if hashlib.sha256(data).hexdigest() != file["sha256"]:
            return False
        file["known_by"] = cards.read(file["console"], file["name"], data)
        return True

    with ThreadPoolExecutor(4) as several:
        return len(some) - sum(several.map(again, sorted(some, key=lambda file: file["size"])))


def app(sheet: dict, repository: dict | None, before: dict | None, icons: list[bytes] | None = None) -> dict:
    """What the index says of one homebrew. The icons its files carry are added to `icons`."""
    if not repository:
        raise Problem("its repository is gone", gone=True)
    known = sheet["repository"]
    if repository["databaseId"] != known["id"]:
        raise Problem("another repository took its name", gone=True)
    if repository["nameWithOwner"].lower() != known["name"].lower():
        raise Problem(f"its repository is now {repository['nameWithOwner']}", gone=True)
    last = {entry["console"]: entry for entry in (before or {}).get("files", [])}
    licence = (repository["licenseInfo"] or {}).get("spdxId")
    kept = {key: sheet[key] for key in sheets.SHOWN if key in sheet}
    icons = icons if icons is not None else []
    owner = repository.get("owner")
    kept |= {"owner": {"id": owner["databaseId"], "login": owner["login"], "kind": "organisation" if owner["__typename"] == "Organization" else "person"}} if owner else {}
    return {**kept, "repository": {
        "id": known["id"], "name": repository["nameWithOwner"], "url": repository["url"],
        "archived": repository["isArchived"], "pushed": repository["pushedAt"][:10],
        "stars": repository["stargazerCount"], "license": "other" if licence == "NOASSERTION" else licence,
    }, "files": [look(entry, repository, last.get(entry["console"]), icons) for entry in sheet["files"]]}


def enrich(sheet: dict, one: dict, icon: bytes | None, lives: dict, before: dict | None, out: Path | None, last: Path | None,
           shown: dict | None = None, own: dict | None = None) -> None:
    """The repository's life and the pictures. What could not be read today stays as the last run had it, or is left out."""
    name, old = sheet["repository"]["name"], before or {}
    if name in lives:
        today = datetime.datetime.now(datetime.UTC).date()
        one["life"] = {"read": f"{today}", **life.life(lives[name], [entry["file"] for entry in sheet["files"]], today)}
        if one["life"]["people"] is None:
            one["life"]["people"] = old.get("life", {}).get("people")
    elif "life" in old:
        one["life"] = old["life"]
    if out:
        commit = ((lives.get(name, {}).get("defaultBranchRef") or {}).get("target") or {}).get("oid")
        if made := pictures.make(sheet, one, icon, commit, out, last, old.get("pictures"), shown, own):
            one["pictures"] = made
        else:
            one.pop("pictures", None)
    written(sheet, one)


def written(sheet: dict, one: dict) -> None:
    """Once all the rest is known: what a person wrote is the sheet's of today, even when the last run's facts are kept."""
    one.pop("touches", None)
    one |= {"touches": sheet["touches"]} if "touches" in sheet else {}
    for field in ("purposes", "authors", "threads"):
        one.pop(field, None)
        one |= {field: sheet[field]} if field in sheet else {}
    quality.add(one, sheet, datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d"))


def previous(folder: Path | None, name: str = "index.json", field: str = "apps") -> dict[str, dict]:
    """The last run's homebrews (or problems), by id; none when its schema is another."""
    try:
        data = json.loads((folder / name).read_text(encoding="utf-8")) if folder else {}
    except (OSError, ValueError):
        return {}
    return {entry["id"]: entry for entry in data[field]} if data.get("schema") == SCHEMA else {}


def whole(folder: Path | None) -> dict:
    """The last run's index; empty when there is none of this schema."""
    try:
        data = json.loads((folder / "index.json").read_text(encoding="utf-8")) if folder else {}
    except (OSError, ValueError):
        return {}
    return data if data.get("schema") == SCHEMA else {}


def due(wanted: list[dict], last: dict[str, dict], today: datetime.date, fresh: int = FRESH) -> list[str]:
    """The repositories whose life is asked for in this run: those never read, then those read the longest ago.
    A life read less than `fresh` days ago waits: each change to a sheet starts a run, and one life takes two or three of
    the thousand requests an hour that the publication of the site needs too (github.RESERVE)."""
    read = {sheet["repository"]["name"]: last.get(sheet["id"], {}).get("life", {}).get("read", "") for sheet in wanted}
    return sorted((name for name, date in read.items() if date <= f"{today - datetime.timedelta(days=fresh)}"), key=lambda name: (read[name], name))[:LIVES]


def digest(sheet: dict) -> str:
    """What tells a sheet that changed since it was read."""
    return hashlib.sha256(json.dumps(sheet, sort_keys=True).encode()).hexdigest()[:16]


def reading(folder: Path | None) -> dict[str, dict]:
    """When each homebrew was last read without a problem (`at`), and the digest of its sheet then (`sheet`)."""
    try:
        data = json.loads((folder / "report.json").read_text(encoding="utf-8")) if folder else {}
    except (OSError, ValueError):
        return {}
    return data.get("read", {}) if data.get("schema") == SCHEMA else {}


def first(wanted: list[dict], last: dict[str, dict], known: dict[str, dict], since: str | None = None) -> list[dict]:
    """The sheets to read, in the order they are, SHEETS at most: new ones and those that changed, then those read the longest
    ago, so that what a run leaves is for the next. With `since`, not those read after it; with an empty one, none of them."""
    new = lambda sheet: sheet["id"] not in last or known.get(sheet["id"], {}).get("sheet") != digest(sheet)   # noqa: E731
    fresh = [sheet for sheet in wanted if new(sheet)]
    fresh.sort(key=lambda sheet: sheet["id"] in last)
    old = [sheet for sheet in wanted if not new(sheet) and (since is None or known[sheet["id"]]["at"] < since)]
    return (fresh + sorted(old, key=lambda sheet: known[sheet["id"]]["at"]))[:SHEETS]


def keep(sheet: dict, before: dict, out: Path, last: Path | None) -> dict:
    """A homebrew that is not read in this run: its last facts, with the levels as today's rules give them."""
    if last and (last / "pictures" / sheet["id"]).is_dir():
        shutil.copytree(last / "pictures" / sheet["id"], out / "pictures" / sheet["id"], dirs_exist_ok=True)
    written(sheet, before)
    return before


def collect(wanted: list[dict], last: dict[str, dict], out: Path | None = None, folder: Path | None = None,
            captures: Path | None = None, fresh: int = FRESH, seconds: float | None = None, waiting: list[str] | None = None) -> tuple[list[dict], list[dict]]:
    """The homebrews read, and the problems met. A file that could not be read
    today leaves the last run's facts; a repository gone or renamed hides the
    homebrew until a person has looked at its sheet. Pictures go to `out`; the last run's are in `folder`.
    After `seconds`, or when GitHub's allowance is nearly spent, the ids of those not read are put in `waiting`."""
    found, wrong, began = [], [], time.monotonic()
    took = lambda what: print(f"{what}: {time.monotonic() - began:.0f} s since the start", flush=True)   # noqa: E731
    late = lambda: seconds is not None and time.monotonic() - began > seconds   # noqa: E731
    facts, today, every = {}, datetime.datetime.now(datetime.UTC).date(), wanted
    for start in range(0, len(every), SLICE):
        # Half of the time is for the files.
        if seconds is not None and (time.monotonic() - began > seconds / 2 or not room("graphql")):
            wanted = every[:start]
            break
        facts |= repositories([sheet["repository"]["name"] for sheet in every[start:start + SLICE]])
    took(f"{len(facts)} repositories read")
    lives = life.read([name for name in due(wanted, last, today, fresh) if facts.get(name)], today)
    took(f"{len(lives)} lives read")
    stars = popularity.read(popularity.due(wanted, facts, last, today), today)
    took(f"{len(stars)} star histories read")
    shown, own = pictures.dates(wanted) if out else {}, pictures.captured(captures)
    for at, sheet in enumerate(wanted):
        if late():
            wanted = wanted[:at]
            break
        more = shown.get(sheet["id"]), own.get(sheet["id"], {"files": []} if own else None)
        name, before = sheet["repository"]["name"], last.get(sheet["id"])
        try:
            if name not in facts:
                raise Problem("GitHub did not answer for its repository")
            icons = []
            one = app(sheet, facts[name], before, icons)
            enrich(sheet, one, icons[0] if icons else None, lives, before, out, folder, *more)
            popularity.add(one, facts[name], [entry["file"] for entry in sheet["files"]], stars.get(name), before, today)
            found.append(one)
            wrong += [{"id": sheet["id"], "problem": f"{what} is no longer written where it was read: does it still stand?", "shown": True} for what in unsaid(sheet)]
        except Problem as problem:
            kept = before if before and not problem.gone else None
            tried = {"tried": newest(facts[name])} if facts.get(name) else {}
            wrong.append({"id": sheet["id"], "problem": str(problem), "shown": bool(kept), **tried})
            if kept:
                enrich(sheet, kept, None, lives, kept, out, folder, *more)
                found.append(kept)
    if waiting is not None:
        waiting += [sheet["id"] for sheet in every[len(wanted):]]
    took(f"{len(found)} homebrews done, {len(every) - len(wanted)} wait for the next run")
    return found, wrong


def reread(wanted: list[dict], found: list[dict], wrong: list[dict], again) -> tuple[list[dict], list[dict]]:
    """What a pull request's reading becomes once the few sheets that failed were read `again`, some minutes later: an author
    may have been replacing a file just then. One that is truly missing still fails."""
    for wait in REREAD:
        failed = {problem["id"] for problem in wrong}
        if not 0 < len(failed) <= FEW:
            break
        print(f"read again in {wait} s: {', '.join(sorted(failed))}", flush=True)
        time.sleep(wait)
        more, wrong = again([sheet for sheet in wanted if sheet["id"] in failed])
        found = [one for one in found if one["id"] not in failed] + more
    place = {sheet["id"]: at for at, sheet in enumerate(wanted)}
    return sorted(found, key=lambda one: place[one["id"]]), wrong


def complete(found: list[dict], wanted: list[dict], before: dict[str, dict], today: str) -> None:
    """What is only known once every homebrew is: written again in each, the last run's included."""
    relations.add(found, {sheet["id"]: sheet for sheet in wanted}, today)
    atlas.add(found, before)


def put(out: Path, index: dict, asked: int, wrong: list[dict], last: Path | None, before: dict[str, dict], now: datetime.datetime,
        read: dict[str, dict] | None = None) -> None:
    """The files of a run, but the pictures. `before` is the last run's homebrews, `asked` how many sheets there are, `read` what this run read."""
    listed = {app["id"] for app in index["apps"]} | {f"{part}/{one['id']}" for part in aside.PARTS for one in index.get(part, [])}
    write(out / "index.json", index)
    write(out / "report.json", {"schema": SCHEMA, "date": index["date"], "sheets": asked, "problems": wrong,
                                 "read": {name: one for name, one in sorted({**reading(last), **(read or {})}.items()) if name in listed}})
    write(out / "history.json", journal.add(history(index["apps"], last, index["date"]), before, index["apps"], now.strftime("%Y-%m-%dT%H:%M:%SZ")))
    told = lambda problem: {key: value for key, value in problem.items() if key != "tried"}   # noqa: E731
    known = [told(problem) for problem in previous(last, "report.json", "problems").values()]
    (out / "new.md").write_text("".join(
        f"- **{problem['id']}**: {problem['problem']} ({'its last facts are kept' if problem['shown'] else 'hidden'})\n"
        for problem in wrong if told(problem) not in known), encoding="utf-8")
    (out / "README.md").write_text(table.page(index["apps"], index["date"]), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--last", type=Path)
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--only", nargs="+", metavar="ID")
    parser.add_argument("--changed", action="store_true", help="read the sheets added or changed since they were read; the others keep their facts")
    parser.add_argument("--due", action="store_true", help=f"read those too that were read more than {AGED} hours ago")
    options = parser.parse_args()
    refused = sheets.withdrawn()
    wanted = [sheet for sheet in sheets.load() if sheet["repository"]["id"] not in refused
              and (not options.only or sheet["id"] in options.only)]
    if not options.only:
        # Its author asked for it on GitHub: out at once, before a person has removed the sheet.
        asked = issues.withdrawals(wanted)
        for sheet in wanted:
            if sheet["id"] in asked:
                print(f"{sheet['id']:24} withdrawn by its author (#{asked[sheet['id']]})")
        wanted = [sheet for sheet in wanted if sheet["id"] not in asked]
    made = Path(tempfile.mkdtemp())
    before = previous(options.last)             # Its own copy: collect() writes in the facts it keeps.
    now, waiting = datetime.datetime.now(datetime.UTC), []
    # A day without a scheduled run, which a push can take the place of: this one is.
    changed = options.changed and whole(options.last).get("date", "") >= f"{now.date() - datetime.timedelta(days=1)}"
    aged = f"{now - datetime.timedelta(hours=AGED):%Y-%m-%dT%H:%M:%SZ}"
    since = "" if changed else aged if options.due or options.changed else None
    asked_for = wanted if options.only else first(wanted, before, reading(options.last), since)
    print(f"{len(asked_for)} homebrews to read, of {len(wanted)}")
    last = previous(options.last)
    found, wrong = collect(asked_for, last, made, options.last, options.captures, seconds=None if options.only else SECONDS, waiting=waiting)
    tried = {sheet["id"] for sheet in asked_for} - set(waiting)
    if options.only:
        found, wrong = reread(asked_for, found, wrong, lambda some: collect(some, last, made, options.last, options.captures))
        # A pull request: what would stop the site is said before the merge.
        wrong += [{"id": entry["id"], "problem": problem, "shown": True} for entry in found for problem in own_source.wrong(entry)]
    for entry in found:
        for file in entry["files"]:
            print(f"{entry['id']:24} {file['console']:8} {file['status'] or file['kind']:15} {file['version']:16} {file['date']}  {file['name']}")
    for problem in wrong:
        print(f"::{'error' if options.only else 'warning'} title={problem['id']}::{problem['problem']}")
    count = len(tried if len(tried) >= min(100, len(wanted)) else wanted)       # Among a few, one that fails says nothing of the source.
    if count - len(wrong) < KEEP * count:
        print("too many sheets failed: nothing written")
        return 1
    today = now.strftime("%Y-%m-%d")
    done = {one["id"] for one in found if one is not last.get(one["id"])}       # Not those whose last facts were kept.
    read = {sheet["id"]: {"at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "sheet": digest(sheet)} for sheet in wanted if sheet["id"] in done}
    if not options.only:
        rest = [sheet for sheet in wanted if sheet["id"] not in tried and sheet["id"] in last]
        found += [keep(sheet, last[sheet["id"]], made, options.last) for sheet in rest]
        place = {sheet["id"]: at for at, sheet in enumerate(wanted)}
        found.sort(key=lambda one: place[one["id"]])
        known = previous(options.last, "report.json", "problems")
        wrong += [known[sheet["id"]] for sheet in rest if sheet["id"] in known]
        if left := fill(found, FILLING):
            print(f"{left} files wait to be opened again for what tells them on a card", flush=True)
    # Said after the count above: a thread nobody has opened for long is no fault of the source.
    said = {problem["id"] for problem in wrong}
    wrong += [{"id": sheet["id"], "problem": f"nobody has opened {' and '.join(old)} for {threads.AGAIN} days: is it still there, and still within the rules?", "shown": True}
              for sheet in wanted if sheet["id"] not in said and (old := threads.old(sheet, now.date()))]
    complete(found, wanted, before, today)
    options.out.mkdir(parents=True, exist_ok=True)
    if (made / "pictures").is_dir():
        shutil.copytree(made / "pictures", options.out / "pictures", dirs_exist_ok=True)
    beside = {}
    if not options.only:
        # The companions and the lab are read as the homebrews are: after a merge, only what changed.
        beside, unsure, looked, answered = aside.collect(lambda names: repositories(names, releases=aside.RELEASES, size=aside.BATCH), whole(options.last), refused,
                                                         due=lambda those, had: first(those, had, reading(options.last), since))
        print(f"{len(looked)} projects beside the catalogue to read, {len(answered)} read")
        read |= {sheet["id"]: {"at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "sheet": digest(sheet)} for sheet in answered}
        there, looked = {f"{part}/{one['id']}" for part, those in beside.items() for one in those}, {sheet["id"] for sheet in looked}
        wrong += unsure + [problem for name, problem in previous(options.last, "report.json", "problems").items() if name in there - looked]
    day = whole(options.last)["date"] if changed else today         # The day of the last scheduled run.
    put(options.out, {"schema": SCHEMA, "date": day, "apps": found, **beside}, len(wanted), wrong, options.last, before, now, read)
    return 1 if options.only and wrong else 0


def history(found: list[dict], last: Path | None, today: str) -> dict:
    """Each homebrew's downloads and stars, one point a week: GitHub gives only today's."""
    try:
        data = json.loads((last / "history.json").read_text(encoding="utf-8")) if last else {}
    except (OSError, ValueError):
        data = {}
    weeks = data["weeks"] if data.get("schema") == SCHEMA else []
    if not weeks or (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(weeks[-1]["date"])).days >= 7:
        weeks = [*weeks, {"date": today, "apps": {one["id"]: {"downloads": one.get("life", {}).get("downloads"), "stars": one["repository"]["stars"]}
                                                 for one in found}}]
    return {**(data if data.get("schema") == SCHEMA else {}), "schema": SCHEMA, "weeks": weeks}


def write(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
