#!/usr/bin/env bash
# Retries one squash merge pinned to a tested head every 60 s, up to 20 tries, then prints its state.
PR="${1:?pr number}"
HEAD="${2:?tested head sha}"
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)" || exit 2
for attempt in $(seq 1 20); do
  state=$(gh pr view "$PR" --json state --jq .state 2>/dev/null)
  if [ "$state" = "MERGED" ]; then
    break
  fi
  gh pr merge "$PR" --squash --delete-branch --match-head-commit "$HEAD" > /dev/null 2>&1
  echo "attempt $attempt exit $? $(date -u +%H:%M:%S)"
  state=$(gh pr view "$PR" --json state --jq .state 2>/dev/null)
  if [ "$state" = "MERGED" ]; then
    break
  fi
  sleep 60
done
gh pr view "$PR" --json state,mergeCommit --jq '.state + " " + (.mergeCommit.oid // "none")'
