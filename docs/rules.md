# The rules

What gets a sheet in Bivouac, what does not, and what a sheet claims. They are the same for every homebrew, Boréale's included.

## What Bivouac is

An index. It describes homebrew and links to the file its author published. It hosts, copies and changes no program.

## To get in

- The source code is public. The license is shown; a homebrew without a clear one can be listed, and its sheet says none was found.
- The file is published by its author, in a GitHub release.
- It installs without any of the files refused below.
- A person has read the request. Nothing is accepted automatically.

## Refused

- Firmware, keys, sigpatches, tickets, game files, other people's saves, and tools that fetch them.
- Links to shops of copied games, and programs that come with the address of one.
- Tools whose main use is to extract keys.
- What unlocks a console, whichever it is: custom firmware, homebrew enablers, the kernel patches that come with them, exploits and their launchers, bootloaders, and what starts another system in place of the console's own.
- On a Switch, loaders that run copies of games. For a PlayStation, see [what is accepted there](#on-a-playstation).
- Emulators of the consoles listed here: Switch, Switch 2, PS4 and PS5.
- Ports that come with a commercial game's files, or with its code recompiled. A port on a rebuilt engine that asks for the user's own files is accepted.
- On a PlayStation too: catalogues and download clients that list copied games, or name sites that offer them.
- Malware, and programs that send data without saying so.

A tool that installs or reads files **the user provides** is accepted if it does not say where to find copied games. Goldleaf, Sphaira, Awoo Installer and Boréale's own Pulka are judged by that same sentence.

One exception, for sigpatches only: a tool accepted for its main use can stay when it also offers to fetch them, as Awoo Installer does. Its sheet does not present that function, and Bivouac never links to the files. A tool made for fetching them is still refused.

## On a PlayStation

Nothing runs on a PS4 or a PS5 before it is unlocked. What unlocks it is refused like a Switch's custom firmware: a sheet names what its homebrew needs, without a link, and explains no way to open a console. These are accepted:

- **What starts programs on a console already unlocked**: ELF loaders, payload menus and homebrew stores.
- **What works on the user's own games**: tools that copy them from the console, mount, compress, convert or patch them, or install packages the user has. They are judged by the sentence above: they do not say where to find copied games.
- **What fetches a game's official updates** from Sony's servers, for a game already on the console.
- **A tool accepted for its main use** that can also do something refused, such as Apollo, which can fetch saves other people share. Its sheet does not present that function.

Their sheets put the documented risks before the download, like every other.

## Boréale's own apps

Same checks, same order in every list, and "by Boréale" on their sheet. Never put forward. An app without a published release is not listed.

## What a sheet claims

| Words | Exact condition |
|---|---|
| Up to date | every program read in the file carries libnx's `LNY2` mark |
| May crash | at least one program was read, was built with libnx, and does not carry it |
| Not verifiable | the file could not be read, or a program was not built with libnx's start code |

Never "compatible", "safe" or "virus-free": none of these checks proves it.

The mark exists because system 21.0.0 started to write to memory homebrew used. [Atmosphère 1.10.0's notes](https://github.com/Atmosphere-NX/Atmosphere/blob/master/docs/changelog.md) say that any homebrew may have to be recompiled with libnx 4.10 or later, or it may crash. libnx has marked the programs it builds [since that change](https://github.com/switchbrew/libnx/commit/2779011f7d1f8b1c321d5749d23db064c38fd579). A program without the mark *can* crash; many still work. Nobody at Bivouac has run them.

These words are for the Switch and the Switch 2. A PlayStation homebrew carries no such mark, so its sheet has no answer of that kind. It says what the file is (a package, an ELF program, a payload, plugins or an app's folder), which is checked in the file, in words that say what one does with it, and the system versions its author gives, quoted. When the author gives none, the sheet says so. What it needs to run, [`needs`](format.md), is named, and [the relations](relations.md) lead to its sheet when it has one.

"What it can reach" is read from the program's code. It says that the program holds the code to use a part of the console, never that it misuses it.

## Quality and risks

Each homebrew has a level, worked out from facts anyone can check, never from an opinion: [the quality scale](quality.md). A documented risk is shown before the download, whatever the level. Only with a proof (the author's warning, an official advisory, a confirmed bug), and never as an accusation.

What a homebrew needs, what replaces it and who made it are said with the author's own sentence, or worked out from facts: [the relations](relations.md).

## Pictures

A sheet shows the icon its program carries, and captures its author published in the repository, or shows in its README. Only when that repository has a license: failing that, the sheet links to the page where the author shows them. They are made smaller, credited with a link to the project, and served by Bivouac, so that opening a sheet calls no other site. A capture showing a commercial game, a console maker's logo or someone's personal data is not taken: again, the sheet links to the author's page. A drawing of what a screen should look like is not presented as a capture. An icon that shows a console maker's logo is not either: the sheet has Bivouac's tile (`"logo": false`). An author who asks has them removed, like the sheet, without giving a reason. Without a picture, the sheet has a tile drawn by Bivouac.

Each capture says who made it, when, and of which version when it shows it. When a newer stable version came since, it says that too.

Some homebrew can also be built for a PC by its own project. Bivouac then makes its own captures ([how](../CONTRIBUTING.md#captures-made-by-bivouac)), with nothing of a console: no system file, no key, no game. They are marked as Bivouac's, and made again at each new version.

## Links

A sheet links to its project on GitHub, and to the manual the project itself names. A person opens it first: a page that offers any of the files refused above gets no link.

## Correct, withdraw

- **An author corrects** their sheet with a pull request or an issue.
- **An author withdraws** it with an issue from the account that owns the repository, without giving a reason. The sheet leaves the site at once, before anyone has read the issue. A person then removes it for good, and the repository enters [`withdrawn.json`](../withdrawn.json) so that nobody adds it again.
- **How an author is known**: the issue comes from the account that owns the repository, or from a public member of the organization that does. Failing that, from whoever creates in that repository the branch the issue's answer names, which takes the right to write to it.
- **A rights holder** opens an issue. The sheet is taken down first and discussed after.
- **A repository that disappears or changes name** hides its homebrew until a person has looked at it again.

## Other catalogues

No text, picture or data is taken from another catalogue. Each sheet is written from the project's own repository. For the 3DS and the DS, see [Universal-DB](https://db.universal-team.net); for the Wii, [Open Shop Channel](https://oscwii.org).
