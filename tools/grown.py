#!/usr/bin/env python3
"""A copy of the data branch with more homebrews than there are, to see what the site would weigh, how many files it
would have and how long it would take to build and to check with them (site/README.md, "Weight").

The homebrews added are twins of real ones, taken at random, each under a name and an author of its own: as heavy as
the real ones, in every language. Nothing of it is ever published, and no workflow runs this.

    python3 tools/grown.py <data> <copy> [<homebrews>]
    python3 tools/build_site.py <site> <copy>
    python3 tools/check_site.py <site>
"""
import copy
import json
import os
import random
import sys
from pathlib import Path

AIM = 10000                 # the homebrews the copy has, when none is asked for: check_site.py's


def twin(app: dict, at: int) -> dict:
    """A homebrew like `app`, the `at`th made of it: its own id, its own repository and its own author."""
    one, mark = copy.deepcopy(app), f"twin{at}"
    one["id"] = f"{app['id']}-{mark}"
    one["owner"] = {**app["owner"], "login": f"{app['owner']['login']}-{mark}", "id": -(app["owner"]["id"] * 100 + at)}
    one["repository"] = {**app["repository"], "name": f"{one['owner']['login']}/{app['repository']['name'].split('/')[-1]}", "id": -(app["repository"]["id"] * 100 + at)}
    return one


def grow(index: dict, many: int) -> int:
    """Twins added to the index until it has `many` homebrews, the same ones each time; how many were added."""
    real, added = list(index["apps"]), 0
    while len(index["apps"]) < many:
        taken = random.Random(added).sample(real, min(len(real), many - len(index["apps"])))
        index["apps"] += [twin(app, added // len(real) + 1) for app in taken]
        added += len(taken)
    return added


def main() -> None:
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    data, there = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
    many = int(sys.argv[3]) if len(sys.argv) == 4 else AIM
    there.mkdir(parents=True)
    index = json.loads((data / "index.json").read_text(encoding="utf-8"))
    had = len(index["apps"])
    added = grow(index, many)
    (there / "index.json").write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
    # The rest as it is: the journal, and the pictures of the real ones. A twin has none, as a homebrew just listed.
    for path in data.iterdir():
        if path.name not in ("index.json", ".git"):
            os.symlink(path, there / path.name, target_is_directory=path.is_dir())
    print(f"grown: {had} homebrews and {added} twins in {there}")


if __name__ == "__main__":
    main()
