#!/usr/bin/env bash
# Свежий A/B exp_9 (calmar + LS top-K, db9) / exp_10 (net_pnl + signal-LS, db10)
# на СВОЁМ redis :6391 (.redis_runtime2, NFS-persisted) — :6390/alpha.rdb с exp_7/8
# не трогаем. Новый task_description (EVIDENCE + consistency) и stage2-гейты
# девиации №10 действуют с нуля. Параллелизм 20/20/20 под 192-ядерный iana-1gpu-0.
set -u
B=/mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/alpha_researcher/evolve_alpha
RS=/mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/alpha_researcher/evolve_strategies/gigaevo_env/bin/redis-server
cd "$B"

log() { echo "[launch $(date '+%H:%M:%S')] $*"; }

# 0) отказ, если exp_9/10 уже живы
for N in 9 10; do
  PID=$(cat experiments/logs/exp_${N}_run.pid 2>/dev/null || true)
  if [ -n "${PID:-}" ] && kill -0 "$PID" 2>/dev/null; then
    log "exp_$N уже жив (PID $PID), выходим"; exit 1
  fi
done

# 1) redis :6391 (свежий инстанс, свой rdb)
if .venv/bin/python -c 'import redis; redis.Redis(port=6391, socket_connect_timeout=3).ping()' 2>/dev/null; then
  log "redis :6391 уже отвечает"
else
  log "стартуем redis :6391"
  rm -f .redis_runtime2/redis.pid
  nohup "$RS" .redis_runtime2/redis.conf >> .redis_runtime2/redis_stdout.log 2>&1 &
  ok=0
  for i in $(seq 1 24); do
    sleep 5
    if .venv/bin/python -c 'import redis; redis.Redis(port=6391, socket_connect_timeout=3).ping()' 2>/dev/null; then ok=1; break; fi
  done
  [ "$ok" -eq 1 ] || { log "FATAL: redis :6391 не поднялся за 2 мин"; tail -5 .redis_runtime2/redis.log; exit 1; }
  log "redis :6391 готов"
fi

# 1b) базы 9/10 должны быть пустыми (свежий старт, не резюм)
.venv/bin/python - <<'EOF' || { echo "[launch] FATAL: db9/db10 не пусты — это чей-то стейт, не затираем"; exit 1; }
import sys, redis
for db in (9, 10):
    n = redis.Redis(port=6391, db=db).dbsize()
    print(f"db{db}: dbsize={n}")
    if n != 0:
        sys.exit(1)
EOF

# 2) эволюции с нуля
launch() { # $1=N $2=db $3=extra_env $4=experiment_name
  local N=$1 DB=$2 EXTRA=$3 NAME=$4
  env $EXTRA OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONPATH=src \
    nohup .venv/bin/python src/gigaevo_core/run.py \
      problem.name=alpha_factors problem.dir="$B/src/alpha_factors" experiment=alpha_factors \
      max_generations=100 redis.port=6391 redis.db="$DB" \
      experiment_name="$NAME" \
      max_concurrent_dags=20 engine_config.max_in_flight=20 max_mutations_per_generation=20 \
      > "experiments/logs/exp_${N}_run.log" 2>&1 &
  echo $! > "experiments/logs/exp_${N}_run.pid"
  log "exp_$N запущен, PID $(cat experiments/logs/exp_${N}_run.pid)"
}
launch 9 9 "ALPHA_FITNESS_METRIC=calmar ALPHA_BOOK=long_short" alpha_factors_exp9_calmar_ls
launch 10 10 "ALPHA_FITNESS_METRIC=net_pnl ALPHA_BOOK=long_short ALPHA_WEIGHTS=signal" alpha_factors_exp10_pnl_signal

# 3) вотчеры + пострányны (postrun с гардом: холдаут только при epoch>=99)
nohup bash scripts/watch_exp9.sh    >/dev/null 2>&1 &
nohup bash scripts/watch_exp10.sh   >/dev/null 2>&1 &
nohup bash scripts/postrun_exp9.sh  >/dev/null 2>&1 &
nohup bash scripts/postrun_exp10.sh >/dev/null 2>&1 &
log "вотчеры и пострányны запущены"

# 4) ждём первую эпоху в каждом логе (сиды + первая генерация; таймаут 40 мин)
P9=$(cat experiments/logs/exp_9_run.pid); P10=$(cat experiments/logs/exp_10_run.pid)
deadline=$((SECONDS + 2400))
while [ $SECONDS -lt $deadline ]; do
  sleep 15
  kill -0 "$P9" 2>/dev/null || { log "FATAL: exp_9 умер на старте"; tail -5 experiments/logs/exp_9_run.log; exit 1; }
  kill -0 "$P10" 2>/dev/null || { log "FATAL: exp_10 умер на старте"; tail -5 experiments/logs/exp_10_run.log; exit 1; }
  C9=$(grep -cE 'epoch=[0-9]+ done' experiments/logs/exp_9_run.log); C9=${C9:-0}
  C10=$(grep -cE 'epoch=[0-9]+ done' experiments/logs/exp_10_run.log); C10=${C10:-0}
  [ "$C9" -ge 1 ] && [ "$C10" -ge 1 ] && break
done
C9=$(grep -cE 'epoch=[0-9]+ done' experiments/logs/exp_9_run.log); C9=${C9:-0}
C10=$(grep -cE 'epoch=[0-9]+ done' experiments/logs/exp_10_run.log); C10=${C10:-0}
log "эпохи: exp_9 $(grep -oE 'epoch=[0-9]+ done' experiments/logs/exp_9_run.log | tail -1 || echo нет); exp_10 $(grep -oE 'epoch=[0-9]+ done' experiments/logs/exp_10_run.log | tail -1 || echo нет)"
if [ "$C9" -lt 1 ] || [ "$C10" -lt 1 ]; then
  log "WARN: первая эпоха за 40 мин не появилась (exp_9 $C9, exp_10 $C10); сторожа НЕ запускаю"
  exit 2
fi

# 5) сторож
nohup bash scripts/watchdog_exp910.sh >> experiments/logs/watchdog_exp910.log 2>&1 &
log "watchdog запущен; старт ОК"
