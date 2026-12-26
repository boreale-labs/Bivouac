#!/usr/bin/env python3
"""A source of homebrew in the open format (docs/source.md): made, and checked.
Bivouac's own is one; so is any folder of a plain static host. No dependency.

    tools/source.py make <folder> [--read]
        From <folder>/source.json (its name) and <folder>/app/<id>.json (its
        homebrew), writes a list for each console and completes source.json.
        --read downloads the files whose size or sha256 is missing, to fill them.
    tools/source.py check <folder or address of a source.json> [--read]
        Says what a reader would refuse. --read also downloads every file, to
        compare its size and SHA-256.

Exits 1 when something is wrong. A line that starts with "note:" is advice.
"""
import argparse
import datetime
import hashlib
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urljoin, urlsplit

SCHEMA = 1
CONSOLES = ("switch", "switch2", "n3ds", "nds", "wiiu", "wii", "ps3", "ps4", "ps5", "psp", "vita", "xbox", "xbox360", "xboxone", "webos", "tizen")          # those with readers today; another one is allowed
CARDS = ("switch", "switch2")                           # where `install` says a place on the SD card
WAYS = ("file", "archive")
SOURCE_ID = re.compile(r"[a-z][a-z0-9-]*(\.[a-z0-9][a-z0-9-]*)+")
APP_ID = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
CONSOLE = re.compile(r"[a-z][a-z0-9]{1,15}")
LANGUAGE = re.compile(r"[a-z]{2,3}(-[A-Za-z0-9]{2,8})*")
DIGEST = re.compile(r"[0-9a-f]{64}")
DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
GRAVEST = ("brick", "security", "crash")
SOURCE_MOST, LIST_MOST, SHEET_MOST = 64 << 10, 4 << 20, 256 << 10       # bytes a reader takes, at most
AGENT = {"User-Agent": "bivouac-source-check"}


# -- making -----------------------------------------------------------------

def dump(value) -> bytes:
    """The bytes of a file: the same facts always give the same ones."""
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def gravest(sheet: dict) -> str | None:
    kinds = [risk.get("kind") for risk in sheet.get("risks") or []]
    return next((kind for kind in GRAVEST if kind in kinds), kinds[0] if kinds else None)


def row(sheet: dict, file: dict, raw: bytes) -> dict:
    """What a list says of a homebrew: enough for a screen of them, and to know that one changed."""
    links = sheet.get("links") or {}
    after = next((one["id"] for one in links.get("replacements") or [] if one.get("id") and one.get("how") != "alternative"), None)
    line = {
        "id": sheet["id"], "rev": digest(raw)[:16], "name": sheet["name"], "summary": sheet["summary"],
        "category": sheet.get("category"), "author": (sheet.get("owner") or {}).get("login"),
        "icon": ((sheet.get("pictures") or {}).get("icon") or {}).get("file"),
        "level": (sheet.get("quality") or {}).get("level"), "grade": (sheet.get("quality") or {}).get("grade"), "deep": sheet.get("deep"), "risk": gravest(sheet), "unlocks": sheet.get("unlocks"), "warns": sheet.get("warns"),
        "upkeep": (sheet.get("upkeep") or {}).get("state"), "replaced_by": after,
        "version": file["version"], "date": file.get("date"), "status": file.get("status"), "firmware": file.get("firmware"),
        "size": file.get("size"), "sha256": file.get("sha256"), "installs": bool(file.get("install")),
    }
    if line["firmware"]:
        line["firmware"] = {key: line["firmware"][key] for key in ("min", "max") if line["firmware"].get(key)} or None
    return {key: value for key, value in line.items() if value is not None}


