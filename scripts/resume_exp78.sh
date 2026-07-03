#!/usr/bin/env bash
# Резюм exp_7/exp_8 после смерти пода: NFS-redis :6390 -> эволюции (redis.resume=true)
# -> вотчеры/пострányны -> сторож. Идемпотентен: не трогает живые процессы.
set -u
B=/mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/alpha_researcher/evolve_alpha
RS=/mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/alpha_researcher/evolve_strategies/gigaevo_env/bin/redis-server
cd "$B"

log() { echo "[resume $(date '+%H:%M:%S')] $*"; }

# 0) отказ, если эволюции уже живы
for N in 7 8; do
  PID=$(cat experiments/logs/exp_${N}_run.pid 2>/dev/null || true)
  if [ -n "${PID:-}" ] && kill -0 "$PID" 2>/dev/null; then
    log "exp_$N уже жив (PID $PID), выходим"; exit 1
  fi
done

# 1) redis из NFS-rdb
if .venv/bin/python -c 'import redis; redis.Redis(port=6390, socket_connect_timeout=3).ping()' 2>/dev/null; then
  log "redis :6390 уже отвечает"
else
  log "стартуем redis :6390 (rdb грузится ~2-3 мин)"
  rm -f .redis_runtime/redis.pid
  nohup "$RS" .redis_runtime/redis.conf >> .redis_runtime/redis_stdout.log 2>&1 &
  ok=0
  for i in $(seq 1 60); do
    sleep 5
    if .venv/bin/python -c 'import redis; redis.Redis(port=6390, socket_connect_timeout=3).ping()' 2>/dev/null; then ok=1; break; fi
  done
  [ "$ok" -eq 1 ] || { log "FATAL: redis не поднялся за 5 мин"; tail -5 .redis_runtime/redis.log; exit 1; }
  log "redis готов"
fi

# 1b) состояние баз + снятие протухших инстанс-локов
.venv/bin/python - <<'EOF' || { echo "[resume] FATAL: пустая база, резюмировать нечего"; exit 1; }
import sys, redis
for db in (14, 15):
    r = redis.Redis(port=6390, db=db)
    n = r.dbsize()
    print(f"db{db}: dbsize={n}")
    if n == 0:
        sys.exit(1)
    ttl = r.ttl("alpha_factors:__instance_lock__")
    if ttl is not None and ttl > 0:
        r.delete("alpha_factors:__instance_lock__")
        print(f"db{db}: инстанс-лок снят (ttl был {ttl}s)")
EOF

# 2) эволюции
PRE7=$(grep -cE 'epoch=[0-9]+ done' experiments/logs/exp_7_run.log 2>/dev/null); PRE7=${PRE7:-0}
PRE8=$(grep -cE 'epoch=[0-9]+ done' experiments/logs/exp_8_run.log 2>/dev/null); PRE8=${PRE8:-0}

launch() { # $1=N $2=db $3=extra_env $4=experiment_name
  local N=$1 DB=$2 EXTRA=$3 NAME=$4
  env $EXTRA OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONPATH=src \
    nohup .venv/bin/python src/gigaevo_core/run.py \
      problem.name=alpha_factors problem.dir="$B/src/alpha_factors" experiment=alpha_factors \
      max_generations=100 redis.port=6390 redis.db="$DB" redis.resume=true \
      experiment_name="$NAME" \
      max_concurrent_dags=8 engine_config.max_in_flight=8 max_mutations_per_generation=20 \
      >> "experiments/logs/exp_${N}_run.log" 2>&1 &
  echo $! > "experiments/logs/exp_${N}_run.pid"
  log "exp_$N запущен, PID $(cat experiments/logs/exp_${N}_run.pid)"
}
launch 7 14 "ALPHA_FITNESS_METRIC=calmar ALPHA_BOOK=long_short" alpha_factors_exp7_calmar_ls
launch 8 15 "ALPHA_FITNESS_METRIC=net_pnl ALPHA_BOOK=long_short ALPHA_WEIGHTS=signal" alpha_factors_exp8_pnl_signal

# 3) вотчеры + пострányны (postrun с гардом: холдаут только при epoch>=99)
nohup bash scripts/watch_exp7.sh   >/dev/null 2>&1 &
nohup bash scripts/watch_exp8.sh   >/dev/null 2>&1 &
nohup bash scripts/postrun_exp7.sh >/dev/null 2>&1 &
nohup bash scripts/postrun_exp8.sh >/dev/null 2>&1 &
log "вотчеры и пострányны запущены"

# 4) ждём по одной НОВОЙ эпохе в каждом логе (первая после резюма ~26 мин; таймаут 40 мин)
P7=$(cat experiments/logs/exp_7_run.pid); P8=$(cat experiments/logs/exp_8_run.pid)
deadline=$((SECONDS + 2400))
while [ $SECONDS -lt $deadline ]; do
  sleep 15
  kill -0 "$P7" 2>/dev/null || { log "FATAL: exp_7 умер на резюме"; tail -5 experiments/logs/exp_7_run.log; exit 1; }
  kill -0 "$P8" 2>/dev/null || { log "FATAL: exp_8 умер на резюме"; tail -5 experiments/logs/exp_8_run.log; exit 1; }
  C7=$(grep -cE 'epoch=[0-9]+ done' experiments/logs/exp_7_run.log); C7=${C7:-0}
  C8=$(grep -cE 'epoch=[0-9]+ done' experiments/logs/exp_8_run.log); C8=${C8:-0}
  [ "$C7" -gt "$PRE7" ] && [ "$C8" -gt "$PRE8" ] && break
done
C7=$(grep -cE 'epoch=[0-9]+ done' experiments/logs/exp_7_run.log); C7=${C7:-0}
C8=$(grep -cE 'epoch=[0-9]+ done' experiments/logs/exp_8_run.log); C8=${C8:-0}
log "resume-маркеры: exp_7 $(grep -oE 'Resumed with [0-9]+ existing programs' experiments/logs/exp_7_run.log | tail -1 || echo 'нет'); exp_8 $(grep -oE 'Resumed with [0-9]+ existing programs' experiments/logs/exp_8_run.log | tail -1 || echo 'нет')"
log "последние эпохи: exp_7 $(grep -oE 'epoch=[0-9]+ done' experiments/logs/exp_7_run.log | tail -1); exp_8 $(grep -oE 'epoch=[0-9]+ done' experiments/logs/exp_8_run.log | tail -1)"
if [ "$C7" -le "$PRE7" ] || [ "$C8" -le "$PRE8" ]; then
  log "WARN: новая эпоха за 40 мин не появилась (exp_7 +$((C7-PRE7)), exp_8 +$((C8-PRE8))); сторожа НЕ запускаю"
  exit 2
fi

# 5) сторож (только после подтверждённого прогресса, иначе словит ложный STALL по старым таймстампам)
nohup bash scripts/watchdog_exp78.sh >> experiments/logs/watchdog_exp78.log 2>&1 &
log "watchdog запущен; резюм ОК: exp_7 +$((C7-PRE7)) эпох, exp_8 +$((C8-PRE8))"
