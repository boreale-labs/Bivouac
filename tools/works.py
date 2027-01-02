"""« Works for me »: who tried a homebrew, on what, and how it went (site/README.md, "Works for me").

A report is a discussion of the category CATEGORY titled app/<id>, made with the form of
.github/DISCUSSION_TEMPLATE/: GitHub writes each of its fields as a "### label" heading with the answer
under it. A report that cannot be read is left aside, and one account counts once for a console and a
version: its latest answer. .github/workflows/works.yml writes them in one file on the branch `works`,
which a visitor's browser reads (site/assets/works.js): the site is not published again for an answer.

Since CHECKED, a version is one the homebrew has released (index.json of the branch `data`) and a system one
its maker has released (tools/systems.py): another is left out of the report, which still counts. The same
file carries those systems, for the sheet to offer them.

Usage: tools/works.py <out.json> [--index index.json] [--before works.json]
(GITHUB_TOKEN must read this repository's discussions)
"""
import argparse
import json
import re
from pathlib import Path

import campers
import github
import notes
import systems

CATEGORY = "works-for-me"       # « Works for me », an open-ended discussion category made by hand
SCHEMA = 1
QUERY = """query($owner:String!,$name:String!,$category:String!,$after:String){repository(owner:$owner,name:$name){
  hasDiscussionsEnabled discussionCategory(slug:$category){id}
  discussions(first:100,after:$after,orderBy:{field:CREATED_AT,direction:ASC}){pageInfo{hasNextPage endCursor}
    nodes{title closed createdAt url body author{login} category{slug}}}}}"""
TITLE = re.compile(r"app/([a-z0-9-]+)")
# The form's labels and answers, in English: a test holds the form to them.
FIELDS = {"console": "Console", "version": "Version tried", "firmware": "System version", "result": "Result"}
RESULTS = {"It works": "works", "It works, with problems": "partly", "It does not work": "fails"}
# How far the try went: "changed" alone says that something was written to the console. Asked since
# 2026-12-30: an older answer has no TRIED_FIELD heading, and says nothing of it.
TRIED_FIELD = "How far did you go?"
TRIED = {"I only opened it": "opened", "I used it, without changing the console": "used",
         "I used it to change something on the console": "changed"}
# The names the form offers: the site's (site_parts.CONSOLES, a test holds them together). comments.py runs without the site's library.
NAMES = {
    "Switch": "switch", "Switch 2": "switch2", "3DS": "n3ds", "DS": "nds", "Wii U": "wiiu", "Wii": "wii", "GameCube": "gamecube",
    "PS2": "ps2", "PS3": "ps3", "PS4": "ps4", "PS5": "ps5", "PSP": "psp", "PS Vita": "vita", "Xbox (2001)": "xbox", "Xbox 360": "xbox360",
    "Xbox One/Series": "xboxone", "webOS": "webos", "Tizen": "tizen", "Steam Deck": "deck",
}
NAMED = {name.lower(): console for name, console in NAMES.items()}
# A version has a digit and no space: a word such as "latest" says nothing of which one was tried.
# A console also runs what was made for the ones before it.
RUNS = {"switch2": ("switch",), "wiiu": ("wii",), "wii": ("gamecube",), "ps5": ("ps4",), "n3ds": ("nds",),
        "xbox360": ("xbox",), "xboxone": ("xbox360", "xbox")}
# An answer given from this moment is held to the lists; one given before is read as it was.
CHECKED = "2026-12-31T18:00:00Z"
UNKNOWN = "unknown"             # what the sheet writes for a version or a system that is not known
VERSION = re.compile(r"(?=[^\d]{0,12}\d)[0-9A-Za-z][0-9A-Za-z._+-]{0,23}")
SYSTEM = re.compile(r"\d{1,3}(?:\.\d{1,3}){0,3}(?:-\d{1,3}[A-Z]|[A-Z])?")


def answers(body: str) -> dict:
    """{a field's label: what was answered}; the first of a label counts."""
    found = {}
    for part in re.split(r"(?m)^### ", body.replace("\r\n", "\n"))[1:]:
        label, _, answer = part.partition("\n")
        found.setdefault(label.strip(), answer.strip())
    return found


def version_of(written: str) -> str:
    """How two writings of one version are told to be the same: v1.2 and 1.2 are."""
    return re.sub(r"^v\.? ?(?=\d)", "", written.strip().lower())


def files_for(app: dict, console: str) -> list:
    """The homebrew's files that run on this console."""
    mine = [file for file in app["files"] if file["console"] == console]
    return mine or [file for file in app["files"] if file["console"] in RUNS.get(console, ())]


def released(app: dict, console: str) -> list:
    """The versions the homebrew has released for this console, as it names them: today's first, then the earlier ones."""
    mine = files_for(app, console)
    named = [file.get("version") for file in mine]
    named += [one.get("version") for file in mine for one in file.get("versions") or []]
    return list(dict.fromkeys(version for version in named if version))


def among(written: str, versions: list, told=version_of) -> str:
    """The listed version that `written` says, written as listed; "" when none."""
    return next((version for version in versions if told(version) == told(written)), "") if written else ""


def system_of(written: str, console: str, listed: list) -> str:
    """The maker's version that `written` says on this console: a 3DS region letter and a PS5's last zeros may differ."""
    said = SYSTEM.match(written)
    if not said:
        return ""
    said = re.sub(r"(?<=-\d\d)[A-Z]$", "", said[0]) if console == "n3ds" else said[0]
    return among(said, listed, str) or (among(f"{said}.00", listed, str) if console == "ps5" else "")


