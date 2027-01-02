# The formats

The sheets people write (`apps/`, on `main`), the list of those withdrawn, and the files the daily run and `watch` write (the `data` branch). Each carries an integer `schema`. A field can be added without changing it; a field that changes meaning raises it. A reader skips what it does not know, and treats a newer `schema` as absent.

An app that shows or installs homebrew reads the same facts cut in small files, in a format others can publish too: [the open format](source.md).

## A sheet, `apps/<family>/<console>/<id>.json`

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
| `files[].console` | `switch`, `switch2`, `n3ds` (Nintendo 3DS), `nds` (Nintendo DS), `wiiu`, `wii`, `gamecube`, `ps2`, `ps3`, `ps4`, `ps5`, `psp`, `vita` (the PS Vita and the PS TV), `xbox` (the first Xbox), `xbox360`, `xboxone` (the Xbox One and the Xbox Series), `webos` (LG), `tizen` (Samsung) or `deck` (the Steam Deck: a plugin of Decky Loader), one entry each |
| `files[].kind` | on a 3DS, what the file is, alone or in a zip or a 7z: `cia` (a title to install), `3dsx` (for the Homebrew Launcher), `3gx` (a plugin of Luma3DS) or `firm` (what starts before the system). On a DS, `nds`. On a Wii U, `wuhb` (a bundle, with its icon) or `rpx` (a program), `hbl` (an ELF program, for the older Homebrew Launcher), `wps` or `wms` (a plugin or a module of Aroma) or `wup` (a title to install); on a Wii, `dol` (a program for the Homebrew Channel, a DOL or an ELF) or `wad` (a title to install); alone or in a zip or a 7z. On a GameCube, `cube` (a program, a DOL or an ELF), `gci` (a file for a memory card, which holds a program in a saved game's place) or `iso` (a disc image), alone or in a zip or a 7z, or `data`. On a PS2, `ee` (a program, an ELF for its processor) or `iso` (a disc image that names its program in SYSTEM.CNF), alone or in a zip or a 7z, or `data` (files a program or the console reads). On a PSP, `pbp` (an app, the file EBOOT.PBP) or `prx` (a plugin), alone or in a zip or a 7z, or `data` (what a game or the system reads: a saved game, a changed file, a part of a custom firmware). On a PS3, `pkg` (a package), `self` (a program), `sprx` (a plugin of a custom firmware) or `app` (an app's folder), alone or in a zip or a 7z, `bin` (a raw payload) or `data`. On a PS4 or a PS5, what the file is: `pkg` (a package), `elf` (an ELF program, alone or in a zip), `bin` (a raw payload), `prx` (plugins, PS4 only) or `app` (a zip with an app's folder, PS5 only). On a PS Vita, `vpk` (an app, alone or in a zip), `app` (a zip with an app's folder), `skprx` (a plugin of the system's kernel) or `suprx` (a plugin of an app), alone or in a zip; one with both kinds is `skprx`. On the first Xbox, `xbe` (a program), `iso` (a disc's image), `flash` (what is written to a chip) or `data`; on an Xbox 360, `xex` (a program), `plugin` (one that others load), `stfs` (a container the console installs), `xenon` (an ELF program for XeLL), `flash` or `data`; on an Xbox One or a Series, `msix` (an app or a bundle of them: `.msix`, `.appx`, `.msixbundle` or `.appxbundle`), `exe` (a program) or `data`; alone or in a zip or a 7z. On a television, `ipk` (webOS), `wgt` or `tpk` (Tizen: a web app, or a native one). Never given for a Switch |
| `files[].file` | the release file's name, `*` where the version goes. Left out for a plugin that only Decky's store builds (`store`) |
| `files[].programs` | optional: which programs of an archive to read, by path, when not all |
| `needs` | optional: what the user must have besides |
| `root` | a plugin of the Steam Deck only, `true` when its `plugin.json` asks for administrator rights |
| `store` | a plugin of the Steam Deck only, `true` when Decky's store has it |
| `ours` | optional, `true`: made by Boréale |
| `unlocks` | `true` on what unlocks a console, starts it another way or works before its system does ([the rule](rules.md#what-unlocks-a-console)): the sheet warns before the download, and no app installs the file. Asked for by the purposes `bootloader`, `custom-firmware`, `exploit-launcher` and `homebrew-enabler` |
| `warns` | what its sheet warns of before the download, a list ([what each says](rules.md#what-a-sheet-warns-of)): `game`, `copies`, `emulates`, `fetches`, `firmware`, `keys`, `borrowed`, `others`, `discs`, `sources`, `channels`. The words are the site's, in every language, and no app installs the file. A companion and a project of the lab can have it too |
| `reviewed` | the day a person last read it |
| `gone` | the day its repository was seen to be gone, when a person has confirmed it: the sheet stays, the homebrew is archived, and no check fails for it. Absent otherwise. |
| `copy` | on a `gone` sheet, the `owner/name` of a copy of its repository that someone else keeps, when a person has matched it (a GitHub fork, or one that holds its author's commits). |

These are optional too. A person writes them from the project's own repository, and leaves out what it does not say:

| Field | Content |
|---|---|
| `files[].firmware` | `{min, max, source}`, one at least: the console's system versions its author says it works with, and `source`, the author's own sentence, word for word, 200 characters at most. `source` comes alone when the sentence gives no range (“tested on”). For a television, the version of webOS or Tizen |
| `files[].model` | `{name, how, source}`, on a console with several models when the author or the code sets one apart: `name` is one of them (`one` or `series` for an Xbox One or Series), `how` is `only` (the author asks for it, says the others are not supported, or the file cannot run on them) or `made` (meant for it, with nothing promised on the others), and `source` the sentence or the line of code that says so, word for word, 200 characters at most. Left out without such proof, as when an author wrote “Xbox One” before the Series existed |
| `files[].install` | where the file goes on the SD card, as its author's manual says ([the open format](source.md#a-homebrew-appidjson)). Only for a Switch, and only when the file does not say it: an archive without a `switch/` or `atmosphere/` folder, or shared by two consoles. `from` may have a `*`, for a folder named after the version (`Lamp-*/`) |
| `know` | what to know before using it, 200 characters at most: a limit, a warning, a condition |
| `features` | two to five things it does, 100 characters each at most, no full stop |
| `controls` | up to eight `{press, does}`: the buttons its author documents |
| `docs` | the address of its manual, on GitHub (`https://github.com/…`): the site links nothing else |
| `purposes` | one or more codes from the list in `tools/sheets.py` (`PURPOSES`): what one uses it for. Two homebrews with a purpose in common are [similar](relations.md#similar) |
| `relations[]` | what its author says of another homebrew: `kind`, `to`, the `quote`, word for word, its `source`, and for a fork what it `adds` ([the relations](relations.md)) |
| `authors[]` | `{login, quote, source}`: a GitHub account the project names as an author, beside the one that owns the repository |
| `threads[]` | one to three forum threads about it ([the rule](rules.md#forum-threads)), best first: `url`, as the forum writes it; `title`, the thread's own, word for word; `kind`, `author` (opened by who makes the homebrew) or `discussion` (by someone else); `read`, the day it was last opened. And its proof, one at least: `source`, the line of the repository's own page that names the thread, at a commit; or `by`, for `author` only, the forum account that opened it, the same name as the repository's owner or one of `authors` |
| `shots` | up to four captures ([the rules](rules.md#pictures)): each a path in the repository, or `{path, version}` when the picture shows its version. `{url, version}` for one the README shows from GitHub's attachments or Imgur; it is left out once the README no longer has that address |
| `shots_elsewhere` | the address of a page of its repository where the author shows pictures, when Bivouac does not take them (personal data in them, a video) |
| `logo` | a picture's path in the repository, when the program carries no icon of its own; `false`: draw Bivouac's stand-in. A toolkit's default icon (devkitPro, libnx, PSL1GHT, BlocksDS, Visual Studio) is not published: the stand-in takes its place |
| `touches` | what was looked for and found in its source code, at the commit `read`: `changes[]`, each a `what` and `where` (`path#L12`), empty when nothing was found and absent when it has not been looked for, or when what was found is not sure; `listens`, `how` it is reachable from the network (`no`, `guarded` by a password or a pairing, or `open`) and `where`. `what` is one of `system`, `titles`, `shortcut`, `accounts`, `saves`, `settings`, `home`, `modules`, `services`, `memory` and `clocks` ([the scale](quality.md#what-it-changes-on-the-console)) |
| `risks[]` | a documented risk ([the scale](quality.md#what-asks-for-care)): its `kind` (`brick`, `crash` or `security`), `what` can happen and how to `protect` oneself (130 characters each at most, no full stop), the `quote` it rests on, word for word, its `source` and `date`, and the `system` versions concerned (`{min, max}`) when it is not all |

`summary`, `needs`, `know`, `features`, what each control does, what a fork `adds` and a risk's `what` and `protect` are translated in `site/summaries/`.

Versions, dates, licenses and what follows are not written by hand: the daily run reads them, and `watch` a new release between two of them ([when](#between-two-daily-runs)).

### Its folder

`apps/<family>/<console>/<range>/<id>.json`, such as `apps/nintendo/switch/i-o/lamp.json`.

| Family | Consoles |
|---|---|
| `nintendo` | `switch`, `switch2`, `n3ds`, `nds`, `wiiu`, `wii`, `gamecube` |
| `playstation` | `ps2`, `ps3`, `ps4`, `ps5`, `psp`, `vita` |
| `microsoft` | `xbox`, `xbox360`, `xboxone` |
| `lg` | `webos` |
| `samsung` | `tizen` |
| `valve` | `deck` |

A homebrew has one sheet, even for several consoles or two families: it goes in the folder of **the first console of its `files`**, and the site lists it under each of them. Adding a console after the first does not move it. An `id` is used once, whatever the folder: it makes the page's address, which does not depend on where the sheet is.

**Then the range of its first character.** GitHub lists the first 1,000 files of a folder and hides the others, so on every console a sheet goes one folder deeper, in the range that holds the first character of its `id`: `0-c` (digits come first), `d-h`, `i-o`, `p-r`, `s-u` or `v-z`. So `apps/nintendo/switch/i-o/lamp.json` and `apps/playstation/vita/0-c/3d-lamp.json`. The ranges are the same for every console, a new one included, and do not change as the catalogue grows: a sheet does not move. `tools/check.py` warns from 900 sheets in one folder and refuses more than 1,000: a range is then cut in `RANGES` of `tools/sheets.py`, for every console.

`tools/check.py` refuses a sheet in another folder, and `tools/check.py --move` puts each one in its place. One more family is a line in `FAMILIES` of `tools/sheets.py`.

## A companion, `companions/<id>.json`, and a project of the lab, `lab/<id>.json`

[What stands beside the catalogue](rules.md#beside-the-catalogue). Both have `schema`, `id`, `name`, `summary`, `repository` and `reviewed`, as a sheet does, and `know` if something must be known first. An id is its file's name. A repository has one sheet, in one place.

| Field | In | Content |
|---|---|---|
| `category` | both | what it is for, one of [the catalogue's categories](#a-sheet-appsfamilyconsoleidjson); without it, the page finds it by its device only |
| `serves` | companion | the consoles it is for, the main one first; never `deck`, whose plugins are homebrews |
| `files[]` | companion | where it runs (`runs_on`: `windows`, `macos`, `linux`, `android`, `ios`, `web` or `board`) and the name of the published file, `*` allowed (`file`); without `file`, the page only leads to the project |
| `needs` | companion | what it needs besides, in 120 characters |
| `features` | companion | up to five things it does |
| `docs` | companion | its manual, on GitHub |
| `page` | companion | its ready-made web page, on the GitHub Pages of the repository's owner (`https://<owner>.github.io/…`) |
| `goes_with` | companion | the ids of the homebrews it works with; their sheets then name it |
| `consoles` | lab | the consoles it is meant for |
| `works`, `missing` | lab | what works and what is missing, up to five lines each; `missing` is required |
| `quote`, `source` | lab | the author's own words on how far it is, 200 characters at most, and their address on GitHub |

## `index.json`, on the `data` branch

`{schema, date, apps, archived}`. `date` is the day every repository was last looked at ([what a run reads](#what-a-run-reads)); a homebrew's own `read` is the day it was last read in full. Each of `apps` has its sheet's `id`, `name`, `summary`, `category`, `needs`, `ours`, `unlocks`, `warns`, `know`, `features`, `controls`, `docs`, `purposes`, `authors`, `threads` and `reviewed`, and:

| Field | Content |
|---|---|
| `owner` | `id`, `login` and `kind` (`person` or `organisation`) of the account that owns the repository; its number survives a rename |
| `upkeep` | `state`: `active`, `finished` (quiet, and nobody waits), `unmaintained`, `archived` or `unknown`; `crashes`: a file may crash on the current system |
| `links` | the relations, worked out both ways ([the lists](relations.md#in-the-index)). A list with nothing in it is absent; skip a list, a `kind` or a `how` you do not know |
| `read` | the day the homebrew was last read in full: never more than a week ago. Absent before 26 December 2026 |
| `repository` | `id`, `name`, `url`, `archived`, `pushed` (last push), `stars` (those three are the day's), `license` (SPDX, `other` when GitHub finds a license it cannot name, `null` when it finds none) |
| `files[]` | one per console: |
| `.kind` | the sheet's, checked in the file; `null` for a Switch |
| `.console`, `.version`, `.date`, `.prerelease`, `.page` | the newest release that has the file; a pre-release only when no other does |
| `.firmware` | the sheet's, or `null` |
| `.model` | the sheet's; absent when it has none |
| `.install` | the sheet's, or `null`; the open format works it out when it can |
| `.name`, `.url`, `.size`, `.updated` | the file, at its author's |
| `.notes` | what the author wrote of that release, as plain text: 900 characters at most, without links, pictures or blocks of code; `null` when there is nothing to show |
| `.described` | the author wrote something of that release, even when `notes` has nothing to show |
| `.notes_blocks[]` | the same notes, to show with their bold and code: `kind` (`text`, `title`, `point`, or `step` with its `number`) and `spans[]`, each a `text` and maybe a `style` (`strong` or `code`). The texts are plain: escape them. Empty when `notes` is `null` |
| `.versions[]` | the last five releases that have the file, newest first: `version`, `date`, `prerelease`, `page` |
| `.sha256` | computed on the file downloaded; GitHub's own when `.opened` is `false` |
| `.opened` | `false` for a file over 400 MB, which is not downloaded: nothing is said of what it holds. On a Switch, only there when `false` |
| `.digest_published` | GitHub publishes the same SHA-256 for it (it does for files sent since mid-2025); a different one is an error, and the file is not shown |
| `.by_workflow` | whether GitHub Actions uploaded it to the release; `null`: not known |
| `.attested` | GitHub holds a build attestation (SLSA provenance) for that SHA-256, and Bivouac verified it with `gh attestation verify`: its signature, the SHA-256, the repository it was built from, and that GitHub's own machines ran the build. The attestation GitHub makes of an immutable release is not one. `null`: not known, or one that could not be verified |
| `.provenance` | only with `.attested`: `commit`, the code the file was built from, and `run`, the address of the workflow run that built it. Missing from a file read before 30 December 2026, until it is read again. It says where the file comes from, not that it is safe |
| `.status` | `up-to-date`, `may-crash` or `not-verifiable` ([the rules](rules.md#what-a-sheet-claims)); `null` on every other device, where no such mark exists |
| `.programs[]` | `path`; `format` (`nro`, overlays included, or `nsp`, a system module); `mark` (`current`, `old`, `unknown`); `switch2` (built for the Switch 2; `null`: not known); `size` and `sha256`, the program's own even inside an archive; `said`, the `name`, `author` and `version` it gives itself (`null`: none). |
| `.known_by[]` | Wii, Wii U, 3DS and PSP: what tells the file's programs on a visitor's own card. `path`; `kind`, as above; `size` and `sha256`, the program's own; `said`, the `name`, `author` and `version` it gives itself (`null`: none), a version only where the author writes one; `title`, the number a 3DS title is installed under, or `null`. Missing from a file read before 27 December 2026, until it is opened again, and from one that is not opened |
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
| `life` | the repository's life, absent when GitHub never gave it. Two hundred are read in one run, those read the longest ago first, and none twice in three days, so it may be a few days old: `read` is the day (absent before 25 December 2026). Then `created`, `forks`, `people` (accounts with a commit; `null`: not said), `commits_year`, `issues` (open, `null` when closed to all), `discussions`, `answered` (of the last issues others opened, over a month old: how many were `asked`, and `given` an answer or closed; `null`: not said), `languages[]` (`name`, `share`), `origin` (the repository it was forked from), `downloads`, and `releases[]` (the downloads of the last twenty are read every day), oldest first: `version`, `date`, `prerelease`, `downloads` (of the files the sheet names; `null` when it has none) |
| `popularity` | how followed it is ([how it is worked out](popularity.md)): `points`; `share`, the part of the project's downloads that is for the devices listed here; `recent`, the new stars of the last 28 days (`null`: not known); `rising`, 0 when it does not. Then what `recent` rests on, absent when GitHub was never asked: the day it was `read`, the `stars` that day, and the new ones of each of the 28 `days` before it, the oldest first |
| `quality` | the [quality scale](quality.md): its `grade` (1 to 5, the share of the points followed; 0 when not rated yet), its `level` (`valley`, `trail`, `ridge` or `summit`, a word for the grade, kept for those who read it) and `rules[]`, in the order to show: `id`, its `weight` in points (0 does not count), a `level` kept from before the points, `area` (`security`, `compatibility`, `upkeep` or `openness`), `status` (`met`, `missing`, `exempt` or `unknown`), and maybe a `value`, a `source` and a `date` |
| `touches` | the sheet's, each change with the address of its proof (`source`), and `reach`: `storage`, `data`, `running` or `files`, the furthest it goes. Absent when nobody has looked |
| `risks[]` | the sheet's, the gravest first, and the one read in a file that may crash (`read` is `true`). Show them before any download, whatever the grade, and count them against nobody; empty when none is documented |
| `deep[]` | why it asks for care, from what it does: `start`, `firmware`, `hardware` or `system` ([the scale](quality.md#what-asks-for-care)); empty when no sign was found, which promises nothing |
| `games[]` | the games it was made for, absent without any: `name`, `kind` (`engine`, `remake`, `mods` or `tool`), `game` (a Wikidata item, or a store and its id), `url`, its page in [Atlas](https://atlas.boreale.dev/), and, when Atlas has them, `cover` (the picture's address at IGDB or Steam, drawn through [wsrv.nl](https://wsrv.nl/), never copied) and `year`. Atlas's own list, written by hand with the author's words, read by each run; when it does not answer, the last one stays |
| `pictures` | absent without any: `icon` (`file`, its `source` in the repository or `null` for the program's own, `hue` in degrees of OKLCH or `null` for a grey one), `shots[]` and maybe `elsewhere`, the page where the author shows others. The files are in `pictures/`, on the same branch, and their paths start from its root |
| `pictures.shots[]` | four at most, those of the current version first |
| `.file`, `.small` | the capture, WebP: 1120 pixels wide at most, and 640 for a phone or a console (40 KB at most). The same file when the original is no wider |
| `.width`, `.height` | of `file`, to keep its place before it loads |
| `.by` | `author`, or `bivouac` for one Bivouac made from the program's PC version. More may come: a reader ignores a value it does not know |
| `.source`, `.page` | where it is in the author's repository, or its address in the README (`null` for Bivouac's own), and the page to credit |
| `.version`, `.taken` | the version it shows and the day it was made or last changed; `null`: not known |
| `.behind` | whether a stable version came since. By the version when it is known; failing that by the date, more than 30 days before the last stable release. `null`: not known |

`history.json` is what no source gives, kept from one run to the next:

| Field | Meaning |
|---|---|
| `weeks[]` | one point a week, `{date, apps}`: each homebrew's `downloads` and `stars` that day. GitHub only gives today's |
| `at` | when the last run was, to the second (UTC) |
| `changes[]` | the journal: what changed in the index, the latest first, for a year (absent before 25 December 2026). `at` is the run that saw it, `id` the homebrew, and `kind`: |
| `.arrived` | it came into the index |
| `.risk` | a risk was documented (`risk` its kind, `date` the day in its sheet), or read in its file (`read` is `true`) |
| `.cleared` | a risk is no longer there (`risk`) |
| `.left`, `.back` | nobody looks after it any more (`state`: `archived` or `unmaintained`); someone does again |
| `.level` | its grade moved, `from` one level word `to` another, with `grades` (`[before, after]`), for the `rules` it began or ceased to follow |
| `companions[]`, `lab[]` | [what stands beside the catalogue](#a-companion-companionsidjson-and-a-project-of-the-lab-labidjson): the sheet's fields, `repository` with its `url`, `license`, `stars`, `pushed` and `archived`; a companion's `files[]` with the published file (`name`, `url`, `version`, `date`, `size`, `sha256`) when there is one, a lab project's last stable version in `released`. Bivouac does not open these files |
| `scale` | the version of the [quality grade](quality.md) that gave the grades |

The journal tells what happened to a homebrew, not to us: a grade that moves because an answer was unknown, or because the way it is given changed (`SCALE` in `tools/quality.py`, raised with any rule), is not in it, nor is a risk only worded again. What is undone the same day is forgotten. A homebrew that leaves the index leaves the journal.

`archived` lists the homebrews whose repository is gone, renamed or taken by another: `id`, `name`, `summary`, `category`, `purposes`, `consoles`, `repository` (`name`, `url`), `reason` (`gone`, `renamed`, `taken`), `since` (the day it was seen) and, when known, the last `version`, the day it was `released` and `kept`, what `apps` last held of it: its page goes on showing what it does, its captures, the notes and fingerprints of its last files, with no download. `archives` (`name`, `url`) lists the public archives that hold its code, Wayback Machine or Software Heritage, only when they say they do, and `copy` (`name`, `url`) is the sheet's. They are not in `apps` and have no file; the site keeps their page and lists them. One goes back to `apps` by itself the day its repository is read again. An author who asks to be left out is in neither (withdrawn.json).

`report.json` is `{schema, date, sheets, problems, overdue, read}`: how many sheets were asked for, those with a problem (`id`, `problem`, `shown`: whether the last facts are still in the index). `tried`, for a homebrew that could not be read, is when its newest file was sent: `watch` waits for another before it tries again. `read` says, for each homebrew, when it was last read without a problem (`at`) and a digest of its sheet that day (`sheet`); what stands beside the catalogue is there as `companions/<id>` and `lab/<id>`. `overdue` counts those no run came to for more than seven days, the ones with a problem aside: 0 when the runs go round the catalogue as they should.

### What a run reads

A run's length does not follow the size of the catalogue: it looks at every repository, and reads in full only what needs it.

- **Every day, every repository** is asked for its stars, its last push, whether it is archived, and whether it is still where its sheet says: a hundred repositories a request. Those facts and [the popularity](popularity.md) are today's in every homebrew, read in full or not.
- **Read in full that day**: the new and changed sheets, the homebrews whose repository is gone or renamed, those Bivouac has new captures of, then a sixth of the others, those read the longest ago first. A full reading asks for the last twenty releases and their downloads, opens a file that is not the one already described, reads the notes and checks the sentences a sheet rests on. Each homebrew's `read` is the day of its last one.
- **No homebrew goes a week without a full reading.** The share of a day is what a sixth of the catalogue asks for, less what was read in full since twenty hours (for a release, after a merge), and never less than what was not read for six days: a day without a run is caught up by the next ones. One that no run came to for more than seven days is counted in `report.json` (`overdue`) and said in the `data-alert` issue, once.
- **After a merge**, the sheets that were added or changed since they were read, and nothing else: no repository is looked at. The others keep their facts, with their grades worked out again. `index.json` keeps its `date`; when that day is older than yesterday, the merge's run does what a scheduled one does.
- **A run that lasts too long** (35 minutes of reading, 48 in all), or that has nearly spent GitHub's allowance, stops reading and writes what it has. A sheet not reached keeps its last facts, or waits for the next run when it is new.
- **A request GitHub fails to answer** leaves its repositories as they were, for the next run; the others are read. A repository GitHub says is gone or renamed is asked for a second time, by its number, before its homebrew is archived: an answer GitHub could not finish says the same of one that is still there.
- **The companions and the lab** follow the same rhythm: a sixth of them a day, and after a merge those it changed, ten repositories a question.
- **When**: at 1:23 and 7:23 UTC, and whenever [`watch`](#between-two-daily-runs) sees that the day's share is not read, since GitHub skips most of the schedules it is given. One run is enough for a day; a second one finds little left.

A change to a tool shows in the facts that need GitHub or a file as each homebrew is read in full again, within a week; `daily` started by hand with `oldest` reads up to 1,500 at once, the oldest first.

### Between two daily runs

[`watch`](../.github/workflows/watch.yml) looks again about twenty minutes after it last did. GitHub skips most of the schedules it is given, so each run starts the next one, which waits in the environment `watch` (a wait timer of twenty minutes, in the repository's settings) without holding a machine; the schedule only starts the chain again if it breaks. [`tools/watch.py`](../tools/watch.py) asks for the last three releases of each repository, then for the files of those where one came or changed within a day, without opening anything, and compares them with the index.

- **What it sees**: a new release, a file added to one or sent again, a release taken back. A pre-release only counts for a homebrew that has nothing else, as in the daily run.
- **What it does**: those homebrews only are read in full, by the same code and the same checks as the daily run's, and the `data` branch is written again. The others keep their facts, and `index.json` its `date`. A homebrew read here is not owed by the day's run.
- **A file it cannot read**: for an hour, nothing is said, since its author may still be sending it. After that, it is a problem as in a daily run, said once.
- **The site**: made again when the data has something new, thirty minutes at least after it last was. Releases close to each other go together.
- **What waits for the daily run**: a repository renamed, gone or archived, and the day's stars, seen within a day; a file replaced in an old release that says nothing of it and notes rewritten, seen when the homebrew is next read in full; companions and the lab.
- **The daily run**: started from here once fifty homebrews of the day's share are still to read, ninety minutes at least after the last one. This, not the schedule, is what the daily run rests on.
- **What it costs**: one of the thousand points an hour GitHub gives the repository for a hundred homebrews, and two for fifty of those that moved: some 100 for 7,000 homebrews. It stops when less than 400 are left, and does nothing while a daily run is on its way.

## `captures.json`, on the `captures` branch

Bivouac's own captures, before they are made small: `{schema, apps}`, each homebrew's `version`, day (`taken`), `files[]` and the fingerprint of its `recipe`. `tools/capture.py` writes it; the daily run reads it.

## `authors.json`, on `main`

`{schema, authors}`: the accounts that changed name, each with its `login` of today and those it `was`. The page at a former name sends to today's.

## `withdrawn.json`, on `main`

`{schema, withdrawn}`: the repositories whose author asked to be left out, each with its GitHub number (`repository`) and the `issue` that asked. `tools/withdraw.py` writes it.

## `left-out.json`, on `main`

`{schema, left_out}`: the repositories a person read and did not keep, so that [`tools/discover.py`](../tools/discover.py) does not name them again. Each has its GitHub number (`repository`) and `why`:

| `why` | The project |
|---|---|
| `rules` | does something [the rules](rules.md) refuse |
| `no-source` | does not publish its source code |
| `no-file` | publishes no file for a console, or only one too large to be read and without a SHA-256 |
| `not-homebrew` | runs elsewhere, or is a library, a theme or a list |
| `duplicate` | copies another one that has a sheet, without a change of its own ([what a fork must add](relations.md#what-a-fork-must-add)) |
| `unfinished` | is a test or a sketch |

`discover` runs every day. It searches GitHub by topic and by words, and keeps the issue labelled `to-read` up to date with what has a release file and no sheet. It searches for what moved in the last 8 days and keeps, from the list of the day before (the `to-read` artifact), what nobody has ruled on. For the Switch 2, whose homebrews are often forks with no topic, it asks for forks too and also reads the READMEs; the issue lists those apart, after the most downloaded. It also looks at the forks of the homebrews listed here, a seventh of them each day, and names apart those whose release has commits of their own. Started by hand with `names`, it looks at those repositories only, with the other consoles of what has a sheet and what the others published, and leaves the issue as it is. With `consoles` (`n3ds nds`), it searches for those only, and leaves the issue too: searching for all of them since the beginning takes more than an hour. It accepts nothing: a person reads, then writes a sheet or adds a line here. A line is not final: whoever finds the project changed removes it.
