"""« Works for me »: who tried a homebrew, on what, and how it went (site/README.md, "Works for me").

A report is a discussion of the category CATEGORY titled app/<id>, made with the form of
.github/DISCUSSION_TEMPLATE/: GitHub writes each of its fields as a "### label" heading with the answer
under it. comments.py reads the threads; this takes the reports among them. A report that cannot be read
is left aside, and one account counts once for a console and a version: its latest answer.
"""
import re

import notes

CATEGORY = "show-and-tell"      # one of the categories GitHub makes with the Discussions: nothing to set up
TITLE = re.compile(r"app/([a-z0-9-]+)")
# The form's labels and answers, in English: a test holds the form to them.
FIELDS = {"console": "Console", "version": "Version tried", "firmware": "System version", "result": "Result"}
RESULTS = {"It works": "works", "It works, with problems": "partly", "It does not work": "fails"}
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
    said = {key: answers(body).get(label, "") for key, label in FIELDS.items()}
    console, result = NAMED.get(said["console"].lower()), RESULTS.get(said["result"])
    version = re.sub(r"^([vV])\.? +(?=\d)", r"\1", said["version"])
    if not console or not result or not VERSION.fullmatch(version) or notes.REFUSED.search(version):
        return None
    firmware = SYSTEM.match(said["firmware"])
    return {"console": console, "version": version, "result": result, "firmware": firmware[0] if firmware else ""}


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
