#!/usr/bin/env bash
# Waits up to 120 minutes for a pull request's ci-gate and a windows-build run, then prints checks and head.
pr="${1:?pr}"
run="${2:?run}"
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)" || exit 1
gate=""
windows=""
for _ in $(seq 1 120); do
  gate=$(gh pr checks "$pr" --json name,bucket --jq '.[] | select(.name == "ci-gate") | .bucket' 2>/dev/null | head -1)
  windows=$(gh run view $run --json status,conclusion --jq '"\(.status) \(.conclusion)"' 2>/dev/null)
  case "$gate" in pass|fail|cancel|skipping) g_done=1 ;; *) g_done=0 ;; esac
  case "$windows" in completed*) w_done=1 ;; *) w_done=0 ;; esac
  if [ "$g_done" = 1 ] && [ "$w_done" = 1 ]; then
    echo "ci-gate: $gate"
    gh pr checks "$pr" --json name,bucket --jq '.[] | "\(.name) \(.bucket)"'
    echo "windows-build $run: $windows"
    gh pr view "$pr" --json headRefOid,mergeStateStatus --jq '"head \(.headRefOid) \(.mergeStateStatus)"'
    exit 0
  fi
  sleep 60
done
echo "timed out after 120 minutes; ci-gate: ${gate:-not listed}; windows-build: ${windows:-unread}"
exit 2
