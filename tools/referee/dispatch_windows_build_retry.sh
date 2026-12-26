#!/usr/bin/env bash
# Dispatches windows-build.yml on one branch, up to six tries 300 s apart, and prints the run it started.
branch="${1:?branch}"
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)" || exit 1
for attempt in 1 2 3 4 5 6; do
  out=$(gh workflow run windows-build.yml --ref "$branch" 2>&1)
  code=$?
  echo "attempt $attempt exit $code: $(echo "$out" | tail -1)"
  if [ "$code" = 0 ]; then
    sleep 20
    gh run list --workflow windows-build.yml --branch "$branch" --limit 1 --json databaseId,headSha,status --jq '.[] | "run \(.databaseId) on \(.headSha[0:8]) \(.status)"'
    exit 0
  fi
  sleep 300
done
echo "six dispatches failed on $branch"
exit 2
