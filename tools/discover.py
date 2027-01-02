#!/usr/bin/env python3
"""The projects that may deserve a sheet, for a person to read: found on GitHub
by topic and by words, and kept when a release has a file for one of the
consoles; with the forks of the homebrews in Bivouac that publish such a file and
have commits of their own. Nothing it finds enters the index by itself.

    tools/discover.py <out-dir> [--days <n>] [--before <found.json>] [--names <owner/name>...]

Writes found.json (every one, the most downloaded first) and found.md, the
first of them, for the issue tools/found.sh keeps. --days: only the projects
that moved in that many days. --before: the list of the run before, whose unread projects stay in this one; with a
file that is not there, the Switch 2 is searched since the beginning. --names: those, whatever they are about, in place
of a search: an old project often has neither topic nor description; and the
other consoles of what has a sheet. Otherwise, what has a sheet, was withdrawn, or was read and
left out (left-out.json) is not named again. Needs GITHUB_TOKEN (public access
is enough).
"""
import argparse
import datetime
import json
import re
import sys
import time
import urllib.error
from fnmatch import fnmatchcase
from pathlib import Path
from urllib.parse import urlencode

import aside
import sheets
from github import API, ask

SCHEMA = 1
REASONS = ("rules", "no-source", "no-file", "not-homebrew", "duplicate", "unfinished")      # why one was left out (docs/format.md)
PAGE, PAGES = 100, 10               # GitHub gives the first thousand answers to a search
PAUSE = 2.1                         # seconds between two searches: GitHub takes thirty a minute
BATCH = 25                          # repositories in one request
SHOWN = 60                          # those named in the issue
YOUNG = 150                         # and of the Switch 2 ones after them: GitHub takes 65 536 characters in an issue
FORKS, FORKS_SHOWN = 20, 40         # of one homebrew, the last that moved; those named in the issue
WEEK = 7                            # the daily run looks at the forks of a seventh of the homebrews: for all of them, GitHub takes over twenty minutes
FORKED_BATCH = 10                   # homebrews in one request for their forks
TOPICS = {
    "switch": ("switch-homebrew", "nintendo-switch-homebrew", "switch-hacking", "libnx", "nx-homebrew", "atmosphere-nx", "tesla-overlay",
               "ultrahand", "ultrahand-overlay", "libtesla", "switchbrew", "horizon-os", "sysmodule", "devkita64", "nro"),
    "switch2": ("nintendo-switch-2", "switch2-homebrew", "switch-2-homebrew", "switch2", "kaihen", "libounce"),
    "n3ds": ("3ds-homebrew", "3ds", "nintendo-3ds", "nintendo-3ds-homebrew", "citro2d", "citro3d", "libctru", "3ds-hacking", "luma3ds", "3dsx", "3gx", "ctrpluginframework", "devkitarm"),
    "nds": ("nds", "nds-homebrew", "nintendo-ds", "nintendo-ds-homebrew", "ds-homebrew", "libnds", "blocksds", "dsi-homebrew", "dsiware", "nintendo-dsi"),
    "wiiu": ("wiiu", "wii-u", "wiiu-homebrew", "wii-u-homebrew", "nintendo-wii-u", "wut", "wiiu-aroma", "wups", "wuhb"),
    "wii": ("wii", "wii-homebrew", "wiibrew", "nintendo-wii", "homebrew-channel", "libogc", "devkitppc", "wiilink", "vwii"),
    "gamecube": ("gamecube", "gamecube-homebrew", "nintendo-gamecube", "libogc2", "picoboot", "gamecube-hacking", "gc-homebrew", "swiss-gc"),
    "ps2": ("ps2", "ps2-homebrew", "playstation-2", "playstation2", "ps2sdk", "ps2dev", "ps2-game", "open-ps2-loader", "freemcboot", "ps2-hacking", "sony-ps2"),
    "ps3": ("ps3", "ps3-homebrew", "playstation-3", "playstation3", "ps3-jailbreak", "ps3hen", "psl1ght", "ps3dev", "webman-mod", "rpcs3"),
    "ps4": ("ps4-homebrew", "ps4-payload", "ps4-jailbreak", "orbisdev", "openorbis", "goldhen"),
    "ps5": ("ps5-homebrew", "ps5-payload", "ps5-jailbreak", "ps5-payload-sdk", "etahen"),
    "psp": ("psp", "psp-homebrew", "pspdev", "pspsdk", "playstation-portable", "psp-game", "psp-plugin", "psp-cfw"),
    "vita": ("psvita", "ps-vita", "playstation-vita", "vita-homebrew", "psvita-homebrew", "ps-vita-homebrew", "vitasdk", "taihen", "henkaku", "vitagl", "pstv"),
    "xbox": ("nxdk", "original-xbox", "og-xbox", "xbox-homebrew", "xbox-original", "ogxbox", "xbmc4xbox"),
    "xbox360": ("xbox-360", "xbox360", "libxenon", "xbox-360-homebrew", "rgh", "xenon"),
    "xboxone": ("xbox-one", "xboxone", "xbox-series-x", "xbox-dev-mode", "uwp"),
    "webos": ("webos-homebrew", "webosbrew", "webos-tv", "lg-webos", "webos-app", "lg-tv"),
    "tizen": ("tizen-tv", "tizenbrew", "samsung-tv", "tizen-app", "tizen"),
    "deck": ("decky-plugin", "decky-loader", "decky", "steamdeck-plugin", "steam-deck-plugin"),
}
WORDS = {
    "switch": ("nintendo switch homebrew", "switch homebrew", "libnx", "switch sysmodule", "tesla overlay switch", "ultrahand overlay", "nintendo switch port", "atmosphere sysmodule"),
    "switch2": ("switch 2 homebrew", "ns2 homebrew", '"switch 2"', "kaihen", "ounce",
                "kaihen in:readme", "libounce in:readme", "ounce nro in:readme"),    # Many have no topic and a few words.
    "n3ds": ("3ds homebrew", "nintendo 3ds", "3ds port", "for the 3ds", "libctru", "citro2d", "luma3ds plugin"),
    "nds": ("nintendo ds homebrew", "nds homebrew", "nintendo ds port", "dsi homebrew", "nintendo dsi", "libnds", "blocksds"),
    "wiiu": ("wii u homebrew", "wiiu homebrew", "wii u port", "wii u", "aroma plugin", "wii u plugin"),
    "wii": ("wii homebrew", "nintendo wii", "wii port", "libogc", "homebrew channel", "devkitppc"),
    "gamecube": ("gamecube homebrew", "nintendo gamecube", "gamecube port", "for the gamecube", "gamecube dol", "libogc2", "picoboot"),
    "ps2": ("ps2 homebrew", "playstation 2", "ps2 port", "ps2 game", "for the ps2", "ps2sdk", "ps2dev", "open ps2 loader", "free mcboot"),
    "ps3": ("ps3 homebrew", "playstation 3", "ps3 port", "ps3 plugin", "ps3hen", "psl1ght", "webman mod"),
    "ps4": ("ps4 homebrew", "ps4 payload", "ps4 port", "openorbis", "goldhen plugin"),
    "ps5": ("ps5 homebrew", "ps5 payload", "ps5 port", "ps5 elf"),
    "psp": ("psp homebrew", "playstation portable", "sony psp", "psp port", "psp game", "psp plugin", "pspsdk", "pspdev"),
    "vita": ("psvita", "ps vita", "playstation vita", "vitasdk", "taihen", "henkaku", "vita homebrew", "vita port", "vita plugin"),
    "xbox": ("original xbox", "og xbox", "xbox homebrew", "nxdk", "xbox port", "xbox dashboard"),
    "xbox360": ("xbox 360 homebrew", "xbox 360 port", "xbox 360 plugin", "libxenon", "dashlaunch", "rgh"),
    "xboxone": ("xbox dev mode", "xbox one homebrew", "xbox series", "xbox uwp", "uwp port"),
    "webos": ("webos tv", "webosbrew", "lg webos", "webos homebrew"),
    "tizen": ("tizen tv", "tizenbrew", "samsung tizen", "samsung tv app"),
    "deck": ("decky plugin", "decky loader", "steam deck plugin"),
}
# The consoles whose homebrews are often forks (a port on someone else's code), which a search leaves out unless asked.
WITH_FORKS = ("switch2",)
# A release file of one of the consoles. An archive says nothing by its name: it counts, and a person looks.
FILES = {"switch": re.compile(r"\.(nro|ovl|nsp)$|(switch|nx|nro|atmosphere).*\.(zip|7z)$", re.IGNORECASE),
         "switch2": re.compile(r"\.nro$|(switch.?2|ns2|nx2|ounce).*\.(zip|7z)$", re.IGNORECASE),
         "n3ds": re.compile(r"\.(cia|3dsx|3gx|firm)$|(?<![a-z])(n?3ds|ctr|luma).*\.(zip|7z)$", re.IGNORECASE),
         "nds": re.compile(r"\.(nds|dsi|srl)$|(?<![a-z0-9])(nds|dsi?|twl)(?![a-z]).*\.(zip|7z)$", re.IGNORECASE),
         "wiiu": re.compile(r"\.(wuhb|rpx|wps|wms)$|(?<![a-z])(wii.?u|wut|aroma|cafe)(?![a-z]).*\.(zip|7z)$", re.IGNORECASE),
         "wii": re.compile(r"\.(dol|wad)$|(?<![a-z])v?wii(?!.?u(?![a-z])).*\.(zip|7z)$", re.IGNORECASE),
         "gamecube": re.compile(r"\.(dol|gci|gcm)$|(?<![a-z])(game.?cube|n?gc|cube)(?![a-z]).*\.(iso|zip|7z|uf2)$", re.IGNORECASE),
         "ps2": re.compile(r"\.(elf|irx|psu)$|(?<![a-z])(ps2|playstation.?2)(?![a-z]).*\.(iso|zip|7z|rar)$", re.IGNORECASE),
         "ps3": re.compile(r"\.(self|sprx)$|ps3.*\.(pkg|bin|zip|7z)$", re.IGNORECASE),
         "ps4": re.compile(r"\.(pkg|prx)$|ps4.*\.(elf|bin|zip|7z)$|\.bin$", re.IGNORECASE),
         "ps5": re.compile(r"\.elf$|ps5.*\.(pkg|bin|zip|7z)$|ppsa.*\.(zip|7z)$", re.IGNORECASE),
         "psp": re.compile(r"\.pbp$|(?<![a-z])psp(?![a-z]).*\.(prx|zip|7z)$", re.IGNORECASE),
         "vita": re.compile(r"\.(vpk|skprx|suprx)$|vita.*\.(zip|7z)$", re.IGNORECASE),
         "xbox": re.compile(r"\.xbe$|(?<![a-z])(og)?xbox(?![a-z]|.?(360|one|series)).*\.(iso|zip|7z)$", re.IGNORECASE),
         "xbox360": re.compile(r"\.(xex|elf32)$|(xbox.?|x)360.*\.(zip|7z)$", re.IGNORECASE),
         "xboxone": re.compile(r"\.(appx|msix)(bundle)?$|(uwp|xbox.?(one|series)).*\.(zip|7z)$", re.IGNORECASE),
         "webos": re.compile(r"\.ipk$", re.IGNORECASE),
         "tizen": re.compile(r"\.(wgt|tpk)$", re.IGNORECASE),
         "deck": re.compile(r"decky.*\.zip$", re.IGNORECASE)}
