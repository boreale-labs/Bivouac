"""What other programs read on the site (docs/interoperability.md): a light list, one
file for each homebrew, the versions alone, their JSON Schemas, a badge to put in a
README, the browsers' search, and the facts a search engine reads in a page.

Addresses hold: api/<schema>/ stays as long as something reads that schema.
"""
import json
import re

import quality
import site_art as art
from boreale_site import html_lang
from colours import GROUND, LIGHT, SOFT, TEXT, night, written
from site_parts import CONSOLES, STATES, lit, marked, rank, text

SCHEMA = 1
API = f"api/{SCHEMA}/"
RAW = "https://cdn.jsdelivr.net/gh/boreale-labs/Bivouac@data/"
NAMES = {"up": "up to date", "risk": "may crash", "unknown": "not verifiable"}
COLOURS = {"up": "#2bbf9c", "risk": "#ffbd66", "unknown": "#a9b8d0"}


def write(path, document) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


# ---- The JSON.

def addresses(app: dict, url: str) -> dict:
    name = app["id"]
    return {"sheet": f"{url}app/{name}/", "json": f"{url}{API}app/{name}.json", "feed": f"{url}app/{name}/feed.xml", "badge": f"{url}badge/{name}.svg"}


def light(app: dict, url: str) -> dict:
    """What a list needs of a homebrew: enough to show it, find it and know that it changed."""
    icon = (app.get("pictures") or {}).get("icon")
    return {
        "id": app["id"], "name": app["name"], "summary": app["summary"], "category": app["category"],
        "author": app["repository"]["name"].split("/")[0], "repository": app["repository"]["name"],
        "files": [{key: file.get(key) for key in ("console", "kind", "version", "date", "prerelease", "status", "url", "size", "sha256")} for file in app["files"]],
        "level": (app.get("quality") or {}).get("level"), "risks": list(dict.fromkeys(risk["kind"] for risk in app.get("risks") or [])),
        "icon": f'{url}{icon["file"]}' if icon else None, "links": addresses(app, url),
    }


def whole(app: dict, url: str) -> dict:
    """All that index.json says of one, its pictures at their full address. No day of its making: the file moves when the homebrew does."""
    found = {"schema": SCHEMA, **{key: value for key, value in app.items() if key != "pictures"}, "links": addresses(app, url)}
    if pictures := app.get("pictures"):
        full = lambda one: {**one, **{key: f"{url}{one[key]}" for key in ("file", "small") if key in one}}   # noqa: E731
        found["pictures"] = {"icon": full(pictures["icon"]) if pictures["icon"] else None, "shots": [full(shot) for shot in pictures["shots"]]}
    return found


def versions(index: dict) -> dict:
    return {f'{app["id"]}@{file["console"]}': file["version"] for app in index["apps"] for file in app["files"]}


def problems(value, schema: dict, root: dict = None, where: str = "") -> list:
    """What a document has against its JSON Schema, for the words ours use: no library reads them here."""
    root = root or schema
    if "$ref" in schema:
        return problems(value, root["$defs"][schema["$ref"].rsplit("/", 1)[1]], root, where)
    kinds = {"object": dict, "array": list, "string": str, "boolean": bool, "integer": int, "number": (int, float), "null": type(None)}
    asked = [schema["type"]] if isinstance(schema.get("type"), str) else schema.get("type") or list(kinds)
    if not any(isinstance(value, kinds[kind]) and not (isinstance(value, bool) and kind in ("integer", "number")) for kind in asked):
        return [f"{where or 'the document'} is not {' or '.join(asked)}"]
    found = []
    if "const" in schema and value != schema["const"]:
        found.append(f"{where} is not {schema['const']}")
    if value is not None and "enum" in schema and value not in schema["enum"]:
        found.append(f"{where} is {value}, not one of {schema['enum']}")
    if isinstance(value, str) and "pattern" in schema and not re.search(schema["pattern"], value):
        found.append(f"{where} is {value!r}, not like {schema['pattern']}")
    if isinstance(value, dict):
        found += [f"{where}.{key} is missing" for key in schema.get("required", []) if key not in value]
        own = schema.get("properties", {})
        for key, one in value.items():
            if key in own:
                found += problems(one, own[key], root, f"{where}.{key}")
            elif isinstance(schema.get("additionalProperties"), dict):
                found += problems(one, schema["additionalProperties"], root, f"{where}.{key}")
    if isinstance(value, list) and "items" in schema:
        for at, one in enumerate(value):
            found += problems(one, schema["items"], root, f"{where}[{at}]")
    return found


# ---- The badges.

NARROW, WIDE = set("fijlrt.,:;'|!()[] ·-"), set("mwMW@")


def width(words: str, size: float) -> int:
    """About how wide a line is in a system sans: the SVG then gives it exactly that place (textLength)."""
    return round(sum(.36 if one in NARROW else .88 if one in WIDE else .68 if one.isupper() else .56 for one in words) * size)


