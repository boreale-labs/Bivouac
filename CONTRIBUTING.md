# Contributing

- **Propose a homebrew**: [an issue](https://github.com/boreale-labs/Bivouac/issues/new/choose), or a pull request that adds `apps/<id>.json` ([its format](docs/format.md)). Read [the rules](docs/rules.md) first.
- **Correct or withdraw a sheet**: the same page has a form for each.

Before a pull request:

```sh
python3 tools/check.py
python3 -m unittest discover -s tests
GITHUB_TOKEN=$(gh auth token) python3 tools/collect.py out --only <id>
```

The last one reads your homebrew as the daily run does. CI runs all three. A new sheet is written in English; its summary's translations, in [`site/summaries/`](site/summaries/), are welcome but not required: the site shows the English one meanwhile.

Titles are [conventional commits](https://www.conventionalcommits.org) with a scope: `feat(apps): add Lamp`, `fix(apps): …`, `fix(collect): …`. Pull requests are squashed.

A security problem goes to a [private advisory](https://github.com/boreale-labs/Bivouac/security/advisories/new), not an issue.
