#!/bin/bash
# Keeps the list of projects to read (tools/discover.py, found.md) in one issue
# labelled `to-read`: its text is replaced each day, so that nobody is notified
# for nothing. Closed by a person, it comes back with the next project found.
#
# Usage (GH_TOKEN with issues: write): tools/found.sh <found.md> <found.json>
set -eu
[ "$(jq '.found | length' "$2")" -gt 0 ] || { echo "nothing to read"; exit 0; }
gh label create to-read --color 0e8a16 --description "Projects a person has yet to read" >/dev/null 2>&1 || true
open=$(gh issue list --label to-read --state open --json number --jq '.[0].number // empty')
if [ -n "$open" ]; then
  gh issue edit "$open" --body-file "$1"
else
  gh issue create --title "Projects to read" --label to-read --body-file "$1"
fi
