"""The quality scale (docs/quality.md): the rules a homebrew follows, the level
and the grade they give, what a homebrew does that asks for care, and the documented risks.

Everything here is worked out from what the index already says of a homebrew:
no opinion, no weight, no average. A rule has one of four answers. MET and
EXEMPT climb. MISSING stops, and so does UNKNOWN, which is shown as our own
ignorance and never as a fault. One rule (OPEN) does not stop while unknown.
"""
import datetime

MET, MISSING, EXEMPT, UNKNOWN = "met", "missing", "exempt", "unknown"
SCALE = 2                   # raised when a rule changes: the levels that move that day are our doing (journal.py)
LEVELS = ("valley", "trail", "ridge", "summit")
# Each rule: the level that asks for it, and what it is about. In the order shown.
RULES = {
    "fingerprint": ("ridge", "security"), "built": ("summit", "security"), "guarded": ("summit", "security"),
    "current": ("trail", "compatibility"), "firmware": ("summit", "compatibility"), "stable": ("trail", "compatibility"),
    "reports": ("trail", "upkeep"), "tended": ("ridge", "upkeep"), "answers": ("summit", "upkeep"),
    "license": ("trail", "openness"), "notes": ("ridge", "openness"),
}
OPEN = ("current",)           # shown as unknown, but holds nothing back: a file we cannot look inside (a payload, an archive) would never have a grade
AREAS = ("security", "compatibility", "upkeep", "openness")
MARKED = ("switch", "switch2")
SETTLED = ("n3ds", "nds", "wiiu", "wii", "gamecube", "ps2", "psp", "xbox", "xbox360")   # their system has stopped changing, or never changed: no version to ask an author for
QUIET = 548                 # days without a change (a year and a half) before we look at what is waiting
WAITING = 5                 # open reports that a finished project may leave
# What a homebrew can change on the console, the deepest first, and how far each goes.
CHANGES = {"system": "storage", "titles": "storage", "shortcut": "storage", "accounts": "data", "saves": "data", "settings": "data",
           "home": "running", "modules": "running", "services": "running", "memory": "running", "clocks": "running"}
REACHES = ("storage", "data", "running", "files")
RISKS = ("brick", "crash", "security")          # the gravest first
# What a homebrew does that can stop a device from starting or damage it, the deepest first (deep()).
DEPTHS = ("start", "firmware", "hardware", "system")
BEST = 5                    # the highest grade
# The one risk read in the file itself: it goes by itself with the first version built again.
OLD_TOOLS = {"kind": "crash", "what": "Built before system 21.0.0 changed a rule homebrew relied on, it can crash since then; many like it still work",
             "protect": "If it crashes, remove it and look for a newer version", "system": {"min": "21.0.0"},
             "source": "https://github.com/Atmosphere-NX/Atmosphere/blob/master/docs/changelog.md"}


def answer(status: str, value: str = "", source: str = "", date: str = "") -> dict:
    return {"status": status, **{key: one for key, one in (("value", value), ("source", source), ("date", date)) if one}}


def yes(good: bool) -> str:
    return MET if good else MISSING


def proof(app: dict, where: str, read: str) -> str:
    """The line of its code that says so, in the commit a person read."""
    path, _, line = where.partition("#")
    plain = "?plain=1" if path.lower().endswith(".md") else ""
    return f"{app['repository']['url']}/blob/{read}/{path}{plain}{f'#{line}' if line else ''}"


# ---- The rules. With a file for each of two consoles, both must follow it.

def fingerprint(app: dict) -> dict:
    # GitHub computes one since mid-2025: nobody is at fault for an older file.
    return answer(MET if all(file["digest_published"] for file in app["files"]) else UNKNOWN, source=app["files"][0]["page"])


def built(app: dict) -> dict:
    """Whether GitHub's own machines sent the file, by a recipe anyone can read, or hold an attestation for it."""
    said = [True if file.get("attested") else file.get("by_workflow") for file in app["files"]]
    return answer(UNKNOWN if None in said else yes(all(said)), source=f"{app['repository']['url']}/actions" if all(said) else app["files"][0]["page"])


def guarded(app: dict) -> dict:
    touches = app.get("touches") or {}
    listens = touches.get("listens")
    if not listens:
        return answer(UNKNOWN)
    if listens["how"] == "no":
        return answer(EXEMPT, date=app["reviewed"])
    return answer(yes(listens["how"] == "guarded"), source=proof(app, listens["where"], touches["read"]), date=app["reviewed"])


def current(app: dict) -> dict:
    files = [file for file in app["files"] if file["console"] in MARKED]
    if not files:
        return answer(EXEMPT)
    kinds = {file["status"] for file in files}
    return answer(MISSING if "may-crash" in kinds else MET if kinds == {"up-to-date"} else UNKNOWN, source=files[0]["page"])


def firmware(app: dict) -> dict:
    files = [file for file in app["files"] if file["console"] not in MARKED + SETTLED]
    if not files:
        return answer(EXEMPT)
    return answer(MET if all(file.get("firmware") for file in files) else UNKNOWN, source=app["repository"]["url"])


def stable(app: dict) -> dict:
    return answer(yes(not any(file["prerelease"] for file in app["files"])), app["files"][0]["version"], app["files"][0]["page"])