def answer(app: dict) -> tuple:
    """(what a badge says, its colour): the file's answer where there is one, then the level."""
    kinds = {STATES.get(file["status"], "unknown") for file in marked(app)}
    kind = next((one for one in ("risk", "unknown", "up") if one in kinds), None)
    at = rank(app)
    said = " · ".join(filter(None, [NAMES.get(kind), quality.LEVELS[at].title() if at is not None else None])) or "listed"
    return said, COLOURS[kind or ("up" if at else "unknown")]


TENT = '<path d="M1 30Q14 19 20 4Q26 19 39 30Z"/><path d="M19.2 0h1.6v6h-1.6z"/>'


def badge(app: dict) -> str:
    """The small one, as high as the others of a README."""
    said, colour = answer(app)
    first, last = width("Bivouac", 11) + 34, width(said, 11) + 16
    total = first + last
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{total}" height="20" role="img" aria-label="Bivouac: {text(said)}"><title>Bivouac: {text(said)}</title>'
            f'<clipPath id="r"><rect width="{total}" height="20" rx="4"/></clipPath><g clip-path="url(#r)"><path fill="#14233f" d="M0 0h{first}v20H0z"/><path fill="{colour}" d="M{first} 0h{last}v20h-{last}z"/></g>'
            f'<g transform="translate(7 3.500) scale(.42)" fill="#5f7db3">{TENT}<path fill="{LIGHT if lit(app) else "#5f7db3"}" d="M13.4 30Q18.4 21 20 11Q21.6 21 26.6 30Z"/></g>'
            f'<g font-family="Verdana,DejaVu Sans,Geneva,sans-serif" font-size="11"><text x="28" y="14" fill="#fff" textLength="{first - 34}">Bivouac</text>'
            f'<text x="{first + 8}" y="14" fill="#0b1424" textLength="{last - 16}">{text(said)}</text></g></svg>\n')


def card(app: dict) -> str:
    """The large one: the homebrew's own camp, its name, its consoles and its answer."""
    colours = {part: written(colour) for part, colour in night(app).items()}
    said, _ = answer(app)
    name, consoles = app["name"], " · ".join(CONSOLES[file["console"]] for file in app["files"])
    size = min(24, round(24 * 250 / max(250, width(name, 24))))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="400" height="112" viewBox="0 0 400 112" role="img" aria-label="{text(name)}, on Bivouac: {text(said)}"><title>{text(name)}, on Bivouac: {text(said)}</title>'
            f'<defs><linearGradient id="s" x2="0" y2="1"><stop stop-color="{colours["sky_top"]}"/><stop offset=".8" stop-color="{colours["sky_low"]}"/></linearGradient>'
            f'<radialGradient id="g"><stop stop-color="#ffb45e" stop-opacity=".6"/><stop offset="1" stop-color="#ffb45e" stop-opacity="0"/></radialGradient><clipPath id="r"><rect width="400" height="112" rx="16"/></clipPath></defs>'
            f'<g clip-path="url(#r)"><path fill="url(#s)" d="M0 0h400v112H0z"/><g transform="translate(-60 -4) scale(.36)">'
            f'<path fill="{colours["far"]}" d="{art.ridges(app["id"])[0]}"/><path fill="{colours["near"]}" d="{art.ridges(app["id"])[1]}"/></g>'
            f'<path fill="{GROUND}" d="M0 112V104Q120 96 400 102V112z"/>'
            + ('<circle cx="344" cy="88" r="44" fill="url(#g)"/>' if lit(app) else "")
            + f'<g transform="translate(310 50) scale(1.700)" fill="{colours["tent"]}">{TENT}{f"""<path fill="{LIGHT}" d="M13.4 30Q18.4 21 20 11Q21.6 21 26.6 30Z"/>""" if lit(app) else ""}</g></g>'
            f'<g font-family="-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif" fill="{TEXT}"><text x="22" y="40" font-size="{size}" font-weight="700">{text(name)}</text>'
            f'<text x="22" y="62" font-size="13" fill="{SOFT}">{consoles}</text><text x="22" y="86" font-size="13" font-weight="600">Bivouac<tspan font-weight="400" fill="{SOFT}">  {text(said)}</tspan></text></g></svg>\n')


# ---- What browsers and search engines read.

def opensearch(site, language: str, catalog: dict) -> str:
    """Bivouac among a browser's search engines."""
    return ('<?xml version="1.0" encoding="utf-8"?>\n<OpenSearchDescription xmlns="http://a9.com/-/spec/opensearch/1.1/">'
            f'<ShortName>Bivouac</ShortName><Description>{text(catalog["sites_bivouac"])}</Description><InputEncoding>UTF-8</InputEncoding><Language>{html_lang(language)}</Language>'
            f'<Image width="16" height="16" type="image/x-icon">{site.url}favicon.ico</Image>'
            f'<Url type="text/html" template="{site.address(language, "apps/")}?q={{searchTerms}}"/></OpenSearchDescription>\n')


