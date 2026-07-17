# Codebase Structure

**Analysis Date:** 2026-07-17

## Directory Layout

```
evolve_alpha/
├── src/
│   ├── gigaevo_core/                 # vendored `gigaevo` engine package (editable pip install)
│   │   ├── run.py                    # Hydra entry point (@hydra.main) — THE evolution launcher
│   │   ├── pyproject.toml            # gigaevo's own package metadata
│   │   ├── config/                   # Hydra config tree (composition root: config/config.yaml)
│   │   │   ├── config.yaml           # top-level defaults list
│   │   │   ├── algorithm/            # MAP-Elites axes + island wiring (factor_3d.yaml = active)
│   │   │   ├── experiment/           # per-experiment overrides (alpha_factors.yaml = active)
│   │   │   ├── evolution/            # engine choice (default | steady_state = active)
│   │   │   ├── llm/                  # LLM backend selection (one YAML per model/router)
│   │   │   ├── pipeline/             # DAG pipeline-builder choice (auto = active)
│   │   │   ├── redis/, runner/, scheduling/, loader/, logging/, metrics/, prompts/,
│   │   │   │   prompt_fetcher/, memory/, ideas_tracker/, migration_bus/, constants/
│   │   │   └── ...                   # one subdirectory per Hydra config group
│   │   └── gigaevo/                  # `import gigaevo.*` — the engine's actual source
│   │       ├── evolution/            # engine loop, MAP-Elites strategies, mutation, scheduling, bus
│   │       │   ├── engine/           # EvolutionEngine, SteadyStateEvolutionEngine, config, acceptor
│   │       │   ├── strategies/       # islands, elite/archive/migrant selectors, behavior space
│   │       │   ├── mutation/         # LLMMutationOperator, ParentSelector, MutationSpec
│   │       │   ├── scheduling/       # DAG-eval-time prediction/prioritization (LPT etc.)
│   │       │   ├── storage/          # RedisArchiveStorage (behavior-cell -> program id)
│   │       │   └── bus/              # cross-instance migration bus (disabled for alpha_factors)
│   │       ├── programs/             # Program model, DAG engine, Stage library
│   │       │   ├── program.py, program_state.py, core_types.py
│   │       │   ├── dag/              # DAG, DAGAutomata (networkx scheduling), compatibility
│   │       │   ├── stages/           # all Stage implementations (validation, execution, metrics,
│   │       │   │   │                 #  insights, lineage, memory, optimization/{cma,optuna})
│   │       │   │   └── python_executors/  # subprocess sandbox for candidate code
│   │       │   └── metrics/          # MetricsContext, MetricsFormatter
│   │       ├── database/             # ProgramStorage (abstract) + RedisProgramStorage + state_manager
│   │       │   └── redis/            # low-level Redis connection/keys/lock/metrics helpers
│   │       ├── runner/               # DagRunner, DAGBlueprint
│   │       ├── llm/                  # MultiModelRouter, BanditModelRouter, token tracking
│   │       │   └── agents/           # LangGraph mutation agent factory
│   │       ├── prompts/              # Jinja/text prompt templates (mutation, lineage, insights, ...)
│   │       ├── problems/             # ProblemContext/ProblemLayout (problem-dir contract + scaffolder)
│   │       │   └── types/programs/templates/  # jinja templates for `gigaevo scaffold`
│   │       ├── entrypoint/           # PipelineBuilder implementations, EvolutionContext
│   │       ├── memory/, memory_platform/      # optional retrieval memory (unused: memory=none)
│   │       └── utils/                # logging setup, trackers (TensorBoard/W&B), metrics collectors
│   ├── alpha_factors/                 # THE active problem plugged into gigaevo
│   │   ├── task_description.txt      # prompt shown to the mutation LLM
│   │   ├── metrics.yaml              # MetricSpec per metric (fitness primary key + MAP axes)
│   │   ├── validate.py               # fitness function (ТЗ walk-forward Calmar/Sharpe/...)
│   │   ├── context.py                # build_context() -> panel (makes the problem "contextual")
│   │   ├── helper.py                 # RANK() and other helpers importable by candidate code
│   │   ├── SEEDS.md                  # taxonomy / literature provenance of the 60 seeds
│   │   └── initial_programs/         # seed_<N>_<name>.py — one factor per file (60 files)
│   ├── alpha_factors_exp13/          # frozen problem-dir snapshot for the exp13 fitness contour
│   ├── alpha_factors_exp14/          # frozen problem-dir snapshot for the exp14 fitness contour
│   ├── foundation/                   # harness: data loading, partitions, walk-forward (LLM-invisible)
│   │   ├── panel_loader.py, splits.py, eval_protocol.py, tz_walkforward.py, market_series.py
│   │   ├── scoring.py, signal_from_factor.py, pop_stats.py
│   │   └── ast_guard.py, causality_preflight.py, data_loader.py, walkforward.py  # legacy/dormant
│   │       #                          (only active for the retired alpha_pairs_final contour)
│   ├── factor_research/              # Stage-2 statistics
│   │   ├── dedup.py                  # AST structural-similarity dedup
│   │   ├── leakcheck.py              # static look-ahead scan + prefix-replay causal check
│   │   ├── ic_metrics.py             # IC/RankIC/ICIR primitives
│   │   └── pool.py                   # correlation-gated admission, Deflated Sharpe, PBO
│   └── factor_portfolio/             # Stage-3 execution + portfolio
│       ├── tz_sim.py                 # ТЗ.txt portfolio simulator (long / long_short)
│       ├── combiner.py               # ic_blend / ridge / enet / lgbm / lambdarank models
│       ├── ls_frictions.py           # short-carry cost
│       ├── backtest.py, report.py    # champion backtest + report generation
├── configs/
│   └── experiment_factor.yaml        # DEPRECATED root-level config (dead; see file header)
├── scripts/                          # CLI glue — everything outside the live evolution loop
│   ├── build_panel.py                # raw data -> data/panel/{train,val,test}.parquet
│   ├── fetch_ohlcv.py, fetch_market_indices.py   # MOEX ISS fetchers
│   ├── build_experiment.py           # Redis archive -> experiments/exp_N/all_elites/
│   ├── run_stage2.py                 # statistical gates (dedup, leakcheck, DSR, PBO)
│   ├── run_stage3.py                 # library + combiner race + champion backtest
│   ├── run_baselines.py, smoke_eval.py, diagnose_experiment.py, export_library.py,
│   │   dump_factor_series.py, calibrate_fitness_exp9.py, preflight_*.py   # diagnostics/one-offs
│   └── launch_exp*.sh, watch_exp*.sh, postrun_exp*.sh, resume_exp*.sh,
│       watchdog_exp*.sh              # per-experiment operational shell scripts
├── tests/                            # pytest suite (141 tests per README)
│   └── test_*.py                     # one file per topic (see Naming Conventions)
├── docs/
│   ├── ARCHITECTURE.md               # Russian-language conceptual architecture note (ground truth)
│   ├── factor_evolution_fitness_benchmarks.md
│   ├── alpha_factors_report.pdf, alpha_factors_report_src.zip   # methodology report + LaTeX source
│   ├── report_src/, report_src2/     # LaTeX report sources + generated figures
│   ├── papers/                       # reference papers (EvoAlpha, QuantaAlpha, ALPHABENCH, ...)
│   └── superpowers/specs/            # unrelated design-note spec (not a Claude skills directory)
├── data/                             # SKIPPED (artifact dir) — data/panel/*.parquet, data/raw/,
│   │                                 #  data/1_day_ticker_data.zip (external, not in git), README.md
├── experiments/                      # SKIPPED (artifact dir) — experiments/exp_<N>/, baselines*, logs/
├── outputs/                          # SKIPPED (artifact dir) — Hydra per-run outputs (gitignored)
├── backups/                          # SKIPPED (artifact dir) — ad hoc backups (gitignored)
├── .redis_runtime/, .redis_runtime2/ # local Redis instance runtime dirs / rdb dumps (gitignored)
├── README.md                         # protocol summary, repo map, run recipe (Russian)
├── RESULTS.md                        # results/audit log
├── RUNBOOK.md                        # pre-registration of runs that touch the TEST holdout
├── pyproject.toml                    # project deps; `gigaevo` sourced as editable path dependency
├── requirements.txt, requirements.lock.txt
├── .python-version                   # 3.12
└── .env                              # OPENAI_API_KEY (OpenRouter) — not committed
```

