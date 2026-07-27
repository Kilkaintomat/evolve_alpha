#!/usr/bin/env bash
# postrun exp_17/18/19 — A/B/C по цели эволюции (tk_pnl_ulcer / ricir / rank_ic).
#
# Ждёт финиша всех трёх эволюций (max_generations=100), затем по каждому:
#   build_experiment (redis :639X db0 -> all_elites/)
#   run_stage2       (стат-гейты на VAL-V1 2022: dedup, leakcheck, Deflated Sharpe, PBO/CSCV)
#   run_stage3       (комбайнер на VAL-V2 2023 + ОДНОКРАТНОЕ ВСКРЫТИЕ TEST 2024+ -> test_metrics.json)
#   selection_no_cluster.json (из stage2 admitted; фолбэк — топ архива)
# В конце — сравнительные графики A/B/C: fig_growth_compare_{full,val,test}.pdf.
#
# ВНИМАНИЕ: stage3 без --skip-holdout вскрывает холдаут 2024+ ОДИН РАЗ на эксперимент
# (флаг experiments/exp_N/test/UNLOCKED_ONCE.flag). Повторный прогон потребует ручного
# снятия флага. Это осознанное решение (замеры на тесте запрошены).
#
# Запуск (в tmux, см. CLAUDE.md):
#   tmux new-session -d -s postrun171819 \
#     'cd /home/kulichenko/trading/evolve_alpha && bash scripts/postrun_exp171819.sh'
set -u
B=/home/kulichenko/trading/evolve_alpha
cd "$B"
PY=.venv/bin/python
LOG=experiments/logs/postrun_171819.log
mkdir -p experiments/logs
log(){ echo "[postrun $(date '+%m-%d %H:%M:%S')] $*" | tee -a "$LOG"; }

port_of(){ case $1 in 17) echo 6393;; 18) echo 6394;; 19) echo 6395;; esac; }
fit_of(){  case $1 in 17) echo tk_pnl_ulcer;; 18) echo ricir;; 19) echo rank_ic;; esac; }
# мягкий настоящий гейт (t-stat>=1.0, DSR>=0.1, autocorr>=0.7) для всех трёх:
# допускаем ВСЕ факторы, проходящие порог (не top-N, не research-only fallback).
gates_of(){ echo ensemble; }

# helper байт-идентичен базовому у всех трёх снапшотов; helper на путь для exec-а факторов.
# ALPHA_GATE_START/END = полный VAL 2022-2023 (штатно для схемы FIT-2021, как exp11/14;
# дефолт splits.py брал только 2022 = маломощный гейт на кризисном годе, без утечки оба).
COMMON_ENV="ALPHA_TARGET_MODE=ruonia_excess ALPHA_BOOK=long ALPHA_ULCER_LAMBDA=12.4 \
  ALPHA_GATE_START=2022-01-01 ALPHA_GATE_END=2023-12-31 \
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 \
  PYTHONPATH=src:$B/src/alpha_factors"

engine_alive(){ # $1=exp N; 1 если жив РЕАЛЬНЫЙ python-движок (исключаем argv tmux-сервера)
  local c
  c=$(pgrep -af "\.venv/bin/python .*run\.py.*alpha_factors_exp${1}[^0-9]" 2>/dev/null | grep -vc 'tmux')
  [ "${c:-0}" -gt 0 ]
}

wait_done(){
  local n=$1
  log "жду финиша exp_$n (эволюция до 100 эпох)..."
  while engine_alive "$n"; do sleep 60; done
  local g
  g=$(grep -aoE 'generation [0-9]+ -> [0-9]+' experiments/logs/exp_${n}_resume100.log 2>/dev/null | tail -1)
  log "exp_$n: эволюция завершена (последнее: $g)"
}

