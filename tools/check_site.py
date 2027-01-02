#!/usr/bin/env python3
"""Checks the built site: its links, texts and policy (boreale-site's checks), its
languages, that a sheet only sends to GitHub, and the files other programs read
against their JSON Schemas; then its weight, against what GitHub Pages takes.

    tools/check_site.py <site-dir> [--strict]

`--strict` is for a pull request: a companions' page past the budget is an error there, and a warning when publishing.
A summary with no translation is a warning, not an error: a sheet can be added in
English, and its page says so to the browser (lang="en").
"""
import functools
import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from urllib.parse import unquote, urlparse

import aside  # noqa: I001
import assets
import build_site  # noqa: I001  (it finds library/boreale-site)
import ci_summary
import announcements_page
import camp_page
import camps_page
import boreale_site as boreale
from boreale_site import check
import open_data
import picks
import quality
import sheets
import site_parts
import source
import whole
import works_page

BUDGET = 700 * 1024          # what a page may load at once
SLIM = ("app/*", "*/app/*", "author/*", "*/author/*")   # pages frame.js completes: whole.py puts them together
LIMIT = 1_000_000_000        # bytes: GitHub Pages takes no larger site
WARNED, STOPPED = .6, .95    # parts of it: from there a warning; then an error, as Pages would soon refuse it
AIM = 10000                  # the homebrews the site must have room for
EACH = 110 * 1024            # what one homebrew may weigh, its pictures apart, in every language, before a warning
# What grows with their number: not a list's first page nor its feed, which stop at so many.
GROWS = ("app", "apps", "author", "authors", "badge", "api", "search")


def untranslated() -> list:
    """[(language, the English texts it has no words for)], and what is left of a sheet that changed or went."""
    wanted = {text for sheet in sheets.load() for text in sheets.told(sheet)} | {text for part in aside.PARTS for sheet in aside.load(part) for text in aside.told(sheet)} | set(quality.told()) | {text for one in picks.load() for text in picks.told(one)}
    return [(code, sorted(wanted - set(words))) for code, words in build_site.summaries().items() if code != "en-US" and wanted - set(words)]