# A project that says it is for the Switch 2 often names its archive after itself alone: then any archive counts, but
# one named for a computer or a phone.
SWITCH2 = re.compile(r"switch[ _-]?2|(?<![a-z])(ns2|nx2|oun[cz]e)|kaihen", re.IGNORECASE)
ARCHIVE = re.compile(r"^(?!.*(win(dows|32|64)?|linux|mac(os)?|osx|android)(?![a-z])).*\.(zip|7z)$", re.IGNORECASE)
FACTS = """databaseId nameWithOwner description stargazerCount pushedAt isArchived isFork licenseInfo{spdxId} releases(first:5,orderBy:{field:CREATED_AT,direction:DESC}){totalCount
nodes{tagName publishedAt isDraft isPrerelease releaseAssets(first:30){nodes{name size downloadCount}}}}"""
QUERY = "r%d:repository(owner:%s,name:%s){" + FACTS + "}"
FORKED = "r%d:repository(owner:%s,name:%s){nameWithOwner forks(first:" + str(FORKS) + ",orderBy:{field:PUSHED_AT,direction:DESC}){nodes{nameWithOwner pushedAt releases{totalCount}}}}"
AHEAD = "r%d:repository(owner:%s,name:%s){defaultBranchRef{compare(headRef:%s){aheadBy}}}"


