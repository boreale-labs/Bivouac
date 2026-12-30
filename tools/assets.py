#!/usr/bin/env python3
"""Bivouac's pictures, served apart (docs/assets.md): the icons and captures of
the data branch and the picture of each sheet's shared link, at
https://assets.bivouac.boreale.dev/, the GitHub Pages of boreale-labs/bivouac-assets.
That repository holds no picture: its workflow runs this and publishes what it makes.

    tools/assets.py build <out-dir> <data-dir>      pictures/, share/ and have.json
    tools/assets.py stamp <data-dir>                what have.json's `stamp` would be, without drawing anything
    tools/assets.py missing <have.json> <data-dir>  the pictures of the data that have.json does not name, one a line

<data-dir> holds index.json and pictures/ (docs/format.md). Drawing needs Pillow
and library/boreale-site; `stamp` and `missing` need neither.
"""
import hashlib
import json
import multiprocessing
import re
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "library" / "boreale-site"), str(ROOT / "tools")]

ADDRESS = "https://assets.bivouac.boreale.dev/"
SCHEMA = 1
NAME = r"pictures/[\w-]+/[\w-]+\.webp"
# What a picture of a shared link is drawn from, besides the index: a change to one of these draws them all again.
DRAWN_BY = ("tools/share.py", "tools/site_art.py", "tools/colours.py", "site/assets/icon-192.png",
            "library/boreale-site/assets/fonts/sora.woff2", "library/boreale-site/assets/fonts/figtree.woff2")
MANY = 60                   # homebrews from which the pictures are drawn side by side


def read(data: Path) -> dict:
    index = json.loads((data / "index.json").read_text(encoding="utf-8"))
    if index.get("schema") != 1:
        sys.exit(f"{data / 'index.json'}: schema {index.get('schema')}, this tool reads 1")
    return index


def pictures(index: dict, data: Path, online=lambda path: True) -> list[str]:
    """Each homebrew's pictures cut down to those that are in `data`, and `online`: one that is not there is not shown.
    Their paths."""
    paths = []
    # An archived homebrew keeps showing its own.
    for app in [*index["apps"], *(entry["kept"] for entry in index.get("archived") or [] if entry.get("kept"))]:
        found = app.get("pictures") or {}
        there = lambda one: one and all(re.fullmatch(NAME, one[key]) and (data / one[key]).is_file() and online(one[key])   # noqa: E731
                                        for key in ("file", "small") if key in one)
        kept = {"icon": found.get("icon") if there(found.get("icon")) else None, "shots": [shot for shot in found.get("shots") or [] if there(shot)],
                "elsewhere": found.get("elsewhere")}
        app["pictures"] = kept if any(kept.values()) else None
        for one in filter(None, [kept["icon"], *kept["shots"]]):
            paths += sorted({one["file"], one.get("small", one["file"])})
    return paths


def named(held: dict) -> set:
    """The pictures a have.json names. One of a later schema is not read: it names none."""
    if held.get("schema") != SCHEMA:
        return set()
    return {f"pictures/{name}/{file}" for name, files in (held.get("pictures") or {}).items() for file in files}


def shared(held: dict) -> set:
    """The ids of the homebrews whose shared link has its picture, by the same rule."""
    return set(held.get("share") or ()) if held.get("schema") == SCHEMA else set()


def published(index: dict, data: Path, held: dict | None) -> list[str]:
    """pictures(), cut down again to what `held` names when there is one: a picture that is not online is not shown."""
    there = None if held is None else named(held)
    return pictures(index, data, lambda path: there is None or path in there)


def copy(out: Path, paths: list[str], data: Path) -> None:
    for path in paths:
        (out / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(data / path, out / path)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stamp(index: dict, paths: list[str], data: Path) -> str:
    """What says that nothing is to be published again: the pictures, what each shared link's picture shows, and what draws it."""
    from colours import night
    from site_parts import lit
    said = hashlib.sha256()
    for path in sorted(paths):
        said.update(f"{path} {digest(data / path)}\n".encode())
    for app in sorted(index["apps"], key=lambda app: app["id"]):
        icon = (app.get("pictures") or {}).get("icon")
        said.update(json.dumps([app["id"], app["name"], [one["console"] for one in app["files"]], app["repository"]["name"].split("/")[0],
                                lit(app), night(app), icon and icon["file"]], ensure_ascii=False).encode())
    for path in DRAWN_BY:
        said.update(f"{path} {digest(ROOT / path)}\n".encode())
    return said.hexdigest()


def have(index: dict, paths: list[str], shared: set, data: Path) -> dict:
    """have.json: what is published, for the site to name nothing else (docs/assets.md)."""
    held = {}
    for path in paths:
        _, name, file = path.split("/")
        held.setdefault(name, []).append(file)
    return {"schema": SCHEMA, "date": index["date"], "stamp": stamp(index, paths, data),
            "pictures": {name: sorted(files) for name, files in sorted(held.items())}, "share": sorted(shared)}


def build(out: Path, index: dict, data: Path) -> dict:
    """The whole of it in `out`; what have.json says."""
    import share
    index = dict(index, apps=[dict(app) for app in index["apps"]])
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    paths = pictures(index, data)
    copy(out, paths, data)
    if len(index["apps"]) >= MANY:
        with ProcessPoolExecutor(mp_context=multiprocessing.get_context("fork")) as pool:
            shared = share.draw(out, index, pool.map, data)
    else:
        shared = share.draw(out, index, map, data)
    held = have(index, paths, shared, data)
    (out / "have.json").write_text(json.dumps(held, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    return held


def missing(held: dict, index: dict, data: Path) -> list[str]:
    """The pictures of the data that are not published yet. A have.json of a later schema names none: all are missing."""
    there = named(held)
    return [path for path in pictures(dict(index, apps=[dict(app) for app in index["apps"]]), data) if path not in there]


def main() -> None:
    if len(sys.argv) == 4 and sys.argv[1] == "build":
        out, data = map(Path, sys.argv[2:])
        held = build(out, read(data), data)
        total = sum(path.stat().st_size for path in out.rglob("*") if path.is_file())
        print(f"assets: {sum(map(len, held['pictures'].values()))} pictures of {len(held['pictures'])} homebrews, {len(held['share'])} shared links' pictures, {total / 1e6:.1f} MB in {out}")
    elif len(sys.argv) == 3 and sys.argv[1] == "stamp":
        data = Path(sys.argv[2])
        index = read(data)
        print(stamp(index, pictures(index, data), data))
    elif len(sys.argv) == 4 and sys.argv[1] == "missing":
        data = Path(sys.argv[3])
        sys.stdout.write("".join(f"{path}\n" for path in missing(json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")), read(data), data)))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
