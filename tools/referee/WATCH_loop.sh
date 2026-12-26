#!/usr/bin/env bash
# Prints FLAG, Traceback and Error lines of job_watch.py each NEXT interval until no unit remains or a newer loop starts.
sp="${ACERVATOR_REFEREE_DIR:?set to the referee scratch folder}"
lock="$sp/WATCH_loop.pid"
echo $$ > "$lock"
while true; do
  [ "$(cat "$lock" 2>/dev/null)" = "$$" ] || exit 0
  out=$(python "$sp/JW1764/job_watch.py" "$sp/WATCH_jobs.json" 2>&1)
  printf '%s\n' "$out" | grep -E 'FLAG|Traceback|Error' || true
  if printf '%s\n' "$out" | grep -q 'no unit registered'; then
    exit 0
  fi
  next=$(printf '%s\n' "$out" | sed -n 's/^ *NEXT \([0-9][0-9]*\)s.*/\1/p' | head -n 1)
  case "$next" in
    ''|*[!0-9]*) next=300 ;;
  esac
  sleep "$next"
done
