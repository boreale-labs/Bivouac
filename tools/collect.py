#!/usr/bin/env python3
"""The facts of every homebrew of apps/, read at their source: the repository
and its releases from GitHub, then each release file, downloaded and read
(tools/programs.py), never run nor kept.

    tools/collect.py <out-dir> [--last <data-dir>] [--only <id> ...]

Writes index.json, report.json and README.md (docs/format.md), and new.md: the
problems the last run did not have, for tools/alert.sh. --last is the data
branch: a file it already describes, unchanged on GitHub, is not downloaded
again. Needs GITHUB_TOKEN (public access is enough).

Exits 1 when a sheet asked for with --only has a problem, or when so many
sheets failed that the source, not they, is at fault: nothing is written then.
"""
import argparse
import datetime
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from fnmatch import fnmatchcase
from pathlib import Path

import notes
import programs
import sheets
import table

SCHEMA = 1
API = "https://api.github.com"
BATCH = 15                          # repositories in one request
RELEASES = 20                       # the last ones looked at, to find a file for each console
LARGEST = 400 * 1024 * 1024         # a release file larger than this is not downloaded
VERSIONS = 5                        # the last ones named, for each console
KEEP = 0.7                          # the share of sheets that must be read for a run to count
UP_TO_DATE, MAY_CRASH, NOT_VERIFIABLE = "up-to-date", "may-crash", "not-verifiable"

QUERY = """r%d:repository(owner:%s,name:%s){databaseId nameWithOwner url isArchived pushedAt stargazerCount
licenseInfo{spdxId} releases(first:%d,orderBy:{field:CREATED_AT,direction:DESC}){nodes{tagName url publishedAt
isPrerelease isDraft description releaseAssets(first:60){nodes{name size downloadUrl digest updatedAt}}}}}"""


class Problem(Exception):
    """A homebrew whose facts cannot be read; `gone` when its sheet needs a person."""

    def __init__(self, text: str, gone: bool = False):
        super().__init__(text)
        self.gone = gone


def ask(url: str, body: dict | None = None, tries: int = 3) -> dict:
    """GitHub's JSON answer; an error that may pass is asked again."""
    headers = {"User-Agent": "bivouac", "Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    data = json.dumps(body).encode() if body is not None else None
    for left in range(tries - 1, -1, -1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data, headers), timeout=60) as answer:
                return json.load(answer)
        except urllib.error.HTTPError as error:
            if error.code in (401, 404) or not left:
                raise
        except (OSError, ValueError):
            if not left:
                raise
        time.sleep(20)
    raise AssertionError


def repositories(names: list[str]) -> dict[str, dict | None]:
    """GitHub's facts on each repository; None for one that is gone."""
    found = {}
    for start in range(0, len(names), BATCH):
        batch = names[start:start + BATCH]
        query = "{" + " ".join(QUERY % (i, *map(json.dumps, name.split("/")), RELEASES) for i, name in enumerate(batch)) + "}"
        answer = ask(f"{API}/graphql", {"query": query})
        missing = {str(error.get("path", [""])[0]) for error in answer.get("errors", []) if error.get("type") == "NOT_FOUND"}
        for i, name in enumerate(batch):
            repository = (answer.get("data") or {}).get(f"r{i}")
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
    """Whether GitHub holds a build attestation for the file; None when it did not say."""
    try:
        return bool(ask(f"{API}/repos/{repository}/attestations/sha256:{digest}", tries=1).get("attestations"))
    except urllib.error.HTTPError as error:
        return False if error.code == 404 else None
    except (OSError, ValueError):
        return None


def status(found: list[dict]) -> str:
    """One program without the mark is enough to crash; all must have it to be up to date."""
    marks = {program["mark"] for program in found}
    if programs.OLD in marks:
        return MAY_CRASH
    return UP_TO_DATE if marks == {programs.CURRENT} else NOT_VERIFIABLE


def look(entry: dict, repository: dict, before: dict | None) -> dict:
    """The facts of one release file."""
    release, asset = pick(repository["releases"]["nodes"], entry["file"])
    published = (asset["digest"] or "").removeprefix("sha256:") or None
    facts = {"console": entry["console"], "version": release["tagName"], "date": release["publishedAt"][:10],
             "prerelease": release["isPrerelease"], "page": release["url"], "name": asset["name"],
             "url": asset["downloadUrl"], "size": asset["size"], "updated": asset["updatedAt"],
             "notes": notes.plain(release.get("description")), "versions": versions(repository["releases"]["nodes"], entry["file"])}
    same = ("url", "size", "updated")
    if before and before.get("wanted") == entry.get("programs") and all(before.get(key) == facts[key] for key in same):
        return {**before, **facts}
    data = download(asset["downloadUrl"])
    digest = hashlib.sha256(data).hexdigest()
    if published and published != digest:
        raise Problem(f"`{asset['name']}` is not the file GitHub published (its SHA-256 differs)")
    try:
        inside = programs.inside(asset["name"], data)
    except programs.Unreadable:
        inside = {}
    wanted = entry.get("programs")
    found = [{"path": path, **programs.read(content)} for path, content in sorted(inside.items())
             if not wanted or fnmatchcase(path, wanted)]
    if wanted and inside and not found:
        raise Problem(f"`{asset['name']}` has no program `{wanted}`")
    for program in found:
        if program["switch2"] is not None and program["switch2"] != (entry["console"] == "switch2"):
            raise Problem(f"`{program['path']}` is not built for the console the sheet says")
    return {**facts, "sha256": digest, "digest_published": bool(published),
            "attested": attested(repository["nameWithOwner"], digest), "wanted": wanted,
            "status": status(found), "programs": found}


