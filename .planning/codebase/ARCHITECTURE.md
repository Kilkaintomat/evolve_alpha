<!-- refreshed: 2026-07-17 -->
# Architecture

**Analysis Date:** 2026-07-17

## System Overview

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│  ENTRY POINT — Hydra CLI                                                      │
│  `src/gigaevo_core/run.py` (@hydra.main, config_path=src/gigaevo_core/config) │
│  instantiate(cfg, recursive=True) builds the whole object graph from one      │
│  Hydra config tree (`experiment=alpha_factors` selects the domain problem)    │
└───────────────────────────────────┬───────────────────────────────────────────┘
                                     ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ STAGE 1 — EVOLUTION LOOP  (vendored engine package `gigaevo`,                 │
│                             `src/gigaevo_core/gigaevo/`)                      │
│                                                                                │
│  ┌────────────────────────┐  select_elites()   ┌───────────────────────────┐ │
│  │ MapElitesMultiIsland     │◄────────────────────┤ SteadyStateEvolutionEngine│ │
│  │ `evolution/strategies/   │   generate_mutants   │ `evolution/engine/        │ │
│  │  multi_island.py`        │─────────────────────►│  steady_state.py`         │ │
│  │  (per-island MAP-Elites  │                      │  (2 asyncio loops:        │ │
│  │  grid: behavior_space +  │                      │  mutation-producer /      │ │
│  │  elite/archive/migrant   │                      │  ingestion-consumer,      │ │
│  │  selectors)               │                      │  semaphore backpressure) │ │
│  └───────────▲───────────────┘                      └─────────────┬─────────────┘ │
│              │ strategy.add(Program)                               │ mutate_single()│
│              │                                        ┌────────────▼─────────────┐ │
│              │                                        │ LLMMutationOperator       │ │
│              │                                        │ `evolution/mutation/      │ │
│              │                                        │  mutation_operator.py`    │ │
│              │                                        │ (LangGraph agent over     │ │
│              │                                        │ MultiModelRouter /        │ │
│              │                                        │ BanditModelRouter,        │ │
│              │                                        │ `llm/models.py`,          │ │
│              │                                        │ `llm/bandit.py`)          │ │
│              │                                        └────────────┬─────────────┘ │
│  ┌───────────┴────────────────────────────────────────────────────▼─────────────┐ │
│  │ RedisProgramStorage — single source of truth (Redis, one db per experiment)   │ │
│  │ `database/redis_program_storage.py`: QUEUED/RUNNING/DONE/DISCARDED sets,      │ │
│  │ per-island archive hashes (`evolution/storage/archive_storage.py`), all       │ │
│  │ state writes funneled through `database/state_manager.py: ProgramStateManager`│ │
│  └───────────▲────────────────────────────────────────────────────┬─────────────┘ │
│              │ DONE (ingest)                                      │ QUEUED (poll)  │
│              │                                        ┌────────────▼─────────────┐ │
│              │                                        │ DagRunner                 │ │
│              │                                        │ `runner/dag_runner.py`    │ │
│              │                                        │ (polls QUEUED, launches   │ │
│              │                                        │ up to max_concurrent_dags │ │
│              │                                        │ concurrent `DAG.run()`)   │ │
│              └────────────────────────────────────────┴─────────────┬─────────────┘ │
└──────────────────────────────────────────────────────────────────────┼───────────────┘
                                                                        ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│  PER-CANDIDATE DAG  (`programs/dag/dag.py` + `DAGAutomata`, networkx-scheduled)│
│  built by `ContextPipelineBuilder` (`entrypoint/default_pipelines.py`) because │
│  `src/alpha_factors/context.py` exists (`ProblemContext.is_contextual`):      │
│                                                                                │
│  AddContext(build_context) → ValidateCodeStage(DANGEROUS_PATTERNS regex gate) │
│   ─(on success)→ CallProgramFunction(entrypoint(panel), isolated subprocess)  │
│   → CallValidatorFunction(validate(panel, F)) → FetchMetrics/FetchArtifact    │
│   → MergeMetricsStage(+ComputeComplexityStage) → EnsureMetricsStage           │
│   → EvolutionaryStatisticsCollector / InsightsStage / LineageStage /          │
│     MutationContextStage  (assemble the prompt context used the NEXT time     │
│     this program is picked as a parent)                                       │
│  Candidate code: `src/alpha_factors/{validate,context,helper}.py` +           │
│  `initial_programs/seed_*.py`                                                 │
└────────────────────────────────────┬───────────────────────────────────────────┘
                                      │ validate() calls into the harness
                                      ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│  HARNESS  (`src/foundation/` — never imported by candidate code)              │
│  panel_loader.load_panel("train") → tz_walkforward.run_walkforward()          │
│  (70 mini-train / 30 val / 30 minitest sliding windows, per-window TZParams   │
│  re-tuning) → factor_portfolio.tz_sim.TZPortfolioSim (stateful book: long or  │
│  long_short, RUONIA cash, dividends x0.87, splits, T+1 fills, 0.03% fee)      │
│  → Calmar / Sharpe / PnL / MDD / Sortino metrics card + IC-family diagnostics │
└────────────────────────────────────┬───────────────────────────────────────────┘
                                      │ archive fills over `max_generations` epochs
                                      ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│  OFFLINE POST-PROCESSING  (`scripts/`, runs AFTER the engine stops)           │
