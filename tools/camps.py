"""The camps' gallery (site/README.md, "Camps"): the camps that visitors chose to show.

A camp is published by an issue of the form .github/ISSUE_TEMPLATE/camp.yml, which the camp's page fills in.
Only its homebrews are read, and only those the catalogue lists: nothing that a person wrote is ever shown,
so there is nothing to moderate. One account has one camp, its latest; closing the issue takes it down.
.github/workflows/camps.yml writes them in one file on the branch `camps`, which a visitor's browser reads
(site/assets/camps.js): the site is not published again for a camp.

Usage: tools/camps.py answer <number> --index index.json
       tools/camps.py gather <camps.json> --index index.json [--before camps.json]
(GITHUB_TOKEN must read this repository's issues, and write them to answer)
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

import github
import issues

SCHEMA = 1
LABEL = "camp"                  # the form's label
FIELD = "Camp"                  # the form's question
FEWEST = 3                      # homebrews that make a camp worth showing
MOST = 100                      # of one camp
SHOWN = 300                     # camps in the file, the latest
ENOUGH = 10                     # camps before any homebrew is said to be preferred
SHARED_BY = 3                   # camps a homebrew is in before it is one of them
PREFERRED = 8
PART = re.compile(r"([a-z0-9]+)=([a-z0-9,-]+)")
GALLERY = "https://bivouac.boreale.dev/camps/"


def catalogue(index: dict) -> dict:
    """{(console, id): name} of the homebrews listed today."""
    return {(file["console"], app["id"]): app["name"] for app in index.get("apps", []) for file in app["files"]}


def recognised(body: str | None, known: dict) -> list:
    """[[console, id, name]] of the camp an issue holds, as its link writes it: `switch=jksv,sphaira&ps5=websrv`,
    alone or in a whole address. What the catalogue does not list is left out."""
    said = issues.answers(body).get(FIELD, "")
    found = {}
    for console, names in PART.findall(unquote(said)):
        for name in names.split(","):
            if (console, name) in known:
                found[console, name] = [console, name, known[console, name]]
    return list(found.values())[:MOST]


def labelled(issue: dict) -> bool:
    return any(label["name"] == LABEL for label in issue["labels"]) and "pull_request" not in issue


def open_camps(ask=github.ask) -> list:
    """Every open issue of a camp, the latest first."""
    found = []
    for page in range(1, 51):
        batch = ask(f"{github.API}/repos/{github.PROJECT}/issues?labels={LABEL}&state=open&per_page=100&page={page}")
        found += [issue for issue in batch if labelled(issue)]
        if len(batch) < 100:
            break
    return sorted(found, key=lambda issue: issue["number"], reverse=True)


def gather(listed: list, known: dict) -> dict:
    """The file the browser reads: one camp an account, and the homebrews found in several."""
    camps, seen = [], set()
    for issue in listed:
        user = issue.get("user") or {}
        if user.get("type") != "User" or user["id"] in seen:
            continue
        if len(apps := recognised(issue["body"], known)) < FEWEST:
            continue
        seen.add(user["id"])
        camps.append({"by": user["login"], "at": issue["created_at"][:10], "url": issue["html_url"], "apps": apps})
    preferred = []
    if len(camps) >= ENOUGH:
        counted = Counter((console, name) for camp in camps for console, name, _ in camp["apps"])
        ranked = sorted((key for key, many in counted.items() if many >= SHARED_BY), key=lambda key: (-counted[key], known[key].lower(), key))
        preferred = [[console, name, known[console, name], counted[console, name]] for console, name in ranked[:PREFERRED]]
    return {"schema": SCHEMA, "camps": camps[:SHOWN], "preferred": preferred}


def close(number: int, why: str, ask=github.ask) -> None:
    ask(f"{github.API}/repos/{github.PROJECT}/issues/{number}", {"state": "closed", "state_reason": why}, method="PATCH")


def answer(number: int, known: dict, ask=github.ask, say=issues.say) -> str:
    """Says on the issue what becomes of it. One that shows no camp is closed, and so are the account's earlier ones."""
    issue = ask(f"{github.API}/repos/{github.PROJECT}/issues/{number}")
    if not labelled(issue) or issue["state"] != "open":
        return "nothing to answer"
    apps = recognised(issue["body"], known)
    if len(apps) < FEWEST:
        say(number, f"This camp is not shown: the gallery takes at least {FEWEST} homebrews that Bivouac lists, and {len(apps)} "
                    "were read here. Open your camp on the site and publish it again.")
        close(number, "not_planned", ask)
        return "not shown"
    say(number, f"Your camp joins [the gallery]({GALLERY}) in a few minutes, with {len(apps)} homebrews and your GitHub name. "
                "Nothing else written here is shown.\n\n**To take it down, close this issue.** To change it, publish your camp "
                "again from the site: the new one replaces this one.")
    for other in open_camps(ask):
        if other["number"] < number and other["user"]["id"] == issue["user"]["id"]:
            say(other["number"], f"Replaced by #{number}.")
            close(other["number"], "completed", ask)
    return f"shown, {len(apps)} homebrews"


def read(path: str | None) -> dict:
    """A JSON file; {} when there is none, or it cannot be read."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8")) if path else {}
    except (OSError, ValueError):
        return {}


def main() -> None:
    parser = argparse.ArgumentParser(usage=__doc__)
    parser.add_argument("what", choices=("answer", "gather"))
    parser.add_argument("target")
    parser.add_argument("--index")
    parser.add_argument("--before")
    options = parser.parse_args()
    known = catalogue(read(options.index))
    # Without the catalogue, every camp would look empty: nothing is closed, nothing is written.
    if not known:
        raise SystemExit("camps: no catalogue to read them against")
    if options.what == "answer":
        print(f"#{int(options.target)}: {answer(int(options.target), known)}")
        return
    # A file of a newer shape is neither read nor written over.
    if read(options.before).get("schema", SCHEMA) > SCHEMA:
        print("camps: the file there is newer, left as it is")
        Path(options.target).write_text(Path(options.before).read_text(encoding="utf-8"), encoding="utf-8")
        return
    found = gather(open_camps(), known)
    Path(options.target).write_text(json.dumps(found, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
    print(f"camps: {len(found['camps'])} shown")


if __name__ == "__main__":
    main()
