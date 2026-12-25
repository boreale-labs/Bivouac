"""What an author wrote of a release, as a short plain text (docs/format.md).

No link is kept, nor a picture, code or HTML: whoever wants them reads the
release at its author's. Notes that speak of what the rules refuse (docs/rules.md)
are left there whole.
"""
import html
import re

LONGEST = 900
BULLET = "\u2022"
REFUSED = re.compile(r"sig(?:nature)?[ -]?patch|\b(?:prod|title|dev)\.keys|\btinfoil shop|\bnsp (?:shop|download)|\btorrent"
                     r"|\b(?:xci|xcz|nsz)s?\b|\btickets?\b", re.IGNORECASE)
# In this order: a fence may hold anything, a picture may be a link's text.
REMOVED = [(re.compile(pattern, flags), by) for pattern, flags, by in (
    (r"<!--.*?-->", re.S, ""), (r"^ *(```|~~~).*?^ *\1[^\n]*$", re.S | re.M, ""), (r"^ *(```|~~~).*", re.S | re.M, ""),
    (r"!\[[^\]]*\](?:\([^)]*\)|\[[^\]]*\])", 0, ""), (r"\[([^\]]*)\](?:\([^)]*\)|\[[^\]]*\])", 0, r"\1"),
    (r"<br ?/?>", re.I, "\n"), (r"</?[a-z][^<>]*>", re.I, ""),
    (r"<?https?://[^\s<>)]+>?", re.I, ""), (r"[\w.+-]+@[\w-]+\.[\w.-]+", 0, ""),
    (r"^\s*[-*_=]{3,}\s*$", re.M, ""), (r"^\s*\|?[\s|:-]+\|[\s|:-]*$", re.M, ""))]
# Who did it and where, in brackets at the end of a line.
CREDIT = re.compile(r"\s*\((?:thanks\s+(?:to\s+)?)?(?:[#@][\w-]+(?:,\s*|\s+(?:and|&)\s+)?)+\)", re.IGNORECASE)
# What a link leaves behind once its address is gone.
LEFT = re.compile(r"\(\s*\)|\[\s*\]|(?:full changelog|changelog)\W*$|\bby @\S+ in\s*$|\s+in\s*$", re.IGNORECASE)


def line(text: str) -> str:
    """One line, its Markdown removed."""
    text = re.sub(r"^\s*(?:>\s*)*(?:#{1,6}\s+)?", "", text)
    text = re.sub(r"^[-*+]\s+(?:\[[ xX]\]\s*)?", BULLET + " ", text)
    text = re.sub(r"(\*\*|__|~~|`+)(?=\S)(.+?)(?<=\S)\1", r"\2", text)
    text = re.sub(r"(?<![\w*])\*(?=\S)([^*]+?)(?<=\S)\*(?![\w*])", r"\1", text)
    text = re.sub(r"\\([\\`*_{}\[\]()#+.!|<>~-])", r"\1", text)
    text = CREDIT.sub("", text)
    text = LEFT.sub("", " ".join(html.unescape(text).split())).strip()
    return "" if not re.search(r"\w", text) else text


def plain(markdown: str | None) -> str | None:
    """The notes, `LONGEST` characters at most, cut at a line's end where one is near; None when nothing is left."""
    if not markdown or REFUSED.search(markdown):
        return None
    text = markdown.replace("\r\n", "\n")
    for pattern, by in REMOVED:
        text = pattern.sub(by, text)
    text = "\n".join(kept for kept in map(line, text.split("\n")) if kept)
    if len(text) > LONGEST:
        cut = text[:LONGEST - 1]
        end = cut.rfind("\n")
        text = cut[:end] if end > LONGEST // 2 else cut[:cut.rfind(" ")] if " " in cut else cut
        text += "\u2026" if end <= LONGEST // 2 else "\n\u2026"
    return text or None