def data(document: dict) -> str:
    """Facts for search engines (schema.org), where no text of the index can close the element."""
    return f'<script type="application/ld+json">{json.dumps(document, ensure_ascii=False, separators=(",", ":")).replace("<", chr(92) + "u003c")}</script>'


def program(app: dict, summary: str, language: str, catalog: dict, site) -> str:
    """A sheet's: the program and where the page stands. No rating and no price: nobody gave any."""
    where, file = site.address(language, f"app/{app['id']}/"), max(app["files"], key=lambda one: one["date"])
    icon, repository = (app.get("pictures") or {}).get("icon"), app["repository"]
    about = {"@type": "SoftwareApplication", "@id": f"{where}#program", "name": app["name"], "description": summary, "url": where, "inLanguage": html_lang(language),
             "operatingSystem": ", ".join(CONSOLES[one["console"]].replace("\u00a0", " ") for one in app["files"]), "applicationCategory": catalog.get(f"cat_{app['category']}", app["category"]),
             "softwareVersion": file["version"], "dateModified": file["date"], "downloadUrl": file["url"], "releaseNotes": file["page"], "sameAs": repository["url"],
             "author": {**({"@type": "Organization"} if app.get("ours") else {}), "name": repository["name"].split("/")[0], "url": f"https://github.com/{repository['name'].split('/')[0]}"}}
    if icon:
        about["image"] = f"{site.url}{icon['file']}"
    if repository["license"] and repository["license"] != "other":
        about["license"] = f"https://spdx.org/licenses/{repository['license']}.html"
    first = app["files"][0]["console"]
    steps = [(catalog["nav_apps"], "apps/"), (CONSOLES[first], f"apps/{first}/"), (app["name"], f"app/{app['id']}/")]
    return data({"@context": "https://schema.org", "@graph": [about, {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": at, "name": name, "item": site.address(language, path)} for at, (name, path) in enumerate(steps, 1)]}]})


def website(language: str, catalog: dict, site) -> str:
    """The home page's: the site, and how to search it."""
    return data({"@context": "https://schema.org", "@type": "WebSite", "name": "Bivouac", "url": site.address(language), "inLanguage": html_lang(language), "description": catalog["description_home"],
                 "potentialAction": {"@type": "SearchAction", "target": f'{site.address(language, "apps/")}?q={{search_term_string}}', "query-input": "required name=search_term_string"}})


def dataset(index: dict, language: str, catalog: dict, site) -> str:
    """The index as a set of data, for the search engines that list them."""
    return data({"@context": "https://schema.org", "@type": "Dataset", "name": "Bivouac", "description": catalog["open_lede"], "url": site.address(language, "data/"), "dateModified": index["date"],
                 "isAccessibleForFree": True, "creator": {"@type": "Organization", "name": "Boréale", "url": "https://boreale.dev/"},
                 "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": address} for address in (f"{RAW}index.json", f"{site.url}{API}apps.json")]})


def check(out) -> list:
    """What each file of the built site's api/ has against its schema."""
    found, folder = [], out / API
    schemas = {name: json.loads((folder / f"{name}.schema.json").read_text(encoding="utf-8")) for name in ("app", "apps", "versions")}
    for path, name in [(folder / "apps.json", "apps"), (folder / "versions.json", "versions"), *((path, "app") for path in sorted((folder / "app").glob("*.json")))]:
        found += [f"{path.relative_to(out)}: {one}" for one in problems(json.loads(path.read_text(encoding="utf-8")), schemas[name])]
    return found


def publish(out, index: dict, site, source) -> None:
    """Every file above, in the built site; `source` is site/, whose api/ holds the schemas."""
    url, head = site.url, {"schema": SCHEMA, "date": index["date"]}
    write(out / API / "apps.json", {**head, "apps": [light(app, url) for app in index["apps"]]})
    write(out / API / "versions.json", {**head, "versions": versions(index)})
    for path in sorted((source / "api").glob("*.schema.json")):
        write(out / API / path.name, {**json.loads(path.read_text(encoding="utf-8")), "$id": f"{url}{API}{path.name}"})
    (out / "badge").mkdir(exist_ok=True)
    for app in index["apps"]:
        said, colour = answer(app)
        write(out / API / "app" / f"{app['id']}.json", whole(app, url))
        write(out / "badge" / f"{app['id']}.json", {"schemaVersion": 1, "label": "Bivouac", "message": said, "color": colour, "labelColor": "#14233f"})
        (out / "badge" / f"{app['id']}.svg").write_text(badge(app), encoding="utf-8")
        (out / "badge" / f"{app['id']}-card.svg").write_text(card(app), encoding="utf-8")
