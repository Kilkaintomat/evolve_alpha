<!-- GSD:project-start source:PROJECT.md -->
## Project

**evolve_alpha: качество и разнообразие мутаций**

Действующий пайплайн эволюционного поиска альфа-факторов на акциях MOEX: LLM переписывает python-код факторов, MAP-Elites хранит лучших по нишам поведения, walk-forward симуляция считает фитнес, статистический отбор (stage 2) и комбайнер (stage 3) собирают библиотеку и портфель. Этот GSD-проект улучшает один контур: как выбираются родители и как устроены мутации, чтобы за тот же бюджет LLM и CPU получать больше независимых работающих механизмов.

**Core Value:** Больше разнообразных и качественных мутаций за тот же бюджет: доля мутаций, крутящихся вокруг одной доминирующей семьи, падает, покрытие ниш архива растёт, и это не ломает сравнимость с действующими экспериментами (exp11/12) и методологию отбора.

### Constraints

- **Совместимость**: новый селектор и промпт-вариант подключаются отдельным конфигом `algorithm=factor_3d_roles`; дефолт `factor_3d` и резюмы exp11/12 не изменяются
- **Tech stack**: Python 3.11+, Hydra-инстанцирование через `_target_`, pydantic-модели, Redis-хранилище, pytest — новые классы следуют существующим ABC (ParentSelector, EliteSelector)
- **Бюджет**: смоук-прогоны короткие (единицы эпох, дешёвая LLM); полный A/B с exp11/12 не является гейтом фаз
- **Верификация разнообразия**: метрики смоука — доля мутаций на доминирующую семью, покрытие клеток архива, доля повторных пар родителей; сравнение с бейзлайн-смоуком на factor_3d
<!-- GSD:project-end -->

## База знаний

Входящие материалы — статьи, чужие репозитории, транскрипты обсуждений, постановки задач —
лежат в `knowledge/`, точка входа `knowledge/INDEX.md`. Каталог `docs/` это НАШИ отчёты, не
путать. Перед работой над новой темой сверяйся с индексом.

У каждой статьи есть конспект `.md`; PDF открывается только за деталями и только по
страницам, указанным в конспекте. Транскрипты чатов целиком не читаются: принятые решения
вынесены в `knowledge/chats/decisions.md`. Клоны чужих репозиториев в git не публикуются и
восстанавливаются по `knowledge/repos/MANIFEST.md`.

<!-- GSD:stack-start source:codebase/STACK.md -->
## Technology Stack

