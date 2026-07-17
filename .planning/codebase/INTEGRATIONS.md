# External Integrations

**Analysis Date:** 2026-07-17

## APIs & External Services

**LLM Providers (mutation engine), via OpenRouter:**
- All cloud LLM configs route through OpenRouter's OpenAI-compatible endpoint (`base_url: https://openrouter.ai/api/v1`) using `langchain_openai.ChatOpenAI`. Model selection is a Hydra config swap (`llm=<config>` on the CLI); each `.yaml` lives in `src/gigaevo_core/config/llm/`:
  - `gemini3_flash.yaml` — `google/gemini-3-flash-preview` ($0.50/M in, $3.00/M out) — the Hydra default (`src/gigaevo_core/config/constants/endpoints.yaml`)
  - `openrouter_gemini_flash.yaml` — `google/gemini-2.5-flash` ($0.15/M in, $0.60/M out) — used by the default `alpha_factors` experiment config
  - `gemini35_flash.yaml`, `gemini31_pro.yaml`, `gemini31_flash_lite.yaml`, `gemini25_pro.yaml` — other Google models
  - `deepseek_v4_pro.yaml` (`deepseek/deepseek-v4-pro`), `qwen3_235b.yaml` (`qwen/qwen3-235b-a22b-2507`), `qwen35_397b.yaml` (`qwen/qwen3.5-397b-a17b`), `qwen3_next_80b.yaml` (`qwen/qwen3-next-80b-a3b-instruct`), `glm_5_1.yaml` (`z-ai/glm-5.1`), `openai.yaml` (`openai/gpt-5`, alt `openai/gpt-5-mini`), `heterogeneous.yaml` (`qwen/qwen3-coder`)
  - `openrouter_ensemble.yaml` — fixed-probability ensemble of `google/gemini-2.5-flash`, `google/gemini-3-flash-preview`, `deepseek/deepseek-v3.2`, `openai/gpt-4.1-mini`
  - `openrouter_bandit.yaml` — same 4-model set, routed by `gigaevo.llm.bandit.BanditModelRouter` (UCB1 exploration, `exploration_constant: 1.41`, `window_size: 100`)
