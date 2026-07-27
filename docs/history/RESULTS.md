> **Исторический журнал (архив).** Файл фиксирует результаты и решения по прогонам
> exp_1..exp_16 на момент их проведения и не обновляется под текущее состояние кода.
> Актуальные инструкции по запуску, данным и фитнесу: корневой `README.md`.
> Разбиение партиций, номера сидов и метрики фитнеса с тех пор менялись.

# evolve_alpha: results and how to run

Evolutionary search for single-stock MOEX alpha factors (LLM + MAP-Elites), implementing
`alpha_factors_report _2.pdf`. Built and validated 2026-07-01; audited against the report and
hardened the same day (see "Audit fixes" below).

## What runs

Data (strictly `data/1_day_ticker_data.zip`): daily close-only bars for 49 MOEX names plus
USD/BRENT/RUONIA reference series. IMOEX (the market series for beta) and MCFTRR (the
benchmark) come from the MOEX ISS API; OHLCV and shares outstanding are joined from ISS too.
A factor is a deterministic `entrypoint(panel) -> wide (begin, secid) matrix`. Since
2026-07-02 the candidate is scored through the ТЗ.txt protocol end to end
(`factor_portfolio/tz_sim.py` + `foundation/tz_walkforward.py`):

* long-only top-K book (K <= 30, п.14) with at most 20% per name (п.10), idle cash accruing
  RUONIA (annual %, ACT/365);
* decide on bar t, fill on bar t+1 at the t+1 price (п.9), close or vwap basis (п.14 — две
  оценки исполнения); commission 0.03% per traded notional (п.14);
* rebalance ONLY when the held set changes; incumbents realign to target then, weight moves
  under the 1% step are skipped (п.8-9); between changes positions drift;
* dividends * 0.87 credited to cash on the ex-date when held (п.11); splits scale the share
  count on the actual price-rebase day (п.12, detector in build_panel — the provider's
  split_ratio timing is unreliable: VTBR rebases 4 days late, GMKN 3 days late);
* walk-forward 70 mini-train / 30 val / 30 minitest, step 30 (п.4-6): strategy params are
  re-tuned on each val block by Calmar, the continuous book trades the minitest month, the
  stitched minitest days form the reported daily series (п.5: метрики на каждый день);
* metric card per п.7: Calmar (главная), Sharpe over RUONIA, PnL (unrealized daily with
  dividends and RUONIA), max drawdown.

Fitness is the `fitness` key: the walk-forward Calmar by default, Sharpe with
ALPHA_FITNESS_METRIC=sharpe (the same flag drives stage 2/3 --criterion). RankIC, IC t-stat
(on beta-residual tradable forward returns), and the MAP axes stay as diagnostics.

Partitions per ТЗ п.2-3: data before 2014-01-01 is training-only warmup; the evolution
fitness walk-forward reports minitests over 2014-01-01..2019-12-31 (TRAIN); Stage 2 and the
library selection walk-forward over 2020-01-01..2023-12-31 (VAL); everything after
2024-01-01 is the deferred sample (TEST, gated behind `ALPHA_PARTITION=test`), touched once
by the champion. Factors keep training on adj_close (п.13, formula verified against the
provider: adj_ret = (p_t + 0.87*div_t)/p_{t-1} to the basis point); the simulator trades raw
prices. ТЗ п.14 recency weighting lives in the ladder combiner (exponential sample weights,
ALPHA_RECENCY_HALFLIFE=252) and in the val-block tuning itself.

## How to run

