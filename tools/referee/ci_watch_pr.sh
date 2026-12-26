#!/usr/bin/env bash
# Waits up to 90 minutes for a pull request's ci-gate to finish, then prints its checks and head.
pr="${1:?pr}"
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)" || exit 1
for _ in $(seq 1 90); do
  gate=$(gh pr checks "$pr" --json name,bucket --jq '.[] | select(.name == "ci-gate") | .bucket' 2>/dev/null | head -1)
  case "$gate" in pass|fail|cancel|skipping)
    echo "ci-gate: $gate"
    gh pr checks "$pr" --json name,bucket,workflow --jq '.[] | "\(.name) \(.bucket)"'
    gh pr view "$pr" --json headRefOid,mergeStateStatus --jq '"head \(.headRefOid) \(.mergeStateStatus)"'
    exit 0 ;;
  esac
  sleep 60
done
echo "timed out after 90 minutes; ci-gate: ${gate:-not listed}"
exit 2