- Auth: `OPENAI_API_KEY` env var — despite the name, this holds an **OpenRouter** API key (confirmed by every LLM config's `# Requires env var: OPENAI_API_KEY=<openrouter-api-key>` comment and by `README.md`: "Ключ OpenRouter в `.env`"). Present as a (redacted) entry in `.env`.
- Client code: `gigaevo.llm.models.MultiModelRouter` and `gigaevo.llm.bandit.BanditModelRouter` (`src/gigaevo_core/gigaevo/llm/models.py`, `src/gigaevo_core/gigaevo/llm/bandit.py`), wrapping one or more `ChatOpenAI` instances with per-call token tracking.

**Self-hosted / local LLM (optional):**
- vLLM — OpenAI-compatible REST server for `Qwen3-235B-A22B-Instruct-2507`, TP=8 on 8×H100, expected at `http://localhost:8777/v1` (`src/gigaevo_core/config/llm/qwen_local.yaml`). `api_key: EMPTY` (ignored by vLLM, required non-empty by `ChatOpenAI`). Launch script referenced in the config's comment (`scripts/start_vllm_qwen235b.sh`) does not exist in this repo — treat as documented-but-not-currently-present.
- Generic override path: `heterogeneous_bandit.yaml` reads `LLM_BASE_URL`, `LLM_MODEL_1` (default `meta-llama/Llama-3.3-70B-Instruct`), `LLM_MODEL_2` (default `Qwen/Qwen2.5-72B-Instruct`) via `${oc.env:...}` Hydra resolvers, for pointing at any other OpenAI-compatible endpoint.
- `qwen_local.yaml` / endpoints resolution also honors `OPENAI_BASE_URL` / `LLM_BASE_URL` / `BASE_URL` (checked in that priority order) inside the memory subsystem's LLM client factory (`src/gigaevo_core/gigaevo/memory/config.py:75-78`, `src/gigaevo_core/gigaevo/memory/ideas_tracker/components/fabrics/llm_clients_fabric.py:22-24`).

**LLM Observability:**
- Langfuse — optional call-level tracing/cost tracking. Enabled only when both `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` env vars are set (`_create_langfuse_handler()` in `src/gigaevo_core/gigaevo/llm/models.py:36-45`, via `langfuse.langchain.CallbackHandler`); silently disabled otherwise (both keys absent from `.env` in this repo, so tracing is off by default here). `flush_at=1`/`flush_interval=1` force near-real-time export when active.

**Market Data:**
- MOEX ISS (Информационно-Статистическая Система / MOEX Information & Statistics Server) — public, unauthenticated REST/JSON API, used to supplement the primary bundled dataset:
  - OHLCV history per ticker: `https://iss.moex.com/iss/history/engines/stock/markets/shares/boards/TQBR/securities/{SECID}.json` (`scripts/fetch_ohlcv.py`)
  - Security reference / shares outstanding (`ISSUESIZE`): `https://iss.moex.com/iss/securities/{SECID}.json` (`scripts/fetch_ohlcv.py`)
  - Index history (IMOEX price index, MCFTRR total-return index): `https://iss.moex.com/iss/history/engines/stock/markets/index/securities/{SECID}.json` (`scripts/fetch_market_indices.py`)
  - Client: `requests`, with a custom `User-Agent: evolve-alpha/1.0` header and `time.sleep`-based pagination throttling; no API key required.
- The **primary** price/dividend/volume dataset is a static bundled archive, `data/1_day_ticker_data.zip` (sha256-pinned per `data/README.md`, not fetched over the network and not committed to git) covering 49 MOEX single-stock names plus reference series (USD, BRENT, RUONIA); MOEX ISS calls only backfill OHLCV/shares-outstanding/index series that the zip lacks. Panel assembly: `scripts/build_panel.py` → `data/panel/{train,val,test}.parquet`.

## Data Storage

**Databases:**
- Redis (self-hosted, unmanaged — no cloud Redis provider) — the evolution engine's sole durable storage backend for the program archive (elites, generations, metrics). Client: `gigaevo.database.redis_program_storage.RedisProgramStorage`, built on `redis.asyncio` with retry/backoff logic in `src/gigaevo_core/gigaevo/database/redis/connection.py`.
  - Connection URL pattern: `redis://{redis.host}:{redis.port}/{redis.db}`, composed by Hydra (`src/gigaevo_core/config/redis/default.yaml`, default `localhost:6379/0`), overridden per run via CLI (`redis.port=6390 redis.db=16`) or the problem-side `ALPHA_REDIS_PORT`/`ALPHA_REDIS_DB` env vars.
  - Two physical local Redis instances run side by side to isolate concurrent experiments, each with its own config/data/log files directly under the repo (not containerized):
    - `.redis_runtime/redis.conf` — data file `alpha.rdb`, historically used on ports 6379/6390
    - `.redis_runtime2/redis.conf` — data file `alpha2.rdb`, port 6391
  - The `redis-server` binary is not vendored in this repo; it is invoked from a sibling repository's environment, e.g. `../evolve_strategies/gigaevo_env/bin/redis-server` (see `scripts/launch_exp14.sh`).
  - Connection tuning constants: `redis_max_connections: 150`, `redis_connection_pool_timeout: 45.0`, `redis_health_check_interval: 120`, `redis_max_retries: 5`, `redis_retry_delay: 0.5` (`src/gigaevo_core/config/constants/redis.yaml`).
  - `fakeredis` (`fakeredis[lua]`) substitutes for real Redis in tests and disconnected local dev.
- SQLite — `db.sqlite3` and `dummy.db` exist at the repo root (~112KB each). No `sqlite3`/`sqlalchemy` usage was found anywhere in `src/` or `scripts/` (excluding vendored `gigaevo_core` internals) — these appear to be inert scaffolding files, not an active data path for this repo's alpha-factor pipeline.

**File Storage:**
- Local filesystem only, on an NFS-backed volume (per environment: repo root is under `/mnt/.../NFS1-SR008/...`). No S3/GCS/Azure Blob integration found.
  - `data/panel/{train,val,test}.parquet` — the built cross-sectional panel (Parquet via `pyarrow`).
  - `data/raw/` — cached MOEX ISS fetch responses.
  - `experiments/exp_N/` — per-experiment archived elites, `exp_meta.json`, `REPORT.md`, `champion/` artifacts.
  - `outputs/` — Hydra's own per-run output directories (gitignored).
  - `backups/` — ad hoc crash/recovery backups (tar snapshots of Redis RDBs, per memory notes).

**Caching:**
- No dedicated cache layer (no Memcached, no Redis-as-cache separate from the archive). Redis itself doubles as a metrics/time-series sink via `gigaevo.utils.trackers.backends.redis` (`redis_metrics_config`, key prefix `${problem.name}:metrics`, written by `RedisMetricsConfig` / `init_tb_redis` / `init_wandb_redis` in `src/gigaevo_core/gigaevo/utils/trackers/`).
- `ALPHA_CLONE_CACHE` — a local filesystem directory (not Redis), caching per-candidate rank signatures for the pre-backtest "clone gate" dedup check in `src/alpha_factors/validate.py` (QuantaAlpha-style reject-and-rewrite; correlation threshold `ALPHA_CLONE_CORR`, default 0.95).

## Authentication & Identity

**Auth Provider:**
- None. This is a single-user local research tool with no login/session/authorization system of its own.
- Outbound API-key authentication only: `OPENAI_API_KEY` (OpenRouter), optionally `LANGFUSE_PUBLIC_KEY`/`LANGFUSE_SECRET_KEY` (Langfuse), and an optional local memory microservice (see below) that is disabled by default and has no auth configured (`api.use_api: false` in `src/gigaevo_core/config/memory_backend.yaml`).

## Monitoring & Observability

**Error Tracking:**
- None wired up. `sentry-sdk` appears in `requirements.lock.txt` only as a transitive dependency of another package; no `sentry_sdk.init(...)` call exists anywhere in `src/` or `scripts/`.

**Experiment / Metrics Tracking:**
- TensorBoardX — the default logging backend for evolution runs (`src/gigaevo_core/config/logging/tensorboard.yaml`, selected by default via `experiment/base.yaml`'s `logging: tensorboard` default and `configs/experiment_factor.yaml`'s deprecated equivalent). Writes to `${log_dir}/tb_logs`; paired with the Redis metrics sink through `gigaevo.utils.trackers.init_tb_redis`.
- Weights & Biases (`wandb`) — alternate opt-in backend (`src/gigaevo_core/config/logging/wandb.yaml`, activate via `logging=wandb` on the CLI), project name `evo`, run name `${tag}`, via `gigaevo.utils.trackers.init_wandb_redis`. Not used in any of the launch scripts inspected (`scripts/launch_exp*.sh` all use the tensorboard default).
- Both backends implement a common `LogWriter`/tracker interface (`src/gigaevo_core/gigaevo/utils/trackers/base.py`, `composite.py`, `core.py`) and can, in principle, be composed.

**Logs:**
- `loguru`-based structured logging throughout `gigaevo_core` and the research code (level/rotation/retention configured in `src/gigaevo_core/config/constants/logging.yaml`; consumed by `src/gigaevo_core/run.py`, `src/foundation/pop_stats.py`, the `memory`/`ideas_tracker` subsystem).
- Process stdout/stderr is redirected by hand in every launch script to `experiments/logs/exp_N_run.log` (e.g. `> experiments/logs/exp_14_run.log 2>&1 &` in `scripts/launch_exp14.sh`), tailed by matching `scripts/watch_exp*.sh` / `scripts/watchdog_exp*.sh` scripts. There is no centralized log aggregation service.

## CI/CD & Deployment

**Hosting:**
- None. This is a long-running local/NFS-hosted research process, launched manually or via `nohup` shell scripts, not a deployed service. No Dockerfile, no docker-compose, no Kubernetes manifests, no PaaS config found anywhere in the repo.
- Source is hosted on GitHub: `origin = https://github.com/yanochka11/evolve_alpha.git` (`.git/config`).

**CI Pipeline:**
- None detected — no `.github/workflows/`, no `.gitlab-ci.yml`, no other CI configuration file exists in the repo.

## Environment Configuration

**Required env vars:**
- `OPENAI_API_KEY` — OpenRouter API key; required by every cloud LLM config (`src/gigaevo_core/config/llm/*.yaml` except `qwen_local.yaml`).
- `ALPHA_PANEL_DIR` — path to the built data panel (defaults to `data/panel`; overridden per-experiment, e.g. to `data/panel_fitness` for exp_13/14).

**Frequently-used optional env vars (all read via `os.environ`/`os.getenv`, no central schema file):**
- LLM/tracing: `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `OPENAI_BASE_URL`, `LLM_BASE_URL`, `BASE_URL`, `LLM_MODEL_1`, `LLM_MODEL_2`, `GIGAEVO_PROMPT_LOG_DIR`.
- Memory subsystem (disabled by default, `memory=none` in all launch scripts inspected): `EVO_MEMORY_CONFIG_PATH`, `EVO_MEMORY_SETTINGS_PATH`, `MEMORY_API_URL`, `MEMORY_USE_API`, `MEMORY_NAMESPACE`, `MEMORY_BANKS_PATH`, `MEMORY_BEST_IDEAS_PATH`, `MEMORY_PROGRAMS_PATH`, `MEMORY_USAGE_UPDATES_PATH`, `MEMORY_GAM_PIPELINE_MODE`.
- Redis targeting (problem-side scripts): `ALPHA_REDIS_PORT`, `ALPHA_REDIS_DB`.
- Alpha-factor problem behavior: `ALPHA_FITNESS_METRIC`, `ALPHA_FITNESS_PARTITION`, `ALPHA_FITNESS_END`, `ALPHA_FITNESS_HALFLIFE`, `ALPHA_BOOK`, `ALPHA_WEIGHTS`, `ALPHA_OVERLAY_SIDE`, `ALPHA_SIGNAL_TAIL`, `ALPHA_TARGET_MODE`, `ALPHA_MARKET_PROVIDER`, `ALPHA_MARKET_CLEAN`, `ALPHA_PARTITION`, `ALPHA_GATE_START`/`ALPHA_GATE_END`, `ALPHA_RAW_DIR`/`ALPHA_RAW_ZIP`, `ALPHA_RUONIA_HAIRCUT`, `ALPHA_BORROW_SPREAD`, `ALPHA_SHORT_CARRY`, `ALPHA_TURNOVER_PENALTY`, `ALPHA_COVERAGE_MIN`, `ALPHA_RET_CAP`, `ALPHA_CLONE_CACHE`/`ALPHA_CLONE_CORR`/`ALPHA_CLONE_SIG_BARS`, `ALPHA_RECENCY_HALFLIFE`, `ALPHA_WARMUP_DATES`, `ALPHA_REF_FFILL`. Full semantics documented in `RUNBOOK.md` / `README.md`.
- A parallel `ALPHA_PAIRS_*` family (`ALPHA_PAIRS_EVAL_MODE`, `ALPHA_PAIRS_PARTITION`, `ALPHA_PAIRS_PARIS_*`, etc.) belongs to a related pairs-trading problem definition, not the current single-stock alpha-factor pipeline described in `README.md`.

**Secrets location:**
- `.env` at repo root (gitignored via `.gitignore`'s `.env` / `.env.*` rules, with a carve-out for a nonexistent `.env.example`). Loaded via `python-dotenv`'s `load_dotenv()` at the top of `src/gigaevo_core/run.py`. Contains `OPENAI_API_KEY` and `ALPHA_PANEL_DIR` in this repo (values not inspected).

## Webhooks & Callbacks

**Incoming:**
- None. No HTTP server, no listener process — the repo is a batch/offline research pipeline (Hydra CLI entry points + shell orchestration), not a service.

**Outgoing:**
- None (no webhook dispatch). All outbound network calls are synchronous request/response: OpenRouter chat-completions calls, MOEX ISS REST fetches, and (when enabled) Langfuse trace export.

---

*Integration audit: 2026-07-17*
