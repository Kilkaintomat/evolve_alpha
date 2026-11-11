# Authors

evolve_alpha was designed and developed by Iana Kulichenko, Pavel Vokhmyanin and
Denis Rakhmankin: the factor evolution contour, the backtests, the selection methodology
and the launch tooling.

- Iana Kulichenko
- Pavel Vokhmyanin
- Denis Rakhmankin

## Areas of work

| Area | Main paths |
|---|---|
| Factor evolution contour: task context, fitness functions, causality stage, LLM transport, MAP-Elites cell policy | `src/alpha_factors/`, `src/alpha_pipeline/`, `src/alpha_runtime/`, `src/objectives/` |
| Backtests: the walk-forward book of the specification, the long-short and dual-ranking books, the top-k/drop-n book, costs and calendar | `src/factor_portfolio/`, `src/foundation/tz_walkforward.py`, `src/foundation/costs.py`, `src/foundation/trading_calendar.py` |
| Selection methodology: look-ahead checks, structural dedup, Stage 2 gate registry and presets, factor library, Stage 3 combiner, one-time holdout | `src/factor_research/`, `scripts/run_stage2.py`, `scripts/run_stage3.py`, `src/foundation/holdout_lock.py` |
| Data and splits: panel contract, universe, period boundaries, behavior axes of the grid | `src/foundation/`, `scripts/prepare_data.py`, `scripts/import_data.py` |
| Launch tooling: run contract, preflight, launcher, post-run chain, reports and plots | `Makefile`, `scripts/run_alpha.sh`, `scripts/postrun_alpha.sh`, `scripts/build_run_contract.py`, `scripts/preflight.py`, `scripts/stage_finale.py` |

GigaEvo adapted for trading by Iana Kulichenko, Pavel Vokhmyanin and Denis Rakhmankin.
The base GigaEvo engine is MIT, Copyright (c) 2025 AI Research. The trading-specific
extensions and changes are listed in
[src/gigaevo_core/TRADING_MODIFICATIONS.md](src/gigaevo_core/TRADING_MODIFICATIONS.md).

## Third-party components

These components are not authored by the three authors above. They keep their own
authors and licenses.

| Component | Where it is used | Origin |
|---|---|---|
| GigaEvo engine | `src/gigaevo_core/` except the files listed in `TRADING_MODIFICATIONS.md` | gigaevo-core, MIT License, Copyright (c) 2025 AI Research, see `src/gigaevo_core/LICENSE` |
| Alpha101 formulas | `src/seed_pools/alpha101/`, files `seed_a101_*` in `alpha_448/` and `alpha_150/` | Z. Kakushadze, 101 Formulaic Alphas (2016) |
| Alpha158 features | `src/seed_pools/alpha158/`, files `seed_a158_*` in `alpha_448/` and `alpha_150/` | Microsoft qlib, `Alpha158DL.get_feature_config` |
| Alpha191 formulas | `src/seed_pools/alpha191/`, files `seed_a191_*` in `alpha_448/` and `alpha_150/` | Guotai Junan Securities (GTJA), 191 price-volume alpha formulas |
| TopkDropoutStrategy mechanics | `src/factor_portfolio/topk_sim.py` | Microsoft qlib, `qlib.contrib.strategy.signal_strategy.TopkDropoutStrategy` |
| Definitions behind the rolling operators `SLOPE_T`, `RSQUARE_T`, `RESI_T`, `QUANTILE` | `src/seed_pools/ops.py` | Microsoft qlib operators BETA, RSQR, RESI, QTLU, QTLD |
| Python packages | `pyproject.toml`, `requirements.runtime.lock.txt`, `requirements.lock.txt` | each package under its own license |

The formulas of the three published sets were transcribed to this code base. Their
authorship stays with the cited sources and is not claimed here.

## Authorship commitment

Authorship commitment (HMAC-SHA256): ebd16ef04962560a7efd510a112e5bdc8c112ef5c2e417920002f9cae9563fcf

The opening of this commitment is held offline by the three authors together.
