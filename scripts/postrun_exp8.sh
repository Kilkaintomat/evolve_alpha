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
echo "[postrun] stage3 (clustered library, V2 margin race, holdout once)" >> "$LOG"
env PYTHONPATH=src ALPHA_WEIGHTS=signal .venv/bin/python scripts/run_stage3.py --exp 8 --combiner auto --book long_short >> "$LOG" 2>&1
echo "[postrun] DONE at $(date)" >> "$LOG"
