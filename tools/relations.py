"""How homebrews relate to one another (docs/relations.md): what one needs, what works
with it, what cannot be installed beside it, what takes its place, what does the same.

A person writes a relation in a sheet with its author's sentence. The rest is worked
out here, every day, from facts: the numbers of the background programs, the
repository a fork comes from, the purposes two sheets share, the quality scale.
Both directions are worked out, so that a reader has nothing to compute.
"""
import datetime
import re

import quality

KINDS = ("needs", "works_with", "conflicts", "successor", "stands_in_for", "fork_of", "port_of", "same_project")
LISTS = ("needs", "needed_by", "works_with", "conflicts", "replacements", "replaces", "similar", "versions", "fork_of", "forks", "port_of", "ports")
SIMILAR = 12                # named at most
REPLACEMENTS = 4            # with the alternatives; those its author or a fork gives are all named
ADDS = 100                  # characters: what a fork adds to its original
CLOSE = 1 / 3               # the share of purposes in common that makes an alternative
GRAVITY = {"brick": 3, "crash": 2, "security": 1}


# ---- What is known of one homebrew.

def upkeep(app: dict, sheet: dict, today: str) -> dict:
    """Whether someone still looks after it. A finished project is not an abandoned one (docs/quality.md, `tended`)."""
    tended = next((rule["status"] for rule in (app.get("quality") or {}).get("rules", []) if rule["id"] == "tended"), None)
    if app["repository"]["archived"]:
        state = "archived"
    elif tended == quality.MISSING or any(one["kind"] == "successor" for one in sheet.get("relations", [])):
        state = "unmaintained"
    elif tended == quality.MET:
        quiet = (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(app["repository"]["pushed"])).days
        state = "active" if quiet <= quality.QUIET else "finished"
    else:
        state = "unknown"
    return {"state": state, "crashes": any(file["status"] == "may-crash" for file in app["files"])}


def declining(app: dict) -> bool:
    """One that a user had better replace: nobody looks after it, or it may crash on today's system."""
    return app["upkeep"]["crashes"] or app["upkeep"]["state"] in ("archived", "unmaintained")


def consoles(app: dict) -> set:
    return {file["console"] for file in app["files"]}


def modules(app: dict) -> set:
    """The numbers of its background programs, on each console."""
    return {(file["console"], module["id"]) for file in app["files"] for module in (file.get("inside") or {}).get("modules", [])}


def closeness(one: dict, other: dict) -> float:
    """The share of their purposes that they have in common."""
    mine, theirs = set(one.get("purposes", [])), set(other.get("purposes", []))
    return len(mine & theirs) / len(mine | theirs) if mine and theirs else 0


def merit(app: dict) -> tuple:
    """The quality scale first, then its risks: the smallest is shown first."""
    level = quality.LEVELS.index((app.get("quality") or {}).get("level", quality.LEVELS[0]))
    return declining(app), -level, sum(GRAVITY.get(risk["kind"], 0) for risk in app.get("risks", []))


def similar(app: dict, apps: list[dict]) -> list[dict]:
    """Those with a purpose in common, on a console in common: the best rated first, then the closest."""
    found = [other for other in apps if other is not app and closeness(app, other) and consoles(app) & consoles(other)]
    return sorted(found, key=lambda other: (*merit(other), -closeness(app, other), other["name"].lower()))


# ---- All of them.

class Web:
    """The homebrews of the index, and what their sheets say of each other."""

    def __init__(self, apps: list[dict], sheets: dict[str, dict]):
        self.apps = {app["id"]: app for app in apps}
        self.names = {app["repository"]["name"].lower(): app["id"] for app in apps}
        self.said = [(name, one, targets) for name in self.apps for one in sheets.get(name, {}).get("relations", [])
                     if one["kind"] in KINDS and (targets := self.targets(one["to"]))]
        self.stand_ins = {}
        for name, one, targets in self.of("stands_in_for"):
            for target in targets:
                self.stand_ins.setdefault(target.get("id"), []).append({"id": name, "stands_in": True, **proof(one)})

    def targets(self, to) -> list[dict]:
        """A sheet of the index by its id, a project without one by its name. One withdrawn is not named."""
        if isinstance(to, list):
            return [{"id": name} for name in to if name in self.apps]
        here = self.names.get(to.get("url", "").removeprefix("https://github.com/").lower())
        return [{"id": here}] if here else [dict(to)]

    def of(self, *kinds: str) -> list[tuple]:
        return [entry for entry in self.said if entry[1]["kind"] in kinds]

    def widened(self, name: str, targets: list[dict]) -> list[dict]:
        """The targets and what stands in for them; those that still keep up come first."""
        known = {target.get("id") for target in targets} | {name}
        more = {one["id"]: one for target in targets for one in self.stand_ins.get(target.get("id"), []) if one["id"] not in known}
        return sorted([*targets, *more.values()], key=lambda one: "id" in one and declining(self.apps[one["id"]]))


