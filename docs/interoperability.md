# Reading Bivouac from another program

Launchers, bots, websites, feed readers: everything below is a file on a plain web server, open to any origin. No key, no account, no limit but good sense. It is made again each day, after a change to the site, and when a new release is seen: Bivouac looks for them two or three times an hour, when GitHub lets it, and publishes at most twice an hour. Count on a day, hope for an hour or so.

`<site>` is `https://bivouac.boreale.dev/`. GitHub Pages sends the first address, `https://boreale-labs.github.io/Bivouac/`, to it, path included; what follows a `#` goes along.

## What holds

- An address that ends in a file stays. `api/1/` is the major version: a field that changes meaning gets `api/2/`, and `api/1/` stays as long as something reads it.
- Each JSON file carries `schema`. A field can be added without changing it: skip what you do not know. Treat a file with a newer `schema` as absent.
- Lists of words (consoles, categories, levels, kinds of risk) can grow. An unknown word is not an error.
- A homebrew's `id` never changes. One whose author asked for its removal is gone from every file.
- The facts are free to reuse. The programs, their names and their pictures belong to their authors. Say where a level or a risk comes from, and show a documented risk before any download, without counting it against its author.

## The files

| Address | Content |
|---|---|
| `<site>api/1/source.json` | the way in for an app that installs: the source, its lists and their fingerprints ([source.md](source.md)) |
| `<site>api/1/app/<id>.json` | all that is known of one homebrew ([source.md](source.md)) |
| `<site>api/1/apps.json` | one light list for every console: names, versions, files, levels, grades, what goes deep, risks and addresses ([schema](../site/api/schema/apps.json)) |
| `<site>api/1/versions.json` | `{schema, date, versions}`: by `<id>@<console>`, the newest version. A few kilobytes, to know that something came out ([schema](../site/api/schema/versions.json)) |
| `<site>api/1/changes.json` | `{schema, date, at, changes}`: what changed in ninety days, the latest first. Homebrew that came in, new and cleared risks, projects that stopped, levels ([schema](../site/api/schema/changes.json), [each kind](format.md)). Keep `at`: at the next visit, what has a later one is new to you |
| `<site>api/1/schema/<name>.json` | the JSON Schemas |
| `https://cdn.jsdelivr.net/gh/boreale-labs/Bivouac@data/index.json` | the whole index ([format.md](format.md)) |

## The feeds

Atom, sixty entries at most: each release, with its author's words, each risk newly documented, and each project that stops or starts again. The homebrews that came in on a day, and the levels that moved, are one entry. An entry's id never changes, even if the site moves.

| Address | Content |
|---|---|
| `<site>feed.xml` | everything |
| `<site>apps/<console>/feed.xml` | a console: `switch`, `switch2`, `n3ds` (3DS), `nds` (DS), `wiiu`, `wii`, `gamecube`, `ps2`, `ps3`, `ps4`, `ps5`, `psp`, `vita`, `xbox`, `xbox360`, `xboxone` (Xbox One and Series), `webos` or `tizen` |

With a language's folder first (`<site>fr/feed.xml`), in that language.

One homebrew has no feed here: GitHub publishes one for every repository, `https://github.com/<owner>/<name>/releases.atom`, with each release in its author's own words. A sheet gives that address under "Follow its releases", the light list in `addresses.feed`, and the file My camp makes for a feed reader (OPML) holds one for each homebrew of the camp. What Bivouac adds, the risks and the levels, is in the feeds above and in `changes.json`.

## The badges

For a README. The words are in English, and follow the sheet.

```md
[![On Bivouac](<site>badge/<id>.svg)](<site>app/<id>/)
[![On Bivouac](<site>badge/<id>-card.svg)](<site>app/<id>/)
```

