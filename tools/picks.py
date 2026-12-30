#!/usr/bin/env python3
"""Collections (docs/collections.md): a few homebrews picked for one occasion, such as a
first evening with a console. Written by hand in collections/, proposed by pull request.

    tools/picks.py --added <commit> <index.json>

checks that what the collections gained since <commit> is looked after, as the index says.
What holds without the network is in check.py.

A homebrew that is archived after it was picked breaks nothing: its collection says so, or
shows the others, and the run that finds it says so once, in the `data-alert` issue.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import sheets

SCHEMA = 1
FIELDS = {"schema", "id", "title", "summary", "homebrews", "reviewed"}
FEWEST, MOST = 2, 12
TITLE, LINE = 60, 140
LEFT = ("archived", "unmaintained")
ID = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
DAY = re.compile(r"20\d\d-[01]\d-[0-3]\d")


def load(root: Path = sheets.ROOT) -> list[dict]:
    """The collections, by id. One of a newer schema counts as absent."""
    found = [json.loads(path.read_text(encoding="utf-8")) for path in sorted((root / "collections").glob("*.json"))]
    return [one for one in found if one.get("schema") == SCHEMA]


def told(one: dict) -> list[str]:
    """Its texts, which are translated in site/summaries/."""
    return [one["title"], one["summary"], *(picked["why"] for picked in one["homebrews"])]


def line(value: object, most: int) -> bool:
    return isinstance(value, str) and bool(value.strip()) and value == value.strip() and len(value) <= most and not sheets.ADDRESS.search(value)


def problems(name: str, one: object) -> list[str]:
    """What is wrong with a collection, in words."""
    if not isinstance(one, dict):
        return ["is not an object"]
    wrong = [f"misses `{field}`" for field in sorted(FIELDS - set(one))] + [f"has an unknown field `{field}`" for field in sorted(set(one) - FIELDS)]
    if wrong:
        return wrong
    if one["schema"] != SCHEMA:
        wrong.append(f"`schema` must be {SCHEMA}")
    if one["id"] != name or not ID.fullmatch(str(one["id"])):
        wrong.append("`id` must be the file's name, in lowercase letters, digits and hyphens")
    for field, most in (("title", TITLE), ("summary", LINE)):
        if not line(one[field], most) or one[field].endswith("."):
            wrong.append(f"`{field}` must be a line of {most} characters at most, without a full stop or an e-mail address")
    if not isinstance(one["reviewed"], str) or not DAY.fullmatch(one["reviewed"]):
        wrong.append("`reviewed` must be a day, YYYY-MM-DD")
    picked = one["homebrews"]
    if not isinstance(picked, list) or not FEWEST <= len(picked) <= MOST or not all(
            isinstance(entry, dict) and set(entry) == {"id", "why"} and isinstance(entry["id"], str) and line(entry["why"], LINE) and not entry["why"].endswith(".") for entry in picked):
        wrong.append(f"`homebrews` is a list of {FEWEST} to {MOST} {{id, why}}: `why` is a line of {LINE} characters at most, without a full stop")
    elif len({entry["id"] for entry in picked}) != len(picked):
        wrong.append("`homebrews` names one twice")
    return wrong


def check(homebrews: set, root: Path = sheets.ROOT) -> list[str]:
    """What is wrong in collections/. `homebrews` are the ids that have a sheet."""
    wrong = []
    for path in sorted(path for path in (root / "collections").rglob("*") if path.is_file()):
        name = path.relative_to(root).as_posix()
        try:
            if path.suffix != ".json" or path.parent != root / "collections":
                raise ValueError("only collections go in collections/, as <id>.json")
            text = path.read_text(encoding="utf-8")
            one = json.loads(text)
        except ValueError as error:
            wrong.append(f"{name}: {error}")
            continue
        found = problems(path.stem, one)
        if not found:
            if text != json.dumps(one, indent=2, ensure_ascii=False) + "\n":
                found.append("is not written as `json.dumps(indent=2)` writes it")
            found += [f"picks {entry['id']}, which has no sheet" for entry in one["homebrews"] if entry["id"] not in homebrews]
        wrong += [f"{name}: {problem}" for problem in found]
    return wrong


def left(index: dict) -> set:
    """The ids nobody looks after any more, and those that are gone."""
    return ({app["id"] for app in index["apps"] if (app.get("upkeep") or {}).get("state") in LEFT}
            | {entry["id"] for entry in index.get("archived") or []})


def neglected(before: list, now: list, index: dict) -> list[str]:
    """What was added to a collection although nobody looks after it."""
    held, gone = {(one["id"], entry["id"]) for one in before for entry in one["homebrews"]}, left(index)
    return [f"collections/{one['id']}.json: {entry['id']} is archived or no longer maintained, pick another"
            for one in now for entry in one["homebrews"] if (one["id"], entry["id"]) not in held and entry["id"] in gone]


def fallen(collections: list, last: dict, index: dict) -> list[str]:
    """Those picked that nobody looks after since the last run: said the day it starts (new.md)."""
    held = {}
    for one in collections:
        for entry in one["homebrews"]:
            held.setdefault(entry["id"], []).append(f"collections/{one['id']}.json")
    return [f"- **{name}**: archived, unmaintained or gone, and picked in {', '.join(held[name])}: pick another\n"
            for name in sorted((left(index) - left(last)) & set(held))]


def at(commit: str, root: Path = sheets.ROOT) -> list[dict]:
    """The collections as they were at a commit."""
    git = lambda *given: subprocess.run(["git", "-C", str(root), *given], check=True, capture_output=True, text=True, encoding="utf-8").stdout   # noqa: E731
    found = [json.loads(git("show", f"{commit}:{name}")) for name in git("ls-tree", "--name-only", commit, "collections/").split()]
    return [one for one in found if one.get("schema") == SCHEMA]


def forget(name: str, root: Path = sheets.ROOT) -> None:
    """Takes a homebrew out of every collection (withdraw.py). One that would have too few goes."""
    for one in load(root):
        kept = [entry for entry in one["homebrews"] if entry["id"] != name]
        if len(kept) == len(one["homebrews"]):
            continue
        path = root / "collections" / f"{one['id']}.json"
        if len(kept) < FEWEST:
            path.unlink()
        else:
            path.write_text(json.dumps({**one, "homebrews": kept}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    if len(sys.argv) != 4 or sys.argv[1] != "--added":
        sys.exit(__doc__)
    wrong = neglected(at(sys.argv[2]), load(), json.loads(Path(sys.argv[3]).read_text(encoding="utf-8")))
    print("\n".join(wrong) or "what the collections gained is looked after")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
