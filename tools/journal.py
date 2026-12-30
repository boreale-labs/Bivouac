"""What changed in the index from one run to the next (docs/format.md, history.json): a homebrew
that comes in, a risk that is documented or goes, a project that nobody looks after any more, a
level that rises or falls. Releases are not here: each homebrew has its own (releases.py).

Only what really changed. What we learn late is our own ignorance lifting, and a scale made
stricter is ours too: neither is news of a homebrew.
"""
import json
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

import quality

SCHEMA = 1
KEPT = 366                  # days
ARRIVED, RISK, CLEARED, LEFT, BACK, LEVEL = KINDS = ("arrived", "risk", "cleared", "left", "back", "level")
UNDOES = {RISK: CLEARED, CLEARED: RISK, LEFT: BACK, BACK: LEFT}
GONE = ("archived", "unmaintained")
TENDED = ("active", "finished")


def signs(app: dict) -> Counter:
    """Its risks: the documented ones by kind and day, the one read in its file."""
    return Counter((one["kind"], "" if one.get("read") else one["date"], bool(one.get("read"))) for one in app.get("risks") or [])


def moved(before: dict, now: dict) -> list:
    """The risks that came and those that went. One that was only written again, with another day, did neither."""
    if "risks" not in before:               # Read before the risks were.
        return []
    old, new = signs(before), signs(now)
    came, went = list((new - old).elements()), list((old - new).elements())
    for one in list(came):
        same = next((other for other in went if (other[0], other[2]) == (one[0], one[2])), None)
        if same:
            came.remove(one)
            went.remove(same)
    return [{"kind": kind, "risk": risk, **({"read": True} if read else {"date": day} if kind == RISK else {})}
            for kind, those in ((RISK, came), (CLEARED, went)) for risk, day, read in those]


def climbed(before: dict, now: dict) -> list:
    """The level, when a rule began or ceased to be followed: an answer that was unknown and no longer is says nothing new."""
    old, new = before.get("quality"), now.get("quality")
    if not old or not new or (old.get("grade"), old["level"]) == (new.get("grade"), new["level"]):
        return []
    was = {rule["id"]: rule["status"] for rule in old["rules"]}
    follows = lambda status: status in (quality.MET, quality.EXEMPT)   # noqa: E731
    turned = [rule["id"] for rule in new["rules"] if quality.UNKNOWN not in (was.get(rule["id"], quality.UNKNOWN), rule["status"])
              and follows(rule["status"]) != follows(was[rule["id"]])]
    return [{"kind": LEVEL, "from": old["level"], "to": new["level"], "grades": [old.get("grade"), new.get("grade")], "rules": turned}] if turned else []


def tended(before: dict, now: dict) -> list:
    old, new = ((app.get("upkeep") or {}).get("state") for app in (before, now))
    if old in TENDED and new in GONE:
        return [{"kind": LEFT, "state": new}]
    return [{"kind": BACK}] if old in GONE and new in TENDED else []


def join(kept: list, one: dict) -> list:
    """The journal with one more change. What is undone the same day never happened, and two levels in a day are one."""
    for other in kept:
        if other["id"] != one["id"] or other["at"][:10] != one["at"][:10]:
            continue
        if other["kind"] == UNDOES.get(one["kind"]) and other.get("risk") == one.get("risk"):
            return [each for each in kept if each is not other]
        if other["kind"] == one["kind"] == LEVEL:
            rest = [each for each in kept if each is not other]
            return rest if other["from"] == one["to"] else [{**one, "from": other["from"]}, *rest]
    return [one, *kept]


def add(history: dict, before: dict, found: list, at: str) -> dict:
    """The history with what changed since the last run's homebrews, `before`, by id; the latest first. `at` is now.
    Without a last run nothing is new. A homebrew no longer in the index leaves the journal too: its author may have asked."""
    changes, here = list(history.get("changes") or []), {app["id"] for app in found}
    seen = {name for week in history.get("weeks") or [] for name in week["apps"]} | {one["id"] for one in changes}
    same = history.get("scale", quality.SCALE) == quality.SCALE
    for app in found if before else []:
        old = before.get(app["id"])
        if old:
            new = [*moved(old, app), *tended(old, app), *(climbed(old, app) if same else [])]
        else:                       # One that was hidden for a while does not come in twice.
            new = [] if app["id"] in seen else [{"kind": ARRIVED}]
        for one in new:
            changes = join(changes, {"at": at, "id": app["id"], **one})
    since = str(date.fromisoformat(at[:10]) - timedelta(days=KEPT))
    return {**history, "at": at, "scale": quality.SCALE, "changes": [one for one in changes if one["id"] in here and one["at"] >= since]}


def read(data: Path, index: dict) -> dict:
    """{at, changes}, for the site: those of the homebrews it shows and of the kinds it knows. Empty before the first run
    that writes them."""
    try:
        history = json.loads((data / "history.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        history = {}
    if history.get("schema") != SCHEMA:
        history = {}
    here = {app["id"] for app in index["apps"]}
    return {"at": history.get("at") or f"{index['date']}T00:00:00Z",
            "changes": [one for one in history.get("changes") or [] if one["id"] in here and one["kind"] in KINDS]}
