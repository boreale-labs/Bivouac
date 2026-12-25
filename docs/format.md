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
| `files[].console` | `switch` or `switch2`, one entry each |
| `files[].file` | the release file's name, `*` where the version goes |
| `files[].programs` | optional: which programs of an archive to read, by path, when not all |
| `needs` | optional: what the user must have besides |
| `ours` | optional, `true`: made by Boréale |
| `reviewed` | the day a person last read it |

Versions, dates, licenses and links are not written by hand: the daily run reads them.

## `index.json`, on the `data` branch

`{schema, date, apps}`. Each of `apps` has its sheet's `id`, `name`, `summary`, `category`, `needs`, `ours` and `reviewed`, and:

| Field | Content |
|---|---|
| `repository` | `id`, `name`, `url`, `archived`, `pushed` (last push), `stars`, `license` (SPDX, `other` when GitHub finds a license it cannot name, `null` when it finds none) |
| `files[]` | one per console: |
| `.console`, `.version`, `.date`, `.prerelease`, `.page` | the newest release that has the file; a pre-release only when no other does |
| `.name`, `.url`, `.size`, `.updated` | the file, at its author's |
| `.notes` | what the author wrote of that release, as plain text: 900 characters at most, without links, pictures or blocks of code; `null` when there is nothing to show |
| `.notes_blocks[]` | the same notes, to show with their bold and code: `kind` (`text`, `title`, `point`, or `step` with its `number`) and `spans[]`, each a `text` and maybe a `style` (`strong` or `code`). The texts are plain: escape them. Empty when `notes` is `null` |
| `.versions[]` | the last five releases that have the file, newest first: `version`, `date`, `prerelease`, `page` |
| `.sha256` | computed on the file downloaded |
| `.digest_published` | GitHub publishes the same SHA-256 for it (it does for files sent since mid-2025); a different one is an error, and the file is not shown |
| `.attested` | GitHub holds a build attestation for that SHA-256; `null`: not known. Bivouac does not verify its content |
| `.status` | `up-to-date`, `may-crash` or `not-verifiable` ([the rules](rules.md#what-a-sheet-claims)) |
| `.programs[]` | `path`; `format` (`nro`, overlays included, or `nsp`, a system module); `mark` (`current`, `old`, `unknown`); `switch2` (built for the Switch 2; `null`: not known) |
| `.wanted` | the sheet's `programs` |

`report.json` is `{schema, date, sheets, problems}`: how many sheets were asked for, and those with a problem (`id`, `problem`, `shown`: whether the last facts are still in the index).

## `withdrawn.json`, on `main`

`{schema, withdrawn}`: the repositories whose author asked to be left out, each with its GitHub number (`repository`) and the `issue` that asked. `tools/withdraw.py` writes it.
