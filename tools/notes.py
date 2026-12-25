"""What an author wrote of a release, as short blocks of text (docs/format.md).

Bold and code are kept as such, so that whoever shows the notes writes the marks
in its own way. No link is kept, nor a picture, a block of code or HTML: whoever
wants them reads the release at its author's. Notes that speak of what the rules
refuse (docs/rules.md) are left there whole.
"""
import html
import re

LONGEST = 900
WRAPPED = 60                        # a line this long, followed by another, was cut by its author's editor
REFUSED = re.compile(r"sig(?:nature)?[ -]?patch|\b(?:prod|title|dev)\.keys|\btinfoil shop|\bnsp (?:shop|download)|\btorrent"
                     r"|\b(?:xci|xcz|nsz)s?\b|\btickets?\b", re.IGNORECASE)
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")
CODE = re.compile(r"(?<!`)(`+)(?!`)((?:(?!\n\s*\n).)+?)(?<!`)\1(?!`)", re.S)
ADDRESSES = re.compile(r"<?https?://[^\s<>)]+>?|[\w.+-]+@[\w-]+\.[\w.-]+", re.IGNORECASE)
# In this order: a fence may hold anything, and code may hold what looks like a tag.
# A table: its heads and the line under them go, each row is a point.
TABLE = re.compile(r"^[ \t]*\|.*\|[ \t]*\n[ \t]*\|(?:[ \t]*:?-+:?[ \t]*\|)+[ \t]*$", re.M)
ROW = re.compile(r"^[ \t]*\|(.+)\|[ \t]*$", re.M)
BLOCKS = [re.compile(pattern, flags) for pattern, flags in (
    (r"<!--.*?-->", re.S), (r"^ *(```|~~~).*?^ *\1[^\n]*$", re.S | re.M), (r"^ *(```|~~~).*", re.S | re.M))]
REMOVED = [(re.compile(pattern, flags), by) for pattern, flags, by in (
    # A picture may be a link's text.
    (r"!\[[^\]]*\](?:\([^)]*\)|\[[^\]]*\])", 0, ""), (r"\[([^\]]*)\](?:\([^)]*\)|\[[^\]]*\])", 0, r"\1"),
    (r"<br ?/?>", re.I, "\n"), (r"</?[a-z][^<>]*>", re.I, ""), (ADDRESSES.pattern, re.I, ""),
    (r"^\s*[-*_=]{3,}\s*$", re.M, ""), (r"^\s*\|?[\s|:-]+\|[\s|:-]*$", re.M, ""))]
# While a text is read: where bold starts and ends, and \0<number>\0 for a piece of code.
START, END = "\x01", "\x02"
STRONG = re.compile(r"\*\*(?=\S)(.+?)(?<=\S)\*\*|(?<!\w)__(?=\S)(.+?)(?<=\S)__(?!\w)")
# Struck and slanted words stay, as plain ones; so does what is left of a pair with no end.
PLAIN = [(re.compile(pattern), by) for pattern, by in (
    (r"~~(?=\S)(.+?)(?<=\S)~~", r"\1"), (r"(?<![\w*])\*(?=[^\s*])([^*]+?)(?<=\S)\*(?![\w*])", r"\1"),
    (r"(?<!\w)_(?=[^\s_])([^_]+?)(?<=\S)_(?!\w)", r"\1"), (r"(?<!\S)\*\*|\*\*(?!\S)", ""),
    (r"\\([\\`*_{}\[\]()#+.!|<>~-])", r"\1"))]
# Who did it and where, in brackets at the end of a line.
CREDIT = re.compile(r"\s*\((?:thanks\s+(?:to\s+)?)?(?:[#@][\w-]+(?:,\s*|\s+(?:and|&)\s+)?)+\)", re.IGNORECASE)
# What a link leaves behind once its address is gone.
LEFT = re.compile(r"\(\s*\)|\[\s*\]|(?:full changelog|changelog)\W*$|\bby @\S+ in\s*$|\s+in\s*$", re.IGNORECASE)


