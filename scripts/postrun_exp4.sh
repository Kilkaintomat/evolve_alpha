#!/usr/bin/env bash
set -u
cd /mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/alpha_researcher/evolve_alpha
PID=622621
LOG=experiments/logs/exp_4_postrun.log
echo "[postrun] waiting for evolution PID $PID ..." >> "$LOG"
while kill -0 "$PID" 2>/dev/null; do sleep 120; done
echo "[postrun] evolution exited at $(date); final archive" >> "$LOG"
env PYTHONPATH=src ALPHA_REDIS_PORT=6390 .venv/bin/python scripts/build_experiment.py --exp 4 --redis-db 14 >> "$LOG" 2>&1
echo "[postrun] stage2 (relaxed gates)" >> "$LOG"
env PYTHONPATH=src .venv/bin/python scripts/run_stage2.py --exp 4 >> "$LOG" 2>&1
echo "[postrun] stage3 (combiner race, library cap 100, research + deferred sample)" >> "$LOG"
env PYTHONPATH=src .venv/bin/python scripts/run_stage3.py --exp 4 --combiner auto >> "$LOG" 2>&1
echo "[postrun] DONE at $(date)" >> "$LOG"
