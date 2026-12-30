#!/usr/bin/env python3
"""Answers an issue opened with one of the forms (.github/ISSUE_TEMPLATE/):
proposing a homebrew, correcting a sheet, or withdrawing one.

    tools/issues.py <number>

It says whether the account that opened the issue is the author's, what is
missing, and what comes next, in one comment kept up to date. It changes no
sheet: a person does, with a pull request. The one thing done at once is an
author's withdrawal: the daily run (tools/collect.py) leaves out every homebrew
whose author has an open one, and this asks for that run (GITHUB_OUTPUT).

Whatever comes from an issue or a repository is somebody else's text: only what
has the form of a name is repeated, or it is shown as code. Needs GITHUB_TOKEN,
which may write on issues.
"""
import datetime
import json
import os
import re
import sys
from urllib.parse import quote, urlencode

import sheets
from github import API, PROJECT, ask, find, exists

SITE = f"https://github.com/{PROJECT}"
MARK = "<!-- bivouac: the answer to this issue -->"
BOT = "github-actions[bot]"
KINDS = ("withdrawal", "correction", "proposal")        # the forms' labels
# The questions of the forms, as an issue repeats them.
HOMEBREW, WHO, REPOSITORY = "Which homebrew", "You are", "Its repository on GitHub"
CONSOLE, CATEGORY, SUMMARY, FILE = "Console", "Category", "What it does, in one line", "Which release file to read"
RIGHTS = "A rights holder"
CLAIM = "What is yours, and where it can be checked"
TAKEDOWN = "https://bivouac.boreale.dev/takedown/"
READ = (".nro", ".ovl", ".nsp", ".zip", ".7z")          # the files tools/programs.py opens, the plainest first
ASKED = {"Nintendo Switch": ["switch"], "Nintendo Switch 2": ["switch2"], "Nintendo 3DS": ["n3ds"], "Nintendo DS": ["nds"], "Nintendo Wii U": ["wiiu"], "Nintendo Wii": ["wii"], "Nintendo GameCube": ["gamecube"], "PlayStation 2": ["ps2"], "PlayStation 3": ["ps3"], "PlayStation 4": ["ps4"], "PlayStation 5": ["ps5"], "PlayStation Portable": ["psp"], "PlayStation Vita": ["vita"], "Xbox": ["xbox"], "Xbox 360": ["xbox360"], "Xbox One or Series": ["xboxone"], "webOS": ["webos"], "Tizen": ["tizen"], "Steam Deck (a Decky Loader plugin)": ["deck"]}
OPENED = {"n3ds": (".cia", ".3dsx", ".3gx", ".firm", ".zip", ".7z"), "nds": (".nds", ".dsi", ".zip", ".7z"), "wiiu": (".wuhb", ".rpx", ".wps", ".wms", ".elf", ".zip", ".7z"), "wii": (".dol", ".elf", ".wad", ".zip", ".7z"), "gamecube": (".dol", ".gci", ".iso", ".gcm", ".zip", ".7z"), "ps2": (".elf", ".iso", ".zip", ".7z"), "ps3": (".pkg", ".self", ".sprx", ".bin", ".zip", ".7z"), "ps4": (".pkg", ".elf", ".bin", ".zip"), "ps5": (".zip", ".elf", ".pkg", ".bin"), "psp": (".pbp", ".prx", ".zip", ".7z"), "vita": (".vpk", ".skprx", ".suprx", ".zip"), "xbox": (".xbe", ".iso", ".zip", ".7z"), "xbox360": (".xex", ".elf32", ".zip", ".7z"), "xboxone": (".msixbundle", ".msix", ".appxbundle", ".appx", ".zip", ".7z"), "webos": (".ipk",), "tizen": (".wgt", ".tpk"), "deck": (".zip",)}      # and tools/handheld.py's, tools/playstation.py's, tools/ps3.py's, tools/psp.py's, tools/vita.py's, tools/television.py's, tools/wii.py's, tools/gamecube.py's, tools/ps2.py's
ADDRESS = re.compile(r"(?:https?://)?(?:www\.)?(?:github\.com/)?([A-Za-z0-9-]+)/([A-Za-z0-9._-]+?)(?:\.git)?/?(?:[/?#]\S*)?")


def kind(issue: dict) -> str | None:
    labels = {label["name"] for label in issue["labels"]}
    return next((one for one in KINDS if one in labels), None)