│                                                                                │
│  build_experiment.py --exp N   → experiments/exp_N/all_elites/<id>/strategy.py│
│         │                                                                     │
│         ▼                                                                     │
│  run_stage2.py --exp N --gates research_relaxed|paper_strict                  │
│    leakcheck (static scan + prefix-replay) → AST dedup (0.95) + signal dedup  │
│    (|corr|>=0.995) → Newey-West t + FDR / IC-stability / Deflated Sharpe /    │
│    autocorrelation / ICIR-tripwire / style-overlap / pool PBO, on VAL-**V1**  │
│    (2020-2022) → stage2_report.{json,md} + admitted id list                   │
│         │                                                                     │
│         ▼                                                                     │
│  run_stage3.py --exp N --combiner auto                                        │
│    corr-cluster library (0.70, avg linkage) → combiner race (ic_blend default │
│    vs ridge/enet/lgbm/lambdarank) on VAL-**V2** (2023) → champion backtest    │
│    2014-2023 + ONE locked pass on TEST 2024+ (`ALPHA_PARTITION=test`)         │
│    → experiments/exp_N/champion/                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

## Component Responsibilities

| Component | Responsibility | File |
|-----------|----------------|------|
| Hydra entry point | Compose config, instantiate object graph, run/stop the two background loops | `src/gigaevo_core/run.py` |
| `SteadyStateEvolutionEngine` | Continuous mutation-producer / ingestion-consumer loop with semaphore backpressure and periodic epoch refresh | `src/gigaevo_core/gigaevo/evolution/engine/steady_state.py` |
| `EvolutionEngine` (base, generational) | Idle→select→mutate→idle→ingest→refresh generation loop (used when `evolution=default`, not the alpha_factors default) | `src/gigaevo_core/gigaevo/evolution/engine/core.py` |
| `MapElitesMultiIsland` | Owns N MAP-Elites islands, migration between them, quota-based elite selection | `src/gigaevo_core/gigaevo/evolution/strategies/multi_island.py` |
| `MapElitesIsland` | Single behavior-space grid: places a program in a cell, replaces incumbents, enforces size limits, re-indexes on space changes | `src/gigaevo_core/gigaevo/evolution/strategies/island.py` |
| `LLMMutationOperator` | Wraps a LangGraph mutation agent; turns selected parent(s) into a `MutationSpec` (new candidate code) | `src/gigaevo_core/gigaevo/evolution/mutation/mutation_operator.py` |
| `ParentSelector` | Chooses which elite(s) feed one mutation call (random / all-combinations, N parents) | `src/gigaevo_core/gigaevo/evolution/mutation/parent_selector.py` |
| `MultiModelRouter` / `BanditModelRouter` | Selects which LLM backend answers a mutation call; bandit variant adapts via fitness-improvement reward (UCB1) | `src/gigaevo_core/gigaevo/llm/models.py`, `src/gigaevo_core/gigaevo/llm/bandit.py` |
| `DagRunner` | Polls `QUEUED` programs, launches concurrent per-candidate DAG evaluations, batches state transitions | `src/gigaevo_core/gigaevo/runner/dag_runner.py` |
| `DAG` / `DAGAutomata` | Executes a program's stage graph respecting data-flow edges, execution-order deps, and per-stage caching | `src/gigaevo_core/gigaevo/programs/dag/dag.py`, `.../programs/dag/automata.py` |
| `ContextPipelineBuilder` / `DefaultPipelineBuilder` | Declares which Stages exist and how they wire together for a problem | `src/gigaevo_core/gigaevo/entrypoint/default_pipelines.py` |
| `PythonCodeExecutor` (`CallProgramFunction`/`CallValidatorFunction`) | Runs untrusted candidate `entrypoint`/`validate` in an isolated subprocess with memory/timeout/output limits | `src/gigaevo_core/gigaevo/programs/stages/python_executors/execution.py` |
| `RedisProgramStorage` / `ProgramStateManager` | Sole persistence + state-transition authority for `Program` objects; source of truth shared by engine and DAG runner | `src/gigaevo_core/gigaevo/database/redis_program_storage.py`, `.../database/state_manager.py` |
| `validate()` (fitness) | Runs the ТЗ walk-forward, returns the metrics dict incl. `fitness`, MAP-axis diagnostics, sentinels on failure | `src/alpha_factors/validate.py` |
| `build_context()` | Loads the fitness-partition panel once per candidate, shared by `entrypoint` and `validate` | `src/alpha_factors/context.py` |
| `initial_programs/` | 60 hand-written seed factors (`entrypoint(panel) -> factor`) that bootstrap the archive | `src/alpha_factors/initial_programs/*.py` |
| `run_walkforward()` | ТЗ 70/30/30 walk-forward driver, per-window strategy-layer re-tuning | `src/foundation/tz_walkforward.py` |
| `TZPortfolioSim` | Stateful bar-by-bar portfolio simulator (long or long_short book) implementing the ТЗ execution rules | `src/factor_portfolio/tz_sim.py` |
| `EVAL_PROTOCOL` | Single evaluation-method contract (lag, horizon, beta window) shared by fitness, gates, and backtest | `src/foundation/eval_protocol.py` |
| Partition boundaries | Fixed TRAIN/VAL(V1/V2)/TEST date constants + the `ALPHA_PARTITION` physical lock on TEST | `src/foundation/splits.py`, `src/foundation/panel_loader.py` |
| `factor_research.pool` | Stage-2 correlation-gated admission, Deflated Sharpe, PBO (CSCV) | `src/factor_research/pool.py` |
| `factor_research.leakcheck` | Static regex look-ahead/partition-escape scan + prefix-replay causal consistency check | `src/factor_research/leakcheck.py` |
| `factor_research.dedup` | AST structural-similarity dedup (threshold 0.95) | `src/factor_research/dedup.py` |
| `Combiner` | Stage-3 factor-blend models: ic_blend (default) / rolling / ridge / elasticnet / lightgbm / lambdarank | `src/factor_portfolio/combiner.py` |
| `scripts/build_experiment.py` | Materializes the terminal Redis archive into `experiments/exp_N/all_elites/` | `scripts/build_experiment.py` |
| `scripts/run_stage2.py` | Statistical admission gates on VAL-V1 | `scripts/run_stage2.py` |
| `scripts/run_stage3.py` | Library formation, combiner race on VAL-V2, champion backtest incl. the one-time TEST pass | `scripts/run_stage3.py` |

