<div align="center">

<picture>
  <source media="(prefers-color-scheme: light)" srcset=".github/readme/banner-light.webp">
  <img src=".github/readme/banner-dark.webp" alt="Bivouac: An index of Nintendo Switch and Switch 2 homebrew" width="760">
</picture>

</div>

# Bivouac

An index of Nintendo Switch and Switch 2 homebrew, as JSON. One file per homebrew, accepted by a person; every day, a workflow reads its repository and its latest release, opens the program and notes whether it was built for today's system. It hosts no program: every link goes to the author's own file.

[![status: coming soon](https://img.shields.io/badge/status-coming%20soon-orange)](README.md)
[![daily](https://github.com/boreale-labs/Bivouac/actions/workflows/daily.yml/badge.svg)](https://github.com/boreale-labs/Bivouac/actions/workflows/daily.yml)
[![license: AGPLv3](https://img.shields.io/badge/license-AGPLv3-blue.svg)](LICENSE)

[The table, made every day](https://github.com/boreale-labs/Bivouac/tree/data#readme) · [Rules](docs/rules.md) · [Formats](docs/format.md) · [Propose, correct or withdraw a homebrew](https://github.com/boreale-labs/Bivouac/issues/new/choose)

> [!NOTE]
> **Coming soon.** The data is public and updated every day; the site that will show it is not out. A field can still be added.

## Use the data

The homebrew built before system 21.0.0's change, with the version read:

```sh
curl -s https://cdn.jsdelivr.net/gh/boreale-labs/Bivouac@data/index.json \
  | jq -r '.apps[] | .name as $name | .files[] | select(.status == "may-crash") | "\($name)\t\(.version)\t\(.date)"'
```

| File, on the `data` branch | Content |
|---|---|
| `index.json` | every homebrew: repository, license, last release, file, SHA-256, programs, status |
| `report.json` | the last run: its date, and the sheets that need a person |
| `README.md` | the index as a table |

## What is read

System 21.0.0 changed a rule homebrew relied on: a program not rebuilt with libnx 4.10 or later may crash. libnx leaves a mark, `LNY2`, in what it builds since. Bivouac looks for it in every `.nro`, `.ovl` and system module of the release file, and says **up to date**, **may crash** or **not verifiable** ([exact conditions](docs/rules.md#what-a-sheet-claims)). It also reads `OUN0`, the block that says a program is built for the Switch 2.

Programs are read, never run. "Up to date" does not mean that a homebrew works, nor that it is safe.

## Known limits

- Only homebrew released on GitHub.
- A system module that is not an `exefs.nsp` (a `.kip`, for instance) is not read.
- Ports made of a commercial game's recompiled code, custom firmware and tools that serve piracy are not listed ([rules](docs/rules.md)).

## Run it

Python 3.12 or later, nothing to install; `7z` for the releases in that format.

```sh
python3 tools/check.py                                               # the sheets, offline
python3 -m unittest discover -s tests
GITHUB_TOKEN=$(gh auth token) python3 tools/collect.py out --only jksv   # one homebrew, read at its source
```

## Layout

| Path | Content |
|---|---|
| [`apps/`](apps/) | the sheets, one per homebrew |
| [`withdrawn.json`](withdrawn.json) | the repositories whose author asked to be left out |
| [`tools/`](tools/) | `check.py` (the sheets), `collect.py` (the daily run), `programs.py` (what a program says), `table.py` |
| [`docs/`](docs/) | the rules and the formats |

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

Bivouac is not affiliated with or endorsed by Nintendo. Nintendo Switch is a trademark of Nintendo.
