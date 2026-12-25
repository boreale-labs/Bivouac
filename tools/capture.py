#!/usr/bin/env python3
"""Bivouac's own captures: the PC version some homebrew has, built from its
source at the version of the index, run without a console, and photographed.

    tools/capture.py <out-dir> --data <data-dir> [--last <captures-dir>] [--only <id> ...]
    tools/capture.py --packages --data <data-dir> [--last <captures-dir>] [--only <id> ...]

The second writes the Ubuntu packages needed by the recipes that would run.

One recipe a homebrew, tools/captures/<id>.sh: it runs in the project's source,
on a screen of 1280 by 720, and leaves up to four PNG in $OUT, numbered from 1.
Writes captures.json and <id>/<n>.png, the content of the `captures` branch.
A recipe runs again when the homebrew has a new version or the recipe changed;
one that fails leaves the last captures, and their version says which.

It builds and runs other people's code: only where there is no secret and no
right to write (the `capture` job of .github/workflows/captures.yml).
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageStat

SCHEMA = 1
RECIPES = Path(__file__).resolve().parent / "captures"
COMMON = RECIPES / "common.bash"
MOST = 4
PATIENCE = 30 * 60               # seconds, for one recipe
NARROWEST = 640


def recipes(only: list[str] | None) -> dict[str, Path]:
    return {path.stem: path for path in sorted(RECIPES.glob("*.sh")) if not only or path.stem in only}


def packages(path: Path) -> list[str]:
    return [name for line in re.findall(r"^# packages: (.+)$", path.read_text(encoding="utf-8"), re.MULTILINE) for name in line.split()]


def key(path: Path) -> str:
    """What a recipe is, with what it shares with the others: another one runs again."""
    return hashlib.sha256(COMMON.read_bytes() + path.read_bytes()).hexdigest()


def due(path: Path, app: dict, old: dict | None) -> bool:
    return not old or (old["version"], old["recipe"]) != (app["files"][0]["version"], key(path))


def said(folder: Path | None, file: str) -> dict:
    """A JSON file of a folder; nothing when it is not there or of another schema."""
    try:
        data = json.loads((folder / file).read_text(encoding="utf-8")) if folder else {}
    except (OSError, ValueError):
        return {}
    return data if data.get("schema") == SCHEMA else {}


def blank(path: Path) -> bool:
    """A picture too small, or of one colour: the program had drawn nothing."""
    with Image.open(path) as image:
        return image.width < NARROWEST or max(ImageStat.Stat(image.convert("RGB")).stddev) < 4


def run(recipe: Path, repository: str, version: str, out: Path) -> None:
    """Runs a recipe in the source of that version; raises when it leaves no capture worth showing."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:       # A browser may still be writing in it.
        source, home = Path(folder, "source"), Path(folder, "home")
        home.mkdir()
        # Nothing of this machine's environment goes to the program but what it takes to run.
        environment = {"PATH": os.environ["PATH"], "LANG": "C.UTF-8", "TZ": "UTC", "HOME": str(home), "OUT": str(out.resolve()), "VERSION": version,
                       "LIBGL_ALWAYS_SOFTWARE": "1", "SDL_AUDIODRIVER": "dummy", "SDL_AUDIO_DRIVER": "dummy", "GIT_TERMINAL_PROMPT": "0",
                       **{name: os.environ[name] for name in ("HTTPS_PROXY", "SSL_CERT_FILE") if name in os.environ}}
        subprocess.run(["git", "clone", "--quiet", "--depth", "1", "--recurse-submodules", "--shallow-submodules", "--branch", version,
                        f"https://github.com/{repository}", source], check=True, timeout=600, env=environment)
        subprocess.run(["timeout", "--kill-after=10", str(PATIENCE), "xvfb-run", "--auto-servernum", "--server-args=-screen 0 1280x720x24",
                        "bash", "--norc", "-euo", "pipefail", "-c", 'source "$1"; source "$2"', "recipe", COMMON, recipe], check=True, cwd=source, env=environment)
    found = sorted(out.glob("*.png"))
    if not 0 < len(found) <= MOST:
        raise ValueError(f"{len(found)} captures")
    if any(map(blank, found)):
        raise ValueError("a capture shows nothing")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path, nargs="?")
    parser.add_argument("--data", type=Path)
    parser.add_argument("--last", type=Path)
    parser.add_argument("--only", nargs="+", metavar="ID")
    parser.add_argument("--packages", action="store_true")
    options = parser.parse_args()
    wanted = recipes(options.only)
    if not options.data or not (options.out or options.packages):
        parser.error("--data is needed, and <out-dir>")
    apps = {app["id"]: app for app in said(options.data, "index.json").get("apps", [])}
    known, made, failed = said(options.last, "captures.json").get("apps", {}), {}, []
    if options.packages:
        print(" ".join(sorted({one for name, path in wanted.items() if name in apps and due(path, apps[name], known.get(name)) for one in packages(path)})))
        return 0
    for name, path in wanted.items():
        if name not in apps:                 # No longer in the index: its captures go.
            print(f"{name:20} not in the index")
            continue
        version = apps[name]["files"][0]["version"]
        old, folder = known.get(name), options.out / name
        if due(path, apps[name], old):
            folder.mkdir(parents=True, exist_ok=True)
            print(f"::group::{name} {version}", flush=True)
            try:
                run(path, apps[name]["repository"]["name"], version, folder)
                made[name] = {"version": version, "taken": datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d"), "recipe": key(path),
                              "files": [f"{name}/{file.name}" for file in sorted(folder.glob("*.png"))]}
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                shutil.rmtree(folder)
                failed.append(name)
                print(f"::endgroup::\n::warning title={name}::no capture of {version}: {error}", flush=True)
            else:
                print("::endgroup::")
        if name not in made and old:
            shutil.copytree(options.last / name, folder, dirs_exist_ok=True)
            made[name] = old
        if name in made:
            print(f"{name:20} {made[name]['version']:16} {made[name]['taken']}  {len(made[name]['files'])}", flush=True)
    options.out.mkdir(parents=True, exist_ok=True)
    (options.out / "captures.json").write_text(json.dumps({"schema": SCHEMA, "apps": made}, indent=1) + "\n", encoding="utf-8")
    # Asked for by name, as a pull request does: a failure is an error there.
    return 1 if options.only and failed else 0


if __name__ == "__main__":
    sys.exit(main())
