"""Bivouac's index as a source in the open format (docs/source.md), under
api/1/ of the site: the same facts, cut so that a console loads little."""
import fnmatch
from pathlib import Path

import quality
import source
from content import ROOTS

ABOUT = {
    "id": "dev.boreale.bivouac",
    "name": "Bivouac",
    "about": "Homebrew for Nintendo, PlayStation and Xbox consoles, webOS and Tizen televisions, each accepted by a person and read again every day",
}
# What moves every day without anything new to say: left to stats.json, so that a sheet's `rev` only
# changes with something to show.
MOVING = ("stars", "pushed")


def folder(said: dict, programs: list[dict]) -> dict | None:
    """What a sheet says, with the real name of a `from` that changes with the version (`Lamp-*/`)."""
    if "*" not in said.get("from", ""):
        return said
    tops = {path.split("/")[0] + "/" for path in (program["path"].removeprefix("./") for program in programs) if "/" in path}
    found = [top for top in tops if fnmatch.fnmatchcase(top, said["from"])]
    return {**said, "from": found[0]} if len(found) == 1 else None


def install(file: dict) -> dict | None:
    """Where a file goes on the SD card: its sheet's word, else what its
    kind or its folders say; None when they do not."""
    if file.get("install"):
        return folder(file["install"], file.get("programs") or [])
    if file["console"] not in source.CARDS:
        return None
    name = file["name"].lower()
    if name.endswith(".nro"):
        return {"how": "file", "to": f"switch/{file['name']}"}
    if name.endswith(".ovl"):
        return {"how": "file", "to": f"switch/.overlays/{file['name']}"}
    # An archive for two consoles does not say what of it is shared: a person does, in the sheet.
    if not name.endswith((".zip", ".7z")) or file.get("wanted") or not file.get("programs") or not file.get("inside"):
        return None
    starts = set()
    for program in file["programs"]:
        parts = program["path"].removeprefix("./").split("/")      # Some archives write every path from `./`.
        at = next((i for i, part in enumerate(parts[:-1][:3]) if part.lower() in ROOTS), None)
        starts.add(None if at is None else "".join(part + "/" for part in parts[:at]))
    if len(starts) != 1 or None in starts:
        return None
    start = starts.pop()
    top = start.split("/")[0]
    # The folders only: a README or a license at the archive's root has no place on the card.
    take = sorted({place["path"].split("/")[0] + "/" for place in file["inside"]["places"] if "/" in place["path"]} - {f"{top}/"})
    return {"how": "archive", "from": start, "take": take} if take else None


def sheet(app: dict) -> dict:
    """A homebrew as a source says it."""
    out = {key: value for key, value in app.items() if key not in ("life", "popularity", "read")}        # `read` moves without the file: `rev` would too.
    out["repository"] = {key: value for key, value in app["repository"].items() if key not in MOVING}
    if (grade := quality.grade(app)) is not None:
        out["quality"] = {**app["quality"], "grade": grade}
    out["deep"] = quality.deep(app)
    out["owner"] = app.get("owner") or {"login": app["repository"]["name"].split("/")[0]}
    # A wrong step with what unlocks a console can stop it from starting: its author's guide is to be read first.
    # What warns of what belongs to others is chosen by a person, on its sheet or its project's page.
    out["files"] = [{**file, "install": None if app.get("unlocks") or app.get("warns") else install(file)} for file in app["files"]]
    return out


def wrong(app: dict) -> list[str]:
    """What an app that reads the open format would refuse of a homebrew: it would stop the whole site."""
    check = source.Check(".")
    check.sheet(app["id"], app["id"], sheet(app))
    return check.wrong


def stats(index: dict) -> dict:
    """What moves every day, for those who want it."""
    return {"schema": source.SCHEMA, "date": index["date"], "apps": {
        app["id"]: {"stars": app["repository"].get("stars"), "downloads": (app.get("life") or {}).get("downloads"),
                    **{key: (app.get("popularity") or {}).get(key) for key in ("points", "recent", "rising")}} for app in index["apps"]}}


def publish(folder: Path, index: dict, texts: dict[str, dict[str, str]], home: str) -> None:
    """api/1/ in `folder`; `home` is the site's address, `texts` each language's translations by their English text."""
    about = {**ABOUT, "home": home, "rules": "https://github.com/boreale-labs/Bivouac/blob/main/docs/rules.md",
             "contact": "https://github.com/boreale-labs/Bivouac/issues", "pictures": "../../"}
    # `each`: text/<language>/app/<id>.json, 93,000 files that Pulka, the Bridge and this site's own pages read
    # before a console's texts came in one file (`sheet_texts`). It goes, with these files, once the three
    # read the new ones and the Bridges in use were updated.
    source.write(folder, about, [sheet(app) for app in index["apps"]], texts, index["date"], each=True)
    (folder / "stats.json").write_bytes(source.dump(stats(index)))