def together(out: Path, site, jobs: int = 1) -> list:
    """The slim pages as a browser completes them: every sheet in English; in each other language, one."""
    # An archived homebrew's page is a whole one: nothing completes it (tools/archive_page.py).
    sheets_ = sorted(path.name for path in (out / "app").iterdir() if (path / "sheet.json.gz").exists())
    authors = sorted(path.name for path in (out / "author").iterdir()) if (out / "author").is_dir() else []
    wanted = [("en-US", f"app/{name}/") for name in sheets_] + [(code, f"app/{sheets_[at % len(sheets_)]}/") for at, code in enumerate(build_site.CODES)]
    wanted += [("en-US", f"author/{name}/") for name in authors if "http-equiv=\"refresh\"" not in (out / "author" / name / "index.html").read_text(encoding="utf-8")]
    one = functools.partial(completed, out, site)
    if jobs <= 1:
        return [error for page in wanted for error in one(page)]
    with ProcessPoolExecutor(jobs) as processes:
        return [error for errors in processes.map(one, wanted, chunksize=max(1, len(wanted) // (jobs * 8))) for error in errors]


def completed(out: Path, site, wanted: tuple) -> list:
    """What is wrong with one slim page once completed (together()): `wanted` is its language and its path."""
    errors = []
    language, path = wanted
    # A variant with no sheets of its own is read at its closest language's address.
    name, page = f"{boreale.folder(site_parts.SHARED.get(language, language))}{path}", check.Page(site)
    page.feed(whole.page(out, path, language))
    errors += [f"{name} (whole): {problem}" for problem in (*page.problems, *check.chrome_problems(page, site, True), *([] if page.tracker else ["no Umami tracker"]))]
    for _, address in page.links:
        url = urlparse(address)
        if not url.scheme and url.path:
            target = Path(os.path.normpath(out / name / unquote(url.path)))
            if not target.exists() or target.is_dir() and not (target / "index.html").exists():
                errors.append(f"{name} (whole): {address} leads nowhere")
        elif not url.scheme and url.fragment and unquote(url.fragment) not in page.ids:
            errors.append(f"{name} (whole): #{url.fragment} is not on the page")
    return errors


# What follows the # of the page that compares is what it compares, not a part of the page (docs/interoperability.md).
COMPARES = re.compile(r"compare/#(?P<console>[a-z0-9]+)=(?P<ids>[a-z0-9,-]+): #\S+ is not on \S*compare/index\.html$")


def misled(out: Path, errors: list) -> list:
    """The errors, without those of a link to a comparison whose homebrews are all there, for that console."""
    listed = {}

    def right(found) -> bool:
        console = found["console"]
        if console not in listed:
            rows = out / "apps" / console / "rows.json"
            listed[console] = {app["id"] for app in json.loads(rows.read_text(encoding="utf-8"))["apps"]} if rows.is_file() else set()
        return set(found["ids"].split(",")) <= listed[console]
    return [error for error in errors if not ((found := COMPARES.search(error)) and right(found))]


def counted(errors: list) -> list:
    """The errors, without those of a slim page with no tracker in it: frame.js brings it, and together() looks for it."""
    return [error for error in errors if not (error.endswith("no Umami tracker (assets/umami.js)") and re.match(r"([\w-]+/)?(app|author)/", error))]


# A sheet also reads the answers of "Works for me" (assets/works.js), and a sheet and a list the recommendations
# (assets/likes.js): that host, there, and nothing more.
ANSWERED = re.compile(rf"^([\w-]+/)?(app/\S*( \(whole\))?|apps/[\w-]+/index\.html|campers/index\.html): its policy's connect-src is 'self' https://gateway\.umami\.is {re.escape(camp_page.HOST)} {re.escape(works_page.HOST)}, not ")


def answered(errors: list) -> list:
    """The errors, without those of a sheet for the host its answers come from."""
    return [error for error in errors if not ANSWERED.match(error)]


# The home page and the news also read the announcements (assets/announcements.js): that host, there, and nothing more.
ANNOUNCED = re.compile(rf"^([\w-]+/)?(news/)?index\.html: its policy's connect-src is 'self' https://gateway\.umami\.is {re.escape(camp_page.HOST)} {re.escape(announcements_page.HOST)}, not ")


def announced(errors: list) -> list:
    """The errors, without those of a page that shows the announcements for the host they come from."""
    return [error for error in errors if not ANNOUNCED.match(error)]


# The camps' gallery reads the camps (assets/camps.js): that host, there, and nothing more.
GALLERY = re.compile(rf"^([\w-]+/)?camps/index\.html: its policy's connect-src is 'self' https://gateway\.umami\.is {re.escape(camp_page.HOST)} {re.escape(camps_page.HOST)}, not ")


def galleried(errors: list) -> list:
    """The errors, without those of the gallery for the host its camps come from."""
    return [error for error in errors if not GALLERY.match(error)]


# Every page may back the camp up, for who turned that on (assets/backup.js): that host, and nothing more.
BACKED = re.compile(rf": its policy's connect-src is 'self' https://gateway\.umami\.is {re.escape(camp_page.HOST)}, not ")


def backed(errors: list) -> list:
    """The errors, without those of a page for the host the camp is backed up to."""
    return [error for error in errors if not BACKED.search(error)]


# The pictures are served apart (docs/assets.md). The one other thing a page may show from elsewhere is a game's cover,
# which is not ours to copy: from IGDB or Steam through wsrv.nl, as Atlas draws them.
COVER = re.compile(r": loads https://wsrv\.nl/\?url=https%3A%2F%2F(images\.igdb\.com|shared\.fastly\.steamstatic\.com)%2F[^ &]+&w=144&h=192&fit=cover&output=webp&q=75 from another site$")
APART = re.compile(rf": loads {re.escape(assets.ADDRESS)}pictures/[\w-]+/[\w-]+\.webp from another site$")


def apart(errors: list) -> list:
    """The errors, without those of an icon or a capture shown from where they are served."""
    return [error for error in errors if not (APART.search(error) or COVER.search(error))]


# The pages whose length follows the index, not what somebody wrote.
LONGER = re.compile(r"^([\w-]+/)?(authors|news|companions|apps/[\w-]+/all)/index\.html: \d+ KB loaded at once")


# Those a pull request must keep light all the same: the others are the whole of a list, asked for as such.
LIGHT = re.compile(r"^([\w-]+/)?companions/")


def longer(errors: list, strict: bool = False) -> tuple:
    """(the errors, the warnings): a page too heavy because the index grew must not keep the site from being published.
    `strict`, for a pull request: what makes the companions' pages too heavy is seen before the merge."""
    kept = [error for error in errors if not LONGER.match(error) or strict and LIGHT.match(error)]
    return kept, [error for error in errors if error not in kept]


def weight(out: Path) -> tuple:
    """(errors, warnings, a line that says it): what the site's files weigh and how many they are, what they would be
    with AIM homebrews like these, how many more it has room for, and what a language's own sheets cost.
    The archive sent to Pages adds up to a kilobyte to each file and is compressed: neither is the published site."""
    total, files, grows, growing, pages, paged = 0, 0, 0, 0, 0, 0
    for folder, _, names in os.walk(out):
        parts = Path(folder).relative_to(out).parts
        inside = parts[1:] if parts and any(parts[0] + "/" == boreale.folder(code) for code in build_site.CODES) else parts
        for name in names:
            size = os.path.getsize(os.path.join(folder, name))
            total, files = total + size, files + 1
            if inside and inside[0] in GROWS and not (inside[0] == "apps" and inside[-1] != "all" and name in ("index.html", "feed.xml")) or name in ("texts.json", "found.json", "risks.json") or name.startswith("sitemap"):
                grows, growing = grows + size, growing + 1
                # The pages there are thousands of, written in each language that has its own (site_parts.SHARED).
                if inside[:1] in (("app",), ("author",)) and name == "index.html":
                    pages, paged = pages + size, paged + 1
    count = len(list((out / "app").iterdir()))
    more, own = max(0, AIM - count), len(build_site.CODES) - len(site_parts.SHARED)
    each, then = grows / count, total + grows / count * more
    room = max(0, int((LIMIT * STOPPED - total) / (grows / count)))
    line = (f"{total / 1e6:.0f} MB in {files} files for {count} homebrews, {each / 1024:.0f} KB each, in {growing / count:.0f} files; "
            f"with {AIM}, {then / 1e6:.0f} MB in {files + round(growing / count * more)} files, of the {LIMIT / 1e6:.0f} MB GitHub Pages takes; room for {room} more before {STOPPED:.0%}; "
            f"{own} languages have sheets of their own, {pages / own / count / 1024:.1f} KB and {paged / own / count:.1f} files a homebrew for each")
    errors, warnings = [], []
    if total > LIMIT * STOPPED:
        errors.append(f"weight: {line}: past {STOPPED:.0%} (site/README.md, Weight)")
    elif total > LIMIT * WARNED:
        warnings.append(f"weight: {line}: past {WARNED:.0%} (site/README.md, Weight)")
    if count >= 50 and each > EACH:       # Fewer, and what does not grow counts too much.
        # Not an error: the index grows by itself each day, and that must not keep the site from being published.
        warnings.append(f"weight: {line}: more than {EACH // 1024} KB each (site/README.md, Weight)")
    if count >= 50 and then > LIMIT:
        warnings.append(f"weight: {line}: too much (site/README.md, Weight)")
    return errors, warnings, line


def main() -> None:
    strict, given = "--strict" in sys.argv[1:], [one for one in sys.argv[1:] if one != "--strict"]
    if len(given) != 1:
        sys.exit(__doc__)
    out = Path(given[0])
    site = build_site.site_of()
    errors = boreale.check_catalogs(build_site.SITE / "i18n")
    # The two long ones side by side: together they read every page twice. Each on every processor.
    jobs = os.cpu_count() or 1
    with ThreadPoolExecutor(1) as side:
        whole_ones = side.submit(together, out, site, jobs)
        found, pages = check.pages(out, site, chrome=True, bare=SLIM, budget=BUDGET, jobs=jobs)
        found = backed(galleried(answered(announced(misled(out, apart(counted(found)) + whole_ones.result())))))
    heavy, warnings, line = weight(out)
    found, long = longer(found, strict)
    warnings += long
    errors += found + heavy + check.llms(out, site) + open_data.check(out) + source.Check(str(out / "api" / "1")).run().wrong
    for path in sorted((build_site.SITE / "summaries").glob("*.json")):
        words = json.loads(path.read_text(encoding="utf-8"))
        errors += [f"summaries/{path.name}: “{english}” is empty" for english, own in words.items() if not str(own).strip()]
    warnings = [f"site/summaries: {code} misses {len(missing)}: {'; '.join(missing[:3])}" for code, missing in untranslated()] + warnings
    for warning in warnings:
        print(f"::warning::{warning}")
    for error in errors[:60]:
        print(f"check_site: {error}")
    ci_summary.add(f"The site: {len(errors)} problems" if errors else f"The site: {pages} pages, nothing wrong", errors, warnings, (line,))
    if errors:
        sys.exit(f"check_site: {len(errors)} problems")
    print(f"check_site: {pages} pages, nothing wrong; {line}")


if __name__ == "__main__":
    main()
