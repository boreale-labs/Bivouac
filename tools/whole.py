"""A page of thousands as a browser puts it together (site/README.md, "Weight"), for the checks
and the tests: what is around it from frame.js and, on a sheet, what is written once for
every language, from the built files alone.
"""
import gzip
import json
import re
from pathlib import Path

import build_site
import once
from boreale_site import folder, html_lang

FRAME = re.compile(r'<script src="[^"]*frame\.js"></script>')


def read(path: Path) -> dict:
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def page(out: Path, path: str, language: str = "en-US") -> str:
    """The page at `path` (app/<id>/, author/<name>/), in one language."""
    own, up = out / folder(language), "../" * path.count("/")
    text = (own / path / "index.html").read_text(encoding="utf-8")
    root = f"{up}../" if folder(language) else up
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
    told = lambda html: once.told(html, words, texts, up, root)   # noqa: E731
    # As sheet.js does, in the same places.
    top = {name: told(html) for name, html in sheet.get("top", {}).items()}
    text = text.replace('<p class="trail"></p>', f'<p class="trail">{top.get("trail", "")}</p>')
    text = re.sub(r'(<div class="sheet-what">.*?)((?:<section class="instead">.*?)?</div>\s*<div class="sheet-get">)', lambda found: f'{found[1]}{top.get("level", "")}{found[2]}', text, count=1, flags=re.S)
    text = re.sub(r'(<div class="sheet-get">.*?)(</div>)', lambda found: f'{found[1]}{top.get("keep", "")}{found[2]}{top.get("numbers", "")}', text, count=1, flags=re.S)
    text = text.replace('<div id="summary"></div>', f'<div id="summary"></div>{top.get("shots", "")}')
    text = re.sub(r'<section class="section others">.*?</section>', "", text.replace('<div id="rest"></div>', told(sheet["rest"])), flags=re.S)
    if "land" in sheet:
        text = re.sub(r'(<div class="sky [^>]*>)', lambda match: match[1] + sheet["land"], text, count=1)
    return text