postrun_one(){
  local n=$1 port fit gates
  port=$(port_of $n); fit=$(fit_of $n); gates=$(gates_of $n)
  log "===== exp_$n (fitness=$fit, redis :$port, gates=$gates) ====="

  log "exp_$n: build_experiment"
  env $COMMON_ENV ALPHA_FITNESS_METRIC=$fit ALPHA_REDIS_HOST=127.0.0.1 ALPHA_REDIS_PORT=$port \
    $PY scripts/build_experiment.py --exp $n --redis-db 0 --prefix alpha_factors >>"$LOG" 2>&1 \
    || { log "exp_$n: build FAILED"; return 1; }

  log "exp_$n: run_stage2 (МЯГКИЕ гейты ensemble t>=1.0/DSR>=0.1, VAL 2022-2023, book=topk)"
  # настоящий мягкий гейт: допускаем ВСЕ факторы, проходящие порог (без --allow-fallback,
  # без top-N cap, без research-only). Сколько прошло — столько и берём в библиотеку.
  env $COMMON_ENV ALPHA_FITNESS_METRIC=$fit ALPHA_STAGE2_BOOK=topk \
    $PY scripts/run_stage2.py --exp $n --gates $gates --book long_only >>"$LOG" 2>&1 \
    || log "exp_$n: stage2 WARN (продолжаю)"

  log "exp_$n: run_stage3 + ВСКРЫТИЕ TEST 2024+ (однократно; БЕЗ --allow-ungated:"
  log "        ungated archive-top фолбэк пропускает prefix-replay => может протащить утечку."
  log "        если stage2 допустил 0 — stage3 честно откажется, а не выдаст невалидированного чемпиона)"
  env $COMMON_ENV ALPHA_FITNESS_METRIC=$fit \
    $PY scripts/run_stage3.py --exp $n --no-cluster --combiner auto --book long_only \
      >>"$LOG" 2>&1 \
    || log "exp_$n: stage3 WARN (продолжаю)"

  log "exp_$n: selection_no_cluster.json (из stage2 admitted, с проверкой all_elites)"
  env $COMMON_ENV $PY - "$n" "$fit" "$gates" >>"$LOG" 2>&1 <<'PY'
import json, sys, pathlib
n, fit, gates = sys.argv[1], sys.argv[2], sys.argv[3]
d = pathlib.Path(f"experiments/exp_{n}")
elites = {p.name for p in (d / "all_elites").glob("*/")}
ids = []
s2p = d / "stage2_report.json"
if s2p.exists():
    s2 = json.loads(s2p.read_text())
    # предпочитаем более полный набор: library -> admitted -> hard_admitted
    for key in ("library", "admitted", "hard_admitted"):
        v = s2.get(key)
        if not v:
            continue
        for e in v:
            sid = e.get("id") or e.get("short_id") if isinstance(e, dict) else e
            if sid and str(sid) in elites and str(sid) not in ids:
                ids.append(str(sid))
        if ids:
            break
if ids:
    (d / "selection_no_cluster.json").write_text(json.dumps({
        "exp": int(n), "fitness_metric": fit, "book": "long_only",
        "target_mode": "ruonia_excess", "stage2_book": "topk",
        "stage2_gates": gates, "no_cluster": True,
        "admitted": ids, "n_admitted": len(ids),
    }, indent=2))
    print(f"selection: {len(ids)} допущенных факторов")
else:
    print("selection: пусто — график будет по фолбэку топ-5 архива по фитнесу")
PY
  log "exp_$n: готов"
}

log "############ postrun exp_17/18/19 стартовал ############"
for n in 17 18 19; do wait_done $n; done
for n in 17 18 19; do postrun_one $n; done

log "ABC-графики: fig_growth_compare_{full,val,test}.pdf (TEST через ALPHA_HOLDOUT_OK=1)"
env ALPHA_TARGET_MODE=ruonia_excess ALPHA_BOOK=long ALPHA_HOLDOUT_OK=1 \
    PYTHONPATH=src:$B/src/alpha_factors \
  $PY scripts/plot_tk_compare_abc.py --exps 17 18 19 --include-holdout >>"$LOG" 2>&1 \
  && log "ABC-графики готовы" || log "ABC-графики FAILED (см. лог)"

log "############ ВСЁ ГОТОВО ############"
{ echo "--- artifacts ---"; ls -la experiments/exp_tk_abc/ 2>/dev/null; \
  for n in 17 18 19; do echo "exp_$n champion:"; ls experiments/exp_${n}/champion/ 2>/dev/null; done; } >>"$LOG" 2>&1