def answers(body: str | None) -> dict[str, str]:
    """{question: answer} of an issue made with a form. A question asked twice keeps its first answer."""
    found = {}
    for part in re.split(r"^### ", (body or "").replace("\r\n", "\n"), flags=re.M)[1:]:
        question, _, answer = part.partition("\n")
        found.setdefault(question.strip(), "" if answer.strip() == "_No response_" else answer.strip())
    return found


def repository_of(text: str) -> str | None:
    """owner/name in what somebody wrote, an address or the name itself."""
    found = ADDRESS.fullmatch(text.strip())
    return f"{found[1]}/{found[2]}" if found and found[2] not in (".", "..") else None


def sheet_of(text: str, known: list[dict]) -> dict | None:
    """The sheet meant: its id, its name, or its repository."""
    wanted = text.strip().lower()
    repository = (repository_of(text) or "").lower()
    for same in (lambda sheet: sheet["id"] == wanted, lambda sheet: sheet["repository"]["name"].lower() == repository,
                 lambda sheet: sheet["name"].lower() == wanted):
        found = [sheet for sheet in known if same(sheet)]
        if len(found) == 1:
            return found[0]
    return None


def branch(issue: dict) -> str:
    """The branch whose creation proves that the issue's author can write to a repository: it names this issue."""
    return f"bivouac-{issue['number']}"


def proof(issue: dict, repository: dict) -> str | None:
    """How we know that the issue comes from the repository's author, in words; None when nothing says so."""
    user, owner = issue["user"], repository["owner"]
    if user["id"] == owner["id"]:
        return "this account owns the repository"
    if owner["type"] == "Organization" and exists(f"orgs/{quote(owner['login'])}/public_members/{quote(user['login'])}"):
        return f"this account is a public member of `{owner['login']}`, which owns the repository"
    if exists(f"repos/{repository['full_name']}/git/ref/heads/{branch(issue)}"):
        return f"the repository has the branch `{branch(issue)}`"
    return None


def withdrawals(known: list[dict]) -> dict[str, int]:
    """{sheet's id: issue} of the sheets whose author asks for their removal in an issue still open.

    Read again from the start each time: an issue can be edited after it was answered."""
    found = {}
    for page in range(1, 11):
        batch = ask(f"{API}/repos/{PROJECT}/issues?labels=withdrawal&state=open&per_page=100&page={page}")
        for issue in batch:
            if "pull_request" in issue:
                continue
            said = answers(issue["body"])
            sheet = sheet_of(said.get(HOMEBREW, ""), known)
            if not sheet or sheet["id"] in found or said.get(WHO) == RIGHTS:
                continue
            repository = find(f"repositories/{sheet['repository']['id']}")
            if repository and proof(issue, repository):
                found[sheet["id"]] = issue["number"]
        if len(batch) < 100:
            break
    return found


# ---- What is answered.

def code(text: str) -> str:
    """Somebody's text, shown as it is: no link, no mention."""
    return "`" + " ".join(str(text).replace("`", "'").split())[:100] + "`"


def ways(issue: dict, repository: dict) -> str:
    """What an author can do for us to know them."""
    member = f"make your membership of `{repository['owner']['login']}` public, or " if repository["owner"]["type"] == "Organization" else ""
    return (f"This account does not own `{repository['full_name']}`. If the homebrew is yours, {member}create a branch named "
            f"`{branch(issue)}` in that repository, which only someone who can write to it is able to do. Then leave a comment here, "
            "and this answer is made again. The branch can be deleted once the issue is closed.")


UNKNOWN = ("No sheet matches the answer to “Which homebrew”. Edit the issue and write the name shown on the sheet, "
           "or the address of its repository: it is read again at once.")
MISSING = "Its repository cannot be read on GitHub any more. The sheet is hidden by itself until a person has looked at it."


