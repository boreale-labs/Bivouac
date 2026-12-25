"""What the tools ask of GitHub's API. GITHUB_TOKEN is read from the environment."""
import json
import os
import time
import urllib.error
import urllib.request

API = "https://api.github.com"
PROJECT = os.environ.get("GITHUB_REPOSITORY") or "boreale-labs/Bivouac"
GONE = (404, 410, 451)              # deleted, private, or taken down


def ask(url: str, body: dict | None = None, tries: int = 3, method: str | None = None):
    """GitHub's JSON answer; an error that may pass is asked again."""
    headers = {"User-Agent": "bivouac", "Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    data = json.dumps(body).encode() if body is not None else None
    for left in range(tries - 1, -1, -1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data, headers, method=method), timeout=60) as answer:
                return json.loads(answer.read() or b"null")
        except urllib.error.HTTPError as error:
            if error.code in (401, *GONE) or not left:
                raise
        except (OSError, ValueError):
            if not left:
                raise
        time.sleep(20)
    raise AssertionError


def find(path: str):
    """What is at that path of the API; None when there is nothing."""
    try:
        return ask(f"{API}/{path}")
    except urllib.error.HTTPError as error:
        if error.code in GONE:
            return None
        raise


def exists(path: str) -> bool:
    """Whether the API has something at that path, be it an empty answer."""
    try:
        ask(f"{API}/{path}")
        return True
    except urllib.error.HTTPError as error:
        if error.code in GONE:
            return False
        raise
