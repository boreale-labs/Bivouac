#!/usr/bin/env python3
"""New releases, looked for between two daily runs (.github/workflows/watch.yml).

    tools/watch.py look <data-dir> [--unless-daily]     which homebrews have another file than the index says
    tools/watch.py read <out-dir> --last <data-dir> [--captures <dir>] <id> ...
    tools/watch.py site                                 whether the site is to be made again

`look` only asks GitHub for the last releases of each repository, fifty to a request, and downloads nothing.
`read` reads those homebrews as the daily run does (collect.py), and writes the whole index with them; the others keep
their facts. A repository gone, renamed or archived, a sheet added or removed, notes rewritten: the daily run's.

`look` writes `ids` and `site`, `read` writes `changed` and `site` writes `site` to GITHUB_OUTPUT. Needs GITHUB_TOKEN.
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
BATCH = 50                  # repositories in one request: two points of GitHub's thousand an hour
LOOKED = 2500               # homebrews looked at in one run, a hundred points: with more, each run goes on where the last one stopped
MOST = 60                   # homebrews read in one run; the others wait for the next
SENDING = 60                # minutes an author has to finish a release before a file that cannot be read is a problem
GAP = 30                    # minutes between two publications of the site asked for here

QUERY = """r%d:repository(owner:%s,name:%s){databaseId nameWithOwner releases(first:%d,orderBy:{field:CREATED_AT,direction:DESC}){nodes{
isPrerelease isDraft releaseAssets(first:60){nodes{name size downloadUrl updatedAt}}}}}"""


def stamp(file: dict) -> tuple:
    """What tells a release file from another, or from the same one sent again."""
    return file["url"], file["size"], file["updated"]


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


def turn(wanted: list[dict], now: datetime.datetime) -> list[dict]:
    """Those looked at in this quarter of an hour: all of them, or LOOKED, each quarter the next ones."""
    if len(wanted) <= LOOKED:
        return wanted
    start = int(now.timestamp()) // 900 * LOOKED % len(wanted)
    return (wanted[start:] + wanted[:start])[:LOOKED]


def look(last: Path) -> list[str] | None:
    """The homebrews to read again; None when GitHub answered nothing."""
    before = collect.previous(last)
    tried = {name: problem["tried"] for name, problem in collect.previous(last, "report.json", "problems").items() if "tried" in problem}
    wanted, found, answered = turn([sheet for sheet in kept() if sheet["id"] in before], datetime.datetime.now(datetime.UTC)), [], False
    for start in range(0, len(wanted), BATCH):
        if not room("graphql"):
            print(f"::notice::GitHub's allowance is nearly spent: {len(wanted) - start} homebrews wait for the next run")
            answered = True
            break
        batch = wanted[start:start + BATCH]
        try:
            facts = collect.repositories(list(dict.fromkeys(sheet["repository"]["name"] for sheet in batch)), QUERY, RECENT, BATCH)
        except (OSError, ValueError) as error:
            print(f"::warning::{len(batch)} homebrews could not be looked at ({error})")
            continue
        answered = True
        found += [sheet["id"] for sheet in batch if news(sheet, facts.get(sheet["repository"]["name"]), before[sheet["id"]], tried.get(sheet["id"]))]
    return found[:MOST] if answered or not wanted else None


def read(ids: list[str], out: Path, last: Path, captures: Path | None, now: datetime.datetime) -> bool:
    """Writes the index with these homebrews read again; False, and nothing written, when they bring nothing."""
    index, before, every = collect.whole(last), collect.previous(last), kept()
    wanted, made = [sheet for sheet in every if sheet["id"] in ids and sheet["id"] in before], Path(tempfile.mkdtemp())
    found, wrong = collect.collect(wanted, collect.previous(last), made, last, captures, fresh=0)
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
    collect.put(out, {**index, "apps": apps}, len(every), report, last, before, now)      # Its date stays: the day all were read.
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
        say(ids="", site=False)
    else:
        ids = look(options.last)
        if ids is None:
            return 1
        say(ids=" ".join(ids), site=options.unless_daily and due(now))
    return 0


if __name__ == "__main__":
    sys.exit(main())
