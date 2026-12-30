"""How many people follow and download a homebrew, from GitHub's own counts (docs/popularity.md): what
collect.py writes in the index as `popularity`. It is apart from the quality scale, and the same for
every homebrew.
"""
import datetime
import re
import time
from fnmatch import fnmatchcase

from github import API, ask, room

WINDOW = 28                 # days in which a star is new
HISTORIES = 300             # repositories whose new stars are asked for in one run: one request each
LONGEST = 300               # seconds given to them: the run also has every homebrew to read before it is stopped
FEW = 5                     # stars: with fewer, nothing is asked. It is also the fewest new ones that make a homebrew rise
NEW = 10                    # what a new star counts for, against 1 for an old one
DOWNLOADS = 100             # as many as a star
ARCHIVED = 4                # an archived repository has its points divided by this: nobody there will fix it
CALM = 20                   # added to the older stars, so that a handful of new ones on none does not outrun all the rest

# A release file for a system Bivouac does not list, by its name. One that does not say is taken for the console's.
ELSEWHERE = re.compile(r"\.(exe|msi|msix|dmg|appimage|deb|rpm|flatpak|snap|apk|ipa)$"
                       r"|(?<![a-z])(win(dows)?(32|64)?|mac(os)?(x|64)?|osx|darwin|linux|ubuntu|debian|fedora|android|ios|dreamcast|raspberry|rpi)(?![a-z])", re.IGNORECASE)
# What only the consoles and the televisions run, whatever its name says: a PS4 payload can be called linux.elf.
HERE = re.compile(r"\.(nro|nsp|ovl|cia|3dsx|3gx|firm|nds|wuhb|rpx|wps|wms|dol|wad|gci|elf|bin|pbp|prx|self|sprx|vpk|skprx|suprx|xbe|xex|ipk|wgt|tpk)$", re.IGNORECASE)
# Neither for one nor for the other: what comes with a file.
BESIDE = re.compile(r"\.(sha\d+(sum)?|md5|asc|sig|minisig|blockmap|ya?ml|json|txt)$", re.IGNORECASE)


def assets(repository: dict) -> list[tuple[dict, dict]]:
    """Each file of the releases GitHub gave, with its release. GitHub answers null for one it cannot show."""
    return [(release, asset) for release in filter(None, repository["releases"]["nodes"]) if not release["isDraft"] and release["publishedAt"]
            for asset in filter(None, release["releaseAssets"]["nodes"])]


def share(repository: dict, patterns: list[str]) -> float:
    """The part of its downloads that is for the consoles, among its last releases: a project that is also for
    computers has its stars from everywhere. 1 when nothing says otherwise."""
    here = there = 0
    for _, asset in assets(repository):
        own = any(fnmatchcase(asset["name"], pattern) for pattern in patterns)
        if not own and BESIDE.search(asset["name"]):
            continue
        if own or HERE.search(asset["name"]) or not ELSEWHERE.search(asset["name"]):
            here += asset["downloadCount"]
        else:
            there += asset["downloadCount"]
    return round(max(here / (here + there), .001), 3) if there else 1


def freshen(life: dict, repository: dict, patterns: list[str]) -> None:
    """Today's downloads of the last releases, in a life that may have been read days ago."""
    counts = {}
    for release, asset in assets(repository):
        if any(fnmatchcase(asset["name"], pattern) for pattern in patterns):
            version, date, before = release["tagName"], release["publishedAt"][:10], counts.get(release["tagName"])
            counts[version] = {"version": version, "date": date, "prerelease": release["isPrerelease"], "downloads": asset["downloadCount"] + (before["downloads"] if before else 0)}
    points = {point["version"]: point for point in life["releases"]} | counts
    life["releases"] = sorted(points.values(), key=lambda point: point["date"])
    life["downloads"] = sum(point["downloads"] or 0 for point in life["releases"])


def due(wanted: list[dict], facts: dict, last: dict[str, dict], today: datetime.date) -> list[str]:
    """The repositories whose new stars are asked for in this run: those never asked, the most starred first, then
    those asked the longest ago. Not twice in a day."""
    read = {sheet["repository"]["name"]: (last.get(sheet["id"], {}).get("popularity") or {}).get("read") or "" for sheet in wanted}
    stars = {name: facts[name]["stargazerCount"] for name in read if facts.get(name)}
    return sorted((name for name, many in stars.items() if many >= FEW and read[name] < f"{today}"), key=lambda name: (read[name], -stars[name], name))[:HISTORIES]


def read(names: list[str], today: datetime.date) -> dict[str, list[int]]:
    """The stars each repository got on each of the last days, the oldest first. One GitHub does not give is left out."""
    found, began = {}, time.monotonic()
    for name in names:
        if not room() or time.monotonic() - began > LONGEST:       # The others are asked by the next run.
            break
        try:
            weeks = ask(f"{API}/repos/{name}/stargazers/history?per_page={WINDOW // 7 + 1}", tries=1)
            days = {}
            for week in weeks:
                first = datetime.datetime.fromtimestamp(week["week"], datetime.UTC).date()
                days |= {first + datetime.timedelta(days=at): many for at, many in enumerate(week["days"])}
        except (OSError, ValueError, KeyError, TypeError):
            continue
        found[name] = [days.get(today - datetime.timedelta(days=back), 0) for back in reversed(range(WINDOW))]
    return found


def recent(known: dict, stars: int, today: datetime.date) -> int | None:
    """The new stars, from the days read and what came since; None when they were read too long ago to say."""
    if not known.get("read"):
        return None
    passed = (today - datetime.date.fromisoformat(known["read"])).days
    return min(stars, sum(known["days"][passed:]) + max(0, stars - known["stars"])) if passed < WINDOW else None


def add(one: dict, repository: dict, patterns: list[str], days: list[int] | None, before: dict | None, today: datetime.date) -> None:
    """Writes `popularity` in a homebrew, from GitHub's answer of today and the new stars read today, or by an earlier run."""
    old = (before or {}).get("popularity") or {}
    if one.get("life"):
        freshen(one["life"], repository, patterns)
    stars, part = one["repository"]["stars"], share(repository, patterns)
    known = {"read": f"{today}", "stars": stars, "days": days} if days is not None else {key: old[key] for key in ("read", "stars", "days") if key in old}
    one["popularity"] = points(one, part, known, today)


def again(one: dict, today: datetime.date) -> None:
    """The same from today's stars alone, in a homebrew that is not read in full today: its share and its downloads are those
    of its last reading."""
    if old := one.get("popularity"):
        one["popularity"] = points(one, old["share"], {key: old[key] for key in ("read", "stars", "days") if key in old}, today)


def points(one: dict, part: float, known: dict, today: datetime.date) -> dict:
    stars = one["repository"]["stars"]
    new = recent(known, stars, today)
    here, fresh = stars * part, (new or 0) * part
    points = here + (NEW - 1) * fresh + min((one.get("life") or {}).get("downloads", 0) / DOWNLOADS, stars)
    rising = fresh / (here - fresh + CALM) ** .5 if fresh >= FEW else 0
    if one["repository"].get("archived"):
        points /= ARCHIVED
    return {"points": round(points), "share": part, "recent": new, "rising": round(rising, 2), **known}
