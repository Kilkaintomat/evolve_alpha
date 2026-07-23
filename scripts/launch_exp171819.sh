#!/usr/bin/env bash
# exp_17/18/19: A/B/C по ЦЕЛИ эволюции на пуле src/seed_pools/alpha_448 (448 сидов
# Alpha101/158/191), 100 эпох, gemini-3.1-flash-lite, algorithm=factor_3d_roles.
# Различие только в фитнесе (и согласованном с ним ранжировании библиотеки в stage3):
#   exp17  fitness=tk_pnl_ulcer (walk-forward OOS book net_pnl - 12.4*Ulcer)  db13
#   exp18  fitness=ricir        (RankIC information ratio)                    db14
#   exp19  fitness=rank_ic      (mean RankIC vs T+2 residual return)          db15
# Каждый читает свой src/alpha_factors_exp{N}/task_description.txt (контракт симлинками
# на alpha_factors, initial_programs -> seed_pools/alpha_448). Локальный redis :6393.
#
# Запуск (в tmux, см. CLAUDE.md):
#   tmux new-session -d -s exp171819 'bash scripts/launch_exp171819.sh 2>&1 | tee experiments/logs/exp171819_launch.log'
# Резюм: RESUME_DB=1 bash scripts/launch_exp171819.sh
set -u
B=/home/kulichenko/trading/evolve_alpha
RS="$B/../evolve_strategies/gigaevo_env/bin/redis-server"
PORT=6393
RUNTIME="$B/.redis_runtime_exp17"
cd "$B"
log() { echo "[launch $(date '+%H:%M:%S')] $*"; }

[ -x "$RS" ] || { log "FATAL: redis-server не найден: $RS"; exit 1; }
[ -f .env ] || { log "FATAL: .env отсутствует (нужен OPENAI_API_KEY)"; exit 1; }

for N in 17 18 19; do
  PID=$(cat experiments/logs/exp_${N}_run.pid 2>/dev/null || true)
  if [ -n "${PID:-}" ] && kill -0 "$PID" 2>/dev/null; then
    log "exp_$N уже жив (PID $PID), выходим"; exit 1
  fi
done

# redis :6393
if .venv/bin/python -c "import redis; redis.Redis(host='127.0.0.1', port=$PORT, socket_connect_timeout=3).ping()" 2>/dev/null; then
  log "redis :$PORT уже отвечает"
else
  log "стартуем redis :$PORT"; rm -f "$RUNTIME/redis.pid"
  nohup "$RS" "$RUNTIME/redis.conf" >> "$RUNTIME/redis_stdout.log" 2>&1 &
  ok=0
  for i in $(seq 1 24); do
    sleep 5
    if .venv/bin/python -c "import redis; redis.Redis(host='127.0.0.1', port=$PORT, socket_connect_timeout=3).ping()" 2>/dev/null; then ok=1; break; fi
  done
  [ "$ok" -eq 1 ] || { log "FATAL: redis :$PORT не поднялся"; tail -5 "$RUNTIME/redis.log" 2>/dev/null; exit 1; }
  log "redis :$PORT готов"
fi

# свежий старт: целевые db должны быть пусты (иначе не затираем)
if [ -z "${RESUME_DB:-}" ]; then
  .venv/bin/python - "$PORT" 13 14 15 <<'EOF' || { echo "[launch] FATAL: db13/14/15 не пусты (RESUME_DB=1 для резюма)"; exit 1; }
import sys, redis
port=int(sys.argv[1])
for db in map(int, sys.argv[2:]):
    n = redis.Redis(host="127.0.0.1", port=port, db=db).dbsize()
    print(f"db{db}: dbsize={n}")
    if n != 0: sys.exit(1)
EOF
fi

mkdir -p experiments/logs
launch() { # $1=N $2=DB $3=PDIR $4=EXTRA_ENV $5=FIT
  local N=$1 DB=$2 PDIR=$3 EXTRA=$4 FIT=$5
  env ALPHA_FITNESS_METRIC=$FIT $EXTRA ALPHA_TARGET_MODE=ruonia_excess ALPHA_BOOK=long \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONPATH=src \
    nohup .venv/bin/python src/gigaevo_core/run.py \
      problem.name=alpha_factors problem.dir="$B/src/$PDIR" experiment=alpha_factors \
      algorithm=factor_3d_roles llm=gemini31_flash_lite \
      max_generations=100 redis.host=127.0.0.1 redis.port=$PORT redis.db="$DB" redis.resume="${RESUME_DB:+true}" \
      experiment_name="alpha_factors_exp${N}" \
      max_concurrent_dags=30 engine_config.max_in_flight=30 max_mutations_per_generation=30 \
      >> "experiments/logs/exp_${N}_run.log" 2>&1 &
  echo $! > "experiments/logs/exp_${N}_run.pid"
  log "exp_$N запущен (db$DB, $PDIR, fitness=$FIT), PID $(cat experiments/logs/exp_${N}_run.pid)"
}

launch 17 13 alpha_factors_exp17 "ALPHA_ULCER_LAMBDA=12.4" tk_pnl_ulcer
sleep 3
launch 18 14 alpha_factors_exp18 "" ricir
sleep 3
launch 19 15 alpha_factors_exp19 "" rank_ic
log "все три запущены; логи experiments/logs/exp_{17,18,19}_run.log"
