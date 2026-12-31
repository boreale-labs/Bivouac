"""A page of thousands as a browser puts it together (site/README.md, "Weight"), for the checks
and the tests: what is around it from frame.js and, on a sheet, what is written once for
every language, from the built files alone.
"""
import gzip
import html
import json
import re
from pathlib import Path

import build_site
import once
from boreale_site import folder, html_lang
from site_parts import SHARED

FRAME = re.compile(r'<script src="[^"]*frame\.js"></script>')


def read(path: Path) -> dict:
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def page(out: Path, path: str, language: str = "en-US") -> str:
    """The page at `path` (app/<id>/, author/<name>/), in one language. A variant with no such page (SHARED) reads its
    closest language's, as frame.js and sheet.js show it to a visitor of the variant."""
    base = SHARED.get(language, language)
    own, up = out / folder(language), "../" * path.count("/")
    text = (out / folder(base) / path / "index.html").read_text(encoding="utf-8")
    root = f"{up}../" if folder(base) else up
    home = up if base == language else f"{root}{folder(language)}"
    if base != language:
        near = read(out / path / "sheet.json.gz").get("near", {}).get(html_lang(language), {})
        head, body = text.split("<body", 1)
        parts = build_site.PARTS.split(body)
        parts[::2] = [html.escape(near[said], quote=False) if (said := html.unescape(part)) in near else part for part in parts[::2]]
        body = re.sub(f'href="{re.escape(up)}(?!\\.\\./|app/|author/)', f'href="{home}', "".join(parts))
        text = head.replace(f'<html lang="{html_lang(base)}"', f'<html lang="{html_lang(language)}"') + "<body" + body
    frame = json.loads(re.search(r"const own = (\{.*\});", (own / "frame.js").read_text(encoding="utf-8"))[1])
    placed = lambda html: html.replace("@root@", root).replace("@path@", path)   # noqa: E731
    scripts = "".join(f'\n<script src="{root}assets/{name}" defer></script>' for name in frame["scripts"])
    text = re.sub(r'<link rel="stylesheet" href="[^"]*slim\.css">', lambda _: "".join(f'<link rel="stylesheet" href="{root}assets/{name}.css">' for name in build_site.SLIM_STYLES), text)
    text = text.replace("</head>", placed(f'{frame["head"]}\n{frame["audience"]}\n</head>'), 1)
    text = FRAME.sub(lambda _: placed(frame["header"]), text, count=1)
    text = FRAME.sub(lambda _: placed(frame["footer"]) + scripts, text, count=1)
    text = re.sub(r'(<[^>]*data-draw="([\w-]+)"[^>]*>)', lambda match: match[1] + frame["drawn"][match[2]], text)
    sheet, words, texts = read(out / path / "sheet.json.gz"), read(own / "words.json"), read(own / "texts.json")["said"]
    texts = texts | {name: said[html_lang(language)] for name, said in sheet.get("said", {}).items() if language != "en-US"}
    told = lambda html: once.told(html, words, texts, home, root, up)   # noqa: E731
    # As sheet.js does, in the same places.
    top = {name: told(html) for name, html in sheet.get("top", {}).items()}
    text = text.replace('<p class="trail"></p>', f'<p class="trail">{top.get("trail", "")}</p>')
    text = re.sub(r'(<div class="sheet-get">.*?<div class="actions">.*?)(</div>(?:<ul class="files each">.*?</ul>)?)', lambda found: f'{found[1]}{top.get("keep", "")}{found[2]}{top.get("numbers", "")}{top.get("compare", "")}', text, count=1, flags=re.S)
    text = re.sub(r'<div class="sheet-media(?: has)?">', lambda found: found[0] + top.get("shots", ""), text, count=1)
    # « Works for me », beside the card or after what it does, by the width of the screen.
    text = text.replace('<div class="sheet-main">', top.get("works", "") + '<div class="sheet-main">', 1)
    text = re.sub(r'<section class="section others">.*?</section>', "", text.replace('<div id="rest"></div>', told(sheet["rest"])), flags=re.S)
    if "land" in sheet:
        text = re.sub(r'(<div class="sky [^>]*>)', lambda match: match[1] + sheet["land"], text, count=1)
    return text