def report(body: str, app: dict | None = None, listed: dict | None = None) -> dict | None:
    """What a discussion's first message reports; None without a console, a version and a result. With `app`,
    the version is one it released; with `listed` ({console: versions}), the system is one of them. A version or a
    system that is not, or is not known, is left empty."""
    given = answers(body)
    said = {key: given.get(label, "") for key, label in FIELDS.items()}
    console, result = NAMED.get(said["console"].lower()), RESULTS.get(said["result"])
    written = re.sub(r"^([vV])\.? +(?=\d)", r"\1", said["version"])
    if not console or not result or notes.REFUSED.search(written):
        return None
    offered = released(app, console) if app else []
    version = among(written, offered)
    if not version and written.lower() != UNKNOWN:
        if not VERSION.fullmatch(written):
            return None
        version = "" if offered else written
    if listed is None:
        match = SYSTEM.match(said["firmware"])
        firmware = match[0] if match else ""
    else:
        firmware = system_of(said["firmware"], console, listed.get(console, []))
    found = {"console": console, "version": version, "result": result, "firmware": firmware}
    if campers.named(body):
        found["named"] = True
    if tried := TRIED.get(given.get(TRIED_FIELD, "")):
        found["tried"] = tried
    return found


def gather(discussions: list, apps: dict | None = None, listed: dict | None = None, before: dict | None = None) -> dict:
    """{a homebrew's id: its reports, oldest first}. A closed discussion, or one of a deleted account, does not count.
    `apps` ({id: its entry of index.json}) and `listed` hold the answers given since CHECKED to what was released;
    what `before` (the last file's sheets) had accepted of an answer stays, though a list has since dropped it."""
    found = {}
    accepted = {one["url"]: one for reports in (before or {}).values() for one in reports}
    for thread in sorted(discussions, key=lambda one: one.get("createdAt") or ""):
        named = TITLE.fullmatch((thread.get("title") or "").strip())
        author = (thread.get("author") or {}).get("login")
        if not named or (thread.get("category") or {}).get("slug") != CATEGORY or thread.get("closed") or not author:
            continue
        body = thread.get("body") or ""
        check = thread["createdAt"] >= CHECKED
        if one := report(body, (apps or {}).get(named[1]) if check else None, listed if check else None):
            if check and (last := accepted.get(thread["url"])) and last["console"] == one["console"]:
                raw = report(body)
                for key in ("version", "firmware"):
                    if raw and not one[key] and last.get(key) and version_of(raw[key]) == version_of(last[key]):
                        one[key] = last[key]
            key = (author.lower(), one["console"], version_of(one["version"]))
            found.setdefault(named[1], {})[key] = {"author": author, "at": thread["createdAt"], "url": thread["url"], **one}
    return {name: sorted(reports.values(), key=lambda one: one["at"]) for name, reports in found.items()}


def fetch(ask=github.ask) -> list | None:
    """Every discussion; None while there is nowhere to answer: the Discussions are off, or lack the category."""
    owner, name = github.PROJECT.split("/")
    found, after = [], None
    while True:
        answer = ask(f"{github.API}/graphql", {"query": QUERY, "variables": {"owner": owner, "name": name, "category": CATEGORY, "after": after}})
        if answer.get("errors"):
            raise ValueError(answer["errors"][0].get("message"))
        repository = answer["data"]["repository"]
        if not repository["hasDiscussionsEnabled"] or not repository["discussionCategory"]:
            return None
        found += repository["discussions"]["nodes"]
        if not repository["discussions"]["pageInfo"]["hasNextPage"]:
            return found
        after = repository["discussions"]["pageInfo"]["endCursor"]


def kept(discussions: list | None, apps: dict | None = None, listed: dict | None = None, before: dict | None = None) -> dict:
    """The file the browser reads."""
    sheets = gather(discussions or [], apps, listed, before)
    return {"schema": SCHEMA, "open": discussions is not None, "sheets": sheets, **({"systems": listed} if listed else {})}


def read(path: str | None) -> dict:
    """A JSON file; {} when there is none, or it cannot be read."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8")) if path else {}
    except (OSError, ValueError):
        return {}


def main() -> None:
    parser = argparse.ArgumentParser(usage=__doc__)
    parser.add_argument("out")
    parser.add_argument("--index")
    parser.add_argument("--before")
    options = parser.parse_args()
    index, before = read(options.index), read(options.before)
    # A file of a newer shape is neither read nor written over.
    if before.get("schema", SCHEMA) > SCHEMA:
        print("works: the file there is newer, left as it is")
        Path(options.out).write_text(Path(options.before).read_text(encoding="utf-8"), encoding="utf-8")
        return
    apps = {one["id"]: one for one in [*index.get("archived", []), *index.get("apps", [])] if "files" in one}
    listed = systems.known(before.get("systems", {}), systems.fresh())
    found = {**before, **kept(fetch(), apps, listed, before.get("sheets"))}
    Path(options.out).write_text(json.dumps(found, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
    print(f"works: {sum(len(one) for one in found['sheets'].values())} answers on {len(found['sheets'])} sheets" if found["open"] else "works: nowhere to answer yet")


if __name__ == "__main__":
    main()
