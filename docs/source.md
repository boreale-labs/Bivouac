# The open format of a source

How an app reads homebrew from Bivouac, and how anyone publishes a source the same apps can read. Version 1. A source is a folder of JSON files on any static host that serves `https`: no program runs there.

- Bivouac's own: `https://bivouac.boreale.dev/api/1/source.json`. The first address, `https://boreale-labs.github.io/Bivouac/`, redirects there: follow redirects, to `https` only.
- An example to copy: [`examples/source/`](../examples/source).
- JSON Schemas: [`source.json`](../site/api/source.json), [`list.json`](../site/api/list.json), [`homebrew.json`](../site/api/homebrew.json), served under `api/1/schema/`.
- The validator: `python3 tools/source.py check <address of a source.json>`.

## The files

| File | Content | Bivouac's, gzipped |
|---|---|---|
| `source.json` | who publishes, and where the rest is. **Its address is the address of the source** | 0.6 KB |
| `apps-<console>.json` | one line for each homebrew of that console | 6 KB for 48 |
| `app/<id>.json` | all that is known of one | 1 to 3 KB |
| `text/<language>/…` | the translations of the two above: a console's summaries, and the texts of its homebrew | 2 to 70 KB |

Only the name of `source.json` is known in advance. It gives the paths of the others, relative to itself: a reader never makes one up.

### `source.json`

```json
{
 "schema": 1,
 "id": "org.example.homebrew",
 "name": "Example source",
 "about": "Two made-up homebrew, to copy from",
 "home": "https://homebrew.example.org/",
 "updated": "2026-12-25",
 "lists": [ { "console": "switch", "file": "apps-switch.json", "count": 2, "size": 627, "sha256": "ca2c…" } ],
 "sheets": "app/{id}.json",
 "languages": ["fr"],
 "texts": "text/{language}/{file}",
 "sheet_texts": "text/{language}/sheets-{console}.json"
}
```

| Field | Content |
|---|---|
| `id` | a name the publisher owns, reversed. It tells sources apart; it proves nothing, the address does |
| `name`, `about`, `home` | what the app shows when the source is added |
| `rules`, `contact` | optional addresses: what gets in, and where to write |
| `updated` | the day it was last made |
| `lists[]` | a list for each `console` (`switch`, `switch2`, `n3ds`, `nds`, `wiiu`, `wii`, `gamecube`, `ps2`, `ps3`, `ps4`, `ps5`, `psp`, `vita`, `xbox`, `xbox360`, `xboxone`, `webos`, `tizen`, `deck` for the plugins of the Steam Deck, others later), with its number of homebrew, its size and its SHA-256 |
| `sheets` | the path of a homebrew, `{id}` replaced |
| `languages`, `texts` | optional: the translations there are, and their path; `{file}` is the path of the file translated |
| `sheet_texts` | optional: the path of the texts of every homebrew of a console, `{language}` and `{console}` replaced |
| `pictures` | optional: where the pictures' paths start: a folder from this file, or the whole `https` address of one on another host; its own folder when absent |
| `moved` | optional: the new address of this `source.json`. An app offers the change, it does not make it alone |

### A list, `apps-<console>.json`

