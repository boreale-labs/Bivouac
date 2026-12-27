#!/usr/bin/env python3
"""New releases, looked for between two daily runs (.github/workflows/watch.yml).

    tools/watch.py look <data-dir> [--unless-daily]     which homebrews have another file than the index says
    tools/watch.py read <out-dir> --last <data-dir> [--captures <dir>] <id> ...
    tools/watch.py site                                 whether the site is to be made again

`look` only asks GitHub for the last releases of each repository, then for the files of those that moved, and downloads nothing.
`read` reads those homebrews as the daily run does (collect.py), and writes the whole index with them; the others keep
their facts. A repository gone, renamed or archived, a sheet added or removed, notes rewritten: the daily run's, which
looks at every repository each day and reads a sixth of the homebrews in full (collect.py).

`look` writes `ids`, `site` and `daily` (whether a daily run is to be started: GitHub skips most of the schedules, so this is what starts it), `read` writes `changed` and `site` writes `site` to GITHUB_OUTPUT. Needs GITHUB_TOKEN.
"""
import argparse
import datetime
import os
import shutil
import sys
import tempfile
from pathlib import Path

import collect
import sheets
from github import API, PROJECT, ask, room

RECENT = 3                  # releases looked at in each repository
MANY = 100                  # repositories in one request: one point of GitHub's thousand an hour
BATCH = 50                  # the same with the files of their releases: two points
HOURS = 24                  # a release is looked at closely for that long after it came or changed: files are sent late
OLD = 24                    # hours in which a daily run should have read the day's share of the homebrews (collect.owed())
STALE = 50                  # homebrews still owed before one is started: a few that cannot be read are always there
APART = 90                  # minutes between two daily runs, so that each has an hour's allowance
MOST = 60                   # homebrews read in one run; the others wait for the next
SENDING = 60                # minutes an author has to finish a release before a file that cannot be read is a problem
GAP = 30                    # minutes between two publications of the site asked for here

RELEASES = """r%d:repository(owner:%s,name:%s){releases(first:%d,orderBy:{field:CREATED_AT,direction:DESC}){nodes{tagName publishedAt updatedAt}}}"""
FILES = """r%d:repository(owner:%s,name:%s){databaseId nameWithOwner releases(first:%d,orderBy:{field:CREATED_AT,direction:DESC}){nodes{
isPrerelease isDraft releaseAssets(first:60){nodes{name size downloadUrl updatedAt}}}}}"""


def stamp(file: dict) -> tuple:
    """What tells a release file from another, or from the same one sent again."""
    return file.get("url"), file.get("size"), file.get("updated")


def news(sheet: dict, repository: dict | None, before: dict, tried: str | None = None) -> bool:
    """Whether a file the sheet names is no longer the index's: a new release, a file sent late or again, a release taken back.
    `tried` is the date of the newest file when the homebrew could not be read: nothing sent since, it is not read again."""
    known = sheet["repository"]
    if not repository or repository["databaseId"] != known["id"] or repository["nameWithOwner"].lower() != known["name"].lower():
        return False
    releases, last = repository["releases"]["nodes"], {file["console"]: file for file in before["files"]}
    if tried is not None and collect.newest(repository) <= tried:
        return False
    for entry in sheet["files"]:
        if "file" not in entry:     # Built by Decky's store: no release tells of a new one.
            continue
        file = last.get(entry["console"])
        if not file:
            continue
        older = len(releases) == RECENT             # There may be others, not seen here.
        try:
            release, asset = collect.pick(releases, entry["file"])
        except collect.Problem:
            if older:
                continue
            return True
        if release["isPrerelease"] and not file["prerelease"] and older:
            continue
        if (asset["downloadUrl"], asset["size"], asset["updatedAt"]) != stamp(file):
            return True
    return False


def kept() -> list[dict]:
    refused = sheets.withdrawn()
    return [sheet for sheet in sheets.load() if sheet["repository"]["id"] not in refused]


