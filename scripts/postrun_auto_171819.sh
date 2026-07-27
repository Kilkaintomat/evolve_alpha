#!/usr/bin/env bash
# Per-experiment AUTO postrun for exp_17/18/19 (2026-07-24, PIT-clean re-run).
#
# The moment EACH evolution run finishes training (reaches max_generations and run.py
# exits), this processes THAT experiment independently — it does not wait for the others:
#   build_experiment  redis :639X db0 -> experiments/exp_N/all_elites/  (+ insights.md per factor)
#   run_stage2        statistical gates on the UNSEEN VAL 2022-2023 (leak-check HARD, ensemble)
#   run_stage3        combiner on VAL + the ONE-TIME TEST 2024+ open -> test_metrics.json
#   selection_no_cluster.json  (admitted factors, or top-archive fallback)
#   per-experiment growth plots:  fig_growth_compare_{full,val,test}.pdf  (like exp_16)
# After all three finish, one A/B/C comparison chart across the runs.
#
# Holdout note: run_stage3 opens the 2024+ deferred sample ONCE per experiment
# (experiments/exp_N/test/UNLOCKED_ONCE.flag). The plots re-read it with
# ALPHA_HOLDOUT_OK=1 + ALPHA_PARTITION=test. No factor is selected on the holdout.
#
# Launch (in tmux, see CLAUDE.md):
#   tmux new-session -d -s postrun_auto \
#     'cd /home/kulichenko/trading/evolve_alpha && bash scripts/postrun_auto_171819.sh 2>&1 | tee experiments/logs/postrun_auto.log'
set -u
B=/home/kulichenko/trading/evolve_alpha
cd "$B"
PY=.venv/bin/python
mkdir -p experiments/logs
log(){ echo "[postrun-auto $(date '+%m-%d %H:%M:%S')] $*"; }
port_of(){ case $1 in 17) echo 6393;; 18) echo 6394;; 19) echo 6395;; esac; }
fit_of(){  case $1 in 17) echo tk_pnl_ulcer;; 18) echo ricir;; 19) echo rank_ic;; esac; }

# Shared env. PYTHONPATH=src:src/alpha_factors resolves BOTH `from helper import *` and the
# alpha_448 `from seed_pools.ops import ...`. GATE window = full unseen VAL 2022-2023.
# ALPHA_MAX_MDD=0.40 (2026-07-24): relax the fit-span drawdown ceiling from a starvation-
# inducing 0.20 to a SANE 0.40. Over 2014-2021 the MOEX itself fell ~33% (2020 COVID), so a
# long-only top-10 book routinely draws down past 20%; the 0.20 hard cut rejected adequate
# factors regardless of predictive skill. Quality now comes from the statistical battery
# (t>=2.0 on unseen VAL, FDR<=0.10, DSR>=0.5, PBO<0.5); drawdown is a sanity ceiling, and the
# fitness already penalizes it softly (Ulcer). Set ALPHA_MAX_MDD lower to re-tighten.
COMMON_ENV="ALPHA_TARGET_MODE=ruonia_excess ALPHA_BOOK=long ALPHA_ULCER_LAMBDA=12.4 \
  ALPHA_GATE_START=2022-01-01 ALPHA_GATE_END=2023-12-31 ALPHA_MAX_MDD=0.40 \
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 \
  PYTHONPATH=src:$B/src/alpha_factors"

engine_alive(){ # 1 while the real python evolution process for exp_$1 is running
  pgrep -af "\.venv/bin/python .*run\.py.*alpha_factors_exp${1}[^0-9]" 2>/dev/null | grep -vq tmux
}

wait_done(){
  local n=$1
  log "exp_$n: жду финиша эволюции (max_generations=50)..."
  while engine_alive "$n"; do sleep 60; done
  log "exp_$n: эволюция завершена — стартую замеры на VAL и TEST"
}

