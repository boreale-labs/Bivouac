<div align="center">

<picture>
  <source media="(prefers-color-scheme: light)" srcset=".github/readme/banner-light.webp">
  <img src=".github/readme/banner-dark.webp" alt="Bivouac: An index of homebrew for Nintendo, PlayStation and Xbox consoles, and for TVs" width="760">
</picture>

</div>

# Bivouac

An index of homebrew for Nintendo consoles (Switch, Switch 2, 3DS, DS, Wii U, Wii and GameCube), the PS2, the PSP, the PS3, the PS4, the PS5, the PS Vita, the Xbox, the Xbox 360, the Xbox One and Series and televisions under webOS (LG) or Tizen (Samsung), and plugins of Decky Loader for the Steam Deck: a website in 15 languages, and its data as JSON. One file per homebrew, accepted by a person; every day, a workflow reads its repository and its latest release, opens the file and notes what it finds: for a Switch, whether the program was built for today's system; for the others, what kind of file it is. It hosts no program: every link goes to the author's own file.

[![status: early preview](https://img.shields.io/badge/status-early%20preview-orange)](README.md)
[![daily](https://github.com/boreale-labs/Bivouac/actions/workflows/daily.yml/badge.svg)](https://github.com/boreale-labs/Bivouac/actions/workflows/daily.yml)
[![license: AGPLv3](https://img.shields.io/badge/license-AGPLv3-blue.svg)](LICENSE)

[Website](https://bivouac.boreale.dev/) · [The table, made every day](https://github.com/boreale-labs/Bivouac/tree/data#readme) · [Rules](docs/rules.md) · [Quality grade](docs/quality.md) · [Popularity](docs/popularity.md) · [Relations](docs/relations.md) · [Formats](docs/format.md) · [Open format of a source](docs/source.md) · [For other programs](docs/interoperability.md) · [Propose, correct or withdraw a homebrew](https://bivouac.boreale.dev/yours/) · [Removal requests (DMCA)](https://bivouac.boreale.dev/takedown/)

> [!NOTE]
> **Early preview.** The site and the data are public and updated every day. The index is young, and a field can still be added.

The site can also [read your console's memory card](https://bivouac.boreale.dev/card/), a Switch's, a Wii U's, a Wii's, a 3DS's or a PSP's: it says which homebrews are on it, which are behind and what can replace those left alone. The browser reads the card by itself, and nothing of it is sent.

Each sheet has its comments, kept in this repository's [Discussions](https://github.com/boreale-labs/Bivouac/discussions): read on the sheet without an account, written there with a GitHub one, the homebrew's author marked as such. A 👍 above them recommends the homebrew: lists show the count and can be sorted by it, and it changes no grade ([how](site/README.md#recommendations)). A sheet also counts what visitors say of their own try, console by console and version by version ([Works for me](site/README.md#works-for-me)); it is not part of the grade.

## Use the data

The homebrew built before system 21.0.0's change, with the version read:

```sh
curl -s https://cdn.jsdelivr.net/gh/boreale-labs/Bivouac@data/index.json \
  | jq -r '.apps[] | .name as $name | .files[] | select(.status == "may-crash") | "\($name)\t\(.version)\t\(.date)"'
```

An app or a server reads [`api/1/source.json`](https://bivouac.boreale.dev/api/1/source.json) instead: a short list for each console, one file for each homebrew, 15 languages. The format is open, and anyone can publish a source in it: [`docs/source.md`](docs/source.md).

| File, on the `data` branch | Content |
|---|---|
| `index.json` | every homebrew: repository, license, last releases and notes, file, SHA-256, programs, status |
| `report.json` | the last run: its date, and the sheets that need a person |
| `README.md` | the index as a table |

The site also serves one file for each homebrew, a light list, Atom feeds, JSON Schemas, badges for a README, and links that open a list of homebrew: [every address, and what holds](docs/interoperability.md).

## What is read

System 21.0.0 changed a rule homebrew relied on: a program not rebuilt with libnx 4.10 or later may crash. libnx leaves a mark, `LNY2`, in what it builds since. Bivouac looks for it in every `.nro`, `.ovl` and system module of the release file, and says **up to date**, **may crash** or **not verifiable** ([exact conditions](docs/rules.md#what-a-sheet-claims)). It also reads `OUN0`, the block that says a program is built for the Switch 2.

For the PSP, the PS3, the PS4, the PS5, the PS Vita and the Xboxes there is no such mark. Bivouac checks that the file is of the kind its sheet says (a package, an ELF program, a payload, plugins, an app or its folder) and quotes the system versions its author gives.

The same goes for the 3DS (a `.cia`, a `.3dsx`, a `.3gx` plugin or a `.firm`), the DS (a `.nds`), the Wii U (a `.wuhb`, a `.rpx`, or a plugin of Aroma), the Wii (a `.dol`, or a `.wad` to install) and televisions: the file is a webOS package (`.ipk`), or a Tizen one (`.wgt` or `.tpk`).

Programs are read, never run. "Up to date" does not mean that a homebrew works, nor that it is safe.

## Known limits

- Only homebrew released on GitHub.
- A system module that is not an `exefs.nsp` (a `.kip`, for instance) is not read.
- Catalogues of copied games, ports that come with a game's data and programs without public source code are not listed. A port that asks for your own copy of the game is, with a note. What unlocks a console is, with a warning ([rules](docs/rules.md)).

## Run it

Python 3.12 or later, nothing to install; `7z` for the releases in that format. The site is built from the `data` branch ([`site/`](site/README.md)).

```sh
python3 tools/check.py                                               # the sheets, offline
python3 -m unittest discover -s tests
GITHUB_TOKEN=$(gh auth token) python3 tools/collect.py out --only jksv   # one homebrew, read at its source
```

## Layout

| Path | Content |
|---|---|
| [`companions/`](companions/), [`lab/`](lab/) | [beside the catalogue](docs/rules.md#beside-the-catalogue): the programs that serve a console from a computer, a phone or a board, and the unfinished projects |
| [`apps/`](apps/) | the sheets, one per homebrew, by family then console: `apps/nintendo/switch/`, `apps/playstation/ps5/`, `apps/lg/webos/`…, then by ranges of first letters, `apps/nintendo/switch/i-o/` ([which folder](docs/format.md#its-folder)) |
| [`withdrawn.json`](withdrawn.json) | the repositories whose author asked to be left out |
| [`left-out.json`](left-out.json) | the repositories a person read and did not keep |
| [`tools/`](tools/) | `check.py` (the sheets), `collect.py` (the daily run), `watch.py` (new releases between two daily runs), `notes.py` (a release's notes), `programs.py` (what a Switch program says), `handheld.py` (what a 3DS or DS file is), `playstation.py` (what a PS4 or PS5 file is), `psp.py`, `ps2.py`, `ps3.py` and `vita.py` (what a PSP, a PS2, a PS3 or a PS Vita file is), `television.py` (what a television's file is), `wii.py`, `gamecube.py` (what a Wii U or Wii file is), `xbox.py` (what a file for an Xbox is), `issues.py` (answers the forms), `withdraw.py` (takes a sheet out), `discover.py` (finds projects to read), `capture.py` (Bivouac's own captures), `table.py`, `build_site.py` and `check_site.py` (the site), `source.py` (makes and checks a source in the open format), `own_source.py` (Bivouac's own) |
| [`site/`](site/) | the website: pages, look, texts and the summaries' translations |
| [`library/boreale-site`](https://github.com/boreale-labs/boreale-site) | what Boréale's sites share, a submodule |
| [`docs/`](docs/) | the rules, the formats, and what other programs can read |
| [`examples/source/`](examples/source/) | a source of one's own, to copy |

## How it's made

[![Human-led, AI-assisted](https://raw.githubusercontent.com/boreale-labs/boreale/main/branding/badge-ai.svg)](https://boreale.dev/how/?utm_source=github&utm_medium=readme)

Bivouac is built by [JigSawFr](https://github.com/JigSawFr), a full-stack
engineer who has shipped production software for years, with AI coding
assistants as part of the toolbox.

- **I decide**: architecture, scope, what ships and what doesn't.
- **AI helps write**: first drafts of code and tests, docs, and the translations.
- **I review everything**: every change is read, tested (on a real console when it touches
  the console) and signed before it reaches `main`.

Nothing in the app calls an AI service. More on [boreale.dev](https://boreale.dev/how/?utm_source=github&utm_medium=readme).

## License and credits

AGPL-3.0-only, see [`LICENSE`](LICENSE), for the code (`tools/`, `tests/`, the workflows). The facts of the index are free to reuse. Each homebrew, its name and its files belong to their authors, under the license its sheet shows. Maintained by [JigSawFr](https://github.com/JigSawFr), part of [Boréale](https://boreale.dev/?utm_source=github&utm_medium=readme).

Bivouac is not affiliated with or endorsed by Nintendo, Sony Interactive Entertainment, Microsoft, LG Electronics, Samsung Electronics or Valve. Nintendo Switch, Nintendo 3DS, Nintendo DS, Nintendo GameCube, Wii U and Wii are trademarks of Nintendo; PlayStation, PSP, PS2, PS3, PS4, PS5 and PS Vita are trademarks of Sony Interactive Entertainment; Xbox, Xbox 360, Xbox One and Xbox Series X|S are trademarks of Microsoft; LG and webOS are trademarks of LG Electronics; Samsung and Tizen are trademarks of Samsung Electronics; Steam Deck and SteamOS are trademarks of Valve Corporation.
