"""The visitor's own camp: the homebrews they keep, what came out since their last
look and what deserves their attention. It lives in their browser (camp.js,
docs/interoperability.md): the script loads the homebrews of their consoles (lists.py)
and takes theirs. Nothing is sent, and there is no account.
"""
import json

import site_art as art
from boreale_site import attribute
from site_parts import CONSOLES, on

# What camp.js says, besides what the page already holds.
WORDS = ("camp_lit_of", "camp_new_for", "camp_seen", "camp_out", "camp_clash", "camp_after", "rel_camp", "rel_too_quiet", "camp_shared_title", "camp_shared_text", "copied", "none_title",
         "camp_since", "rel_left", "news_back", "news_cleared", "risk_brick", "risk_crash", "risk_security")


def picker(index: dict, catalog: dict) -> str:
    """The way to every homebrew of a console, as tiles to press (camp.js): a camp is pitched in a few taps."""
    choice = "".join(f'<label><input type="radio" name="camp-console" value="{key}"{"" if at else " checked"}><span>{name}</span></label>'
                     for at, (key, name) in enumerate((key, name) for key, name in CONSOLES.items() if on(index["apps"], key)))
    label = attribute(catalog["find_label"])
    return (f'<div class="pick-top"><fieldset class="pick"><legend class="sr">{catalog["console_label"]}</legend>{choice}</fieldset>'
            f'<div class="filters-words"><input type="search" id="pick-find" aria-label="{label}" placeholder="{label}" autocomplete="off" autocapitalize="off" spellcheck="false"></div></div>'
            f'<ul class="pick-all"></ul><p class="more-of" hidden><button class="button" type="button">{catalog["s_rest"]}</button></p><p class="pick-none" role="status"></p>')


def page(index: dict, catalog: dict) -> dict:
    words = {key: catalog[key] for key in WORDS}
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1 id="camp-title">{catalog["nav_camp"]}</h1>\n    <p class="lede" id="camp-lede">{catalog["camp_lede"]}</p>\n  </section>',
        "words": attribute(json.dumps(words, ensure_ascii=False)), "symbols": art.symbols(), "clearing": art.clearing(), "picker": picker(index, catalog),
    }

