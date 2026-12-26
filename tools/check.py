#!/usr/bin/env python3
"""Checks every sheet, without asking anything of the network.

    tools/check.py
    tools/check.py --move     first puts each sheet in its folder
"""
import json
import sys
from pathlib import Path

import aside
import discover
import relations
import sheets


def misplaced(path: Path, sheet: dict, root: Path = sheets.ROOT) -> list[str]:
    """What is wrong with a good sheet's folder, in words."""
    place, here = sheets.place(sheet), path.relative_to(root).as_posix()
    if here == place:
        return []
    console = sheet["files"][0]["console"]
    why = f"the first console of its `files` is {console}"
    if console in sheets.LETTERED and here.split("/")[:3] == place.split("/")[:3]:
        why = f"the sheets of {console} are sorted by the first character of their id, in the ranges of `RANGES` (tools/sheets.py)"
    return [f"is in {here.rpartition('/')[0]}/, but {why}: "
            f"it goes in {place.rpartition('/')[0]}/ (`python3 tools/check.py --move` puts it there)"]


def crowded(root: Path = sheets.ROOT) -> tuple[list[str], list[str]]:
    """The folders of apps/ that GitHub will not list whole, then those that get near it, in words."""
    counts = {}
    for path in sheets.paths(root / "apps"):
        folder = path.parent.relative_to(root).as_posix()
        counts[folder] = counts.get(folder, 0) + 1
    said = lambda folder, count: (f"{folder}/ holds {count} sheets and GitHub lists {sheets.MOST} of a folder: "   # noqa: E731
                                  + ("add its console to `LETTERED` in tools/sheets.py, then `python3 tools/check.py --move` sorts its sheets by ranges of first letters"
                                     if folder.count("/") == 2 else "its range needs cutting in `RANGES` of tools/sheets.py, for every console sorted this way"))
    return ([said(folder, count) for folder, count in sorted(counts.items()) if count > sheets.MOST],
            [said(folder, count) for folder, count in sorted(counts.items()) if sheets.NEAR <= count <= sheets.MOST])


def move(root: Path = sheets.ROOT) -> list[str]:
    """Puts each good sheet in its folder, and says where. One whose place is taken stays."""
    moved = []
    for path in sheets.paths(root / "apps"):
        try:
            sheet = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if sheets.problems(path.stem, sheet) or not misplaced(path, sheet, root) or (root / sheets.place(sheet)).exists():
            continue
        (root / sheets.place(sheet)).parent.mkdir(parents=True, exist_ok=True)
        path.rename(root / sheets.place(sheet))
        moved.append(f"{path.relative_to(root).as_posix()} -> {sheets.place(sheet)}")
    return moved


def main() -> int:
    if sys.argv[1:] not in ([], ["--move"]):
        sys.exit(__doc__)
    if sys.argv[1:]:
        print("\n".join(move()) or "every sheet is in its folder")
    wrong, repositories, linked, ids = [], {}, {}, {}
    refused = sheets.withdrawn()
    for path in sorted((path for path in (sheets.ROOT / "apps").rglob("*") if not path.is_dir()), key=lambda path: path.name):
        try:
            if path.suffix != ".json":
                raise ValueError("only sheets go in apps/")
            text = path.read_text(encoding="utf-8")
            sheet = json.loads(text)
        except ValueError as error:
            wrong.append(f"{path.name}: {error}")
            continue
        found = sheets.problems(path.stem, sheet)
        if path.stem in ids:
            found.append(f"has the id of {ids[path.stem]}")
        ids[path.stem] = path.relative_to(sheets.ROOT).as_posix()
        if not found:
            found += misplaced(path, sheet)
            if text != json.dumps(sheet, indent=2, ensure_ascii=False) + "\n":
                found.append("is not written as `json.dumps(indent=2)` writes it")
            number = sheet["repository"]["id"]
            if number in refused:
                found.append("its author asked to be left out (withdrawn.json)")
            if number in repositories:
                found.append(f"is the same repository as {repositories[number]}")
            repositories[number] = path.name
            linked[path.stem] = sheet
        wrong += [f"{path.name}: {problem}" for problem in found]
    full, near = crowded()
    wrong += full
    for one in near:
        print(f"::warning::{one}")
    wrong += relations.between(linked)
    if aimless := [name for name, sheet in linked.items() if not sheet.get("purposes")]:
        print(f"::warning::no `purposes`, so nothing similar to show: {', '.join(aimless)}")
    wrong += aside.check(repositories, set(linked))
    out = json.loads((sheets.ROOT / "left-out.json").read_text(encoding="utf-8"))["left_out"]
    wrong += [f"left-out.json: {entry} is not {{repository, why}}" for entry in out
              if set(entry) != {"repository", "why"} or not isinstance(entry["repository"], int) or entry["why"] not in discover.REASONS]
    wrong += [f"left-out.json: {number} has a sheet, {repositories[number]}" for number in sorted({entry.get("repository") for entry in out} & set(repositories))]
    print("\n".join(wrong) or f"{len(repositories)} sheets, nothing wrong")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
