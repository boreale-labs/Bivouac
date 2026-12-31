"""The system versions a console's maker has released, for « Works for me » (site/README.md): what an answer may
name. tools/systems.json holds those already read, with where they were read. Each run of tools/works.py adds
what has come out since, from a source that answers a program: the Nintendo update reports, and the update
lists Sony's consoles read themselves. A console with no list here has none we can check, and its system is
not asked. Nothing is written by guess: a version is one of these sources' own, or it is not listed.
"""
import json
import re
import urllib.request
from pathlib import Path

SEED = Path(__file__).with_name("systems.json")
SCHEMA = 1
NINUPDATES = "https://yls8.mtheall.com/ninupdates/reports.php"
# The console of the site for each name of the reports; the New 3DS takes the same numbers as the 3DS.
NINTENDO = {"Switch": "switch", "Switch 2": "switch2", "Old3DS": "n3ds", "New3DS": "n3ds", "WiiU": "wiiu"}
# Each list gives the latest only (over http: their certificate is Sony's own, which no system trusts).
SONY = {
    "ps3": ("http://fus01.ps3.update.playstation.net/update/ps3/list/us/ps3-updatelist.txt", r"SystemSoftwareVersion=(\d\.\d\d)00;"),
    "ps4": ("http://fus01.ps4.update.playstation.net/update/ps4/list/us/ps4-updatelist.xml", r'<system_pup [^>]*label="(\d{1,2}\.\d\d)"'),
    "ps5": ("http://fus01.ps5.update.playstation.net/update/ps5/official/tJMRE80IbXnE9YuG0jzTXgKEjIMoabr6/list/us/updatelist.xml",
            r'<system_pup [^>]*label="\d\d\.\d\d-(\d\d\.\d\d\.\d\d)\.'),
    "vita": ("http://fus01.psp2.update.playstation.net/update/psp2/list/us/psp2-updatelist.xml", r'<version [^>]*label="(\d\.\d\d)"'),
}
# What a version looks like on each console: nothing else is taken from a source.
SHAPES = {
    "switch": r"\d{1,2}\.\d\.\d", "switch2": r"\d{1,2}\.\d\.\d", "wiiu": r"\d\.\d\.\d", "n3ds": r"\d{1,2}\.\d{1,2}\.\d-\d{1,2}",
    "ps3": r"\d\.\d\d(-\d)?", "ps4": r"\d{1,2}\.\d\d(\.\d)?", "ps5": r"\d\d\.\d\d\.\d\d", "vita": r"\d\.\d\d",
}


def newest_first(versions) -> list:
    return sorted(set(versions), key=lambda version: tuple(int(part) for part in re.findall(r"\d+", version)), reverse=True)


def reports(page: str) -> dict:
    """{a console: its versions} of the Nintendo update reports."""
    found = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
        cells = [re.sub(r"<[^>]+>", "", cell).strip() for cell in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        console = NINTENDO.get(cells[2]) if len(cells) > 2 else None
        if not console:
            continue
        # A 3DS region's letter is not part of the number; a rebootless or first-scan entry is no release.
        version = re.sub(r"(?<=-\d\d)[A-Z]$", "", cells[1])
        if re.fullmatch(SHAPES[console], version):
            found.setdefault(console, set()).add(version)
    return {console: newest_first(versions) for console, versions in found.items()}


def get(url: str) -> str:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "bivouac"}), timeout=30) as answer:
        return answer.read(4 * 1024 * 1024).decode("utf-8", "replace")


def fresh(read=get, say=print) -> dict:
    """What the sources say today; one that does not answer gives nothing, and the others still count."""
    found = {}
    try:
        found |= reports(read(NINUPDATES))
    except OSError as error:
        say(f"::warning::the Nintendo update reports did not answer: {error}")
    for console, (url, pattern) in SONY.items():
        try:
            found[console] = [one for one in re.findall(pattern, read(url)) if re.fullmatch(SHAPES[console], one)]
        except OSError as error:
            say(f"::warning::the {console} update list did not answer: {error}")
    return found


def known(*more: dict) -> dict:
    """{a console: its versions, newest first}: the seed, and all that `more` adds to it. Never less than the seed."""
    seed = json.loads(SEED.read_text(encoding="utf-8"))
    found = {console: set(one["versions"]) for console, one in seed["consoles"].items()}
    for added in more:
        for console, versions in added.items():
            if console in found:
                found[console] |= {one for one in versions if isinstance(one, str) and re.fullmatch(SHAPES[console], one)}
    return {console: newest_first(versions) for console, versions in found.items()}