## Languages
- Python 3.12 (pinned `>=3.12,<3.13` in `pyproject.toml`; `.python-version` = `3.12`; interpreter actually installed is CPython 3.12.13, managed by `uv`) — the entire codebase: evolution engine (`src/gigaevo_core`), research pipeline (`src/foundation`, `src/factor_research`, `src/factor_portfolio`), problem definitions (`src/alpha_factors`, `src/alpha_factors_exp13`, `src/alpha_factors_exp14`), and all `scripts/`.
- Bash — experiment orchestration: `scripts/run_alpha.sh` (single unified launcher: contract, Redis, evolution, post-run, all inside one tmux session), `scripts/postrun_alpha.sh`, `scripts/stop_alpha.sh`. The per-experiment `launch_exp*.sh` / `watch_exp*.sh` / `postrun_exp*.sh` / `resume_exp*.sh` / `watchdog_exp*.sh` family was removed on 2026-07-28; recover from git history if an old recipe is needed.
- LaTeX — report generation: `docs/report_src/main.tex`, `docs/report_src/preamble_report.tex`, `docs/report_src2/` (compiled to `docs/alpha_factors_report.pdf`).
## Runtime
- CPython 3.12.13, `home = /home/jovyan/.local/share/uv/python/cpython-3.12-linux-x86_64-gnu/bin` (per `.venv/pyvenv.cfg`) — the interpreter is provisioned by `uv`, not a system Python.
- Project virtualenv at `.venv/` (gitignored).
- Linux (observed kernel 5.15.0-1044-nvidia; NVIDIA-patched kernel implies GPU-capable host, see Platform Requirements).
- `uv` (version 0.11.3 per `.venv/pyvenv.cfg`). `pyproject.toml` sets `[tool.uv] package = false` and `[tool.uv.sources] gigaevo = { path = "src/gigaevo_core", editable = true }` — the evolution engine is installed editable from the local `src/gigaevo_core` subtree, not from PyPI.
- Lockfile: no `uv.lock` at repo root. Instead, `requirements.lock.txt` is an exact `pip freeze` snapshot (194 pinned packages) — README states "точный срез — `requirements.lock.txt` (pip freeze)".
- `requirements.txt` was a stale scaffold leftover for the sibling `evolve_strategies` repo (loose versions, referenced a `scripts/setup_env.sh` absent here); removed 2026-08-13 — `pyproject.toml` is the loose manifest, `requirements.lock.txt` the exact pin.
## Frameworks
- `gigaevo` (`src/gigaevo_core`, editable local package, `src/gigaevo_core/gigaevo/`) — the MAP-Elites + LLM-driven code-mutation evolution engine. Entry point `src/gigaevo_core/run.py`. Treated as a frozen "core-v1" dependency per `docs/ARCHITECTURE.md`.
- Hydra (`hydra-core>=1.3`, `omegaconf>=2.3`) — composes every run's configuration from `src/gigaevo_core/config/` (constants, experiment, llm, redis, memory, logging, algorithm, evolution, pipeline, runner, scheduling, loader, prompts, migration_bus, ideas_tracker); overridden via CLI dot-path args, e.g. `redis.db=16 max_generations=100 llm=gemini35_flash`.
- LangChain / LangGraph (`langchain`, `langchain-core`, `langchain-openai`, `langgraph`) — LLM client wrapping (`langchain_openai.ChatOpenAI`) and mutation-agent graphs under `src/gigaevo_core/gigaevo/llm/agents`.
- LiteLLM (`litellm>=1.16`) — declared LLM-routing/normalization dependency of `gigaevo_core`.
- Pydantic v2 (`pydantic>=2.0`) — config/schema validation throughout `gigaevo_core` (e.g. `RedisConnectionConfig`, tracker configs).
- Redis client (`redis>=5.0`, used via `redis.asyncio`) — async storage/backing store for the evolution archive.
- pytest (`>=8.0` per `gigaevo` egg-info extras, `pytest==9.1.1` in `requirements.lock.txt`) — `tests/` contains 16 `test_*.py` files (e.g. `tests/test_tz_sim.py`, `tests/test_pool.py`, `tests/test_combiner.py`, `tests/test_leakcheck.py`, `tests/test_selection_2026_07b.py`). Run via `PYTHONPATH=src .venv/bin/python -m pytest tests/`. No `pytest.ini`/`[tool.pytest.ini_options]` found — default pytest discovery only.
- `fakeredis>=2.0` (`fakeredis[lua]`) — in-memory Redis substitute for storage tests and disconnected local dev.
- `uv` — dependency resolution and virtualenv management (no `Makefile`, no `Dockerfile`, no CI config found anywhere in the repo).
- LaTeX toolchain (`pdflatex`/`tlmgr`, not vendored in-repo) — compiles `docs/report_src/main.tex` into `docs/alpha_factors_report.pdf`; figures are generated by Python scripts `docs/report_src/make_viz.py`, `make_charts.py`, `make_report_figs.py`, `make_pipeline_figs.py` (matplotlib-based).
## Key Dependencies
- `numpy>=1.26`, `pandas>=2.0`, `scipy>=1.11` — the cross-sectional MOEX panel, walk-forward simulation and statistics live entirely on these (`src/foundation/panel_loader.py`, `src/foundation/tz_walkforward.py`, `src/factor_portfolio/tz_sim.py`).
- `statsmodels>=0.14` — lazily imported (`from statsmodels.tsa.stattools import adfuller`) in `src/factor_research/pool.py:316` for the (diagnostic-only) ADF test; Newey-West-style t-stats are hand-rolled elsewhere in the same module.
- `scikit-learn>=1.3` — lazily imported (`from sklearn.linear_model import Ridge, ElasticNet`, `from sklearn.preprocessing import StandardScaler`) in `src/factor_portfolio/combiner.py:202-203` for the Ridge/ElasticNet factor-combiner variants.
- `lightgbm>=4.0` — lazily imported (`import lightgbm as lgb`) in `src/factor_portfolio/combiner.py:238,276` for the gradient-boosted combiner variants.
- `optuna>=3.4` — hyperparameter search, imported in `src/foundation/walkforward.py`.
- `cma>=4.0` — CMA-ES optimizer, declared as a `gigaevo_core` auxiliary dependency (always imported at startup per the removed `requirements.txt` comment) though not directly imported by the `src/alpha_factors*`/`foundation`/`factor_*` research code.
- `redis>=5.0` / `fakeredis>=2.0` — evolution archive storage and its test double.
- `requests` — MOEX ISS HTTP client, used only in `scripts/fetch_ohlcv.py` and `scripts/fetch_market_indices.py` (not a declared top-level dependency in `pyproject.toml`; pulled in transitively, e.g. via `openai`/`langchain`).
- `httpx>=0.25` — async HTTP transport underlying the LangChain OpenAI-compatible LLM clients.
- `cloudpickle>=2.0` — serializes candidate factor code and results across the subprocess boundary of the sandboxed executor pool (`src/gigaevo_core/gigaevo/programs/stages/python_executors/wrapper.py`).
- `psutil` — resource monitoring/killing of sandboxed candidate-execution subprocesses (same module; process-tree termination in `_kill_process_tree`).
- `python-dotenv>=1.0` — loads `.env` at startup in `src/gigaevo_core/run.py` (`from dotenv import load_dotenv`).
- `loguru>=0.7` — structured logging across `gigaevo_core` and the research code (`src/foundation/pop_stats.py`, `src/gigaevo_core/run.py`, memory subsystem).
- `pyarrow>=13.0` — parquet I/O for `data/panel/{train,val,test}.parquet`.
- `openpyxl>=3.1` — reads the source `.xlsx` price/dividend sheets bundled in `data/1_day_ticker_data.zip` (`scripts/build_panel.py`).
- `tensorboardX>=2.6` and `wandb` — experiment-tracking backends (see INTEGRATIONS.md).
- `diffpatch>=1.1` — `gigaevo_core` auxiliary dependency for code-diff/patch mutation operations.
- Heavy transitive ML/GPU stack (`torch==2.12.1`, `transformers`, `sentence-transformers`, `chromadb`, `nvidia-cu*` packages, `triton`) appears only in `requirements.lock.txt`, pulled in by `gigaevo_core`'s optional memory/RAG subsystem (`chromadb>=0.4.22`, `sentence-transformers>=2.2.2` in `src/gigaevo_core/gigaevo.egg-info/requires.txt`) — not required for the default `memory=none` evolution runs used by this repo's experiments.
## Configuration
- `.env` at repo root (gitignored; present, 468 bytes) — holds `OPENAI_API_KEY` (an OpenRouter API key despite the OpenAI-style name) and `ALPHA_PANEL_DIR`. Loaded via `python-dotenv` in `src/gigaevo_core/run.py`.
- A large family of `ALPHA_*` environment variables configures the alpha-factor problem's fitness/book/partition behavior at runtime (read directly via `os.environ`/`os.getenv` in `src/alpha_factors/validate.py`, `src/foundation/*`, `src/factor_portfolio/tz_sim.py`), including: `ALPHA_FITNESS_METRIC` (calmar/sharpe/rank_ic/net_pnl/ricir/martin), `ALPHA_BOOK` (long/long_short), `ALPHA_PARTITION` (locks TRAIN/VAL/TEST access), `ALPHA_WEIGHTS`, `ALPHA_OVERLAY_SIDE`, `ALPHA_TARGET_MODE`, `ALPHA_MARKET_PROVIDER`, `ALPHA_MARKET_CLEAN`, `ALPHA_REDIS_PORT`, `ALPHA_REDIS_DB`, `ALPHA_PANEL_DIR`, `ALPHA_RAW_DIR`/`ALPHA_RAW_ZIP`, `ALPHA_RUONIA_HAIRCUT`, `ALPHA_BORROW_SPREAD`, `ALPHA_TURNOVER_PENALTY`, `ALPHA_CLONE_CACHE`/`ALPHA_CLONE_CORR`. Full list and semantics are documented inline in `docs/history/RUNBOOK.md` and `README.md`.
- Numeric-library thread pinning is enforced by the launcher to avoid oversubscription under high DAG concurrency: `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1` (`scripts/run_alpha.sh`, RUN_ENV).
- `pyproject.toml` — primary dependency manifest (`uv`-based, editable `gigaevo_core`).
- `requirements.lock.txt` — exact pip-freeze snapshot, the only requirements file (stale `requirements.txt` removed 2026-08-13).
- Hydra YAML config tree at `src/gigaevo_core/config/` — this is the actual build/run configuration surface (see ARCHITECTURE-relevant note: `configs/experiment_factor.yaml` at repo root is explicitly marked `DEPRECATED` in its own header comment; the live experiment config is `src/gigaevo_core/config/experiment/alpha_factors.yaml`).
- No `.eslintrc`/`.prettierrc`-equivalent linter config was found (no `ruff.toml`, `.flake8`, or `[tool.ruff]`/`[tool.black]` section in `pyproject.toml`); `.ruff_cache/` is gitignored but no ruff config exists, so if ruff is used it runs on defaults only.
## Platform Requirements
- Linux host with `uv`-provisioned Python 3.12.
- Local, self-managed Redis server processes (no container, no managed cloud Redis) — see INTEGRATIONS.md for connection details. The `redis-server` binary itself is not vendored in this repo; the launcher invokes it from a sibling repository's virtualenv (`../evolve_strategies/gigaevo_env/bin/redis-server`, per `scripts/run_alpha.sh`), one instance per run on a free port in 6400..6499.
- Multi-core CPU: `scripts/run_alpha.sh` defaults `max_concurrent_dags` to a quarter of the cores and takes `max_in_flight` / `max_mutations_per_generation` from `--parallel` / `--candidates` — evolution runs assume roughly a dozen or more CPU cores are available for parallel candidate-code execution (each candidate runs in its own subprocess).
- Candidate factor code executes inside isolated OS subprocesses spawned via `asyncio.create_subprocess_exec`, drawn from a persistent worker pool with resource limits and forced process-tree termination on timeout (`src/gigaevo_core/gigaevo/programs/stages/python_executors/wrapper.py`, `exec_runner.py`) — this is the sandboxing mechanism for LLM-generated code, not a container/VM boundary.
- No deployment target — this is a long-running local/NFS-hosted research process, not a deployed service. A run lives in the detached tmux session `alpha_<name>` created by `scripts/run_alpha.sh`; progress is read from `experiments/logs/<name>_launch.log` and `<name>_run.log`, and the run is stopped with `scripts/stop_alpha.sh` (SIGTERM plus a Redis snapshot).
- Optional local GPU inference path (not required for default runs): vLLM serving `Qwen3-235B-A22B-Instruct-2507` with tensor-parallel 8 on 8×H100, exposing an OpenAI-compatible endpoint at `http://localhost:8777/v1` (`src/gigaevo_core/config/llm/qwen_local.yaml`). All headline experiments in `docs/history/RUNBOOK.md` instead use cloud models over OpenRouter, so a GPU is not on the critical path.
<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->
## Conventions

