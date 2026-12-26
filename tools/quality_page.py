"""What the site shows of the quality scale (tools/quality.py): what to know before a
download, a sheet's grade and changes, the filters of a list, and the page that explains it all.

An index made before the scale has none of its fields: nothing is shown then.
"""
from itertools import groupby

import quality
import sheets
import site_art as art
from boreale_site import attribute, landscape
from site_parts import GITHUB, day, fold, limits, link, marks, newest, number, out_of, rank, said, text, when

SIGNS = {"met": '<path d="M4 10.5l4 4 8-9"/>', "missing": '<path d="M5 5l10 10M15 5L5 15"/>', "exempt": '<path d="M4 10h12"/>',
         "unknown": '<path d="M6.5 7.5a3.5 3.5 0 1 1 5.2 3.1c-1.1.6-1.7 1.2-1.7 2.4"/><path d="M10 16.4v.2"/>'}


# ---- On a sheet.

def stop(language: str) -> str:
    """What ends a sentence: a sheet's have none."""
    return "。" if language[:2] in ("ja", "zh") else "."


BANS = ("copies", "others")         # what a sheet warns of that has made makers ban a console or an account


def line(title: str, inside: str, ban: str = "") -> str:
    """One thing to know: its sentence says what can happen, and opens on how to be safe."""
    return f'<li><details><summary><span>{title}{f' <small>{ban}</small>' if ban else ""}</span></summary><div>{inside}</div></details></li>'


def documented(app: dict, risk: dict, language: str, catalog: dict, known: dict) -> str:
    """How to be safe, to whom it happens, and who says so. An author who explains it is thanked for it, not blamed."""
    end = stop(language)
    whom = limits({"firmware": risk.get("system")}, catalog) or catalog["risk_all"]
    own = f'{catalog["risk_author"]} ' if risk["source"].startswith(f'{app["repository"]["url"]}/') else ""
    quote = f'<blockquote lang="en">{text(risk["quote"])}</blockquote>' if risk.get("quote") else ""
    return (f'<p><strong>{catalog["risk_protect"]}</strong> {said(risk, known, language, "protect")}{end} {catalog["risk_versions"].replace("{versions}", whom)}</p>'
            f'{quote}<p class="who-says">{own}<a href="{link(risk["source"])}">{catalog["qual_proof"]}</a>, {when(risk["date"], language)}</p>')


def before(app: dict, language: str, catalog: dict, known: dict) -> str:
    """What to know before the download, in a few calm lines: what it does that goes deep, what is documented, what it handles
    that belongs to others. The one risk read in a file is not here: the file's answer says it."""
    risks = [risk for risk in app.get("risks") or [] if risk["kind"] in quality.RISKS and not risk.get("read")]
    warns = [kind for kind in app.get("warns") or [] if kind in sheets.WARNS]          # A kind of a newer index is not shown.
    # A ban is said only where a maker's online service is left to be cut off from (sheets.OFFLINE).
    online = any(file.get("console") not in sheets.OFFLINE for file in app["files"])
    touches, lines, ban = app.get("touches") or {}, [], catalog["ban_mark"] if online else ""
    words = lambda key: catalog[key if online or f"{key}_offline" not in catalog else f"{key}_offline"]   # noqa: E731
    tell = lambda risk: documented(app, risk, language, catalog, known)   # noqa: E731
    # What its software does to the system is told by the warning on it.
    if signs := [one for one in quality.deep(app) if one != "firmware"]:
        inside = "".join(f'<p>{words(f"deep_{one}_text")}</p>' for one in signs)
        for risk in [risk for risk in risks if risk["kind"] == "brick"]:
            inside += f'<p class="said">{said(risk, known, language, "what")}{stop(language)}</p>{tell(risk)}'
            risks.remove(risk)
        lines.append(line(catalog[f"deep_{signs[0]}_title"], inside, ban if "start" in signs else ""))
    lines += [line(f'{said(risk, known, language, "what")}{stop(language)}', tell(risk)) for risk in risks]
    # The same for everyone: an open door is read in the code, whether or not its author speaks of it.
    if (listens := touches.get("listens") or {}).get("how") == "open" and all(risk["kind"] != "security" for risk in risks):
        lines.append(line(catalog["open_title"], f'<p>{catalog["open_text"]}</p><p class="who-says"><a href="{link(quality.proof(app, listens["where"], touches["read"]))}">{catalog["qual_proof"]}</a></p>'))
    lines += [line(catalog[f"warns_{kind}_title"], f'<p>{words(f"warns_{kind}_text")}</p>', ban if kind in BANS else "") for kind in warns]
    return f'<div class="before"><h2>{catalog["before_title"]}</h2><ul>{"".join(lines)}</ul></div>' if lines else ""


