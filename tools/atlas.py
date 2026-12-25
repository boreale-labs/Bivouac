"""The games a homebrew was made for, as Atlas has them: Boréale's index of games, whose g/homebrew.json (its
docs/data-files.md) names Bivouac's homebrews by their id, each game with its author's words that say so. A person
wrote that list: nothing here is matched by a name.

Read by each run. When Atlas does not answer, or in a newer schema, a homebrew keeps the games of the last run.
"""
import json
import re
import urllib.request

SCHEMA = 1
LIST = "https://atlas.boreale.dev/g/homebrew.json"
OPEN = "https://atlas.boreale.dev/open/?"           # opens a game by an id, whatever becomes of its page's address
LARGEST = 4 * 1024 * 1024
KINDS = ("engine", "remake", "mods", "tool")        # the order shown
GAME = re.compile(r"(?:Q[1-9]\d{0,11}|(?:steam|gog|epic|ps|ps_product|xbox|switch)/[A-Za-z0-9_-]{1,64})")


def fetch() -> dict:
    with urllib.request.urlopen(urllib.request.Request(LIST, headers={"User-Agent": "bivouac"}), timeout=30) as answer:
        data = answer.read(LARGEST + 1)
    if len(data) > LARGEST:
        raise ValueError("the list is too large")
    return json.loads(data)


def address(game: str) -> str:
    store, _, name = game.rpartition("/")
    return f"{OPEN}{store or 'wikidata'}={name}"


def games(entry: dict) -> list:
    """Those of one homebrew; a kind or a store we do not know is left out."""
    found = {}
    for one in entry["games"]:
        if one["kind"] in KINDS and GAME.fullmatch(one["game"]) and isinstance(one["name"], str) and one["name"].strip():
            found.setdefault(one["game"], {"game": one["game"], "name": " ".join(one["name"].split())[:200], "kind": one["kind"], "url": address(one["game"])})
    return sorted(found.values(), key=lambda one: KINDS.index(one["kind"]))


def add(apps: list, last: dict) -> bool:
    """Writes `games` in the homebrews made for some; `last` is the last run's, by id. False when Atlas said nothing usable."""
    try:
        document = fetch()
        if document["schema"] != SCHEMA:
            raise ValueError(f"schema {document['schema']}")
        listed = {name: games(entry) for name, entry in document["homebrew"].items()}
        answered = True
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"::warning title=Atlas::its list of games cannot be read ({error}): the last run's is kept")
        listed, answered = {name: app.get("games") for name, app in last.items()}, False
    for app in apps:
        app.pop("games", None)
        if listed.get(app["id"]):
            app["games"] = listed[app["id"]]
    return answered