## Pattern Overview

**Overall:** LLM-driven evolutionary program search (MAP-Elites + LLM mutation) plugged into a domain-specific quantitative-research pipeline. The repository is a **three-tier composition**: a generic, frozen evolution *engine* (vendored package `gigaevo`), a thin *problem plugin* that the engine treats as a black box (`src/alpha_factors/`), and a *harness + offline pipeline* (`src/foundation/`, `src/factor_research/`, `src/factor_portfolio/`, `scripts/`) that the engine never imports and the LLM candidate code is explicitly forbidden from importing.

**Key Characteristics:**
- **Two decoupled processes at runtime, one Python process at a time.** The live evolution loop (`run.py`) and the offline stage2/stage3 scripts never run concurrently against the same archive; they hand off through Redis (live) and `experiments/exp_N/` (offline), never through in-memory state.
- **Redis is the only inter-task shared state.** `DagRunner` and `SteadyStateEvolutionEngine` are two independent `asyncio.Task`s in the same event loop; they coordinate exclusively by reading/writing `Program` state in Redis (QUEUED/RUNNING/DONE/DISCARDED sets + archive hashes), never via direct object references.
- **Config-driven object graph.** Almost nothing is hard-wired in Python; Hydra `defaults:` lists in `src/gigaevo_core/config/experiment/alpha_factors.yaml` select the strategy, LLM backend, pipeline builder, scheduler, and loader, then `instantiate(cfg, recursive=True)` in `run.py` builds the entire graph in one call.
- **Fitness is a black-box seam, not a library call the engine understands.** The engine only knows "run `entrypoint`, then `validate`, then read a metrics dict"; all quant-finance domain logic (walk-forward, portfolio simulation, IC diagnostics) lives below that seam in `src/foundation/` + `src/factor_portfolio/`, invisible to `gigaevo`.
- **Anti-reuse partitioning.** The TRAIN/VAL/TEST split is enforced at three independent layers — a physical env-var lock (`ALPHA_PARTITION`) in the data loader, a documented import ban for candidate code, and a further VAL split (V1 for gates, V2 for the combiner race) so no single argmax touches the same bars twice.

## Layers

**Engine (`src/gigaevo_core/`):**
- Purpose: generic LLM+MAP-Elites program-evolution engine; problem-agnostic.
- Location: `src/gigaevo_core/gigaevo/` (the actual `gigaevo` package; `src/gigaevo_core/` is its vendored project root, installed editable via `pyproject.toml` `[tool.uv.sources] gigaevo = {path = "src/gigaevo_core", editable = true}`).
- Contains: evolution engine/strategies/mutation/scheduling (`evolution/`), the `Program` model and DAG/Stage machinery (`programs/`), Redis storage (`database/`), LLM routing (`llm/`), prompt templates (`prompts/`), the DAG runner (`runner/`), problem-directory contract (`problems/`), optional retrieval memory (`memory/`, unused here — `memory=none`).
- Depends on: nothing project-specific; reads a problem directory purely through the `ProblemLayout`/`ProblemContext` contract.
- Used by: `run.py`, and indirectly by every stage that executes candidate code.
- **Documented as frozen ("core-v1"):** per `docs/ARCHITECTURE.md`, this layer is ported without modification; new behavior belongs in the problem plugin or Hydra config, not here.

**Problem plugin (`src/alpha_factors/`):**
- Purpose: the one contract the engine is blind past — what a "program" is, how it is validated, and what the LLM is told.
- Location: `src/alpha_factors/` (`task_description.txt`, `metrics.yaml`, `validate.py`, `context.py`, `helper.py`, `initial_programs/`).
- Contains: the fitness function, the MAP-Elites behavior-axis computation, the 60 seed factors, and the prompt shown to the mutation LLM.
- Depends on: `src/foundation/`, `src/factor_research/ic_metrics.py` (imported explicitly by `validate.py`/`context.py`, which run in the trusted DAG-stage process, NOT inside the untrusted candidate subprocess).
- Used by: `gigaevo`'s `ContextPipelineBuilder` (calls `context.py:build_context`, `validate.py:validate`) and `initial_loaders.DirectoryProgramLoader` (loads `initial_programs/*.py`).
- Frozen variants `src/alpha_factors_exp13/`, `src/alpha_factors_exp14/` are point-in-time snapshots of this same contract for specific experiment contours.

**Harness (`src/foundation/`):**
- Purpose: the shared, invisible-to-the-LLM quant-research substrate: data access, partitioning, walk-forward mechanics.
- Location: `src/foundation/`.
- Contains: `panel_loader.py` (partition-gated parquet access), `splits.py` (fixed date boundaries), `eval_protocol.py` (single evaluation-method contract), `tz_walkforward.py` (70/30/30 driver), `market_series.py` (IMOEX/RUONIA/IC-target construction), `scoring.py` (Calmar/Sharpe primitives). Also carries dormant modules from a prior "pairs trading" contour (`ast_guard.py`, `causality_preflight.py`, `data_loader.py`, `walkforward.py`, `pop_stats.py`) — see Architectural Constraints.
- Depends on: `data/panel/*.parquet` (built by `scripts/build_panel.py`).
- Used by: `src/alpha_factors/{validate,context}.py`, `scripts/run_stage2.py`, `scripts/run_stage3.py`. **Never** used by candidate code (`entrypoint`/`validate` bodies) — enforced by `factor_research/leakcheck.py`'s static scan, which flags any `foundation`/`panel_loader`/`splits` import as a partition-escape violation.

