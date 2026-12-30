# Popularity

How Bivouac works out how many people follow and download a homebrew, what its lists do with it, and what it does not say. The code is in [`tools/popularity.py`](../tools/popularity.py), and the daily run applies it to every sheet, Boréale's included, in the same way. The search orders what answers equally well by downloads, or by these points when they are worth more, a point counting as ten downloads: a file nobody downloads from its releases is not last for that.

It is not a rating. A popular homebrew can be risky, and a very good one can be known by ten people. Popularity counts for nothing in [the quality scale](quality.md), nor the scale in it.

## What is read

Only counts that GitHub publishes for every public repository:

| Count | Read |
|---|---|
| Stars | every day, for every homebrew |
| New stars, day by day, over 28 days | from GitHub's star history, up to 300 repositories and five minutes a run: those never read first, then those read the longest ago. In between, the stars that came since are added, every day. Not asked under 5 stars |
| Downloads of the files the sheet names | each time the homebrew is [read in full](format.md#what-a-run-reads), at each new release and once a week at least, for the last 20 releases; with [the repository's life](format.md) for the older ones |
| Downloads of the repository's other files | with them, over the last 20 releases |

Visits and clones are not in it: GitHub shows them only to a repository's owner.

## The points

| For | Points |
|---|---|
| a star | 1 |
| a new star, of the last 28 days | 10 |
| 100 downloads | 1, but never more points than the project has stars |

- **A project that also serves other systems** has its stars from everywhere. They count in proportion to its downloads: when 2% of them are for the devices listed here, so are 2% of its stars. A file is taken for another system when its name says so (`.exe`, `.AppImage`, `android`, `dreamcast`, …). Its downloads here count whole.
- **Robots download too.** Some files have thousands of downloads and not one star. That is why downloads never bring more than the stars do.
- **An archived project** has its points divided by four: it stays listed, after those someone can still fix.
- **An old project had more time.** New stars count ten times, and *Rising* looks at them alone.

## Rising

New stars, divided by the square root of the older ones plus 20. Thirty new stars on a project that had ten weigh more than three hundred on one that had twenty thousand. Under 5 new stars, nothing rises.

## On the site

- A console's list starts in the order of the points. *Rising* is another order. *Most recommended* sorts by the [recommendations](../site/README.md#recommendations), which add no point. Both work with a category, so for a need.
- Above the list, a shelf shows up to six that rise. Those that unlock a console, those that [touch its system software or its hardware](quality.md#what-asks-for-care) and those nobody looks after any more are not put there: a newcomer is not sent to them from the top of a page. They stay in the list, in both orders.
- A sheet says its place on each device when it is in the first quarter. Further down it only gives the counts: a place there would say little, and would be unfair to small projects.

## What it misses

- A project that publishes its files elsewhere, or did before GitHub, has fewer downloads than it deserves.
- A file deleted by its author takes its downloads with it, and so does one replaced in the same release.
- A fork does not have the stars of its original. The forks themselves are shown, not counted: people also fork to keep a copy.
- Stars can be bought. Bivouac does not try to tell.
- A repository that also serves other systems with files whose names do not say so counts as if it were all for the devices here.
