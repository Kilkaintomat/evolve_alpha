#!/usr/bin/env bash
# Сторож финала exp_9/exp_10: ждёт оба postrun DONE, ловит смерть эволюции и клинч эпох.
# Выходы: 0 = ALL-DONE, 2 = инцидент, 3 = таймаут 6ч.
set -u
B=/mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/alpha_researcher/evolve_alpha

check_exp() {  # $1 = N; печатает INCIDENT-строку и возвращает 1 при беде
  local N=$1
  local done_cnt
  done_cnt=$(grep -c '\[postrun\] DONE' "$B/experiments/logs/exp_${N}_postrun.log" 2>/dev/null)
  done_cnt=${done_cnt:-0}
  [ "$done_cnt" -ge 1 ] && return 0
  local PID
  PID=$(cat "$B/experiments/logs/exp_${N}_run.pid" 2>/dev/null)
  if [ -n "${PID:-}" ] && kill -0 "$PID" 2>/dev/null; then
    local last lastsec now
    last=$(grep -E 'epoch=[0-9]+ done' "$B/experiments/logs/exp_${N}_run.log" | tail -1 | cut -c1-19)
    if [ -n "$last" ]; then
      now=$(date +%s); lastsec=$(date -d "$last" +%s 2>/dev/null || echo "$now")
      if [ $((now - lastsec)) -gt 2400 ]; then
        echo "STALL exp_$N: no epoch since $last, PID $PID alive"; return 1
      fi
    fi
  else
    if ! pgrep -f "postrun_exp${N}.sh" >/dev/null 2>&1; then
      echo "DEAD exp_$N: evolution gone, postrun not running, no DONE"; return 1
    fi
  fi
  return 0
}

for i in $(seq 1 72); do
  sleep 300
  d9=$(grep -c '\[postrun\] DONE' "$B/experiments/logs/exp_9_postrun.log" 2>/dev/null); d9=${d9:-0}
  d10=$(grep -c '\[postrun\] DONE' "$B/experiments/logs/exp_10_postrun.log" 2>/dev/null); d10=${d10:-0}
  if [ "$d9" -ge 1 ] && [ "$d10" -ge 1 ]; then echo "ALL-DONE at $(date '+%H:%M:%S')"; exit 0; fi
  check_exp 9 || { echo "at $(date '+%H:%M:%S')"; exit 2; }
  check_exp 10 || { echo "at $(date '+%H:%M:%S')"; exit 2; }
done
echo "TIMEOUT 6h: d9=$d9 d10=$d10 at $(date '+%H:%M:%S')"; exit 3
