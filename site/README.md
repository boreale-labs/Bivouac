# Bivouac's website

Served at `https://boreale-labs.github.io/Bivouac/` until `bivouac.boreale.dev` is set. Every link inside it is relative, so it works at both; the build asks GitHub Pages for its address.

## Build and checks

```sh
git submodule update --init                # library/boreale-site, what Boréale's sites share
git clone --depth 1 -b data https://github.com/boreale-labs/Bivouac data
python3 tools/build_site.py build data     # the pages, a list for each console and a sheet for each homebrew, in 15 languages
python3 tools/check_site.py build          # links, texts, policy; warns of a summary with no translation
python3 -m http.server -d build
python3 library/boreale-site/tools/site_layout.py build --skip app --extra app/sphaira/   # phones to desktop (Playwright)
```

[`site.yml`](../.github/workflows/site.yml) publishes it after each daily run, at each push to `main` that touches it, and on demand. A pull request that touches it runs the same build and checks.

## Files

| Path | Content |
|---|---|
| `template.html` | every page's frame |
| `home.html`, `apps.html`, `list.html`, `sheet.html`, `quality.html`, `how.html`, `author.html`, `authors.html`, `yours.html` | the home page, the choice of a console, a console's list, a homebrew's sheet, the quality scale, how we check, an author and all of them, the page for authors who want a change |
| `assets/site.css`, `assets/site.js` | what is Bivouac's own over boreale-site's look; the filters, the console remembered, the dates, a capture opened whole |
| `assets/sheet.css` | a sheet's own look, loaded there only |
| `i18n/<language>.json` | the texts, the same keys in each |
| `summaries/<language>.json` | what each homebrew does, by the English text of its sheet; `fr-CA`, `es-419` and `pt-BR` hold only what differs from `fr`, `es` and `pt` |
| `api/` | the JSON Schemas of [the open format](../docs/source.md), served under `api/1/schema/`; the rest of `api/1/` is made by [`tools/own_source.py`](../tools/own_source.py) |
| `assets/social/` | the share images, made by boreale-site's `tools/share_images.py` |

The pages are put together by [`tools/build_site.py`](../tools/build_site.py), the sheets by [`tools/sheet_page.py`](../tools/sheet_page.py), the levels, the risks and their page by [`tools/quality_page.py`](../tools/quality_page.py), what homebrews are to each other and the authors by [`tools/relations_page.py`](../tools/relations_page.py), with what they all use in [`tools/site_parts.py`](../tools/site_parts.py). The drawings (the camp, the tents, the categories' tiles, a sheet's mountains, the console) are in [`tools/site_art.py`](../tools/site_art.py). A homebrew's own icon and captures come with the data ([the rules](../docs/rules.md#pictures)).

The mark and the icons (`branding/`, `assets/marks/bivouac.svg`, `assets/favicon.*`, `assets/icon-*.png`, `assets/apple-touch-icon.png`) come from [Boréale's brand kit](https://github.com/boreale-labs/boreale/tree/main/branding), copied by its `tools/sync_branding.py`: change them there.

## Rules

- A page says what the file says, never more: "up to date", "may crash", "not verifiable" ([rules](../docs/rules.md)).
- Every download goes to the author's file on GitHub. The build stops on any other address.
- Notes are shown without their links, in the index's blocks ([`notes.py`](../tools/notes.py)): their text is escaped, and the only tags are the build's own.
- A sheet's colour is its icon's hue, one of `sheet.css`'s classes: the pages' policy allows no style of their own. Its mountains come from its id, so they stay the same.
- What a homebrew "can reach" is what its code holds, not what it does: the sheet says so, and a block with nothing to say is not there.
- A relation between two homebrews links to its proof, or says that it is an alternative ([the relations](../docs/relations.md)).
- A documented risk is shown before the download and on every card, whatever the level ([the scale](../docs/quality.md)). Neither a level nor a risk is told by its colour alone.
- Each console has its own list (`apps/<console>/`), never mixed with another. One more console is a line in `CONSOLES` of `tools/site_parts.py`, `tools/sheets.py` and `tools/table.py`, and its name in the proposal form.
- “Up to date” and “may crash” are for the Switch and the Switch 2 (`MARKED`). A PlayStation sheet says what its file is and quotes its author on the system versions.
- Without script, a catalogue is the whole list and each page reads whole.

## When bivouac.boreale.dev is set

1. Settings › Pages: the custom domain, then *Enforce HTTPS*. Run the `site` workflow: the new address is read from there.
2. boreale-site names Bivouac (`sites.json`, `assets/marks/`, `i18n/`). With that commit in the submodule, remove here `ENTRY` and `groups()` of `tools/build_site.py`, `assets/marks/bivouac.svg` and the `sites_bivouac` texts.
3. The address in the two READMEs, the repository's website field and `boreale.dev`.
