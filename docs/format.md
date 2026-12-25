# The formats

The sheets people write (`apps/`, on `main`), the list of those withdrawn, and the files the daily run writes (the `data` branch). Each carries an integer `schema`. A field can be added without changing it; a field that changes meaning raises it. A reader skips what it does not know, and treats a newer `schema` as absent.

## A sheet, `apps/<id>.json`

```json
{
  "schema": 1,
  "id": "fpslocker",
  "name": "FPSLocker",
  "summary": "Sets a game's frame rate and the screen's refresh rate",
  "category": "overlays",
  "repository": { "id": 610834223, "name": "masagrator/FPSLocker" },
  "files": [ { "console": "switch", "file": "FPSLocker.ovl" } ],
  "needs": "SaltyNX",
  "reviewed": "2026-12-25"
}
```

| Field | Content |
|---|---|
| `id` | the file's name: lowercase letters, digits, hyphens |
| `summary` | what it does, in English, 120 characters at most, no full stop, no praise |
| `category` | `controllers`, `emulators`, `files`, `games`, `launchers`, `media`, `mods`, `network`, `overlays`, `saves`, `stores`, `streaming`, `system` or `themes` |
| `repository.id` | GitHub's number for the repository (`id` in `https://api.github.com/repos/<owner>/<name>`): it survives a rename, and shows that another repository took the name |
| `files[].console` | `switch`, `switch2`, `ps4` or `ps5`, one entry each |
| `files[].kind` | on a PlayStation, what the file is: `pkg` (a package), `elf` (an ELF program), `bin` (a raw payload), `prx` (plugins, PS4 only) or `app` (a zip with an app's folder, PS5 only). Never given for a Switch |
| `files[].file` | the release file's name, `*` where the version goes |
| `files[].programs` | optional: which programs of an archive to read, by path, when not all |
| `needs` | optional: what the user must have besides |
| `ours` | optional, `true`: made by Boréale |
| `reviewed` | the day a person last read it |

These are optional too. A person writes them from the project's own repository, and leaves out what it does not say:

| Field | Content |
|---|---|
| `files[].firmware` | `{min, max, source}`, one at least: the console's system versions its author says it works with, and `source`, the author's own sentence, word for word, 200 characters at most. `source` comes alone when the sentence gives no range (“tested on”) |
| `know` | what to know before using it, 200 characters at most: a limit, a warning, a condition |
| `features` | two to five things it does, 100 characters each at most, no full stop |
| `controls` | up to eight `{press, does}`: the buttons its author documents |
| `docs` | the address of its manual, an `https` one the repository gives |
| `goes_with` | the ids of the sheets it needs or works with |
| `replaced_by` | `{name, url}`: the project its author names as its successor |
| `shots` | up to four captures, by their path in the repository ([the rules](rules.md#pictures)) |
| `logo` | a picture's path in the repository, when the program carries no icon of its own; `false`: draw Bivouac's tile |

`summary`, `needs`, `know`, `features` and what each control does are translated in `site/summaries/`.

Versions, dates, licenses and what follows are not written by hand: the daily run reads them.

## `index.json`, on the `data` branch

`{schema, date, apps}`. Each of `apps` has its sheet's `id`, `name`, `summary`, `category`, `needs`, `ours`, `know`, `features`, `controls`, `docs`, `goes_with`, `replaced_by` and `reviewed`, and:

| Field | Content |
|---|---|
| `repository` | `id`, `name`, `url`, `archived`, `pushed` (last push), `stars`, `license` (SPDX, `other` when GitHub finds a license it cannot name, `null` when it finds none) |
| `files[]` | one per console: |
| `.kind` | the sheet's, checked in the file; `null` for a Switch |
| `.console`, `.version`, `.date`, `.prerelease`, `.page` | the newest release that has the file; a pre-release only when no other does |
| `.firmware` | the sheet's, or `null` |
| `.name`, `.url`, `.size`, `.updated` | the file, at its author's |
| `.notes` | what the author wrote of that release, as plain text: 900 characters at most, without links, pictures or blocks of code; `null` when there is nothing to show |
| `.notes_blocks[]` | the same notes, to show with their bold and code: `kind` (`text`, `title`, `point`, or `step` with its `number`) and `spans[]`, each a `text` and maybe a `style` (`strong` or `code`). The texts are plain: escape them. Empty when `notes` is `null` |
| `.versions[]` | the last five releases that have the file, newest first: `version`, `date`, `prerelease`, `page` |
| `.sha256` | computed on the file downloaded; GitHub's own when `.opened` is `false` |
| `.opened` | on a PlayStation: `false` for a file over 400 MB, which is not downloaded |
| `.digest_published` | GitHub publishes the same SHA-256 for it (it does for files sent since mid-2025); a different one is an error, and the file is not shown |
| `.attested` | GitHub holds a build attestation for that SHA-256; `null`: not known. Bivouac does not verify its content |
| `.status` | `up-to-date`, `may-crash` or `not-verifiable` ([the rules](rules.md#what-a-sheet-claims)); `null` on a PlayStation, where no such mark exists |
| `.programs[]` | `path`; `format` (`nro`, overlays included, or `nsp`, a system module); `mark` (`current`, `old`, `unknown`); `switch2` (built for the Switch 2; `null`: not known) |
| `.wanted` | the sheet's `programs` |
| `.reader` | the version of the reading: a file read by another one is opened again |
| `.inside` | what the file holds, read for the Switch and the Switch 2: |
| `..said` | the `name`, `author` and `version` the program gives itself, or `null` |
| `..languages` | the languages of the texts it carries; empty when none was recognised, which does not mean English only |
| `..access` | what its code can reach on the console: `network`, `nearby`, `accounts`, `titles`, `programs`, `clocks`, `power`, `controllers`, `usb`, `capture`, `activity`, `brightness`, `nfc`. Found by the names of the system's services, in a module's list or in the instructions. It says that the code is there, not when it runs; one that builds a name in another way is missed |
| `..everything` | a system module asks for every service |
| `..modules[]` | the system modules: `id` (their number), `path`, `kernel` (the oldest accepted, or `null`), `boot` (starts with the console) |
| `..places[]` | where the archive's files go on the SD card: `path`, `files`, `size` |
| `..files`, `..unpacked` | how many files, and their size once unpacked |
| `life` | the repository's life, absent when GitHub never gave it: `created`, `forks`, `people` (accounts with a commit; `null`: not said), `commits_year`, `issues` (open, `null` when closed to all), `discussions`, `languages[]` (`name`, `share`), `origin` (the repository it was forked from), `downloads`, and `releases[]`, oldest first: `version`, `date`, `prerelease`, `downloads` (of the files the sheet names; `null` when it has none) |
| `pictures` | absent without any: `icon` (`file`, its `source` in the repository or `null` for the program's own, `hue` in degrees of OKLCH or `null` for a grey one) and `shots[]` (`file`, `small`, `source`, `width`, `height`). The files are in `pictures/`, on the same branch |

`history.json` is `{schema, weeks}`: one point a week, `{date, apps}`, each homebrew's `downloads` and `stars` that day. GitHub only gives today's.

`report.json` is `{schema, date, sheets, problems}`: how many sheets were asked for, and those with a problem (`id`, `problem`, `shown`: whether the last facts are still in the index).

## `withdrawn.json`, on `main`

`{schema, withdrawn}`: the repositories whose author asked to be left out, each with its GitHub number (`repository`) and the `issue` that asked. `tools/withdraw.py` writes it.
