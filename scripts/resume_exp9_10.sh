#!/usr/bin/env bash
# Резюм exp_9/exp_10 на redis :6391 (например, после клина orphan-цикла или смерти пода).
# Порядок: postrun -> watcher -> эволюция+дети -> инстанс-лок -> резюм -> обвязка.
# Идемпотентен: живые эволюции не трогает.
set -u
B=/mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/alpha_researcher/evolve_alpha
RS=/mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/alpha_researcher/evolve_strategies/gigaevo_env/bin/redis-server
cd "$B"

log() { echo "[resume910 $(date '+%H:%M:%S')] $*"; }

FORCE=${1:-}   # --force = перезапустить даже живые (для вкатки фикса движка)

# 0) стоп старых стеков (postrun ПЕРВЫМ: иначе он сработает на смерть эволюции)
for N in 9 10; do
  PID=$(cat experiments/logs/exp_${N}_run.pid 2>/dev/null || true)
  if [ -n "${PID:-}" ] && kill -0 "$PID" 2>/dev/null && [ "$FORCE" != "--force" ]; then
    log "exp_$N жив (PID $PID) и --force не задан, пропускаю его перезапуск"; continue
  fi
  pkill -f "postrun_exp${N}.sh" 2>/dev/null && log "exp_$N: postrun убит"
  pkill -f "watch_exp${N}.sh" 2>/dev/null && log "exp_$N: watcher убит"
  if [ -n "${PID:-}" ] && kill -0 "$PID" 2>/dev/null; then
    pkill -9 -P "$PID" 2>/dev/null
    kill -9 "$PID" 2>/dev/null
    log "exp_$N: эволюция PID $PID убита"
  fi
done
pkill -f "watchdog_exp910.sh" 2>/dev/null && log "watchdog убит"
sleep 3

# 1) redis :6391
if .venv/bin/python -c 'import redis; redis.Redis(port=6391, socket_connect_timeout=3).ping()' 2>/dev/null; then
  log "redis :6391 отвечает"
else
  log "стартуем redis :6391 из rdb"
  rm -f .redis_runtime2/redis.pid
  nohup "$RS" .redis_runtime2/redis.conf >> .redis_runtime2/redis_stdout.log 2>&1 &
  ok=0
  for i in $(seq 1 36); do
    sleep 5
    if .venv/bin/python -c 'import redis; redis.Redis(port=6391, socket_connect_timeout=3).ping()' 2>/dev/null; then ok=1; break; fi
  done
  [ "$ok" -eq 1 ] || { log "FATAL: redis :6391 не поднялся"; tail -5 .redis_runtime2/redis.log; exit 1; }
fi

# 1b) состояние баз + снятие инстанс-локов
.venv/bin/python - <<'EOF' || { echo "[resume910] FATAL: пустая база"; exit 1; }
import sys, redis
for db in (9, 10):
    r = redis.Redis(port=6391, db=db)
    n = r.dbsize()
    print(f"db{db}: dbsize={n}")
    if n == 0:
        sys.exit(1)
    if r.delete("alpha_factors:__instance_lock__"):
        print(f"db{db}: инстанс-лок снят")
EOF

# 2) эволюции с resume
PRE9=$(grep -cE 'epoch=[0-9]+ done' experiments/logs/exp_9_run.log 2>/dev/null); PRE9=${PRE9:-0}
PRE10=$(grep -cE 'epoch=[0-9]+ done' experiments/logs/exp_10_run.log 2>/dev/null); PRE10=${PRE10:-0}

