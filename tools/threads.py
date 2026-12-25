"""The forum threads a sheet leads to (docs/format.md, `threads`). Which ones may be there is in docs/rules.md, "Forum threads".

No forum is ever asked anything from here: GBAtemp answers a program with a check meant for browsers, so what
runs on its own leaves it alone. What the daily run can see is on GitHub, where the project names the thread, and the day it was last opened.
"""
import datetime
import re

# The forums known, by host: the name to show, and the shape of a thread's address, with its number. One more is a line here.
FORUMS = {"gbatemp.net": ("GBAtemp", re.compile(r"https://gbatemp\.net/threads/[a-z0-9-]+\.(\d+)/"))}
KINDS = ("author", "discussion")            # opened by who makes the homebrew, or by someone else
MOST, TITLE = 3, 160                        # threads on one sheet, characters
AGAIN = 180                                 # days before a person is asked to open a thread again
SOURCE = re.compile(r"https://github\.com/([\w.-]+/[\w.-]+)/blob/[0-9a-f]{40}/([^?#]+)(\?plain=1)?#L\d+(-L\d+)?")


def forum(url: str) -> tuple[str, str] | None:
    """The forum's name and the thread's number; None for an address that is not a known forum's thread."""
    for name, shape in FORUMS.values():
        if found := shape.fullmatch(url):
            return name, found[1]
    return None


def right(value, sheet: dict) -> bool:
    """Whether one of `threads` is well written, and proved: the project's own page names it, or it was opened by the account that makes it."""
    needed = {"url", "title", "kind", "read"}
    if not isinstance(value, dict) or not needed <= set(value) <= needed | {"by", "source"} or not all(isinstance(one, str) for one in value.values()):
        return False
    title, repository = value["title"], str(sheet["repository"]["name"])
    makers = {repository.split("/")[0].lower(), *(str(one.get("login")).lower() for one in sheet.get("authors", []) if isinstance(one, dict))}
    source = SOURCE.fullmatch(value.get("source", ""))
    return (forum(value["url"]) is not None and value["kind"] in KINDS and bool(re.fullmatch(r"20\d\d-[01]\d-[0-3]\d", value["read"]))
            and 0 < len(title) <= TITLE and title == title.strip() and "\n" not in title
            and ("source" not in value or bool(source) and source[1].lower() == repository.lower())
            and ("by" not in value or value["kind"] == "author" and value["by"].lower() in makers)
            and ("source" in value or "by" in value))


def wrong(sheet: dict) -> list[str]:
    """What is wrong with a sheet's `threads`, in words."""
    found = sheet.get("threads", [])
    if "threads" in sheet and not (isinstance(found, list) and 0 < len(found) <= MOST and isinstance(sheet["repository"], dict) and all(right(one, sheet) for one in found)
                                   and len({forum(one["url"]) for one in found}) == len(found)):
        return [f"`threads` is one to {MOST} different {{url, title, kind, read}}, each with `source` or `by` (docs/format.md)"]
    return []


def named(url: str, written: str) -> bool:
    """Whether a text gives this thread, under its title of today or an older one: its number does not change."""
    host, number = url.split("/")[2], forum(url)[1]
    return bool(re.search(rf"{re.escape(host)}/threads/(?:[^\s/]*\.)?{number}\b", written))


def unnamed(sheet: dict, page) -> list[str]:
    """The threads the project no longer names where it did. `page(repository, path)` is a file of today, None when it was not read."""
    gone = []
    for one in sheet.get("threads", []):
        if source := SOURCE.fullmatch(one.get("source", "")):
            written = page(source[1], source[2])
            if written is not None and not named(one["url"], written):
                gone.append(f"the thread {one['url']}")
    return gone


def old(sheet: dict, today: datetime.date) -> list[str]:
    """The threads nobody has opened for a long time."""
    return [one["url"] for one in sheet.get("threads", []) if (today - datetime.date.fromisoformat(one["read"])).days > AGAIN]