**Selection (`src/factor_research/`):**
- Purpose: Stage-2 statistics — turn a raw archive into a de-duplicated, gate-admitted pool.
- Location: `src/factor_research/`.
- Contains: `dedup.py` (AST similarity), `leakcheck.py` (look-ahead/partition-escape static scan + prefix-replay), `pool.py` (correlation-gated admission, Deflated Sharpe, PBO/CSCV), `ic_metrics.py` (IC/RankIC/ICIR primitives shared with the fitness diagnostics).
- Depends on: `src/foundation/` (partitions, eval protocol).
- Used by: `scripts/run_stage2.py`.

**Execution / Portfolio (`src/factor_portfolio/`):**
- Purpose: turn a factor (or a library of factors) into a tradable book and a champion report.
- Location: `src/factor_portfolio/`.
- Contains: `tz_sim.py` (the ТЗ simulator), `combiner.py` (factor-blend models), `ls_frictions.py` (short-carry costs), `backtest.py`, `report.py`.
- Depends on: `src/foundation/` (panel, partitions, eval protocol).
- Used by: `src/alpha_factors/validate.py` (imports `tz_sim`/`ls_frictions` for the live fitness), `scripts/run_stage3.py` (combiner race + champion backtest).

**Orchestration (`scripts/`):**
- Purpose: everything that runs *outside* the live evolution loop — data prep, archive extraction, the two offline pipeline stages, and per-experiment operational glue.
- Location: `scripts/`.
- Contains: `build_panel.py`, `fetch_ohlcv.py`/`fetch_market_indices.py`, `build_experiment.py`, `run_stage2.py`, `run_stage3.py`, plus diagnostics (`diagnose_experiment.py`, `smoke_eval.py`, `dump_factor_series.py`, `export_library.py`, `calibrate_fitness_exp9.py`, `preflight_*.py`) and per-experiment shell scripts (`launch_exp*.sh`, `watch_exp*.sh`, `postrun_exp*.sh`, `resume_exp*.sh`, `watchdog_exp*.sh`).
- Depends on: `src/foundation/`, `src/factor_research/`, `src/factor_portfolio/`, `experiments/`, `data/`.
- Used by: humans/CI running the pipeline stage by stage; not imported by the engine.

## Data Flow

### Primary Path — seed → mutation → DAG evaluation → archive

1. **Startup & seeding** — `run_experiment()` instantiates the config graph, then either resumes from an existing Redis archive or loads all 60 seeds via `DirectoryProgramLoader.load()` and adds each one directly to `evolution_engine.strategy` (`src/gigaevo_core/run.py:22-82`, `src/gigaevo_core/gigaevo/problems/initial_loaders.py:24`).
2. **Two background loops start** — `dag_runner.start()` and `evolution_engine.start()` launch independent `asyncio.Task`s sharing one `RedisProgramStorage` (`src/gigaevo_core/run.py:84-85`).
3. **Mutation-producer loop** — `SteadyStateEvolutionEngine._mutation_loop()` acquires a semaphore slot, gets the epoch-cached elite set (`_get_cached_elites`, itself `strategy.select_elites()` → `MapElitesMultiIsland.select_elites` → per-island `WeightedEliteSelector`), and calls `generate_mutations()` (`src/gigaevo_core/gigaevo/evolution/engine/steady_state.py:174-281`, `src/gigaevo_core/gigaevo/evolution/engine/mutation.py:17`).
4. **Parent selection + LLM mutation** — `ParentSelector.create_parent_iterator()` picks the parent set (default: 1 parent, asexual), `LLMMutationOperator.mutate_single()` runs the LangGraph mutation agent against `MultiModelRouter`/`BanditModelRouter`, returning a `MutationSpec(code=...)` (`src/gigaevo_core/gigaevo/evolution/mutation/parent_selector.py`, `.../mutation_operator.py:102`).
5. **Child persisted as QUEUED** — `Program.from_mutation_spec()` builds the child with `Lineage(parents=[...], generation=parent_gen+1)`, `storage.add(program)` writes it to Redis; parent `lineage.children` is updated best-effort (`src/gigaevo_core/gigaevo/programs/program.py:240`, `.../evolution/engine/mutation.py:79-112`).
6. **DAG launch** — `DagRunner._launch()` polls `QUEUED`, builds a fresh `DAG` from the pre-built `DAGBlueprint`, batch-transitions `QUEUED→RUNNING`, and runs `DAG.run(program)` under a `max_concurrent_dags` semaphore (`src/gigaevo_core/gigaevo/runner/dag_runner.py:335-456`).
7. **Stage graph executes** (`ContextPipelineBuilder`, chosen because `src/alpha_factors/context.py` exists): `AddContext` (`build_context()` loads the TRAIN-partition panel once) → `ValidateCodeStage` (regex `DANGEROUS_PATTERNS` static guard; gate) → `CallProgramFunction` (`entrypoint(panel)` in an isolated subprocess) → `CallValidatorFunction` (`validate(panel, F)`) → `FetchMetrics`/`FetchArtifact` → `MergeMetricsStage`+`ComputeComplexityStage` → `EnsureMetricsStage` → bookkeeping stages (`EvolutionaryStatisticsCollector`, `InsightsStage`, `LineageStage`, `MutationContextStage`) that assemble the prompt context used the *next* time this program is selected as a parent (`src/gigaevo_core/gigaevo/entrypoint/default_pipelines.py:171-423`).
8. **Fitness computation** — inside `CallValidatorFunction`, `validate()` calls `foundation.tz_walkforward.run_walkforward(panel, factor, sim_start=SIM_START)`, which re-tunes `TZParams` (`top_k`, `threshold`) on each trailing 100-day (mini-train+val) block and drives `factor_portfolio.tz_sim.TZPortfolioSim` continuously through the minitest months; `ALPHA_FITNESS_METRIC` selects which key becomes `out["fitness"]` (`src/alpha_factors/validate.py:291-436`, `src/foundation/tz_walkforward.py`, `src/factor_portfolio/tz_sim.py`).
9. **Completion & batched persistence** — `DagRunner._execute_dag` marks the program done and queues it for a batched `RUNNING→DONE` Redis transition (`src/gigaevo_core/gigaevo/runner/dag_runner.py:457-524`).
10. **Ingestion-consumer loop** — `_ingestion_loop()` polls in-flight IDs, `_ingest_batch()` applies the `program_acceptor` chain (`StateAcceptor`, `MetricsExistenceAcceptor`, ...), then calls `strategy.add(prog)` (`src/gigaevo_core/gigaevo/evolution/engine/steady_state.py:287-456`, `.../evolution/engine/acceptor.py`).
11. **Archive placement** — `MapElitesMultiIsland.add()` routes the program to an island (`RandomMutantRouter`), `MapElitesIsland.add()` maps `program.metrics` to a behavior cell via `DynamicBehaviorSpace.get_cell()` and replaces the incumbent only if `SumArchiveSelector` judges the newcomer better; the winner is written to `RedisArchiveStorage` (`src/gigaevo_core/gigaevo/evolution/strategies/multi_island.py:69-120`, `.../island.py:80-167`, `.../evolution/storage/archive_storage.py`).
12. **Epoch refresh** — every `epoch_trigger_count` (= `max_mutations_per_generation`) processed programs, `_epoch_refresh()` drains in-flight mutants, flips all archive programs `DONE→QUEUED` so lineage/insight stages re-run against the current population, then `strategy.reindex_archive()` (`src/gigaevo_core/gigaevo/evolution/engine/steady_state.py:495-614`).
13. Steps 3-12 repeat for `max_generations` epochs (per-experiment Hydra override); `serve_until_signal` stops both loops cleanly on SIGINT/SIGTERM (`src/gigaevo_core/run.py:90-107`).

