#!/usr/bin/env bash
# exp_11: контур после пост-мортема exp_9 (2026-07-09, diagnostics/ + plan optimized-frolicking-kay).
#   fitness  = ricir: recency-RankICIR (half-life 252) - 0.005 x годовой оборот tail-signal книги,
#              спан данных train_val, обрезанный по 2021-12-31 (ALPHA_FITNESS_END);
#   книга    = long-short signal-веса, хвосты 20% (ALPHA_WEIGHTS=signal, ALPHA_SIGNAL_TAIL=0.2);
#   гейты    = stage2 --gates ensemble на НЕВИДАННЫХ 2022-2023 (ALPHA_GATE_START/END);
#   комбайнер= ic_blend_rolling пререгистрирован, гонка на V2 отключена;
#   холдаут  = postrun НЕ вскрывает 2024+ (всегда --skip-holdout); вскрытие только вручную.
# Redis :6391 (.redis_runtime2, NFS), db11. Pre-flight обоснование:
#   experiments/exp_9/diagnostics/recency_span_preflight.json (rho +0.585 при cutoff 2021).
set -u
B=/mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/alpha_researcher/evolve_alpha
RS=/mnt/virtual_ai0001071-04017_SR004-nfs1/NFS1-SR008/users/iana_kulichenko/alpha_researcher/evolve_strategies/gigaevo_env/bin/redis-server
cd "$B"

log() { echo "[launch11 $(date '+%H:%M:%S')] $*"; }

# 0) отказ, если exp_11 уже жив
PID=$(cat experiments/logs/exp_11_run.pid 2>/dev/null || true)
if [ -n "${PID:-}" ] && kill -0 "$PID" 2>/dev/null; then
  log "exp_11 уже жив (PID $PID), выходим"; exit 1
fi

# 1) redis :6391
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

# 1b) db11 должна быть пустой (свежий старт, не резюм)
.venv/bin/python - <<'EOF' || { echo "[launch11] FATAL: db11 не пуста — это чей-то стейт, не затираем"; exit 1; }
import sys, redis
n = redis.Redis(port=6391, db=11).dbsize()
print(f"db11: dbsize={n}")
sys.exit(0 if n == 0 else 1)
EOF

# 2) эволюция с нуля. ВАЖНО: task_description.txt и metrics.yaml запекаются в промпт
#    ПРИ СТАРТЕ (FixedDirPromptFetcher кэширует файлы) — версия v2 с DEPRECATED-блоком
#    должна лежать в репо ДО запуска, правки на лету движок не подхватит.
#    Diversity-контур: WeightedEliteSelector (factor_3d.yaml), ось ниш style_max_corr,
#    клон-гейт до бэктеста (ALPHA_CLONE_CACHE, отказ клонам без прироста фитнеса).
mkdir -p experiments/exp_11
rm -rf experiments/exp_11/clone_cache && mkdir -p experiments/exp_11/clone_cache

# 2a) изолированная fitness-панель (leak-аудит C1): процессу эволюции подсовывается
#     директория, в которой физически НЕТ данных после ALPHA_FITNESS_END и нет
#     test.parquet — даже самозагрузка кодом кандидата не достанет будущее.
.venv/bin/python - <<'EOF' || { echo "[launch11] FATAL: не собралась fitness-панель"; exit 1; }
import pandas as pd, pathlib, shutil
src, dst = pathlib.Path("data/panel"), pathlib.Path("data/panel_fitness")
dst.mkdir(parents=True, exist_ok=True)
shutil.copy(src / "train.parquet", dst / "train.parquet")
val = pd.read_parquet(src / "val.parquet")
cut = val[val.index.get_level_values("begin") <= pd.Timestamp("2021-12-31")]
cut.to_parquet(dst / "val.parquet")
(dst / "test.parquet").unlink(missing_ok=True)
print(f"panel_fitness: val {len(val):,} -> {len(cut):,} rows (<= 2021-12-31), test отсутствует")
EOF
EXP11_ENV="ALPHA_FITNESS_METRIC=ricir ALPHA_FITNESS_PARTITION=train_val ALPHA_FITNESS_END=2021-12-31 \
ALPHA_PANEL_DIR=$B/data/panel_fitness \
ALPHA_FITNESS_HALFLIFE=252 ALPHA_TURNOVER_PENALTY=0.005 \
ALPHA_BOOK=long_short ALPHA_WEIGHTS=signal ALPHA_SIGNAL_TAIL=0.2 \
ALPHA_CLONE_CACHE=$B/experiments/exp_11/clone_cache ALPHA_CLONE_CORR=0.95"
env $EXP11_ENV OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONPATH=src \
  nohup .venv/bin/python src/gigaevo_core/run.py \
    problem.name=alpha_factors problem.dir="$B/src/alpha_factors" experiment=alpha_factors \
    llm=gemini35_flash \
    max_generations=50 redis.port=6391 redis.db=11 \
    experiment_name=alpha_factors_exp11_ricir_tailsignal \
    max_concurrent_dags=20 engine_config.max_in_flight=20 max_mutations_per_generation=20 \
    > experiments/logs/exp_11_run.log 2>&1 &
echo $! > experiments/logs/exp_11_run.pid
log "exp_11 запущен, PID $(cat experiments/logs/exp_11_run.pid)"

# 3) postrun (stage2/3 после смерти эволюции; холдаут НЕ вскрывает)
nohup bash scripts/postrun_exp11.sh >/dev/null 2>&1 &
log "postrun_exp11 запущен"

# 4) ждём первую эпоху (сиды + первая генерация; таймаут 40 мин)
for i in $(seq 1 240); do
  sleep 10
  if grep -q "epoch=0 done\|generation 1" experiments/logs/exp_11_run.log 2>/dev/null; then
    log "первая эпоха пошла"; exit 0
  fi
  if ! kill -0 "$(cat experiments/logs/exp_11_run.pid)" 2>/dev/null; then
    log "FATAL: эволюция умерла на старте"; tail -20 experiments/logs/exp_11_run.log; exit 1
  fi
done
log "WARN: 40 мин без первой эпохи, проверь experiments/logs/exp_11_run.log"
