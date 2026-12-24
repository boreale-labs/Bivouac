"""The sheets (apps/<id>.json): one homebrew each, accepted by a person.
Their format is in docs/format.md; tools/check.py says what is wrong with them.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = 1
CATEGORIES = ("controllers", "emulators", "files", "games", "launchers", "media", "mods",
              "network", "overlays", "saves", "stores", "streaming", "system", "themes")
CONSOLES = ("switch", "switch2")
SUMMARY = 120
FIELDS = {"schema", "id", "name", "summary", "category", "repository", "files", "needs", "ours", "reviewed"}
REQUIRED = FIELDS - {"needs", "ours"}
ADDRESS = re.compile(r"[\w.+-]+@[\w-]+\.\w+")


def load(folder: Path = ROOT / "apps") -> list[dict]:
    """Every sheet, by id. One of a newer schema counts as absent."""
    found = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(folder.glob("*.json"))]
    return [sheet for sheet in found if sheet.get("schema") == SCHEMA]


def withdrawn(root: Path = ROOT) -> set[int]:
    """The repositories whose author asked to be left out."""
    data = json.loads((root / "withdrawn.json").read_text(encoding="utf-8"))
    return {entry["repository"] for entry in data["withdrawn"]} if data.get("schema") == SCHEMA else set()


def problems(name: str, sheet: dict) -> list[str]:
    """What is wrong with one sheet, in words; `name` is its file's, without .json."""
    if not isinstance(sheet, dict):
        return ["is not an object"]
    wrong = [f"misses `{field}`" for field in sorted(REQUIRED - set(sheet))]
    wrong += [f"has an unknown field `{field}`" for field in sorted(set(sheet) - FIELDS)]
    if wrong:
        return wrong
    if sheet["schema"] != SCHEMA:
        wrong.append(f"`schema` must be {SCHEMA}")
    if sheet["id"] != name or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", str(sheet["id"])):
        wrong.append("`id` must be the file's name, in lowercase letters, digits and hyphens")
    for field in ("name", "summary", "needs"):
        value = sheet.get(field, "-")
        if not isinstance(value, str) or not value.strip() or value != value.strip():
            wrong.append(f"`{field}` must be a text")
        elif len(value) > SUMMARY:
            wrong.append(f"`{field}` is over {SUMMARY} characters")
        elif ADDRESS.search(value):
            wrong.append(f"`{field}` holds an e-mail address")
    if isinstance(sheet["summary"], str) and sheet["summary"].endswith("."):
        wrong.append("`summary` is a line, without a full stop")
    if sheet["category"] not in CATEGORIES:
        wrong.append(f"`category` must be one of {', '.join(CATEGORIES)}")
    if sheet.get("ours", True) is not True:
        wrong.append("`ours` is true or absent")
    if not re.fullmatch(r"20\d\d-[01]\d-[0-3]\d", str(sheet["reviewed"])):
        wrong.append("`reviewed` must be a day, YYYY-MM-DD")
    repository = sheet["repository"]
    if (not isinstance(repository, dict) or set(repository) != {"id", "name"} or type(repository["id"]) is not int
            or not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", str(repository["name"]))):
        wrong.append("`repository` must be {id, name}: GitHub's number and owner/name")
    files = sheet["files"]
    if not isinstance(files, list) or not files:
        return wrong + ["`files` must name at least one release file"]
    for entry in files:
        if not isinstance(entry, dict) or not {"console", "file"} <= set(entry) <= {"console", "file", "programs"}:
            wrong.append("each of `files` is {console, file} and maybe `programs`")
        elif entry["console"] not in CONSOLES or not isinstance(entry["file"], str) or not isinstance(entry.get("programs", ""), str):
            wrong.append(f"a file's `console` is {' or '.join(CONSOLES)}, its `file` and `programs` are patterns")
    consoles = [entry.get("console") for entry in files if isinstance(entry, dict)]
    if len(set(map(str, consoles))) != len(consoles):
        wrong.append("`files` has two entries for one console")
    return wrong
