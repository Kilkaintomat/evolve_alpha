#!/usr/bin/env bash
# exp_17/18/19: A/B/C по цели эволюции на пуле src/seed_pools/alpha_448, 50 эпох,
# gemini-3.1-flash-lite, MAP-Elites factor_3d_roles_wide (РАСШИРЕННАЯ сетка ниш 6x10x5=300).
# ПРИМ. (2026-07-24): roles_wide уже пофикшен от стопора раскладки архива — его границы
# ПОКРЫВАЮТ весь диапазон метрик (factor_autocorr [-1,1], ic_decay [1,41]), поэтому
# check_and_expand никогда не расширяет и reindex_archive не гоняет O(n^2). Узкий 60-клеточный
# factor_3d_roles (factor_autocorr [0.85,1]) схлопывал разнообразие в 3-12 ниш — вернули wide.
# Различие только в фитнесе (+ согласованное ранжирование библиотеки в stage3):
#   exp17 fitness=tk_pnl_ulcer   redis :6393   (metrics.yaml = tk)
#   exp18 fitness=ricir          redis :6394
#   exp19 fitness=rank_ic        redis :6395
# КАЖДЫЙ на СВОЁМ чистом redis (изоляция: единый redis захлёбывался под 3 экспами),
# старт STAGGERED с паузой, max_in_flight=70, max_concurrent_dags=12 (~64% из 56 ядер).
#
# Запуск (в tmux):
#   tmux new-session -d -s exp171819 'bash scripts/launch_exp171819.sh 2>&1 | tee experiments/logs/exp171819_launch.log'
set -u
B=/home/kulichenko/trading/evolve_alpha
RS="$B/../evolve_strategies/gigaevo_env/bin/redis-server"
cd "$B"
log() { echo "[launch $(date '+%H:%M:%S')] $*"; }
[ -x "$RS" ] || { log "FATAL: redis-server нет: $RS"; exit 1; }
[ -f .env ] || { log "FATAL: .env нет (OPENAI_API_KEY)"; exit 1; }
mkdir -p experiments/logs

start_redis() { # $1=port $2=runtime_dir
  local P=$1 D=$2
  if .venv/bin/python -c "import redis; redis.Redis(port=$P, socket_connect_timeout=3).ping()" 2>/dev/null; then
    log "redis :$P уже отвечает"; return 0
  fi
  rm -f "$D/redis.pid"
  nohup "$RS" "$D/redis.conf" >> "$D/redis_stdout.log" 2>&1 &
  for i in $(seq 1 24); do
    sleep 3
    .venv/bin/python -c "import redis; redis.Redis(port=$P, socket_connect_timeout=3).ping()" 2>/dev/null && { log "redis :$P готов"; return 0; }
  done
  log "FATAL: redis :$P не поднялся"; return 1
}

launch() { # $1=N $2=port $3=problem_dir $4=extra_env $5=fitness
  local N=$1 P=$2 PDIR=$3 EXTRA=$4 FIT=$5
  # свежий старт: db0 на своём порту должна быть пуста
  if [ -z "${RESUME_DB:-}" ]; then
    n=$(.venv/bin/python -c "import redis;print(redis.Redis(port=$P,db=0).dbsize())" 2>/dev/null)
    [ "${n:-1}" = "0" ] || { log "FATAL exp_$N: redis :$P db0 не пуста (dbsize=$n)"; return 1; }
  fi
  env ALPHA_FITNESS_METRIC=$FIT $EXTRA ALPHA_TARGET_MODE=ruonia_excess ALPHA_BOOK=long \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONPATH=src \
    nohup .venv/bin/python src/gigaevo_core/run.py \
      problem.name=alpha_factors problem.dir="$B/src/$PDIR" experiment=alpha_factors \
      algorithm=factor_3d_roles_wide llm=gemini31_flash_lite \
      max_generations=50 redis.host=127.0.0.1 redis.port=$P redis.db=0 redis.resume="${RESUME_DB:+true}" \
      redis_connection_pool_timeout=60 dag_timeout=600 \
      experiment_name="alpha_factors_exp${N}" \
      max_concurrent_dags=12 engine_config.max_in_flight=70 max_mutations_per_generation=40 \
      >> "experiments/logs/exp_${N}_run.log" 2>&1 &
  echo $! > "experiments/logs/exp_${N}_run.pid"
  log "exp_$N запущен (redis :$P, $PDIR, fitness=$FIT, max_in_flight=70), PID $(cat experiments/logs/exp_${N}_run.pid)"
}

start_redis 6393 "$B/.redis_runtime_exp17" || exit 1
start_redis 6394 "$B/.redis_runtime_exp18" || exit 1
start_redis 6395 "$B/.redis_runtime_exp19" || exit 1

launch 17 6393 alpha_factors_exp17 "ALPHA_ULCER_LAMBDA=12.4" tk_pnl_ulcer || exit 1
log "пауза 75с перед exp_18 (даём exp_17 отсидировать)"; sleep 75
launch 18 6394 alpha_factors_exp18 "" ricir || exit 1
log "пауза 75с перед exp_19"; sleep 75
launch 19 6395 alpha_factors_exp19 "" rank_ic || exit 1
log "все три запущены staggered; логи experiments/logs/exp_{17,18,19}_run.log"
