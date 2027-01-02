# Bivouac's website

Served at `https://bivouac.boreale.dev/`. Every link inside it is relative; the build asks GitHub Pages for its address.

## Build and checks

```sh
git submodule update --init                # library/boreale-site, what Boréale's sites share
git clone --depth 1 -b data https://github.com/boreale-labs/Bivouac data
python3 tools/build_site.py build data     # the pages, a list for each console and a sheet for each homebrew, in 15 languages
python3 tools/check_site.py build          # links, texts, policy; warns of a summary with no translation
python3 -m http.server -d build
python3 library/boreale-site/tools/site_layout.py build --skip app --extra app/sphaira/   # phones to desktop (Playwright)
```

[`site.yml`](../.github/workflows/site.yml) publishes it after each daily run, when [`watch`](../docs/format.md#between-two-daily-runs) saw a new release, at each push to `main` that touches it, and on demand. A pull request that touches it runs the same build and checks.

## Files

| Path | Content |
|---|---|
| `template.html` | every page's frame |
| `slim.html`, `frame.js` | the frame of the pages there are thousands of (sheets, authors), and what completes it: the menus once for each language ([Weight](#weight)) |
| `rest.html` | the part of a sheet written once for every language |
| `all.html` | every name of a console, for who has no script and for search engines |
| `assets/once.js`, `assets/sheet.js`, `assets/inflate.js` | what is written once, put in the page's language; the rest of a sheet or an author; what opens it in an old Safari |
| `takedown.html` | removal and copyright (DMCA) requests: what the site holds, what can be removed, how to ask and how to contest |
| `home.html`, `apps.html`, `list.html`, `sheet.html`, `quality.html`, `how.html`, `author.html`, `authors.html`, `yours.html` | the home page, the choice of a console, a console's list, a homebrew's sheet, the quality grade, how we check, an author and all of them, the page for authors who want a change |
| `news.html`, `camp.html`, `data.html` | what changed lately, the visitor's own camp, the page for other programs |
| `assets/site.css`, `assets/site.js` | what is Bivouac's own over boreale-site's look; the filters, the console remembered, the dates, the captures opened whole, a row that a finger moves |
| `assets/morph.js` | from one page to the next, a homebrew's icon and a collection's poster go to their place, and back ([Movement](#movement)). In the head of `template.html` and at the top of `frame.js` |
| `assets/search.js`, `assets/search-engine.js`, `assets/search.css` | the search over every console, on each page: its window; how it finds, with nothing of the page so that the tests run it; its look |
| `camps.html`, `assets/camps.js`, `assets/camps.css` | the camps' gallery, and what publishes one from the camp's page ([Camps](#camps)) |
| `help.html`, `assets/help.css` | the missions ([Help the camp](#help-the-camp)) |
| `month.html` | the month's choice, with the look of the missions ([The month's meet-up](#the-months-meet-up)) |
| `assets/pulse.js` | « Life around the camp » on the home page ([Life around the camp](#life-around-the-camp)): what is kept and shown, which the tests run, and that part of the page |
| `assets/showcase.css` | a console's list as cards, the way it is first shown: the capture, or else a landscape drawn by the style sheet in the homebrew's colour. The visitor may ask for rows instead (`bivouac-view`, `site.js`). Loaded on these lists only |
| `assets/sheet.css` | a sheet's own look, loaded there only |
| `assets/home.css` | the day's find and the catalogue's cards, loaded on these two pages only |
| `card.html`, `assets/card.js`, `assets/card-reader.js`, `assets/card.css` | the page that reads a memory card ([The card](#the-card)): the page, how it opens and recognises the files, with nothing of the page so that the tests run it, its look. Loaded there only |
| `formats.html`, `assets/formats.js`, `assets/formats-reader.js`, `assets/formats.css` | the page of the files and the words ([The files and the words](#the-files-and-the-words)): the page, how a file is known by its first bytes, with nothing of the page so that the tests run it, its look. Loaded there only |
| `aside.html`, `assets/aside.js`, `assets/aside.css` | the pages beside the catalogue: the companions, which run on something else than a console, and the lab ([Beside the catalogue](#beside-the-catalogue)): the page, the choice of a device and of a need, its look |
| `notlisted.html` | what Bivouac names and does not list, without a link ([rules](../docs/rules.md#named-not-listed)): [`tools/not_listed.py`](../tools/not_listed.py) reads `not-listed.json`, and the search says these names too |
| `sky.html`, `assets/sky.js`, `assets/sky-map.js`, `assets/sky.css` | the whole catalogue as a night sky ([The sky](#the-sky)): the page, what draws it and answers the fingers, where each star goes, with nothing of the page so that the tests run it, its look |
| `picks.html`, `pick.html`, `assets/picks.css` | the collections and each one ([Collections](#collections)) |
| `compare.html`, `assets/compare.js`, `assets/compare-facts.js`, `assets/compare.css` | the page that puts two or three homebrews side by side ([Comparing](#comparing)): the page, what it shows, what is compared, with nothing of the page so that the tests run it, its look |
| `assets/names.js` | the field that finds a name among those put by letter (the authors, a console's homebrews), and the authors of one device |
| `assets/lost.js` | on the page of an address that leads nowhere (`404.html`, written by `build_site.py`): keeps what was asked for before the visitor's language takes its place, for the search there to start from; the old address of a homebrew's own feed (`app/<id>/feed.xml`) goes to its sheet, and a sheet's address in a variant that has none to the one it reads ([Weight](#weight)) |
| `assets/news.js` | the news: their filters, and an author's notes when they are asked for |
| `assets/choose.js` | on a console's list, the choice of those to compare |
| `assets/camp.js`, `assets/camp.css` | the camp: a tent beside each homebrew, what changed since the last look, the page itself. The look is loaded there and on the news only |
| `assets/backup.js`, `assets/backup-page.js` | the camp's optional backup to a Gist ([Backup](#backup)): the exchanges, which the tests run, and that part of the camp's page |
| `sw.js`, `assets/offline.js` | the camp and its sheets when there is no internet ([Without internet](#without-internet)): what reads the copy, what keeps it |
| `assets/carry.js`, `assets/camp-link.js`, `assets/qr.js`, `assets/postcard.js` | the camp taken along: that part of its page, what a camp's link holds, the QR code and the postcard, drawn in the browser. `camp-link.js` and `qr.js` have nothing of the page, so that the tests run them |
| `api/schema/` | the JSON Schemas, checked against every file built ([for other programs](../docs/interoperability.md)) |
| `i18n/<language>.json` | the texts, the same keys in each |
| `summaries/<language>.json` | what each homebrew does, by the English text of its sheet; `fr-CA`, `es-419` and `pt-BR` hold only what differs from `fr`, `es` and `pt` |
| `purposes/<language>.json` | the words each use (`purposes`) is asked for with ([Finding by need](#finding-by-need)) |
| `api/` | the JSON Schemas of [the open format](../docs/source.md), served under `api/1/schema/`; the rest of `api/1/` is made by [`tools/own_source.py`](../tools/own_source.py) |
| `assets/social/` | the share images, made by boreale-site's `tools/share_images.py` |

The pages are put together by [`tools/build_site.py`](../tools/build_site.py), the sheets by [`tools/sheet_page.py`](../tools/sheet_page.py) and their [comments](#comments) by [`tools/comments_page.py`](../tools/comments_page.py), the files and the words by [`tools/formats_page.py`](../tools/formats_page.py), the grades, what asks for care and their page by [`tools/quality_page.py`](../tools/quality_page.py), the page that explains how files are checked by [`tools/how_page.py`](../tools/how_page.py), what homebrews are to each other and the authors by [`tools/relations_page.py`](../tools/relations_page.py), with what they all use in [`tools/site_parts.py`](../tools/site_parts.py). [`tools/news_page.py`](../tools/news_page.py) makes the news, from the releases and the journal ([`tools/journal.py`](../tools/journal.py)), [`tools/releases.py`](../tools/releases.py) the feeds, [`tools/camp_page.py`](../tools/camp_page.py) the camp, [`tools/compare_page.py`](../tools/compare_page.py) the page that compares and the ways to it, [`tools/open_data.py`](../tools/open_data.py) the files for other programs, the badges and the facts for search engines, [`tools/search_index.py`](../tools/search_index.py) what the search reads, [`tools/share.py`](../tools/share.py) the picture of a sheet's shared link (with Pillow; without it, the site's own picture). The drawings (the camp, the tents, the categories' tiles, a sheet's mountains, the console) are in [`tools/site_art.py`](../tools/site_art.py). What stands at a sheet's camp and on a card without a capture, one thing a category, lit when the homebrew is up to date, is in [`tools/motifs.py`](../tools/motifs.py). A homebrew's own icon and captures come with the data ([the rules](../docs/rules.md#pictures)).

The mark and the icons (`branding/`, `assets/favicon.*`, `assets/icon-*.png`, `assets/apple-touch-icon.png`) come from [Boréale's brand kit](https://github.com/boreale-labs/boreale/tree/main/branding), copied by its `tools/sync_branding.py`: change them there.

## Rules

- A page says what the file says, never more: "up to date", "may crash", "not verifiable" ([rules](../docs/rules.md)).
- Every download goes to the author's file on GitHub. The build stops on any other address.
- Notes are shown without their links, in the index's blocks ([`notes.py`](../tools/notes.py)): their text is escaped, and the only tags are the build's own.
- A sheet's colour is its icon's hue, one of `site.css`'s classes: the pages' policy allows no style of their own. Its mountains come from its id, so they stay the same.
- What a homebrew "can reach" is what its code holds, not what it does: the sheet says so, and a block with nothing to say is not there.
- "Skip to content" leads to a page's title, not to `<main>`: a sheet's risks are between the two.
- A list, the camp and the card say when a homebrew is no longer maintained (`left()` in `tools/site_parts.py`). Among what deserves a look, the camp and the card put a file that may crash first; a documented risk moves nobody.
- A text's size is in `rem`, never in pixels: at 200 % in the browser's settings, all of it grows and nothing leaves the screen.
- A relation between two homebrews links to its proof, or says that it is an alternative ([the relations](../docs/relations.md)).
- What asks for care is told before the download, in calm lines that open, whatever the grade (`before()` in `tools/quality_page.py`). A card has one neutral sign, for what the homebrew does and never for what its author documents ([why](../docs/quality.md#what-asks-for-care)). No grade and no sign is told by its colour alone.
- Each console has its own list (`apps/<console>/`), never mixed with another. One more console is a line in `CONSOLES` of `tools/site_parts.py`, `tools/sheets.py` (`FAMILIES`, which also names its folder in `apps/`) and `tools/table.py`, and its name in the proposal form.
- “Up to date” and “may crash” are for the Switch and the Switch 2 (`MARKED`). The sheet of any other homebrew says what its file is and quotes its author on the system versions.
- The camp's tiles start with the most downloaded (18 on a phone, 36 on a wider screen), by name; the search looks at all of them.
- A camp stays in the visitor's browser: nothing of it is sent, unless they turn the [backup](#backup) on, and then to their own GitHub account only. The audience counter leaves out what follows a `#` and reads nothing in the camp's and the card's pages (`data-audience="private"`); that a homebrew was added to a camp is not counted either. One written by a newer site is neither shown nor written over.
- A list's page has its first forty rows, and shows twenty of them on a phone; the others, the filters and the camp's tiles come from `apps/<console>/rows.json` when they are asked for. The news stops at 120 homebrews, by whole days, and names every arrival of a day up to 12. More are one line that opens (`arrivals()` in `tools/news_page.py`): six names for each device, then the way to its needs in the catalogue.
- A list's own field, its needs and its filters are one line, which stays under the menu while the rows go by; quality, state, "asks for the game's files" and order open from it. That last box only keeps what is known to ask for them (`asks_game()` in `tools/sheets.py`), and there is no box for the contrary: a sheet that says nothing is not known to need nothing. Its first rows come before anything else: Where to begin and Rising are after the fifth, and leave once something is asked.
- What is long starts short, and says how many more there are: a button, never a scroll that fills itself. Without script it is all in the page, behind `<details>`.
- The news open on the latest seven days; each week before is behind its dates. A day starts with its releases, the three most downloaded first, then what changed grade, then who came in. A risk's day there is the one it was noted on, and the page says "Noted": the risk itself is often older.
- A sheet's first screen says what the homebrew is, for which device, its answer, its grade and what to know, then has the download and how its file is opened (`opens()` in `tools/sheet_page.py`, from what the file is; nothing when an archive does not say where its folders go).
- The top of a sheet is its camp, who it is, then what it is; one card has all that leads to its file (what to know first, the download, the camp, the code, the numbers, the comparison), and its captures and what it does come after it, in that order on a phone. On a wider screen the card stands to their right. One capture is large, the others small under it (`site.js`); a sheet with none says so.
- Below what it does, each part of a sheet is one line that opens (`fold()` in `tools/site_parts.py`): its name, and what it comes to, so that a visitor reads the sheet without opening any. An address that names a part (`app/<id>/#quality`) opens it (`sheet.js`; `site.js` on the other pages). The latest notes start open where a sheet has no feature nor capture to show.
- `how/` explains a real sheet: the most popular Switch homebrew that has every mark (`example()` in `tools/how_page.py`), each mark leading to the line that opens on it. `quality/` lists each grade with how many homebrews have it, then the criteria and their points (`page()` in `tools/quality_page.py`).
- A part that opens has the class `leaf`, never `fold`: the shared `chrome.js` puts its own buttons in what has that one.
- Once the download is out of sight, the homebrew's name and a button stay under the header. The button goes straight to the file when there is one and nothing to know before it; otherwise back to the top of the sheet.
- A sheet ends on its neighbours in the sky (`near()`): three more popular and three less, for the same need on its first device, in the order of `sky-map.js`. The star at the top and the button there lead to its own star, in the sky the visitor comes from.
- On a phone, what a sheet marks `tight` starts closed.
- The authors and a console's names are put by letter (`by_letter()` in `tools/site_parts.py`), with a field to find one. An author is found by the name of a homebrew of theirs too. The authors' page has the devices too, the same choice as everywhere: one chosen, the letters keep those with a homebrew for it, each with how many, and the cards show those with the most for it. That is written once for every language (`authors/<console>.json`, `authors_on()` in `tools/relations_page.py`) and read when a device is chosen; the address says the device and the words. An author with four homebrews or more (`SORTED`) can have them in the orders a list has, each part in its own (`sheet.js`). Without a script both pages are as they are written.
- Every homebrew's icon has the same frame (`.tile` in `site.css`). One with no icon to show has a stand-in that looks like one, not a drawing that could pass for its own: the camp of its category, stitched round, with its initial (`tile()` in `tools/site_parts.py`, drawn by `standin()` in `tools/site_art.py` with the thing of `tools/motifs.py`, written to `assets/standin/` by the build; the same in `search.js`, `sky.js`, `compare.js` and `postcard.js`). A new category gets its thing in `motifs.py`, its hue in `HUES` and `site.css`, and its line in `offline.js`; a test says so.
- What a finger presses is 24 pixels high at least.
- The search over every console loads nothing before it is opened: then `search/index.json` (the facts, the same in each language) and `search/<language>.json` (what each homebrew does, in the page's own). They are the site's own too.
- It puts what a homebrew does first ([Finding by need](#finding-by-need)), then the most used. A list's own field finds the same way, on its console. What acts on the system is told in the results, after the grade. A slip of the finger is forgiven only when no word starts as it was typed.
- `seek_<category>` in `i18n/` holds the other words a need is asked with (“backup” for the saves). Only general ones: a brand or a protocol is a fact about one homebrew, and is found in its own text. `seek_clocks` does the same for what a sheet's `touches` says a system tool changes.
- What is looked for is never sent: it is at most in the address, after the `#`.
- Without script, a sheet has its name, its answer, its grade, what to know before the download, its download, its source, what it does, its forks and what replaces it (in English, those like it too); an author has their homebrews, each with what it does; a list has its first rows and the page of every name; the search's button leads to the catalogue. The captures, the numbers, the scale in detail, the life, the notes and the file's facts need one, as the camp does.
- An author has a page from two homebrews up. With one, the name leads to the GitHub account.

- A list starts with the most popular ([how it is worked out](../docs/popularity.md)); what rises, the latest release, the name, the grade and what changes the device the least are the other orders.
- What a file for another device is, is told by what one does with it ("To send (ELF)"), never by its format alone; the sheet says more.

## Movement

Small, and only where it says where something went. All of it goes away when the device asks for less motion.

- From one page to the next, the icon of the homebrew opened goes to its sheet, and a collection's poster to its page, and both go back (`assets/morph.js` names them; a browser without cross-document view transitions just changes page). The page left writes its own address in `sessionStorage` (`bivouac-left`): under `no-referrer`, the history does not give it. A sheet waits for its content before its first drawing (`<link rel="expect">` in `slim.html`), or the icon would have nowhere to arrive.
- A capture pressed grows to the whole page and goes back (`site.js`). The large one at the top of a sheet fades to the next every seven seconds while it is in sight and left alone; the pointer or the keyboard holds it, choosing one stops it, and a button pauses it. With less motion asked, it never turns by itself.
- A card gives a little under the finger.

## Collections

[`tools/picks_page.py`](../tools/picks_page.py) makes `collections/` and a page for each file of [`collections/`](../docs/collections.md), from the repository, not from the data branch. A card and a page are a poster (`picks.css`): mountains drawn from the collection's name, a tent, the thing of the category most of its homebrews are in ([`tools/motifs.py`](../tools/motifs.py)) and their icons, the words in the open sky above; the hue is the first homebrew's, turned when another collection already has it; the page is a trail, its rows the lists' own with why each was picked. The home page shows three, one for each device first; a console's list shows the posters of those for it, in one row. A homebrew no longer listed is left out, and a collection with none left has no page.

## Finding by need

Nothing here is written for one homebrew: a new sheet is found and placed by its `purposes` ([the relations](../docs/relations.md)), its grade, what it does and its downloads.

**The search.** The closest first:

1. the homebrew that has the name asked;
2. those whose use is asked, or that have the word in their name. `purposes/<language>.json` holds the words each use is asked for with, several for each. The query has to say one whole: "saves" is the save managers', "save editor" the editors'. When a word is a use's, a name that only holds it (UpThemAll, for "theme") goes down;
3. what it is for, in its own text or by its category; what else it does; the other words of its need.

When nothing has every word, `rescue()` spells them as the index does, at most a letter in three away, and only offers what has answers; then come the nearest needs. A device with no answer is not shown, and when only other devices have some, each is a button.

Among equals, the most downloaded. It counts as ten times less when nobody looks after it, when its file may crash, or when the use asked is not its first: `purposes` starts with the main one.

`purposes/` holds only general words, like `seek_<category>`: a brand, a format or a protocol is a fact about one homebrew, found in its own text. A use added to `PURPOSES` is a line in each file; the machines of the emulators are in English alone, and `fr-CA`, `es-419` and `pt-BR` take those of `fr`, `es` and `pt`.

`tests/searches.json` holds what people look for most, in the fifteen languages, and who must be in the first three. The tests ask them over every sheet, with downloads read once: only a sheet or the ranking changes the answer. A witness that fails says that the order got worse, or that the sheet named there should give way to a better one.

**Rising.** Under Where to begin, up to six homebrews that gain the most stars for their size (`risen()` in the same file), without what unlocks a console, touches its system software or its hardware, or is left. [How it is worked out](../docs/popularity.md).

**Where to begin.** After a list's fifth homebrew (`BEGIN` in `tools/build_site.py`), until something is asked: for each need, three homebrews at most ([`tools/starting.py`](../tools/starting.py)). They answer the need first of all, are looked after, up to date where a file can say so, on the Trail at least, downloaded five thousand times or more, and neither unlock the console nor touch its system software or its hardware (`gentle()`). One that changes the system's files has the sign there. The same rule for all, Boréale's apps included. Better a need fewer than a poor answer: the need must come first in the sheet's `purposes`, one downloaded far less than the first is left out (`BESIDE`), a need with a single answer takes ten thousand downloads (`ALONE`), and a console with a single need has no such shelf (`LEAST`).

## The devices

[`tools/devices.py`](../tools/devices.py) draws each device: a flat silhouette, ours, with no maker's mark. One set of `<symbol>`s a page, and four colours as variables (`.dv` in `site.css`), so that the chosen one lights its screen. It makes the row of the home page and of the lists (one line that a finger moves, the chosen one in sight), and the catalogue's cards, by family. A new console in `CONSOLES` needs its drawing and its family: a test says so.

On the home page the device chosen decides what follows: the find, the needs, what came out. Each of these sections names it, and changes it, through a real `<select>` that `site.js` adds.

## Beside the catalogue

The companions and the lab ([`tools/aside_page.py`](../tools/aside_page.py)) are lines that open, under the first device each is for. The first page shows five devices, the others are a line each that leads to their page. A device shows its two most followed ones, and a button leads to the others: the lab's are on the page, a device's companions on its own page, `companions/<console>/`, so the first page stays light whatever their number. `aside.js` adds the choice of a device and of a need, twelve lines at a time; both are in the address (`companions/?console=ps5&category=saves`), and `companions/#<id>` opens one. The need is the sheet's `category`: one without it is found by its device only, and with none at all the page does not ask. `aside.js` reads a device's page when a choice asks for it, or all of them for a need alone; the counts come with the first page. Without script, the buttons lead to the same pages.

What a page may load at once is checked (`BUDGET` in `tools/check_site.py`). A pull request is built with the companions it adds, before anything has read them ([`tools/expected.py`](../tools/expected.py)), and one that makes a companions' page too heavy fails (`--strict`); publishing only warns, so that the site never stops for it.

## The sky

[`sky/`](../tools/sky_page.py) draws every homebrew of a device as a star, and each need as a constellation. The bigger the star, the more popular the homebrew ([how it is worked out](../docs/popularity.md)); a pale one is no longer maintained. It loads what the search reads, and nothing else.

- `sky-map.js` places them: the most popular of a need stand on its figure (`FIGURES`, a drawing of the need: a new category needs one, a test says so), the others are a cloud around it, the more popular the nearer. The same homebrews on the same screen always give the same sky.
- `sky.js` draws on demand, never while nothing moves. The faint stars of a colour and a strength are one path, only the bright ones have a halo: that is what keeps six thousand of them fluid on a phone.
- A finger scrolls the page while the whole sky is in sight, and moves the sky once it is nearer. Two fingers, a trackpad's pinch, or the buttons bring it nearer, then the wheel too; in a star's card, the arrows go to the next one; Escape goes back, from the star to its constellation, then to the whole sky.
- The canvas is an image for who does not see it. The constellations' names are buttons, a star's card is in the page and says where it is among the others, and the same homebrews are in each device's list, under the sky.
- What is looked at is in the address: `sky/?console=ps5&category=saves#<id>`.
- With reduced motion, nothing glides nor fades in.

## Today's find

One homebrew a day for each device, among those few visitors would meet ([`tools/finds.py`](../tools/finds.py)). Nobody picks it: past the ten most popular of the device, looked after, built for today's system, on the Trail at least, with no word of care, not one that unlocks or changes what a device starts with, and with something to show. When seven have a capture, only those. The order is drawn once from the names and moves by one each day; the same rule for all, Boréale's apps included.

The card is a postcard: the capture, before mountains of its icon's hue. The page holds the day's; the button reads the next ones, once asked, in `<language>/finds/<console>.json`. Without a script, the first device's is there.

## The card

`card/` reads the memory card of a Switch, a Switch 2, a Wii U, a Wii, a 3DS or a PSP in the visitor's browser and says which homebrews are on it, which are behind, which deserve a look and what can take their place. The visitor does not say which console it comes from: its folders do, and its drawing lights up. The camp can then be filled at once.

- **Nothing of the card leaves the browser.** Opening the page loads nothing more than the page. At the first press of a button, or the first card held over it, it asks for all it needs, the same files for everyone and before the card is looked at: `card/known.json`, the `rows.json` of all these consoles, the versions, then every `card/icons-<console>.webp`, which nobody waits for. Nothing asked for later depends on the card, not even on its console. That is why the icons are one picture for each console: one request for each homebrew found would tell the server which they are.
- It only reads. The folder is asked for with `mode: "read"`, and no code there can write.
- Only the homebrews' folders are looked at, and a few kilobytes of each program there:

  | Console | Folders | What tells a homebrew |
  | --- | --- | --- |
  | Switch, Switch 2 | `switch/`, `atmosphere/contents/`, the card's own `.nro` | the name and the author in the program; a background program's number |
  | Wii U | `wiiu/` | the bundle's `meta.ini`, the plugin's own description, or the `meta.xml` beside it |
  | Wii | `apps/` | the `meta.xml` beside `boot.dol` |
  | 3DS | `3ds/`, `luma/`, `boot.firm` | the name and the author in the program. For what is installed, the number in its folder's name under `Nintendo 3DS/`: what is inside is encrypted, and is not opened |
  | PSP | `PSP/GAME/`, `seplugins/` | the title in `EBOOT.PBP`, or the plugin's name |

  Games are left alone: an unknown number on a 3DS, or a PSP game that says it was bought, is not even counted. A file is read whole only when its size is that of an author's latest: its SHA-256 then says whether it is that one.
- A homebrew is recognised by that digest; then by the name and the author its program gives itself; a background program, or a title a 3DS installed, by its number. One that several homebrews ship is the one's that is that program alone, else the one whose other files are there, or whose version it can be; between a fork and what it comes from, the latter, and the page names the other. Past that, it is said to belong to one of them. What is deeper in another homebrew's folder is a part of that one. A file's name alone is enough only when the program says no other.
- What [the rules](../docs/rules.md) refuse, and a background program Bivouac does not know, are counted and never named.
- The versions are the program's own, never a guess. Most programs of the 3DS and the PSP say none, and authors there publish one version as several files: one that is not the latest file is "to check", never behind. A day and a number are not compared. The same number on another file is "the latest" only when that author's programs follow their releases.
- **The log** says what was read in each file and why it was matched, or left aside. It is text the page makes and shows: the visitor saves it, copies it, or closes the page. It names neither the card, nor the games, nor what the rules refuse.
- A browser gives a folder (Chrome, Edge), a folder's files (Firefox, Safari, iOS from 18.4) or files chosen one by one. The page offers what the browser can do. A card can also be dropped.

`known.json` is made by [`tools/card_page.py`](../tools/card_page.py) from the index's `programs[]` and `known_by[]` ([the format](../docs/format.md)). It is the site's own, not a format to read.

## The files and the words

`formats/` says what each kind of file of the catalogue is, where it goes and what opens it, then what the words of homebrew mean. [`tools/formats_page.py`](../tools/formats_page.py) holds what depends on no language: an ending, its devices, its place, the homebrews that open it, linked when the index has them.

- **How a file is opened is said once.** The text a sheet gives (`kind_<kind>_text`, `open_*`) is also the first line here. `gf_<name>` adds what a file is beside the others, `gw_<word>` is a word. What a reliable source does not confirm is left out.
- **A file dropped there stays there.** `formats-reader.js` reads the first 8 KB in the browser, the list at the end of a ZIP, or the mark of an Xbox disc. It follows the rules the collector reads files by (`tools/content.py` and those of each device): a new one changes both. When the bytes say nothing, the ending does, and every device that has it is offered.
- Each format and each word has its anchor (`formats/#cia`, `formats/#cfw`). `?console=<device>` keeps a device's formats, `?q=<ending>` asks for one. The device kept in the browser is the first shown.
- A sheet leads to its file and to the words that go with it (`learn()`), at most four links. A device's list leads to its formats. The search answers an ending or a word asked alone with one line above the homebrews (`guide()`).
- Without a script, every format is there and opens; the field and the choice of a device are not shown.

## Comparing

`compare/` puts two or three homebrews of one console side by side. A sheet leads there from a row under its download, with itself already chosen (it comes with the rest of the sheet, `TOP` in `tools/sheet_page.py`: it needs a script, as the page does), and with a second one from those like it and from what can take its place. A list leads there from its "Compare side by side" button.

- **It names no winner.** It says what sets them apart, always in the same order: what each changes on the console, its grade, its upkeep, the current system, its size. Then the facts, line by line, in that order too.
- **What nobody has read is told as unknown**, and counts neither for nor against: a homebrew with an unknown value is named beside the ones ahead. A grade an unknown answer may move is said to be so. A documented risk is in the table and sets nobody behind; none does not mean no risk, and the page says it.
- On a phone each homebrew has a column, three of them too. What takes a sentence (the lines marked `long` in `compare.js`) goes one under the other.
- A line that is the same for all is folded away, behind a button that says how many. A documented risk, what is changed, the grade, the upkeep, the system and the size never are.
- Two sizes within a tenth of each other are the same.
- Two that cannot stay together, and one its author names as the successor of the other, are said before anything else.
- The page holds the words only. The facts are those of `api/1/app/<id>.json`, the file other programs read, so comparing adds nothing to the site's weight for each homebrew.
- What is compared is in the address, after the `#` ([its shape](../docs/interoperability.md#a-comparison)): the counter never gets it.

## Comments

A sheet's comments are a discussion of Bivouac's repository, shown on the sheet by [giscus](https://giscus.app): everyone reads them without an account, and writes there after signing in with GitHub. Free, no server of ours. The frame comes by itself, when the part nears the screen.

- A sheet's discussion is titled `app/<id>`, in the category **Sheets** (its address `sheets`, of the Announcement format: only the maintainers and giscus open one there). giscus opens it at the first message or reaction. Other uses of the Discussions take their own category.
- **The author** (`authors()` in [`tools/comments_page.py`](../tools/comments_page.py)) is the account that owns the repository the sheet is read from, those the sheet names beside it with the project's own words (`authors`) and, for an organisation's repository, the accounts its programs name as their author. Someone who only contributed is none of these. The frame's theme writes « Author » after their name ([`assets/talk.css`](assets/talk.css), one file for each set of authors under `assets/talk/`), and [« Works for me »](#works-for-me) marks their answers and counts them apart in words.
- [`assets/talk.js`](assets/talk.js) builds the frame: no script of giscus.app runs in the page, whose policy only lets that site be framed. giscus.app, and GitHub through it, then see the visit, as any frame's site does. Signing in comes back to the sheet with a session, which `frame.js` keeps in the browser and takes out of the address before the counter reads it.
- [`giscus.json`](../giscus.json) lets only bivouac.boreale.dev open the repository's discussions.
- [`tools/comments.py`](../tools/comments.py) asks GitHub for the two ids the frame needs when the site is published. Without Discussions or without the category, no sheet has the part.
- **To turn it on**: the repository's Discussions (Settings › General › Features), the category, and the [giscus app](https://github.com/apps/giscus) installed on this repository alone; then publish the site.
- **Moderation** is done on GitHub, on the discussion: what is hidden or deleted leaves the sheet at once.

## Recommendations

A visitor recommends a homebrew with the 👍 above its sheet's [comments](#comments): a GitHub reaction on the discussion `app/<id>`, which giscus opens at the first one. None is opened in advance and there is no other category.

- **The count** shows on the rows of a console's list and at the head of a sheet's comments; « Most recommended » sorts a list by it, the usual order between equals. A homebrew with none shows nothing: it is not a low mark.
- **It counts in no grade** ([rules](../docs/rules.md)) and in no other order: a reaction is easy to give many times over, with many accounts.
- **No publication**: GitHub sends no event for a reaction, so [`likes.yml`](../.github/workflows/likes.yml) counts them every hour and [`tools/likes.py`](../tools/likes.py) writes `likes.json` (`schema` 1) on the branch `likes`, which the browser reads from `raw.githubusercontent.com` ([`assets/likes.js`](assets/likes.js)). On a sheet, the comments' frame also says the number as it is at that moment.
- Out of reach, or a file of another `schema`: no count, and the sort leaves the usual order.
- **To take one away**: the reaction is its account's; a maintainer can close and delete the discussion, with its messages.

## Works for me

Visitors say how a homebrew ran for them: console, version tried, system version, how far they went and result. The sheet counts the answers and never concludes: no percentage, no mark, nothing that the [grade](../docs/rules.md) reads. It sits beside the sheet, under the card that leads to the file; on a narrow screen, after what the homebrew does (`sheet.js`). The answers themselves open on demand. It is there where the [comments](#comments) are. An [author](#comments)'s answer is counted with the others and said: it is not a neutral one.

- An answer is a discussion of the category **Works for me** (`works-for-me`, an open-ended discussion) titled `app/<id>`, made with the form [`.github/DISCUSSION_TEMPLATE/works-for-me.yml`](../.github/DISCUSSION_TEMPLATE/works-for-me.yml).
- **No publication**: [`works.yml`](../.github/workflows/works.yml) runs on each answer, and [`tools/works.py`](../tools/works.py) writes them all in `works.json` (`schema` 1) on the branch `works`. The sheet reads it from `raw.githubusercontent.com` when it is opened ([`assets/works.js`](assets/works.js)): an answer shows a few minutes later. GitHub sees the address of who reads, as for any file it serves.
- **The choices are made on the sheet**, and GitHub's form opens filled in: its fields are filled by their ids from the address. A form of GitHub has no list that depends on another answer, so the lists are the sheet's: the versions the homebrew has released, today's first, and the system versions its console's maker has released, the latest first. Either may be « I don't know ». How far the try went and the result start empty.
- **The systems**: [`tools/systems.json`](../tools/systems.json) holds those already read, each with where; [`tools/systems.py`](../tools/systems.py) adds what has come out since, from the [Nintendo update reports](https://yls8.mtheall.com/ninupdates/reports.php) (Switch, Switch 2, 3DS, Wii U) and the lists Sony's consoles read (PS3, PS4, PS5, PS Vita), each time `works.yml` runs, so once a day at least. The list goes in `works.json` (`systems`). A console with no list is not asked its system.
- **What is read is held to the lists**: an answer given since `CHECKED` (`tools/works.py`) keeps a version only if the homebrew released it, and a system only if the maker did. It still counts, apart from today's version. One given before is read as it was, and what was accepted once stays when a list no longer names it.
- While the Discussions are off, the category is missing or the file is out of reach, no sheet shows the part.
- How far the try went is kept as `tried` in `works.json`: `opened`, `used` (nothing on the console changed) or `changed` (a system setting, files, an install). The sheet does not show it. An answer without it, as all those given before 2026-12-30, is read as before and never counts as a change tried.
- The form's labels and choices are what is read: a test holds them to `tools/works.py`. A new console goes in both.
- An answer without a console, a version or a result is left aside. So is one for a console the homebrew's programs do not run on. One account counts once for a console and a version: its latest answer.
- The version the sheet shows today is counted on its own; others are listed apart and never added to it.
- The form's free text is not copied to the sheet: each answer leads to GitHub.
- **Moderation**: delete the discussion and it leaves within minutes; close it and it leaves with the daily run.

## Help the camp

[`help/`](../tools/help_page.py) lists small missions, per device, drawn at each build from what the catalogue lacks. Nobody writes them.

| Mission | Drawn from | Where it leads |
| --- | --- | --- |
| Say if it works | `works.json` (branch `works`, fetched by `site-build.yml`): nobody answered for this device, or not for today's version, or not on the latest system | the sheet's « Works for me », open on that device (`?tried=`) |
| Find a picture | a project under a licence whose sheet has no capture and points to none | the project, then the correction form, filled in |
| Translate a line | a summary the language has no translation of; the part is absent while none is missing | the correction form, filled in |

- **Nothing risky is asked to be tried** (`safe()`): only a program opened by hand, up to date, whose code was read, that unlocks nothing, changes no system file and carries no warning nor risk. System tools, launchers, mods and overlays are never asked for.
- Three of each a day, drawn from the forty most followed, so that the page moves and everyone is not sent to the same ones; a homebrew with an older answer comes first.
- Without `works.json`, or without the sheets' comments, no mission asks for a try. No count is shown, and nothing that is empty.
- GitHub's forms are in English and need an account: the page says so where one leaves from.

## Camps

[`camps/`](../tools/camps_page.py) shows the camps that visitors chose to publish. A camp stays private until its owner sends GitHub's form, which the camp's page fills in ([`camp.yml`](../.github/ISSUE_TEMPLATE/camp.yml)) after saying what will be seen: the account's name, the day, the homebrews.

- **Nothing written by a person is shown** ([`tools/camps.py`](../tools/camps.py)): only the homebrews the catalogue lists, named as the catalogue names them, so nothing is left to moderate. A camp needs three of them (`FEWEST`); one account has one camp, its latest.
- **To take a camp down**, its owner closes the issue. The maintainers close any issue the same way: its author cannot open it again.
- **Direct**: [`camps.yml`](../.github/workflows/camps.yml) answers the issue, closes one that shows nothing or is replaced, and writes `camps.json` (`schema` 1) on the branch `camps`, which the browser reads: the site is not published again.
- **Preferred** homebrews are counted from the camps shown, and only once there are ten (`ENOUGH`); each is in three at least (`SHARED_BY`). No count is shown before.
- The form applies the label `camp`, which has to exist in the repository.

## The month's meet-up

`month/` ([`tools/month_page.py`](../tools/month_page.py)) gives each month, for each device, a few homebrews to try together. Nobody writes it and nothing is published outside the site: there is no vote, no sign-up and no discussion to open.

- **The choice** holds from the first day of a month to its last: three of each device, from the sixty most followed of those that [Help the camp](#help-the-camp) may ask to try (`safe()`). A homebrew's turn comes one month in six, so none is back the month after. It answers to « Works for me » as usual.
- **What was tried** is said only when someone did: the number of answers of the month beside a homebrew, and below it what was tried the month before. With no answer, the page is the choice and the date of the next one.
- **Names** are those of the [campers](#campers) list, which knows who took their name off. The page is built once a day: an answer, or a name taken off, shows there the next day.
- The home page, the foot of every page and the sheet of each homebrew of the month lead to it.

## Campers

`campers/` thanks those who help build Bivouac **and asked to be named**; a sheet's « Works for me » part says « Tried by » and « Proposed by » with the same names ([`tools/campers.py`](../tools/campers.py)).

- **The box**, never ticked in advance, is on the forms that propose, correct and answer « Works for me », and in the pull request template (collections, translations, sheets). It names the contribution it is ticked on: a merged pull request, an issue that proposed a homebrew now listed, a correction closed as completed, an answer that still counts.
- **Taking a name off**: untick the box, or open the form [`unname.yml`](../.github/ISSUE_TEMPLATE/unname.yml), which covers everything opened before it.
- A homebrew's author is not thanked for their own: their page and badge already say who they are. Names are in alphabetical order, with no count and no ranking.
- **No publication**: [`works.yml`](../.github/workflows/works.yml) adds `campers`, `arrived` and `collections` to `works.json` on the branch `works`, which the browser reads ([`assets/campers.js`](assets/campers.js)).
- A « Works for me » answer shows its account on the sheet whether the box is ticked or not, as it is a public message of GitHub.

## Life around the camp

The home page shows what visitors did lately, before the way to [the missions](#help-the-camp): a try of « Works for me », a message under a sheet, a 👍, a sheet that came thanks to someone. Newest first, six at most, one of a kind for a homebrew. [`tools/pulse_page.py`](../tools/pulse_page.py) writes the empty part, [`assets/pulse.js`](assets/pulse.js) fills it in the browser when the visitor gets near.

- **Only when there is matter**: under three things in the last thirty days, or with nothing to read, the part stays hidden. No count, no zero, nothing made up.
- **Names** follow [Campers](#campers): a try or an arrival is named only when its account is on that list. A message and a 👍 are never named.
- **Where it comes from**: the tries and `arrived` (the sheets that came thanks to someone who asked to be named, [`tools/campers.py`](../tools/campers.py)) from `works.json`; the dates of the last 👍 and message of each sheet (`last`) from `likes.json`, so a message shows within the hour. Nothing is published again.

## Announcements

What the maintainers write in the category **Announcements** of the Discussions, where GitHub lets them alone open one, shows on the site. While there is none, nothing shows.

- **The news page** (`news/#announcements`) has the ten latest, the latest open and the others behind « Earlier announcements ». « React or reply » opens giscus's frame on that discussion, when asked for only; reading needs no account.
- **The home page** shows the latest one for 30 days, on its way to the news.
- **Direct**: [`announcements.yml`](../.github/workflows/announcements.yml) writes them in `announcements.json` on the branch `announcements` at each change, and the browser reads that file ([`assets/announcements.js`](assets/announcements.js)): the site is not published again, and one shows a few minutes after it is written.
- [`tools/announcements.py`](../tools/announcements.py) keeps a few harmless tags of GitHub's rendering and https links: no picture, no table. The title and text are shown as written, in English.
- **To write one**: Discussions › New discussion › Announcements. **To take it off the site**: close it (it leaves at the daily run, or at once with *Run workflow*), or delete it.

## Backup

Optional, on the camp's page: a copy of the camp in a Gist of the visitor's GitHub account, joined with the camp of their other devices. Nothing of it reaches Bivouac, and there is no server of ours: GitHub's OAuth needs a secret and answers no browser, so the visitor pastes a token of their own.

- **The token** is kept in `localStorage` under `bivouac-sync` (`schema` 1), apart from the camp: never in a link, a QR code, the postcard or the copy without internet, and never read from an address. The link to make one asks for the "Gists" permission only, which opens all their Gists: the page says so, and that a secret Gist is not private.
- **The policy** of every page lets it read `api.github.com`, since a camp changes from any list or sheet. Nothing is asked for who did not turn the backup on.
- **When**: at each page, a moment after a change, and back on the tab. Read first (`If-None-Match`: an unchanged Gist costs nothing), join, then write only if something differs. GitHub has no conditional write: whoever is written over puts its state back at its next exchange.
- **Joining** (`merge()`): `marks` counts how often each homebrew went in or out, odd when it is in. The higher wins, so a homebrew taken out stays out, without a clock. A first link to a Gist takes nothing out of it.
- A file of a newer `schema`, or one that cannot be read, is never written over. A Gist deleted elsewhere stops the backup; it is not made again.
- **Disconnect** forgets the token; **delete everything** deletes the Gist, with its history, first. The token itself is deleted on GitHub.

## Without internet

A visitor's camp opens without internet, with the sheets they have opened: the console is often far from the Wi-Fi, and the answer needed there is what a homebrew is, its version and its risks.

- **Only the camp is kept, never the site.** `assets/offline.js` puts in the browser's cache `bivouac-camp` the camp's page in the visitor's language, what that page needs, and `kept.json`: the lists, the risks and the changes, cut down to the camp. About half a megabyte, said on the page. An empty camp removes the copy and `sw.js`.
- **The server never learns what a camp holds.** The lists are asked for whole. A sheet or an icon is kept only when the browser has just shown it, from its own cache. The icons are [served apart](../docs/assets.md): the page tells `sw.js` which ones it shows, and `sw.js` keeps those of the camp, read as another site's (CORS) so that the copy can be weighed and drawn on the postcard.
- **A page out of the copy says so, with the day of what it knows** (`data-kept` on its `<body>`): on a sheet, above the risks and the download. The risks are in the camp's rows and on the sheets, as with internet. Nothing it shows counts as seen.
- With an answer from the site, the page is always the site's own. The copy is for no internet, an error of the server, or four seconds without an answer. Another page than those kept leads to the camp, which says that it needs the internet.
- The copy follows the site's date, the camp and the language, from any page. With the browser set to save data, only from the camp's page.
- `kept.json` has a `schema`: one written by a newer site is neither read nor written over.
- Safari removes what a site keeps after seven days of use without a visit to it, except for one added to the home screen. That one starts empty: the camp's link is pasted into it.
- `sw.js` stays at the root, or it would not see the pages. To turn it off everywhere, remove it from the build: a browser drops a worker whose address answers 404, and the camps stay.

The postcard is the camp as an image: a tent for each homebrew, lit as on the page, its icon for a flag. The browser draws it on a canvas (`assets/postcard.js`), and saves it or hands it to the phone's share sheet. It is neither sent to the site nor counted.

The QR code holds the camp's link and nothing else, and is drawn by the page: no service is asked for it. [A camp](../docs/interoperability.md#a-camp) says what an app can do with it, and how a camp reaches a console.

## Weight

GitHub Pages takes a site of 1 GB. Fifteen languages multiply all that a page repeats, so a sheet's page only holds what must be read there, in each language: by a visitor in a hurry, a search engine, a link's preview, or someone without a script. The rest is written once:

| File | Holds |
|---|---|
| `app/<id>/sheet.json.gz` | the rest of a sheet: its captures, its numbers, `rest.html`, and its mountains |
| `author/<name>/sheet.json.gz` | an author's homebrews, as cards |
| `assets/slim.css` | the five style sheets of these pages, in one: one address to repeat, not five |
| `apps/<console>/rows.json` | a console's homebrews: what the filters read, and their rows |
| `<language>/finds/<console>.json` | the finds that follow the day's |
| `news/notes.json` | the authors' notes on the latest releases, as they wrote them |
| `<language>/words.json` | the texts these ask for, and how the language writes a day, a number and a size |
| `<language>/texts.json`, `<language>/found.json` | each homebrew's summary; the other words a search finds it by |
| `<language>/risks.json` | the documented risks and how to be safe, for the camp |
| `search/index.json`, `search/<language>.json` | the search over every console: the facts, then what each homebrew does |
| `near` in `sheet.json.gz` | what a variant with no sheets of its own says otherwise than the page it reads: `{the page's lang: {a text: the variant's}}` |
| `<language>/frame.js` | the header, the footer, the scripts and the audience counter of the slim pages, the part of their `<head>` that no search engine nor link preview reads, and the drawings of the categories and the grades |

[`tools/once.py`](../tools/once.py) says how a text to come is marked; `assets/once.js` fills it in. The same functions make both halves, called with a language or with `EVERY`, and a test compares the two in every language. These files are the site's own, not a format to read: other programs have `api/1/`.

`sheet.json.gz` is compressed in the site itself: GitHub Pages compresses what it sends, not what it stores. The browser opens it (`DecompressionStream`), or `assets/inflate.js` does for Safari before 16.4. Until it is there, `sheet.css` keeps the room of what is to come at the top of a sheet, so that nothing moves under a finger.

The icons, the captures and the picture of each shared link are not in the site: they are [served apart](../docs/assets.md), at `https://assets.bivouac.boreale.dev/`, and `build_site.py` names only those `have.json` says are there. A homebrew whose pictures are not published yet shows its drawn tile and the site's own picture for its link, until the next build. The pages' policy lets them show a picture from there (`img-src`) and read nothing from it (`connect-src` stays the site and the audience counter). `api/1/source.json` names that address too (`pictures`), so the site has no `pictures/` of its own.

`check_site.py` adds up the site's files, as GitHub counts a published site, and counts them: one more file for each homebrew costs as much as its bytes to send and to read again. It says what `AIM` homebrews like these would weigh and how many files they would be, how many more the site has room for before it stops, and what each language that has sheets of its own costs for a homebrew. All of it comes from the one reading of the folder it already did. It warns from 60% of the limit, or when a homebrew weighs more than `EACH`, and stops only at 95%: the index grows by itself, and a warning must not keep the site from being published. A page as long as the index (the authors, the news, every name of a console) only warns too when it loads too much. To add something to a sheet, ask first whether it must be in the page: there, it is written thirteen times.

**Two variants read their closest language's sheets.** Canada's French and Latin America's Spanish (`SHARED` in [`tools/site_parts.py`](../tools/site_parts.py)) differ from France's and Spain's by a few words: they have every other page of their own, but no sheets and no authors' pages. Brazil's Portuguese differs far more, and keeps its own.

- A variant's pages lead to the sheets of its closest language (`nearest()` for a page, `data-sheets` and `once.js` for what a script writes), and so do its feeds.
- There, `fr/frame.js` gives way to `fr-ca/frame.js`, both times, for a visitor who chose the variant in the menu or, with nothing chosen, whose browser asks for it before any other French: the menus, the words written once and the links to the other pages are then the variant's. `sheet.js` puts in the page the words the variant says otherwise: `near` in `sheet.json.gz`, which `build_site.py` finds by making the variant's page and comparing it with the one read (`differing()`). Without a script, the page is the closest language's.
- The menu of the languages names the variant on a sheet too, and leads to the same address: `lang.js` keeps the choice, and the frame follows it.
- For search engines a variant's sheet is no page: it is neither in the sitemap nor a canonical address, and `hreflang` answers `fr-CA` and `es-419` with the sheet read. `lang.js`, which reads those lines, still sends a visitor who chose a variant from an English sheet to the variant's folder; `assets/lost.js` leads from there, as from any address of before, to the sheet read.
- The copy of a camp kept without internet holds both `frame.js`.
- `tools/whole.py` puts such a page together as the variant's visitor sees it, and `check_site.py` reads one in each.

**How many languages have sheets of their own is that one setting**, `SHARED`: fifteen less those it names. Nothing else is to change. The build writes on the page of a lost address which variants read which language (`data-shared`, for `assets/lost.js`), and `VARIANTS` in the same file already says, for the three regional variants, what a browser's language looks like when it is theirs. Brazil's Portuguese can be added; a variant taken out has its own sheets again. Only a regional variant can read its closest language (`CLOSEST`): the build stops on anything else, since a sheet read in a language that is not the page's would say nothing to a search engine, a link's preview or a visitor without a script. The tests build the site with none, with those of today and with all three.

[`tools/grown.py`](../tools/grown.py) makes a copy of the data with as many homebrews as asked, 10,000 by default, twins of real ones: built and checked here, never published, it says what the site weighs and how long it takes with them, where `check_site.py` only multiplies.

## The first address

Until 2026-12-25 the site was at `https://boreale-labs.github.io/Bivouac/`. GitHub Pages sends every page of it to the same one here, as long as the repository keeps its name and its domain.

A browser keeps a camp for one address, so one pitched there is not here by itself. `sw.js` takes it along: the visitor's next page at the old address leads to the camp's page here, which offers to add it. That works for who came back to the site with a camp since the camp works without internet, as long as the old address redirects `api/1/versions.json` to the new one, on `https`. For the others, the camp's own link carries it over.
