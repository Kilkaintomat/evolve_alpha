#!/usr/bin/env bash
# Сторож exp_15/exp_16 (Фаза 5): чинит смерть процесса резюмом (до 3 раз на экспе),
# метит клинч эпох (>40 мин без прогресса). Пишет в experiments/logs/watchdog_exp1516.log.
# Выходы: 0 = оба дошли до 50/50, 2 = невосстановимый инцидент, 3 = таймаут 16ч.
set -u
B=/mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/alpha_researcher/evolve_alpha
cd "$B"
WLOG=experiments/logs/watchdog_exp1516.log
wlog() { echo "[watchdog $(date '+%m-%d %H:%M:%S')] $*" >> "$WLOG"; }

declare -A RESUMES=( [15]=0 [16]=0 )

relaunch() { # $1=N $2=db $3=pdir $4=env
  local N=$1 DB=$2 PDIR=$3 EXTRA=$4
  env $EXTRA ALPHA_TARGET_MODE=ruonia_excess ALPHA_BOOK=long \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONPATH=src \
    nohup .venv/bin/python src/gigaevo_core/run.py \
      problem.name=alpha_factors problem.dir="$B/src/$PDIR" experiment=alpha_factors \
      algorithm=factor_3d_roles llm=gemini31_flash_lite \
      max_generations=50 redis.host=127.0.0.1 redis.port=6391 redis.db="$DB" redis.resume=true \
      experiment_name="alpha_factors_exp${N}_resume" \
      max_concurrent_dags=20 engine_config.max_in_flight=20 max_mutations_per_generation=20 \
      >> "experiments/logs/exp_${N}_run.log" 2>&1 &
  echo $! > "experiments/logs/exp_${N}_run.pid"
  wlog "exp_$N РЕЗЮМ #${RESUMES[$N]} (db$DB), новый PID $(cat experiments/logs/exp_${N}_run.pid)"
}

epochs_done() { grep -cE 'epoch=[0-9]+ done' "experiments/logs/exp_${1}_run.log" 2>/dev/null || echo 0; }

check() { # $1=N $2=db $3=pdir $4=env; return 1 = fatal
  local N=$1 DB=$2 PDIR=$3 EXTRA=$4
  local EP; EP=$(epochs_done "$N")
  [ "$EP" -ge 50 ] && return 0
  local PID; PID=$(cat "experiments/logs/exp_${N}_run.pid" 2>/dev/null)
  if [ -n "${PID:-}" ] && kill -0 "$PID" 2>/dev/null; then
    local last lastsec now
    last=$(grep -E 'epoch=[0-9]+ done' "experiments/logs/exp_${N}_run.log" 2>/dev/null | tail -1 | cut -c1-19)
    if [ -n "$last" ]; then
      now=$(date +%s); lastsec=$(date -d "$last" +%s 2>/dev/null || echo "$now")
      [ $((now - lastsec)) -gt 2400 ] && wlog "STALL exp_$N: эпох $EP, нет прогресса с $last (PID $PID жив)"
    fi
    return 0
  fi
  # процесс мёртв, эпох < 50 -> резюм
  if [ "${RESUMES[$N]}" -ge 3 ]; then
    wlog "FATAL exp_$N: мёртв, лимит резюмов исчерпан (эпох $EP)"; return 1
  fi
  RESUMES[$N]=$(( RESUMES[$N] + 1 ))
  wlog "DEAD exp_$N на эпохе $EP -> резюм"
  relaunch "$N" "$DB" "$PDIR" "$EXTRA"
  return 0
}

wlog "старт сторожа exp_15/16"
for i in $(seq 1 192); do
  sleep 300
  E15=$(epochs_done 15); E16=$(epochs_done 16)
  if [ "$E15" -ge 50 ] && [ "$E16" -ge 50 ]; then wlog "ALL-DONE: exp_15=$E15 exp_16=$E16"; echo ALL-DONE; exit 0; fi
  check 15 11 alpha_factors_tk_martin "ALPHA_FITNESS_METRIC=tk_martin" || { echo INCIDENT; exit 2; }
  check 16 12 alpha_factors_tk_ulcer "ALPHA_FITNESS_METRIC=tk_pnl_ulcer ALPHA_ULCER_LAMBDA=12.4" || { echo INCIDENT; exit 2; }
done
wlog "TIMEOUT 16h: exp_15=$(epochs_done 15) exp_16=$(epochs_done 16)"; echo TIMEOUT; exit 3