postrun_one(){
  local n=$1 port fit LOG
  port=$(port_of "$n"); fit=$(fit_of "$n"); LOG="experiments/logs/postrun_${n}.log"
  # Idempotency: a full postrun ends with the growth plots + evolution graphs. If both are
  # already present, this experiment is done — skip it so a restart doesn't redo stage2/stage3
  # (and doesn't hit the one-time TEST-unlock lock).
  if [ -f "experiments/exp_${n}/plots/fig_growth_compare_test.pdf" ] \
     && [ -f "experiments/exp_${n}/plots/evo_children.png" ]; then
    log "exp_$n: постран уже завершён (графики на месте) — пропускаю"; return 0
  fi
  log "===== exp_$n (fitness=$fit, redis :$port) START =====" | tee -a "$LOG"

  log "exp_$n: build_experiment (+ insights.md на каждый фактор)" | tee -a "$LOG"
  env $COMMON_ENV ALPHA_FITNESS_METRIC=$fit ALPHA_REDIS_HOST=127.0.0.1 ALPHA_REDIS_PORT=$port \
    $PY scripts/build_experiment.py --exp "$n" --redis-db 0 --prefix alpha_factors >>"$LOG" 2>&1 \
    || { log "exp_$n: build FAILED (см. $LOG)"; return 1; }

  # EVOLUTION graphs (per-child, from the live redis) — the exp_16/pre_pit reference layout:
  # evo_children.png (each persisted child as a dot x=child# y=fitness, invalid as X, best-so-
  # far line, validity funnel) and metrics_children.png (per-child metric panels).
  log "exp_$n: графики ЭВОЛЮЦИИ (evo_children + metrics_children)" | tee -a "$LOG"
  env $COMMON_ENV $PY scripts/plot_evo_children.py \
      --redis-db 0 --redis-port "$port" --prefix alpha_factors --name "exp${n}" \
      --run-log "experiments/logs/exp_${n}_run.log" \
      --out "experiments/exp_${n}/plots" >>"$LOG" 2>&1 \
    && log "exp_$n: эволюция -> experiments/exp_${n}/plots/{evo_children,metrics_children}.png" \
    || log "exp_$n: evolution graphs FAILED (см. $LOG)"

  # research_relaxed = REAL significance bar so adequate factors are admitted, not noise:
  # NW t-stat >= 2.0, Deflated-Sharpe >= 0.5, Benjamini-Hochberg FDR q <= 0.10, rank-autocorr
  # >= 0.7 — ON TOP of the unconditional hard gates (leak-check, fit-span consistency, the 20%
  # max-drawdown ceiling, IC sign-stability). ensemble (t>=1.0/DSR>=0.1/FDR 0.25) was too loose.
  # Primary bar: research_relaxed (t>=2.0, DSR>=0.5, FDR<=0.10) + hard leak/fit-consistency/
  # MDD/stab gates. If those admit ZERO (strict gates can starve a clone-sparse archive), fall
  # back to the top-15 LEAK-CLEAN, profitable-on-fit, low-turnover factors by NW t-stat — a
  # quality-filtered library, NOT garbage, and never empty. The report stamps soft-fallback.
  log "exp_$n: run_stage2 — гейты на UNSEEN VAL 2022-2023 (leak HARD; research_relaxed t>=2.0/DSR>=0.5/FDR<=0.10; leak-clean fallback если пусто)" | tee -a "$LOG"
  env $COMMON_ENV ALPHA_FITNESS_METRIC=$fit ALPHA_STAGE2_BOOK=topk \
    $PY scripts/run_stage2.py --exp "$n" --gates research_relaxed --book long_only \
      --allow-fallback --fallback-top 15 >>"$LOG" 2>&1 \
    || log "exp_$n: stage2 WARN (продолжаю)"

  log "exp_$n: run_stage3 — комбайнер на VAL + ОДНОКРАТНОЕ вскрытие TEST 2024+" | tee -a "$LOG"
  env $COMMON_ENV ALPHA_FITNESS_METRIC=$fit \
    $PY scripts/run_stage3.py --exp "$n" --no-cluster --combiner auto --book long_only >>"$LOG" 2>&1 \
    || log "exp_$n: stage3 WARN (продолжаю)"

  log "exp_$n: selection_no_cluster.json (допущенные факторы, иначе топ архива)" | tee -a "$LOG"
  env $COMMON_ENV $PY - "$n" "$fit" >>"$LOG" 2>&1 <<'PY'
import json, sys, pathlib
n, fit = sys.argv[1], sys.argv[2]
d = pathlib.Path(f"experiments/exp_{n}")
elites = {p.name for p in (d / "all_elites").glob("*/")}
ids = []
s2p = d / "stage2_report.json"
if s2p.exists():
    s2 = json.loads(s2p.read_text())
    for key in ("library", "admitted", "hard_admitted"):
        for e in (s2.get(key) or []):
            sid = (e.get("id") or e.get("short_id")) if isinstance(e, dict) else e
            if sid and str(sid) in elites and str(sid) not in ids:
                ids.append(str(sid))
        if ids:
            break
if ids:
    (d / "selection_no_cluster.json").write_text(json.dumps(
        {"exp": int(n), "fitness_metric": fit, "book": "long_only",
         "target_mode": "ruonia_excess", "stage2_book": "topk", "stage2_gates": "research_relaxed",
         "no_cluster": True, "admitted": ids, "n_admitted": len(ids)}, indent=2))
    print(f"selection: {len(ids)} допущенных факторов")
else:
    print("selection: пусто — графики пойдут по фолбэку топ-5 архива по фитнесу")
PY

  # Growth graphs (user spec): on val AND test draw the top-5 admitted factors BRIGHT + the mix
  # of ALL admitted BOLD, every other admitted factor FAINT; + RUONIA/IMOEX. Same for full.
  log "exp_$n: growth-графики full / val / test (топ-5 ярко + смесь жирно + прочие бледно)" | tee -a "$LOG"
  env $COMMON_ENV ALPHA_HOLDOUT_OK=1 ALPHA_PARTITION=test \
    $PY scripts/plot_growth_selected.py --exp "$n" --fitness "$fit" --include-holdout \
      --out "experiments/exp_${n}/plots" >>"$LOG" 2>&1 \
    && log "exp_$n: графики -> experiments/exp_${n}/plots/fig_growth_compare_{full,val,test}.pdf" \
    || log "exp_$n: plots FAILED (см. $LOG)"

  log "===== exp_$n DONE =====" | tee -a "$LOG"
}

log "############ postrun-auto стартовал: жду финиша каждого экспа независимо ############"
# Each experiment: wait for ITS OWN training to finish, then process it — all three in parallel.
for n in 17 18 19; do
  ( wait_done "$n"; postrun_one "$n" ) &
done
wait
log "все три per-experiment пострана завершены"

# A/B/C comparison across the three finished runs (separate out-dir, no overwrite of per-exp plots)
log "A/B/C сравнение: experiments/exp_tk_abc/fig_growth_compare_{full,val,test}.pdf"
env $COMMON_ENV ALPHA_HOLDOUT_OK=1 ALPHA_PARTITION=test \
  $PY scripts/plot_tk_compare_abc.py --exps 17 18 19 --include-holdout \
    --out-dir experiments/exp_tk_abc --no-copy >>"experiments/logs/postrun_auto.log" 2>&1 \
  && log "A/B/C готово" || log "A/B/C FAILED (см. postrun_auto.log)"
log "############ ВСЁ ГОТОВО ############"