## Directory Purposes

**`src/gigaevo_core/`:**
- Purpose: the vendored, problem-agnostic evolution engine (package name `gigaevo`), installed editable.
- Contains: `run.py` entry point, its own `pyproject.toml`, the full Hydra `config/` tree, and the `gigaevo/` package source.
- Key files: `run.py`, `config/config.yaml`, `gigaevo/evolution/engine/steady_state.py`, `gigaevo/runner/dag_runner.py`.
- Treated as frozen/"core-v1" — see `docs/ARCHITECTURE.md` and `ARCHITECTURE.md` (this directory) Architectural Constraints.

**`src/gigaevo_core/config/`:**
- Purpose: Hydra configuration groups; every runtime knob (algorithm, LLM backend, engine type, pipeline, scheduling) is a YAML file here, composed via `defaults:` lists.
- Contains: one subdirectory per config group (`algorithm/`, `experiment/`, `llm/`, `evolution/`, `pipeline/`, `redis/`, `runner/`, `scheduling/`, `loader/`, `logging/`, `metrics/`, `prompts/`, `prompt_fetcher/`, `memory/`, `ideas_tracker/`, `migration_bus/`, `constants/`).
- Key files: `config.yaml` (root), `experiment/alpha_factors.yaml` (the active experiment config — pins `algorithm=factor_3d`, `evolution=steady_state`, `pipeline=auto`, `llm=openrouter_gemini_flash`, `redis.db=12`), `algorithm/factor_3d.yaml` (MAP-Elites axes: `ic_decay_horizon`, `factor_autocorr`, `style_max_corr`).

