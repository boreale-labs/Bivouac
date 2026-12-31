"""Two or three homebrews of a console, side by side, on facts alone. The page holds the words
and the drawings; the facts are those of api/1/, which compare.js asks for: nothing is
written once more for it (site/README.md, "Comparing").
"""
import json

import devices
import quality
import quality_page
import site_art as art
from boreale_site import attribute
from site_parts import CONSOLES, MARKED, on

MOST = 3                    # side by side: more would not fit a phone
# The rules told as such; the other facts of the scale have a line of their own.
RULES = ("fingerprint", "built", "guarded", "stable", "reports", "notes")
KINDS = ("cia", "3dsx", "3gx", "firm", "nds", "wuhb", "rpx", "hbl", "wps", "wms", "wup", "dol", "wad", "pbp", "self", "sprx", "data", "pkg", "elf", "bin", "prx", "app", "ipk", "wgt", "tpk", "vpk", "skprx", "suprx", "cube", "gci", "ee", "xbe", "iso", "flash", "xex", "plugin", "stfs", "xenon", "msix", "exe")
WORDS = (
    "cmp_brief", "cmp_least_reach", "cmp_smallest", "cmp_unsure", "cmp_nothing", "cmp_whole", "cmp_no_risk", "cmp_active", "cmp_finished", "cmp_unknown", "cmp_changed",
    "cmp_answered", "cmp_none_asked", "cmp_system", "cmp_unsaid", "cmp_behind", "cmp_no", "cmp_download", "cmp_unpacked", "cmp_no_features", "cmp_missing", "card_failed", "cmp_risks", "cmp_file", "cmp_title", "cmp_open", "rel_conflicts",
    "sort_level", "sort_date", "flt_none", "questions_title", "deep_mark", "grade_of", "qual_title", "qual_word", "chg_title", "chg_none", "chg_unread", "upkeep", "rel_left", "upkeep_archived", "area_upkeep", "area_compatibility",
    "state_up", "state_risk", "state_unknown", "fw_title", "fw_short", "fw_none", "kind_title", "rel_needs", "rel_or", "s_boot", "s_background", "s_replaces", "s_does", "s_languages", "s_downloads",
    "licence", "licence_other", "licence_none", "own_see", "camp_out", "camp_clash", "camp_after", "colon", "copied", "none_title", "rel_similar", "early",
)


def pair(console: str, app: dict, others: list) -> str:
    """The end of the page's address for a homebrew and the first of `others` that console has; nothing when it has none."""
    beside = [one["id"] for one in on(others, console)][:MOST - 1]
    return f"compare/#{console}={','.join([app['id'], *beside])}" if beside else ""


def way(app: dict, others: list) -> str:
    """The same for the console of the homebrew that has the most of them, its first one when they are as many."""
    found = [pair(file["console"], app, others) for file in app["files"]]
    return max(found, key=lambda one: one.count(","), default="")


def start(app: dict, index: dict, home: str, catalog: dict) -> str:
    """On a sheet: the way to put it beside another, chosen on the page it leads to. For the first of its consoles that has one."""
    for file in app["files"]:
        console = file["console"]
        if any(one["id"] != app["id"] and any(other["console"] == console for other in one["files"]) for one in index["apps"]):
            return f'<a class="compare-from" href="{home}compare/#{console}={app["id"]}">{art.BESIDE}<span>{catalog["cmp_do"]}</span></a>'
    return ""


def page(index: dict, language: str, catalog: dict) -> dict:
    words = {key: catalog[key] for key in WORDS}
    words |= {f"rule_q_{rule}": catalog[f"rule_q_{rule}"] for rule in RULES}
    words |= {f"rule_{said}_{rule}": catalog[f"rule_{said}_{rule}"] for rule in RULES for said in ("no", "unknown") if f"rule_{said}_{rule}" in catalog}
    words |= {f"rule_{said}_{rule}_many": catalog[f"rule_{said}_{rule}_many"] for status, said in (("missing", "no"), ("unknown", "unknown"))
              for rule in quality_page.MANY[status] if rule in RULES}
    words |= {f"qual_{name}": catalog[f"qual_{name}"] for name in quality_page.SIGNS}
    words |= {f"chg_{what}": catalog[f"chg_{what}"] for what in quality.CHANGES}
    words |= {f"risk_{kind}": catalog[f"risk_{kind}"] for kind in quality.RISKS}
    words |= {f"grade_{at}": catalog[f"grade_{at}"] for at in range(quality.BEST + 1)}
    words |= {f"kind_{kind}": catalog[f"kind_{kind}"] for kind in KINDS}
    consoles = [(key, name) for key, name in CONSOLES.items() if on(index["apps"], key)]
    label = attribute(catalog["find_label"])
    drawn = {**{f"crests-{at}": art.crests(at) for at in range(quality.BEST + 1)}, "deep": art.DEEP, "note": art.NOTE, **{f"sign-{status}": quality_page.sign(status) for status in quality_page.SIGNS}}
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["cmp_title"]}</h1>\n    <p class="lede">{catalog["cmp_lede"]}</p>\n  </section>',
        "words": attribute(json.dumps(words, ensure_ascii=False)), "consoles": attribute(json.dumps(dict(consoles), ensure_ascii=False)), "marked": " ".join(MARKED),
        # The language of api/1/text/, which has none for English.
        "texts": "" if language == "en-US" else language,
        "clearing": art.clearing(), "drawn": "".join(f'<span data-drawn="{name}">{drawing}</span>' for name, drawing in drawn.items()),
        "symbols": devices.symbols(), "picker": f'<div class="pick-top" data-audience="filter">{devices.choice(index["apps"], catalog, "compare-console")}'
                  f'<div class="filters-words"><input type="search" id="compare-find" data-audience="search" aria-label="{label}" placeholder="{label}" autocomplete="off" autocapitalize="off" spellcheck="false"></div></div>',
    }
