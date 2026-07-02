#!/usr/bin/env bash
# Live watcher for exp_2: while the evolution runs, keep experiments/exp_2 fresh.
#   every 20 min  - archive snapshot from Redis (build_experiment)
#   every 60 min  - Stage-2 statistical gates on the interim archive (Table 4 on VAL)
#                   + Stage-3 research card ONLY (--skip-holdout: the deferred 2024+ sample
#                   stays locked until the single post-run pass in postrun_exp2.sh)
set -u
cd /mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/alpha_researcher/evolve_alpha
PID=431740
LOG=experiments/exp_2/watcher.log
i=0
while kill -0 "$PID" 2>/dev/null; do
  sleep 1200
  i=$((i+1))
  echo "=== [watcher] cycle $i at $(date)" >> "$LOG"
  env PYTHONPATH=src ALPHA_REDIS_PORT=6390 .venv/bin/python scripts/build_experiment.py --exp 2 --redis-db 12 >> "$LOG" 2>&1
  if [ $((i % 3)) -eq 0 ]; then
    echo "--- [watcher] interim stage2 (statistical gates)" >> "$LOG"
    env PYTHONPATH=src .venv/bin/python scripts/run_stage2.py --exp 2 >> "$LOG" 2>&1
    echo "--- [watcher] interim stage3 research card (holdout skipped)" >> "$LOG"
    env PYTHONPATH=src .venv/bin/python scripts/run_stage3.py --exp 2 --combiner auto --skip-holdout >> "$LOG" 2>&1
  fi
done
echo "=== [watcher] evolution exited at $(date); postrun_exp2.sh takes over" >> "$LOG"
