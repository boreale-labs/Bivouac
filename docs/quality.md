# The quality grade

What counts in the grade of a homebrew, how each answer is found, how the grade follows, and how what asks for care is shown. The rules are in [`tools/quality.py`](../tools/quality.py), and the daily run applies them to every sheet, Boréale's included. The site explains them to users on its [quality page](https://bivouac.boreale.dev/quality/).

## Four answers

| Answer | When |
|---|---|
| `met` | the fact was read at its source |
| `missing` | the fact was looked for, and is not there |
| `exempt` | the rule makes no sense for this homebrew; it holds nothing back |
| `unknown` | it could not be read, or nobody has read it yet. It does not count, and the sheet says that the author is not at fault |

There is no average and no opinion. Every answer has an address where anyone can check it, when there is one to give.

On a sheet and in the comparison, each answer is said by its own sentence: `rule_q_<rule>` when it is met, `rule_no_<rule>` when it is missing, `rule_unknown_<rule>` when it is not known. A line that is not followed never reads as a yes, and an unknown one says that nobody knows, not that the thing is missing. A sentence that speaks of "the file" has a `_many` form for a homebrew with several. A new rule comes with these sentences in every language of `site/i18n/` (a test says so). The quality page lists what counts, so it keeps the `rule_q_` sentences alone.

## The grade out of five

Eight rules count for one or two points. The grade is the share of the points followed among those answered yes or no: an answer nobody has, or a rule that makes no sense here, counts neither way.

| Points | Rules |
|---|---|
| 2 | `current`, `tended`, `answers`, `license` |
| 1 | `reports`, `built`, `stable`, `notes` |
| 0, told on the sheet | `fingerprint`, `firmware`, `guarded` |

One rule weighs more where its risk is bigger: `guarded` counts for 1 point for a homebrew with a PS4 or PS5 file, where an open door gives away an unlocked console. Each console has its own criteria: `current` is asked on Switch and Switch 2 alone, and the page of the scale shows for each console what counts there.

| Grade | Word | When |
|---|---|---|
| 5 | Excellent | every known point followed, `built` included |
| 4 | Very good | 90% of the known points or more |
| 3 | Good | 70% or more |
| 2 | Fair | 50% or more; also the most for a file that may crash (`current` missing) or an archived repository |
| 1 | Basic | less |
| `0` | Not rated yet | the repository's life is not read yet (`reports` unknown), or fewer than 4 points are known |

The grade is worked out (`grade()`), never set by hand. It is drawn the same way in the lists, on the sheets and where homebrews are compared, and reads without its colour.

The index also keeps a `level` word (`valley`, `trail` for 3, `ridge` for 4, `summit` for 5), and one on each rule, for those who read them from before the points.

## The rules

| Rule | Met when | Otherwise |
|---|---|---|
| `fingerprint` | GitHub publishes the SHA-256 of the file, the one Bivouac computed | unknown: GitHub publishes it only for files sent since mid-2025 |
| `built` | GitHub Actions uploaded the file to the release, or GitHub holds a build attestation for it, verified ([the format](format.md)) | missing |
| `guarded` | what it opens to the network asks for a password or a pairing (`touches.listens`) | missing when open; exempt when it opens nothing; unknown when nobody has read its code |
| `current` | the file is [up to date](rules.md#what-a-sheet-claims) (Switch and Switch 2) | missing when it may crash; unknown when not verifiable; exempt on every other device |
| `firmware` | its author gives the system versions it is for (PS3, PS4, PS5, PS Vita, Xbox One and Series, webOS and Tizen) | unknown; exempt on a Switch, where `current` answers, and on a 3DS, a DS, a Wii U, a Wii, a GameCube, a PS2, a PSP, an Xbox or an Xbox 360, whose system no longer changes |
| `stable` | the release shown is not a pre-release | missing |
| `reports` | the repository has open issues or discussions, and is not archived | missing |
| `tended` | the code changed in the last 548 days, or at most 5 issues are open: a finished project is not an abandoned one | missing, and always when archived |
| `answers` | of the last 30 issues, those others opened more than a month ago: at least half have an answer or are closed | missing; exempt when there are none |
| `license` | GitHub finds a license | missing |
| `notes` | the author described the release | missing |

Performance is not rated. Bivouac runs no program, so any figure would be made up.

## What asks for care

Two things are told before the download, and neither counts in the grade.

**What it does.** The same signs for every homebrew, read in what it does and never in what its author admits (`deep()`):

| `deep` | When |
|---|---|
| `start` | it unlocks the console, starts it another way or works before its system does (`unlocks`) |
| `firmware` | it handles the console's own system software (`warns`) |
| `hardware` | it drives the fan, or is a system tool that changes the clocks |
| `system` | its code changes the system's files (`touches`) |

A card has one small neutral sign for all four. The sheet says which one it is, in a line that opens on what can go wrong and how to be safe. When nobody has read the code, nothing is guessed: no sign is not a promise, and the sheet says that the code has not been read.

A page open to the network without a password (`touches.listens`) is told in the same place, for everyone.

**What is documented.** A risk with its proof, on the sheet, among the same lines. An author who explains a risk and how to avoid it helps the user, so it costs them nothing: it does not mark their card, does not move them down a list, does not keep them off a shelf and does not change their grade. Another tool of the same kind may only have said nothing.

| `risks[].kind` | What can happen |
|---|---|
| `brick` | the console may not start again, or its storage may be damaged |
| `crash` | the console or the homebrew may freeze or stop |
| `security` | someone else could reach the user's files or console |

A risk enters a sheet (`risks`, [the format](format.md)) only with a proof: its author's own warning, an official advisory or a confirmed bug. It says what can happen, to which versions and how to be safe, without blaming anyone. No proof, no risk: a suspicion is not written down. A security hole its author does not know of yet is reported to them in private first.

It is removed once fixed. The daily run looks for the sentence it rests on in the project's README, and reports the sheet when the sentence is gone, so that a person reads it again.

One risk is read in the file itself: a Switch homebrew that [may crash](rules.md#what-a-sheet-claims) shows it until a release is built again.

## What it changes on the console

`touches` says what was found in the source code: what it changes beyond its own files, and whether it listens to the network, each with the file, the line and the commit. The furthest of the changes is its `reach`:

| Reach | Changes |
|---|---|
| `storage` | the system's files, installed titles, a tile on the home screen |
| `data` | accounts, saves, settings |
| `running` | the home menu from the SD card, background programs, system services, memory, clocks |
| `files` | nothing found beyond its own files |

Before a homebrew that changes the system's files or installs titles, the sheet advises to back up the console's storage (NAND) on a Switch, and the saves on a PlayStation; before one that changes saves or accounts, the saves.

This is a search for the calls that change the console, not an audit: a submodule or a file that is not in the repository is not covered. It does not count in the grade, and a sheet where it has not been done, or where the answer is not sure, says that it is not known. It is not a risk either: an installer has to install. Only a change of the system's own files gives [the sign](#what-asks-for-care).

## When the scale changes

A rule added, removed, weighed or read in another way moves grades without anything new in the homebrews. Raise `SCALE` in `tools/quality.py` in the same change: that day's moves are then left out of [the journal](format.md).

## What the grade does not say

A high grade does not prove that a homebrew is safe, and a low one does not mean that it is dangerous. Many of the lowest are small finished tools without a license.

## Contest an answer

An author corrects the fact in the project, or in the sheet with a pull request or an issue ([the rules](rules.md#correct-withdraw)). A corrected sheet is read at once and its grade follows; a fact corrected in the project is seen when the homebrew is next read in full, at its next release or within a week.