def proof(one: dict) -> dict:
    return {"quote": one["quote"], "source": one["source"]}


def put(found: dict, entry: dict) -> None:
    """Once each, and the first said wins."""
    same = lambda one: (one.get("id"), one.get("name"))   # noqa: E731
    if all(same(one) != same(entry) for one in found):
        found.append(entry)


def add(apps: list[dict], sheets: dict[str, dict], today: str) -> None:
    """Writes `upkeep` and `links` in each homebrew of the index. Its order is the order to show."""
    for app in apps:
        app["upkeep"] = upkeep(app, sheets.get(app["id"], {}), today)
    web = Web(apps, sheets)
    links = {name: {key: [] for key in LISTS} for name in web.apps}
    for name, one, targets in web.of("needs"):
        any_of = web.widened(name, targets)
        links[name]["needs"].append({"any": any_of, **proof(one)})
        for target in any_of:
            if "id" in target:
                put(links[target["id"]]["needed_by"], {"id": name, **({"one_of": True} if len(any_of) > 1 else {})})
    needed = {(name, target.get("id")) for name, found in links.items() for need in found["needs"] for target in need["any"]}
    for name, one, targets in web.of("works_with"):
        for target in web.widened(name, targets):
            if (name, target.get("id")) in needed or (target.get("id"), name) in needed:
                continue
            put(links[name]["works_with"], {**proof(one), **target})
            if "id" in target:
                put(links[target["id"]]["works_with"], {"id": name, **proof(one), **{key: target[key] for key in ("quote", "source") if key in target}})
    conflicts(web, links)
    family(web, links)
    forks(web, links)
    for app in apps:
        # What it needs, and its own sheet for another console, are said elsewhere.
        apart = {one.get("id") for key in ("versions", "needed_by") for one in links[app["id"]][key]} | {one.get("id") for need in links[app["id"]]["needs"] for one in need["any"]}
        near = [other for other in similar(app, apps) if other["id"] not in apart]
        kin = {one.get("id") for key in ("forks", "fork_of") for one in links[app["id"]][key]}
        links[app["id"]]["similar"] = [{"id": other["id"]} for other in near if other["id"] not in kin][:SIMILAR]
        replacements(app, near, web, links)
    for app in apps:
        app["links"] = {key: found for key, found in links[app["id"]].items() if found}


def conflicts(web: Web, links: dict) -> None:
    """Those written, and two background programs with the same number: the console keeps only one."""
    for name, one, targets in web.of("conflicts"):
        for target in targets:
            put(links[name]["conflicts"], {**target, **proof(one)})
            if "id" in target:
                put(links[target["id"]]["conflicts"], {"id": name, **proof(one)})
    numbers = {name: modules(app) for name, app in web.apps.items()}
    for name, mine in numbers.items():
        for other, theirs in numbers.items():
            if name != other and mine & theirs:
                put(links[name]["conflicts"], {"id": other, "same_module": True, "computed": True})


def family(web: Web, links: dict) -> None:
    """The same project's sheets for other consoles, and the ports others made."""
    versions = {name: {name} for name in web.apps}
    for name, _, targets in web.of("same_project"):
        together = versions[name].union(*(versions[target["id"]] for target in targets if "id" in target))
        for one in together:
            versions[one] = together
    for name, together in versions.items():
        links[name]["versions"] = [{"id": one} for one in sorted(together - {name})]
    ports = {}
    for name, one, targets in web.of("port_of"):
        origin = targets[0]
        links[name]["port_of"].append({**origin, **proof(one)})
        ports.setdefault(origin.get("id") or origin.get("url") or origin["name"], []).append(name)
    for origin, names in ports.items():
        for name in [*names, *([origin] if origin in links else [])]:
            for other in sorted(names):
                if other != name and {"id": other} not in links[name]["versions"]:
                    put(links[name]["ports"], {"id": other})


