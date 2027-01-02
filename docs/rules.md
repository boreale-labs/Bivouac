# The rules

What gets a sheet in Bivouac, what does not, and what a sheet claims. They are the same for every homebrew, Boréale's included, and for every console.

## What Bivouac is

An index. It describes homebrew and links to the file its author published. It hosts, copies and changes no program.

## To get in

- The source code is public, on GitHub: the code itself, not a page that describes the program or a folder of finished files. When a project keeps it elsewhere than on its main branch (another branch, an archive beside the release), that counts. The license is shown; a homebrew without a clear one can be listed, and its sheet says none was found.
- A tool is judged like a game: what unlocks a console, or works on the user's own games, gets in by the same rule.
- The file is published by its author, in a GitHub release.
- It installs without any of the files refused below.
- A person has read the request. Nothing is accepted automatically.
- A fork adds something to its original, and [its author's words or a commit show it](relations.md#what-a-fork-must-add).

## Refused

- Programs whose source code is not public, however well known.
- A published file or a repository that holds a commercial game or [what it is made of](#a-port-of-a-commercial-game), keys, firmware, sigpatches or tickets.
- Tools made to fetch sigpatches, keys or copied games.
- Shops of copied games: catalogues and download clients that list them, or come with the address of a site that offers them.
- Malware, and programs that send data without saying so.

Everything else is accepted when its source code is public, with [a warning](#what-a-sheet-warns-of) when it needs one. A tool that installs or reads files **the user provides** does not say where to find copied games, and its sheet does not either. Goldleaf, Sphaira, Awoo Installer and Boréale's own Pulka are judged by that same sentence, and so are the tools that copy the user's games from the console, mount, compress, convert or patch them.

A tool accepted for its main use can stay when it can also do something refused: Awoo Installer offers to fetch sigpatches, Apollo saves other people share. Its sheet does not present that function, and Bivouac never links to the files.

## Named, not listed

Some homebrew is published without its source code. It has no sheet. It can be named on [a page of its own](https://bivouac.boreale.dev/not-listed/), and by the search, so that who looks for it learns why it is not there ([`not-listed.json`](../not-listed.json)):

- **Say only what is known.** When the author writes that the source is not public, the page says so (`stated`). Otherwise it says that the repository holds no source code, and that the code may be public elsewhere. A project whose own pages point to its source is not named there.
- **Only for that reason.** What is refused for what it holds or does (keys, firmware, sigpatches, tickets, copied games, shops of them, malware) is not named: a name is enough to find it. So is a program whose source is closed and that comes with the address of such a shop, unless the maintainer decides otherwise for one that many people look for: its entry then says it (`shop`), and never gives the address. DBI is the only one (decision of 2026-12-30).
- **No link**: not to the project, not to a file, not to a proof. The entry has a name, its author, a device, what it does and the day its repository was read.
- **A warning first**: nobody can check what it does. One that unlocks a console says so too.
- **A person opens its repository first.** It is in no list, count or comparison, and no app reads it.
- An author who asks is removed, as from the index. The page links to [how to say that something is wrong](https://bivouac.boreale.dev/takedown/#wrong).

## A port of a commercial game

A game rebuilt for another console, from its own code (decompiled, recompiled) or on an engine written anew, is accepted when the user brings their own copy of the game. The published file may hold the game's rebuilt code. The same rule holds for every console and every television:

- **The source code of the port is public**, as for any homebrew. The files a tool draws from the user's copy need not be in it, when the project says how to make them.
- **No game data**, in the repository or in the published file: no picture, sound, film, text file, level or ROM, extracted or converted, and no original program. An icon and a launch picture alone do not keep a port out, nor do the captures its page shows.
- **The author asks for the user's own copy**, and neither gives nor links to another one. A port that downloads the game's files is refused.
- **What is in it was read**: the repository's tree and the list of what the published file holds. When that leaves a doubt, the port stays out.

Its sheet says `game`, and names the game in `needs`. That is not a risk, and it changes neither the level nor the grade.

## What a sheet warns of

Some homebrew can fetch, read or hold what belongs to others. It gets in, and its sheet says so before the download, in every language. `warns` ([the format](format.md)) names what applies:

| Kind | The homebrew |
|---|---|
| `game` | is a game that asks for the user's own copy of it |
| `copies` | runs game files: the copies its user made |
| `emulates` | emulates a console still on sale |
| `fetches` | downloads files that are not its author's |
| `firmware` | downloads or opens a console's system software |
| `keys` | reads protected keys, the console's or a game's |
| `borrowed` | holds pictures, sounds or names without a free license |
| `others` | copies or offers other players' saves and creations |
| `discs` | copies protected discs |
| `sources` | plays the sources its user adds |
| `channels` | comes with a list of public links to channels |

An emulator on its own says neither `copies` nor `firmware`, even when it runs the copies its user made or asks for the console's BIOS: it holds neither, and its user brings them. It says `emulates` for a console still on sale, and another kind when the emulator itself does what that kind names, such as downloading system software or reading keys.

No app installs such a file from here: in [the open source](source.md) it has no `install`, and an app opens the project's page. The sheet never explains how to get copies, and links to no page that offers them. A risk its author documents, such as a ban, is shown besides, with its proof. A ban is spoken of only for a console whose maker still runs an online service: not for the DS, the GameCube, the PlayStation 2 or the first Xbox.

## What unlocks a console

Custom firmware, homebrew enablers, the kernel patches that come with them, exploits and their launchers, bootloaders, and what starts another system or works before the console's own does: they are accepted on every console, with three conditions.

- **The sheet warns first.** It says `unlocks` ([the format](format.md)), and a line that opens stands before the download, in every language: the console may no longer start, its maker may ban it (where it still runs an online service), back up its storage and follow the project's guide. A [documented risk](quality.md#what-asks-for-care) is shown besides, with its proof.
- **No app installs it from here.** In [the open source](source.md), these files have no `install`: an app such as Pulka opens the project's page. Copied like a simple homebrew, such a file can stop a console from starting.
- **Bivouac explains no way to open a console.** The sheet leads to the project's own guide.

Nothing runs on a PSP, a PS3, a PS4, a PS5 or a PS Vita before it is unlocked: a sheet there names what its homebrew needs, and links to it when it has a sheet. A project without public source code is named, without a link.

## On a PS Vita

Homebrew for the PS Vita also runs on the PS TV unless its author says otherwise: both are one device here.

- **An app or a plugin.** An app is installed. A plugin is added to the system by hand, and changes how it works: one that loads in the kernel (`skprx`) can stop the console from starting. The sheet says which of the two it is.
- **A port that asks for a game's own files** is accepted like any other: it holds nothing of the game, and `needs` says whose files it wants.

## On a PSP or a PS3

- **PSP.** An app is one file, `EBOOT.PBP`, in a folder of its own on the memory stick; a plugin is a `.prx` that a custom firmware loads. Both need a custom firmware, or a loader the console starts first. A PS Vita opens a PSP homebrew too, inside Adrenaline: it is listed for the PSP alone, and for both when its author publishes a file for each.
- **PS2.** A program is an ELF file, opened from a memory card, a USB drive or the hard drive by a launcher, or started by what the console starts first; a disc image names its program in `SYSTEM.CNF`. Nothing starts on a console as it is sold: it takes a memory card prepared for it, a chip or a flaw of the system, and a sheet says in `needs` what its author asks for. What prepares such a card is listed when its code is public and its file holds nothing of the maker's: a file signed with the maker's keys, a copy of the system's menu or of its DVD player is refused. A loader of game discs is a launcher, and its sheet says that it runs copies of games.
- **PS3.** A package is installed, a program is opened from a file manager or sent over the network, and a plugin is loaded by a custom firmware. A sheet says in `needs` what its author asks for: a custom firmware, or PS3HEN on the consoles that take none.
- A custom firmware's own update file (`.pup`) holds the maker's system: it is refused, as are the maker's modules beside a program. A tool that builds one on a computer from the user's file is a companion.
- A theme alone, a pack of pictures or a list of cheats is not a homebrew.

## On a 3DS or a DS

- **3DS.** Nothing here runs on a console as it is sold: it needs custom firmware (Luma3DS), or at least the Homebrew Launcher. A sheet says what its file is (a title to install, a program for the launcher, a plugin of Luma3DS, or what starts before the system), and names in `needs` only what comes on top of that. When a release has the same program as a title and for the launcher, the sheet leads to the title.
- **DS.** A program opens from a flashcard, or on a DSi or a 3DS from a menu such as TWiLight Menu++. One that only runs on a DSi says so.
- A homebrew made for the DS is listed for the DS alone, though a 3DS can open it.
- A program made from a commercial game's own code follows [the same rule as elsewhere](#a-port-of-a-commercial-game).

## On a Wii U or a Wii

- **Wii U.** Nothing here runs on a console as it is sold: it needs a custom firmware, Aroma today, Tiramisu or the Homebrew Launcher before it. A sheet says what its file is (a program to open, a plugin or a module of Aroma, or a title to install), and names in `needs` only what comes on top of that.
- **Wii.** A program opens from the Homebrew Channel, which its user has installed; a title is installed by a WAD manager. A Wii U opens a Wii program too, in its Wii mode: such a homebrew is listed for the Wii alone, and for both when its author publishes a file for each.
- **GameCube.** It is a device of its own: a homebrew for both consoles has a file for each, and one for the GameCube alone is listed there. Nothing starts on a console as it is sold: it takes a game with a flaw and a memory card, a chip, or a drive replacement, and a sheet says in `needs` what its author asks for. A file for a memory card that holds a program is accepted; one that holds a player's saved game is not a homebrew. The console's own start-up code (IPL) is refused, alone or inside a file.
- A channel or a forwarder that holds a console maker's title, and a loader that offers copied games, are refused as everywhere. A loader that opens the copies its user made is accepted, with its warning.

## On an Xbox

Three devices, as their files differ: the first Xbox (2001), the Xbox 360, and the Xbox One with the Xbox Series, which open the same files.

- **Xbox and Xbox 360.** Nothing here runs on a console as it is sold: it needs to be unlocked first, by its user. A sheet says in `needs` what its author asks for besides. A homebrew for the first Xbox that a 360 can open is listed for the first alone.
- **Xbox One and Series.** An app is installed on a console in Developer Mode, which Microsoft offers. Only one its author offers for the Xbox is listed, or one whose project says that it runs there: an app for Windows alone is not a homebrew for a console.
- The files of the maker's own kits (XDK, GDK) are refused, in the repository as in the published file. A program built with them is judged like any other.
- A console's system, its boot code and a dump of its memory hold the maker's code: they are refused, alone or beside a program. A tool that works on the user's own copy is accepted.

## On a television

LG's televisions (webOS) and Samsung's (Tizen) take the apps of anyone who turns on Developer Mode, which the maker offers. Some homebrew asks for more: a *rooted* television, whose system lets a program do anything. A sheet names which of the two it needs, in `needs`.

- What roots a television unlocks it: the rule [above](#what-unlocks-a-console) applies.
- A player that reads the user's own playlists or server is accepted. One that comes with a list of public links says so ([`channels`](#what-a-sheet-warns-of)). One made to offer films or channels it has no right to, or that comes with the address of a site that does, is refused.
- A client for a public service (YouTube, Twitch) is accepted, as on a console. One made to watch paid content without paying is refused.
- An app its author only offers in the maker's store, or as a file without its source code, is not listed.

## The Steam Deck's plugins

The Steam Deck is a console of the catalogue, and what is listed for it are **plugins of Decky Loader**, not apps of their own: the list says so, and so does each sheet, with a link to Decky Loader's. Any whose source is public on GitHub, with a file its author published or a place in Decky's store, has a sheet. It says when the plugin has administrator rights (`root` in the `flags` of its `plugin.json`): a fact read in its source, not a reproach. A warning needs what any homebrew's needs: the author or the code says it. A plugin's file is not opened: its SHA-256 is GitHub's, and one that only Decky's store builds has none, with the version of its `package.json`. Programs for SteamOS that are no plugin are not listed. Neither are a plugin its author calls a prototype or has never run on a console, one whose code is still the template's, and [a fork that adds nothing](relations.md#what-a-fork-must-add). No companion or project of the lab is for the Steam Deck.

## Beside the catalogue

Two parts stand apart from the homebrews: they are in no list, count, search or comparison, and [the open source](source.md) does not hold them, so no app offers them. The same rule on source code holds.

- **The companions** run on a computer, a phone, a browser or a small board, and serve a console. Each says where it runs, for which console and what it needs. A program that only uses a console's controller on a computer is not one, nor is a library.
- **The lab** holds what its author has not finished: prototypes, trials, proofs of concept. Each says what is missing, in our words, with the author's own sentence and its address. It has no download button. When its author publishes a stable version after the day its sheet was read, the daily run asks for a new reading: it moves to the catalogue, or stays.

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

These words are for the Switch and the Switch 2. Homebrew for a 3DS, a DS, a Wii U, a Wii, a GameCube, a PSP, a PlayStation, an Xbox or a television carries no such mark, so its sheet has no answer of that kind. It says what the file is (a title, a package, an ELF program, a payload, plugins, an app's folder, or a television's package), which is checked in the file, in words that say what one does with it, and the system versions its author gives, quoted. When the author gives none, the sheet says so. What it needs to run, [`needs`](format.md), is named, and [the relations](relations.md) lead to its sheet when it has one.

**When it is read.** Every repository is looked at every day, and for a new release two or three times an hour. A homebrew is read in full, its file opened, when its sheet or its release changes, and once a week at least; its page says the day ([how](format.md#what-a-run-reads)).

"What it can reach" is read from the program's code. It says that the program holds the code to use a part of the console, never that it misuses it.

## Quality and risks

Each homebrew has a level and a grade out of five, worked out from facts anyone can check, never from an opinion: [the quality scale](quality.md). A documented risk is shown before the download, whatever the level. Only with a proof (the author's warning, an official advisory, a confirmed bug), and never as an accusation: it lowers no grade and no place in a list, since an author who says nothing would gain by it. What asks for care is marked from what a homebrew does, by the same signs for all ([the list](quality.md#what-asks-for-care)).

[Popularity](popularity.md) stands apart: it orders the lists, from GitHub's public counts, and says nothing of quality or safety.

What a homebrew needs, what replaces it and who made it are said with the author's own sentence, or worked out from facts: [the relations](relations.md).

## Pictures

A sheet shows the icon its program carries, and captures its author published in the repository, or shows in its README. The captures are taken by default, whatever the repository's license, and when they show a game or a console maker's logo. They are made smaller, credited with a link to the project, and served by Bivouac, so that opening a sheet calls no other site. One that shows someone's personal data is not taken: the sheet links to the author's page instead. Its author, or the owner of what it shows, has it removed or corrected on request, through [a removal request](https://bivouac.boreale.dev/takedown/). The icon is taken only from a repository with a license. A drawing of what a screen should look like is not presented as a capture. An icon that shows a console maker's logo is not either, nor the icon of another program that the file carries: the sheet has Bivouac's stand-in (`"logo": false`). An icon drawn in white on nothing gets a dark ground, so that it shows. An author who asks has the icon removed too, like the sheet, without giving a reason. Without an icon, the sheet has a stand-in drawn by Bivouac, plainly one: a small camp of its category, a stitched edge and the initial of its name.

Each capture says who made it, when, and of which version when it shows it. When a newer stable version came since, it says that too.

Some homebrew can also be built for a PC by its own project. Bivouac then makes its own captures ([how](../CONTRIBUTING.md#captures-made-by-bivouac)), with nothing of a console: no system file, no key, no game. They are marked as Bivouac's, and made again at each new version.

## Links

A sheet links to its project on GitHub, and to the manual the project itself names. A person opens it first: a page that offers any of the files refused above gets no link. A companion can also link to its ready-made web page, on the GitHub Pages of its repository's owner and nowhere else (`page`).

### Forum threads

A sheet can also lead to the threads where a homebrew is talked about. On GBAtemp only, for now: another forum, for the other consoles or the televisions, is a line in [`tools/threads.py`](../tools/threads.py) once someone has read its rules.

- **The author's thread first.** The project's own page on GitHub names it as its own, or the account that opened it has the name of the repository's owner or of a co-author the sheet names, and its first message leads to that repository.
- **A discussion** opened by someone else gets in only when the project's page names it.
- **It is opened and read first**, once, and the sheet has the day. The pages are read one at a time, on the maintainer's decision, through a service that loads a page for a program. A first message that offers a file refused above, or leads to one, gets no link. The replies are not Bivouac's to vouch for, and the sheet says that these pages can change.
- The sheet has the link, the thread's title, whose it is and that day. No text of the forum, no summary, no count of messages or views.
- Every sheet follows the same rule, Boréale's own included.

**A thread that is gone.** GBAtemp's `robots.txt` lets threads be read, but the forum answers programs with a check meant for browsers. The service above gets the page all the same, so it serves only for that one reading: nothing that runs on its own asks the forum anything. The daily run looks where it can: it reports a thread the project's page no longer names, and one that nobody has opened for 180 days. A person then opens it, and writes the new day or removes the link.

## Correct, withdraw

- **An author corrects** their sheet with a pull request or an issue.
- **An author withdraws** it with an issue from the account that owns the repository, without giving a reason. The sheet leaves the site at once, before anyone has read the issue. A person then removes it for good, and the repository enters [`withdrawn.json`](../withdrawn.json) so that nobody adds it again.
- **How an author is known**: the issue comes from the account that owns the repository, or from a public member of the organization that does. Failing that, from whoever creates in that repository the branch the issue's answer names, which takes the right to write to it.
- **A rights holder** opens an issue. The sheet is taken down first and discussed after.
- **A repository that disappears or changes name** hides its homebrew until a person has looked at it again.

## Other catalogues

No text, picture or data is taken from another catalogue. Each sheet is written from the project's own repository. They help to find projects, never to describe them.
