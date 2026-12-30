"""A sheet's comments, as the visitor reads them (tools/comments.py reads them). Their text is shown as
the release notes are (notes.py): no link, picture nor HTML, and nothing that speaks of what the rules refuse."""
import zlib
from urllib.parse import quote

import comments
import notes
from site_parts import GITHUB, fold, link, number, text, when

SHOWN = 6           # the latest threads shown; those before are one line that opens
# One person on a flat hill, the same drawing for every empty sheet.
EMPTY = ('<svg class="talk-art" viewBox="0 0 160 72" aria-hidden="true" focusable="false">'
         '<path class="ta-far" d="M0 72V52l34-24 26 18 30-30 34 28 14-9 22 16v21z"/><path class="ta-near" d="M0 72V62l40-14 38 13 42-17 40 15v13z"/>'
         '<path class="ta-bubble" d="M92 6h38a7 7 0 0 1 7 7v14a7 7 0 0 1-7 7h-22l-10 9v-9h-6a7 7 0 0 1-7-7V13a7 7 0 0 1 7-7z"/>'
         '<path class="ta-dot" d="M101 20h4v4h-4zM111 20h4v4h-4zM121 20h4v4h-4z"/></svg>')


def owner(app: dict) -> str:
    return app["repository"]["name"].split("/")[0].lower()


def is_author(one: dict, app: dict) -> bool:
    """Written by who owns the repository the sheet is read from. An organisation writes nothing: its
    members are not told apart from anyone else."""
    return (one.get("author") or "").lower() == owner(app)


def new_thread(app: dict) -> str:
    return f'{GITHUB}/discussions/new?category={comments.CATEGORY}&title={quote("app/" + app["id"], safe="")}'


def readable(found: list) -> list:
    """Those with something to show, with their blocks; a comment left out keeps its answers."""
    shown = []
    for one in found:
        replies = readable(one.get("replies") or [])
        if blocks := notes.blocks(one["body"]):
            shown.append({**one, "blocks": blocks, "replies": replies})
        else:
            shown += replies
    return shown


def message(one: dict, app: dict, language: str, catalog: dict, written, replies: str = "") -> str:
    name, author = one.get("author"), is_author(one, app)
    face = f'<span class="talk-face h-{zlib.crc32((name or "").encode()) % 36 * 10}" aria-hidden="true">{text((name or "?")[0].upper())}</span>'
    who = f'<a class="talk-name" href="{link(f"https://github.com/{quote(name)}")}">{text(name)}</a>' if name else f'<span class="talk-name">{catalog["com_gone"]}</span>'
    badge = f'<span class="talk-badge">{catalog["com_author"]}</span>' if author else ""
    return (f'<li class="talk-one{" talk-own" if author else ""}">{face}<div class="talk-said"><p class="talk-head">{who}{badge}'
            f'<a class="talk-when" href="{link(one["url"])}">{when(one["at"][:10], language)}</a></p>'
            f'<div class="notes" lang="und" translate="yes">{written(one["blocks"])}</div></div>{replies}</li>')


def tree(one: dict, app: dict, language: str, catalog: dict, written) -> str:
    """A thread: its message, then what answers it."""
    replies = "".join(message(reply, app, language, catalog, written) for reply in one["replies"])
    return message(one, app, language, catalog, written, f'<ol class="talk-replies">{replies}</ol>' if replies else "")


def part(app: dict, sheets: dict | None, language: str, catalog: dict, written) -> str:
    """The sheet's part; nothing when the threads were not read."""
    if sheets is None:
        return ""
    thread = sheets.get(app["id"])
    shown = readable(thread["comments"]) if thread else []
    every = [one for top in shown for one in (top, *top["replies"])]
    way = f'<a class="button primary" href="{link(thread["url"]) if thread else link(new_thread(app))}">{catalog["com_write"]}</a>'
    how = f'<p class="talk-how">{catalog["com_how"]}{"" if thread else " " + catalog["com_keep"]}</p>'
    if not every:
        body = f'<div class="talk-none">{EMPTY}<p>{catalog["com_empty"]}</p></div>'
        gist = catalog["com_none"]
    else:
        before, latest = shown[:-SHOWN], shown[-SHOWN:]
        listed = lambda some: f'<ol class="talk">{"".join(tree(one, app, language, catalog, written) for one in some)}</ol>'     # noqa: E731
        earlier = (f'<details class="talk-earlier"><summary>{catalog["com_earlier"].replace("{n}", number(len(before), language))}</summary>{listed(before)}</details>'
                   if before else "")
        more = (f'<p class="talk-more"><a href="{link(thread["url"])}">{catalog["com_more"].replace("{n}", number(thread["more"], language))}</a></p>'
                if thread["more"] > 0 else "")
        body = earlier + listed(latest) + more
        gist = catalog["com_count"].replace("{n}", number(len(every), language))
        if any(is_author(one, app) for one in every):
            gist += f' · {catalog["com_answered"]}'
    return fold("comments", catalog["com_title"], f'{body}<div class="talk-write"><div class="actions">{way}</div>{how}</div>', gist, f'<p>{catalog["com_text"]}</p>')