**State Management:** All mutable evolutionary state (program bodies, metrics, lineage, archive cell membership, QUEUED/RUNNING/DONE/DISCARDED sets) lives in one Redis database (`redis.db=<N>` per experiment); no engine object holds authoritative state in Python memory across an `await`. `ProgramStateManager` (`src/gigaevo_core/gigaevo/database/state_manager.py`) is the single choke point for state writes — `EvolutionEngine`'s own docstring states this invariant explicitly.

### Secondary Path — archive → Stage 2 gates → Stage 3 portfolio

1. **Archive extraction** — `scripts/build_experiment.py --exp N --redis-db <N>` reads the terminal Redis archive (all islands) and materializes every elite to `experiments/exp_N/all_elites/<id>/strategy.py` plus metrics, and writes `exp_meta.json` with the honest trial count later consumed for Deflated Sharpe (`scripts/build_experiment.py`).
2. **Statistical admission (Stage 2)** — `scripts/run_stage2.py --exp N --gates research_relaxed|paper_strict [--book long_short]` re-executes each archived `entrypoint(panel)` against the VAL panel, computes the book-aware `selection_series()` on **V1** (2020-2022), and runs: `factor_research.leakcheck.check_factor_code` (static scan + prefix-replay) → `factor_research.dedup.dedup_codes` (AST similarity ≥0.95) + signal dedup (|corr|≥0.995) → the gate battery in `factor_research/pool.py` (Newey-West t-stat + FDR q=0.10, IC-stability, Deflated Sharpe with n = correlation-cluster count, rank autocorrelation, ICIR/mean-IC tripwires, style-overlap flags) → pool-level PBO via CSCV on cluster medoids. Writes `experiments/exp_N/stage2_report.{json,md}` and the admitted-id list (`scripts/run_stage2.py`, `src/factor_research/{leakcheck,dedup,pool}.py`).
3. **Library formation & champion (Stage 3)** — `scripts/run_stage3.py --exp N --combiner auto [--book long_short]` correlation-clusters (0.70, average linkage) the admitted factors' V1 series into a diversified library (one representative per cluster, replacing the old greedy 0.70/0.90 admit walk), combines the library into one composite score via `factor_portfolio.combiner.Combiner` (pre-registered `ic_blend` default vs. ridge/elasticnet/lightgbm/lambdarank challengers, raced on **V2** 2023 with a block-bootstrap significance margin), then runs the full ТЗ champion backtest: a research card over 2014-2023 plus **one** locked pass over 2024+ (`ALPHA_PARTITION=test`, physically gated by `panel_loader._resolve_partition`), at both close and vwap execution bases, with a commission sweep and LS diagnostics. Writes `experiments/exp_N/champion/` (`scripts/run_stage3.py`, `src/factor_portfolio/combiner.py`).

**State Management:** Stage 2/3 are stateless batch scripts over filesystem artifacts (`experiments/exp_N/`); they never write back to Redis and never run while the live evolution loop is running against the same db.

## Key Abstractions

**`Program` (+ `Lineage`, `ProgramState`):**
- Purpose: the one currency the engine evolves — source code plus its evaluation results, lineage, and lifecycle state.
- Examples: `src/gigaevo_core/gigaevo/programs/program.py`, `.../programs/program_state.py`.
- Pattern: Pydantic model with a strict `QUEUED→RUNNING→DONE→DISCARDED` (or `DONE→QUEUED` for refresh) transition table (`VALID_TRANSITIONS`); `stage_results`/`metadata` are deferrable fields so hot paths (ingestion, collectors) can skip expensive deserialization.

