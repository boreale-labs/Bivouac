#!/bin/bash
# The files of <out-dir> put on the `data` branch (or on `captures`, all of
# them), as its one commit (each run
# reads only the last one), and jsDelivr asked again for them. Nothing
# changed but the day: published all the same, the date says the run came.
#
# With <seen>, the commit <out-dir> was made from, the branch is left alone when another run has
# published since: that run read GitHub too.
#
# Usage: tools/publish.sh <out-dir> <message> [data|captures] [<seen>]   (from the repository's root)
set -eu
out=$1; message=$2; branch=${3:-data}; seen=${4:-}
if [ "$branch" = captures ]; then
  mapfile -t files < <(cd "$out" && find . -type f -printf '%P\n' | sort)
else
  files=(README.md index.json report.json history.json)
  [ ! -d "$out/pictures" ] || mapfile -t -O ${#files[@]} files < <(cd "$out" && find pictures -type f -name '*.webp' | sort)
fi
index=$(mktemp -u)
export GIT_INDEX_FILE=$index
for f in "${files[@]}"; do
  git update-index --add --cacheinfo "100644,$(git hash-object -w "$out/$f"),$f"
done
tree=$(git write-tree)
rm -f "$index"
unset GIT_INDEX_FILE
commit=$(git -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
  commit-tree "$tree" -m "$message")
if [ -z "$seen" ]; then
  git push --force origin "$commit:refs/heads/$branch"
elif ! git push --force-with-lease="refs/heads/$branch:$seen" origin "$commit:refs/heads/$branch"; then
  now=$(git ls-remote origin "refs/heads/$branch" | cut -f1)
  [ -n "$now" ] && [ "$now" != "$seen" ] || exit 1
  echo "another run published meanwhile: left as it is"
  exit 0
fi
[ "$branch" = data ] || exit 0
for f in "${files[@]:0:4}"; do
  curl -fsS -m 20 "https://purge.jsdelivr.net/gh/${GITHUB_REPOSITORY}@data/$f" >/dev/null || true
done
