#!/usr/bin/env bash
# Phase-5: параллельные exp_15 (fitness=tk_martin) / exp_16 (fitness=tk_pnl_ulcer, lambda=12.4)
# на пуле alpha158 (снапшоты src/alpha_factors_tk_{martin,ulcer}), топ-10/дроп-1 бэктест,
# RUONIA-очистка IC-таргетов, ролевой отбор родителей (algorithm=factor_3d_roles, Фаза 1).
# Redis :6392 (.redis_runtime3, NFS), db11/db12; host=127.0.0.1 (IPv6-localhost на поде не работает).
set -u
B=/mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/alpha_researcher/evolve_alpha
RS=/mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/alpha_researcher/evolve_strategies/gigaevo_env/bin/redis-server
cd "$B"

log() { echo "[launch $(date '+%H:%M:%S')] $*"; }

for N in 15 16; do
  PID=$(cat experiments/logs/exp_${N}_run.pid 2>/dev/null || true)
  if [ -n "${PID:-}" ] && kill -0 "$PID" 2>/dev/null; then
    log "exp_$N уже жив (PID $PID), выходим"; exit 1
  fi
done

if .venv/bin/python -c 'import redis; redis.Redis(host="127.0.0.1", port=6392, socket_connect_timeout=3).ping()' 2>/dev/null; then
  log "redis :6392 уже отвечает"
else
  log "стартуем redis :6392"
  rm -f .redis_runtime3/redis.pid
  nohup "$RS" .redis_runtime3/redis.conf >> .redis_runtime3/redis_stdout.log 2>&1 &
  ok=0
  for i in $(seq 1 24); do
    sleep 5
    if .venv/bin/python -c 'import redis; redis.Redis(host="127.0.0.1", port=6392, socket_connect_timeout=3).ping()' 2>/dev/null; then ok=1; break; fi
  done
  [ "$ok" -eq 1 ] || { log "FATAL: redis :6392 не поднялся за 2 мин"; tail -5 .redis_runtime3/redis.log; exit 1; }
  log "redis :6392 готов"
fi

RESUME=${RESUME_DB:-}
if [ -z "$RESUME" ]; then
  .venv/bin/python - <<'EOF' || { echo "[launch] FATAL: db11/db12 не пусты — не затираем"; exit 1; }
import sys, redis
for db in (11, 12):
    n = redis.Redis(host="127.0.0.1", port=6392, db=db).dbsize()
    print(f"db{db}: dbsize={n}")
    if n != 0:
        sys.exit(1)
EOF
fi

launch() { # $1=N $2=db $3=problem_dir $4=extra_env $5=experiment_name $6=resume(true|false)
  local N=$1 DB=$2 PDIR=$3 EXTRA=$4 NAME=$5 RES=${6:-false}
  env $EXTRA ALPHA_TARGET_MODE=ruonia_excess ALPHA_BOOK=long \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONPATH=src \
    nohup .venv/bin/python src/gigaevo_core/run.py \
      problem.name=alpha_factors problem.dir="$B/src/$PDIR" experiment=alpha_factors \
      algorithm=factor_3d_roles llm=gemini31_flash_lite \
      max_generations=50 redis.host=127.0.0.1 redis.port=6392 redis.db="$DB" redis.resume="$RES" \
      experiment_name="$NAME" \
      max_concurrent_dags=20 engine_config.max_in_flight=20 max_mutations_per_generation=20 \
      >> "experiments/logs/exp_${N}_run.log" 2>&1 &
  echo $! > "experiments/logs/exp_${N}_run.pid"
  log "exp_$N запущен (db$DB, $PDIR), PID $(cat experiments/logs/exp_${N}_run.pid)"
}

mkdir -p experiments/logs
launch 15 11 alpha_factors_tk_martin "ALPHA_FITNESS_METRIC=tk_martin" alpha_factors_exp15_tk_martin "${RESUME_DB:+true}"
sleep 3
launch 16 12 alpha_factors_tk_ulcer "ALPHA_FITNESS_METRIC=tk_pnl_ulcer ALPHA_ULCER_LAMBDA=12.4" alpha_factors_exp16_tk_ulcer "${RESUME_DB:+true}"
log "оба запущены; логи experiments/logs/exp_{15,16}_run.log"