def searches(since: datetime.date | None, only: tuple = tuple(FILES), whole: tuple = ()) -> list[tuple[str, str]]:
    """What is asked of GitHub for these consoles: the console, and the search. Words are looked for in the name and the
    description, unless they say where; `whole`: the consoles searched since the beginning, whatever `since` says."""
    asked = [(console, f"topic:{topic}") for console, topics in TOPICS.items() if console in only for topic in topics] + [
        (console, words if " in:" in words else f"{words} in:name,description") for console, several in WORDS.items() if console in only for words in several]
    return [(console, text + (" fork:true" if console in WITH_FORKS else "") + (f" pushed:>={since}" if since and console not in whole else ""))
            for console, text in asked]


def search(text: str) -> list[dict]:
    """GitHub's answers, the most starred first."""
    found = []
    for page in range(1, PAGES + 1):
        answer = ask(f"{API}/search/repositories?{urlencode({'q': text, 'sort': 'stars', 'per_page': PAGE, 'page': page})}")
        time.sleep(PAUSE)
        found += answer["items"]
        if page * PAGE >= answer["total_count"] or not answer["items"]:
            break
    return found


def left_out(root: Path = sheets.ROOT) -> set[int]:
    """The repositories a person read, and did not keep."""
    data = json.loads((root / "left-out.json").read_text(encoding="utf-8"))
    return {entry["repository"] for entry in data["left_out"]} if data.get("schema") == SCHEMA else set()


