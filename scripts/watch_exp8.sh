#!/usr/bin/env bash
set -u
cd /mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/alpha_researcher/evolve_alpha
PID=$(cat experiments/logs/exp_8_run.pid)
LOG=experiments/logs/exp_8_watcher.log
i=0
while kill -0 "$PID" 2>/dev/null; do
  sleep 1200; i=$((i+1))
  echo "=== [watcher] cycle $i at $(date)" >> "$LOG"
  env PYTHONPATH=src ALPHA_REDIS_PORT=6390 .venv/bin/python scripts/build_experiment.py --exp 8 --redis-db 15 >> "$LOG" 2>&1
  if [ $((i % 3)) -eq 0 ]; then
    env PYTHONPATH=src ALPHA_WEIGHTS=signal .venv/bin/python scripts/run_stage2.py --exp 8 --book long_short >> "$LOG" 2>&1
    env PYTHONPATH=src ALPHA_WEIGHTS=signal .venv/bin/python scripts/run_stage3.py --exp 8 --combiner auto --book long_short --skip-holdout >> "$LOG" 2>&1
  fi
done
echo "=== [watcher] evolution exited $(date)" >> "$LOG"
