"""The job summaries of the checks, as Markdown added to the run's page ($GITHUB_STEP_SUMMARY); nothing outside a run.

Read on a phone first, as boreale-site's tools/layout_summary.py: the verdict in the title, then what failed as short
lists, the warnings, and the run's figures last.
"""
import os

SHOWN = 10


def code(text: str) -> str:
    return "`" + " ".join(str(text).split()).replace("`", "'") + "`"


def listed(lines: list, fold: str = "") -> str:
    """A short list, the rest counted; folded under `fold` when given."""
    shown = [f"- {code(line[:300])}" for line in lines[:SHOWN]] + ([f"- and {len(lines) - SHOWN} more, in the log"] if len(lines) > SHOWN else [])
    body = "\n".join(shown)
    return f"<details><summary>{fold}</summary>\n\n{body}\n\n</details>" if fold else body


def section(title: str, problems: list, warnings: list = (), figures: tuple = ()) -> str:
    """One check's part of the run's page."""
    parts = [f"### {'❌' if problems else '✅'} {title}"]
    if problems:
        parts.append(listed(problems))
    if warnings:
        parts.append(listed(list(warnings), f"⚠️ {len(warnings)} warning{'s' if len(warnings) > 1 else ''}"))
    if figures:
        parts.append("<sub>" + " · ".join(figures) + "</sub>")
    return "\n\n".join(parts) + "\n\n"


def add(*args, **kwargs) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as out:
            out.write(section(*args, **kwargs))