def together(query: str, asked: list[tuple], size: int) -> list[tuple[tuple, dict]]:
    """Each of `asked`, (owner/name, what else the query wants), with GitHub's answer; one it does not give is left out."""
    found = []
    for start in range(0, len(asked), size):
        batch = asked[start:start + size]
        words = "{" + " ".join(query % (i, *map(json.dumps, (*name.split("/"), *more))) for i, (name, *more) in enumerate(batch)) + "}"
        try:
            answer = ask(f"{API}/graphql", {"query": words}).get("data") or {}
        except (OSError, ValueError) as error:
            print(f"::warning title=discover::GitHub did not give {len(batch)} repositories ({error})")
            continue
        found += [(one, answer[f"r{i}"]) for i, one in enumerate(batch) if answer.get(f"r{i}")]
    return found


def releases(names: list[str]) -> dict[str, dict]:
    """The license and the last releases of each repository; one GitHub does not give is left out."""
    return {name: about for (name,), about in together(QUERY, [(name,) for name in names], BATCH)}


def turn(listed: list[dict], today: datetime.date) -> list[dict]:
    """The homebrews whose forks are looked at that day: each has its day of the week."""
    return [sheet for sheet in listed if sheet["repository"]["id"] % WEEK == today.weekday()]


def like(sheet: dict) -> dict[str, str]:
    """The pattern of each console's file in a sheet. A plugin that Decky's store builds names none; another file that names
    none is said in the log, and the forks of its homebrew are still looked at."""
    for entry in sheet["files"]:
        if "file" not in entry and not sheets.stored(sheet, entry):
            print(f"::warning title=discover::{sheet['repository']['name']}: the sheet names no release file for {entry['console']}")
    return {entry["console"]: entry["file"] for entry in sheet["files"] if "file" in entry}


def forks(listed: list[dict], known: set[int], since: datetime.date | None, only: tuple = tuple(FILES)) -> tuple[list[dict], set[int]]:
    """The forks of the homebrews with a sheet (`listed`) that publish a file for a console, with their original and how many
    commits of their own their release has; and the numbers of those with none: they add nothing. A person judges the rest."""
    met, of = {}, {}
    likes = {sheet["repository"]["name"]: like(sheet) for sheet in listed if any(entry["console"] in only for entry in sheet["files"])}
    for (name,), original in together(FORKED, [(name,) for name in likes], FORKED_BATCH):       # Few facts: GitHub counts what is asked.
        of |= {fork["nameWithOwner"]: (name, original["nameWithOwner"]) for fork in filter(None, original["forks"]["nodes"])
               if fork["releases"]["totalCount"] and not (since and fork["pushedAt"][:10] < str(since))}
    for name, about in releases(list(of)).items():
        sheet, original = of[name]
        for one in ranked([told(about, {console}, likes[sheet].get(console, "")) for console in only], known):
            met[one["repository"]["id"]] = {**one, "fork_of": original, "ahead": None}
    asked = [(one["fork_of"], f"{one['repository']['name'].split('/')[0]}:refs/tags/{one['files'][0]['version']}") for one in met.values()]
    ahead = {one: (answer["defaultBranchRef"] or {}).get("compare") for one, answer in together(AHEAD, asked, BATCH)}
    for one, question in zip(met.values(), asked, strict=True):
        if ahead.get(question):             # GitHub cannot always compare them: then nobody knows, and a person looks.
            one["ahead"] = ahead[question]["aheadBy"]
    return [one for one in met.values() if one["ahead"] != 0], {number for number, one in met.items() if one["ahead"] == 0}


