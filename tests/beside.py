#!/usr/bin/env python3
"""The tests, some on each processor: what `python3 -m unittest discover -s tests` runs one
after the other, in as many processes as there are processors. The same tests, each once.

    python3 tests/beside.py [processes]

A process prints what it found only when a test of its share fails; the last line counts them all.
"""
import os
import re
import subprocess
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent      # the tests import each other from there (`from tests import builders`)
sys.path.insert(0, str(ROOT / "tools"))
import ci_summary  # noqa: E402


def names(suite) -> list:
    """The id of every test of a suite. One that could not be loaded keeps its module's name, and fails there."""
    found = []
    for one in suite:
        if isinstance(one, unittest.TestSuite):
            found += names(one)
        elif type(one).__module__ == "unittest.loader":      # _FailedTest: the module did not import
            sys.exit(f"beside: {one.id()} cannot be loaded; python3 -m unittest discover -s tests says why")
        else:
            found.append(one.id())
    return found


def main() -> None:
    count = int(sys.argv[1]) if len(sys.argv) > 1 else os.cpu_count() or 1
    sys.path.insert(0, str(ROOT))
    tests = sorted(names(unittest.defaultTestLoader.discover(str(ROOT / "tests"), top_level_dir=str(ROOT))))
    # Dealt like cards: the long ones are neighbours (a module's), and so end in different hands.
    hands = [hand for hand in (tests[at::count] for at in range(count)) if hand]
    running = [subprocess.Popen([sys.executable, "-m", "unittest", *hand], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
               for hand in hands]
    ran, failed, broken, began = 0, False, [], time.monotonic()
    for process in running:
        said, _ = process.communicate()
        ran += int(found.group(1)) if (found := re.search(r"^Ran (\d+) tests? in", said, re.M)) else 0
        if process.returncode:
            failed = True
            broken += re.findall(r"^(?:ERROR|FAIL): (.+)$", said, re.M) or [f"a process stopped with code {process.returncode}"]
            print(said)
    if ran != len(tests):
        broken.append(f"{ran} tests ran of {len(tests)}")
    ci_summary.add(f"{len(broken)} of {len(tests)} tests failed" if broken else f"{len(tests)} tests passed", broken,
                   figures=(f"{len(hands)} processes", f"{time.monotonic() - began:.0f} s"))
    if ran != len(tests):
        sys.exit(f"beside: {ran} tests ran of {len(tests)}")
    if failed:
        sys.exit(f"beside: some of {len(tests)} tests failed")
    print(f"beside: {len(tests)} tests, nothing wrong, in {len(hands)} processes")


if __name__ == "__main__":
    main()
