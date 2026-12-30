#!/usr/bin/env python3
"""The facts of every homebrew of apps/, read at their source: the repository
and its releases from GitHub, then each release file, downloaded and read
(tools/programs.py), never run nor kept.

    tools/collect.py <out-dir> [--last <data-dir>] [--captures <dir>] [--only <id> ... | --changed | --due | --oldest]

Writes index.json, report.json, history.json, README.md and pictures/
(docs/format.md; the pictures need Pillow), and new.md: the
problems the last run did not have, for tools/alert.sh. --last is the data
branch: a file it already describes, unchanged on GitHub, is not downloaded
again. --captures is the captures branch (tools/capture.py). Needs GITHUB_TOKEN (public access is enough).

A run does not read every homebrew in full: it looks at every repository in a few requests (glance()), reads the
sheets that are new or changed and those whose repository moved, then the day's share of the others, those read
the longest ago first (owed()). So its length does not follow the size of the catalogue, and none goes more than
OLDEST days without a full reading: one that does is said in new.md.

Exits 1 when a sheet asked for with --only has a problem, or when so many
sheets failed that the source, not they, is at fault: nothing is written then.
"""
import argparse
import datetime
import hashlib
import json
import re
import shutil
import subprocess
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
import gamecube
import handheld
import issues
import journal
import life
import notes
import own_source
import picks
import pictures
import playstation
import popularity
import programs
import ps2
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
from github import API, ask, find, room

SCHEMA = 1
RECOVERED = Path(__file__).resolve().parent.parent / "recovered"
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
TURN = 6                            # days in which every homebrew is read in full once: a day reads a sixth of them
OLDEST = 7                          # days no homebrew should go without a full reading: past them, it is said (new.md)
AGED = 20                           # hours: what was read since then is counted in the day's share
MANY = 100                          # repositories glanced at in one request: one point of GitHub's thousand an hour
SECONDS = 35 * 60                   # after which a run stops reading and writes what it has (daily.yml is stopped at 60 minutes)
WHOLE = 48 * 60                     # seconds after which a run opens nothing more, so that it writes before it is stopped
KEEP = 0.7                          # the share of sheets that must be read for a run to count
UNMARKED = ("bin", "data", "flash")  # the kinds nothing in a file tells: the sheet says so
UP_TO_DATE, MAY_CRASH, NOT_VERIFIABLE = "up-to-date", "may-crash", "not-verifiable"

QUERY = """r%d:repository(owner:%s,name:%s){databaseId nameWithOwner owner{__typename login ... on User{databaseId} ... on Organization{databaseId}} url isArchived pushedAt stargazerCount
licenseInfo{spdxId} releases(first:%d,orderBy:{field:CREATED_AT,direction:DESC}){nodes{tagName url publishedAt
isPrerelease isDraft description releaseAssets(first:60){nodes{name size downloadUrl digest updatedAt downloadCount}}}}}"""
# What is asked of every repository each day, whether its homebrew is read in full or not.
GLANCE = """r%d:repository(owner:%s,name:%s){databaseId nameWithOwner isArchived pushedAt stargazerCount}"""


class Problem(Exception):
    """A homebrew whose facts cannot be read; `gone` when its sheet needs a person, and then why (archived())."""

    def __init__(self, text: str, gone: str = ""):
        super().__init__(text)
        self.gone = gone


def holes(repository: dict) -> bool:
    """Whether GitHub answered null for one of its releases or files, as it does in an answer it could not finish."""
    releases = repository.get("releases", {"nodes": []})["nodes"]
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
        query = "{" + " ".join(what % (i, *map(json.dumps, name.split("/")), releases)[:what.count("%")] for i, name in enumerate(batch)) + "}"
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


def patient(names: list[str], **how) -> dict[str, dict | None]:
    """The same for what can wait: a request that fails leaves its repositories without an answer, and the others are asked."""
    found = {}
    for start in range(0, len(names), SLICE):
        try:
            found |= repositories(names[start:start + SLICE], **how)
        except (OSError, ValueError) as error:
            print(f"::warning::{len(names[start:start + SLICE])} repositories could not be asked for ({error})", flush=True)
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


