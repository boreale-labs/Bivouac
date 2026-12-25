"""A page of thousands as a browser puts it together (site/README.md, "Weight"), for the checks
and the tests: what is around it from frame.js and, on a sheet, what is written once for
every language, from the built files alone.
"""
import json
import re
from pathlib import Path

import once
from boreale_site import folder

FRAME = re.compile(r'<script src="[^"]*frame\.js"></script>')


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def page(out: Path, path: str, language: str = "en-US") -> str:
    """The page at `path` (app/<id>/, author/<name>/), in one language."""
    own, up = out / folder(language), "../" * path.count("/")
    text = (own / path / "index.html").read_text(encoding="utf-8")
    root = f"{up}../" if folder(language) else up
    frame = json.loads(re.search(r"const own = (\{.*\});", (own / "frame.js").read_text(encoding="utf-8"))[1])
    placed = lambda html: html.replace("@root@", root).replace("@path@", path)   # noqa: E731
    scripts = "".join(f'\n<script src="{root}assets/{name}" defer></script>' for name in frame["scripts"])
    text = FRAME.sub(lambda _: placed(frame["header"]), text, count=1)
    text = FRAME.sub(lambda _: placed(frame["footer"]) + scripts, text, count=1)
    text = re.sub(r'(<[^>]*data-draw="([\w-]+)"[^>]*>)', lambda match: match[1] + frame["drawn"][match[2]], text)
    if place := re.search(r'<div id="rest" data-from="[^"]*"></div>', text):
        sheet = read(out / path / "sheet.json")
        rest = once.told(sheet["rest"], read(own / "words.json"), read(own / "texts.json")["said"], up, root)
        text = re.sub(r'<section class="section others">.*?</section>', "", text.replace(place[0], rest), flags=re.S)
        text = re.sub(r'(<div class="sky [^>]*>)', lambda match: match[1] + sheet["land"], text, count=1)
    return text
