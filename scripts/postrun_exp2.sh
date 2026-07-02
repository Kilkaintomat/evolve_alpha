#!/usr/bin/env bash
# Post-run chain for exp_2: waits for the evolution process, then runs the full
# selection pipeline: final archive -> stage2 statistical gates -> stage3 champion.
set -u
cd /mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/alpha_researcher/evolve_alpha
PID=431740
LOG=experiments/exp_2/postrun.log
echo "[postrun] waiting for evolution PID $PID ..." >> "$LOG"
while kill -0 "$PID" 2>/dev/null; do sleep 120; done
echo "[postrun] evolution exited at $(date); building final archive" >> "$LOG"
env PYTHONPATH=src ALPHA_REDIS_PORT=6390 .venv/bin/python scripts/build_experiment.py --exp 2 --redis-db 12 >> "$LOG" 2>&1
echo "[postrun] stage2: statistical gates (Table 4) + AST dedup + leak replay" >> "$LOG"
env PYTHONPATH=src .venv/bin/python scripts/run_stage2.py --exp 2 >> "$LOG" 2>&1
echo "[postrun] stage3: combiner ladder raced on VAL, research + deferred sample" >> "$LOG"
env PYTHONPATH=src .venv/bin/python scripts/run_stage3.py --exp 2 --combiner auto >> "$LOG" 2>&1
echo "[postrun] DONE at $(date)" >> "$LOG"