def spans(text: str, codes: list[str]) -> list[dict]:
    """One block's text, in pieces: {text}, and `style` for those in bold or code."""
    while (marked := STRONG.sub(lambda found: START + (found[1] or found[2]) + END, text)) != text:
        text = marked
    for pattern, by in PLAIN:
        text = pattern.sub(by, text)
    text = LEFT.sub("", " ".join(CREDIT.sub("", text).split()))
    found, strong = [], 0
    for piece in re.split(r"(\x01|\x02|\x00\d+\x00)", text):
        if piece in (START, END):
            strong = max(0, strong + (1 if piece == START else -1))
            continue
        style = "code" if piece.startswith("\0") else "strong" if strong else None
        words = codes[int(piece.strip("\0"))] if style == "code" else CONTROL.sub("", html.unescape(piece))
        if words and found and found[-1].get("style") == style:
            found[-1]["text"] += words
        elif words:
            found.append({"text": words, **({"style": style} if style else {})})
    if found:
        found[0]["text"], found[-1]["text"] = found[0]["text"].lstrip(), found[-1]["text"].rstrip()
    return [span for span in found if span["text"]] if re.search(r"\w", "".join(span["text"] for span in found)) else []


def split(text: str) -> list[dict]:
    """The text's blocks, each with its lines put together: {kind, text}, and the `number` of a step."""
    found, before = [], ""              # `before`: the last line, when the next one may go on with it
    for line in text.split("\n"):
        line = re.sub(r"^\s*(?:>\s*)+", "", line).rstrip()
        if not line.strip():
            before = ""
        elif title := re.match(r"\s*#{1,6}\s+(.*?)(?:\s#+)?$", line):
            found.append({"kind": "title", "text": title[1]})
            before = ""
        elif point := re.match(r"\s*[-*+\u2022]\s+(?:\[[ xX]\]\s*)?(.*)", line):
            found.append({"kind": "point", "text": point[1]})
            before = line
        elif step := re.match(r"\s*(\d{1,3})[.)]\s+(.*)", line):
            found.append({"kind": "step", "number": int(step[1]), "text": step[2]})
            before = line
        elif before and (found[-1]["kind"] != "text" or len(before) >= WRAPPED):
            found[-1]["text"] += " " + line.strip()
            before = line
        else:
            found.append({"kind": "text", "text": line})
            before = line
    return found


def line(block: dict) -> str:
    """A block as one plain line."""
    start = {"point": "\u2022 ", "step": f"{block.get('number')}. "}.get(block["kind"], "")
    return start + "".join(span["text"] for span in block["spans"])


def cut(found: list[dict]) -> list[dict]:
    """The first blocks, `LONGEST` characters at most, the last one cut only when it is most of the text."""
    kept, length = [], 0
    more = {"kind": "text", "spans": [{"text": "\u2026"}]}
    for block in found:
        size = len(line(block)) + 1
        if length + size <= LONGEST:
            kept.append(block)
            length += size
            continue
        if length > LONGEST // 2:
            return [*kept, more]
        left, short = LONGEST - length - (size - 1 - sum(len(span["text"]) for span in block["spans"])) - 2, []
        for span in block["spans"]:
            if len(span["text"]) > left:
                part = span["text"][:left]
                short.append({**span, "text": (part.rsplit(" ", 1)[0] if " " in part else part) + "\u2026"})
                break
            short.append(span)
            left -= len(span["text"])
        return [*kept, {**block, "spans": short}]
    return kept


def blocks(markdown: str | None) -> list[dict]:
    """The notes: [{kind: text, title, point or step, spans}], none when there is nothing to show."""
    if not markdown or REFUSED.search(markdown):
        return []
    text = CONTROL.sub("", markdown.replace("\r\n", "\n"))
    for pattern in BLOCKS:
        text = pattern.sub("", text)
    codes = []

    def keep(found: re.Match) -> str:
        codes.append(" ".join(ADDRESSES.sub("", found[2]).split()))
        return f"\0{len(codes) - 1}\0"

    text = CODE.sub(keep, text)
    text = ROW.sub(lambda row: "- " + " \u00b7 ".join(cell.strip() for cell in re.split(r"(?<!\\)\|", row[1]) if cell.strip()), TABLE.sub("", text))
    for pattern, by in REMOVED:
        text = pattern.sub(by, text)
    found = [{**{key: value for key, value in block.items() if key != "text"}, "spans": spans(block["text"], codes)} for block in split(text)]
    return cut([block for block in found if block["spans"]])


def plain(found: list[dict]) -> str | None:
    """The same notes without any mark, a line for each block."""
    return "\n".join(map(line, found)) or None
