# Reading Bivouac from another program

Launchers, bots, websites, feed readers: everything below is a file on a plain web server, open to any origin. No key, no account, no limit but good sense. It is made again each day, and after a change to the site.

`<site>` is `https://boreale-labs.github.io/Bivouac/`, and `https://bivouac.boreale.dev/` once that address is set; GitHub Pages then sends the old one to the new one.

## What holds

- An address that ends in a file stays. `api/1/` is the major version: a field that changes meaning gets `api/2/`, and `api/1/` stays as long as something reads it.
- Each JSON file carries `schema`. A field can be added without changing it: skip what you do not know. Treat a file with a newer `schema` as absent.
- Lists of words (consoles, categories, levels, kinds of risk) can grow. An unknown word is not an error.
- A homebrew's `id` never changes. One whose author asked for its removal is gone from every file.
- The facts are free to reuse. The programs, their names and their pictures belong to their authors. Say where a level or a risk comes from, and show a documented risk before any download.

## The files

| Address | Content |
|---|---|
| `<site>api/1/source.json` | the way in for an app that installs: the source, its lists and their fingerprints ([source.md](source.md)) |
| `<site>api/1/app/<id>.json` | all that is known of one homebrew ([source.md](source.md)) |
| `<site>api/1/apps.json` | one light list for every console: names, versions, files, levels, risks and addresses ([schema](../site/api/schema/apps.json)) |
| `<site>api/1/versions.json` | `{schema, date, versions}`: by `<id>@<console>`, the newest version. A few kilobytes, to know that something came out ([schema](../site/api/schema/versions.json)) |
| `<site>api/1/changes.json` | `{schema, date, at, changes}`: what changed in ninety days, the latest first. Homebrew that came in, new and cleared risks, projects that stopped, levels ([schema](../site/api/schema/changes.json), [each kind](format.md)). Keep `at`: at the next visit, what has a later one is new to you |
| `<site>api/1/schema/<name>.json` | the JSON Schemas |
| `https://cdn.jsdelivr.net/gh/boreale-labs/Bivouac@data/index.json` | the whole index ([format.md](format.md)) |

## The feeds

Atom, sixty entries at most: each release, with its author's words, each risk newly documented, and each project that stops or starts again. The homebrews that came in on a day, and the levels that moved, are one entry. An entry's id never changes, even if the site moves.

| Address | Content |
|---|---|
| `<site>feed.xml` | everything |
| `<site>apps/<console>/feed.xml` | a console: `switch`, `switch2`, `ps4` or `ps5` |
| `<site>app/<id>/feed.xml` | one homebrew, in English only: what it tells is its author's own words |

With a language's folder first (`<site>fr/feed.xml`), the first two in that language.

## The badges

For a README. The words are in English, and follow the sheet each day.

```md
[![On Bivouac](<site>badge/<id>.svg)](<site>app/<id>/)
[![On Bivouac](<site>badge/<id>-card.svg)](<site>app/<id>/)
```

`<site>badge/<id>.json` is the same answer for [shields.io's endpoint](https://shields.io/badges/endpoint-badge), in the shape you like.

## A camp

A visitor keeps their homebrews in "My camp". An app that knows what is installed can hand them over, as a link or as a QR code:

```
<site>camp/#switch=jksv,sphaira&ps5=websrv
```

A console, then the ids, separated by commas; one more console after `&`. What Bivouac does not list is left out. The visitor sees that camp and chooses whether to add it to theirs. What follows the `#` stays in the browser: no server receives it, and the audience counter is told to leave it out.

In the browser, the camp is in `localStorage`, under `bivouac-camp`:

```json
{ "schema": 1, "apps": { "jksv@switch": "12/02/2025" }, "looked": { "jksv@switch": "2026-12-25T05:02:41Z" } }
```

Each key is `<id>@<console>`, each value the version last looked at. `looked` holds, for the same keys, the `at` of `changes.json` at that moment: a risk documented since is new to the visitor. Without it, what is new starts from the next visit. The site leaves a newer `schema` untouched. A browser keeps it for one address: a camp does not follow the site to another domain by itself, its link does.

## A comparison

```
<site>compare/#switch=jksv,checkpoint,edizon
```

One console, then two or three ids separated by commas: Bivouac puts them side by side, the risks first. An id it does not have for that console is said to be missing, and the others are compared. With one id, the visitor is offered those like it. `<site>` can be a language's (`<site>fr/`). What follows the `#` is not sent; the page then reads those homebrews' files under `api/1/app/`, as any program would.

## Searching

`<site>#find=<words>` opens the search over every console on those words, and `&on=<console>` on one of them; what follows the `#` is sent to no server. `<site>` can be a language's (`<site>fr/`). `<site>apps/<console>/?q=<words>` opens a console's list on those words; `category`, `state=up`, `level` and `sort` work the same way. `<site>opensearch.xml` lets a browser search Bivouac from its address bar. The pages carry [schema.org](https://schema.org) facts (`SoftwareApplication`, `Dataset`), without ratings, since nobody gives any.
