"""The comments of the sheets, and their "Works for me" reports (works.py): the Discussions of Bivouac's repository (site/README.md, "Comments").

A sheet's thread is a discussion of the category CATEGORY titled app/<id>; its first message and
what answers it are the sheet's comments. Several threads of one title are read as one. What a
moderator hid or deleted is left out. The publication reads them and writes them beside the data:
a visitor's browser asks GitHub for nothing.

Usage: tools/comments.py <out.json>     (GITHUB_TOKEN must read this repository's discussions)
"""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import github
import works

SCHEMA = 1
CATEGORY = "general"            # the category's address on GitHub; other categories are for something else
TITLE = re.compile(r"app/([a-z0-9-]+)")
SAID = "author{login} body createdAt url"
# A page of 25 threads, each with its latest 50 comments and their first 20 answers: what is older or further is
# counted, and read on GitHub.
QUERY = """query($owner:String!,$name:String!,$after:String){repository(owner:$owner,name:$name){hasDiscussionsEnabled
  discussions(first:25,after:$after,orderBy:{field:CREATED_AT,direction:ASC}){pageInfo{hasNextPage endCursor}
    nodes{title closed category{slug} %s comments(last:50){totalCount nodes{%s isMinimized deletedAt
      replies(first:20){totalCount nodes{%s isMinimized deletedAt}}}}}}}}""" % (SAID, SAID, SAID)


def said(node: dict) -> dict | None:
    """One message, as kept; None when it was hidden or deleted."""
    if node.get("isMinimized") or node.get("deletedAt") or not (node.get("body") or "").strip():
        return None
    return {"author": (node.get("author") or {}).get("login"), "at": node["createdAt"], "url": node["url"], "body": node["body"]}


def gather(discussions: list) -> dict:
    """{a homebrew's id: {url: its first thread, comments: oldest first, more: how many are only on GitHub}}."""
    found = {}
    for thread in discussions:
        named = TITLE.fullmatch((thread.get("title") or "").strip())
        if not named or (thread.get("category") or {}).get("slug") != CATEGORY:
            continue
        sheet = found.setdefault(named[1], {"url": thread["url"], "comments": [], "more": 0})
        first = said(thread)
        if first:
            sheet["comments"].append({**first, "replies": []})
        comments = thread["comments"]
        sheet["more"] += comments["totalCount"] - len(comments["nodes"])
        for node in comments["nodes"]:
            # Hidden with what answers it; deleted, what answers it stays.
            if node.get("isMinimized"):
                continue
            replies = node["replies"]
            answers = [one for reply in replies["nodes"] if (one := said(reply))]
            sheet["more"] += replies["totalCount"] - len(replies["nodes"])
            if one := said(node):
                sheet["comments"].append({**one, "replies": answers})
            else:
                sheet["comments"] += [{**answer, "replies": []} for answer in answers]
    for sheet in found.values():
        sheet["comments"].sort(key=lambda one: one["at"])
    return found


def fetch(ask=github.ask) -> list | None:
    """Every thread; None while the repository has no Discussions: a sheet then has no button that leads nowhere."""
    owner, name = github.PROJECT.split("/")
    found, after = [], None
    while True:
        answer = ask(f"{github.API}/graphql", {"query": QUERY, "variables": {"owner": owner, "name": name, "after": after}})
        if answer.get("errors"):
            raise ValueError(answer["errors"][0].get("message"))
        if not answer["data"]["repository"]["hasDiscussionsEnabled"]:
            return None
        page = answer["data"]["repository"]["discussions"]
        found += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            return found
        after = page["pageInfo"]["endCursor"]


def read(data: Path, kind: str = "sheets") -> dict | None:
    """The sheets' threads kept in `data`, or their "works" reports (works.py); None when they were not read, which is not
    the same as there being none."""
    try:
        kept = json.loads((data / "comments.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return kept.get(kind) if kept.get("schema") == SCHEMA else None


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if (threads := fetch()) is None:
        Path(sys.argv[1]).write_text("{}\n", encoding="utf-8")
        print("::notice::the repository has no Discussions: no comment part on the sheets")
        return
    sheets = gather(threads)
    kept = {"schema": SCHEMA, "read": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "sheets": sheets, "works": works.gather(threads)}
    Path(sys.argv[1]).write_text(json.dumps(kept, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"comments: {sum(len(one['comments']) for one in sheets.values())} on {len(sheets)} sheets")


if __name__ == "__main__":
    main()