def withdrawal(issue: dict, said: dict, known: list[dict]) -> tuple[str, bool]:
    """The answer, and whether the sheet leaves the site now."""
    sheet = sheet_of(said.get(HOMEBREW, ""), known)
    if not sheet:
        return UNKNOWN, False
    if said.get(WHO) == RIGHTS:
        missing = "" if said.get(CLAIM) else " Please edit this issue to say what is yours, and link a public page that shows it."
        return (f"A person reads this request. **{sheet['name']}**'s sheet is taken down first, and discussed after.{missing}\n\n"
                f"This issue is public: write no private contact details here. [How these requests are handled]({TAKEDOWN})."), False
    repository = find(f"repositories/{sheet['repository']['id']}")
    if not repository:
        return MISSING, False
    known_by = proof(issue, repository)
    if not known_by:
        return ways(issue, repository), False
    return (f"**{sheet['name']}** is leaving the site: {known_by}. No reason is needed, and the page goes with the build that starts now.\n\n"
            f"A person then removes the sheet for good, writes the repository in [`withdrawn.json`]({SITE}/blob/main/withdrawn.json) "
            "so that nobody adds it again, and closes this issue. If you change your mind before that, close it yourself: the sheet "
            "comes back with the next daily run."), True


def correction(issue: dict, said: dict, known: list[dict]) -> str:
    sheet = sheet_of(said.get(HOMEBREW, ""), known)
    if not sheet:
        return UNKNOWN
    repository = find(f"repositories/{sheet['repository']['id']}")
    if not repository:
        return MISSING
    known_by = proof(issue, repository)
    return ((f"This comes from the author of **{sheet['name']}**: {known_by}. " if known_by else "")
            + "A person checks it in the project's repository, then corrects the sheet.\n\n"
            f"Faster: [edit the sheet]({SITE}/edit/main/{sheets.place(sheet)}) and propose the change as a pull request "
            f"([its format]({SITE}/blob/main/docs/format.md)). The version, the date, the licence and the files are read every day "
            "in the repository: what is wrong there is corrected there.")


def pattern(name: str, tag: str) -> str:
    """A release file's name with `*` where its version is."""
    version = re.sub(r"^[^\d]*", "", tag)
    return re.sub(r"[\[\]?]", "?", name.replace(version, "*") if version else name)


def readable(releases: list[dict], wanted: str, ends: tuple = READ) -> tuple[dict, dict] | None:
    """The newest release with a file we can open, and that file: the one asked for, else the plainest."""
    for early in (False, True):
        for release in releases:
            files = [asset for asset in release["assets"] if asset["name"].lower().endswith(ends)]
            if release["draft"] or release["prerelease"] != early or not files:
                continue
            return release, min(files, key=lambda asset: (asset["name"].lower() not in wanted.lower(),
                                                          next(i for i, end in enumerate(ends) if asset["name"].lower().endswith(end))))
    return None


def said_kind(console: str, name: str) -> dict:
    """What a file for a device other than a Switch is, by its name's end; the check opens it and says if it is something else."""
    kinds = sheets.KINDS.get(console)
    if not kinds:
        return {}
    end = name.lower().rsplit(".", 1)[-1]
    # An archive does not say: the most common of what comes in one.
    return {"kind": end if end in kinds else {"n3ds": "3dsx", "nds": "nds", "wiiu": "hbl" if end == "elf" else "rpx", "wii": "dol", "gamecube": "iso" if end == "gcm" else "cube", "ps2": "ee", "ps3": "pkg", "ps5": "app", "psp": "pbp", "xbox": "xbe", "xbox360": "xenon" if end == "elf32" else "xex", "xboxone": "msix"}.get(console, "prx")}


