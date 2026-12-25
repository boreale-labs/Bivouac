"""A repository's life, from GitHub's API: when it began, each release and how
often its files were downloaded, its languages, its forks, who took part
(docs/format.md, `life`).
"""
import datetime
import json
import os
import re
import urllib.error
import urllib.request
from fnmatch import fnmatchcase

from github import API, ask

BATCH = 5                    # repositories in one request
PAGES = 5                    # of 100 releases, for one repository
LANGUAGES = 4                # those named; one under a twentieth of the code is not

RELEASES = """releases(first:100%s,orderBy:{field:CREATED_AT,direction:DESC}){totalCount pageInfo{hasNextPage endCursor}
nodes{tagName publishedAt isPrerelease isDraft releaseAssets(first:40){nodes{name downloadCount}}}}"""
QUERY = """r%d:repository(owner:%s,name:%s){nameWithOwner createdAt forkCount hasDiscussionsEnabled hasIssuesEnabled hasWikiEnabled
parent{nameWithOwner url} issues(states:OPEN){totalCount} languages(first:10,orderBy:{field:SIZE,direction:DESC}){totalSize edges{size node{name}}}
defaultBranchRef{name target{oid ... on Commit{history(since:%s){totalCount}}}} """ + RELEASES % "" + "}"


def read(names: list[str], today: datetime.date) -> dict[str, dict]:
    """GitHub's answer for each repository; one it did not give is left out: the last run's facts stay."""
    found, since = {}, json.dumps(f"{today - datetime.timedelta(days=365)}T00:00:00Z")
    for start in range(0, len(names), BATCH):
        batch = names[start:start + BATCH]
        query = "{" + " ".join(QUERY % (i, *map(json.dumps, name.split("/")), since) for i, name in enumerate(batch)) + "}"
        try:
            answer = (ask(f"{API}/graphql", {"query": query}).get("data") or {})
        except (OSError, ValueError):
            continue
        for i, name in enumerate(batch):
            if not (repository := answer.get(f"r{i}")):
                continue
            try:
                rest(name, repository["releases"])
            except (OSError, ValueError, KeyError, TypeError):
                continue
            repository["people"] = people(name)
            found[name] = repository
    return found


def rest(name: str, releases: dict) -> None:
    """The releases after the first hundred."""
    owner, repository = map(json.dumps, name.split("/"))
    for _ in range(PAGES - 1):
        if not releases["pageInfo"]["hasNextPage"]:
            return
        after = ",after:" + json.dumps(releases["pageInfo"]["endCursor"])
        more = ask(f"{API}/graphql", {"query": f"{{repository(owner:{owner},name:{repository}){{{RELEASES % after}}}}}"})["data"]["repository"]["releases"]
        releases["nodes"] += more["nodes"]
        releases["pageInfo"] = more["pageInfo"]


def people(name: str) -> int | None:
    """How many accounts have a commit in it: the last page's number, one account to a page."""
    request = urllib.request.Request(f"{API}/repos/{name}/contributors?per_page=1", headers=headers())
    try:
        with urllib.request.urlopen(request, timeout=60) as answer:
            last = re.search(r'[?&]page=(\d+)[^>]*>;\s*rel="last"', answer.headers.get("Link") or "")
            return int(last[1]) if last else len(json.load(answer))
    except (OSError, ValueError):       # Too many for GitHub to say, or no answer.
        return None


def headers() -> dict:
    token = os.environ.get("GITHUB_TOKEN")
    return {"User-Agent": "bivouac", "Accept": "application/vnd.github+json", **({"Authorization": f"Bearer {token}"} if token else {})}


def life(repository: dict, patterns: list[str]) -> dict:
    """What the index says of it. Downloads are those of the files the sheet names (`patterns`), whatever
    the console of the others; None for a release that has none of them."""
    points = []
    for release in filter(None, repository["releases"]["nodes"]):          # GitHub answers null for one it cannot show.
        if release["isDraft"] or not release["publishedAt"]:
            continue
        counts = [asset["downloadCount"] for asset in filter(None, release["releaseAssets"]["nodes"])
                  if any(fnmatchcase(asset["name"], pattern) for pattern in patterns)]
        points.append({"version": release["tagName"], "date": release["publishedAt"][:10], "prerelease": release["isPrerelease"],
                       "downloads": sum(counts) if counts else None})
    points.sort(key=lambda point: point["date"])
    size = repository["languages"]["totalSize"] or 1
    branch = repository["defaultBranchRef"] or {}
    return {
        "created": repository["createdAt"][:10], "forks": repository["forkCount"], "people": repository.get("people"),
        "commits_year": ((branch.get("target") or {}).get("history") or {}).get("totalCount"),
        "issues": repository["issues"]["totalCount"] if repository["hasIssuesEnabled"] else None,
        "discussions": repository["hasDiscussionsEnabled"],
        "languages": [{"name": edge["node"]["name"], "share": round(edge["size"] / size, 3)}
                      for edge in repository["languages"]["edges"][:LANGUAGES] if edge["size"] / size >= .05],
        "origin": {"name": repository["parent"]["nameWithOwner"], "url": repository["parent"]["url"]} if repository["parent"] else None,
        "downloads": sum(point["downloads"] or 0 for point in points),
        "releases": points,
    }