`<site>badge/<id>.json` is the same answer for [shields.io's endpoint](https://shields.io/badges/endpoint-badge), in the shape you like.

## A camp

A visitor keeps their homebrews in "My camp". A camp is a link, and its QR code is that link:

```
<site>camp/#switch=jksv,sphaira&ps5=websrv
```

A console, then the ids, separated by commas; one more console after `&`. What Bivouac does not list is left out. The words `to`, `moved` and `away` are Bivouac's own and never name a console. The visitor sees that camp and chooses whether to add it to theirs. What follows the `#` stays in the browser: no server receives it, and the audience counter is told to leave it out.

**From a console to a phone.** An app that knows what is installed shows that link as a QR code. `<site>` can be a language's (`<site>fr/camp/#…`). Up to about 1,270 characters, some ninety homebrews, a phone reads it easily; beyond that, show those you can and say so.

**From a phone to a console.** A console rarely has a camera, so it shows the code and the phone brings the camp:

1. The app listens on the local network and shows a QR code of `<site>camp/#to=<address>:<port>/<code>`, such as `#to=192.168.1.20:8080/k7Qm2xWd`. The address is a private IPv4 one (`10.`, `172.16.` to `172.31.`, `192.168.`), the port from 1024 to 65535, the code 8 to 64 letters, digits, `-` or `_`, drawn at random each time. Bivouac refuses anything else.
2. The phone opens the visitor's camp, which names that address and offers to send the camp there. Nothing leaves before they press.
3. Their browser then opens `http://<address>:<port>/<code>?switch=jksv,sphaira&ps5=websrv`: what follows the `?` has the same shape as the link. The app answers with a small page that says what it received.

The app takes the list of its own console and skips what it does not know. A request line can reach 8 KB. It accepts the code once, for a few minutes, and stops listening afterwards. What it receives is a list anyone on that network could have sent: it shows the homebrews with their documented risks, and installs nothing before a choice made on the console.

In the browser, the camp is in `localStorage`, under `bivouac-camp`:

```json
{ "schema": 1, "apps": { "jksv@switch": "12/02/2025" }, "looked": { "jksv@switch": "2026-12-25T05:02:41Z" } }
```

Each key is `<id>@<console>`, each value the version last looked at. `looked` holds, for the same keys, the `at` of `changes.json` at that moment: a risk documented since is new to the visitor. Without it, what is new starts from the next visit. The site leaves a newer `schema` untouched. A browser keeps it for one address: a camp goes to another domain by its link.

A visitor may back their camp up to a Gist of their own ([how](../site/README.md#backup)), in a file named `bivouac-camp.json`:

```json
{ "schema": 1, "apps": { "jksv@switch": "12/02/2025" }, "looked": {}, "marks": { "jksv@switch": 1, "edizon@switch": 2 } }
```

`apps` and `looked` are the browser's. `marks` counts, for each key, how often it went in or out of the camp: odd, it is in; even, it was taken out. Two camps are joined by keeping the higher mark of each key. A program that writes this file raises the mark of what it adds or removes, keeps the keys it does not know, and leaves a newer `schema` untouched. The browser's `bivouac-camp` holds `marks` too.

## A comparison

```
<site>compare/#switch=jksv,checkpoint,edizon
```

One console, then two or three ids separated by commas: Bivouac puts them side by side, what each changes on the console first. An id it does not have for that console is said to be missing, and the others are compared. With one id, the visitor is offered those like it. `<site>` can be a language's (`<site>fr/`). What follows the `#` is not sent; the page then reads those homebrews' files under `api/1/app/`, as any program would.

## Searching

`<site>#find=<words>` opens the search over every console on those words, and `&on=<console>` on one of them; what follows the `#` is sent to no server. `<site>` can be a language's (`<site>fr/`). `<site>apps/<console>/?q=<words>` opens a console's list on those words; `category`, `state=up`, `level`, `does` (`files`: its own files only; `deep`: [acts on the system](quality.md#what-asks-for-care)) and `sort` (`least`: what changes the least first) work the same way. `<site>opensearch.xml` lets a browser search Bivouac from its address bar. The pages carry [schema.org](https://schema.org) facts (`SoftwareApplication`, `Dataset`), without ratings: the grade follows from facts, and nobody votes.
