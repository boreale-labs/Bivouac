#!/bin/bash
# Says on GitHub what the daily run found wrong: an issue labelled
# `data-alert`, or a comment on the one still open. A problem is said once,
# the day it comes (tools/collect.py, new.md); a job that failed, every time.
#
# Usage (GH_TOKEN with issues: write): RESULTS="<jobs' results>" tools/alert.sh <new.md>
set -eu
body=$(mktemp)
case " $RESULTS " in
  *" failure "*|*" cancelled "*) echo "- The run failed: the data branch is the last run's." >> "$body" ;;
esac
if [ -f "$1" ]; then cat "$1" >> "$body"; fi
[ -s "$body" ] || { echo "nothing to say"; exit 0; }
printf '\n[The run](%s)\n' "$GITHUB_SERVER_URL/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID" >> "$body"
gh label create data-alert --color d73a4a --description "The daily run found something wrong" >/dev/null 2>&1 || true
open=$(gh issue list --label data-alert --state open --json number --jq '.[0].number // empty')
if [ -n "$open" ]; then
  gh issue comment "$open" --body-file "$body"
else
  gh issue create --title "The daily run found something wrong" --label data-alert --body-file "$body"
fi
