"""The page that says how we check: a real homebrew's sheet, each of its marks numbered and explained beside it,
then the camp, the other devices and the rules. site.js opens what a mark leads to."""
import quality
import site_art as art
import sheets
from boreale_site import landscape
from site_parts import CONSOLES, GITHUB, MARKED, STATES, categories, fold, kept, level_mark, lit, marks, newest, on, rank, row_author, number, said, site_root, size, state, text, tile, tint, when, by_popularity

TENTS = 24                  # at most, for a category of the camp


@kept
def example(index: dict) -> dict | None:
    """The sheet shown: the most popular that has every mark the page explains, by the same rule for all."""
    apps = by_popularity([app for app in index["apps"] if any(file["console"] in MARKED for file in app["files"])])
    whole = lambda app: (len(app["files"]) == 1, lit(app), bool((app.get("pictures") or {}).get("icon")), (rank(app) or 0) >= quality.LEVELS.index("ridge"),   # noqa: E731
                         quality.deep(app) == ["system"], app["category"] not in ("system", "stores"), not set(app.get("warns") or []) & set(sheets.WARNS))
    return max(apps, key=lambda app: sum(whole(app)), default=None)


def answers(catalog: dict) -> str:
    """The three words, each with its mark."""
    return landscape.rows((state(status, catalog), catalog[f"state_{kind}_text"]) for status, kind in STATES.items())


def specimen(app: dict, language: str, catalog: dict, known: dict, home: str) -> tuple:
    """(the sheet, what its marks mean): a mark that this one lacks is left out of both."""
    file = newest(app)
    digest = f'<code>SHA-256 {text(file["sha256"][:8])}…{text(file["sha256"][-4:])}</code>' if file.get("sha256") else ""
    paragraphs = lambda *keys: "".join(f"<p>{catalog[key]}</p>" for key in keys)   # noqa: E731
    way = lambda address, words: f'<div class="actions"><a class="button" href="{home}{address}">{words}</a></div>'   # noqa: E731
    grades = "".join(f'<li><span class="level">{art.crests(at)}<span>{catalog[f"grade_{at}"]}</span></span></li>' for at in range(quality.BEST, -1, -1))
    parts = [
        ("words", state(file["status"], catalog), catalog["words_title"], answers(catalog), paragraphs("step_open_text", "words_text")),
        ("quality", level_mark(app, catalog), catalog["qual_title"], f'<ul class="grades">{grades}</ul>{way("quality/", catalog["qual_link"])}', paragraphs("qual_lede")),
        ("care", marks(app, catalog), catalog["qual_risks_title"], way("quality/#care", catalog["qual_link"]), paragraphs("qual_risks_text")),
        ("take", f'<span class="file"><code>{text(file["name"])}</code> <small>{size(file["size"], language)}</small></span>', catalog["step_take"], paragraphs("step_take_text"), ""),
        ("compare", digest, catalog["step_compare"], paragraphs("step_compare_text"), ""),
        ("again", f'<span class="file"><b>{text(file["version"])}</b> <small>{when(file["date"], language)}</small></span>', catalog["step_again"], paragraphs("step_again_text"), ""),
    ]
    parts = [part for part in parts if part[1]]
    pin = lambda at: f'<span class="pin" aria-hidden="true">{at}</span>'   # noqa: E731
    lines = "".join(f'<li><a href="#{name}"><span>{mark}</span>{pin(at)}</a></li>' for at, (name, mark, *_) in enumerate(parts, 1))
    folds = "".join(fold(name, f"{pin(at)}{title}", body, lede=lede, opened=at == 1, level=3) for at, (name, _, title, body, lede) in enumerate(parts, 1))
    return (f'<div class="specimen {tint(app)}">{art.postcard(app["id"]).replace("trove-land", "specimen-land")}<div class="specimen-who">{tile(app, site_root(home, language))}'
            f'<div><a href="{home}app/{app["id"]}/">{text(app["name"])}</a><small>{row_author(app, catalog)}</small></div></div>'
            f'<p>{said(app, known, language)}</p><ol class="marks">{lines}</ol></div>'), folds


def rows_of_tents(apps: list, console: str, catalog: dict, home: str) -> str:
    """A console's camp: a place on the shore for each category, a tent for each homebrew."""
    places = []
    for category, inside in categories(apps, catalog):
        tents = "".join(art.small(lit(app, console), sum(map(ord, app["id"])) % 3) for app in inside[:TENTS])
        bright = catalog["camp_lit"].replace("{n}", str(sum(lit(app, console) for app in inside)))
        places.append(f'<li class="place n-{min(len(inside), 12)}"><a href="{home}apps/{console}/?category={category}"><span class="tents">{tents}</span>'
                      f'<strong>{catalog.get(f"cat_{category}", category)}</strong> <span class="count">{len(inside)}<span class="sr">, {bright}</span></span></a></li>')
    return f'<h3 class="camp-name">{CONSOLES[console]}</h3><ul class="camp">{"".join(places)}</ul>'


def page(index: dict, language: str, catalog: dict, known: dict, home: str) -> dict:
    camps = [(console, on(index["apps"], console)) for console in MARKED if on(index["apps"], console)]
    tents = [lit(app, console) for console, inside in camps for app in inside]
    shown = example(index)
    sheet, folds = specimen(shown, language, catalog, known, home) if shown else ("", "")
    words = catalog["camp_text"].replace("{n}", f"<b>{number(sum(tents), language)}</b>").replace("{total}", number(len(tents), language))
    rules = landscape.rows((catalog[f"rule_{key}"], catalog[f"rule_{key}_text"]) for key in ("in", "out", "same"))
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["nav_how"]}</h1>\n    <p class="lede">{catalog["how_lede"]}</p>\n  </section>',
        "steps": f'''<section class="section split" id="steps">
    {sheet}
    <div class="beside">
      <div class="section-head"><h2>{catalog["how_sheet"]}</h2><p>{catalog["how_sheet_text"].replace("{name}", text(shown["name"]))}</p></div>
      <div class="folds">{folds}</div>
    </div>
  </section>''' if shown else "",
        "more": (fold("camp", catalog["camp_title"], art.symbols() + "".join(rows_of_tents(inside, console, catalog, home) for console, inside in camps),
                      f'<span class="camp-gist">{art.alone()}{number(sum(tents), language)} / {number(len(tents), language)}</span>', f"<p>{words}</p>", wide=True) if camps else "")
                + fold("station", catalog["q_station"], f'<p>{catalog["station_text"]}</p>')
                + fold("rules", catalog["rules_title"], f'{rules}<div class="actions"><a class="button" href="{GITHUB}/blob/main/docs/rules.md">{catalog["rules_link"]}</a></div>',
                       " / ".join(catalog[f"rule_{key}"] for key in ("in", "out"))),
    }
