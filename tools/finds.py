"""Today's find: one homebrew a day for each console, among those most visitors would not meet
(site/README.md, "Today's find"). Nobody chooses them: the same rule for all, Boréale's included.
The home page holds the day's; finds/<console>.json, the ones the button shows next.
"""
import random
from datetime import date

import site_art as art
import starting
from site_parts import CONSOLES, by_popularity, kept, left, level_mark, lit, on, pictured, rank, row_author, said, sheets_home, site_root, states, text, tile, tint

KNOWN = 10                  # the most popular of a console, already at the top of its list
HELD = 16                   # homebrews in a console's file
SEEN = 7                    # with that many that have a capture, only those
CLEAR = 1                   # the level it takes, in quality.LEVELS


def fit(app: dict, console: str) -> bool:
    """Looked after, built for today's system, gentle with the device, and with an icon or a capture to show."""
    return not left(app) and lit(app, console) and (rank(app) or 0) >= CLEAR and not app.get("warns") and not app.get("unlocks") and starting.gentle(app) and bool(app.get("pictures"))


@kept
def finds(index: dict) -> dict:
    """{console: its homebrews, the day's first}: an order drawn once for each console, and one step further each day."""
    today, found = date.fromisoformat(index["date"]).toordinal(), {}
    for console in CONSOLES:
        inside = [app for app in by_popularity(on(index["apps"], console))[KNOWN:] if fit(app, console)]
        shown = [app for app in inside if app["pictures"].get("shots")]
        those = sorted(shown if len(shown) >= SEEN else inside, key=lambda app: random.Random(f"{console}/{app['id']}").random())
        if those:
            at = today % len(those)
            found[console] = (those[at:] + those[:at])[:HELD]
    return found


def picture(app: dict, root: str, link: str) -> str:
    """Its first capture, or its icon by its tent."""
    if shots := app["pictures"].get("shots"):
        shot = shots[0]
        file, small = pictured(shot["file"]), pictured(shot["small"])
        sizes = f' srcset="{small} 640w, {file} {shot["width"]}w" sizes="(max-width: 760px) 84vw, 520px"' if small != file else ""
        tall = " tall" if shot["height"] > shot["width"] else ""
        return f'<a class="trove-shot{tall}" href="{link}" tabindex="-1" aria-hidden="true"><img src="{small}"{sizes} width="{shot["width"]}" height="{shot["height"]}" alt="" loading="lazy" decoding="async"></a>'
    return f'<a class="trove-shot none-of" href="{link}" tabindex="-1" aria-hidden="true">{tile(app, root)}</a>'


def card(app: dict, console: str, language: str, catalog: dict, known: dict, home: str) -> str:
    root, link = site_root(home, language), f'{sheets_home(home, language)}app/{app["id"]}/'
    file = next(one for one in app["files"] if one["console"] == console)
    return (f'<article class="trove {tint(app)}" data-key="{app["id"]}@{console}" data-version="{text(file["version"])}">{art.postcard(app["id"])}{picture(app, root, link)}'
            f'<div class="trove-said">{tile(app, root)}<div><h3><a href="{link}">{text(app["name"])}</a></h3><p class="trove-by">{row_author(app, catalog)}</p></div>'
            f'<p class="trove-what">{said(app, known, language)}</p><p class="trove-state">{states(app, catalog, console)}{level_mark(app, catalog)}</p>'
            f'<div class="trove-to"><a class="button primary" href="{link}">{catalog["own_see"]}<span class="sr">: {text(app["name"])}</span></a></div></div></article>')


def today(index: dict, language: str, catalog: dict, known: dict, home: str) -> str:
    """The day's, for each console: the first one shows, site.js shows the chosen console's."""
    each = "".join(f'<div class="trove-of" data-console="{console}" data-more="{len(those)}"{" hidden" if at else ""}>{card(those[0], console, language, catalog, known, home)}</div>'
                   for at, (console, those) in enumerate(finds(index).items()))
    if not each:
        return ""
    return (f'<section class="section" id="trove" data-finds="{home}finds/">\n    <div class="section-head"><h2>{catalog["find_title"]}</h2><p>{catalog["find_text"]}</p></div>\n'
            f'    <div class="finds" aria-live="polite">{each}</div>\n    <div class="actions"><button class="button trove-next" type="button" hidden>{catalog["find_next"]}</button></div>\n  </section>')


def files(index: dict, language: str, catalog: dict, known: dict, home: str) -> dict:
    """{console: what its file holds}."""
    return {console: {"finds": [card(app, console, language, catalog, known, home) for app in those]} for console, those in finds(index).items() if len(those) > 1}
