#!/usr/bin/env bash
set -u
cd /mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/alpha_researcher/evolve_alpha
PID=$(cat experiments/logs/exp_8_run.pid)
LOG=experiments/logs/exp_8_postrun.log
echo "[postrun] waiting for evolution PID $PID ..." >> "$LOG"
while kill -0 "$PID" 2>/dev/null; do sleep 120; done
echo "[postrun] evolution exited at $(date); final archive" >> "$LOG"
env PYTHONPATH=src ALPHA_REDIS_PORT=6390 .venv/bin/python scripts/build_experiment.py --exp 8 --redis-db 15 >> "$LOG" 2>&1
echo "[postrun] stage2 (relaxed, book-aware)" >> "$LOG"
env PYTHONPATH=src ALPHA_WEIGHTS=signal .venv/bin/python scripts/run_stage2.py --exp 8 --book long_short >> "$LOG" 2>&1
# холдаут вскрываем только на ЗАВЕРШЁННОМ прогоне (эпохи 0..99); иначе --skip-holdout
LAST_EPOCH=$(grep -oE 'epoch=[0-9]+ done' experiments/logs/exp_8_run.log | tail -1 | grep -oE '[0-9]+'); LAST_EPOCH=${LAST_EPOCH:--1}
HOLDOUT_FLAG=""
if [ "$LAST_EPOCH" -lt 99 ]; then
  HOLDOUT_FLAG="--skip-holdout"
  echo "[postrun] PREMATURE exit: last epoch $LAST_EPOCH < 99, holdout stays locked" >> "$LOG"
fi
echo "[postrun] stage3 (clustered library, V2 margin race, holdout once)" >> "$LOG"
env PYTHONPATH=src ALPHA_WEIGHTS=signal .venv/bin/python scripts/run_stage3.py --exp 8 --combiner auto --book long_short $HOLDOUT_FLAG >> "$LOG" 2>&1
echo "[postrun] DONE at $(date)" >> "$LOG"