def moved(sheet: dict, repository: dict | None, before: dict, since: str) -> bool:
    """Whether the files of its releases are worth asking for: one that came or changed since then, or the index's taken back."""
    releases = [release for release in repository["releases"]["nodes"] if release] if repository else []
    if not repository or any(max(release["publishedAt"] or "", release["updatedAt"]) >= since for release in releases):
        return bool(repository)
    # Not among the last ones: it is further, unless it is newer than one of them.
    tags, dates = {release["tagName"] for release in releases}, [release["publishedAt"][:10] for release in releases if release["publishedAt"]]
    return any(file["version"] not in tags and (len(releases) < RECENT or not dates or file["date"] > min(dates)) for file in before["files"] if file.get("console") != sheets.DECK or "url" in file)


def answers(names: list[str], what: str, size: int) -> dict[str, dict | None]:
    """GitHub's facts on each repository, but those it did not give. Raises when it gave none at all."""
    facts, silent = {}, None
    for start in range(0, len(names), size):
        if not room("graphql"):
            print(f"::notice::GitHub's allowance is nearly spent: {len(names) - start} repositories wait for the next run")
            return facts
        try:
            facts |= collect.repositories(names[start:start + size], what, RECENT, size)
        except (OSError, ValueError) as error:
            silent = error
            print(f"::warning::{len(names[start:start + size])} repositories could not be looked at ({error})")
    if silent and not facts:
        raise silent
    return facts


def look(last: Path, now: datetime.datetime) -> list[str]:
    """The homebrews to read again. Every repository is asked for its last releases, and the files only of those that moved."""
    before = collect.previous(last)
    tried = {name: problem["tried"] for name, problem in collect.previous(last, "report.json", "problems").items() if "tried" in problem}
    wanted, since = [sheet for sheet in kept() if sheet["id"] in before], f"{now - datetime.timedelta(hours=HOURS):%Y-%m-%dT%H:%M:%SZ}"
    names = lambda those: list(dict.fromkeys(sheet["repository"]["name"] for sheet in those))   # noqa: E731
    facts = answers(names(wanted), RELEASES, MANY)
    some = [sheet for sheet in wanted if moved(sheet, facts.get(sheet["repository"]["name"]), before[sheet["id"]], since)]
    print(f"{len(facts)} repositories looked at, {len(some)} homebrews whose releases moved")
    files = answers(names(some), FILES, BATCH)
    return [sheet["id"] for sheet in some if news(sheet, files.get(sheet["repository"]["name"]), before[sheet["id"]], tried.get(sheet["id"]))][:MOST]


def read(ids: list[str], out: Path, last: Path, captures: Path | None, now: datetime.datetime) -> bool:
    """Writes the index with these homebrews read again; False, and nothing written, when they bring nothing."""
    index, before, every = collect.whole(last), collect.previous(last), kept()
    wanted, made = [sheet for sheet in every if sheet["id"] in ids and sheet["id"] in before], Path(tempfile.mkdtemp())
    had = collect.previous(last)
    found, wrong = collect.collect(wanted, had, made, last, captures, fresh=0)
    # An author sends the files of a release one after the other: what cannot be read yet is looked at again.
    late = f"{now - datetime.timedelta(minutes=SENDING):%Y-%m-%dT%H:%M:%SZ}"
    failed = {problem["id"] for problem in wrong if "tried" in problem or not problem["shown"]}
    told = [problem for problem in wrong if "tried" in problem and problem["shown"] and problem["tried"] < late]
    stamps = lambda app: [stamp(file) for file in app["files"]]   # noqa: E731
    new = {app["id"]: app for app in found if app["id"] not in failed and stamps(app) != stamps(before[app["id"]])}
    for name, app in new.items():
        print(f"{name:24} " + ", ".join(f"{file['console']} {file['version']}" for file in app["files"]))
    for problem in wrong:
        print(f"::warning title={problem['id']}::{problem['problem']}")
    if not new and not told:
        return False
    listed = {sheet["id"] for sheet in every}
    apps = [new.get(app["id"], app) for app in index["apps"] if app["id"] in listed]
    collect.complete(apps, every, before, f"{now:%Y-%m-%d}")
    out.mkdir(parents=True, exist_ok=True)
    if (last / "pictures").is_dir():
        shutil.copytree(last / "pictures", out / "pictures", dirs_exist_ok=True, ignore=lambda folder, names: new if Path(folder) == last / "pictures" else ())
    for name in new:
        if (made / "pictures" / name).is_dir():
            shutil.copytree(made / "pictures" / name, out / "pictures" / name)
    again = {*new, *(problem["id"] for problem in told)}
    report = [problem for name, problem in collect.previous(last, "report.json", "problems").items() if name not in again]
    report += told + [problem for problem in wrong if problem["id"] in new]
    # Read in full: the daily runs leave them for a while (collect.owed()).
    read = {sheet["id"]: {"at": collect.stamp(now), "sheet": collect.digest(sheet)} for sheet in wanted
            if sheet["id"] in new and new[sheet["id"]] is not had.get(sheet["id"])}
    collect.put(out, {**index, "apps": apps}, len(every), report, last, before, now, read)      # Its date stays: the day all were looked at.
    return True


