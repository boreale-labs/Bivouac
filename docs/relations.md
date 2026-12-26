# How homebrews relate

A sheet shows what a homebrew needs, what works with it, what cannot be installed beside it, what takes its place, which forks add something, and what does the same. Each relation is either written by its author, with the sentence that says so, or worked out from facts every day by [`tools/relations.py`](../tools/relations.py). Bivouac supposes none.

## Written in a sheet

```json
"relations": [
  {
    "kind": "needs",
    "to": ["nx-ovlloader", "nx-ovlloader-werwolv"],
    "quote": "Its author's sentence, word for word",
    "source": "https://github.com/<owner>/<name>/blob/<commit>/README.md?plain=1#L12"
  }
]
```

| `kind` | Written in the sheet of | Means |
|---|---|---|
| `needs` | the one that needs | it does not work without; several ids: any one of them is enough |
| `works_with` | either | its author says that they go together |
| `conflicts` | either | an author says not to install both |
| `successor` | the one that ended | its author names what replaces it |
| `stands_in_for` | the newer one | its author says that it takes the other's place, as it is |
| `port_of` | the port | made from someone else's project, for another console or system |
| `fork_of` | the fork | made from someone else's project for the same console, with something of its own: `adds` |
| `same_project` | either | the same account makes it for another console, in another repository |

- `to` is a list of ids, or `{name, url}` for a project with no sheet. `url` is on GitHub, or left out: a project without public source code is named, never linked ([the rules](rules.md)).
- `quote` has 200 characters at most. `source` is an address on GitHub that does not move: a file at a commit, a commit, an issue, a release. The daily run looks for the sentence again, and reports one that is no longer there.
- One direction is enough: the other is worked out.
- A port or a fork by someone else is a homebrew of its own, with its own author. It is never presented as a version of the original.
- `adds`, for a `fork_of` only, says in English what the fork has and its original has not: 100 characters at most, no full stop. It is translated in `site/summaries/`. `quote` proves it: the fork's author says it, or a commit shows it.

### What a fork must add

A function, a fix, a console or a system version its original does not have, or upkeep when the original has none. A fork that only compiles the same code again, changes a name or an icon, or is behind its original, has no sheet. Neither has one whose change went into the original since. Look at the original's own words before writing `adds`: it may have the function too.

The fork's sheet says under its name what it is a fork of; the original's sheet lists its forks, whether it is maintained or not, those that hold up best first. Bivouac does not say which one to take.

`authors[]`, `{login, quote, source}`, names those who made it with the owner of the repository. Someone who sent a fix is not an author: the project has to say so.

`purposes[]` says what one uses it for, from a closed list (`PURPOSES` in [`tools/sheets.py`](../tools/sheets.py)). Take the narrowest that is true, the main one first: the site's search and "Where to begin" [read them](../site/README.md#finding-by-need). A new one needs its words in each file of `site/purposes/`.

## Worked out every day

### Whether it is maintained

| `upkeep.state` | When |
|---|---|
| `archived` | its author archived the repository |
| `unmaintained` | its author names a successor, or the scale's upkeep rule is missed: long without a change, with reports waiting |
| `finished` | long without a change, and nobody waits: it does what it should, and is not abandoned |
| `active` | a change within the last eighteen months |
| `unknown` | GitHub did not say |

### What to use instead

Shown near the top of a sheet when it is `archived` or `unmaintained`, or when its file may crash on the current system. Each says by what right it is there, in this order:

1. `successor`: its author names it;
2. `fork`: a fork of it, in Bivouac, still maintained;
3. `stand_in`: the author of the other one says that it takes its place;
4. `alternative`: a different project, with at least a third of their purposes in common, still maintained. Up to four in all.

Each shows its own state, its level and its documented risks. When it is itself archived or no longer maintained, the sheet says so beside it, and so do the camp and the page that reads a memory card: a successor may have ended too.

When we know of none, the sheet says that too.

### Similar

Those that share a purpose and a console. The order is the [quality scale](quality.md) first: one that is maintained and does not crash, then the highest level, then the lightest documented risks. How close their purposes are comes after. Twelve at most, without what it needs, what needs it, its forks nor its original. From there, a button puts the homebrew [side by side](../site/README.md#comparing) with the first two.

### Conflicts

Two background programs with the same number: the console keeps only one. It is read in the files.

## In the index

`links` in [`index.json`](format.md), each list in the order to show:

| List | Each of |
|---|---|
| `needs` | `{any, quote, source}`: one of `any` is enough |
| `needed_by` | `{id, one_of}`; `one_of` is `true` when another would do |
| `works_with` | `{id, quote, source}` |
| `conflicts` | `{id, quote, source}`, or `{id, same_module, computed}` |
| `replacements` | `{id, how}` with `quote` and `source`, or `computed` |
| `replaces` | `{id, how}`: the ones it replaces |
| `similar`, `versions`, `ports` | `{id}` |
| `port_of` | `{id, quote, source}` |
| `fork_of`, `forks` | `{id, adds, quote, source}`: `adds` is what the fork has more, in both |

`{name, url}` stands in place of `id` for a project with no sheet; `url` may be absent. An `id` is always in the same index. `computed` marks what no author wrote.

## Authors

Each account with two homebrews or more has a page, `author/<login>/` (the name of the others leads to their GitHub account): its homebrews, its forks and ports of others' projects, and those of other accounts it took part in. An account that changed name is in `authors.json`, and its former address leads to the new one.