def write(folder: Path, about: dict, sheets: list[dict], texts: dict[str, dict[str, str]], day: str,
          kept: dict[str, bytes] | None = None, each: bool = True) -> dict:
    """The whole source in `folder`: the homebrew, a list for each console, the
    texts of each language (English text to its translation), and source.json.
    `kept` holds the homebrew a person wrote, by id: their files and texts stay as they are.
    `each` also writes a file of texts for each homebrew, the first way they were published:
    a console's file (`sheet_texts`) has them all."""
    def put(name: str, value) -> bytes:
        path, raw = folder / name, dump(value)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return raw

    rows: dict[str, list] = {}
    lines: dict[str, list[str]] = {}       # A console's English texts, each once, in the order of its homebrew.
    for sheet in sorted(sheets, key=lambda one: one["id"]):
        raw = kept[sheet["id"]] if kept else put(f"app/{sheet['id']}.json", {"schema": SCHEMA, **sheet})
        for file in sheet["files"]:
            rows.setdefault(file["console"], []).append(row(sheet, file, raw))
            lines.setdefault(file["console"], []).extend(told(sheet))
        for language, known in () if kept or not each else texts.items():
            put(f"text/{language}/app/{sheet['id']}.json",
                {"schema": SCHEMA, "texts": {line: known[line] for line in told(sheet) if known.get(line, line) != line}})
    lists = []
    for console in sorted(rows, key=lambda one: (CONSOLES.index(one) if one in CONSOLES else len(CONSOLES), one)):
        name = f"apps-{console}.json"
        raw = put(name, {"schema": SCHEMA, "console": console, "apps": rows[console]})
        lists.append({"console": console, "file": name, "count": len(rows[console]), "size": len(raw), "sha256": digest(raw)})
        for language, known in texts.items():
            put(f"text/{language}/{name}", {"schema": SCHEMA, "summaries": {
                one["id"]: known[one["summary"]] for one in rows[console] if known.get(one["summary"])}})
            put(f"text/{language}/sheets-{console}.json", {"schema": SCHEMA, "texts": {
                line: known[line] for line in dict.fromkeys(lines[console]) if known.get(line, line) != line}})
    entry = {**about, "schema": SCHEMA, "updated": day, "lists": lists, "sheets": "app/{id}.json"}
    if texts:
        entry |= {"languages": sorted(texts), "texts": "text/{language}/{file}", "sheet_texts": "text/{language}/sheets-{console}.json"}
    (folder / "source.json").write_text(json.dumps(entry, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return entry


def told(sheet: dict) -> list[str]:
    """Every English text of a sheet that can be translated."""
    lines = [sheet["summary"], *(sheet[field] for field in ("needs", "know") if isinstance(sheet.get(field), str)), *(sheet.get("features") or [])]
    lines += [control["does"] for control in sheet.get("controls") or []]
    lines += [one["adds"] for kind in ("fork_of", "forks") for one in (sheet.get("links") or {}).get(kind) or [] if one.get("adds")]
    lines += [risk[field] for risk in sheet.get("risks") or [] for field in ("what", "protect") if risk.get(field)]
    return list(dict.fromkeys(lines))


def make(folder: Path, read: bool) -> None:
    """A source written by hand, completed."""
    about = json.loads((folder / "source.json").read_text(encoding="utf-8"))
    if about.get("schema", SCHEMA) != SCHEMA:
        raise SystemExit("source.json has a newer schema: left as it is")
    sheets, kept, texts = [], {}, {}
    for path in sorted((folder / "app").glob("*.json")):
        raw = path.read_bytes()
        sheet = json.loads(raw)
        if sheet.get("schema", SCHEMA) != SCHEMA:
            raise SystemExit(f"{path} has a newer schema: left as it is")
        for file in sheet["files"]:
            if not file.get("url"):
                continue                    # said, not downloaded: apps open its page
            if read and not (file.get("size") and file.get("sha256")):
                file["size"], file["sha256"] = weigh(file["url"])
                raw = (json.dumps(sheet, ensure_ascii=False, indent=2) + "\n").encode()
                path.write_bytes(raw)
            if not (file.get("size") and file.get("sha256")):
                raise SystemExit(f"{path}: `size` and `sha256` are needed (--read fills them)")
        sheets.append(sheet)
        kept[sheet["id"]] = raw
    for path in sorted((folder / "text").glob("*/app/*.json")):
        texts.setdefault(path.parent.parent.name, {}).update(json.loads(path.read_text(encoding="utf-8")).get("texts", {}))
    if not sheets:
        raise SystemExit(f"{folder / 'app'}: no homebrew")
    write(folder, about, sheets, texts, datetime.datetime.now(datetime.UTC).date().isoformat(), kept)


# -- reading ----------------------------------------------------------------

class Secure(urllib.request.HTTPRedirectHandler):
    """Follows a redirect to https only."""

    def redirect_request(self, request, stream, code, message, headers, address):
        if urlsplit(address).scheme != "https":
            raise urllib.error.URLError("it redirects to an address that is not https")
        return super().redirect_request(request, stream, code, message, headers, address)


OPENER = urllib.request.build_opener(Secure)


def weigh(address: str) -> tuple[int, str]:
    """The size and the SHA-256 of a file, downloaded and not kept."""
    if urlsplit(address).scheme != "https":
        raise SystemExit(f"{address}: not https")
    size, sha = 0, hashlib.sha256()
    with OPENER.open(urllib.request.Request(address, headers=AGENT), timeout=60) as stream:
        while block := stream.read(1 << 20):
            size += len(block)
            sha.update(block)
    return size, sha.hexdigest()


class Folder:
    """A source on the disk, or at an address: `get` gives a file's bytes, None when it is not there."""

    def __init__(self, where: str):
        self.far = where.startswith("https://")
        path = Path(where)
        self.base = where if self.far else path.parent if path.name.endswith(".json") else path
        self.first = Path(urlsplit(where).path).name if self.far else path.name if path.name.endswith(".json") else "source.json"

    def get(self, name: str, most: int) -> bytes | None:
        if not self.far:
            path = self.base / name
            return path.read_bytes() if path.is_file() else None
        address = urljoin(self.base, name)
        try:
            with OPENER.open(urllib.request.Request(address, headers=AGENT), timeout=30) as stream:
                return stream.read(most + 1)
        except urllib.error.HTTPError as error:
            if error.code in (404, 410):
                return None
            raise


# -- checking ---------------------------------------------------------------

def text(value, longest: int) -> bool:
    return isinstance(value, str) and 0 < len(value) <= longest and value == value.strip() and "\n" not in value


def secure(value) -> bool:
    return isinstance(value, str) and re.fullmatch(r"https://[^\s/@]+(/\S*)?", value) is not None


def inner(value, folder: bool = False) -> bool:
    """A path that stays where it is: relative, without `..`, a drive or a backslash."""
    if not isinstance(value, str) or not value or re.search(r'[\\:*?"<>|\x00-\x1f]', value) or value.startswith("/"):
        return False
    return all(part not in ("", ".", "..") for part in value.removesuffix("/" if folder else "").split("/"))


def install(value, console: str) -> str | None:
    """What is wrong with where a file goes, None when nothing is."""
    if not isinstance(value, dict):
        return "`install` is an object, or null"
    if value.get("how") == "file":
        return None if inner(value.get("to")) else "`install.to` is the file's path on the card, without a leading /"
    if value.get("how") == "archive":
        if value.get("from", "") and not (inner(value["from"], True) and value["from"].endswith("/")):
            return "`install.from` is a folder of the archive, ending with /"
        if value.get("to", "") and not (inner(value["to"], True) and value["to"].endswith("/")):
            return "`install.to` is a folder of the card, ending with /"
        if "take" in value and not (isinstance(value["take"], list) and value["take"] and all(inner(one, True) for one in value["take"])):
            return "`install.take` is a list of paths under `from`"
        return None
    return None if text(value.get("how"), 30) else "`install.how` is missing"


class Check:
    def __init__(self, where: str, read: bool = False):
        self.place, self.read = Folder(where), read
        self.wrong: list[str] = []
        self.notes: list[str] = []

    def load(self, name: str, most: int) -> tuple[dict | None, bytes]:
        raw = self.place.get(name, most)
        if raw is None:
            self.wrong.append(f"{name}: not there")
            return None, b""
        if len(raw) > most:
            self.wrong.append(f"{name}: over {most >> 10} KiB, a console refuses it")
            return None, raw
        try:
            value = json.loads(raw)
        except ValueError:
            self.wrong.append(f"{name}: not JSON")
            return None, raw
        if not isinstance(value, dict) or type(value.get("schema")) is not int:
            self.wrong.append(f"{name}: no integer `schema`")
            return None, raw
        if value["schema"] != SCHEMA:
            self.wrong.append(f"{name}: schema {value['schema']}, this tool reads {SCHEMA}")
            return None, raw
        return value, raw

    def need(self, name: str, good: bool, what: str) -> bool:
        if not good:
            self.wrong.append(f"{name}: {what}")
        return good

    def run(self) -> "Check":
        name = self.place.first
        entry, _ = self.load(name, SOURCE_MOST)
        if entry is None:
            return self
        self.need(name, isinstance(entry.get("id"), str) and len(entry["id"]) <= 100 and SOURCE_ID.fullmatch(entry["id"]) is not None,
                  "`id` is a name you own, reversed, such as org.example.homebrew")
        self.need(name, text(entry.get("name"), 40), "`name` is a line of 40 characters at most")
        self.need(name, text(entry.get("about"), 200), "`about` is a line of 200 characters at most")
        self.need(name, secure(entry.get("home")), "`home` is an https address")
        for field in ("contact", "rules", "moved"):
            self.need(name, field not in entry or secure(entry[field]), f"`{field}` is an https address")
        self.need(name, DAY.fullmatch(str(entry.get("updated"))) is not None, "`updated` is a day, YYYY-MM-DD")
        sheets = entry.get("sheets")
        if not self.need(name, isinstance(sheets, str) and "{id}" in sheets and inner(sheets.replace("{id}", "x")), "`sheets` is a relative path with {id}"):
            return self
        lists = entry.get("lists")
        if not self.need(name, isinstance(lists, list) and lists and all(isinstance(one, dict) for one in lists), "`lists` has a list for each console"):
            return self
        seen: dict[str, tuple[dict, str]] = {}
        listed: dict[str, set] = {}
        for one in lists:
            self.console(name, one, sheets, seen, listed)
        self.need(name, len({one.get("console") for one in lists}) == len(lists), "a console has two lists")
        for sheet, path in seen.values():
            self.links(path, sheet, set(seen))
            for file in sheet["files"]:
                console = file.get("console") if isinstance(file, dict) else None
                self.need(path, sheet["id"] in listed.get(console, ()), f"has a file for {console}, whose list does not name it")
        self.texts(name, entry, [one.get("file") for one in lists], [one["console"] for one in lists if isinstance(one.get("console"), str)])
        return self

    def console(self, name: str, one: dict, sheets: str, seen: dict, listed: dict) -> None:
        console, file = one.get("console"), one.get("file")
        if not self.need(name, isinstance(console, str) and CONSOLE.fullmatch(console) is not None and inner(file), "a list has a `console` and a relative `file`"):
            return
        if console not in CONSOLES:
            self.notes.append(f"{name}: no reader is known for the console {console}")
        content, raw = self.load(file, LIST_MOST)
        if content is None:
            return
        self.need(name, one.get("sha256") == digest(raw) and one.get("size") == len(raw), f"`sha256` or `size` is not the one of {file}: run make again")
        self.need(file, content.get("console") == console, f"`console` is not {console}")
        rows = content.get("apps")
        if not self.need(file, isinstance(rows, list) and all(isinstance(line, dict) for line in rows), "`apps` is a list"):
            return
        self.need(name, one.get("count") == len(rows), f"`count` is not the one of {file}")
        ids = [line.get("id") for line in rows]
        self.need(file, len(set(map(str, ids))) == len(ids), "an id is there twice")
        listed[console] = set(map(str, ids))
        for line in rows:
            self.line(file, console, line, sheets, seen)

    def line(self, file: str, console: str, line: dict, sheets: str, seen: dict) -> None:
        one = line.get("id")
        if not self.need(file, isinstance(one, str) and len(one) <= 64 and APP_ID.fullmatch(one) is not None, f"{one!r} is not an id (lowercase letters, digits, hyphens)"):
            return
        path = sheets.replace("{id}", one)
        if one not in seen:
            sheet, raw = self.load(path, SHEET_MOST)
            if sheet is None or not self.sheet(path, one, sheet):
                return
            seen[one] = (sheet | {"rev": digest(raw)[:16]}, path)
        sheet = seen[one][0]
        self.need(file, line.get("rev") == sheet["rev"], f"{one}: `rev` is not the one of {path}: run make again")
        found = next((each for each in sheet["files"] if each.get("console") == console), None)
        if self.need(file, found is not None, f"{one} has no file for {console}"):
            for field in ("version", "size", "sha256"):
                self.need(file, line.get(field) == found.get(field), f"{one}: `{field}` is not the one of {path}")
            self.need(file, line.get("name") == sheet["name"] and line.get("summary") == sheet["summary"], f"{one}: `name` or `summary` is not the one of {path}")
            self.need(file, line.get("risk") == gravest(sheet), f"{one}: `risk` hides or adds one: run make again")

    def sheet(self, path: str, one: str, sheet: dict) -> bool:
        files = sheet.get("files")
        good = [
            self.need(path, sheet.get("id") == one, f"`id` is not {one}"),
            self.need(path, text(sheet.get("name"), 80), "`name` is a line of 80 characters at most"),
            self.need(path, text(sheet.get("summary"), 120), "`summary` is a line of 120 characters at most"),
            self.need(path, isinstance(files, list) and files and all(isinstance(each, dict) for each in files), "`files` has one entry for each console"),
            self.need(path, isinstance(sheet.get("risks", []), list) and all(isinstance(risk, dict) and text(risk.get("kind"), 30) and text(risk.get("what"), 200)
                                                                          for risk in sheet.get("risks", [])), "a risk has a `kind` and says `what` can happen"),
        ]
        if not all(good):
            return False
        if "risks" not in sheet:
            self.notes.append(f"{path}: no `risks`: apps say that nobody looked")
        for file in files:
            console = file.get("console")
            self.need(path, isinstance(console, str) and CONSOLE.fullmatch(console) is not None, "a file has no `console`")
            self.need(path, text(file.get("version"), 80), f"{console}: `version` is missing")
            self.need(path, file.get("page") is None or secure(file["page"]), f"{console}: `page` is an https address")
            if not any(field in file for field in ("url", "size", "sha256")):
                self.need(path, secure(file.get("page")) and not file.get("install"), f"{console}: without a `url`, a file has a `page` and no `install`")
                continue
            self.need(path, inner(file.get("name")) and "/" not in file["name"], f"{console}: `name` is the file's name")
            self.need(path, type(file.get("size")) is int and file["size"] > 0, f"{console}: `size` is its number of bytes")
            address = self.need(path, secure(file.get("url")), f"{console}: `url` is an https address")
            sealed = self.need(path, isinstance(file.get("sha256"), str) and DIGEST.fullmatch(file["sha256"]) is not None, f"{console}: `sha256` is 64 lowercase hexadecimal digits")
            if file.get("install") is not None:
                problem = install(file["install"], console)
                self.need(path, problem is None, f"{console}: {problem}")
            elif console in CARDS:
                self.notes.append(f"{path}: {console}: no `install`: apps send to the author's page")
            if self.read and address and sealed:
                self.need(path, weigh(file["url"]) == (file["size"], file["sha256"]), f"{console}: the file at `url` is another one")
        self.need(path, len({str(file.get("console")) for file in files}) == len(files), "a console has two files")
        return True

    def links(self, path: str, sheet: dict, ids: set) -> None:
        links = sheet.get("links") or {}
        if not self.need(path, isinstance(links, dict) and all(isinstance(group, list) for group in links.values()), "`links` is an object of lists"):
            return
        for kind, group in links.items():
            for link in group:
                for one in link.get("any", [link]) if isinstance(link, dict) else [None]:
                    self.need(path, isinstance(one, dict) and (one.get("id") in ids if "id" in one else text(one.get("name"), 80)),
                              f"links.{kind}: an `id` of this source, or a `name`")

    def texts(self, name: str, entry: dict, lists: list, consoles: list) -> None:
        pattern, languages = entry.get("texts"), entry.get("languages", [])
        if not languages and pattern is None:
            return
        if not self.need(name, isinstance(pattern, str) and "{language}" in pattern and "{file}" in pattern
                         and inner(pattern.replace("{language}", "x").replace("{file}", "x")), "`texts` is a relative path with {language} and {file}"):
            return
        if not self.need(name, isinstance(languages, list) and all(isinstance(one, str) and LANGUAGE.fullmatch(one) for one in languages), "`languages` is a list of codes such as fr or pt-BR"):
            return
        for language in languages:
            for file in filter(None, lists):
                content, _ = self.load(pattern.replace("{language}", language).replace("{file}", file), LIST_MOST)
                self.need(name, content is None or isinstance(content.get("summaries"), dict), f"{language}: the texts of {file} have no `summaries`")
        whole = entry.get("sheet_texts")
        if whole is None or not self.need(name, isinstance(whole, str) and "{language}" in whole and "{console}" in whole
                                          and inner(whole.replace("{language}", "x").replace("{console}", "x")), "`sheet_texts` is a relative path with {language} and {console}"):
            return
        for language in languages:
            for console in consoles:
                content, _ = self.load(whole.replace("{language}", language).replace("{console}", console), LIST_MOST)
                self.need(name, content is None or (isinstance(content.get("texts"), dict) and all(isinstance(one, str) for one in content["texts"].values())),
                          f"{language}: the texts of the homebrew of {console} have no `texts`")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("make", "check"))
    parser.add_argument("where")
    parser.add_argument("--read", action="store_true")
    asked = parser.parse_args()
    if asked.what == "make":
        make(Path(asked.where), asked.read)
    try:
        done = Check(asked.where, asked.read).run()
    except (OSError, ValueError) as error:
        print(f"{asked.where}: {error}")
        return 1
    print("\n".join([*done.wrong, *(f"note: {line}" for line in done.notes), "" if done.wrong else "a reader takes this source"]).strip())
    return 1 if done.wrong else 0


if __name__ == "__main__":
    sys.exit(main())
