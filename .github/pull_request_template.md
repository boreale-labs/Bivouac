<!--
The title must be a conventional commit with a scope (feat(apps): …, fix(collect): …,
docs(readme): …): CI checks it, and the squash merge makes it the commit subject.
-->

## At a glance

<!-- One or two sentences: what changes, for someone who has not seen the diff. -->

## Why

<!-- The reason, and the issue it closes, if any. -->

## What changes

<!-- For a sheet: the homebrew, its repository, and whether you are its author. -->

## Checked

- [ ] `python3 tools/check.py` and `python3 -m unittest discover -s tests` pass
- [ ] Every new sheet follows [the rules](docs/rules.md): public source, a file published by its author, nothing on the refused list
- [ ] Every fact comes from the project's own repository, and nothing is copied from another catalogue

## Campers page

<!-- Optional, unticked by default: tick it to be thanked by name on the site. -->

- [ ] Name me on Bivouac's campers page

Merge: squash