**`src/alpha_factors/`:**
- Purpose: the domain problem — the only thing the engine treats as non-generic.
- Contains: `task_description.txt`, `metrics.yaml`, `validate.py`, `context.py`, `helper.py`, `SEEDS.md`, `initial_programs/`.
- Key files: `validate.py` (fitness), `context.py` (panel loading), `initial_programs/seed_1_mom_12_1.py` (canonical example of the `entrypoint(panel) -> factor` contract).

**`src/alpha_factors_exp13/`, `src/alpha_factors_exp14/`:**
- Purpose: point-in-time snapshots of the `alpha_factors` problem contract, frozen for a specific experiment's fitness/context variant (each has its own `context.py`, `validate.py`, `metrics.yaml`, `helper.py`, `SEEDS.md`).
- Contains: same file set as `src/alpha_factors/`, no `initial_programs/` of their own (share seeds via the frozen `validate.py`/`context.py` contour, or were launched pointing at `alpha_factors/initial_programs` directly — check the corresponding `scripts/launch_exp13.sh`/`launch_exp14.sh` for the exact `problem.dir`).

**`src/foundation/`:**
- Purpose: shared quant-research harness — data access, partitioning, walk-forward mechanics. Never imported by candidate code (enforced by `factor_research/leakcheck.py`'s static scan).
- Contains: `panel_loader.py`, `splits.py`, `eval_protocol.py`, `tz_walkforward.py`, `market_series.py`, `scoring.py`, `signal_from_factor.py`, `pop_stats.py`, plus dormant legacy modules (`ast_guard.py`, `causality_preflight.py`, `data_loader.py`, `walkforward.py`) from the retired pairs-trading contour.
- Key files: `splits.py` (fixed TRAIN/VAL/TEST + V1/V2/GATE boundaries), `panel_loader.py` (partition-gated parquet access), `tz_walkforward.py` (70/30/30 driver).

**`src/factor_research/`:**
- Purpose: Stage-2 statistical selection logic (dedup, leak detection, admission gates).
- Contains: `dedup.py`, `leakcheck.py`, `pool.py`, `ic_metrics.py`.
- Key files: `pool.py` (`admit()` correlation-gated admission, Deflated Sharpe, PBO), `leakcheck.py` (`scan_source()` regex patterns — extend this list when adding a new look-ahead risk).

**`src/factor_portfolio/`:**
- Purpose: Stage-1 (live fitness) and Stage-3 (champion) execution/portfolio layer.
- Contains: `tz_sim.py`, `combiner.py`, `ls_frictions.py`, `backtest.py`, `report.py`.
- Key files: `tz_sim.py` (`TZParams`, `TZData`, `TZPortfolioSim`, `build_tz_data`), `combiner.py` (`Combiner` class + `_xs_zscore`).

**`configs/`:**
- Purpose: legacy top-level Hydra config location.
- Contains: `experiment_factor.yaml` only — explicitly marked DEPRECATED in its own header (see `src/gigaevo_core/config/experiment/alpha_factors.yaml` for the live equivalent). Do not add new configs here.

**`scripts/`:**
- Purpose: everything that runs outside the live evolution loop — data prep, archive extraction, the two offline pipeline stages, diagnostics, and per-experiment operational scripts.
- Contains: pipeline scripts (`build_panel.py`, `build_experiment.py`, `run_stage2.py`, `run_stage3.py`), fetchers (`fetch_ohlcv.py`, `fetch_market_indices.py`), diagnostics/one-offs (`diagnose_experiment.py`, `smoke_eval.py`, `export_library.py`, `dump_factor_series.py`, `calibrate_fitness_exp9.py`, `preflight_martin_fitness.py`, `preflight_recency_span.py`, `run_baselines.py`), and shell-script families per running experiment.
- Key files: `run_stage2.py`, `run_stage3.py` (both carry a full docstring describing the exact gate/combiner logic — read these first when touching Stage 2/3).

**`tests/`:**
- Purpose: pytest suite validating simulator invariants, walk-forward mechanics, gates, dedup, leak checks, and protocol changes.
- Contains: 17 `test_*.py` files, `__init__.py`.
- Key files: `test_tz_sim.py`, `test_pool.py`, `test_leakcheck.py`, `test_partition_escape.py` (partition-lock regression coverage).

**`docs/`:**
- Purpose: architecture note, methodology report (source + PDF), and reference literature.
- Contains: `ARCHITECTURE.md` (Russian, conceptual — cross-check against this document), `factor_evolution_fitness_benchmarks.md`, `alpha_factors_report.pdf` + `report_src/`/`report_src2/` (LaTeX source and figures), `papers/` (external reference PDFs), `superpowers/specs/` (an unrelated design-note spec file — not a Claude skills directory, despite the name).

## Key File Locations

**Entry Points:**
- `src/gigaevo_core/run.py`: launches the live LLM+MAP-Elites evolution loop.
- `scripts/build_panel.py`: builds the partitioned data panel from raw sources.
- `scripts/build_experiment.py`: extracts a Redis archive into `experiments/exp_N/`.
- `scripts/run_stage2.py`: statistical admission gates.
- `scripts/run_stage3.py`: library + combiner + champion backtest.

**Configuration:**
- `src/gigaevo_core/config/config.yaml`: Hydra composition root.
- `src/gigaevo_core/config/experiment/alpha_factors.yaml`: the active experiment config.
- `src/gigaevo_core/config/algorithm/factor_3d.yaml`: MAP-Elites behavior axes for this problem.
- `.env`: `OPENAI_API_KEY` (OpenRouter) — required, not committed.
- `pyproject.toml`: dependency list; `gigaevo` is sourced from `src/gigaevo_core` as an editable path dependency.

**Core Logic:**
- `src/alpha_factors/validate.py`: the fitness function.
- `src/foundation/tz_walkforward.py` + `src/factor_portfolio/tz_sim.py`: the walk-forward/portfolio engine every score is computed through.
- `src/gigaevo_core/gigaevo/evolution/engine/steady_state.py`: the live evolution loop.
- `src/gigaevo_core/gigaevo/entrypoint/default_pipelines.py`: the per-candidate DAG stage graph.

**Testing:**
- `tests/`: `PYTHONPATH=src .venv/bin/python -m pytest tests/`.

## Naming Conventions

**Files:**
- Seed factors: `seed_<N>_<short_name>.py` inside `initial_programs/` (e.g. `seed_1_mom_12_1.py`, `seed_23_alpha101.py`). Each defines `entrypoint(panel: pd.DataFrame) -> pd.DataFrame`.
- Pipeline scripts: `<verb>_<noun>.py` (`build_panel.py`, `build_experiment.py`, `run_stage2.py`, `fetch_ohlcv.py`).
- Per-experiment operational scripts: `<verb>_exp<N>[_<N2>].sh` (`launch_exp11.sh`, `watch_exp9.sh`, `postrun_exp10.sh`, `resume_exp9_10.sh`, `watchdog_exp78.sh`) — one family of shell scripts per live/resumed experiment.
- Tests: `test_<topic>.py`; a few are dated to a registered-deviation batch (`test_protocol_2026_07.py`, `test_selection_2026_07b.py`) rather than a component name.
- Hydra config files: one YAML per selectable option inside its group directory, named after the option value used on the CLI (e.g. `llm/openrouter_gemini_flash.yaml` selected via `llm=openrouter_gemini_flash`).

**Directories:**
- Problem-dir snapshots: `alpha_factors[_exp<N>]` — a frozen fork of the `alpha_factors/` problem contract when a specific experiment needs a different `validate.py`/`context.py` behavior that must not drift once the run is registered.
- Engine internals mirror their abstraction: `evolution/{engine,strategies,mutation,scheduling,storage,bus}/`, `programs/{dag,stages,metrics}/`.

**Environment variables:**
- All domain-specific runtime switches use the `ALPHA_` prefix (`ALPHA_FITNESS_METRIC`, `ALPHA_BOOK`, `ALPHA_PARTITION`, `ALPHA_GATE_START`/`ALPHA_GATE_END`, `ALPHA_WEIGHTS`, `ALPHA_OVERLAY_SIDE`, `ALPHA_BORROW_SPREAD`, `ALPHA_SIGNAL_TAIL`, `ALPHA_COVERAGE_MIN`, `ALPHA_CLONE_CACHE`, ...), each documented with its default value right next to the `os.environ.get(...)` call that reads it (see `src/alpha_factors/validate.py`, `src/alpha_factors/context.py`, `src/foundation/splits.py`, `src/factor_portfolio/tz_sim.py`).
- Engine-level (non-domain) env vars keep the `GIGAEVO_` / plain-tool prefix (e.g. `GIGAEVO_PROMPT_LOG_DIR`).

## Where to Add New Code

**New seed factor:**
- Add `src/alpha_factors/initial_programs/seed_<next_N>_<name>.py` defining `entrypoint(panel: pd.DataFrame) -> pd.DataFrame` (or a `(begin, secid)`-indexed `Series`); import shared helpers from `helper` (e.g. `from helper import RANK`). Add a taxonomy/provenance entry to `src/alpha_factors/SEEDS.md`.
- Run `src/factor_research/leakcheck.py: scan_source()` against the new file before committing (the live engine only applies the coarser `DANGEROUS_PATTERNS` regex gate — see ARCHITECTURE.md Anti-Patterns).

**New fitness metric variant:**
- Extend `FITNESS_METRIC`/`_FITNESS_ALIASES` branching in `src/alpha_factors/validate.py` and, if it needs a dedicated partition cut, `FITNESS_END`/`FITNESS_PARTITION` handling in `src/alpha_factors/context.py`.
- Register the new output key (and update `is_primary`/bounds if it becomes the primary fitness) in `src/alpha_factors/metrics.yaml`.

**New engine-level DAG stage:**
- Implement it in `src/gigaevo_core/gigaevo/programs/stages/` (subclass `Stage`, define `InputsModel`/`OutputModel`).
- Wire it into the stage graph via `DefaultPipelineBuilder`/`ContextPipelineBuilder` in `src/gigaevo_core/gigaevo/entrypoint/default_pipelines.py` (add_stage + add_data_flow_edge + add_exec_dep).

**New MAP-Elites selection/removal policy:**
- Add a class to `src/gigaevo_core/gigaevo/evolution/strategies/{elite_selectors,removers,migrant_selectors}.py` implementing the relevant ABC.
- Reference it by `_target_` from a Hydra `algorithm/*.yaml` (copy `factor_3d.yaml` as a starting point).

**New Stage-2 statistical gate:**
- Add the check to `src/factor_research/pool.py`, and thread it into the admission logic invoked from `scripts/run_stage2.py`. Update the gate-mode docstrings (`research_relaxed` vs `paper_strict`) if the new gate has different thresholds per mode.

**New Stage-3 combiner:**
- Add a mode to the `Combiner` class in `src/factor_portfolio/combiner.py`; wire it into the `--combiner` CLI option and the challenger race in `scripts/run_stage3.py`.

**New data column / source:**
- Extend `scripts/build_panel.py` to compute/merge the column into `data/panel/*.parquet`.
- Add it to `_EXPOSED_COLUMNS` (candidate-visible) or leave it internal in `src/foundation/panel_loader.py`, depending on whether candidate code should see it.

**New experiment run:**
- Add a Hydra experiment config `src/gigaevo_core/config/experiment/<name>.yaml` (copy `alpha_factors.yaml`), and a matching `scripts/launch_exp<N>.sh` / `watch_exp<N>.sh` / `postrun_exp<N>.sh`.
- **Pre-register the protocol in `RUNBOOK.md` before the run starts** if it will ever touch the TEST partition — this is a hard project convention (see README.md "Дисциплина отложенной выборки").

**New test:**
- Add `tests/test_<topic>.py`; run via `PYTHONPATH=src .venv/bin/python -m pytest tests/`.

## Special Directories

**`experiments/`:**
- Purpose: per-run artifacts (`exp_<N>/all_elites/`, `stage2_report.*`, `champion/`, `REPORT.md`).
- Generated: Yes (by `scripts/build_experiment.py`, `run_stage2.py`, `run_stage3.py`).
- Committed: Partial — `REPORT.md` per experiment is committed per project convention (README.md repo map); heavy artifacts (full `all_elites/` trees, raw series dumps) are not.

**`outputs/`:**
- Purpose: Hydra's automatic per-run output directory (config snapshot, logs) written whenever `run.py` is launched directly.
- Generated: Yes.
- Committed: No (`.gitignore: outputs/`, `multirun/`).

**`data/`:**
- Purpose: raw source zip (`1_day_ticker_data.zip`, external, documented via sha256 in `data/README.md`) and the built panel (`data/panel/{train,val,test}.parquet`) that every stage reads through `foundation/panel_loader.py`.
- Generated: Panel is generated (`scripts/build_panel.py`); raw zip is supplied externally.
- Committed: No.

**`backups/`, `.redis_runtime/`, `.redis_runtime2/`:**
- Purpose: ad hoc backups and local Redis instance runtime/rdb persistence directories used to survive pod restarts during long evolution runs.
- Generated: Yes.
- Committed: No.

**`src/gigaevo_core/gigaevo.egg-info/`:**
- Purpose: editable-install metadata created by `uv`/`pip` when installing the vendored `gigaevo` package.
- Generated: Yes.
- Committed: No.

**Root-level stray files (`db.sqlite3`, `dummy.db`):**
- Purpose: not part of the documented architecture (no Django/ORM component exists in this repo); appear to be incidental artifacts of a tool run at the repo root.
- Generated: Likely yes (unclear origin).
- Committed: Not verified — treat as noise, not a structural convention to follow.

---

*Structure analysis: 2026-07-17*