**`Stage` / `DAG` / `DAGBlueprint` / `DAGAutomata`:**
- Purpose: a typed, cacheable, data-flow-aware pipeline node system — every unit of work a candidate goes through (compile-check, execute, validate, fetch metrics, write insights) is a `Stage`.
- Examples: `src/gigaevo_core/gigaevo/programs/stages/base.py` (contract: `InputsModel`/`OutputModel` typed IO), `.../programs/dag/dag.py`, `.../programs/dag/automata.py` (networkx-based scheduling + per-stage caching), `.../runner/dag_blueprint.py` (declarative nodes/edges/deps spec built once per problem).
- Pattern: `PipelineBuilder` (`entrypoint/default_pipelines.py`) composes named `Stage` factories + `DataFlowEdge`s (semantic input naming) + `ExecutionOrderDependency` (`on_success`/`on_failure`/`always_after`) into an immutable `DAGBlueprint`; a fresh `DAG` instance is built from it per candidate.

**`EvolutionStrategy` / `BehaviorSpace` / island selectors:**
- Purpose: decides which programs survive and which get selected for mutation — the MAP-Elites archive logic.
- Examples: `src/gigaevo_core/gigaevo/evolution/strategies/{base,multi_island,island,elite_selectors,removers,migrant_selectors,models}.py`.
- Pattern: pluggable comparator objects (`ArchiveSelector`, `ArchiveRemover`, `EliteSelector`, `MigrantSelector`) injected via Hydra `IslandConfig`; for `alpha_factors` these are `SumArchiveSelector` + `WeightedEliteSelector` (sigmoid-scaled fitness × `1/(1+child_count)` novelty penalty, replacing plain fitness-proportional sampling) + `FitnessArchiveRemover` + `TopFitnessMigrantSelector` (`src/gigaevo_core/config/algorithm/factor_3d.yaml`). `DynamicBehaviorSpace` auto-expands its bins 10% on out-of-range values instead of clamping.

**`MutationOperator` / `MutationSpec` / `ParentSelector`:**
- Purpose: turn N parent `Program`s into one child candidate via an LLM call.
- Examples: `src/gigaevo_core/gigaevo/evolution/mutation/{base,mutation_operator,parent_selector}.py`.
- Pattern: `MutationOperator.mutate_single(parents) -> MutationSpec | None` is the only contract the engine depends on; `LLMMutationOperator` is the sole implementation, delegating the actual prompt construction/response parsing to a LangGraph agent (`llm/agents/factories.create_mutation_agent`).

**`ProgramStorage` / `ProgramStateManager` / `ArchiveStorage`:**
- Purpose: the persistence and concurrency-control boundary — every component that needs to read/write a `Program` or an archive cell goes through one of these, never through raw Redis calls.
- Examples: `src/gigaevo_core/gigaevo/database/{program_storage,redis_program_storage,state_manager,merge_strategies}.py`, `.../evolution/storage/archive_storage.py`.
- Pattern: `RedisProgramStorage` uses optimistic locking (`WATCH`/merge strategies) for concurrent writers, per-status Redis sets for O(1) `_await_idle()` polling, and a `PopulationSnapshot` epoch cache (`storage.snapshot.bump()`) so collectors don't re-fetch the whole archive every tick.

**`ProblemContext` / `ProblemLayout`:**
- Purpose: the contract between the generic engine and a domain problem directory — what files must exist, how to load them.
- Examples: `src/gigaevo_core/gigaevo/problems/{context,layout}.py`.
- Pattern: a problem dir must contain `task_description.txt`, `validate.py`, `metrics.yaml`, `initial_programs/*.py`; `context.py` is optional and its mere presence (`ProblemContext.is_contextual`) switches the engine from `DefaultPipelineBuilder` to `ContextPipelineBuilder` (`gigaevo/config/helpers.py:161 select_pipeline_builder`).

**`EvalProtocol` (`EVAL_PROTOCOL`):**
- Purpose: the single source of truth for evaluation *methodology* (lag, forward horizon, beta window) shared across the live fitness, the offline gates, and the champion backtest, so a candidate is always ranked under the same execution-lag assumptions it will trade under.
- Examples: `src/foundation/eval_protocol.py`.
- Pattern: a frozen dataclass singleton (`EVAL_PROTOCOL = EvalProtocol()`) imported by `src/alpha_factors/validate.py`, `scripts/run_stage2.py`, `scripts/run_stage3.py`; carries a `fingerprint()` method logged with the champion to prove the same protocol ran in both stages.

**`TZParams` / `TZData` / `TZPortfolioSim`:**
- Purpose: the literal, stateful implementation of the ТЗ.txt execution/portfolio rules (rebalance-on-composition-change, T+1 fills, 20% cap, RUONIA cash, dividends, splits, commission).
- Examples: `src/factor_portfolio/tz_sim.py`.
- Pattern: `TZData` is a pre-extracted set of aligned wide numpy arrays (`build_tz_data(panel)`); `TZPortfolioSim` steps over it bar-by-bar and can be re-invoked in segments (per walk-forward window) while keeping the book continuous — the walk-forward driver depends on this statefulness to avoid re-simulating history at every window boundary.

## Entry Points

**Evolution loop:**
- Location: `src/gigaevo_core/run.py`
- Triggers: `PYTHONPATH=src .venv/bin/python src/gigaevo_core/run.py problem.name=alpha_factors problem.dir=$PWD/src/alpha_factors experiment=alpha_factors max_generations=<N> redis.db=<N> [...]`
- Responsibilities: compose Hydra config, instantiate the object graph, seed or resume the Redis archive, run `DagRunner` + `SteadyStateEvolutionEngine` until `max_generations` or a stop signal.

