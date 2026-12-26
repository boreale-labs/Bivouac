"""Adds to a copy of the data branch the companions and the lab's projects of this checkout that it does not have yet.

A pull request that adds some is then built with all of them, and a page they make too heavy is seen before the merge, not
when the daily run has read them. Their facts are made up, as long as real ones: nothing here is ever published.

    python3 tools/expected.py data
"""
import json
import sys
from pathlib import Path

import aside

TAG, DAY, SIZE, DIGEST = "v1.0.0", "2026-01-01", 1_000_000, "0" * 64


def repository(sheet: dict) -> dict:
    """What GitHub would answer: one release, with a file for each pattern of the sheet."""
    url = f"https://github.com/{sheet['repository']['name']}"
    names = [file["file"].replace("*", TAG) for file in sheet.get("files", []) if "file" in file]
    assets = [{"name": name, "downloadUrl": f"{url}/releases/download/{TAG}/{name}", "size": SIZE, "digest": f"sha256:{DIGEST}"} for name in names]
    release = {"isDraft": False, "isPrerelease": False, "url": f"{url}/releases/tag/{TAG}", "tagName": TAG, "publishedAt": DAY, "releaseAssets": {"nodes": assets}}
    return {"url": url, "licenseInfo": None, "stargazerCount": 0, "pushedAt": DAY, "isArchived": False, "releases": {"nodes": [release]}}


def add(index: dict, root: Path = aside.sheets.ROOT) -> dict:
    """{part: how many were added} to the index."""
    added = {}
    for part in aside.PARTS:
        held = index.setdefault(part, [])
        had = {one["id"] for one in held}
        new = [aside.facts(part, sheet, repository(sheet))[0] for sheet in aside.load(part, root) if sheet["id"] not in had]
        held += new
        added[part] = len(new)
    return added


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    path = Path(sys.argv[1]) / "index.json"
    index = json.loads(path.read_text(encoding="utf-8"))
    print(f"expected: {add(index)}")
    path.write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
