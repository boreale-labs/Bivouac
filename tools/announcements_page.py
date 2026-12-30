"""Where the announcements show: hidden parts of the home page and of the news, which site/assets/announcements.js
fills, and shows only when there is an announcement (tools/announcements.py)."""
from boreale_site import attribute

# Where the branch `announcements` is read (.github/workflows/announcements.yml writes it).
HOST = "https://raw.githubusercontent.com"
FILE = f"{HOST}/boreale-labs/Bivouac/announcements/announcements.json"


def words(catalog: dict) -> str:
    """The texts the script puts in."""
    keys = {"one": "ann_one", "read": "ann_read", "talk": "ann_talk", "github": "ann_github", "older": "ann_older", "english": "ann_english",
            "how": "com_how", "down": "com_down"}
    return "".join(f'<span data-w="{key}">{catalog[name]}</span>' for key, name in keys.items())


def latest(catalog: dict, home: str) -> str:
    """The home page's: the latest one, while it is recent, on its way to the news."""
    return (f'<section class="section ann-latest" id="announcement" hidden data-feed="{FILE}" data-news="{attribute(home)}news/">\n'
            f'    <template class="ann-words">{words(catalog)}</template>\n  </section>')


def every(catalog: dict) -> str:
    """The news page's: each in full, with its reactions and replies on demand."""
    return (f'<section class="section" id="announcements" hidden data-feed="{FILE}">\n    <div class="section-head"><h2>{catalog["ann_title"]}</h2></div>\n'
            f'    <template class="ann-words">{words(catalog)}</template>\n    <div class="ann-list"></div>\n  </section>')
