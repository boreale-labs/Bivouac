"""The announcements of Bivouac, which the maintainers write in the Discussions (site/README.md, "Announcements").

.github/workflows/announcements.yml writes them in one file on the branch `announcements`, which a visitor's browser
reads (site/assets/announcements.js): the site is not published again for one. Only the category CATEGORY is read,
where GitHub lets the maintainers alone open a discussion; a closed one is left out. A message is kept as a tree of
a few harmless tags, made from GitHub's rendering of it: no picture, no HTML of its own, no address but https.

Usage: tools/announcements.py <out.json>     (GITHUB_TOKEN must read this repository's discussions)
"""
import json
import sys
from html.parser import HTMLParser
from pathlib import Path

import github

CATEGORY = "announcements"      # GitHub's own « Announcements » category
SCHEMA = 1
SHOWN = 10                      # the latest ones; the others stay on GitHub
# The categories as a list, as comments.py asks: the workflow's own token finds no « announcements » by its address alone.
QUERY = """query($owner:String!,$name:String!){repository(owner:$owner,name:$name){
  id hasDiscussionsEnabled discussionCategories(first:25){nodes{id slug name}}}}"""
LIST = """query($owner:String!,$name:String!,$category:ID!){repository(owner:$owner,name:$name){
  discussions(first:30,categoryId:$category,orderBy:{field:CREATED_AT,direction:DESC}){
    nodes{number title closed createdAt url bodyHTML}}}}"""
# A tag of GitHub's rendering, and the one kept for it. Any other keeps only what it holds.
TAGS = {"p": "p", "ul": "ul", "ol": "ol", "li": "li", "strong": "strong", "b": "strong", "em": "em", "i": "em", "del": "del", "code": "code",
        "pre": "pre", "blockquote": "blockquote", "br": "br", "a": "a", "h1": "h3", "h2": "h3", "h3": "h3", "h4": "h4", "h5": "h4", "h6": "h4"}
DROPPED = {"script", "style", "svg", "template"}     # with all they hold
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Tree(HTMLParser):
    """A node is a string or [tag, children], with the address as a third item for a link."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.open = [[None, []]]        # (tag as written, the node's children), the root first
        self.dropped = 0

    def handle_starttag(self, tag, attrs):
        if tag in DROPPED:
            self.dropped += 1
        if self.dropped:
            return
        kept = TAGS.get(tag)
        address = dict(attrs).get("href") or ""
        if kept == "a" and not address.startswith("https://"):
            kept = None
        children = self.open[-1][1]
        if kept:
            node = [kept, [], address] if kept == "a" else [kept, []]
            children.append(node)
            children = node[1]
        if tag not in VOID:
            self.open.append([tag, children])

    def handle_endtag(self, tag):
        if tag in DROPPED:
            self.dropped = max(0, self.dropped - 1)
            return
        for at in range(len(self.open) - 1, 0, -1):
            if self.open[at][0] == tag:
                del self.open[at:]
                return

    def handle_data(self, data):
        if not self.dropped and data:
            self.open[-1][1].append(data)


def pruned(nodes: list, pre: bool = False) -> list:
    """Without what shows nothing: the link around a picture, an empty paragraph, the line ends between blocks."""
    found = []
    for node in nodes:
        if isinstance(node, str):
            if pre or node.strip() or "\n" not in node:
                found.append(node)
            continue
        inside = pruned(node[1], pre or node[0] == "pre")
        if node[0] == "br" or any(not isinstance(one, str) or one.strip() for one in inside):
            found.append([node[0], inside, *node[2:]])
    return found


def tree(rendered: str) -> list:
    reader = Tree()
    reader.feed(rendered or "")
    reader.close()
    return pruned(reader.open[0][1])


def posts(discussions: list) -> list:
    """The latest first."""
    shown = [one for one in sorted(discussions, key=lambda one: one["createdAt"], reverse=True) if not one.get("closed")]
    return [{"number": one["number"], "title": one["title"], "at": one["createdAt"], "url": one["url"], "body": tree(one.get("bodyHTML"))} for one in shown[:SHOWN]]


def fetch(ask=github.ask) -> dict:
    """The file the browser reads; without Discussions or without the category, no announcement."""
    owner, name = github.PROJECT.split("/")

    def asked(query: str, **more) -> dict:
        answer = ask(f"{github.API}/graphql", {"query": query, "variables": {"owner": owner, "name": name, **more}})
        if answer.get("errors"):
            raise ValueError(answer["errors"][0].get("message"))
        return answer["data"]["repository"]

    repository = asked(QUERY)
    listed = repository["discussionCategories"]["nodes"] if repository["hasDiscussionsEnabled"] else []
    category = next((one for one in listed if one["slug"] == CATEGORY), None)
    if not category:
        return {"schema": SCHEMA, "posts": []}
    found = asked(LIST, category=category["id"])["discussions"]["nodes"]
    return {"schema": SCHEMA, "repo": repository["id"], "category": category["id"], "name": category["name"], "posts": posts(found)}


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    found = fetch()
    Path(sys.argv[1]).write_text(json.dumps(found, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
    print(f"announcements: {len(found['posts'])}")


if __name__ == "__main__":
    main()
