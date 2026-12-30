# Collections

A collection is a few homebrews picked for one occasion: a first evening with a console, the
emulators of a device, looking after one's saves. It says why it picked each, and it never says
more than their sheets do. Each has its page under [`collections/`](https://bivouac.boreale.dev/collections/),
and the pages of the consoles it is for lead to it.

## Proposing one

Add `collections/<id>.json` by pull request. GitHub can do it in the browser: the button
"Write one on GitHub" at the foot of the [collections](https://bivouac.boreale.dev/collections/) opens a new
file already shaped, and offers the pull request.

```json
{
  "schema": 1,
  "id": "switch-saves",
  "title": "Looking after your saves",
  "summary": "Back them up, move them to another console and edit them with care",
  "homebrews": [
    {"id": "jksv", "why": "Keeps several backups of each game, on the card or online"},
    {"id": "checkpoint", "why": "Finds the saves by itself and sends a backup to another console"}
  ],
  "reviewed": "2026-12-30"
}
```

| Field | What it holds |
|---|---|
| `schema` | `1`. A reader skips a collection of a newer schema |
| `id` | The file's name: lowercase letters, digits and hyphens. It is the page's address. One that ends in `-first-evening` is shown before the others of its device |
| `title` | 60 characters at most, without a full stop |
| `summary` | One line of 140 characters at most: what it is for |
| `homebrews` | Two to twelve `{id, why}`, in the order to try them. `id` is a [sheet](format.md)'s; `why` is one line of 140 characters at most |
| `reviewed` | The day it was last read, `YYYY-MM-DD` |

Write it in English. Translations go in [`site/summaries/`](../site/summaries/), by the English
text, as for a sheet; they are welcome but not required.

## What gets in

A person reads each collection before it is merged, with the same rules for everyone,
Boréale's apps included.

- Only homebrews that have a sheet, and that are looked after when they are picked: one that is
  archived or no longer maintained is refused.
- One occasion, said by the title. Not "the best", and not one author's catalogue.
- Each `why` is true of what the sheet says. No promise the file does not make.
- Four to eight is the right size.

## Afterwards

The sheet of a homebrew leads to the collections that picked it.

A homebrew archived after it was picked does not break anything: its line says it is no longer
maintained, and a person replaces it when there is a better one. The run that first finds it
archived, unmaintained or gone says so in the `data-alert` issue, with the collections to look at. One whose repository is gone is
left out of the page. One [withdrawn](rules.md) by its author is taken out of the file by
`tools/withdraw.py`, and a collection left with fewer than two goes with it. A page whose
homebrews are all gone is not built.

## Checks

```sh
python3 tools/check.py                 # the format, and every id has a sheet
python3 -m unittest tests.test_picks
```

On a pull request, CI also refuses a homebrew added to a collection although the last daily run
found it archived or no longer maintained (`tools/picks.py --added`).