Prerequisites: the `.venv` (Python 3.12, built with `uv`), a Redis server on port 6379, and
`OPENAI_API_KEY` set to your OpenRouter key in `.env`.

    # 1. one-time data build (fetches IMOEX/MCFTRR, then builds the panel)
    PYTHONPATH=src .venv/bin/python scripts/fetch_market_indices.py
    PYTHONPATH=src .venv/bin/python scripts/build_panel.py

    # 1b. no-LLM sanity: all 54 seeds execute, validate, and pass the leak replay
    PYTHONPATH=src .venv/bin/python scripts/smoke_eval.py

    # 2. evolve N generations
    PYTHONPATH=src .venv/bin/python src/gigaevo_core/run.py \
        problem.name=alpha_factors \
        problem.dir=$PWD/src/alpha_factors \
        experiment=alpha_factors max_generations=50

    # 3. archive and rank the evolved factors (writes exp_meta.json for honest DSR n_trials)
    PYTHONPATH=src .venv/bin/python scripts/build_experiment.py --exp N --redis-db 12

    # 4. statistical filters of report Table 4 on VAL (+ AST clone dedup, prefix-replay
    #    leak check, pool PBO)
    PYTHONPATH=src .venv/bin/python scripts/run_stage2.py --exp N          # --strict, --criterion sharpe

    # 5. ТЗ champion: combiner ladder raced on VAL (Table 5), research walk-forward
    #    2014-2024 + deferred sample 2024+, close & vwap, fee sweep 3/10/30 bps,
    #    plus the scheme's Long/Short book as a diagnostic view
    PYTHONPATH=src .venv/bin/python scripts/run_stage3.py --exp N          # --combiner auto|ic_blend|..., --skip-holdout

Gotchas: override `problem.dir` on the CLI (the engine's root config would otherwise reset it
to `problems/alpha_factors`); `redis.db` must be below 16; `max_generations` must be above 0.
Swap the mutation model with `llm=<config>` (see `src/gigaevo_core/config/llm/`).

Market cleaning is a global all-or-nothing switch. `ALPHA_MARKET_CLEAN=resid` (default) cleans
returns of IMOEX beta everywhere: the IC diagnostics and the long-short portfolio are both scored
on residual returns. `ALPHA_MARKET_CLEAN=noresid` scores everywhere on raw returns and lets the
dollar-neutral long-short construction supply market-neutrality. Set it before `run.py` for the
evolution, and pass `--market resid|noresid` to stage 2/3 for a matching champion.

## Selection-methodology audit (2026-07-02, evening)

Full critique of the statistical selection layer; design and rationale in
`docs/superpowers/specs/2026-07-02-audit-fixes-design.md`, pre-registration deltas in
RUNBOOK.md («Поправка к предрегистрации»). Registered deviations from report _2 (ТЗ.txt
untouched): VAL split V1 2020-2022 / V2 2023 against triple reuse; ADF demoted to a
diagnostic, IC-stability (yearly sign + rolling positivity) gates instead; DSR moved to
the V1 selection series with n = correlation-cluster count and all-candidate Sharpe
variance; book-aware comparison series (LS raw, long net of realized beta); correlation
CLUSTERING at 0.70 with one representative per cluster replaces the greedy gate; combiner
race shrunk to 3 arms with an ic_blend default and a 1-SE block-bootstrap replacement
margin on V2; BH-FDR q=0.10 over the relaxed IC gate; one tuner grid {10,20,30}x{1%}
for every book with PnL window scoring and 0.5-SE switch hysteresis; ICIR/mean-IC
tripwires 0.6/0.10; Andrews-floored NW lags; value-level dedup at |corr|>=0.995;
medoid PBO (gate in paper_strict); soft fallback requires --allow-fallback.
task_description aligned with the actual LS scoring. Smoke on exp_3: 112 candidates ->
20 clusters -> 9 admitted -> 2-representative library; margin rule kept ic_blend. 141 tests.

## Feedback fixes (2026-07-02, external review)

Six-point review addressed in one pass:

