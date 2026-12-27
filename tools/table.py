"""The data branch's README.md: the index as a table people can read."""

WORDS = {"up-to-date": "🟢 up to date", "may-crash": "🔶 may crash", "not-verifiable": "⚪ not verifiable"}
CONSOLES = {"deck": "Steam Deck", "switch": "Nintendo Switch", "switch2": "Nintendo Switch 2", "n3ds": "Nintendo 3DS", "nds": "Nintendo DS", "wiiu": "Nintendo Wii U", "wii": "Nintendo Wii", "gamecube": "Nintendo GameCube", "ps2": "PlayStation 2", "ps3": "PlayStation 3", "ps4": "PlayStation 4", "ps5": "PlayStation 5", "psp": "PlayStation Portable", "vita": "PlayStation Vita", "xbox": "Xbox", "xbox360": "Xbox 360", "xboxone": "Xbox One and Xbox Series", "webos": "webOS", "tizen": "Tizen"}
KINDS = {"pkg": "package", "elf": "ELF program", "bin": "payload", "prx": "plugin", "app": "app folder", "ipk": "webOS app", "wgt": "web app", "tpk": "native app",
         "pbp": "app", "self": "program", "sprx": "plugin", "data": "data to copy", "vpk": "app", "skprx": "kernel plugin", "suprx": "plugin",
         "cube": "program", "gci": "memory card file", "ee": "program", "xbe": "program", "iso": "disc image", "flash": "chip image", "xex": "program", "plugin": "plugin", "stfs": "container", "xenon": "program for XeLL", "msix": "app", "exe": "program"}
REPOSITORY = "https://github.com/boreale-labs/Bivouac"


def cell(text: str) -> str:
    """A text that cannot leave its cell, nor write markup of its own."""
    for char in "\\|[]<>`*_":
        text = text.replace(char, "\\" + char)
    return " ".join(text.split())


def rows(apps: list[dict], console: str) -> list[str]:
    lines = []
    for app in sorted(apps, key=lambda app: app["name"].lower()):
        repository = app["repository"]
        for file in app["files"]:
            if file["console"] != console:
                continue
            notes = [note for note, true in (("archived by its author", repository["archived"]),
                                            ("pre-release", file["prerelease"]), ("by Boréale", app.get("ours"))) if true]
            summary = cell(app["summary"]) + (f" ({', '.join(notes)})" if notes else "")
            lines.append(f"| [{cell(app['name'])}]({repository['url']}) | {summary} | {WORDS[file['status']] if file['status'] else KINDS.get(file.get('kind'), '')} "
                         f"| [{cell(file['version'])}]({file['page']}) | {file['date']} | {cell(repository['license'] or 'none found')} |")
    return lines


def page(apps: list[dict], day: str) -> str:
    parts = [f"# Bivouac, {day}", "",
             f"Made every day from the sheets of [the main branch]({REPOSITORY}); do not edit it here. "
             f"Files stay with their authors: each link goes to them.", "",
             "- **Up to date**: every program read carries libnx 4.10's mark, so it was built after the change of system 21.0.0.",
             "- **May crash**: a program was read and does not carry it. It *can* crash since that change; many still work.",
             "- **Not verifiable**: the file does not let us tell.", "",
             "Only homebrew for the Switch and the Switch 2 has such a mark. For the other consoles and for televisions, the table says what kind of file it is.", "",
             f"None of this says a homebrew works or is safe ([what is checked]({REPOSITORY}/blob/main/docs/rules.md)).", ""]
    for console, title in CONSOLES.items():
        lines = rows(apps, console)
        if lines:
            answer = "Kind of file" if console not in ("switch", "switch2") else "Built for today's system"
            parts += [f"## {title}", "", f"| Homebrew | What it does | {answer} | Version | Released | License |",
                      "|---|---|---|---|---|---|", *lines, ""]
    return "\n".join(parts)