def app(sheet: dict, repository: dict | None, before: dict | None) -> dict:
    """What the index says of one homebrew."""
    if not repository:
        raise Problem("its repository is gone", gone=True)
    known = sheet["repository"]
    if repository["databaseId"] != known["id"]:
        raise Problem("another repository took its name", gone=True)
    if repository["nameWithOwner"].lower() != known["name"].lower():
        raise Problem(f"its repository is now {repository['nameWithOwner']}", gone=True)
    last = {entry["console"]: entry for entry in (before or {}).get("files", [])}
    licence = (repository["licenseInfo"] or {}).get("spdxId")
    kept = {key: sheet[key] for key in ("id", "name", "summary", "category", "needs", "ours", "reviewed") if key in sheet}
    return {**kept, "repository": {
        "id": known["id"], "name": repository["nameWithOwner"], "url": repository["url"],
        "archived": repository["isArchived"], "pushed": repository["pushedAt"][:10],
        "stars": repository["stargazerCount"], "license": "other" if licence == "NOASSERTION" else licence,
    }, "files": [look(entry, repository, last.get(entry["console"])) for entry in sheet["files"]]}


def previous(folder: Path | None, name: str = "index.json", field: str = "apps") -> dict[str, dict]:
    """The last run's homebrews (or problems), by id; none when its schema is another."""
    try:
        data = json.loads((folder / name).read_text(encoding="utf-8")) if folder else {}
    except (OSError, ValueError):
        return {}
    return {entry["id"]: entry for entry in data[field]} if data.get("schema") == SCHEMA else {}


def collect(wanted: list[dict], last: dict[str, dict]) -> tuple[list[dict], list[dict]]:
    """The homebrews read, and the problems met. A file that could not be read
    today leaves the last run's facts; a repository gone or renamed hides the
    homebrew until a person has looked at its sheet."""
    found, wrong = [], []
    facts = repositories([sheet["repository"]["name"] for sheet in wanted])
    for sheet in wanted:
        name, before = sheet["repository"]["name"], last.get(sheet["id"])
        try:
            if name not in facts:
                raise Problem("GitHub did not answer for its repository")
            found.append(app(sheet, facts[name], before))
        except Problem as problem:
            kept = before if before and not problem.gone else None
            wrong.append({"id": sheet["id"], "problem": str(problem), "shown": bool(kept)})
            if kept:
                found.append(kept)
    return found, wrong


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--last", type=Path)
    parser.add_argument("--only", nargs="+", metavar="ID")
    options = parser.parse_args()
    refused = sheets.withdrawn()
    wanted = [sheet for sheet in sheets.load() if sheet["repository"]["id"] not in refused
              and (not options.only or sheet["id"] in options.only)]
    found, wrong = collect(wanted, previous(options.last))
    for entry in found:
        for file in entry["files"]:
            print(f"{entry['id']:24} {file['console']:8} {file['status']:15} {file['version']:16} {file['date']}  {file['name']}")
    for problem in wrong:
        print(f"::{'error' if options.only else 'warning'} title={problem['id']}::{problem['problem']}")
    if len(wanted) - len(wrong) < KEEP * len(wanted):
        print("too many sheets failed: nothing written")
        return 1
    today = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d")
    options.out.mkdir(parents=True, exist_ok=True)
    write(options.out / "index.json", {"schema": SCHEMA, "date": today, "apps": found})
    write(options.out / "report.json", {"schema": SCHEMA, "date": today, "sheets": len(wanted), "problems": wrong})
    known = previous(options.last, "report.json", "problems")
    new = [problem for problem in wrong if problem != known.get(problem["id"])]
    (options.out / "new.md").write_text("".join(
        f"- **{problem['id']}**: {problem['problem']} ({'its last facts are kept' if problem['shown'] else 'hidden'})\n"
        for problem in new), encoding="utf-8")
    (options.out / "README.md").write_text(table.page(found, today), encoding="utf-8")
    return 1 if options.only and wrong else 0


def write(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
