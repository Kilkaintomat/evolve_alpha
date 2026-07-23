#!/usr/bin/env bash
# exp_17: улучшенная версия exp_16 (fitness=tk_pnl_ulcer, lambda=12.4) на пуле alpha158
# (снапшот src/alpha_factors_tk_ulcer), топ-10/дроп-1 walk-forward бэктест, RUONIA-очистка
# IC-таргетов, ролевой отбор родителей (algorithm=factor_3d_roles), gemini-3.1-flash-lite.
#
# Отличие от launch_exp15_16.sh: ЛОКАЛЬНЫЕ пути (не NFS), свой redis :6393 db13,
# исправленный offline-пайплайн (fit-span stab9y, NaN-safe stability, calmar cap).
#
# Запуск (в tmux, см. CLAUDE.md):
#   tmux new-session -d -s exp17 'bash scripts/launch_exp17.sh 2>&1 | tee experiments/logs/exp_17_run.log'
# Резюм существующей db13:  RESUME_DB=1 bash scripts/launch_exp17.sh
set -u
B=/home/kulichenko/trading/evolve_alpha
RS="$B/../evolve_strategies/gigaevo_env/bin/redis-server"
PORT=6393
DB=13
RUNTIME="$B/.redis_runtime_exp17"
cd "$B"

log() { echo "[launch $(date '+%H:%M:%S')] $*"; }

[ -x "$RS" ] || { log "FATAL: redis-server не найден: $RS"; exit 1; }
[ -f .env ] || { log "FATAL: .env отсутствует (нужен OPENAI_API_KEY)"; exit 1; }

# не перезапускаем поверх живого процесса
PID=$(cat experiments/logs/exp_17_run.pid 2>/dev/null || true)
if [ -n "${PID:-}" ] && kill -0 "$PID" 2>/dev/null; then
  log "exp_17 уже жив (PID $PID), выходим"; exit 1
fi

# redis :6393
if .venv/bin/python -c "import redis; redis.Redis(host='127.0.0.1', port=$PORT, socket_connect_timeout=3).ping()" 2>/dev/null; then
  log "redis :$PORT уже отвечает"
else
  log "стартуем redis :$PORT"
  rm -f "$RUNTIME/redis.pid"
  nohup "$RS" "$RUNTIME/redis.conf" >> "$RUNTIME/redis_stdout.log" 2>&1 &
  ok=0
  for i in $(seq 1 24); do
    sleep 5
    if .venv/bin/python -c "import redis; redis.Redis(host='127.0.0.1', port=$PORT, socket_connect_timeout=3).ping()" 2>/dev/null; then ok=1; break; fi
  done
  [ "$ok" -eq 1 ] || { log "FATAL: redis :$PORT не поднялся за 2 мин"; tail -5 "$RUNTIME/redis.log" 2>/dev/null; exit 1; }
  log "redis :$PORT готов"
fi

# свежий старт: db13 должна быть пуста (иначе не затираем)
RESUME=${RESUME_DB:-}
if [ -z "$RESUME" ]; then
  .venv/bin/python - "$PORT" "$DB" <<'EOF' || { echo "[launch] FATAL: db13 не пуста — не затираем (RESUME_DB=1 для резюма)"; exit 1; }
import sys, redis
port, db = int(sys.argv[1]), int(sys.argv[2])
n = redis.Redis(host="127.0.0.1", port=port, db=db).dbsize()
print(f"db{db}: dbsize={n}")
sys.exit(1 if n != 0 else 0)
EOF
fi

mkdir -p experiments/logs
env ALPHA_FITNESS_METRIC=tk_pnl_ulcer ALPHA_ULCER_LAMBDA=12.4 \
    ALPHA_TARGET_MODE=ruonia_excess ALPHA_BOOK=long \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONPATH=src \
  nohup .venv/bin/python src/gigaevo_core/run.py \
    problem.name=alpha_factors problem.dir="$B/src/alpha_factors_tk_ulcer" experiment=alpha_factors \
    algorithm=factor_3d_roles llm=gemini31_flash_lite \
    max_generations=50 redis.host=127.0.0.1 redis.port=$PORT redis.db=$DB redis.resume="${RESUME_DB:+true}" \
    experiment_name=alpha_factors_exp17_tk_ulcer \
    max_concurrent_dags=20 engine_config.max_in_flight=20 max_mutations_per_generation=20 \
    >> experiments/logs/exp_17_run.log 2>&1 &
echo $! > experiments/logs/exp_17_run.pid
log "exp_17 запущен (db$DB, alpha_factors_tk_ulcer, gemini31_flash_lite), PID $(cat experiments/logs/exp_17_run.pid)"
log "лог: experiments/logs/exp_17_run.log"