**Archive extraction:**
- Location: `scripts/build_experiment.py`
- Triggers: `python scripts/build_experiment.py --exp <N> --redis-db <N>` (run once the evolution loop has stopped/reached its generation cap).
- Responsibilities: snapshot the terminal Redis archive into `experiments/exp_<N>/all_elites/`.

**Stage 2 (statistical gates):**
- Location: `scripts/run_stage2.py`
- Triggers: `python scripts/run_stage2.py --exp <N> [--gates research_relaxed|paper_strict] [--book long_short]`
- Responsibilities: dedup + leak-check + statistical admission on VAL-V1; writes `stage2_report.{json,md}`.

**Stage 3 (portfolio / champion):**
- Location: `scripts/run_stage3.py`
- Triggers: `python scripts/run_stage3.py --exp <N> --combiner auto [--book long_short]`
- Responsibilities: library clustering, combiner race on VAL-V2, champion backtest incl. the one-time TEST pass; writes `experiments/exp_<N>/champion/`.

**Data preparation (upstream of everything):**
- Location: `scripts/build_panel.py` (+ `scripts/fetch_ohlcv.py`, `scripts/fetch_market_indices.py`)
- Triggers: run once (or when source data refreshes) to produce `data/panel/{train,val,test}.parquet`.
- Responsibilities: merge the raw price/dividend zip with MOEX ISS OHLCV/vwap, detect split-rebase days, compute adjusted returns, write the partitioned panel every downstream stage reads.

## Architectural Constraints

- **Concurrency model:** single Python process, single asyncio event loop. `DagRunner` and `SteadyStateEvolutionEngine` are two cooperating `asyncio.Task`s (no threads, no multiprocessing at the orchestration layer); actual parallelism for CPU-bound candidate evaluation comes from spawning one OS subprocess per candidate inside `PythonCodeExecutor` (`programs/stages/python_executors/`), bounded by `max_concurrent_dags` / `max_in_flight`.
- **Redis as the only cross-task shared state:** neither background task holds another's data in Python memory; every handoff (elites, mutants, ingestion, archive membership) is a Redis read/write. A stalled or crashed Redis instance stalls the entire run (`_await_idle()` polls it every `loop_interval`).
- **`gigaevo` is a vendored, "frozen" dependency:** `src/gigaevo_core/` is installed editable (`pyproject.toml: [tool.uv.sources] gigaevo = {path = "src/gigaevo_core", editable = true}`) and documented (`docs/ARCHITECTURE.md`) as ported without modification ("core-v1"). New domain behavior belongs in `src/alpha_factors/` + Hydra config overrides, not in `src/gigaevo_core/gigaevo/`.
- **Partition lock is a process-wide environment variable, not a parameter:** `ALPHA_PARTITION` (checked in `src/foundation/panel_loader.py:_resolve_partition`) gates all access to the TEST (2024+) parquet. It must be set before the interpreter starts the relevant script — it is read at call time inside `load_panel`, but several *other* domain constants derived from `os.environ` are read at **module import time** (e.g. `src/foundation/splits.py: GATE_START/GATE_END`, `src/factor_portfolio/tz_sim.py: BORROW_SPREAD/SIGNAL_TAIL`) and will not react to an env var changed after the process starts.
- **Two problem contours share one `foundation` package:** `src/foundation/ast_guard.py` and `src/foundation/causality_preflight.py` implement a strategy-code contract (`tune`/`apply` functions, `wf.run_walkforward` calls) for a different, legacy problem type (`alpha_pairs_final`, a pairs-trading contour — no longer present under `src/`). They are invoked only when `PythonCodeExecutor.python_path` contains a directory literally named `alpha_pairs_final` (`programs/constants.py` / `programs/stages/python_executors/execution.py: _alpha_pairs_preexec_error`), so they are dormant, dead code paths for the current `alpha_factors` contour — but they still live in, and are imported from, the same `foundation` namespace that `alpha_factors` relies on.
- **No in-process authoritative caches across restarts:** on resume (`redis.resume=true`), `EvolutionEngine.restore_state()` / `MapElitesMultiIsland.restore_state()` re-read counters from Redis (`engine:total_generations`, `strategy:generation`, `strategy:last_migration`) — any purely in-memory counter not persisted this way resets to zero on process restart.

## Anti-Patterns

### Env-var configuration read at import time vs. call time

**What happens:** Domain behavior switches (`ALPHA_FITNESS_METRIC`, `ALPHA_BOOK`, `ALPHA_GATE_START/END`, `ALPHA_BORROW_SPREAD`, `ALPHA_SIGNAL_TAIL`, ...) are read via `os.environ.get(...)` scattered across `src/alpha_factors/{validate,context}.py`, `src/foundation/splits.py`, `src/factor_portfolio/tz_sim.py`, `src/foundation/tz_walkforward.py`. Some are read once at **module import time** (module-level constants like `src/foundation/splits.py: GATE_START = pd.Timestamp(os.environ.get("ALPHA_GATE_START", ...))`); others are read fresh on every **function call** (`src/foundation/tz_walkforward.py: book_side()`).
**Why it's wrong:** The two categories look identical at the call site but behave differently once a module has already been imported in a long-lived process — changing the env var after that point silently has no effect for the import-time constants, which is easy to miss when tuning a resumed run.
**Do this instead:** Set all `ALPHA_*` env vars before invoking `run.py` / `run_stage2.py` / `run_stage3.py`; never attempt to change them for an already-running process. When adding a new domain switch, prefer a function that reads `os.environ` at call time (like `book_side()`) over a module-level constant, unless the constant must be provably fixed for the whole process (like partition boundaries).

