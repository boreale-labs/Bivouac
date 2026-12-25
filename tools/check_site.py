#!/usr/bin/env python3
"""Checks the built site: its links, texts and policy (boreale-site's checks), its
languages, that a sheet only sends to GitHub, and the files other programs read
against their JSON Schemas.

    tools/check_site.py <site-dir>

A summary with no translation is a warning, not an error: a sheet can be added in
English, and its page says so to the browser (lang="en").
"""
import json
import sys
from pathlib import Path

import build_site  # noqa: I001  (it finds library/boreale-site)
import boreale_site as boreale
from boreale_site import check
import open_data
import quality
import sheets
import source

BUDGET = 700 * 1024          # what a page may load at once


def untranslated() -> list:
    """[(language, the English texts it has no words for)], and what is left of a sheet that changed or went."""
    wanted = {text for sheet in sheets.load() for text in sheets.told(sheet)} | set(quality.told())
    return [(code, sorted(wanted - set(words))) for code, words in build_site.summaries().items() if code != "en-US" and wanted - set(words)]


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    out = Path(sys.argv[1])
    site = build_site.site_of()
    errors = boreale.check_catalogs(build_site.SITE / "i18n")
    found, pages = check.pages(out, site, chrome=True, budget=BUDGET)
    errors += found + check.llms(out, site) + open_data.check(out) + source.Check(str(out / "api" / "1")).run().wrong
    for path in sorted((build_site.SITE / "summaries").glob("*.json")):
        words = json.loads(path.read_text(encoding="utf-8"))
        errors += [f"summaries/{path.name}: “{english}” is empty" for english, own in words.items() if not str(own).strip()]
    for code, missing in untranslated():
        print(f"::warning::site/summaries: {code} misses {len(missing)}: {'; '.join(missing[:3])}")
    for error in errors[:60]:
        print(f"check_site: {error}")
    if errors:
        sys.exit(f"check_site: {len(errors)} problems")
    print(f"check_site: {pages} pages, nothing wrong")


if __name__ == "__main__":
    main()