def forks(web: Web, links: dict) -> None:
    """The forks that add something, on their original's sheet and on their own, with what each adds."""
    for name, one, targets in sorted(web.of("fork_of"), key=lambda entry: (*merit(web.apps[entry[0]]), entry[0])):
        put(links[name]["fork_of"], {**targets[0], "adds": one["adds"], **proof(one)})
        if "id" in targets[0]:
            put(links[targets[0]["id"]]["forks"], {"id": name, "adds": one["adds"], **proof(one)})


def replacements(app: dict, near: list[dict], web: Web, links: dict) -> None:
    """What takes the place of a homebrew that a user had better replace, and by what right."""
    name, found = app["id"], links[app["id"]]["replacements"]
    for _, one, targets in (entry for entry in web.of("successor") if entry[0] == name):
        put(found, {**targets[0], "how": "successor", **proof(one)})
    if not declining(app):
        return
    for one in links[name]["forks"]:
        if not declining(web.apps[one["id"]]):
            put(found, {**one, "how": "fork"})
    for other in web.apps.values():
        origin = (other.get("life") or {}).get("origin") or {}
        if origin.get("name", "").lower() == app["repository"]["name"].lower() and other is not app and not declining(other):
            put(found, {"id": other["id"], "how": "fork", "computed": True, "source": other["repository"]["url"]})
    for one in web.stand_ins.get(name, []):
        if not declining(web.apps[one["id"]]):
            put(found, {"id": one["id"], "how": "stand_in", "quote": one["quote"], "source": one["source"]})
    for one in found:
        if "id" in one:
            put(links[one["id"]]["replaces"], {"id": name, "how": one["how"]})
    for other in near:
        if len(found) >= REPLACEMENTS:
            break
        if not declining(other) and closeness(app, other) >= CLOSE:
            put(found, {"id": other["id"], "how": "alternative", "computed": True})


# ---- What a sheet may say (tools/sheets.py).

def written(value) -> bool:
    """A sentence, word for word, and the address on GitHub where it stands."""
    return (isinstance(value.get("quote"), str) and 0 < len(value["quote"]) <= 200 and "\n" not in value["quote"]
            and bool(re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+/((blob/[0-9a-f]{40}|issues|pull|discussions|releases/tag)/\S+|commit/[0-9a-f]{40})", str(value.get("source")))))


def relation(value, name: str) -> bool:
    if not isinstance(value, dict) or value.get("kind") not in KINDS or not written(value):
        return False
    if set(value) != {"kind", "to", "quote", "source"} | ({"adds"} if value["kind"] == "fork_of" else set()):
        return False
    if value["kind"] == "fork_of" and not (isinstance(value["adds"], str) and 0 < len(value["adds"]) <= ADDS and value["adds"] == value["adds"].strip()
                                           and "\n" not in value["adds"] and value["adds"][-1] != "."):
        return False
    to = value["to"]
    if isinstance(to, list):
        return bool(to) and all(isinstance(one, str) and one != name for one in to) and len(set(to)) == len(to) and (value["kind"] == "needs" or len(to) == 1)
    return (isinstance(to, dict) and {"name"} <= set(to) <= {"name", "url"} and isinstance(to["name"], str) and bool(to["name"].strip())
            and value["kind"] not in ("same_project", "stands_in_for") and bool(re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+", to.get("url", "https://github.com/a/b"))))


def author(value) -> bool:
    return isinstance(value, dict) and set(value) == {"login", "quote", "source"} and bool(re.fullmatch(r"[A-Za-z0-9-]{1,39}", str(value["login"]))) and written(value)


def between(sheets: dict[str, dict]) -> list[str]:
    """What is wrong between sheets, in words."""
    wrong = []
    for name, sheet in sheets.items():
        for one in sheet.get("relations", []):
            for other in one["to"] if isinstance(one["to"], list) else []:
                if other not in sheets:
                    wrong.append(f"{name}.json: a relation names {other}, which has no sheet")
                elif one["kind"] == "same_project" and sheet["repository"]["name"].split("/")[0].lower() != sheets[other]["repository"]["name"].split("/")[0].lower():
                    wrong.append(f"{name}.json: {other} is not by the same account: a port by someone else is `port_of`")
    return wrong
