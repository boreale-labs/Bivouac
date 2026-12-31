"""The visitor's own camp: the homebrews they keep, what came out since their last
look and what deserves their attention. It lives in their browser (camp.js,
docs/interoperability.md): the script loads the homebrews of their consoles (lists.py)
and takes theirs. Nothing is sent, and there is no account.
"""
import json

import devices
import site_art as art
from boreale_site import attribute, folder, html_lang

# What camp.js says, besides what the page already holds.
WORDS = ("camp_lit_of", "camp_new_for", "camp_seen", "camp_out", "camp_clash", "camp_after", "rel_camp", "rel_too_quiet", "camp_shared_title", "camp_shared_text", "copied", "none_title",
         "camp_since", "rel_left", "news_back", "news_cleared", "risk_brick", "risk_crash", "risk_security", "risk_protect",
         "camp_away", "camp_kept_missing", "camp_moved_title", "camp_moved_text")
# What carry.js says: the camp on another device, on the console, without internet.
CARRY = ("nav_camp", "camp_lit_of", "camp_post", "copied", "camp_qr", "camp_qr_hide", "camp_qr_long", "camp_bring_wrong", "camp_offline_ready", "camp_offline_not", "camp_to_text", "camp_to_empty", "camp_to_wrong")
# What backup-page.js says, and the one other host the pages may read: the visitor's own Gist (site/assets/backup.js).
SAVE = ("camp_save_on", "camp_save_wait", "camp_save_erase_sure", "camp_save_err_token", "camp_save_err_gone", "camp_save_err_newer", "camp_save_err_broken", "camp_save_err_later")
HOST = "https://api.github.com"


def picker(index: dict, catalog: dict) -> str:
    """The way to every homebrew of a console, as tiles to press (camp.js): a camp is pitched in a few taps."""
    label = attribute(catalog["find_label"])
    return (f'<div class="pick-top">{devices.choice(index["apps"], catalog, "camp-console")}'
            f'<div class="filters-words"><input type="search" id="pick-find" aria-label="{label}" placeholder="{label}" autocomplete="off" autocapitalize="off" spellcheck="false"></div></div>'
            f'<ul class="pick-all"></ul><p class="more-of" hidden><button class="button" type="button">{catalog["s_rest"]}</button></p><p class="pick-none" role="status"></p>')


def manifest(language: str, catalog: dict) -> str:
    """What the browser reads to install the camp as an app: it opens on the camp, in the language it was installed in."""
    root = "../" if folder(language) else "./"
    icons = [{"src": f"{root}assets/icon-{side}.png", "sizes": f"{side}x{side}", "type": "image/png"} for side in (192, 512)]
    return json.dumps({"name": "Bivouac", "description": catalog["camp_lede"], "lang": html_lang(language), "start_url": "camp/", "scope": root, "display": "standalone",
                       "background_color": "#081430", "theme_color": "#081430", "icons": icons}, ensure_ascii=False)


def page(index: dict, catalog: dict) -> dict:
    words = {key: catalog[key] for key in WORDS}
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1 id="camp-title">{catalog["nav_camp"]}</h1>\n    <p class="lede" id="camp-lede">{catalog["camp_lede"]}</p>\n  </section>',
        "words": attribute(json.dumps(words, ensure_ascii=False)), "carry_words": attribute(json.dumps({key: catalog[key] for key in CARRY}, ensure_ascii=False)), "save_words": attribute(json.dumps({key: catalog[key] for key in SAVE}, ensure_ascii=False)), "symbols": art.symbols() + devices.symbols(), "clearing": art.clearing(), "picker": picker(index, catalog),
    }

