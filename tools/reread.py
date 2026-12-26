"""The sheets a pull request makes the CI collect again, one id per line.

A sheet that changes, not one only moved to another folder. Where nothing
changes but `touches`, what a person read in the code, there is nothing to
collect again: collect.py copies it as it is. SAMPLE of those are read all the
same, always the same ones, so that the way from sheet to index stays tried.

    python3 tools/reread.py [before after]
"""

import hashlib
import json
import subprocess
import sys

SAMPLE = 20


def same_but_touches(before: str, after: str) -> bool:
    """Whether two versions of a sheet differ by `touches` alone. One that does not parse does not."""
    try:
        old, new = json.loads(before), json.loads(after)
    except ValueError:
        return False
    if not isinstance(old, dict) or not isinstance(new, dict):
        return False
    old.pop("touches", None)
    new.pop("touches", None)
    return old == new


def chosen(sheets: dict[str, tuple[str | None, str]]) -> list[str]:
    """The ids to collect, of {id: (the sheet before, None when it is new, and after)}."""
    light = {one for one, (before, after) in sheets.items() if before is not None and same_but_touches(before, after)}
    kept = sorted(light, key=lambda one: hashlib.sha256(one.encode()).hexdigest())[:SAMPLE]
    return sorted((sheets.keys() - light) | set(kept))


def git(*words: str) -> str:
    return subprocess.run(["git", *words], check=True, capture_output=True, text=True, encoding="utf-8").stdout


def changed(before: str, after: str) -> dict[str, tuple[str | None, str]]:
    """The sheets that differ between two commits, deleted and only moved ones left out."""
    found = {}
    for line in git("diff", "--name-status", "--no-renames", "--diff-filter=AM", before, after, "--", "apps").splitlines():
        status, path = line.split("\t", 1)
        if path.endswith(".json"):
            found[path] = status
    moved = {line.split("\t")[2] for line in git("diff", "--name-status", "-M100%", "--diff-filter=R", before, after, "--", "apps").splitlines()}
    return {path.rsplit("/", 1)[1].removesuffix(".json"): (git("show", f"{before}:{path}") if status == "M" else None, git("show", f"{after}:{path}"))
            for path, status in found.items() if path not in moved}


if __name__ == "__main__":
    refs = sys.argv[1:3] if len(sys.argv) > 2 else ["HEAD^1", "HEAD"]
    for one in chosen(changed(*refs)):
        print(one)
