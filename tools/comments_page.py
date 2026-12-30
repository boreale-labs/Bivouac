"""A sheet's comments: the frame site/assets/talk.js opens on the sheet's discussion (giscus), and the
looks that mark its author in it (tools/comments.py says where the discussions are)."""
from pathlib import Path

from boreale_site import attribute

from site_parts import GITHUB, fold, link

# The language giscus is asked for, by the page's own (its `lang`); the others are asked for as they are.
FRAMED = {"en-US": "en", "es-419": "es", "fr-CA": "fr", "pt-BR": "pt", "zh-Hans": "zh-CN", "zh-Hant": "zh-TW"}
LOOKS = "talk"      # assets/talk/: one file for each owner of a homebrew


def owner(app: dict) -> str:
    """Who owns the repository the sheet is read from: the homebrew's author, as GitHub knows them."""
    return app["repository"]["name"].split("/")[0]


def part(app: dict, place: dict | None, catalog: dict, above: str = "") -> str:
    """The sheet's part, with `above` (« Works for me », tools/works_page.py) over the frame; nothing while the
    discussions have no place."""
    if not place:
        return ""
    wanted = {"term": f"app/{app['id']}", "repo": place["repo"], "category": place["category"], "name": place["name"],
              "owner": owner(app).lower(), "count": catalog["com_count"], "none": catalog["com_none"], "down": catalog["com_down"]}
    data = " ".join(f'data-{key}="{attribute(value)}"' for key, value in wanted.items())
    said = f'{above}<div class="talk" {data}></div><p class="talk-how">{catalog["likes_how"]} {catalog["com_how"]} <a href="{link(f"{GITHUB}/discussions")}">{catalog["com_github"]}</a></p>'
    gist = f'<span data-likes="{attribute(app["id"])}" data-word="{attribute(catalog["likes_count"])}"></span> <span data-talk-count></span>'
    return fold("comments", catalog["com_title"], said, gist, f'<p>{catalog["com_text"]}</p>', opened=True)


def looks(assets: Path, apps: list, catalogs: dict) -> None:
    """The frame's looks: assets/talk.css with the word for « Author » in each language, then one file for each owner,
    which puts it after that account's name. Each language's `catalogs` is by the `lang` the frame gives its page."""
    words = "".join(f'html[lang="{lang}"] main {{ --talk-author: "{catalog["com_author"]}"; }}\n' for lang, catalog in catalogs.items())
    with (assets / "talk.css").open("a", encoding="utf-8") as sheet:
        sheet.write(words)
    (assets / LOOKS).mkdir(exist_ok=True)
    for name in sorted({owner(app) for app in apps}):
        by = f'[href="https://github.com/{name}" i]'
        (assets / LOOKS / f"{name.lower()}.css").write_text(
            f'@import url("../talk.css");\na.gsc-comment-author-avatar{by}::after, .gsc-reply-author a{by}::after {{ content: var(--talk-author, "Author"); }}\n', encoding="utf-8")
