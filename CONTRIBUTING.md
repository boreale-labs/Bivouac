# Contributing

- **Propose a homebrew**: [an issue](https://github.com/boreale-labs/Bivouac/issues/new/choose), or a pull request that adds `apps/<family>/<console>/<range>/<id>.json`, such as `apps/nintendo/switch/i-o/lamp.json` ([its format](docs/format.md), [its folder](docs/format.md#its-folder)). Read [the rules](docs/rules.md) first.
- **Propose a collection**: a few homebrews picked for one occasion, in `collections/<id>.json` ([how](docs/collections.md)).
- **Correct or withdraw a sheet**: the same page has a form for each.

Each form gets an answer within a minute or two ([`issues.yml`](.github/workflows/issues.yml)): whether the account is the author's, what is missing, and for a proposal a first draft of its sheet. Edit the issue or comment on it, and the answer is made again. A person does the rest.

Before a pull request:

```sh
python3 tools/check.py
python3 -m unittest discover -s tests
GITHUB_TOKEN=$(gh auth token) python3 tools/collect.py out --only <id>
```

The last one reads your homebrew as the daily run does. CI runs all three. A new sheet is written in English; its summary's translations, in [`site/summaries/`](site/summaries/), are welcome but not required: the site shows the English one meanwhile.

## Captures made by Bivouac

A homebrew that its own project can also build for a PC may have a recipe, `tools/captures/<id>.sh`. [`captures.yml`](.github/workflows/captures.yml) runs it at each new version, after the daily run, and the next daily run shows the result.

- It runs with bash in the project's source, at the version of the index, on a screen of 1280 by 720, and leaves one to four PNG in `$OUT`, numbered from 1 (`snap 1`). `start`, `stop`, `keys` and `snap` are in [`common.bash`](tools/captures/common.bash).
- `# packages:` lists the Ubuntu packages it needs.
- Nothing of a console goes in it: no system file, no key, no game. The games and the names on screen are made up, or come with the project.
- One that fails leaves the last captures on the sheet, with their version.

```sh
git archive origin/data index.json | tar -x -C data
python3 tools/capture.py out --data data --only fake-08     # needs Pillow, xvfb and the recipe's packages
```

## Take down a sheet

What can be asked, and how, is on [the site](https://bivouac.boreale.dev/takedown/). To take down a sheet, `python3 tools/withdraw.py <id> <issue>`: it removes the sheet and its translations, and keeps its repository out. The pull request closes the issue.

Titles are [conventional commits](https://www.conventionalcommits.org) with a scope: `feat(apps): add Lamp`, `fix(apps): …`, `fix(collect): …`. Pull requests are squashed.

A security problem goes to a [private advisory](https://github.com/boreale-labs/Bivouac/security/advisories/new), not an issue.
