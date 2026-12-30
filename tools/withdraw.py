#!/usr/bin/env python3
"""Removes a sheet its author, or a rights holder, asked to take down: the sheet
goes, its repository enters withdrawn.json so that nobody adds it again, and the
translations no other sheet uses go with it.

    tools/withdraw.py <id> <issue>
"""
import json
import sys
from pathlib import Path

import aside
import picks
import quality
import sheets


def write(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def withdraw(name: str, issue: int, root: Path = sheets.ROOT) -> None:
    path = next(path for path in sheets.paths(root / "apps") if path.stem == name)
    repository = json.loads(path.read_text(encoding="utf-8"))["repository"]["id"]
    path.unlink()
    for other in sheets.load(root / "apps"):
        # Nobody names it any more. A need that something else also meets stays.
        kept = [{**one, "to": to} for one in other.get("relations", [])
                if (to := [target for target in one["to"] if target != name] if isinstance(one["to"], list) else one["to"])]
        if kept != other.get("relations", []):
            other.pop("relations")
            write(root / sheets.place(other), {**{key: value for key, value in other.items() if key != "reviewed"}, **({"relations": kept} if kept else {}), "reviewed": other["reviewed"]})
    listed = json.loads((root / "withdrawn.json").read_text(encoding="utf-8"))
    if repository not in {entry["repository"] for entry in listed["withdrawn"]}:
        listed["withdrawn"].append({"repository": repository, "issue": issue})
        write(root / "withdrawn.json", listed)
    picks.forget(name, root)
    used = ({text for sheet in sheets.load(root / "apps") for text in sheets.told(sheet)} | {text for part in aside.PARTS for sheet in aside.load(part, root) for text in aside.told(sheet)}
            | {text for one in picks.load(root) for text in picks.told(one)} | set(quality.told()))
    for file in sorted((root / "site" / "summaries").glob("*.json")):
        words = json.loads(file.read_text(encoding="utf-8"))
        if set(words) - used:
            write(file, {english: own for english, own in words.items() if english in used})


def main() -> int:
    if len(sys.argv) != 3 or not sys.argv[2].isdigit():
        sys.exit(__doc__)
    if sys.argv[1] not in {sheet["id"] for sheet in sheets.load()}:
        sys.exit(f"withdraw: no sheet {sys.argv[1]}")
    withdraw(sys.argv[1], int(sys.argv[2]))
    print(f"withdraw: {sys.argv[1]} is out. Commit it as `remove(apps): …`, and close #{sys.argv[2]} with the pull request.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