def attested(repository: str, digest: str, url: str, data: bytes | None = None) -> dict | bool | None:
    """What GitHub signed of how the file was built, once its signature is checked: `commit`, the code it was built from,
    and `run`, the workflow run that built it. False when GitHub holds no build attestation for it (the one it makes of
    an immutable release says nothing of a build); None when it did not say, was not asked, or one could not be checked."""
    if not room():
        return None
    try:
        held = ask(f"{API}/repos/{repository}/attestations/sha256:{digest}?predicate_type=provenance", tries=1).get("attestations")
    except urllib.error.HTTPError as error:
        return False if error.code == 404 else None
    except (OSError, ValueError):
        return None
    if not held:
        return False
    try:
        data = download(url) if data is None else data
    except Problem:
        return None
    if hashlib.sha256(data).hexdigest() != digest:
        return None
    return verified(repository, data, [one["bundle"] for one in held if one.get("bundle")])


def verified(repository: str, data: bytes, bundles: list) -> dict | None:
    """`gh attestation verify` on the file and the bundles GitHub holds for it, so nothing more is asked of the API: the
    signature, the SHA-256 of the file, the repository it was built from, and that GitHub's own machines ran the build.
    The recipe may be shared by another repository of GitHub (a reusable workflow): the code is still this one's."""
    if not bundles:
        return None
    with tempfile.TemporaryDirectory() as folder:
        file, held = Path(folder) / "file", Path(folder) / "bundles.jsonl"
        file.write_bytes(data)
        held.write_text("".join(json.dumps(bundle) + "\n" for bundle in bundles), encoding="utf-8")
        try:
            done = subprocess.run(["gh", "attestation", "verify", str(file), "--repo", repository, "--bundle", str(held),
                                   "--deny-self-hosted-runners",
                                   "--cert-identity-regex", r"^https://github\.com/", "--format", "json"], capture_output=True, timeout=120)
            if done.returncode:
                return None
            signed = json.loads(done.stdout)[0]["verificationResult"]["signature"]["certificate"]
            commit, run = signed["sourceRepositoryDigest"], signed["runInvocationURI"]
        except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, IndexError, TypeError):
            return None
    if not re.fullmatch(r"[0-9a-f]{40}", commit) or not run.startswith(f"https://github.com/{signed['githubWorkflowRepository']}/actions/runs/"):
        return None
    return {"commit": commit, "run": run}


def proof(repository: str, digest: str, url: str, data: bytes | None = None) -> dict:
    """What a file says of its build: `attested`, and `provenance` when it was checked."""
    found = attested(repository, digest, url, data)
    return {"attested": None if found is None else bool(found), **({"provenance": found} if isinstance(found, dict) else {})}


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
    for reader in (handheld, gamecube, ps2, ps3, psp, wii):                       # these look, in an archive, for the program the sheet names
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
    digest, opened, known, data = published, asset["size"] <= LARGEST, {}, None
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
    return {"sha256": digest, "digest_published": bool(published), **proof(repository["nameWithOwner"], digest, asset["downloadUrl"], data),
            "wanted": None, "status": None, "programs": [], "inside": None, "opened": opened, "reader": READER, **known}


def stored(entry: dict, repository: dict) -> dict:
    """A plugin that only Decky's store builds: the repository publishes no file of it. Its version is the one of its
    package.json, its day the one of its last push; there is nothing to download or to fingerprint."""
    name = repository["nameWithOwner"]
    try:
        version = json.loads(download(f"https://raw.githubusercontent.com/{name}/HEAD/package.json"))["version"]
    except (ValueError, KeyError, TypeError):
        version = None
    if not isinstance(version, str) or not version.strip():
        raise Problem("its `package.json` says no version")
    return {"console": entry["console"], "kind": None, "firmware": None, "install": None, "version": version.strip()[:80],
            "date": repository["pushedAt"][:10], "prerelease": False, "page": repository["url"], "described": False,
            "notes": "", "notes_blocks": [], "versions": [], "status": None, "programs": [], "inside": None,
            "wanted": None, "opened": False, "digest_published": False, "reader": READER}