def files(repository: dict, consoles: set[str], like: str = "") -> list[dict]:
    """The files for these consoles in the newest release that has one. `like`: the pattern of another file that is for them."""
    patterns = [FILES[console] for console in consoles]
    if "switch2" in consoles and SWITCH2.search(f"{repository['nameWithOwner']} {repository['description']}"):
        patterns.append(ARCHIVE)
    for release in filter(None, repository["releases"]["nodes"]):
        if release["isDraft"] or not release["publishedAt"]:
            continue
        kept = [{"name": asset["name"], "size": asset["size"], "downloads": asset["downloadCount"], "version": release["tagName"], "date": release["publishedAt"][:10]}
                for asset in filter(None, release["releaseAssets"]["nodes"]) if fnmatchcase(asset["name"], like) or any(pattern.search(asset["name"]) for pattern in patterns)]
        if kept:
            return kept
    return []


def downloads(repository: dict) -> int:
    """Of everything in the last releases: a project that has just published is not judged on one day."""
    return sum(asset["downloadCount"] for release in filter(None, repository["releases"]["nodes"]) for asset in filter(None, release["releaseAssets"]["nodes"]))


def discover(known: set[int], since: datetime.date | None, only: tuple = tuple(FILES), whole: tuple = ()) -> list[dict]:
    """Every project worth a look, the most downloaded first."""
    met = {}
    for console, text in searches(since, only, whole):
        try:
            answers = search(text)
        except urllib.error.HTTPError as error:
            print(f"::warning title=discover::GitHub refused “{text}” ({error.code})")
            continue
        for one in answers:
            if one["id"] not in known:
                met.setdefault(one["id"], {**one, "consoles": set()})["consoles"].add(console)
    facts = releases([one["full_name"] for one in met.values()])
    return ranked([told(facts[one["full_name"]], one["consoles"]) for one in met.values() if one["full_name"] in facts], known)


def named(names: list[str], known: set[int], listed: dict[int, set[str]] | None = None) -> list[dict]:
    """The same, for repositories a person names. One that was renamed has its name of today. One with a sheet (`listed`: its
    number, and the consoles of its files) is told for the other consoles; one with no file for a console, with all it published."""
    listed = listed or {}
    asked = [name for name in dict.fromkeys(name.lower() for name in names) if re.fullmatch(r"[\w.-]+/[\w.-]+", name)]
    found, known = [], known - set(listed)
    for about in releases(asked).values():
        number = about["databaseId"]
        several = [one for console in FILES if console not in listed.get(number, ()) and (one := told(about, {console}))["files"]]
        found += several or ([] if number in listed else [told(about, set(), "*")])
    return ranked(found, known, files=False)


def told(about: dict, consoles: set[str], like: str = "") -> dict:
    """What is said of one project, with its files for these consoles."""
    return {"repository": {"id": about["databaseId"], "name": about["nameWithOwner"]}, "about": about["description"], "consoles": sorted(consoles),
            "stars": about["stargazerCount"], "pushed": (about["pushedAt"] or "")[:10], "archived": about["isArchived"], "fork": about["isFork"],
            "license": (about["licenseInfo"] or {}).get("spdxId"), "downloads": downloads(about), "files": files(about, consoles, like)}


def ranked(projects: list[dict], known: set[int], files: bool = True) -> list[dict]:
    """Those with a file (or not, without `files`) and no sheet, each once, the most downloaded first."""
    found = {}
    for one in projects:
        number = one["repository"]["id"]
        if (one["files"] or not files) and number not in known:
            before = found.setdefault(number, one)
            before["consoles"] = sorted({*before["consoles"], *one["consoles"]})
            before["files"] += [file for file in one["files"] if file not in before["files"]]
    return sorted(found.values(), key=lambda one: (-one["downloads"], one["repository"]["name"].lower()))


def before(path: Path) -> list[dict]:
    """The list of the run before; none when there is no such file, or it has another shape."""
    data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    return data["found"] if data.get("schema") == SCHEMA else []