def rule(one: dict, language: str, catalog: dict) -> str:
    value = one.get("value", "")
    # A last change is a day; the rest is a version, a licence or a count, as its source writes it.
    value = (when(value, language) if one["id"] == "tended" else text(value.replace("/", " / "))) if value else ""
    proof = f'<a href="{link(one["source"])}">{catalog["qual_proof"]}<span class="sr">: {catalog[f"rule_q_{one['id']}"]}</span></a>' if one.get("source") else ""
    read = when(one["date"], language) if one.get("date") and one["status"] != "exempt" else ""
    more = " · ".join(filter(None, (f'<b>{catalog[f"qual_{one['status']}"]}</b>', value, proof, read)))
    return f'<li class="{one["status"]}">{sign(one["status"])}<div><p>{catalog[f"rule_q_{one['id']}"]}</p><small>{more}</small></div></li>'


def sign(status: str) -> str:
    return f'<svg class="sign" viewBox="0 0 20 20" aria-hidden="true">{SIGNS[status]}</svg>'


def scale(app: dict, language: str, catalog: dict, home: str) -> str:
    """Its grade, why, and what the next one asks for; then one line for each area, which opens on its rules."""
    at = rank(app)
    if at is None:
        return ""
    name, areas, grade = quality.LEVELS[at], [], quality.grade(app)
    rules = [one for one in app["quality"]["rules"] if one["id"] in quality.RULES and one["status"] in SIGNS]
    for area, inside in groupby(rules, key=lambda one: one["area"]):
        inside = list(inside)
        dots = "".join(f'<i class="{one["status"]}">{sign(one["status"])}</i>' for one in inside)
        counts = ", ".join(f'{catalog[f"qual_{status}"]}{catalog["colon"]}{many}' for status in SIGNS if (many := sum(one["status"] == status for one in inside)))
        areas.append(f'<details><summary><span>{catalog[f"area_{area}"]}</span><span class="dots" role="img" aria-label="{attribute(counts)}">{dots}</span></summary>'
                     f'<ul class="rules">{"".join(rule(one, language, catalog) for one in inside)}</ul></details>')
    areas.append(f'<div class="area-none"><span>{catalog["area_performance"]}</span><p>{catalog["qual_performance"]}</p></div>')
    under = f'{out_of(grade, catalog)} · {catalog[f"qual_{name}"]}' if grade else ""
    why = catalog[f"qual_{name}_text"] if grade else catalog["grade_0_text"]
    asked = [one for one in rules if at + 1 < len(quality.LEVELS) and one["level"] == quality.LEVELS[at + 1] and one["status"] in ("missing", "unknown")]
    lacks = ""
    if asked:
        title = catalog["grade_next"].replace("{grade}", out_of(at + 3, catalog))
        lacks = f'<div class="lacks"><h3>{title}</h3><ul class="rules">{"".join(f'<li class="{one["status"]}">{sign(one["status"])}<div><p>{catalog[f"rule_q_{one['id']}"]}</p><small><b>{catalog[f"qual_{one['status']}"]}</b></small></div></li>' for one in asked)}</ul></div>'
    return fold("quality", catalog["qual_on"], f'<div class="areas">{"".join(areas)}</div>',
                f'<span class="level{"" if grade else " unrated"}">{art.crests(grade)}<span>{catalog[f"grade_{grade}"]}</span></span>',
                f'{f"<p><strong>{under}</strong></p>" if under else ""}<p>{why}</p>{lacks}<p><a href="{home}quality/">{catalog["qual_link"]}</a></p>')


def changes(app: dict, language: str, catalog: dict) -> tuple:
    """What it changes on the console, each with the line of its code; a backup first, where it goes that deep: (the block, in a few words)."""
    if rank(app) is None:
        return "", ""
    touches = app.get("touches") or {}
    if "changes" not in touches:
        return f'<p class="section-text">{catalog["chg_unread"]}</p>', ""
    found = [one for one in touches["changes"] if one["what"] in quality.CHANGES]
    lines = "".join(f'<li>{catalog[f"chg_{one["what"]}"]} <a href="{link(one["source"])}">{catalog["qual_proof"]}<span class="sr">: {catalog[f"chg_{one["what"]}"]}</span></a></li>' for one in found)
    deep, first = {one["what"] for one in found}, ""
    if deep & {"system", "titles"} and any(file["console"] in quality.MARKED for file in app["files"]):
        first = f'<p class="backup">{catalog["chg_backup_switch"]}</p>'
    elif deep & {"system", "titles", "saves", "accounts"}:
        first = f'<p class="backup">{catalog["chg_backup"]}</p>'
    said_on = f'<p class="reach-note">{catalog["chg_text"].replace("{date}", day(app["reviewed"], language))}</p>'
    if not lines:           # Good news is short: the answer, then how it was looked for.
        return f'<p class="section-text">{catalog["chg_none"]}</p>{said_on}', catalog["chg_none"]
    return f'{first}<ul class="changes">{lines}</ul>{said_on}', catalog[f'chg_{found[0]["what"]}']


# ---- In a list: the filters.

