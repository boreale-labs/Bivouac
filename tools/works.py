"""« Works for me »: who tried a homebrew, on what, and how it went (site/README.md, "Works for me").

A report is a discussion of the category CATEGORY titled app/<id>, made with the form of
.github/DISCUSSION_TEMPLATE/: GitHub writes each of its fields as a "### label" heading with the answer
under it. A report that cannot be read is left aside, and one account counts once for a console and a
version: its latest answer. .github/workflows/works.yml writes them in one file on the branch `works`,
which a visitor's browser reads (site/assets/works.js): the site is not published again for an answer.

Usage: tools/works.py <out.json>     (GITHUB_TOKEN must read this repository's discussions)
"""
import json
import re
import sys
from pathlib import Path

import github
import notes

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


def report(body: str) -> dict | None:
    """What a discussion's first message reports; None without a console, a version and a result."""
    given = answers(body)
    said = {key: given.get(label, "") for key, label in FIELDS.items()}
    console, result = NAMED.get(said["console"].lower()), RESULTS.get(said["result"])
    version = re.sub(r"^([vV])\.? +(?=\d)", r"\1", said["version"])
    if not console or not result or not VERSION.fullmatch(version) or notes.REFUSED.search(version):
        return None
    firmware = SYSTEM.match(said["firmware"])
    found = {"console": console, "version": version, "result": result, "firmware": firmware[0] if firmware else ""}
    if tried := TRIED.get(given.get(TRIED_FIELD, "")):
        found["tried"] = tried
    return found


def gather(discussions: list) -> dict:
    """{a homebrew's id: its reports, oldest first}. A closed discussion, or one of a deleted account, does not count."""
    found = {}
    for thread in sorted(discussions, key=lambda one: one.get("createdAt") or ""):
        named = TITLE.fullmatch((thread.get("title") or "").strip())
        author = (thread.get("author") or {}).get("login")
        if not named or (thread.get("category") or {}).get("slug") != CATEGORY or thread.get("closed") or not author:
            continue
        if one := report(thread.get("body") or ""):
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


def kept(discussions: list | None) -> dict:
    """The file the browser reads."""
    return {"schema": SCHEMA, "open": discussions is not None, "sheets": gather(discussions or [])}


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    found = kept(fetch())
    Path(sys.argv[1]).write_text(json.dumps(found, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
    print(f"works: {sum(len(one) for one in found['sheets'].values())} answers on {len(found['sheets'])} sheets" if found["open"] else "works: nowhere to answer yet")


if __name__ == "__main__":
    main()
