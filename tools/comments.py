"""Where the sheets' comments are: the Discussions of Bivouac's repository (site/README.md, "Comments").

The messages are read and written in the sheet's own frame (giscus, site/assets/talk.js); the
publication only asks GitHub for the two ids the frame needs. While the repository has no Discussions,
or no category CATEGORY, no sheet has the part.

Usage: tools/comments.py <out.json>     (GITHUB_TOKEN must read this repository's discussions)
"""
import json
import sys
from pathlib import Path

import github

SCHEMA = 2
CATEGORY = "sheets"             # the category's address on GitHub: « Sheets », of the Announcement format
QUERY = """query($owner:String!,$name:String!){repository(owner:$owner,name:$name){id hasDiscussionsEnabled
  discussionCategories(first:25){nodes{id slug name}}}}"""


def fetch(ask=github.ask) -> dict | None:
    """{repo, category: their ids, name: the category's}; None without Discussions or without the category."""
    owner, name = github.PROJECT.split("/")
    answer = ask(f"{github.API}/graphql", {"query": QUERY, "variables": {"owner": owner, "name": name}})
    if answer.get("errors"):
        raise ValueError(answer["errors"][0].get("message"))
    repository = answer["data"]["repository"]
    if not repository["hasDiscussionsEnabled"]:
        return None
    category = next((one for one in repository["discussionCategories"]["nodes"] if one["slug"] == CATEGORY), None)
    return category and {"repo": repository["id"], "category": category["id"], "name": category["name"]}


def read(data: Path) -> dict | None:
    """What was kept in `data`; None when there is nothing to show comments with."""
    try:
        kept = json.loads((data / "comments.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return {key: kept[key] for key in ("repo", "category", "name")} if kept.get("schema") == SCHEMA else None


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if (found := fetch()) is None:
        Path(sys.argv[1]).write_text("{}\n", encoding="utf-8")
        print(f"::notice::the repository has no Discussions or no category {CATEGORY}: no comment part on the sheets")
        return
    Path(sys.argv[1]).write_text(json.dumps({"schema": SCHEMA, **found}, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"comments: in the category {found['name']}")


if __name__ == "__main__":
    main()
