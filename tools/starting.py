"""Where to begin: for each need, the few homebrews of a console most people use, above
its list; then those that gain the most stars. Nobody chooses them (site/README.md, "Where to
begin" and "Rising"): they come from the sheets' `purposes`, the quality scale, what each does,
the downloads and the new stars, each day.
"""
import quality
from site_parts import art, by_popularity, by_use, downloads, left, lit, marks, number, on, rank, rising, said, text, tile

# A need, by its category, and the purposes that answer it best: what most people look for there. None: all of the category.
STARTS = {
    "saves": ("save-manager",),
    "launchers": ("homebrew-menu", "payload-launcher"),
    "files": ("file-manager",),
    "stores": ("homebrew-store",),
    "themes": ("home-themes",),
    "controllers": ("bluetooth-controllers", "usb-controllers"),
    "streaming": ("pc-streaming", "remote-play", "cloud-gaming"),
    "media": ("video-player", "media-server-client", "youtube", "music-player"),
    "emulators": (),
}
EACH = 3                    # homebrews for a need
SHOWN = 6                   # homebrews that rise
USED = 5000                 # downloads: with fewer, too early to send a newcomer there
ALONE = 10_000              # for one that is alone to answer its need: with fewer, better no need than a poor answer
BESIDE = 25                 # one downloaded that many times less than the first of its need is no choice beside it
LEAST = 2                   # needs in the shelf: under one title alone, it says nothing of where to begin


def gentle(app: dict) -> bool:
    """Nothing it does can by itself stop a device from starting or damage it: a file manager that can open the system's files
    stays, a bootloader does not. A risk its author explains keeps nobody out."""
    return not set(quality.deep(app)) - {"system"}


def mainly(app: dict, purposes: tuple) -> bool:
    """Made for that first of all: a camera's viewer that also plays a video is no video player. Under the emulators, only what emulates."""
    first = next(iter(app.get("purposes") or []), "")
    return first in purposes if purposes else first.startswith("emulator-")


def fit(app: dict, console: str) -> bool:
    """Looked after, built for today's system, on the Trail at least, and gentle with the device."""
    return (not left(app) and lit(app, console) and (rank(app) or 0) >= quality.LEVELS.index("trail") and downloads(app) >= USED
            and not app.get("warns") and gentle(app))


def picks(apps: list, console: str) -> dict:
    """{category: its few homebrews}: the most downloaded; no need whose only answer is hardly used."""
    found = {}
    for category, purposes in STARTS.items():
        inside = [app for app in on(apps, console) if app["category"] == category and fit(app, console) and mainly(app, purposes)]
        few = by_use(inside)[:EACH]
        few = [app for app in few if downloads(app) * BESIDE >= downloads(few[0])]
        if len(few) > 1 or few and downloads(few[0]) >= ALONE:
            found[category] = few
    return found


def shown(app: dict, language: str, catalog: dict, known: dict, home: str, root: str) -> str:
    return (f'<li>{tile(app, root)}<div><h4><a href="{home}app/{app["id"]}/">{text(app["name"])}</a></h4><p>{said(app, known, language)}</p>'
            f'{f'<p class="start-deep">{sign}</p>' if (sign := marks(app, catalog)) else ""}</div></li>')


def shelf(apps: list, console: str, language: str, catalog: dict, known: dict, home: str, root: str) -> str:
    """The needs side by side, each with the way to all that answer it."""
    cards = []
    for category, few in picks(apps, console).items():
        number = sum(app["category"] == category for app in on(apps, console))
        cards.append(f'<li><h3><a href="?category={category}">{art.tile(category)}<span>{catalog[f"need_{category}"]}</span><small>{number}</small></a></h3>'
                     f'<ul>{"".join(shown(app, language, catalog, known, home, root) for app in few)}</ul></li>')
    if len(cards) < LEAST:
        return ""
    return f'<section class="starts" aria-labelledby="starts"><h2 id="starts">{catalog["start_go"]}</h2><p>{catalog["start_how"]}</p><ul class="starts-row">{"".join(cards)}</ul></section>'


def risen(apps: list, console: str) -> list:
    """Those of a console that gain the most stars for their size. What is not gentle with the device is left to the
    list, where the same order can be asked for: nobody is sent there from the top of a page."""
    found = [app for app in by_popularity(on(apps, console)) if rising(app) and not left(app) and gentle(app)]
    return sorted(found, key=lambda app: -rising(app))[:SHOWN]


def rise(apps: list, console: str, language: str, catalog: dict, known: dict, home: str, root: str) -> str:
    """What rises, on one line, each with its new stars."""
    cards = "".join(
        f'<li>{tile(app, root)}<div><h4><a href="{home}app/{app["id"]}/">{text(app["name"])}</a></h4><p>{said(app, known, language)}</p>'
        f'{f'<p class="start-deep">{sign}</p>' if (sign := marks(app, catalog)) else ""}'
        f'<p class="new-stars"><b>+{number(app["popularity"]["recent"], language)}</b> {catalog["rise_new"]}</p></div></li>' for app in risen(apps, console))
    if not cards:
        return ""
    return (f'<section class="starts rising" aria-labelledby="rising"><h2 id="rising">{catalog["sort_rising"]}</h2><p>{catalog["rise_text"]} <a href="?sort=rising">{catalog["s_rest"]}</a></p>'
            f'<ul class="starts-row">{cards}</ul></section>')