1. **Long-short book implemented** (the review's top item): `tz_sim` grew `side="long_short"`
   — top-K long + bottom-K short, dollar-neutral 100/100, per-name cap per leg, short pays
   RUONIA+`ALPHA_BORROW_SPREAD` (default 2%/yr, ACT/365) carry and the FULL dividend, signed
   shares through splits/fees/T+1, sign-flip counts as a composition change (п.8). Flags:
   `ALPHA_BOOK=long|long_short` for the evolution loop, `run_stage3 --book` for the champion.
   5 new simulator tests (141 total after the 2026-07-02 audit batch).
2. **Prompt/validator mismatch killed**: task_description no longer promises a dollar-neutral
   LS fitness while the validator scores long-only ТЗ — the FITNESS section now describes the
   actual ТЗ walk-forward book and the launch flags; both ranking tails declared meaningful.
3. **Product layer pinned** (README «Продуктовый слой»): the product is the alpha-factor
   packet; long-only and long-short are the two ТЗ-п.10 monetization wrappers, and the 2024+
   long-only flatness is a wrapper property (rate 16-21%), not a factor failure.
4. **Gate regimes made explicit**: `run_stage2 --gates research_relaxed|paper_strict` presets;
   the regime and its literal thresholds are stamped into the report header so a relaxed run
   cannot be mistaken for the strict one. paper_strict = Table-4 verbatim, no soft fallback.
5. **Reproducibility**: pyproject renamed to `evolve-alpha` with an honest description,
   `requirements.lock.txt` (pip freeze) committed, `data/README.md` with the source-zip
   sha256; README rewritten from the stale plan-phase text (5-min bars / RankIC-primary /
   NotImplemented stubs) to the actual daily ТЗ pipeline.
6. **Holdout discipline**: `RUNBOOK.md` pre-registers the next scoring run (exp_6: LS book,
   paper_strict headline gates, success criteria, verbatim commands) before it starts.

## Audit fixes (2026-07-01, code vs report _2)

* Fitness partition: train_val -> TRAIN only; VAL reserved for selection (report Table 5).
* Stage-2 statistical filters (report Table 4) actually wired in as `scripts/run_stage2.py`;
  previously the gates existed in `factor_research/pool.py` but nothing called them.
* `factor_gate_report` correlated factor and SAME-BAR return (inflated t-stats); now shifts to
  the forward residual return and gates on a Newey-West t-stat at the HLZ bar 3.0.
* Rank-autocorrelation gate direction inverted to match the report (>= 0.8 passes: stable
  ranking, low turnover; the old code rejected sticky factors).
* ADF runs per stock and aggregates (median p + pass share); the old raveled-panel ADF was not
  a time-series test. Note: the report's ADF filter and its autocorr >= 0.8 filter fight each
  other on 1000-bar windows (persistent bounded ranks look like unit roots to ADF), so slow
  factors fail ADF as specified; stage 2 defaults to soft-fallback mode and reports both.
* Deflated Sharpe: n_trials now counts every candidate the run stored (exp_meta.json), and the
  expected-max uses the cross-trial Sharpe variance instead of the 1/T floor.
* Pool-level PBO (CSCV) computed across candidates on VAL and passed into the champion report.
* Look-ahead defense in depth: negative-period guard inside helper SHIFT/DELTA; extended
  regex blacklist (bfill/interpolate/center=True/[::-1]/SHIFT(x,-n)/desc sort_index);
  behavioral prefix-replay check (`factor_research/leakcheck.py`) in smoke_eval and stage 2 —
  it catches full-history normalization that no regex can see.
* Backtest realism: names with no traded bar at formation time are masked out of the book
  (halted stocks used to sit in the denominator with frozen weights); champion reported with a
  3/10/30 bps cost sweep and a capacity flag versus each name's ruble ADV
  (`ALPHA_CAPITAL_RUB`, default 1e9).
* ICIR blend: signed val-ICIR weights (the old `abs()` broke the sign-flip of anti-predictive
  factors); combiner ladder (ridge / elasticnet / lightgbm / lambdarank, fit on TRAIN, frozen)
  plus a causal rolling-ICIR blend selectable in stage 3; LGBMRanker labels binned to 5 grades
  (raw 49-name ranks crashed on the default label_gain table).
* Panel: `div_yield` is now a rolling sum of daily `dividend/close` (split-safe); the old
  `sum(div,252)/close_today` mixed pre-split dividends with post-split prices (T 10:1,
  VTBR 5000:1).
* Seed pool renamed to `seed_<n>_<slug>.py` (n = 1..39) and extended from 24 to 39 factors
  (overnight decomposition, price-volume divergence, FIP, volume-conditioned momentum,
  MOEX-specific 11-12m reversal, vol-of-vol, downside-beta asymmetry, and more; see
  `src/alpha_factors/SEEDS.md`); `initial_programs/__init__.py` removed (the loader used to
  ingest it as a candidate).

## Protocol changes of 2026-07-02 (QuantaAlpha review follow-ups)

* Execution matches the ТЗ everywhere: decide on bar t, buy at the close of t+1, first earned
  bar t+2 (EVAL_PROTOCOL.exec_lag_bars = 2). The IC family targets the same tradable return,
  so fast alphas that die within a day now show their real (near-zero) worth.
* Selection criterion is a launch flag: Calmar by default, ALPHA_FITNESS_METRIC=sharpe (env,
  picked up by the evolution `fitness` key) or --criterion sharpe (stage 2/3) to switch.
* Structural duplicate control: stage 2 collapses AST rename-clones (subtree-hash Jaccard
  >= 0.95: renamed variables, docstring edits, same-bucket window nudges) before any
  evaluation; smaller formula tweaks pass and are judged behaviorally by the 0.70
  return-correlation gate. Calibrated so legit seeds sharing the residualization prelude
  (max 0.913) stay distinct.

Architecture review vs the pipeline scheme + report _2 (2026-07-02, second pass):

* in-loop leak checks confirmed live (ValidateCodeStage safe_mode=True in both pipeline
  builders; the extended DANGEROUS_PATTERNS regexes fire inside the mutation loop);
* validate now cheap-rejects on coverage BEFORE the expensive walk-forward (scheme's
  'базовые метрики -> основная метрика' ordering);
* combiner selection moved to VAL per report Table 5 (--combiner auto, the default);
* Table-5 cost sweep (3/10/30 bps) and the scheme's Long/Short portfolio block restored
  as champion outputs; combiner features winsorized at median +- 3 MAD per Table 5;
* known deviations, documented: feature-level beta-neutralization inside the combiner is
  not implemented (the TARGET is beta-residualized, which carries the intent); alphalens/
  empyrical replaced by native implementations; ADF/ICIR/DSR literal thresholds conflict
  on daily data (soft-fallback mode); universe is 49 names versus the report's interim 18
  (the report itself plans 50).

## Results

exp_1 (6 generations, OpenRouter Gemini Flash, bred under the OLD dollar-neutral LS regime;
wire-through only — a fresh evolution run under the ТЗ fitness is the real experiment):

- ТЗ-protocol wire-through: AST dedup drops 2 clones; stage 2 admits 12 of 17 soft-fallback
  (NW t-stats on unseen VAL 4.2-6.4); pool PBO on market-excess val series 0.38 (pass).
- Combiner ladder raced on VAL (Table 5 model selection): ic_blend 0.955 beats
  ic_blend_rolling 0.74, lightgbm 0.70, ridge 0.37, elasticnet 0.29, lambdarank 0.32 —
  the simple end wins on a 4-factor library, as expected.
- Champion (ic_blend, 4 factors; correlation gate on market-excess walk-forward returns,
  otherwise the common long-only beta collapses the library to one): research 2014-2023
  close Calmar 0.93 / Sharpe-over-RUONIA 1.10 / +2229% / MDD 40% (vwap 0.84/1.01/+1760%);
  fee sweep: 0.78 at 10 bps, 0.37 at 30 bps. Deferred sample 2024+ long-only: flat
  (-0.1% close, -0.5% vwap) — the 16-21% rate regime beats a long-only book bred by six
  generations of the OLD LS fitness, and the holdout outcome of this tiny archive is
  fragile to preprocessing details (+21.7% before the Table-5 winsorization, ~0% after).
- The Long/Short DIAGNOSTIC view of the same composite (scheme's L/S block) stays strongly
  positive out-of-sample: holdout Calmar 2.27, Sharpe 1.89, +32.5%, MDD 5.4%, beta -0.04 —
  the cross-sectional alpha is alive; the long-only ТЗ wrapper caps it in a bear/high-rate
  regime. Research L/S: Calmar 0.36, Sharpe 0.96, beta -0.01.
- 122 unit and integration tests pass; 39/39 seeds valid and leak-clean; every seed earns a
  positive ТЗ walk-forward Calmar on the fitness span (train), best: mom_12_1 1.96,
  mom_12_7_echo 1.91, resid_mom 1.74.

Artifacts live in `experiments/exp_1/`: `SUMMARY.md`, `stage2_report.{json,md}`, ranked
buckets, `all_elites/<id>/`, and `champion/{test_metrics*.json, *.png}`.
