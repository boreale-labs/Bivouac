"""What the site shows of the quality scale (tools/quality.py): a sheet's risks, level
and changes, the filters of a list, and the page that explains it all.

An index made before the scale has none of its fields: nothing is shown then.
"""
from itertools import groupby

import quality
import sheets
import site_art as art
from boreale_site import attribute, landscape
from site_parts import GITHUB, day, limits, link, rank, said, text, when

SIGNS = {"met": '<path d="M4 10.5l4 4 8-9"/>', "missing": '<path d="M5 5l10 10M15 5L5 15"/>', "exempt": '<path d="M4 10h12"/>',
         "unknown": '<path d="M6.5 7.5a3.5 3.5 0 1 1 5.2 3.1c-1.1.6-1.7 1.2-1.7 2.4"/><path d="M10 16.4v.2"/>'}


# ---- On a sheet.

def stop(language: str) -> str:
    """What ends a sentence: a sheet's have none."""
    return "。" if language[:2] in ("ja", "zh") else "."


def warnings(kinds: list, catalog: dict) -> list[str]:
    """What it may fetch, read or hold that belongs to others. A kind of a newer index is not shown."""
    return [f'''<li class="warns">{art.WARNING}<div><h2>{catalog[f"warns_{kind}_title"]}</h2>
      <p class="risk-what">{catalog[f"warns_{kind}_text"]}</p></div></li>''' for kind in kinds if kind in sheets.WARNS]


def risks(app: dict, language: str, catalog: dict, known: dict) -> str:
    """Before anything can be downloaded: what can happen, to whom, what to do, and who says so."""
    found = [risk for risk in app.get("risks") or [] if risk["kind"] in quality.RISKS]
    if not found and not app.get("unlocks") and not app.get("warns"):
        return ""
    lines, end = [], stop(language)
    for risk in found:
        tell = lambda field: said(risk, known, language, field)   # noqa: B023, E731
        whom = limits({"firmware": risk.get("system")}, catalog) or catalog["risk_all"]
        quote = f'<blockquote lang="en">{text(risk["quote"])}</blockquote>' if risk.get("quote") else ""
        lines.append(f'''<li class="{risk["kind"]}">{art.WARNING}<div><h2>{catalog[f"risk_{risk['kind']}"]}</h2>
      <p class="risk-what">{tell("what")}{end} <span>{catalog["risk_versions"].replace("{versions}", whom)}</span></p>
      <p><strong>{catalog["risk_protect"]}</strong> {tell("protect")}{end}</p>
      <details><summary>{catalog["risk_source"]}</summary>{quote}<p><a href="{link(risk["source"])}">{catalog["qual_proof"]}</a>, {when(risk["date"], language)}</p></details></div></li>''')
    if app.get("unlocks"):         # What it is, not what its author says of it: no proof to show.
        lines.append(f'''<li class="unlocks">{art.WARNING}<div><h2>{catalog["unlocks_title"]}</h2>
      <p class="risk-what">{catalog["unlocks_text"]}</p>
      <p><strong>{catalog["risk_protect"]}</strong> {catalog["unlocks_protect"]}</p></div></li>''')
    lines += warnings(app.get("warns") or [], catalog)
    return f'<ul class="risks" aria-label="{attribute(catalog["qual_risks_title"])}">{"".join(lines)}</ul>'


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
    """Its level, and one line for each area, which opens on its rules."""
    at = rank(app)
    if at is None:
        return ""
    name, areas = quality.LEVELS[at], []
    rules = [one for one in app["quality"]["rules"] if one["id"] in quality.RULES and one["status"] in SIGNS]
    for area, inside in groupby(rules, key=lambda one: one["area"]):
        inside = list(inside)
        dots = "".join(f'<i class="{one["status"]}">{sign(one["status"])}</i>' for one in inside)
        counts = ", ".join(f'{catalog[f"qual_{status}"]}: {many}' for status in SIGNS if (many := sum(one["status"] == status for one in inside)))
        areas.append(f'<details><summary><span>{catalog[f"area_{area}"]}</span><span class="dots" role="img" aria-label="{attribute(counts)}">{dots}</span></summary>'
                     f'<ul class="rules">{"".join(rule(one, language, catalog) for one in inside)}</ul></details>')
    areas.append(f'<div class="area-none"><span>{catalog["area_performance"]}</span><p>{catalog["qual_performance"]}</p></div>')
    return (f'<section class="section split" id="quality">\n    <div class="section-head"><h2>{catalog["qual_on"]}</h2>'
            f'<div class="level-large">{art.peak(at)}<p><strong>{catalog[f"qual_{name}"]}</strong>{catalog[f"qual_{name}_text"]}</p></div>'
            f'<p><a href="{home}quality/">{catalog["qual_link"]}</a></p></div>\n    <div class="areas">{"".join(areas)}</div>\n  </section>')