### Two-speed leak defense for the active contour

**What happens:** For the current `alpha_factors` problem, the only LIVE (in-loop) guard against a candidate reading forbidden data is the generic regex blacklist `DANGEROUS_PATTERNS` in `src/gigaevo_core/gigaevo/programs/constants.py`, applied by `ValidateCodeStage` before `CallProgramFunction` runs. The more thorough look-ahead/partition-escape scanner (`src/factor_research/leakcheck.py: scan_source` + prefix-replay) only runs **offline**, inside `scripts/run_stage2.py`, after the evolution loop has already finished and archived the candidate.
**Why it's wrong:** A candidate that smuggles a partition-escaping import (e.g. `from foundation import panel_loader`) can be evaluated, scored, and placed in the archive by the live engine — and even selected as a parent for further mutations — before anyone notices, because the stricter scan only fires when a human runs Stage 2.
**Do this instead:** Treat Stage 2's `leakcheck.scan_source()` as a mandatory pre-commit check on any new seed added to `initial_programs/`, and re-run it immediately after editing `src/alpha_factors/helper.py` or seeds — do not rely on it catching problems automatically during a live run.

### Dormant, same-namespace legacy code path

**What happens:** `src/foundation/ast_guard.py` (1707 lines) and `src/foundation/causality_preflight.py` implement a full static-analysis contract for a `tune`/`apply`-style pairs-trading strategy format that predates the single-stock factor pivot; they are gated behind a directory-name sniff (`path.name == "alpha_pairs_final"`) that is always false for `alpha_factors`.
**Why it's wrong:** These modules are large, still imported conditionally from the live `execution.py` stage, and their docstrings reference "rule 9" ("strategy code MUST NOT import `foundation.splits`") in a way that reads as an active, enforced invariant for the whole `foundation` package — it is not, for the current contour.
**Do this instead:** When reasoning about what protects `alpha_factors` candidates from leakage, cite `factor_research/leakcheck.py` and `programs/constants.py: DANGEROUS_PATTERNS`, not `ast_guard.py`. Do not extend `ast_guard.py` expecting it to affect `alpha_factors` runs.

## Error Handling

**Strategy:** fail-soft at every layer that touches untrusted or unreliable input (candidate code, LLM output, Redis I/O), fail-loud (raise) only at true configuration/logic errors (bad config, invalid state transition).

**Patterns:**
- `validate()` never raises: any exception inside it is caught and converted to sentinel metrics (`SENTINEL = -10.0`, `is_valid=0.0`) so a broken candidate is recorded as invalid rather than crashing the DAG (`src/alpha_factors/validate.py:291-438`).
- `EvolutionEngine.run()`/`step()` catch generic `Exception` per generation/step and log-and-continue, so one bad candidate or transient Redis error cannot kill the whole run; only `asyncio.CancelledError` propagates (clean shutdown path) (`src/gigaevo_core/gigaevo/evolution/engine/core.py:180-200`, steady_state loops mirror this).
- The `ProgramEvolutionAcceptor` chain (`StateAcceptor`, `MetricsExistenceAcceptor`, `ValidityMetricAcceptor`, `RequiredBehaviorKeysAcceptor`, `MutationContextAcceptor`) filters out invalid/incomplete programs *before* they reach `strategy.add()`, keeping the archive free of sentinel-metric entries (`src/gigaevo_core/gigaevo/evolution/engine/acceptor.py`).
- `DagRunner` isolates per-program failures: a DAG build failure, timeout, or orphaned RUNNING program is discarded individually (`ProgramState.DISCARDED`) without affecting other in-flight candidates (`src/gigaevo_core/gigaevo/runner/dag_runner.py:259-539`).
- `generate_mutations()`'s point-of-no-return discipline: once `storage.add(program)` succeeds, every subsequent failure path (including cancellation) still returns the program ID so the engine can track and eventually discard it, preventing orphan "ghost" archive entries (`src/gigaevo_core/gigaevo/evolution/engine/mutation.py:57-141`).
- Candidate code execution is subprocess-isolated (`PythonCodeExecutor`) with `resource.RLIMIT_AS` memory caps, wall-clock timeouts, and output-size caps — a runaway or malicious candidate cannot take down the orchestrating process (`src/gigaevo_core/gigaevo/programs/stages/python_executors/execution.py`).

## Cross-Cutting Concerns

**Logging:** `loguru` everywhere, bound with component tags (`[EvolutionEngine]`, `[SteadyState]`, `[DagScheduler]`, `[LLMMutationOperator]`, `[Island {id}]`); configured once in `src/gigaevo_core/gigaevo/utils/logger_setup.py` (rotation/retention from `logging` Hydra config group). A `LogWriter` abstraction (`utils/trackers/base.py`, backends in `utils/trackers/backends/`) additionally streams scalar metrics to TensorBoard/Weights & Biases per the `logging=tensorboard|wandb` config group.

**Validation:** Pydantic models for almost every structured object (`Program`, `IslandConfig`, `EngineConfig`, `MutationSpec`, `DAGBlueprint`, `MetricSpec`); the domain layer instead uses frozen `dataclasses` (`TZParams`, `EvalProtocol`) since those objects are hot-path/perf-sensitive rather than config-boundary objects. `ProblemContext.validate()` and `metrics.yaml` parsing enforce the problem-directory contract at startup, before any candidate runs.

**Authentication:** single external credential — an OpenRouter API key (`OPENAI_API_KEY` in `.env`, loaded via `python-dotenv`'s `load_dotenv()` in `run.py:main`) used by every LLM call (mutation agent, insights, lineage narration). No other auth boundary exists; this is a single-tenant research repository, not a multi-user service.

---

*Architecture analysis: 2026-07-17*