def plugin(facts: dict, repository: dict, asset: dict, before: dict | None) -> dict:
    """A plugin's file is not opened: its SHA-256 is GitHub's, or is worked out here for one published before GitHub did."""
    published = (asset["digest"] or "").removeprefix("sha256:") or None
    if not published and before and all(before.get(key) == facts[key] for key in ("url", "size", "updated")):
        digest = before["sha256"]
    elif not published and asset["size"] > LARGEST:
        raise Problem("a file is too large to be read, and GitHub gives no SHA-256 for it")
    else:
        digest = published or hashlib.sha256(download(asset["downloadUrl"])).hexdigest()
    return {**facts, "sha256": digest, "digest_published": bool(published), **proof(repository["nameWithOwner"], digest, asset["downloadUrl"]),
            "wanted": None, "status": None, "programs": [], "inside": None, "opened": False, "reader": READER}


def look(entry: dict, repository: dict, before: dict | None, icons: list[bytes]) -> dict:
    """The facts of one release file. The icon it carries goes to `icons`, when it had to be opened."""
    if "file" not in entry:
        return stored(entry, repository)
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
        known = before.get("by_workflow")                   # None: GitHub did not say, it is asked again.
        built = {key: before[key] for key in ("attested", "provenance") if key in before}
        if built.get("attested") is None or (built["attested"] and "provenance" not in built):     # Said before it was checked.
            built = proof(repository["nameWithOwner"], before["sha256"], asset["downloadUrl"])
        return {**{key: value for key, value in before.items() if key not in ("model", "attested", "provenance")}, **facts, **built,
                "by_workflow": by_workflow(repository["nameWithOwner"], release["tagName"], asset["name"]) if known is None else known}
    facts["by_workflow"] = by_workflow(repository["nameWithOwner"], release["tagName"], asset["name"])
    if entry["console"] == sheets.DECK:
        return plugin(facts, repository, asset, before)
    if entry["console"] in handheld.CONSOLES + gamecube.CONSOLES + playstation.CONSOLES + ps2.CONSOLES + ps3.CONSOLES + psp.CONSOLES + vita.CONSOLES + television.CONSOLES + wii.CONSOLES + xbox.CONSOLES:
        return {**facts, **station(entry, repository, asset, published, icons)}
    if asset["size"] > LARGEST:       # Its mark is not read: whether it may crash is not known.
        if not published:
            raise Problem("a file is too large to be read, and GitHub gives no SHA-256 for it")
        return {**facts, "sha256": published, "digest_published": True, **proof(repository["nameWithOwner"], published, asset["downloadUrl"]),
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
            **proof(repository["nameWithOwner"], digest, asset["downloadUrl"], data), "wanted": wanted,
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
        raise Problem("its repository is gone", gone="gone")
    known = sheet["repository"]
    if repository["databaseId"] != known["id"]:
        raise Problem("another repository took its name", gone="taken")
    if repository["nameWithOwner"].lower() != known["name"].lower():
        raise Problem(f"its repository is now {repository['nameWithOwner']}", gone="renamed")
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
        one["life"] = {"read": f"{today}", **life.life(lives[name], [entry["file"] for entry in sheet["files"] if "file" in entry], today)}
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
    return {entry["id"]: entry for entry in data.get(field, [])} if data.get("schema") == SCHEMA else {}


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


def report(folder: Path | None) -> dict:
    """The last run's report; empty when there is none of this schema."""
    try:
        data = json.loads((folder / "report.json").read_text(encoding="utf-8")) if folder else {}
    except (OSError, ValueError):
        return {}
    return data if data.get("schema") == SCHEMA else {}


def reading(folder: Path | None) -> dict[str, dict]:
    """When each homebrew was last read without a problem (`at`), and the digest of its sheet then (`sheet`)."""
    return report(folder).get("read", {})


def stamp(moment: datetime.datetime) -> str:
    return f"{moment:%Y-%m-%dT%H:%M:%SZ}"


def owed(known: dict[str, dict], names: list[str], now: datetime.datetime, hours: int = AGED) -> int:
    """How many of these are still to read in full for the day: a TURN-th of them, less those read in the last `hours`, and
    never fewer than those not read for TURN days. A day without a run is caught up by the next ones."""
    read = [known.get(name, {}).get("at", "") for name in names]
    day, turn = stamp(now - datetime.timedelta(hours=hours)), stamp(now - datetime.timedelta(days=TURN))
    return max(-(-len(read) // TURN) - sum(at >= day for at in read), sum(at < turn for at in read))


def overdue(known: dict[str, dict], names, now: datetime.datetime) -> list[str]:
    """Those not read in full for more than OLDEST days, the oldest first: the runs no longer go round the catalogue."""
    limit = stamp(now - datetime.timedelta(days=OLDEST))
    return sorted((name for name in names if known.get(name, {}).get("at", "") < limit), key=lambda name: (known.get(name, {}).get("at", ""), name))


def first(wanted: list[dict], last: dict[str, dict], known: dict[str, dict], share=None, moved: frozenset | set = frozenset()) -> list[dict]:
    """The sheets to read, in the order they are, SHEETS at most: new ones and those that changed, those whose repository
    `moved`, then those read the longest ago, so that what a run leaves is for the next. `share(their ids)` says how many of
    the last ones: without it, as many as a run can read."""
    new = lambda sheet: sheet["id"] not in last or known.get(sheet["id"], {}).get("sheet") != digest(sheet)   # noqa: E731
    fresh = [sheet for sheet in wanted if new(sheet)]
    fresh.sort(key=lambda sheet: sheet["id"] in last)
    old = sorted((sheet for sheet in wanted if not new(sheet)), key=lambda sheet: (sheet["id"] not in moved, known[sheet["id"]]["at"]))
    if share:
        old = old[:max(share([sheet["id"] for sheet in old]), sum(sheet["id"] in moved for sheet in old))]
    return (fresh + old)[:SHEETS]


def unproven(last: dict[str, dict]) -> set[str]:
    """Those whose facts say a build attestation that was never checked: read at once, not at their turn.
    To remove after 15 January 2027, once every file has been read again."""
    return {name for name, app in last.items() if any(file.get("attested") and "provenance" not in file for file in app.get("files", []))}


def same(sheet: dict, repository: dict | None) -> bool:
    """Whether GitHub's answer is for the repository the sheet names."""
    known = sheet["repository"]
    return bool(repository) and repository["databaseId"] == known["id"] and repository["nameWithOwner"].lower() == known["name"].lower()


def gone(sheet: dict) -> bool:
    """Whether its repository truly is gone or has another name, asked a second time by its number: an answer GitHub could
    not finish says the same of one that is still there, and a homebrew hidden for it would lose what was read of it."""
    try:
        found = find(f"repositories/{sheet['repository']['id']}")
    except (OSError, ValueError):
        return False
    return not found or found.get("full_name", "").lower() != sheet["repository"]["name"].lower()


def glance(wanted: list[dict], last: dict[str, dict]) -> tuple[dict[str, dict | None], set[str]]:
    """What GitHub says today of every repository, a hundred in a request, and the homebrews to read in full for it: their
    repository is gone or has another name. A request that fails leaves its hundred as they were."""
    seen = {}
    names = list(dict.fromkeys(sheet["repository"]["name"] for sheet in wanted))
    for start in range(0, len(names), MANY):
        if not room("graphql"):
            break
        try:
            seen |= repositories(names[start:start + MANY], GLANCE, 0, MANY)
        except (OSError, ValueError) as error:
            print(f"::warning::{len(names[start:start + MANY])} repositories could not be glanced at ({error})", flush=True)
    moved = {sheet["id"] for sheet in wanted if sheet["id"] in last and sheet["repository"]["name"] in seen and not same(sheet, seen[sheet["repository"]["name"]])}
    print(f"{len(seen)} repositories glanced at, {len(moved)} that moved", flush=True)
    return seen, moved


def pictured(last: dict[str, dict], own: dict[str, dict]) -> set[str]:
    """The homebrews whose captures by Bivouac (captures.yml) are not the index's: read at once, so that they show the same day."""
    shown = lambda one: {(shot.get("version"), shot.get("taken")) for shot in (one.get("pictures") or {}).get("shots", []) if shot.get("by") == "bivouac"}   # noqa: E731
    return {name for name, one in own.items() if name in last and shown(last[name]) != ({(one.get("version"), one.get("taken"))} if one["files"] else set())}


def refresh(sheet: dict, one: dict, repository: dict | None, today: datetime.date) -> None:
    """Today's stars, last push and archive in a homebrew that is not read in full today, and its popularity with them."""
    if not same(sheet, repository):
        return
    one["repository"] |= {"archived": repository["isArchived"], "pushed": repository["pushedAt"][:10], "stars": repository["stargazerCount"]}
    popularity.again(one, today)


def keep(sheet: dict, before: dict, out: Path, last: Path | None) -> dict:
    """A homebrew that is not read in this run: its last facts, with the levels as today's rules give them."""
    if last and (last / "pictures" / sheet["id"]).is_dir():
        shutil.copytree(last / "pictures" / sheet["id"], out / "pictures" / sheet["id"], dirs_exist_ok=True)
    written(sheet, before)
    return before


def collect(wanted: list[dict], last: dict[str, dict], out: Path | None = None, folder: Path | None = None,
            captures: Path | None = None, fresh: int = FRESH, seconds: float | None = None, waiting: list[str] | None = None) -> tuple[list[dict], list[dict]]:
    """The homebrews read, and the problems met. A file that could not be read
    today leaves the last run's facts; a repository gone or renamed archives the
    homebrew (archived()) until a person has looked at its sheet. Pictures go to `out`; the last run's are in `folder`.
    After `seconds`, or when GitHub's allowance is nearly spent, the ids of those not read are put in `waiting`."""
    found, wrong, began = [], [], time.monotonic()
    took = lambda what: print(f"{what}: {time.monotonic() - began:.0f} s since the start", flush=True)   # noqa: E731
    late = lambda: seconds is not None and time.monotonic() - began > seconds   # noqa: E731
    facts, today, every, silent = {}, datetime.datetime.now(datetime.UTC).date(), wanted, set()
    for start in range(0, len(every), SLICE):
        # Half of the time is for the files.
        if seconds is not None and (time.monotonic() - began > seconds / 2 or not room("graphql")):
            wanted = every[:start]
            break
        some = every[start:start + SLICE]
        try:
            facts |= repositories([sheet["repository"]["name"] for sheet in some])
        except (OSError, ValueError) as error:
            if waiting is None:
                raise
            # GitHub fails for a moment, or its allowance is spent: these wait for the next run, and the others are read.
            silent |= {sheet["id"] for sheet in some}
            print(f"::warning::{len(some)} repositories could not be asked for ({error})", flush=True)
    wanted = [sheet for sheet in wanted if sheet["id"] not in silent]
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
            if name not in facts or (before and not same(sheet, facts[name]) and not gone(sheet)):
                raise Problem("GitHub did not answer for its repository")
            icons = []
            one = app(sheet, facts[name], before, icons)
            enrich(sheet, one, icons[0] if icons else None, lives, before, out, folder, *more)
            popularity.add(one, facts[name], [entry["file"] for entry in sheet["files"] if "file" in entry], stars.get(name), before, today)
            found.append(one)
            wrong += [{"id": sheet["id"], "problem": f"{what} is no longer written where it was read: does it still stand?", "shown": True} for what in unsaid(sheet)]
        except Problem as problem:
            kept = before if before and not problem.gone else None
            tried = {"tried": newest(facts[name])} if facts.get(name) else {}
            wrong.append({"id": sheet["id"], "problem": str(problem), "shown": bool(kept), **tried, **({"gone": problem.gone} if problem.gone else {})})
            if kept:
                enrich(sheet, kept, None, lives, kept, out, folder, *more)
                found.append(kept)
    read = {sheet["id"] for sheet in wanted}
    if waiting is not None:
        waiting += [sheet["id"] for sheet in every if sheet["id"] not in read]
    took(f"{len(found)} homebrews done, {len(every) - len(wanted)} wait for the next run")
    return found, wrong


def recovered() -> dict[str, dict]:
    """The last facts of the homebrews archived before an entry kept them, by id, from data of 27 December and before.
    A one-time reprise: recovered/ and this go once the published index has their `kept`."""
    return previous(RECOVERED, "kept.json")


def archived(wanted: list[dict], wrong: list[dict], found: list[dict], before: dict[str, dict], old: dict[str, dict], today: str) -> list[dict]:
    """The homebrews whose repository is gone, renamed or taken: what stays said of each, with no file to download. One
    goes back to the catalogue by itself the day its repository is read again."""
    why = {problem["id"]: problem["gone"] for problem in wrong if problem.get("gone")}
    read, entries, lost = {one["id"] for one in found}, [], recovered()
    for sheet in wanted:
        name, was, last = sheet["id"], old.get(sheet["id"], {}), before.get(sheet["id"], {})
        if name in read or (name not in why and not was):
            continue
        # Never listed nor archived, and no person says it is gone: GitHub is asked again, by the repository's number.
        if not was and not last and not sheet.get("gone") and not gone(sheet):
            continue
        # All that was last read of it, for its page to keep showing.
        kept = last or was.get("kept") or lost.get(name)
        files = (kept or {}).get("files") or []
        version = {"version": files[0]["version"], "released": files[0]["date"]} if files else {key: was[key] for key in ("version", "released") if key in was}
        was = {key: value for key, value in was.items() if key != "copy"}                # The sheet's, today.
        copy = {"copy": {"name": sheet["copy"], "url": f"https://github.com/{sheet['copy']}"}} if sheet.get("copy") else {}
        entries.append({
            **was, **copy, "id": name, "name": sheet["name"], "summary": sheet["summary"], "category": sheet["category"], "purposes": sheet.get("purposes", []),
            "consoles": [file["console"] for file in sheet["files"]],
            "repository": {"name": sheet["repository"]["name"], "url": f"https://github.com/{sheet['repository']['name']}"},
            "reason": why.get(name, was.get("reason")), "since": sheet.get("gone") or was.get("since") or today, **version, **({"kept": kept} if kept else {}),
        })
    return entries


def answer(url: str) -> dict:
    """What an archive says of an address: nothing when it has none, or does not answer."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Bivouac"}), timeout=30) as told:
            return json.loads(told.read())
    except (OSError, ValueError):
        return {}


def elsewhere(entries: list[dict], ask=answer) -> None:
    """The public archives that do hold the code of an archived homebrew, asked until both do. One found stays."""
    for entry in entries:
        found = {one["name"]: one["url"] for one in entry.get("archives") or []}
        repository = entry["repository"]["url"]
        if "Wayback Machine" not in found:
            snapshot = ask(f"https://archive.org/wayback/available?url={repository}").get("archived_snapshots", {}).get("closest", {})
            if snapshot.get("available"):
                found["Wayback Machine"] = snapshot["url"].replace("http://", "https://", 1)
        if "Software Heritage" not in found and ask(f"https://archive.softwareheritage.org/api/1/origin/{repository}/visit/latest/?require_snapshot=true").get("snapshot"):
            found["Software Heritage"] = f"https://archive.softwareheritage.org/browse/origin/directory/?origin_url={repository}"
        if found:
            entry["archives"] = [{"name": name, "url": url} for name, url in found.items()]


def carry(entries: list[dict], out: Path, last: Path | None) -> None:
    """The pictures of the archived homebrews, from the last run's data to this one's."""
    for entry in entries:
        for folder in filter(None, [last, RECOVERED]):
            if (folder / "pictures" / entry["id"]).is_dir():
                shutil.copytree(folder / "pictures" / entry["id"], out / "pictures" / entry["id"], dirs_exist_ok=True)
                break


def reread(wanted: list[dict], found: list[dict], wrong: list[dict], again) -> tuple[list[dict], list[dict]]:
    """What a pull request's reading becomes once the few sheets that failed were read `again`, some minutes later: an author
    may have been replacing a file just then. One that is truly missing still fails."""
    # A repository a person has marked as gone is as expected: nothing to wait for.
    marked = {sheet["id"] for sheet in wanted if sheet.get("gone")}
    settled = [problem for problem in wrong if problem.get("gone") and problem["id"] in marked]
    wrong = [problem for problem in wrong if problem not in settled]
    for wait in REREAD:
        failed = {problem["id"] for problem in wrong}
        if not 0 < len(failed) <= FEW:
            break
        print(f"read again in {wait} s: {', '.join(sorted(failed))}", flush=True)
        time.sleep(wait)
        more, wrong = again([sheet for sheet in wanted if sheet["id"] in failed])
        found = [one for one in found if one["id"] not in failed] + more
    place = {sheet["id"]: at for at, sheet in enumerate(wanted)}
    return sorted(found, key=lambda one: place[one["id"]]), wrong + settled


def complete(found: list[dict], wanted: list[dict], before: dict[str, dict], today: str) -> None:
    """What is only known once every homebrew is: written again in each, the last run's included."""
    relations.add(found, {sheet["id"]: sheet for sheet in wanted}, today)
    atlas.add(found, before)


def put(out: Path, index: dict, asked: int, wrong: list[dict], last: Path | None, before: dict[str, dict], now: datetime.datetime,
        read: dict[str, dict] | None = None) -> None:
    """The files of a run, but the pictures. `before` is the last run's homebrews, `asked` how many sheets there are, `read` what this run read."""
    listed = {app["id"] for app in index["apps"]} | {f"{part}/{one['id']}" for part in aside.PARTS for one in index.get(part, [])}
    at = {name: one for name, one in sorted({**reading(last), **(read or {})}.items()) if name in listed}
    for app in index["apps"]:
        if app["id"] in at:
            app["read"] = at[app["id"]]["at"][:10]
    # Those that cannot be read are told one by one: these are the ones no run came to.
    behind = [name for name in overdue(at, sorted(listed), now) if name not in {problem["id"] for problem in wrong}]
    write(out / "index.json", index)
    write(out / "report.json", {"schema": SCHEMA, "date": index["date"], "sheets": asked, "problems": wrong, "overdue": len(behind), "read": at})
    write(out / "history.json", journal.add(history(index["apps"], last, index["date"]), before, index["apps"], now.strftime("%Y-%m-%dT%H:%M:%SZ")))
    told = lambda problem: {key: value for key, value in problem.items() if key != "tried"}   # noqa: E731
    known = [told(problem) for problem in previous(last, "report.json", "problems").values()]
    # Said the day it starts, as a problem is.
    slow = (f"- **{len(behind)} not read in full for more than {OLDEST} days**, `{behind[0]}` first: the runs no longer go round the catalogue.\n"
            if behind and not report(last).get("overdue") else "")
    # Read again from disk: a homebrew kept from the last run is rewritten in place.
    was = {field: list(previous(last, "index.json", field).values()) for field in ("apps", "archived")}
    (out / "new.md").write_text("".join(
        f"- **{problem['id']}**: {problem['problem']} ({'its last facts are kept' if problem['shown'] else 'archived' if problem.get('gone') else 'hidden'})\n"
        for problem in wrong if told(problem) not in known) + slow + "".join(picks.fallen(picks.load(), was, index)), encoding="utf-8")
    (out / "README.md").write_text(table.page(index["apps"], index["date"]), encoding="utf-8")


def line(name: str, file: dict) -> str:
    """What a run says of one file it read. One only Decky's store builds has no name, state nor kind."""
    return f"{name:24} {file['console']:8} {file['status'] or file['kind'] or '-':15} {file['version']:16} {file['date']}  {file.get('name', '-')}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--last", type=Path)
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--only", nargs="+", metavar="ID")
    parser.add_argument("--changed", action="store_true", help="read the sheets added or changed since they were read; the others keep their facts")
    parser.add_argument("--due", action="store_true", help=f"read those too that the day owes, so that each is read every {TURN} days")
    parser.add_argument("--oldest", action="store_true", help=f"read as many as a run can, {SHEETS} at most, those read the longest ago first: what it does without --changed nor --due")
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
    now, waiting, began = datetime.datetime.now(datetime.UTC), [], time.monotonic()
    # A day without a scheduled run, which a push can take the place of: this one is.
    changed = options.changed and whole(options.last).get("date", "") >= f"{now.date() - datetime.timedelta(days=1)}"
    last, known = previous(options.last), reading(options.last)
    # After a merge, its sheets only. Else every repository is looked at, and the day's share read in full.
    seen, moved = ({}, set()) if options.only or changed else glance(wanted, last)
    moved |= set() if options.only or changed else pictured(last, pictures.captured(options.captures))
    moved |= set() if options.only else unproven(last)
    share = (lambda names: 0) if changed else (lambda names: owed(known, names, now)) if options.due or options.changed else None
    asked_for = wanted if options.only else first(wanted, before, known, share, moved)
    print(f"{len(asked_for)} homebrews to read, of {len(wanted)}")
    found, wrong = collect(asked_for, last, made, options.last, options.captures, seconds=None if options.only else SECONDS, waiting=waiting)
    tried = {sheet["id"] for sheet in asked_for} - set(waiting)
    if options.only:
        found, wrong = reread(asked_for, found, wrong, lambda some: collect(some, last, made, options.last, options.captures))
        # A pull request: what would stop the site is said before the merge.
        wrong += [{"id": entry["id"], "problem": problem, "shown": True} for entry in found for problem in own_source.wrong(entry)]
    for entry in found:
        for file in entry["files"]:
            print(line(entry["id"], file))
    # A sheet where a person wrote that its repository is gone is as it should be.
    marked = {sheet["id"] for sheet in wanted if sheet.get("gone")}
    expected = lambda problem: bool(problem.get("gone")) and problem["id"] in marked   # noqa: E731
    for problem in wrong:
        print(f"::{'error' if options.only and not expected(problem) else 'warning'} title={problem['id']}::{problem['problem']}")
    count = len(tried if len(tried) >= min(100, len(wanted)) else wanted)       # Among a few, one that fails says nothing of the source.
    if count - sum(not expected(problem) for problem in wrong) < KEEP * count:
        print("too many sheets failed: nothing written")
        return 1
    today = now.strftime("%Y-%m-%d")
    done = {one["id"] for one in found if one is not last.get(one["id"])}       # Not those whose last facts were kept.
    read = {sheet["id"]: {"at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "sheet": digest(sheet)} for sheet in wanted if sheet["id"] in done}
    if not options.only:
        rest = [sheet for sheet in wanted if sheet["id"] not in tried and sheet["id"] in last]
        for sheet in rest:
            refresh(sheet, last[sheet["id"]], seen.get(sheet["repository"]["name"]), now.date())
        found += [keep(sheet, last[sheet["id"]], made, options.last) for sheet in rest]
        place = {sheet["id"]: at for at, sheet in enumerate(wanted)}
        found.sort(key=lambda one: place[one["id"]])
        told = previous(options.last, "report.json", "problems")
        wrong += [told[sheet["id"]] for sheet in rest if sheet["id"] in told]
        if left := fill(found, min(FILLING, WHOLE - (time.monotonic() - began))):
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
        beside, unsure, looked, answered = aside.collect(lambda names: patient(names, releases=aside.RELEASES, size=aside.BATCH), whole(options.last), refused,
                                                         due=lambda those, had: first(those, had, known, share), gone=gone)
        print(f"{len(looked)} projects beside the catalogue to read, {len(answered)} read")
        read |= {sheet["id"]: {"at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "sheet": digest(sheet)} for sheet in answered}
        there, looked = {f"{part}/{one['id']}" for part, those in beside.items() for one in those}, {sheet["id"] for sheet in looked}
        wrong += unsure + [problem for name, problem in previous(options.last, "report.json", "problems").items() if name in there - looked]
    day = whole(options.last)["date"] if changed else today         # The day every repository was last looked at.
    kept = archived(wanted, wrong, found, before, previous(options.last, "index.json", "archived"), today)
    carry(kept, options.out, options.last)
    if not options.only:
        elsewhere(kept)
    put(options.out, {"schema": SCHEMA, "date": day, "apps": found, "archived": kept, **beside}, len(wanted), wrong, options.last, before, now, read)
    return 1 if options.only and not all(map(expected, wrong)) else 0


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