def reports(app: dict) -> dict:
    life = app.get("life")
    if not life:
        return answer(UNKNOWN)
    if app["repository"]["archived"]:           # Nobody can write there any more.
        return answer(MISSING, source=app["repository"]["url"])
    if life["issues"] is not None:
        return answer(MET, source=f"{app['repository']['url']}/issues")
    return answer(yes(life["discussions"]), source=app["repository"]["url"])


def tended(app: dict, today: str) -> dict:
    """A project that no longer changes is finished, not abandoned, when next to nothing waits."""
    repository, life = app["repository"], app.get("life") or {}
    day, source = repository["pushed"], f"{repository['url']}/commits"
    if repository["archived"]:
        return answer(MISSING, day, source)
    if (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(day)).days <= QUIET:
        return answer(MET, day, source)
    waiting = life.get("issues")
    return answer(UNKNOWN if waiting is None else yes(waiting <= WAITING), day, source)


def answers(app: dict) -> dict:
    """Of the last reports others opened, more than a month ago: half have an answer, or are closed."""
    life = app.get("life") or {}
    if "answered" not in life:
        return answer(UNKNOWN)
    if not life["answered"] or not life["answered"]["asked"]:
        return answer(EXEMPT)
    asked, given = life["answered"]["asked"], life["answered"]["given"]
    return answer(yes(given * 2 >= asked), f"{given}/{asked}", f"{app['repository']['url']}/issues?q=is%3Aissue")


def license(app: dict) -> dict:
    found = app["repository"]["license"]
    return answer(yes(bool(found)), found if found and found != "other" else "", app["repository"]["url"])


def notes(app: dict) -> dict:
    # `described`: its author wrote something, even when there is nothing in it that the sheet can show.
    return answer(yes(any(file.get("described", file.get("notes")) for file in app["files"])), app["files"][0]["version"], app["files"][0]["page"])


# ---- The level, the reach and the risks.

def stops(one: dict) -> bool:
    """Whether this answer keeps a homebrew under the level that asks for it."""
    return one["status"] == MISSING or (one["status"] == UNKNOWN and one["id"] not in OPEN)


def quality(app: dict, today: str) -> dict:
    """The level, and every rule's answer."""
    found = {rule: globals()[rule](app, today) if rule == "tended" else globals()[rule](app) for rule in RULES}
    level = LEVELS[0]
    for name in LEVELS[1:]:
        if any(stops({"id": rule, **found[rule]}) for rule, (asked, _) in RULES.items() if asked == name):
            break
        level = name
    return {"level": level, "rules": [{"id": rule, "level": RULES[rule][0], "area": RULES[rule][1], **found[rule]} for rule in RULES]}


def reach(app: dict) -> str | None:
    """How far it goes beyond its own files; None when nobody has read its code for that yet."""
    changes = (app.get("touches") or {}).get("changes")
    if changes is None:
        return None
    return min((CHANGES[one["what"]] for one in changes), key=REACHES.index, default="files")


def grade(app: dict) -> int | None:
    """Out of BEST, from the level: 5 on the Summit, 4 on the Ridge, 3 on the Trail; below, 2 when a single rule of the Trail is
    missing and 1 when several are. 0: not rated yet, as an answer nobody has could change it. None: no scale at all."""
    found = app.get("quality") or {}
    if found.get("level") not in LEVELS:
        return None
    at = LEVELS.index(found["level"])
    if at:
        return at + 2
    asked = [one["status"] for one in found["rules"] if one["level"] == LEVELS[1] and (one["status"] == MISSING or stops(one))]
    missing = asked.count(MISSING)
    return 1 if missing > 1 else 2 if missing and UNKNOWN not in asked else 0


def deep(app: dict) -> list[str]:
    """Why it asks for care, from what it does: the same signs for every homebrew, whatever its author says of them. What
    nobody has read in its code is not guessed: an empty list promises nothing."""
    changes = {one["what"] for one in (app.get("touches") or {}).get("changes") or []}
    signs = {
        "start": bool(app.get("unlocks")),
        "firmware": "firmware" in (app.get("warns") or []),
        # A player that raises the clocks to play stays within the console's own: only a tool made for it counts.
        "hardware": "fan-control" in (app.get("purposes") or []) or ("clocks" in changes and app["category"] == "system"),
        "system": "system" in changes,
    }
    return [one for one in DEPTHS if signs[one]]


def risks(sheet: dict, files: list[dict], today: str) -> list[dict]:
    """The documented ones of its sheet, and the one read in its files."""
    found = list(sheet.get("risks", []))
    if any(file["status"] == "may-crash" for file in files):
        found.append({**OLD_TOOLS, "date": today, "read": True})
    return sorted(found, key=lambda one: RISKS.index(one["kind"]))


def told() -> list[str]:
    """The texts of the risk that no sheet writes."""
    return [OLD_TOOLS["what"], OLD_TOOLS["protect"]]


def add(app: dict, sheet: dict, today: str) -> None:
    """What the index says of all this. `touches` gains the addresses of its proofs."""
    if touches := app.get("touches"):
        read = touches["read"]
        app["touches"] = {"read": read, **({"changes": [{**one, "source": proof(app, one["where"], read)} for one in touches["changes"]], "reach": reach(app)}
                                           if "changes" in touches else {}), **({"listens": touches["listens"]} if "listens" in touches else {})}
    if app["files"]:
        app["quality"] = quality(app, today)
    app["risks"] = risks(sheet, app["files"], today)
