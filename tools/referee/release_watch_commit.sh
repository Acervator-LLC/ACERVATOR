#!/usr/bin/env bash
# Waits up to 120 minutes for the release.yml run on one main commit to complete, then lists releases.
commit="${1:?commit}"
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)" || exit 1
release=""
for _ in $(seq 1 120); do
  release=$(gh run list --workflow release.yml --branch main --limit 3 --json databaseId,status,conclusion,headSha --jq '.[] | select(.headSha | startswith("'"$commit"'")) | "\(.databaseId) \(.status) \(.conclusion)"' | head -1)
  case "$release" in *" completed "*)
    echo "release on $commit: $release"
    gh release list --limit 4
    exit 0 ;;
  esac
  sleep 60
done
echo "timed out after 120 minutes; release on $commit: ${release:-none}"
exit 2