`{schema, console, apps}`. Each line has `id`, `rev`, `name`, `summary`, `version` and `installs`, and, when known, `category`, `author`, `icon`, `level` and `grade` (1 to 5, 0 when not rated yet: [the scale](quality.md)), `deep` (why it asks for care, from what it does: [the list](quality.md#what-asks-for-care)), `risk` (the gravest one's kind), `unlocks`, `upkeep`, `replaced_by` (an id of the same source, never a mere alternative), `date`, `status`, `firmware` (`{min, max}`), `size` and `sha256` (of the file to download).

- `rev`, the first 16 digits of the SHA-256 of the homebrew's own file, says whether that file is to be read again.
- `sha256` says whether an installed homebrew has an update: compare it with the one kept at the install, never the versions, which authors write as they like.
- `installs` is `true` when an app can install the file by itself.

### A homebrew, `app/<id>.json`

Required: `schema`, `id`, `name`, `summary` (English, 120 characters at most) and `files[]`, one for each console. Everything else is optional, and a field that is absent or `null` means **not known**, never "no".

| Field of `files[]` | Content |
|---|---|
| `console`, `version` | required |
| `page` | the author's page of that version |
| `name`, `url`, `size`, `sha256` | the file, all four or none. With none, the app shows the homebrew and opens `page` |
| `date`, `firmware` | the day it was released, the console's system versions it is for |
| `install` | where it goes on the SD card, below. Absent or `null`: the app does not install it, it opens `page` |

`install` is one of:

- `{"how": "file", "to": "switch/paper-lamp.nro"}`: the file, put there.
- `{"how": "archive", "from": "Lamp-1.2/", "to": "", "take": ["config/", "switch/"]}`: a zip or a 7z. What is under `from` goes under `to` (both `""` by default: the root), only what `take` names when it is there. A path written `./switch/…` in the archive is `switch/…`.

Every path is relative to the card's root, without `..`, a drive or a backslash. A later `how` is to be treated as `null`.

| Other fields | Content |
|---|---|
| `risks[]` | `kind` (`brick`, `security`, `crash`), `what` can happen, how to `protect` oneself, and the proof (`quote`, `source`, `date`). An empty list: somebody looked and found none. Absent: nobody looked |
| `links` | other homebrew, an object of lists: `needs`, `works_with`, `conflicts`, `replacements`, `replaces`, `similar`, `versions` (the same project on another console), `forks` and `fork_of` (with what the fork `adds`)… Each link has the `id` of a homebrew of the same source, or a `name` and maybe a `url`. In `needs`, `{"any": […]}` means that one of them is enough |
| `owner` | who publishes it: `login` |
| `closed` | `true` when its source code is not public |
| `unlocks` | `true` when it unlocks the console, starts it another way or works before its system does. Say so before the download: a mistake can stop the console from starting, and its maker can ban it. Bivouac gives these files no `install` |
| `deep[]` | why it asks for care, worked out from what it does and the same for every homebrew: `start`, `firmware`, `hardware`, `system` ([the list](quality.md#what-asks-for-care)). An open list. Absent: not worked out. Empty: no sign found, which promises nothing |
| `warns` | what it may fetch, read or hold that belongs to others, a list of kinds ([the format](format.md)). Say so before the download; a kind you do not know still asks for care. Bivouac gives these files no `install` |
| `repository` | `host` (`github.com` when absent), `id` (the host's own number), `name`, `url`. The pair (`host`, `id`) recognises a project across two sources |
| `pictures` | `icon` and `shots[]`, with their `file` and, for a capture, a `small` one, `width` and `height`. A capture may also say who made it (`by`: `author`, or the id of whoever did), the `page` to credit, the `version` it shows, the day it was `taken` and whether a stable version came since (`behind`), each `null` when not known; `elsewhere` is a page where the author shows others. A reader ignores a `by` it does not know |
| `category`, `needs`, `know`, `features`, `controls`, `quality`, `upkeep`… | as in Bivouac's index: [the formats](format.md) |

Bivouac's files are its [`index.json`](format.md), cut in pieces, less what moves every day: `stats.json` beside them has the stars, the downloads and [the popularity](popularity.md) (`points`, `recent`, `rising`).

### The translations

`texts` gives the path of a list's translations: `text/<language>/apps-<console>.json` is `{schema, summaries}`, each summary by its homebrew's id.

`sheet_texts` gives the path of the texts of a console's homebrew, all in one file: `text/<language>/sheets-<console>.json` is `{schema, texts}`, each translation by its English text, written once however many homebrew say it. A homebrew of two consoles has its texts in both files. Read it when a first homebrew of that console is opened, and keep it as long as the list's `sha256` does not move.

A source without `sheet_texts` has a file for each homebrew instead, at the path `texts` gives for the homebrew's own file: `text/<language>/app/<id>.json`, `{schema, texts}` too. A reader that finds `sheet_texts` does not ask for these. Bivouac has `sheet_texts` and no such file: an app from before it shows Bivouac's homebrew in English.

What is missing is shown in English, and so is a file that is not there.

## Reading it cheaply

1. Ask for `source.json`, with `If-None-Match` and the last `ETag`. Once a day is enough, when a person asks, and when a file is not the one described: its author may have just replaced it, and Bivouac looks for new releases [several times an hour](interoperability.md).
2. When the `sha256` of the console's list moved, load that list, and its texts in the person's language.
3. Load `app/<id>.json` when its page is opened, and again only when its `rev` moved. Its texts are in the console's file (`sheet_texts`), to load once for all its homebrew.

A day without news costs a console one request and an answer without content. There is no file of differences: `rev` does that work.

A reader refuses a `source.json` over 64 KiB, a list or a file of texts over 4 MiB and a homebrew over 256 KiB.

## Trust

**Whoever publishes a source answers for it.** Bivouac answers for its own: a person accepted each homebrew, by [public rules](rules.md). Nobody at Bivouac looks at another source.

An app that reads sources:

- **starts with Bivouac only.** A person adds another one by its address, after reading its name, its host, and that Bivouac does not check it. A source is never added by another source, a link or a message without that question.
- **always says where a homebrew comes from** when it is not the default source, in the list, on its page and before the install.
- **knows a source by its address, not by its `id`.** Another address that says `dev.boreale.bivouac` is another source. It never updates what a first one installed: an update comes from the source of the install, or the person chooses.
- **checks the SHA-256 and the size of every file before writing anything**, and has no button to go on without. A different file may be a newer version published since the last reading: say so, and read the source again.
- **shows the risks before the download**, whatever the source, calmly: a documented risk is information its author gave, not a fault. To ask for a confirmation, or to mark a homebrew in a list, use `deep` and not `risk`: `deep` is worked out the same way for all, when a risk exists only where somebody wrote it down. When `risks` is absent, it says that nobody looked, not that there are none.
- **shows what will be written outside `switch/`** and asks; keeps a file of `config/` that the person already has; removes only what it wrote.
- treats every text as plain text and every address as `https` or nothing.

### What is not signed, and why

`https` proves that the files come from the source's host, and the SHA-256 that a download is the one the source described, even from a mirror. A signature would add one thing: protection against someone who takes over the host or the account that publishes. It would take a key kept away from both. Bivouac is made every day by a workflow of the same account, so its key would be there too: a signature would promise what it does not do. The day a source signs with a key kept elsewhere, a field can be added without changing the schema.

## Publishing a source

Take [`tools/source.py`](../tools/source.py), one file without dependency (Python 3.12), and copy [`examples/source/`](../examples/source).

1. In `source.json`, write `id`, `name`, `about` and `home`.
2. Write one `app/<id>.json` for each homebrew. `size` and `sha256` can be left out.
3. `python3 source.py make my-source --read` downloads the files to fill these two, writes the lists, completes `source.json` and checks the whole.
4. Put the folder on a host that serves `https`: GitHub Pages, any web server. A web app also needs `Access-Control-Allow-Origin: *`, which GitHub Pages sends.
5. `python3 source.py check https://homebrew.example.org/source.json` reads it as an app would.

Give the address of your `source.json`. Keep the ids: an app knows an installed homebrew by them.

## Evolution

- Each file has its integer `schema`, 1 today. A field, a console, a `kind`, a `how`, a category or a list of `links` can be added without changing it: a reader skips what it does not know, and never fails on it.
- A field that is removed, required anew or changes meaning raises `schema`, and the new files get another folder (`api/2/`). `api/1/` stays published as long as apps read it.
- A reader treats a newer `schema` as absent, keeps what it had, and never writes over it.

## Where it comes from

Written after looking at [F-Droid's index](https://f-droid.org/docs/All_our_APIs/) (a small entry file that names the rest), [libget's repositories](https://github.com/fortheusers/libget/wiki/Overview-&-Glossary) (a static folder anyone can host) and [Flatpak's](https://docs.flatpak.org/en/latest/hosting-a-repository.html) (one address to add). Nothing is taken from their catalogues.
