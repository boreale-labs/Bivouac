# The pictures, served apart

The icons, the captures and the picture of each sheet's shared link are not part of Bivouac's website: they are
served at `https://assets.bivouac.boreale.dev/`, the GitHub Pages of
[boreale-labs/bivouac-assets](https://github.com/boreale-labs/bivouac-assets). GitHub Pages stops at 1 GB for a site,
and these files grow with every homebrew: apart, they have their own.

| Address | What it is |
|---|---|
| `pictures/<id>/icon.webp` | a homebrew's icon |
| `pictures/<id>/<n>.webp`, `<n>-small.webp`, `own-<n>.webp` | its captures, whole and 640 pixels wide |
| `share/<id>.jpg` | the picture shown for a link to its sheet |
| `have.json` | what is published: the site names nothing else |

The paths are those of [index.json](format.md) (`pictures`), which stays whole on the `data` branch with its pictures.
They belong to the authors of each homebrew: [the rules](rules.md#pictures) say which are taken, and each sheet credits
its own.

## Who reads them

- **The pages** of the website, for every icon and capture, and each sheet's `og:image`. They name a picture only when
  `have.json` lists it: one that is not published yet is not shown, and the sheet's link takes the site's own picture.
- **The camp without internet** keeps the icons of its homebrews in the browser, and **the postcard** draws them on a
  canvas. Both read them as another site's: GitHub Pages answers `Access-Control-Allow-Origin: *`, and the
  publication checks that it still does.
- **`api/1/source.json`** gives this address as `pictures`: an app or a Lantern Bridge that reads the source takes
  the icons and the captures from here. The website has no copy of them. A reader from before a source could name
  another host (a Lantern Bridge older than 2026-12-26) finds no picture and shows the homebrew without one.

A link shared before 2026-12-27 keeps working: its preview is read again from the sheet, which names the new address.
A service that kept the old address of the picture itself (`bivouac.boreale.dev/share/<id>.jpg`) finds nothing there:
GitHub Pages cannot redirect a file.

## How it is published

That repository holds no picture and no history of them. Its workflow checks out this one and the `data` branch,
runs `tools/assets.py build`, and publishes the folder as a GitHub Pages artifact: each publication replaces the last.
It starts on a schedule and when Bivouac's website asks for it, and stops at once when `have.json` already carries
the `stamp` that `tools/assets.py stamp` works out: the pictures themselves, what each shared link's picture shows
(name, consoles, author, colours, whether it is up to date) and the files that draw it. The day and the stars change
every day and publish nothing.

```
python3 tools/assets.py build <out-dir> <data-dir>
python3 tools/assets.py stamp <data-dir>
python3 tools/assets.py missing <have.json> <data-dir>
```

## have.json

| Field | What it is |
|---|---|
| `schema` | `1`. A reader that finds a later one reads nothing of it: every picture is missing for it |
| `date` | the day of the index it was made from |
| `stamp` | what says that nothing is to be published again |
| `pictures` | for each homebrew that has some, the names of its files in `pictures/<id>/` |
| `share` | the ids of the homebrews whose shared link has its picture |

A field may be added; one that changes its meaning takes `schema` 2.

## The games' covers

A sheet shows the cover of the games a homebrew was made for (`games[].cover`, from Atlas). Box art is its
owner's: it is never copied here. The visitor's browser asks [wsrv.nl](https://wsrv.nl/), an image proxy in the
European Union, which asks IGDB or Steam, so neither sees the visitor. Without a cover, the card shows the
game's first letter.