launch() { # $1=N $2=db $3=extra_env $4=experiment_name
  local N=$1 DB=$2 EXTRA=$3 NAME=$4
  local PID
  PID=$(cat experiments/logs/exp_${N}_run.pid 2>/dev/null || true)
  if [ -n "${PID:-}" ] && kill -0 "$PID" 2>/dev/null; then
    log "exp_$N уже жив, резюм не нужен"; return
  fi
  env $EXTRA OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONPATH=src \
    nohup .venv/bin/python src/gigaevo_core/run.py \
      problem.name=alpha_factors problem.dir="$B/src/alpha_factors" experiment=alpha_factors \
      max_generations=100 redis.port=6391 redis.db="$DB" redis.resume=true \
      experiment_name="$NAME" \
      max_concurrent_dags=20 engine_config.max_in_flight=20 max_mutations_per_generation=20 \
      >> "experiments/logs/exp_${N}_run.log" 2>&1 &
  echo $! > "experiments/logs/exp_${N}_run.pid"
  log "exp_$N резюмирован, PID $(cat experiments/logs/exp_${N}_run.pid)"
}
launch 9 9 "ALPHA_FITNESS_METRIC=calmar ALPHA_BOOK=long_short" alpha_factors_exp9_calmar_ls
launch 10 10 "ALPHA_FITNESS_METRIC=net_pnl ALPHA_BOOK=long_short ALPHA_WEIGHTS=signal" alpha_factors_exp10_pnl_signal

# 3) обвязка
pgrep -f "watch_exp9.sh"    >/dev/null || { nohup bash scripts/watch_exp9.sh    >/dev/null 2>&1 & }
pgrep -f "watch_exp10.sh"   >/dev/null || { nohup bash scripts/watch_exp10.sh   >/dev/null 2>&1 & }
pgrep -f "postrun_exp9.sh"  >/dev/null || { nohup bash scripts/postrun_exp9.sh  >/dev/null 2>&1 & }
pgrep -f "postrun_exp10.sh" >/dev/null || { nohup bash scripts/postrun_exp10.sh >/dev/null 2>&1 & }
log "вотчеры и пострányны подняты"

# 4) ждём новую эпоху в обоих логах (таймаут 30 мин)
P9=$(cat experiments/logs/exp_9_run.pid); P10=$(cat experiments/logs/exp_10_run.pid)
deadline=$((SECONDS + 1800))
while [ $SECONDS -lt $deadline ]; do
  sleep 15
  kill -0 "$P9" 2>/dev/null || { log "FATAL: exp_9 умер на резюме"; tail -5 experiments/logs/exp_9_run.log; exit 1; }
  kill -0 "$P10" 2>/dev/null || { log "FATAL: exp_10 умер на резюме"; tail -5 experiments/logs/exp_10_run.log; exit 1; }
  C9=$(grep -cE 'epoch=[0-9]+ done' experiments/logs/exp_9_run.log); C9=${C9:-0}
  C10=$(grep -cE 'epoch=[0-9]+ done' experiments/logs/exp_10_run.log); C10=${C10:-0}
  [ "$C9" -gt "$PRE9" ] && [ "$C10" -gt "$PRE10" ] && break
done
C9=$(grep -cE 'epoch=[0-9]+ done' experiments/logs/exp_9_run.log); C9=${C9:-0}
C10=$(grep -cE 'epoch=[0-9]+ done' experiments/logs/exp_10_run.log); C10=${C10:-0}
log "эпохи: exp_9 $(grep -oE 'epoch=[0-9]+ done' experiments/logs/exp_9_run.log | tail -1); exp_10 $(grep -oE 'epoch=[0-9]+ done' experiments/logs/exp_10_run.log | tail -1)"
if [ "$C9" -le "$PRE9" ] || [ "$C10" -le "$PRE10" ]; then
  log "WARN: новой эпохи нет за 30 мин (exp_9 +$((C9-PRE9)), exp_10 +$((C10-PRE10))); watchdog НЕ поднимаю"
  exit 2
fi

# 5) watchdog
nohup bash scripts/watchdog_exp910.sh >> experiments/logs/watchdog_exp910.log 2>&1 &
log "watchdog поднят; резюм ОК: exp_9 +$((C9-PRE9)), exp_10 +$((C10-PRE10))"
