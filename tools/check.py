#!/usr/bin/env python3
"""Checks every sheet, without asking anything of the network.

    tools/check.py
"""
import json
import sys

import discover
import relations
import sheets


def main() -> int:
    wrong, repositories, linked = [], {}, {}
    refused = sheets.withdrawn()
    for path in sorted((sheets.ROOT / "apps").iterdir()):
        try:
            if path.suffix != ".json":
                raise ValueError("only sheets go in apps/")
            text = path.read_text(encoding="utf-8")
            sheet = json.loads(text)
        except ValueError as error:
            wrong.append(f"{path.name}: {error}")
            continue
        found = sheets.problems(path.stem, sheet)
        if not found:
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
    wrong += relations.between(linked)
    if aimless := [name for name, sheet in linked.items() if not sheet.get("purposes")]:
        print(f"::warning::no `purposes`, so nothing similar to show: {', '.join(aimless)}")
    aside = json.loads((sheets.ROOT / "left-out.json").read_text(encoding="utf-8"))["left_out"]
    wrong += [f"left-out.json: {entry} is not {{repository, why}}" for entry in aside
              if set(entry) != {"repository", "why"} or not isinstance(entry["repository"], int) or entry["why"] not in discover.REASONS]
    wrong += [f"left-out.json: {number} has a sheet, {repositories[number]}" for number in sorted({entry.get("repository") for entry in aside} & set(repositories))]
    print("\n".join(wrong) or f"{len(repositories)} sheets, nothing wrong")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