## Naming Patterns
- Always `snake_case.py`.
- Test files: `test_<topic>.py`. Some map 1:1 to a source module (`test_pool.py` ↔
- Seed factor definitions: `src/alpha_factors/initial_programs/seed_<N>_<short_name>.py`
- `snake_case`. Private/internal helpers are prefixed with a single underscore:
- `PascalCase`: `Program`, `EvolutionEngine`, `ArchiveSelector`, `ParentSelector`,
- Test grouping classes: `TestXxx` (see Testing patterns in `TESTING.md`).
- `SCREAMING_SNAKE_CASE` at module level: `SIM_START`, `EVAL_PROTOCOL`, `COVERAGE_MIN`,
- Environment-driven knobs use an `ALPHA_*` prefix and are read once into a module-level
- `src/alpha_factors/helper.py` exposes ALL-CAPS function names (`RANK`, `ZSCORE`,
## Code Style
- `from __future__ import annotations` is present at the top of nearly every file in
- Modern PEP 604/585 syntax throughout: `list[str]`, `dict[str, float]`, `X | None`.
## Import Organization
## Pydantic Config Pattern
- Every field gets `Field(default=..., description="...")`, even trivial ones —
- Numeric bounds via `Field(gt=0)` / `Field(ge=0)` / `Field(ge=1)`, not hand-written
- `model_config = ConfigDict(arbitrary_types_allowed=True)` when a field's type is a plain
- Cross-field validation via `@model_validator(mode="after")` that raises `ValueError`
- Derived read-only values via `@computed_field` + `@property`, annotated
## ABC Selector / Strategy Pattern
| ABC | Concrete subclasses | File |
|---|---|---|
| `ArchiveSelector` | `SumArchiveSelector`, `ParetoFrontSelector` | `src/gigaevo_core/gigaevo/evolution/strategies/selectors.py` |
| `EliteSelector` | `RandomEliteSelector`, `FitnessProportionalEliteSelector`, `WeightedEliteSelector`, `ScalarTournamentEliteSelector`, `ParetoTournamentEliteSelector` | `.../evolution/strategies/elite_selectors.py` |
| `ParentSelector` | `RandomParentSelector`, `AllCombinationsParentSelector` | `.../evolution/mutation/parent_selector.py` |
| `EvolutionStrategy` | `MapElitesMultiIsland` (and others) | `.../evolution/strategies/base.py` |
## Hydra `_target_` Instantiation
- Every algorithm/experiment YAML starts with `# @package _global_` (Hydra package
- Experiment configs (`src/gigaevo_core/config/experiment/*.yaml`) compose named Hydra
- Custom OmegaConf resolvers live in `src/gigaevo_core/gigaevo/config/resolvers.py`:
- Deprecated experiment configs are kept in place with a top-of-file comment banner
## Error Handling
## Logging
- `debug` — per-phase step tracing (`"[EvolutionEngine] gen={} Phase 1: Idle confirmed"`).
- `info` — generation/run lifecycle boundaries (start, stop, generation markers).
- `warning` — recoverable anomalies.
- `error` — hook/handler failures that don't stop the loop.
- `logger.exception(...)` (not `logger.error`) specifically inside `except Exception as e:`
## Comments and Docstrings — Language Mix (Russian/English)
- **`src/gigaevo_core/gigaevo/**`** — essentially 100% English (1 stray Cyrillic
- **`src/foundation`, `src/alpha_factors`, `src/factor_portfolio`, `src/factor_research`**
- **`src/alpha_factors/initial_programs/seed_*.py`** (60 seed factor definitions) — English
- **`README.md` and `docs/*.md`** (product-facing documents) are written entirely in
- **`tests/*.py`** — predominantly English; 3 of 16 files carry Russian inline comments
## Function Design
- Small, single-purpose private helpers prefixed `_`, composed by one public entry point
- Numeric/statistical functions return plain `float` / `np.ndarray` / `dict[str, float]`,
- **Sentinel-value convention:** a function that cannot produce a meaningful ratio (too
- Operator docstrings (`src/alpha_factors/helper.py`) are one-line, imperative, and state
## Module Design
- `__init__.py` files are minimal: a one-line docstring describing the package's role in
- No barrel-file re-export pattern anywhere — call sites always import from the specific
- `__all__` is used only in the DSL-facing `src/alpha_factors/helper.py` (the operator
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->
## Architecture

## System Overview
```text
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
| `run_walkforward()` | ТЗ 70/30/30 walk-forward driver; the strategy layer is fixed at top_k=10 since 2026-07-28, nothing is tuned per window | `src/foundation/tz_walkforward.py` |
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
- **Two decoupled processes at runtime, one Python process at a time.** The live evolution loop (`run.py`) and the offline stage2/stage3 scripts never run concurrently against the same archive; they hand off through Redis (live) and `experiments/exp_N/` (offline), never through in-memory state.
- **Redis is the only inter-task shared state.** `DagRunner` and `SteadyStateEvolutionEngine` are two independent `asyncio.Task`s in the same event loop; they coordinate exclusively by reading/writing `Program` state in Redis (QUEUED/RUNNING/DONE/DISCARDED sets + archive hashes), never via direct object references.
- **Config-driven object graph.** Almost nothing is hard-wired in Python; Hydra `defaults:` lists in `src/gigaevo_core/config/experiment/alpha_factors.yaml` select the strategy, LLM backend, pipeline builder, scheduler, and loader, then `instantiate(cfg, recursive=True)` in `run.py` builds the entire graph in one call.
- **Fitness is a black-box seam, not a library call the engine understands.** The engine only knows "run `entrypoint`, then `validate`, then read a metrics dict"; all quant-finance domain logic (walk-forward, portfolio simulation, IC diagnostics) lives below that seam in `src/foundation/` + `src/factor_portfolio/`, invisible to `gigaevo`.
- **Anti-reuse partitioning.** The TRAIN/VAL/TEST split is enforced at three independent layers — a physical env-var lock (`ALPHA_PARTITION`) in the data loader, a documented import ban for candidate code, and a further VAL split (V1 for gates, V2 for the combiner race) so no single argmax touches the same bars twice.
## Layers
- Purpose: generic LLM+MAP-Elites program-evolution engine; problem-agnostic.
- Location: `src/gigaevo_core/gigaevo/` (the actual `gigaevo` package; `src/gigaevo_core/` is its vendored project root, installed editable via `pyproject.toml` `[tool.uv.sources] gigaevo = {path = "src/gigaevo_core", editable = true}`).
- Contains: evolution engine/strategies/mutation/scheduling (`evolution/`), the `Program` model and DAG/Stage machinery (`programs/`), Redis storage (`database/`), LLM routing (`llm/`), prompt templates (`prompts/`), the DAG runner (`runner/`), problem-directory contract (`problems/`), optional retrieval memory (`memory/`, unused here — `memory=none`).
- Depends on: nothing project-specific; reads a problem directory purely through the `ProblemLayout`/`ProblemContext` contract.
- Used by: `run.py`, and indirectly by every stage that executes candidate code.
- **Documented as frozen ("core-v1"):** per `docs/ARCHITECTURE.md`, this layer is ported without modification; new behavior belongs in the problem plugin or Hydra config, not here.
- Purpose: the one contract the engine is blind past — what a "program" is, how it is validated, and what the LLM is told.
- Location: `src/alpha_factors/` (`task_description.txt`, `metrics.yaml`, `validate.py`, `context.py`, `helper.py`, `initial_programs/`).
- Contains: the fitness function, the MAP-Elites behavior-axis computation, the 60 seed factors, and the prompt shown to the mutation LLM.
- Depends on: `src/foundation/`, `src/factor_research/ic_metrics.py` (imported explicitly by `validate.py`/`context.py`, which run in the trusted DAG-stage process, NOT inside the untrusted candidate subprocess).
- Used by: `gigaevo`'s `ContextPipelineBuilder` (calls `context.py:build_context`, `validate.py:validate`) and `initial_loaders.DirectoryProgramLoader` (loads `initial_programs/*.py`).
- Frozen variants `src/alpha_factors_exp13/`, `src/alpha_factors_exp14/` are point-in-time snapshots of this same contract for specific experiment contours.
- Purpose: the shared, invisible-to-the-LLM quant-research substrate: data access, partitioning, walk-forward mechanics.
- Location: `src/foundation/`.
- Contains: `panel_loader.py` (partition-gated parquet access), `splits.py` (fixed date boundaries), `eval_protocol.py` (single evaluation-method contract), `tz_walkforward.py` (70/30/30 driver), `market_series.py` (IMOEX/RUONIA/IC-target construction), `scoring.py` (Calmar/Sharpe primitives). Also carries dormant modules from a prior "pairs trading" contour (`ast_guard.py`, `causality_preflight.py`, `data_loader.py`, `walkforward.py`, `pop_stats.py`) — see Architectural Constraints.
- Depends on: `data/panel/*.parquet` (built by `scripts/build_panel.py`).
- Used by: `src/alpha_factors/{validate,context}.py`, `scripts/run_stage2.py`, `scripts/run_stage3.py`. **Never** used by candidate code (`entrypoint`/`validate` bodies) — enforced by `factor_research/leakcheck.py`'s static scan, which flags any `foundation`/`panel_loader`/`splits` import as a partition-escape violation.
- Purpose: Stage-2 statistics — turn a raw archive into a de-duplicated, gate-admitted pool.
- Location: `src/factor_research/`.
- Contains: `dedup.py` (AST similarity), `leakcheck.py` (look-ahead/partition-escape static scan + prefix-replay), `pool.py` (correlation-gated admission, Deflated Sharpe, PBO/CSCV), `ic_metrics.py` (IC/RankIC/ICIR primitives shared with the fitness diagnostics).
- Depends on: `src/foundation/` (partitions, eval protocol).
- Used by: `scripts/run_stage2.py`.
- Purpose: turn a factor (or a library of factors) into a tradable book and a champion report.
- Location: `src/factor_portfolio/`.
- Contains: `tz_sim.py` (the ТЗ simulator), `combiner.py` (factor-blend models), `ls_frictions.py` (short-carry costs), `backtest.py`, `report.py`.
- Depends on: `src/foundation/` (panel, partitions, eval protocol).
- Used by: `src/alpha_factors/validate.py` (imports `tz_sim`/`ls_frictions` for the live fitness), `scripts/run_stage3.py` (combiner race + champion backtest).
- Purpose: everything that runs *outside* the live evolution loop — data prep, archive extraction, the two offline pipeline stages, and per-experiment operational glue.
- Location: `scripts/`.
- Contains: `build_panel.py`, `fetch_ohlcv.py`/`fetch_market_indices.py`, `build_experiment.py`, `run_stage2.py`, `run_stage3.py`, plus diagnostics (`diagnose_experiment.py`, `smoke_eval.py`, `dump_factor_series.py`, `export_library.py`, `calibrate_fitness_exp9.py`, `preflight_*.py`) and the three operational shell scripts (`run_alpha.sh`, `postrun_alpha.sh`, `stop_alpha.sh`).
- Depends on: `src/foundation/`, `src/factor_research/`, `src/factor_portfolio/`, `experiments/`, `data/`.
- Used by: humans/CI running the pipeline stage by stage; not imported by the engine.
## Data Flow
### Primary Path — seed → mutation → DAG evaluation → archive
### Secondary Path — archive → Stage 2 gates → Stage 3 portfolio
## Key Abstractions
- Purpose: the one currency the engine evolves — source code plus its evaluation results, lineage, and lifecycle state.
- Examples: `src/gigaevo_core/gigaevo/programs/program.py`, `.../programs/program_state.py`.
- Pattern: Pydantic model with a strict `QUEUED→RUNNING→DONE→DISCARDED` (or `DONE→QUEUED` for refresh) transition table (`VALID_TRANSITIONS`); `stage_results`/`metadata` are deferrable fields so hot paths (ingestion, collectors) can skip expensive deserialization.
- Purpose: a typed, cacheable, data-flow-aware pipeline node system — every unit of work a candidate goes through (compile-check, execute, validate, fetch metrics, write insights) is a `Stage`.
- Examples: `src/gigaevo_core/gigaevo/programs/stages/base.py` (contract: `InputsModel`/`OutputModel` typed IO), `.../programs/dag/dag.py`, `.../programs/dag/automata.py` (networkx-based scheduling + per-stage caching), `.../runner/dag_blueprint.py` (declarative nodes/edges/deps spec built once per problem).
- Pattern: `PipelineBuilder` (`entrypoint/default_pipelines.py`) composes named `Stage` factories + `DataFlowEdge`s (semantic input naming) + `ExecutionOrderDependency` (`on_success`/`on_failure`/`always_after`) into an immutable `DAGBlueprint`; a fresh `DAG` instance is built from it per candidate.
- Purpose: decides which programs survive and which get selected for mutation — the MAP-Elites archive logic.
- Examples: `src/gigaevo_core/gigaevo/evolution/strategies/{base,multi_island,island,elite_selectors,removers,migrant_selectors,models}.py`.
- Pattern: pluggable comparator objects (`ArchiveSelector`, `ArchiveRemover`, `EliteSelector`, `MigrantSelector`) injected via Hydra `IslandConfig`; for `alpha_factors` these are `SumArchiveSelector` + `WeightedEliteSelector` (sigmoid-scaled fitness × `1/(1+child_count)` novelty penalty, replacing plain fitness-proportional sampling) + `FitnessArchiveRemover` + `TopFitnessMigrantSelector` (`src/gigaevo_core/config/algorithm/factor_3d.yaml`). `DynamicBehaviorSpace` auto-expands its bins 10% on out-of-range values instead of clamping.
- Purpose: turn N parent `Program`s into one child candidate via an LLM call.
- Examples: `src/gigaevo_core/gigaevo/evolution/mutation/{base,mutation_operator,parent_selector}.py`.
- Pattern: `MutationOperator.mutate_single(parents) -> MutationSpec | None` is the only contract the engine depends on; `LLMMutationOperator` is the sole implementation, delegating the actual prompt construction/response parsing to a LangGraph agent (`llm/agents/factories.create_mutation_agent`).
- Purpose: the persistence and concurrency-control boundary — every component that needs to read/write a `Program` or an archive cell goes through one of these, never through raw Redis calls.
- Examples: `src/gigaevo_core/gigaevo/database/{program_storage,redis_program_storage,state_manager,merge_strategies}.py`, `.../evolution/storage/archive_storage.py`.
- Pattern: `RedisProgramStorage` uses optimistic locking (`WATCH`/merge strategies) for concurrent writers, per-status Redis sets for O(1) `_await_idle()` polling, and a `PopulationSnapshot` epoch cache (`storage.snapshot.bump()`) so collectors don't re-fetch the whole archive every tick.
- Purpose: the contract between the generic engine and a domain problem directory — what files must exist, how to load them.
- Examples: `src/gigaevo_core/gigaevo/problems/{context,layout}.py`.
- Pattern: a problem dir must contain `task_description.txt`, `validate.py`, `metrics.yaml`, `initial_programs/*.py`; `context.py` is optional and its mere presence (`ProblemContext.is_contextual`) switches the engine from `DefaultPipelineBuilder` to `ContextPipelineBuilder` (`gigaevo/config/helpers.py:161 select_pipeline_builder`).
- Purpose: the single source of truth for evaluation *methodology* (lag, forward horizon, beta window) shared across the live fitness, the offline gates, and the champion backtest, so a candidate is always ranked under the same execution-lag assumptions it will trade under.
- Examples: `src/foundation/eval_protocol.py`.
- Pattern: a frozen dataclass singleton (`EVAL_PROTOCOL = EvalProtocol()`) imported by `src/alpha_factors/validate.py`, `scripts/run_stage2.py`, `scripts/run_stage3.py`; carries a `fingerprint()` method logged with the champion to prove the same protocol ran in both stages.
- Purpose: the literal, stateful implementation of the ТЗ.txt execution/portfolio rules (rebalance-on-composition-change, T+1 fills, 20% cap, RUONIA cash, dividends, splits, commission).
- Examples: `src/factor_portfolio/tz_sim.py`.
- Pattern: `TZData` is a pre-extracted set of aligned wide numpy arrays (`build_tz_data(panel)`); `TZPortfolioSim` steps over it bar-by-bar and can be re-invoked in segments (per walk-forward window) while keeping the book continuous — the walk-forward driver depends on this statefulness to avoid re-simulating history at every window boundary.
## Entry Points
- Location: `src/gigaevo_core/run.py`
- Triggers: `PYTHONPATH=src .venv/bin/python src/gigaevo_core/run.py problem.name=alpha_factors problem.dir=$PWD/src/alpha_factors experiment=alpha_factors max_generations=<N> redis.db=<N> [...]`
- Responsibilities: compose Hydra config, instantiate the object graph, seed or resume the Redis archive, run `DagRunner` + `SteadyStateEvolutionEngine` until `max_generations` or a stop signal.
- Location: `scripts/build_experiment.py`
- Triggers: `python scripts/build_experiment.py --exp <N> --redis-db <N>` (run once the evolution loop has stopped/reached its generation cap).
- Responsibilities: snapshot the terminal Redis archive into `experiments/exp_<N>/all_elites/`.
- Location: `scripts/run_stage2.py`
- Triggers: `python scripts/run_stage2.py --exp <N> [--gates research_relaxed|paper_strict] [--book long_short]`
- Responsibilities: dedup + leak-check + statistical admission on VAL-V1; writes `stage2_report.{json,md}`.
- Location: `scripts/run_stage3.py`
- Triggers: `python scripts/run_stage3.py --exp <N> --combiner auto [--book long_short]`
- Responsibilities: library clustering, combiner race on VAL-V2, champion backtest incl. the one-time TEST pass; writes `experiments/exp_<N>/champion/`.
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
### Two-speed leak defense for the active contour
### Dormant, same-namespace legacy code path
## Error Handling
- `validate()` never raises: any exception inside it is caught and converted to sentinel metrics (`SENTINEL = -10.0`, `is_valid=0.0`) so a broken candidate is recorded as invalid rather than crashing the DAG (`src/alpha_factors/validate.py:291-438`).
- `EvolutionEngine.run()`/`step()` catch generic `Exception` per generation/step and log-and-continue, so one bad candidate or transient Redis error cannot kill the whole run; only `asyncio.CancelledError` propagates (clean shutdown path) (`src/gigaevo_core/gigaevo/evolution/engine/core.py:180-200`, steady_state loops mirror this).
- The `ProgramEvolutionAcceptor` chain (`StateAcceptor`, `MetricsExistenceAcceptor`, `ValidityMetricAcceptor`, `RequiredBehaviorKeysAcceptor`, `MutationContextAcceptor`) filters out invalid/incomplete programs *before* they reach `strategy.add()`, keeping the archive free of sentinel-metric entries (`src/gigaevo_core/gigaevo/evolution/engine/acceptor.py`).
- `DagRunner` isolates per-program failures: a DAG build failure, timeout, or orphaned RUNNING program is discarded individually (`ProgramState.DISCARDED`) without affecting other in-flight candidates (`src/gigaevo_core/gigaevo/runner/dag_runner.py:259-539`).
- `generate_mutations()`'s point-of-no-return discipline: once `storage.add(program)` succeeds, every subsequent failure path (including cancellation) still returns the program ID so the engine can track and eventually discard it, preventing orphan "ghost" archive entries (`src/gigaevo_core/gigaevo/evolution/engine/mutation.py:57-141`).
- Candidate code execution is subprocess-isolated (`PythonCodeExecutor`) with `resource.RLIMIT_AS` memory caps, wall-clock timeouts, and output-size caps — a runaway or malicious candidate cannot take down the orchestrating process (`src/gigaevo_core/gigaevo/programs/stages/python_executors/execution.py`).
## Cross-Cutting Concerns
<!-- GSD:architecture-end -->

<!-- GSD:skills-start source:skills/ -->
## Project Skills

No project skills found. Add skills to any of: `.claude/skills/`, `.agents/skills/`, `.cursor/skills/`, `.github/skills/`, or `.codex/skills/` with a `SKILL.md` index file.
<!-- GSD:skills-end -->

<!-- GSD:workflow-start source:GSD defaults -->
## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:
- `/gsd-quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd-debug` for investigation and bug fixing
- `/gsd-execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->



<!-- GSD:profile-start -->
## Developer Profile

> Profile not yet configured. Run `/gsd-profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