def draft(said: dict, repository: dict, release: dict, asset: dict, known: list[dict]) -> dict:
    """The sheet as far as it can be written; a person reads the rest."""
    name = repository["name"]
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "homebrew"
    if slug in {sheet["id"] for sheet in known}:
        slug += "-" + repository["owner"]["login"].lower().strip("-")
    summary = " ".join(sheets.ADDRESS.sub("", said.get(SUMMARY, "")).split()).rstrip(".")[:sheets.SUMMARY].strip()
    consoles = ASKED.get(said.get(CONSOLE), ["switch", "switch2"])
    category = said.get(CATEGORY, "").lower()
    return {"schema": sheets.SCHEMA, "id": slug, "name": name, "summary": summary or "What it does",
            "category": category if category in sheets.CATEGORIES else "system",
            "repository": {"id": repository["id"], "name": repository["full_name"]},
            "files": [{"console": console, "file": pattern(asset["name"], release["tag_name"]), **said_kind(console, asset["name"])} for console in consoles],
            "reviewed": datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d")}


def proposal(issue: dict, said: dict, known: list[dict]) -> str:
    name = repository_of(said.get(REPOSITORY, ""))
    if not name:
        return "The repository's address is not GitHub's. Edit the issue and write it as `https://github.com/owner/name`: it is read again at once."
    repository = find(f"repos/{name}")
    if not repository or repository["private"]:
        return f"There is no public repository at `{name}`. Its source code has to be public ([the rules]({SITE}/blob/main/docs/rules.md))."
    listed = next((sheet for sheet in known if sheet["repository"]["id"] == repository["id"]), None)
    if listed:
        return (f"**{listed['name']}** already has [its sheet]({SITE}/blob/main/{sheets.place(listed)}). To change what it says, "
                f"[correct it]({SITE}/issues/new?{urlencode({'template': 'correct.yml', 'id': listed['id']})}).")
    known_by = proof(issue, repository)
    if repository["id"] in sheets.withdrawn():
        return (f"The author of `{repository['full_name']}` asked for it to be left out, so it is not added again"
                + (f". You are that author ({known_by}): a person puts it back if you say here that you want it." if known_by else "."))
    ends = OPENED.get(ASKED.get(said.get(CONSOLE), ["switch"])[0], READ)
    found = readable(ask(f"{API}/repos/{repository['full_name']}/releases?per_page=20"), said.get(FILE, ""), ends)
    if not found:
        return (f"None of the last releases of `{repository['full_name']}` has a file we can open ({', '.join(f'`{end}`' for end in ends)}). "
                "A homebrew is listed from the file its author publishes in a GitHub release. Leave a comment here once there is one.")
    release, asset = found
    licence = (repository["license"] or {}).get("spdx_id")
    sheet = draft(said, repository, release, asset, known)
    text = json.dumps(sheet, indent=2, ensure_ascii=False) + "\n"
    where = f"{SITE}/new/main?" + urlencode({"filename": sheets.place(sheet), "value": text}, quote_via=quote)
    facts = [f"Repository: [{repository['full_name']}](https://github.com/{repository['full_name']})"
             + (", a fork: is the original the one to list?" if repository["fork"] else "") + (", archived" if repository["archived"] else ""),
             f"Proposed by its author: {'yes, ' + known_by if known_by else 'not known, and not needed'}",
             f"Licence: {code(licence) if licence and licence != 'NOASSERTION' else 'none that GitHub recognises, and the sheet will say so'}",
             f"File: {code(asset['name'])}, in {code(release['tag_name'])}"]
    return ("A person reads this against [the rules](" + SITE + "/blob/main/docs/rules.md), the same for every homebrew, before anything is published.\n\n"
            + "\n".join(f"- {fact}" for fact in facts)
            + f"\n\nA first draft of its sheet. [Open it as a new file]({where}) to complete it and propose it as a pull request: "
              "its checks then read the homebrew for real.\n\n```json\n" + text.replace("`", "'") + "```")


# ---- Said on the issue.

def say(number: int, text: str) -> bool:
    """Our one comment, written or made again; whether it changed."""
    body = f"{MARK}\n{text}"
    for comment in ask(f"{API}/repos/{PROJECT}/issues/{number}/comments?per_page=100"):
        if comment["user"]["login"] == BOT and comment["body"].startswith(MARK):
            if comment["body"].replace("\r\n", "\n") == body:
                return False
            ask(f"{API}/repos/{PROJECT}/issues/comments/{comment['id']}", {"body": body}, method="PATCH")
            return True
    ask(f"{API}/repos/{PROJECT}/issues/{number}/comments", {"body": body}, tries=1)
    return True


def main() -> int:
    if len(sys.argv) != 2 or not sys.argv[1].isdigit():
        sys.exit(__doc__)
    issue = ask(f"{API}/repos/{PROJECT}/issues/{int(sys.argv[1])}")
    form = kind(issue)
    if not form or issue["state"] != "open" or "pull_request" in issue:
        print("nothing to answer")
        return 0
    said, known, leaves = answers(issue["body"]), sheets.load(), False
    if form == "withdrawal":
        text, leaves = withdrawal(issue, said, known)
    else:
        text = correction(issue, said, known) if form == "correction" else proposal(issue, said, known)
    changed = say(issue["number"], text)
    print(f"#{issue['number']}, {form}: {'answered' if changed else 'same answer as before'}")
    if leaves and changed and os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            output.write("leaves=true\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
