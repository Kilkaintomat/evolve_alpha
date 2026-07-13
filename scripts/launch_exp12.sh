#!/usr/bin/env bash
# exp_12: A/B-плечо к exp_11 — ТОТ ЖЕ контур (gemini-3.5-flash, 50 эпох, tail-signal LS,
# гейты 2022-23, клон-гейт, ось style_max_corr, WeightedEliteSelector), но фитнес =
# martin: recency-взвешенный Martin ratio (доходность/Ulcer) честного оверлея по
# полугодовым блокам − штраф за дисперсию − 0.005×оборот. Pre-flight:
# experiments/exp_9/diagnostics/martin_fitness_preflight.json (rho +0.46 к доходности
# следующих 2 лет при cutoff 2021). Redis :6391 db12. Холдаут postrun НЕ вскрывает.
set -u
B=/mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/alpha_researcher/evolve_alpha
RS=/mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/alpha_researcher/evolve_strategies/gigaevo_env/bin/redis-server
cd "$B"

log() { echo "[launch12 $(date '+%H:%M:%S')] $*"; }

PID=$(cat experiments/logs/exp_12_run.pid 2>/dev/null || true)
if [ -n "${PID:-}" ] && kill -0 "$PID" 2>/dev/null; then
  log "exp_12 уже жив (PID $PID), выходим"; exit 1
fi

# redis :6391 (общий с exp_11)
if .venv/bin/python -c 'import redis; redis.Redis(port=6391, socket_connect_timeout=3).ping()' 2>/dev/null; then
  log "redis :6391 отвечает"
else
  log "стартуем redis :6391"
  rm -f .redis_runtime2/redis.pid
  nohup "$RS" .redis_runtime2/redis.conf >> .redis_runtime2/redis_stdout.log 2>&1 &
  ok=0
  for i in $(seq 1 24); do
    sleep 5
    if .venv/bin/python -c 'import redis; redis.Redis(port=6391, socket_connect_timeout=3).ping()' 2>/dev/null; then ok=1; break; fi
  done
  [ "$ok" -eq 1 ] || { log "FATAL: redis :6391 не поднялся"; exit 1; }
fi

# db12 должна быть пустой (свежий старт)
.venv/bin/python - <<'EOF' || { echo "[launch12] FATAL: db12 не пуста — не затираем"; exit 1; }
import sys, redis
n = redis.Redis(port=6391, db=12).dbsize()
print(f"db12: dbsize={n}")
sys.exit(0 if n == 0 else 1)
EOF

mkdir -p experiments/exp_12
rm -rf experiments/exp_12/clone_cache && mkdir -p experiments/exp_12/clone_cache

# изолированная fitness-панель (общая с exp_11, пересобираем идемпотентно)
.venv/bin/python - <<'EOF' || { echo "[launch12] FATAL: не собралась fitness-панель"; exit 1; }
import pandas as pd, pathlib, shutil
src, dst = pathlib.Path("data/panel"), pathlib.Path("data/panel_fitness")
dst.mkdir(parents=True, exist_ok=True)
shutil.copy(src / "train.parquet", dst / "train.parquet")
val = pd.read_parquet(src / "val.parquet")
cut = val[val.index.get_level_values("begin") <= pd.Timestamp("2021-12-31")]
cut.to_parquet(dst / "val.parquet")
(dst / "test.parquet").unlink(missing_ok=True)
print(f"panel_fitness: val {len(val):,} -> {len(cut):,} rows, test отсутствует")
EOF

# промпт/метрики запекаются при старте — martin-описания уже в metrics.yaml
EXP12_ENV="ALPHA_FITNESS_METRIC=martin ALPHA_FITNESS_PARTITION=train_val ALPHA_FITNESS_END=2021-12-31 \
ALPHA_PANEL_DIR=$B/data/panel_fitness \
ALPHA_MARTIN_LAMBDA_D=0.5 ALPHA_TURNOVER_PENALTY=0.005 \
ALPHA_BOOK=long_short ALPHA_WEIGHTS=signal ALPHA_SIGNAL_TAIL=0.2 \
ALPHA_CLONE_CACHE=$B/experiments/exp_12/clone_cache ALPHA_CLONE_CORR=0.95"
env $EXP12_ENV OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONPATH=src \
  nohup .venv/bin/python src/gigaevo_core/run.py \
    problem.name=alpha_factors problem.dir="$B/src/alpha_factors" experiment=alpha_factors \
    llm=gemini35_flash \
    max_generations=50 redis.port=6391 redis.db=12 \
    experiment_name=alpha_factors_exp12_martin_tailsignal \
    max_concurrent_dags=20 engine_config.max_in_flight=20 max_mutations_per_generation=20 \
    > experiments/logs/exp_12_run.log 2>&1 &
echo $! > experiments/logs/exp_12_run.pid
log "exp_12 запущен, PID $(cat experiments/logs/exp_12_run.pid)"

nohup bash scripts/postrun_exp12.sh >/dev/null 2>&1 &
log "postrun_exp12 запущен"

for i in $(seq 1 240); do
  sleep 10
  if grep -qa "epoch=0 done\|generation 1" experiments/logs/exp_12_run.log 2>/dev/null; then
    log "первая эпоха пошла"; exit 0
  fi
  if ! kill -0 "$(cat experiments/logs/exp_12_run.pid)" 2>/dev/null; then
    log "FATAL: эволюция умерла на старте"; tail -20 experiments/logs/exp_12_run.log; exit 1
  fi
done
log "WARN: 40 мин без первой эпохи, проверь experiments/logs/exp_12_run.log"
