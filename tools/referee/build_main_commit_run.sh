#!/usr/bin/env bash
# Builds one main commit in this tree and the Desktop tree, each started under 75% memory, and logs exits.
R="${ACERVATOR_REFEREE_DIR:?set to the referee scratch folder}"
DOC="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
DESK="${ACERVATOR_DESKTOP_TREE:?set to the Desktop tree}"
MAIN_COMMIT="${1:?commit}"
EX="$R/build_${MAIN_COMMIT}_exits.txt"
: > "$EX"

mem_pct() {
  powershell -NoProfile -Command '$o = Get-CimInstance Win32_OperatingSystem; [math]::Round((1 - $o.FreePhysicalMemory / $o.TotalVisibleMemorySize) * 100, 1)' | tr -d '\r'
}

wait_for_room() {
  local name="$1" p
  for _ in $(seq 1 240); do
    p=$(mem_pct)
    if awk -v p="$p" 'BEGIN { exit !(p < 75) }'; then
      echo "$name start memory=$p $(date +%H:%M:%S)" >> "$EX"
      return 0
    fi
    sleep 15
  done
  echo "$name no room after 60 min, memory=$p" >> "$EX"
  return 1
}

to_main_commit() {
  local name="$1" tree="$2"
  git -C "$tree" fetch origin --quiet
  if [ -n "$(git -C "$tree" status --porcelain)" ]; then
    echo "$name refused: the tree holds uncommitted changes" >> "$EX"
    return 1
  fi
  git -C "$tree" checkout --quiet --detach "$MAIN_COMMIT" || { echo "$name checkout failed" >> "$EX"; return 1; }
  echo "$name at $(git -C "$tree" rev-parse --short HEAD)" >> "$EX"
}

back_to_current() {
  local name="$1" tree="$2"
  git -C "$tree" checkout --quiet current && git -C "$tree" merge --quiet --ff-only origin/current
  echo "$name back on $(git -C "$tree" rev-parse --abbrev-ref HEAD) at $(git -C "$tree" rev-parse --short HEAD)" >> "$EX"
}

run_build() {
  local name="$1" tree="$2" log="$3" p
  cd "$tree" || { echo "$name cd failed" >> "$EX"; return 1; }
  python "$tree/BUILD.py" < /dev/null > "$log" 2>&1 &
  local pid=$!
  local winpid
  winpid=$(cat "/proc/$pid/winpid" 2>/dev/null)
  while kill -0 "$pid" 2>/dev/null; do
    p=$(mem_pct)
    if awk -v p="$p" 'BEGIN { exit !(p > 85) }'; then
      echo "$name stopped at memory=$p" >> "$EX"
      taskkill //PID "$winpid" //T //F > /dev/null 2>&1
      break
    fi
    sleep 15
  done
  wait "$pid"
  local rc=$?
  echo "$name exit=$rc collect=$(grep -c 'COLLECT-00.toc completed successfully' "$log") broken_qt=$(grep -cE 'Library not found|failed to obtain Qt library info' "$log") pip_temp=$(grep -c 'Failed to remove contents in a temporary directory' "$log") $(date +%H:%M:%S)" >> "$EX"
  echo "$name newest dist: $(ls -1dt "$tree"/dist/*/ | head -2 | xargs -n1 basename | tr '\n' ' ')" >> "$EX"
}

upgrade_plan() {
  local list="$R/build_${MAIN_COMMIT}_deps.txt"
  (cd "$DOC" && python -m tools.deps requirements build) | tr -d '\r' > "$list"
  tr -d '\r' < "$list" | xargs -d '\n' python -m pip install --dry-run --disable-pip-version-check 2>&1 | grep -E "Would install" || true
}

plan=$(upgrade_plan)
if [ -n "$plan" ]; then
  echo "refused: the upgrade step would change packages while other programs may hold them: $plan" >> "$EX"
  cat "$EX"
  exit 3
fi

if wait_for_room documents && to_main_commit documents "$DOC"; then
  run_build documents "$DOC" "$R/build_${MAIN_COMMIT}_documents.log"
  back_to_current documents "$DOC"
fi
if wait_for_room desktop && to_main_commit desktop "$DESK"; then
  run_build desktop "$DESK" "$R/build_${MAIN_COMMIT}_desktop.log"
  back_to_current desktop "$DESK"
fi
cat "$EX"