def kept(found: list[dict], earlier: list[dict], known: set[int]) -> list[dict]:
    """Today's projects, and those of the list before that nobody has ruled on: a search for what moved in a few days
    does not name them again, and they are still to be read. Of one in both, today's facts."""
    new = {one["repository"]["id"] for one in found}
    return ranked([*found, *(one for one in earlier if one["repository"]["id"] not in new)], known)


def cell(text: str | None) -> str:
    """Someone else's words in a table: no link, no mention, no markup."""
    return re.sub(r"\s+", " ", re.sub(r"https?://\S+|[@|<>\[\]`*_#\\]", " ", text or "")).strip()[:120]


def table(projects: list[dict]) -> str:
    rows = [f"| `{one['repository']['name']}` | {', '.join(one['consoles'])} | {one['downloads']} | {one['stars']} | {one['pushed']} | {cell(one['about'])} |" for one in projects]
    return "\n".join(["| Project | Looked for on | Downloads | Stars | Last change | In its words |", "|---|---|--:|--:|---|---|", *rows]) + "\n"


def page(found: list[dict], today: str) -> str:
    """The list a person reads."""
    apart, found = [one for one in found if one.get("fork_of")], [one for one in found if not one.get("fork_of")]
    head = (f"Read on {today}: {len(found)} projects on GitHub have a file for one of the consoles and no sheet. The most downloaded come first.\n\n"
            "Nothing here was checked or accepted: being named says nothing for or against a project. A person reads each one with "
            "[the rules](docs/rules.md), then writes a sheet or adds it to `left-out.json`.\n\n")
    text = head + table(found[:SHOWN])
    # A console that has just opened: few downloads, so they would never be among the first.
    young = sorted((one for one in found[SHOWN:] if "switch2" in one["consoles"]), key=lambda one: one["pushed"], reverse=True)
    if young:
        text += f"\n## Switch 2\n\n{len(young)} more that the Switch 2 searches met, the last changed first.\n\n" + table(young[:YOUNG])
    if not apart:
        return text
    rows = [f"| `{one['repository']['name']}` | `{one['fork_of']}` | {'?' if one['ahead'] is None else one['ahead']} | {one['downloads']} | {one['pushed']} | {cell(one['about'])} |" for one in apart[:FORKS_SHOWN]]
    return text + (f"\n## Forks\n\n{len(apart)} forks of a homebrew in Bivouac publish a file of their own; each day looks at a seventh of the homebrews. One gets a sheet when it adds something, with its author's sentence or a commit "
                   "that shows it ([`fork_of`](docs/relations.md)); the others go to `left-out.json` as `duplicate`.\n\n") + "\n".join(
        ["| Fork | Of | Commits of its own | Downloads | Last change | In its words |", "|---|---|--:|--:|---|---|", *rows]) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--days", type=int)
    parser.add_argument("--consoles", nargs="+", choices=tuple(FILES), default=tuple(FILES))
    parser.add_argument("--names", nargs="+", metavar="OWNER/NAME")
    parser.add_argument("--before", type=Path, metavar="FOUND.JSON")
    options = parser.parse_args()
    today = datetime.datetime.now(datetime.UTC).date()
    known = {sheet["repository"]["id"] for sheet in (*sheets.load(), *aside.load("companions"), *aside.load("lab"))} | sheets.withdrawn() | left_out()
    since = today - datetime.timedelta(days=options.days) if options.days else None
    if options.names:
        listed = {sheet["repository"]["id"]: {entry["console"] for entry in sheet["files"]} for sheet in sheets.load()}
        found = named(options.names, known, listed)
    else:
        start = time.monotonic()
        apart, empty = forks(turn(sheets.load(), today) if since and options.days > WEEK else sheets.load(), known, since, options.consoles)
        print(f"{len(apart)} forks, after {time.monotonic() - start:.0f} s", flush=True)
        earlier = before(options.before) if options.before else []
        whole = WITH_FORKS if options.before and not earlier else ()     # The first list: nothing to carry on from.
        found = ranked([*apart, *discover(known | empty, since, options.consoles, whole)], known)
        if earlier:
            found = kept(found, earlier, known | empty)
        print(f"{len(found)} with the searches, after {time.monotonic() - start:.0f} s")
    options.out.mkdir(parents=True, exist_ok=True)
    (options.out / "found.json").write_text(json.dumps({"schema": SCHEMA, "date": str(today), "found": found}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (options.out / "found.md").write_text(page(found, str(today)), encoding="utf-8")
    print(f"{len(found)} projects to look at")
    return 0


if __name__ == "__main__":
    sys.exit(main())
