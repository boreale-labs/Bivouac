"""Recommendations: the 👍 given to a sheet's discussion (site/README.md, "Recommendations").

A visitor recommends a homebrew with the 👍 above its sheet's comments (giscus), which GitHub keeps on the
discussion app/<id> of the category Sheets. GitHub sends no event for a reaction, so .github/workflows/likes.yml
counts them every hour and writes them in one file on the branch `likes`, which a visitor's browser reads
(site/assets/likes.js): the site is not published again for one. They count in no grade.

Usage: tools/likes.py <out.json>     (GITHUB_TOKEN must read this repository's discussions)
"""
import json
import re
import sys
from pathlib import Path

import comments
import github

SCHEMA = 1
LIST = """query($owner:String!,$name:String!,$category:ID!,$after:String){repository(owner:$owner,name:$name){
  discussions(first:100,after:$after,categoryId:$category){pageInfo{hasNextPage endCursor}
    nodes{title reactions(content:THUMBS_UP){totalCount}}}}}"""
TITLE = re.compile(r"app/([a-z0-9-]+)")


def gather(discussions: list) -> dict:
    """{a homebrew's id: its 👍}, without those that have none. Of two discussions of one title, the one with the most."""
    found = {}
    for one in discussions:
        named = TITLE.fullmatch((one.get("title") or "").strip())
        many = (one.get("reactions") or {}).get("totalCount") or 0
        if named and many:
            found[named[1]] = max(many, found.get(named[1], 0))
    return found


def fetch(ask=github.ask) -> list:
    """Every sheet's discussion; none while the Discussions are off or lack the category."""
    place = comments.fetch(ask)
    if not place:
        return []
    owner, name = github.PROJECT.split("/")
    found, after = [], None
    while True:
        answer = ask(f"{github.API}/graphql", {"query": LIST, "variables": {"owner": owner, "name": name, "category": place["category"], "after": after}})
        if answer.get("errors"):
            raise ValueError(answer["errors"][0].get("message"))
        page = answer["data"]["repository"]["discussions"]
        found += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            return found
        after = page["pageInfo"]["endCursor"]


def kept(discussions: list) -> dict:
    """The file the browser reads."""
    return {"schema": SCHEMA, "sheets": gather(discussions)}


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    found = kept(fetch())
    Path(sys.argv[1]).write_text(json.dumps(found, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
    print(f"likes: {sum(found['sheets'].values())} on {len(found['sheets'])} sheets")


if __name__ == "__main__":
    main()
