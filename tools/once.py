"""What the site writes once for its fifteen languages (site/README.md, "Weight"): the
long part of a sheet and the rows of a list. It is made by the same functions as a page,
with Words for texts and EVERY for language: each text, number, day and size is then a
mark, which assets/once.js replaces in the reader's language with words.json.

A mark is OPEN what (OLD x NEW y)* CLOSE. `what` is a text's key, or a sign and a value:
#1234 a number, %1234 a file's size, @2026-12-25 a day, ~id a homebrew's summary, / the
way to the language's pages, . the way to the site's root, & the space before a percent
sign. Each OLD/NEW is a replacement made in the text, in order, as Python would have;
OLD & with nothing NEW escapes it for HTML. A mark can hold others.

No text of the index can hold a mark: clean() takes these characters out of it.
"""
import json
import re

import boreale_site as boreale

SCHEMA = 1
EVERY = "*"                 # the language of what is written once
OPEN, OLD, NEW, CLOSE = "\x91\x92\x93\x94"
INNER = re.compile(f"{OPEN}([^{OPEN}{CLOSE}]*){CLOSE}")
ESCAPES = (("&", "&amp;"), ("<", "&lt;"), (">", "&gt;"))


class Mark(str):
    """A text to come. It behaves as the text would: what is replaced in it is kept, to be done there."""

    def __new__(cls, what: str, swaps: tuple = ()):
        written, at = [], 0
        while at < len(swaps):
            if swaps[at:at + 3] == ESCAPES:
                written.append(f"{OLD}&{NEW}")
                at += 3
            else:
                written.append(f"{OLD}{swaps[at][0]}{NEW}{swaps[at][1]}")
                at += 1
        made = super().__new__(cls, f"{OPEN}{what}{''.join(written)}{CLOSE}")
        made.what, made.swaps = what, swaps
        return made

    def __str__(self):
        return self

    def replace(self, old, new, count=-1):
        # An escape of what cannot be there: the numbers and the days have none of these.
        return self if self.what[0] in "#%@&/." else Mark(self.what, (*self.swaps, (str(old), str(new))))


class Words(dict):
    """A catalog whose texts are marks; `used` says which ones, so that words.json holds no other."""

    def __init__(self, catalog: dict):
        super().__init__(catalog)
        self.used = set()

    def __getitem__(self, key):
        super().__getitem__(key)
        self.used.add(key)
        return Mark(key)

    def get(self, key, default=None):
        return self[key] if key in self else default


HOME, ROOT = Mark("/"), Mark(".")


def clean(value):
    """The index without the characters of a mark."""
    written = json.dumps(value, ensure_ascii=False)
    return json.loads(re.sub(f"[{OPEN}{OLD}{NEW}{CLOSE}]", "", written)) if any(one in written for one in (OPEN, OLD, NEW, CLOSE)) else value


def words(language: str, catalog: dict, used: set, parts) -> dict:
    """words.json: the texts used, and how the language writes a day, a number and a size (`parts` is site_parts)."""
    return {"schema": SCHEMA, "words": {key: catalog[key] for key in sorted(used)}, "thousands": parts.number(1000, language)[1:-3],
            "units": parts.units(language), "decimal": parts.size(1024 * 1024 * 3 // 2, language)[1], "percent": parts.percent(language),
            "months": boreale.MONTHS.get(language, []), "day": boreale.DATES.get(language, "{d} {m} {y}")}


def told(written: str, words: dict, summaries: dict, home: str, root: str, sheets: str = None) -> str:
    """What once.js makes of it, from the same words.json, for the checks and the tests (whole.py). `sheets` is the way
    to the sheets a variant reads, when it has none of its own (site_parts.SHARED)."""
    def size(value: int) -> str:
        large = value >= 1024 * 1024
        amount = value / 1024 / (1024 if large else 1)
        return f"{f'{amount:.1f}'.replace('.', words['decimal']) if large and amount < 100 else round(amount)}\u00a0{words['units'][large]}"

    def day(value: str) -> str:
        year, month, of = map(int, value.split("-"))
        return words["day"].format(y=year, n=month, d=of, m=words["months"][month - 1] if words["months"] else "")

    signs = {"#": lambda value: f"{int(value):,}".replace(",", words["thousands"]), "%": lambda value: size(int(value)), "@": day, "&": lambda _: words["percent"],
             "/": lambda _: home, ".": lambda _: root, "~": lambda value: summaries[value]}

    def one(match):
        what, *swaps = match.group(1).split(OLD)
        said = signs[what[0]](what[1:]) if what[0] in signs else words["words"][what]
        for swap in swaps:
            old, new = swap.split(NEW)
            for before, after in ESCAPES if (old, new) == ("&", "") else ((old, new),):
                said = said.replace(before, after)
        return said
    while OPEN in written:
        written = INNER.sub(one, written)
    return written if sheets in (None, home) else written.replace(f'"{home}app/', f'"{sheets}app/').replace(f'"{home}author/', f'"{sheets}author/')