def runs(workflow: str) -> list[dict]:
    return ask(f"{API}/repos/{PROJECT}/actions/workflows/{workflow}/runs?branch=main&per_page=20")["workflow_runs"]


def busy() -> bool:
    """Whether a daily run is on its way: it reads every homebrew, and publishes over what is done here."""
    return any(run["status"] != "completed" for run in runs("daily.yml"))


def due(now: datetime.datetime) -> bool:
    """Whether the data has something the site was not made with. Not sooner than GAP after its last run began, so that
    releases close to each other are published together."""
    began = next((run["created_at"] for run in runs("site.yml") if run["conclusion"] not in ("cancelled", "skipped")), "")
    data = ask(f"{API}/repos/{PROJECT}/commits/data")["commit"]["committer"]["date"]
    return began < data and began <= f"{now - datetime.timedelta(minutes=GAP):%Y-%m-%dT%H:%M:%SZ}"


def late(last: Path, now: datetime.datetime) -> bool:
    """Whether a daily run is to be started: the day's share of the homebrews has not been read, and the last run is far enough."""
    names = list(collect.previous(last))
    if collect.owed(collect.reading(last), names, now, OLD) < min(STALE, -(-len(names) // collect.TURN)):
        return False
    began = next((run["created_at"] for run in runs("daily.yml") if run["conclusion"] not in ("cancelled", "skipped")), "")
    return began <= f"{now - datetime.timedelta(minutes=APART):%Y-%m-%dT%H:%M:%SZ}"


def say(**values) -> None:
    lines = "".join(f"{name}={str(value).lower() if isinstance(value, bool) else value}\n" for name, value in values.items())
    print(lines, end="")
    if path := os.environ.get("GITHUB_OUTPUT"):
        with open(path, "a", encoding="utf-8") as output:
            output.write(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("look")
    one.add_argument("last", type=Path)
    one.add_argument("--unless-daily", action="store_true")
    one = commands.add_parser("read")
    one.add_argument("out", type=Path)
    one.add_argument("--last", type=Path, required=True)
    one.add_argument("--captures", type=Path)
    one.add_argument("ids", nargs="+")
    commands.add_parser("site")
    options, now = parser.parse_args(), datetime.datetime.now(datetime.UTC)
    if options.command == "site":
        say(site=due(now))
    elif options.command == "read":
        say(changed=read(options.ids, options.out, options.last, options.captures, now))
    elif options.unless_daily and busy():
        print("a daily run is on its way: it sees what is new")
        say(ids="", site=False, daily=False)
    else:
        say(ids=" ".join(look(options.last, now)), site=options.unless_daily and due(now), daily=options.unless_daily and late(options.last, now))
    return 0


if __name__ == "__main__":
    sys.exit(main())