def choice(name: str, label: str, options: list) -> str:
    inside = "".join(f'<option value="{value}">{said_}</option>' for value, said_ in options)
    return f'<label class="sort"><span>{label}</span><select name="{name}">{inside}</select></label>'


def filters(apps: list, catalog: dict) -> str:
    if not any(rank(app) is not None for app in apps):
        return ""
    names = [(at, catalog[f"grade_{at + 2}"]) for at in range(1, len(quality.LEVELS))]
    return (choice("level", catalog["qual_word"], [("", catalog["flt_all"]), *((at, catalog["flt_from"].replace("{level}", name) if at < 3 else name) for at, name in names)])
            + choice("does", catalog["toc_console"], [("", catalog["flt_all"]), ("files", catalog["flt_files"]), ("deep", catalog["deep_mark"])]))


def models(apps: list, console: str, catalog: dict) -> str:
    """For the models of a console: what is not kept for another one, then what is made for it. A choice that changes nothing is not there."""
    found = [one for app in apps if (one := newest(app, console).get("model"))]
    names = sheets.MODELS.get(console, {}).items()
    options = [(key, catalog["model_for"].replace("{model}", name)) for key, name in names if any(one["how"] == "only" and one["name"] != key for one in found)]
    options += [(f"made-{key}", catalog["model_made"].replace("{model}", name)) for key, name in names if any(one["name"] == key for one in found)]
    return choice("model", catalog["model_label"], [("", catalog["flt_all"]), *options]) if options else ""


def sorts(apps: list, catalog: dict) -> str:
    if not any(rank(app) is not None for app in apps):
        return ""
    return f'<option value="level">{catalog["sort_level"]}</option><option value="least">{catalog["cmp_least_reach"]}</option>'


# ---- The page that explains it.

def page(index: dict, language: str, catalog: dict, home: str) -> dict:
    """The four levels on one mountain, the highest first; then the answers a rule can have, what asks for care, the limits."""
    apps = index["apps"]
    grades = {0: (2, 1), 1: (3,), 2: (4,), 3: (5,)}          # what each level gives (quality.grade)
    counted = [sum(rank(app) == at for app in apps) for at in range(len(quality.LEVELS))]
    folds, places = [], []
    for at in reversed(range(len(quality.LEVELS))):
        name = quality.LEVELS[at]
        rules = "".join(f'<li>{catalog[f"rule_q_{one}"]}</li>' for one, (asked, _) in quality.RULES.items() if asked == name)
        gives = "".join(f'<span class="level">{art.crests(one)}<span>{catalog[f"grade_{one}"]} <small>{out_of(one, catalog)}</small></span></span>' for one in grades[at])
        many = f' <small>{number(counted[at], language)}</small>' if any(counted) else ""
        places.append(f'<a class="at-{name}" href="#{name}">{catalog[f"qual_{name}"]}{many}</a>')
        folds.append(fold(name, catalog[f"qual_{name}"], f'<ul class="asks">{rules}</ul>' if rules else "", f'<span class="gives">{gives}</span>',
                          f'<p>{catalog["grade_valley"] if not at else catalog[f"qual_{name}_text"]}</p>', opened=at == len(quality.LEVELS) - 1, level=3, among="level"))
    signs = landscape.rows((f'<span class="answer-sign {status}">{sign(status)}{catalog[f"qual_{status}"]}</span>', catalog[f"qual_{status}_text"]) for status in SIGNS)
    deep = landscape.rows((catalog["warns_firmware_title" if one == "firmware" else f"deep_{one}_title"], catalog["warns_firmware_text" if one == "firmware" else f"deep_{one}_text"]) for one in quality.DEPTHS)
    ways = lambda address, words: f'<div class="actions"><a class="button" href="{address}">{words}</a></div>'   # noqa: E731
    paragraphs = lambda *keys: "".join(f"<p>{catalog[key]}</p>" for key in keys)   # noqa: E731
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["qual_title"]}</h1>\n    <p class="lede">{catalog["qual_lede"]}</p>\n  </section>',
        "climb": f'<div class="climb">{art.climb()}{"".join(places)}</div>', "levels": "".join(folds),
        "more": fold("signs", catalog["qual_signs_title"], signs, f'<span class="signs">{"".join(f'<i class="{status}">{sign(status)}</i>' for status in SIGNS)}</span>', paragraphs("qual_signs_text"))
                + fold("care", catalog["qual_risks_title"], deep, marks({"unlocks": True, "category": ""}, catalog), paragraphs("qual_risks_text"))
                + fold("limits", catalog["qual_limits_title"], paragraphs("qual_performance") + ways(f"{GITHUB}/blob/main/docs/quality.md", catalog["rules_link"]), "", paragraphs("qual_limits_text"))
                + fold("contest", catalog["qual_contest_title"], ways(f"{home}yours/", catalog["yours_fix"]), "", paragraphs("qual_contest_text")),
    }
