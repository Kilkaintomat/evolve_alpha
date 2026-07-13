#!/usr/bin/env bash
# postrun exp_11: build -> stage2 (ensemble, гейты 2022-2023) -> stage3 (rolling-комбайнер).
# ХОЛДАУТ 2024+ НЕ ВСКРЫВАЕТСЯ (всегда --skip-holdout): вскрытие только вручную после
# ревью stage2/3, командой:
#   env PYTHONPATH=src ALPHA_WEIGHTS=signal ALPHA_SIGNAL_TAIL=0.2 \
#       ALPHA_GATE_START=2022-01-01 ALPHA_GATE_END=2023-12-31 \
#     .venv/bin/python scripts/run_stage3.py --exp 11 --criterion rank_icir \
#       --combiner ic_blend_rolling --book long_short
set -u
cd /mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/alpha_researcher/evolve_alpha
PID=$(cat experiments/logs/exp_11_run.pid)
LOG=experiments/logs/exp_11_postrun.log
GATE_ENV="ALPHA_WEIGHTS=signal ALPHA_SIGNAL_TAIL=0.2 ALPHA_GATE_START=2022-01-01 ALPHA_GATE_END=2023-12-31"
echo "[postrun11] waiting for evolution PID $PID ..." >> "$LOG"
while kill -0 "$PID" 2>/dev/null; do sleep 120; done
echo "[postrun11] evolution exited at $(date); building archive" >> "$LOG"
env PYTHONPATH=src ALPHA_REDIS_PORT=6391 .venv/bin/python scripts/build_experiment.py --exp 11 --redis-db 11 >> "$LOG" 2>&1
echo "[postrun11] stage2 (ensemble gates, window 2022-01-01..2023-12-31)" >> "$LOG"
env PYTHONPATH=src $GATE_ENV .venv/bin/python scripts/run_stage2.py --exp 11 \
  --gates ensemble --criterion rank_icir --book long_short >> "$LOG" 2>&1
echo "[postrun11] stage3 (research card only, holdout stays locked)" >> "$LOG"
env PYTHONPATH=src $GATE_ENV .venv/bin/python scripts/run_stage3.py --exp 11 \
  --criterion rank_icir --combiner ic_blend_rolling --book long_short \
  --skip-holdout >> "$LOG" 2>&1
echo "[postrun11] DONE at $(date)" >> "$LOG"
