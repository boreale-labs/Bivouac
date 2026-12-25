"""Where to begin: for each need, the few homebrews of a console most people use, above
its list; then those that gain the most stars. Nobody chooses them (site/README.md, "Where to
begin" and "Rising"): they come from the sheets' `purposes`, the quality scale, the risks,
the downloads and the new stars, each day.
"""
import quality
from quality_page import stop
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
USED = 1000                 # downloads: with fewer, too early to send a newcomer there


def fit(app: dict, console: str) -> bool:
    """Looked after, built for today's system, on the Trail at least, and nothing that can brick a console."""
    return (not left(app) and lit(app, console) and (rank(app) or 0) >= quality.LEVELS.index("trail") and downloads(app) >= USED
            and not app.get("unlocks") and not app.get("warns") and all(risk["kind"] != "brick" for risk in app.get("risks") or []))


def picks(apps: list, console: str) -> dict:
    """{category: its few homebrews}: those with no documented risk first, then the most downloaded."""
    found = {}
    for category, purposes in STARTS.items():
        inside = [app for app in on(apps, console) if app["category"] == category and fit(app, console) and (not purposes or set(purposes) & set(app.get("purposes") or []))]
        if inside:
            found[category] = sorted(by_use(inside), key=lambda app: bool(app.get("risks")))[:EACH]
    return found


def shown(app: dict, language: str, catalog: dict, known: dict, home: str, root: str) -> str:
    risks = "".join(f'<span>{said(risk, known, language, "what")}{stop(language)}</span>' for risk in app.get("risks") or [])
    return (f'<li>{tile(app, root)}<div><h4><a href="{home}app/{app["id"]}/">{text(app["name"])}</a></h4><p>{said(app, known, language)}</p>'
            f'{f'<p class="start-risk">{marks(app, catalog)} {risks}</p>' if risks else ""}</div></li>')


def shelf(apps: list, console: str, language: str, catalog: dict, known: dict, home: str, root: str) -> str:
    """The needs side by side, each with the way to all that answer it."""
    cards = []
    for category, few in picks(apps, console).items():
        number = sum(app["category"] == category for app in on(apps, console))
        cards.append(f'<li><h3><a href="?category={category}">{art.tile(category)}<span>{catalog[f"need_{category}"]}</span><small>{number}</small></a></h3>'
                     f'<ul>{"".join(shown(app, language, catalog, known, home, root) for app in few)}</ul></li>')
    if not cards:
        return ""
    return f'<section class="starts" aria-labelledby="starts"><h2 id="starts">{catalog["start_go"]}</h2><p>{catalog["start_how"]}</p><ul class="starts-row">{"".join(cards)}</ul></section>'


def risen(apps: list, console: str) -> list:
    """Those of a console that gain the most stars for their size. What unlocks a console or can brick it is left to the
    list, where the same order can be asked for: nobody is sent there from the top of a page."""
    found = [app for app in by_popularity(on(apps, console)) if rising(app) and not left(app) and not app.get("unlocks")
             and all(risk["kind"] != "brick" for risk in app.get("risks") or [])]
    return sorted(found, key=lambda app: -rising(app))[:SHOWN]


def rise(apps: list, console: str, language: str, catalog: dict, known: dict, home: str, root: str) -> str:
    """What rises, on one line, each with its new stars."""
    cards = "".join(
        f'<li>{tile(app, root)}<div><h4><a href="{home}app/{app["id"]}/">{text(app["name"])}</a></h4><p>{said(app, known, language)}</p>'
        f'{f'<p class="start-risk">{marks(app, catalog)}</p>' if app.get("risks") else ""}'
        f'<p class="new-stars"><b>+{number(app["popularity"]["recent"], language)}</b> {catalog["rise_new"]}</p></div></li>' for app in risen(apps, console))
    if not cards:
        return ""
    return (f'<section class="starts rising" aria-labelledby="rising"><h2 id="rising">{catalog["sort_rising"]}</h2><p>{catalog["rise_text"]} <a href="?sort=rising">{catalog["s_rest"]}</a></p>'
            f'<ul class="starts-row">{cards}</ul></section>')