def changes(app: dict, language: str, catalog: dict) -> str:
    """What it changes on the console, each with the line of its code; a backup first, where it goes that deep."""
    if rank(app) is None:
        return ""
    touches = app.get("touches") or {}
    head = f'<div class="section-head"><h2>{catalog["chg_title"]}</h2>'
    if "changes" not in touches:
        return f'<section class="section split" id="changes">\n    {head}</div>\n    <p class="section-text">{catalog["chg_unread"]}</p>\n  </section>'
    found = [one for one in touches["changes"] if one["what"] in quality.CHANGES]
    lines = "".join(f'<li>{catalog[f"chg_{one["what"]}"]} <a href="{link(one["source"])}">{catalog["qual_proof"]}<span class="sr">: {catalog[f"chg_{one["what"]}"]}</span></a></li>' for one in found)
    deep, first = {one["what"] for one in found}, ""
    if deep & {"system", "titles"} and any(file["console"] in quality.MARKED for file in app["files"]):
        first = f'<p class="backup">{catalog["chg_backup_switch"]}</p>'
    elif deep & {"system", "titles", "saves", "accounts"}:
        first = f'<p class="backup">{catalog["chg_backup"]}</p>'
    if not lines:           # Good news is short: the answer, then how it was looked for.
        said_on = catalog["chg_text"].replace("{date}", day(app["reviewed"], language))
        return f'<section class="section split" id="changes">\n    {head}</div>\n    <div><p class="section-text">{catalog["chg_none"]}</p><p class="reach-note">{said_on}</p></div>\n  </section>'
    body = f'{first}<ul class="changes">{lines}</ul>'
    said_on = catalog["chg_text"].replace("{date}", day(app["reviewed"], language))
    return f'<section class="section split" id="changes">\n    {head}<p>{said_on}</p></div>\n    <div>{body}</div>\n  </section>'


# ---- In a list: the filters.

def choice(name: str, label: str, options: list) -> str:
    inside = "".join(f'<option value="{value}">{said_}</option>' for value, said_ in options)
    return f'<label class="sort"><span>{label}</span><select name="{name}">{inside}</select></label>'


def filters(apps: list, catalog: dict) -> str:
    if not any(rank(app) is not None for app in apps):
        return ""
    names = [(at, catalog[f"qual_{name}"]) for at, name in enumerate(quality.LEVELS) if at]
    return (choice("level", catalog["qual_word"], [("", catalog["flt_all"]), *((at, catalog["flt_from"].replace("{level}", name) if at < 3 else name) for at, name in names)])
            + choice("risk", catalog["flt_risk"], [("", catalog["flt_all"]), ("none", catalog["flt_none"]), ("files", catalog["flt_files"]), ("known", catalog["flt_known"])]))


def sorts(apps: list, catalog: dict) -> str:
    if not any(rank(app) is not None for app in apps):
        return ""
    return f'<option value="level">{catalog["sort_level"]}</option><option value="risk">{catalog["sort_risk"]}</option>'


# ---- The page that explains it.

def page(index: dict, catalog: dict, home: str) -> dict:
    apps = index["apps"]
    counted = [sum(rank(app) == at for app in apps) for at in range(len(quality.LEVELS))]
    rows = []
    for at in reversed(range(len(quality.LEVELS))):
        name = quality.LEVELS[at]
        rules = "".join(f'<li>{catalog[f"rule_q_{one}"]}</li>' for one, (asked, _) in quality.RULES.items() if asked == name)
        many = f'<small>{catalog["found"].replace("{n}", str(counted[at]))}</small>' if any(counted) else ""
        rows.append((f'<span class="level">{art.peak(at)}{catalog[f"qual_{name}"]}</span>{many}',
                     f'<p>{catalog[f"qual_{name}_text"]}</p>' + (f'<ul class="asks">{rules}</ul>' if rules else "")))
    return {
        "hero": f'<section class="hero hero-inner">\n    <h1>{catalog["qual_title"]}</h1>\n    <p class="lede">{catalog["qual_lede"]}</p>\n  </section>',
        "levels": landscape.rows(rows),
        "risks": landscape.rows((f'<span class="danger {kind}">{art.WARNING}{catalog[f"risk_{kind}"]}</span>', catalog[f"risk_{kind}_text"]) for kind in quality.RISKS),
        "signs": landscape.rows((f'<span class="answer-sign {status}">{sign(status)}{catalog[f"qual_{status}"]}</span>', catalog[f"qual_{status}_text"]) for status in SIGNS),
        "rules_page": f"{GITHUB}/blob/main/docs/quality.md",
    }
