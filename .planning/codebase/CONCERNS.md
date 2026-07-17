# Codebase Concerns

**Analysis Date:** 2026-07-17

Scope: full repository excluding `outputs/`, `backups/`, `data/`, `experiments/`, `__pycache__`,
`.venv`. Findings below are verified against the current source tree (paths/line numbers read
directly) unless explicitly marked "historical" (drawn from operator run-logs/memory and not
re-derivable from static code alone — treat those as point-in-time incident records, not live
bug reports).

## Tech Debt

**MAP-Elites archive displacement can silently drop gate-worthy candidates:**
- Issue: The behavioral archive for `alpha_factors` is bounded to 5×4×3 = 60 cells (dynamic
  +10% expansion on out-of-range values) — see `src/gigaevo_core/config/algorithm/factor_3d.yaml`.
  A single-island run evaluates 1,000+ candidates over 50-100 epochs (exp_11: 1,238 candidates),
  so the large majority of ever-valid candidates are, by construction, eventually evicted from
  their cell when a fitter descendant takes it (`ArchiveStorage.add_elite`,
  `src/gigaevo_core/gigaevo/evolution/storage/archive_storage.py:173-242`). Stage 2 selection
  (`scripts/run_stage2.py:_load_archive`, lines 67-86) only reads the on-disk
  `experiments/exp_N/all_elites/` snapshot produced by `scripts/build_experiment.py` at build
  time — it has no notion of "candidates that were once gate-worthy but are no longer an archive
  occupant." Combined with resume-time state/status-set drift (see Known Bugs below), this
  pattern has repeatedly deleted admitted candidates from view: exp_7 archive collapsed 133→23
  candidates after one resume (2026-07-03, partially fixed — see `build_experiment.py`); a
  previously-admitted seed (`aed26383`) was evicted from the exp_8 MAP-Elites archive by epoch 51
  and vanished from stage2 entirely; exp_10 lost 88 of 189 candidates (189→101) across three
  resumes, taking previously-leading factors (`8f8ce829`, `41a8885c`, `ec58ab9d`) out of
  `status:done` with them (historical, operator memory 2026-07-03/07-09).
- Files: `scripts/run_stage2.py:67-86`, `scripts/build_experiment.py:28-55`,
  `src/gigaevo_core/gigaevo/evolution/storage/archive_storage.py`.
- Impact: Stage-2/3 headline numbers are computed over whatever happens to still be resident in
  the archive at build time, not over the full history of candidates that passed statistical
  gates at some point. This is silent — nothing errors, the pipeline just evaluates a smaller,
  survivorship-biased candidate set. `build_experiment.py:load_done_ids` (lines 42-55) already
  patches one layer (Program `.state` drifting to "discarded" after resume while
  `status:done`/archive membership disagrees), but the deeper gap — no permanent record of
  "was once archive-admissible" independent of current MAP-Elites occupancy — has no
  implementation as of the current `run_stage2.py`.
- Fix approach: Make stage2 candidates = archive snapshot ∪ the original seed pool (all with
  cached fit-partition metrics) ∪ an append-only log of every program that ever passed the
  behavioral gates, keyed by id, written at ingestion time rather than reconstructed from live
  Redis state at build time. This was already proposed in project history as the priority
  backlog item; it is not implemented in the current `_load_archive`.

**`entrypoint_timeout_sec` config key has no effect on the pipeline actually used:**
- Issue: `alpha_factors.yaml` (and its exp13/exp14 equivalents) resolve `pipeline: auto`, which
  Hydra wires to `select_pipeline_builder` (`src/gigaevo_core/gigaevo/config/helpers.py:161-168`).
  That function always constructs `DefaultPipelineBuilder(evolution_context)` with **no**
  `stage_timeout`/`dag_timeout` keyword arguments, so both fall back to the hardcoded defaults in
  `DefaultPipelineBuilder.__init__` (`src/gigaevo_core/gigaevo/entrypoint/default_pipelines.py:159-166`:
  `dag_timeout: float = 3600.0`, `stage_timeout: float = DEFAULT_SIMPLE_STAGE_TIMEOUT` = 2400s,
  from `src/gigaevo_core/gigaevo/entrypoint/constants.py:1`). The `entrypoint_timeout_sec: 120`
  value in `src/gigaevo_core/config/constants/pipeline.yaml:5` is only wired into the *separate*,
  unused `pipeline/custom.yaml` config (which also hardcodes an absolute path to a sibling
  project, `.../alpha_researcher/pairs1`, in its `CallProgramFunction.python_path` — further
  evidence it is not the live path for this repo).
- Files: `src/gigaevo_core/gigaevo/config/helpers.py:161-168`,
  `src/gigaevo_core/gigaevo/entrypoint/default_pipelines.py:159-166`,
  `src/gigaevo_core/gigaevo/entrypoint/constants.py:1`,
  `src/gigaevo_core/config/constants/pipeline.yaml:5`.
- Impact: Every alpha-factor evolution run actually uses the 2400s per-stage / 3600s per-DAG
  ceiling, not a tuned per-problem budget. A pathological candidate can occupy a DAG execution
  slot for up to an hour before being force-killed — consistent with the documented GIL-hang
  incident (see Fragile Areas) where a single candidate stalled an entire run for hours.
- Fix approach: Thread `entrypoint_timeout_sec`/`dag_timeout` from the experiment config through
  `select_pipeline_builder` into `DefaultPipelineBuilder`, or accept the hardcoded values and
  delete the dead `entrypoint_timeout_sec` key to stop implying it is configurable.

**Two large modules ported from the sibling pairs-trading project are dead code for every
evolve_alpha experiment:**
- Issue: `src/foundation/ast_guard.py` (1,707 lines — the single largest source file in the
  repository) implements a 9-rule (numbered up to 14 in the function names — `_rule_1` through
  `_rule_14`, with 8/12 absent, itself a minor internal documentation inconsistency)
  "strategy-code" guard whose rules only make sense for a parameterized, self-tuning pairs
  strategy (`wf.run_walkforward`, `optuna.create_study`, a "parameter-tuning procedure") — concepts
  that do not exist in the stateless `entrypoint(panel) -> factor` contract this repo actually
  uses. It — and the 322-line `src/foundation/causality_preflight.py` — are invoked from
  `src/gigaevo_core/gigaevo/programs/stages/python_executors/execution.py:_alpha_pairs_preexec_error`,
  gated at line 115 by `if not any(path.name == "alpha_pairs_final" for path in self.python_path):
  return None`. `alpha_factors`/`alpha_factors_exp13`/`alpha_factors_exp14` problem dirs never
  produce a `python_path` entry named `alpha_pairs_final`
  (`DefaultPipelineBuilder._contribute_default_nodes`, `default_pipelines.py:196-203`, sets
  `python_path=[problem_dir, problem_dir.parent]`), so this guard is unreachable for every
  experiment this repo actually runs.
- Files: `src/foundation/ast_guard.py`, `src/foundation/causality_preflight.py`,
  `src/gigaevo_core/gigaevo/programs/stages/python_executors/execution.py:102-159`.
- Impact: ~2,000 lines of security-relevant code that look like they are protecting the
  alpha-factor pipeline but are never executed for it. The actual leak/safety defense for
  `alpha_factors` candidates is entirely `ValidateCodeStage(safe_mode=True)` +
  `DANGEROUS_PATTERNS` regex (`src/gigaevo_core/gigaevo/programs/constants.py`) +
  `src/factor_research/leakcheck.py`'s prefix-replay — a future contributor auditing "what
  guards our LLM-generated code" could reasonably but incorrectly point at `ast_guard.py`.
- Fix approach: Either delete/vendor-quarantine the two modules with a clear README note that
  they belong to the `alpha_pairs_final` problem type only, or explicitly decide whether
  `alpha_factors` candidates should also be subject to an AST-level contract guard and wire it in.

**Duplicated, manually-synchronized leak-detection pattern lists:**
- Issue: `src/factor_research/leakcheck.py:19-20` defines `LOOKAHEAD_PATTERNS` with the comment
  "Keep in sync with gigaevo.programs.constants.DANGEROUS_PATTERNS (evolution-time guard).
  Re-declared here so Stage 2 can scan archived factors from runs that predate the guard." No
  test asserts the two lists agree (searched `tests/` for `DANGEROUS_PATTERNS` — no hits).
- Files: `src/factor_research/leakcheck.py:19-46`, `src/gigaevo_core/gigaevo/programs/constants.py`.
- Impact: A new look-ahead pattern added to one list (e.g., during the next leak audit) silently
  fails to protect the other path — evolution-time blocking and stage-2 archival re-scanning can
  drift apart with no signal.
- Fix approach: Add a unit test that imports both constants and asserts pattern-string equality
  (mod the two intentionally-extra partition-escape patterns), or single-source the list.

**`requirements.txt` documents the wrong project, and `requirements.lock.txt` pins a stale,
self-referential commit:**
- Issue: `requirements.txt:1` reads "# Python dependencies for evolve_strategies." — this is the
  `evolve_alpha` repository (`pyproject.toml:2` correctly names the project `evolve-alpha`); the
  file is a copy from the sibling pairs-trading repo. Separately, `requirements.lock.txt:37` pins
  the local `gigaevo` package via `-e git+https://github.com/yanochka11/evolve_alpha.git@9f7e4f8...`
  — i.e. an editable install of *this same repository* frozen at commit `9f7e4f8` (2026-07-02,
  the third commit in the repo's history). The file has not been touched since (`requirements.lock.txt`
  mtime 2026-07-02); every subsequent gigaevo_core fix (orphan-loop repair, `MGET_CHUNK` chunking,
  `ricir`/`martin` fitness support, `WeightedEliteSelector`, etc. — all committed after `9f7e4f8`
  per `git log`) is absent from what this lock file would install.
- Files: `requirements.txt:1`, `requirements.lock.txt:37`, `pyproject.toml:1-8,54-58`
  (the live, correct source: local editable path `src/gigaevo_core`).
- Impact: The file whose stated purpose is exact reproducibility ("точный срез" per README) does
  not reproduce the current pipeline's bug fixes if used to provision a fresh environment.
- Fix approach: Regenerate `requirements.lock.txt` from the current `.venv`, fix the
  `requirements.txt` header, and prefer `pyproject.toml`'s local editable `gigaevo` source over a
  self-referential git pin.

**Deprecated Hydra config left at a discoverable path:**
- Issue: `configs/experiment_factor.yaml` (the only file in `configs/`) is marked "DEPRECATED
  (2026-07-02)" in its own first line — it describes an abandoned 5-minute-bar/`rank_ic`-only
  design and references a `qwen_local` LLM config and `dag_timeout=900`/`max_generations=50`
  values that do not match the live pipeline documented in README/RUNBOOK.
- Files: `configs/experiment_factor.yaml`.
- Impact: Low likelihood but high blast radius if ever accidentally referenced by a new launch
  script (Hydra resolves configs by name, not by directory convention) — a run under this file
  would silently use the old rank_ic scaffold instead of the ТЗ walk-forward pipeline.
- Fix approach: Delete it or move it under `docs/` with a non-Hydra-resolvable extension.

**Funding-convention environment variables are not recorded in the output artifacts they affect:**
- Issue: `ALPHA_RUONIA_HAIRCUT` (`src/factor_portfolio/tz_sim.py:103`, default `"0"`),
  `ALPHA_BORROW_SPREAD` (`tz_sim.py:42`, default `"0.02"`), and `ALPHA_SHORT_CARRY`
  (`tz_sim.py:43`, default `"full"`) switch the simulator between the "ТЗ conservative"
  convention and the "evolve_strategies pair-book" convention (`ALPHA_RUONIA_HAIRCUT=2
  ALPHA_BORROW_SPREAD=0 ALPHA_SHORT_CARRY=none`) — a difference large enough to move exp_11's
  holdout book return from +48.4% to +77.8% (2026-07-10, RUNBOOK.md). `scripts/run_stage3.py`'s
  output dict (`out = {...}`, `scripts/run_stage3.py:443-452`, written to
  `champion/test_metrics.json` / `research_metrics.json` at line ~540-541) records `protocol`,
  `book`, `gates`, `criterion`, `combiner` — but never these three environment variables.
- Files: `src/factor_portfolio/tz_sim.py:42-43,100-103`, `src/factor_portfolio/ls_frictions.py:30-32`,
  `scripts/run_stage3.py:443-452,540-541`.
- Impact: A `test_metrics.json` file cannot be interpreted correctly in isolation — the project
  had to manually create a parallel `champion/conservative_convention/` directory (RUNBOOK.md,
  2026-07-10) specifically because the convention that produced a given card is not recoverable
  from the card itself.
- Fix approach: Stamp `{ruonia_haircut, borrow_spread, short_carry, target_mode, weights_scheme,
  fitness_metric}` (all read from `os.environ` at import time in `tz_sim.py`/`validate.py`) into
  the `out` dict before writing.

**Unexplained root-level artifacts:**
- Issue: `db.sqlite3` and `dummy.db` (both 114,688 bytes, identical SQLite schema/page count) sit
  at the repository root. No `.py`/`.sh` file in the tracked tree references either filename.
- Files: `db.sqlite3`, `dummy.db` (repo root; both gitignored via `.gitignore`).
- Impact: Minor — not committed, but unexplained binary cruft in a research repo root invites
  "is this load-bearing?" hesitation for anyone doing cleanup.
- Fix approach: Delete if confirmed unused; if some now-removed tool created them, note it in
  `.gitignore`'s comment instead of a bare filename.

## Known Bugs

**Redis status-set drift → infinite orphan-discard loop (root-caused and patched, structural
risk remains):**
- Symptoms: `DagScheduler._launch` rediscovers the same "orphaned RUNNING" program id every
  5-10 seconds, logging `"[DagScheduler] orphaned program {} discarded"` for the *same* id
  hundreds of times; all epochs wedge behind phantom in-flight slots with zero progress
  (exp_9, 2026-07-03: 8 ids × 287 cycles; the morning resume of exp_7 hit the same mode).
- Files: `src/gigaevo_core/gigaevo/runner/dag_runner.py:346-368` (orphan detection),
  `src/gigaevo_core/gigaevo/database/state_manager.py:83-100` (the skip-branch that used to leave
  status sets stale), `src/gigaevo_core/gigaevo/database/redis_program_storage.py:355-375`
  (`sync_status_sets`, the fix).
- Trigger: A program's Redis object write (`Program.state`) and its Redis status-set membership
  update are two separate operations, not one transaction. When `set_program_state` is called
  with a state the object already carries, the old code skipped the write entirely — but if the
  status-set update from a *previous* transition had failed to land, the id stayed listed as
  `RUNNING` forever, and every scheduler poll re-treated it as freshly orphaned.
- Workaround/fix: `sync_status_sets(program)` (`redis_program_storage.py:355-375`) is now called
  from the skip-branch (`state_manager.py:94-99`) and forcibly reconciles set membership with the
  object's `state` field, idempotently. Regression-tested only by
  `tests/test_gigaevo_status_set_repair.py`, which is skipped unless a live Redis on `:6391` is
  reachable (`pytestmark = pytest.mark.skipif(not _redis_up(), ...)`, line 36) — it does not run
  in a plain `pytest tests/` invocation without that server.
- Residual risk: This is a targeted patch for one discovered code path. The underlying
  non-atomicity (object write and status-set update as separate Redis calls) is unchanged; any
  new state-transition code path that bypasses `ProgramStateManager.set_program_state` could
  reintroduce the same failure mode.

**`build_experiment.py` archive collapse on resume (patched):**
- Symptoms: Filtering candidates by `Program.state == "done"` alone (instead of also checking
  Redis status-set/archive membership) shrank the on-disk `experiments/exp_7/all_elites/`
  snapshot from 133 to 23 candidates after a `redis.resume=true` restart (2026-07-03) — the same
  class of state/status-set drift as the orphan loop above, hitting a different consumer.
- Files: `scripts/build_experiment.py:42-55` (`load_done_ids`, the fix: unions `status:done`
  set membership with every id present in any `*:archive:reverse` hash, rather than trusting the
  possibly-stale `.state` field alone).
- Fix: Present in current code. No dedicated regression test for this specific function found in
  `tests/`.

**`gigaevo` `FetchMetrics` historically returned metric values as strings (fixed, exp_2 2026-07-02):**
- Symptoms: Numeric sort/format operations in `build_experiment.py`/stage2/stage3 crashed or
  silently lexicographically-sorted candidates (e.g. `"9.2" < "10.1"` as strings).
- Files: Not reproducible in current `FetchMetrics` (fixed upstream in `gigaevo_core`); flagged
  here because no test in `tests/` specifically pins "metric values deserialize as floats,"
  so a regression in a future `gigaevo_core` change would not be caught automatically.

**`redis.resume=true` writes evolution-loop logs to the *first* run's Hydra output directory:**
- Symptoms: After a resume, `experiments/logs/exp_N_run.log` (the file every watcher/watchdog
  tails) can stop receiving new lines even though the process is alive and epochs are
  progressing — output continues going to `outputs/<original-timestamp>/...` from the initial
  launch. This produced at least one false "hang" diagnosis (historical, 2026-07-03).
- Files: `scripts/watchdog_exp78.sh`, `scripts/watchdog_exp910.sh` (staleness heuristics keyed
  on `run.log` mtime / last `"epoch=N done"` line).
- Fix approach: Point Hydra's `hydra.run.dir` at a fixed, resume-stable path, or have watchers
  check the Hydra log instead of (or in addition to) the `run.log` redirect target.

## Security Considerations

**Secrets handling is correctly externalized:**
- `.env` (repo root, 468 bytes) holds `OPENAI_API_KEY` (an OpenRouter key) per README/RUNBOOK;
  it is excluded via `.gitignore` (`.env`, `.env.*`, with an explicit `!.env.example` carve-out
  that has no corresponding tracked example file). A repo-wide grep for `sk-or-` literals and
  `OPENAI_API_KEY\s*=` assignments in tracked `.py`/`.sh`/`.yaml` files found only
  `os.environ.get(...)`/comment usages — no hardcoded keys in source. Existence noted only; not
  read.

**Single shared API key funds multiple unattended concurrent experiments with no balance
monitoring:**
- Issue: `exp_11`/`exp_12`/`exp_13`/`exp_14` (and earlier `exp_9`/`exp_10`) all draw on the same
  `OPENAI_API_KEY` from unattended, hours-long background runs (`nohup ... &` in every
  `scripts/launch_exp*.sh`). Balance exhaustion (HTTP 402 from OpenRouter) does not stop a run
  cleanly — it degrades to epochs completing with `mutants=0` (silent throughput loss, not a
  crash), and has recurred across at least three separate experiment series (exp30-32,
  exp_9/exp_10 on 2026-07-03, exp_11/exp_12 on 2026-07-09 per operator memory).
- Files: `scripts/launch_exp11.sh`, `scripts/launch_exp12.sh`, `scripts/launch_exp13.sh`,
  `scripts/launch_exp14.sh` (no balance check anywhere in the launch/watchdog chain).
- Impact: Multi-hour compute budgets can silently run near-idle; detection is manual
  `grep "Error code: 402"` on logs.
- Fix approach: Add an OpenRouter balance check to the watchdog loop (`scripts/watchdog_exp78.sh`
  pattern) that pages/logs loudly and optionally pauses the run below a threshold.

**LLM-generated code execution security rests on a regex blacklist plus subprocess isolation,
not a real sandbox boundary:**
- Issue: For the `alpha_factors` problem, the only pre-execution defense is
  `ValidateCodeStage(safe_mode=True)` matching `DANGEROUS_PATTERNS`
  (`src/gigaevo_core/gigaevo/programs/constants.py`) plus `MAX_MEMORY_MB`/timeout caps in the
  subprocess executor (`src/gigaevo_core/gigaevo/programs/stages/python_executors/wrapper.py`).
  As documented above, the AST-level contract guard (`foundation/ast_guard.py`) that exists in
  this codebase does not apply to this problem type. Regex-pattern matching is inherently
  incomplete (acknowledged in-repo: `leakcheck.py`'s prefix-replay exists specifically because
  "full-history normalization... no regex can see").
- Files: `src/gigaevo_core/gigaevo/programs/constants.py`,
  `src/gigaevo_core/gigaevo/programs/stages/validation.py` (ValidateCodeStage caller).
- Impact: Reasonable for a single-tenant research pod running LLM-authored code from a
  controlled set of models, but there is no OS-level sandbox (no seccomp/container/user-namespace
  isolation evident) — a sufficiently adversarial or malformed LLM completion is bounded by
  regex coverage, memory/time limits, and subprocess isolation, not by an unbypassable boundary.

## Performance Bottlenecks

**Redis RDB-on-NFS size has already exceeded the threshold that caused a production crash:**
- Problem: `.redis_runtime2/alpha2.rdb` (the currently-active experiment database, port 6391,
  backing exp_11 through exp_14) is **44,515,185,073 bytes (~41.5 GiB)** as of its last save
  (2026-07-14). On 2026-07-03, a *smaller* dataset (12.4 GiB RDB, RSS grown to 37.9 GiB under a
  more frequent save cadence) caused Redis to die mid-`fork()` while writing a periodic snapshot
  — the pod's cgroup memory accounting (`memory.events max=37k`) could not accommodate the
  fork's copy-on-write overhead plus NFS page-cache pressure from the dump write. Cascading
  effect at the time: one evolution process died within a minute of the Redis crash and its
  `postrun` triggered a premature holdout unlock on a 48-epoch archive
  (`experiments/logs/exp_8_postrun.premature-0451.log`); the other process hung for 4.4 hours in
  an unbounded Redis-retry loop rather than dying.
- Files: `.redis_runtime2/redis.conf` (`save 1800 1`, the post-incident relaxed policy —
  unchanged since, despite the dataset more than tripling in size). `.redis_runtime/alpha.rdb`
  (14.05 GiB) additionally still sits on NFS, untouched since 2026-07-03, from the abandoned
  exp_7/exp_8 run — no cleanup routine reclaims it.
- Cause: Fork-based RDB snapshotting is memory-proportional to dataset size at save time;
  `maxmemory-policy noeviction` (both conf files) means Redis will not shed data under pressure,
  it will simply run out of memory and die. Program payloads driving dataset size average
  multiple megabytes each (per-program `stage_results` JSON blobs — the same field implicated in
  the historical `MGET_CHUNK` incident below).
- Improvement path: Lower the save frequency further or move to `appendonly` with periodic
  `BGREWRITEAOF` at controlled times; prune/compact `DISCARDED`-state program blobs instead of
  retaining every candidate's full payload indefinitely; delete the abandoned
  `.redis_runtime/alpha.rdb`; monitor RDB size against a hard ceiling before it repeats the
  2026-07-03 incident at a larger scale. NFS itself is at 89% utilization
  (`df -h`: 36T used / 40T total, 4.5T free) at the mount shared by this workspace.

**Concurrency knobs are sized against the host's full CPU count, not the pod's actual cgroup
quota:**
- Problem: `src/gigaevo_core/gigaevo/runner/dag_runner.py:134-139` warns only when
  `max_concurrent_dags > 4 * os.cpu_count()`; `python_executors/wrapper.py:134` sizes the
  subprocess `WorkerPool` at `(os.cpu_count() or 4) * 2` (capped at 32,
  `_MAX_POOL_WORKERS = 32`). `os.cpu_count()` reports the host's total logical CPUs, not a
  cgroup `cpu.max` quota — so on a pod with a fraction of the host's cores reserved, both of
  these sizing heuristics silently over-provision.
- Files: `src/gigaevo_core/gigaevo/runner/dag_runner.py:134-139`,
  `src/gigaevo_core/gigaevo/programs/stages/python_executors/wrapper.py:121-136`.
- Evidence this bites in practice: every launch/resume script in `scripts/` manually
  hand-tunes `max_concurrent_dags`/`engine_config.max_in_flight` per pod (`=8` in
  `scripts/resume_exp78.sh` for a quota-limited pod vs. `=20` in `scripts/launch_exp11.sh`
  through `scripts/launch_exp14.sh` for a fully-owned host) and forces single-threaded BLAS
  (`OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1`, present in
  every `launch_exp*.sh`) — none of this is derived automatically from the environment.
- Improvement path: Read `/sys/fs/cgroup/cpu.max` (or `cpu.cfs_quota_us`/`cpu.cfs_period_us` on
  cgroup v1) when present and use it in place of `os.cpu_count()` for both the scheduler warning
  threshold and the worker-pool sizing default; at minimum, log the detected quota at startup so
  a mis-sized run is diagnosable from the log rather than from timeout symptoms.

**Unbounded, un-rotated run logs accumulate on NFS:**
- Problem: `experiments/logs/exp_9_run.log` is 230,852,782 bytes (~230 MB) uncompressed;
  `exp_7_run.log` 93 MB, `exp_8_run.log` 57 MB, `exp_4_run.log.gz` 39 MB even compressed. Only a
  few older logs have been manually `gzip`'d after the fact; no rotation is wired into any
  `launch_exp*.sh`.
- Files: `experiments/logs/` (all `exp_N_run.log`), `scripts/launch_exp*.sh` (no rotation).
- Improvement path: Pipe through `logrotate`-style truncation or a rotating file handler, or at
  minimum reduce log verbosity for the high-frequency per-candidate DEBUG lines that dominate
  size on long runs.

## Fragile Areas

**Fitness-metric scale relative to MAP-Elites' strict-improvement comparator can silently starve
archive growth:**
- Files: `src/alpha_factors/validate.py:405-416` (comment block + `FITNESS_METRIC` branch).
- Why fragile: MAP-Elites cell acceptance uses a strict `>` comparison; the LLM-facing
  `significant_change` marker in `metrics.yaml` is presentation-only and is "never read" by the
  archive acceptance logic (per the in-code comment). The first `rank_ic`-fitness run (exp_4)
  produced "8750 orphaned mutations by generation 5" because raw daily RankIC values (~0.01-0.04)
  were fine-grained enough that meaningful improvements were swamped by evaluation noise at the
  comparator's resolution — the archive stalled while LLM budget kept burning. The fix
  (rescale `rank_ic` ×100) was applied ad hoc for that one metric; each new `ALPHA_FITNESS_METRIC`
  value added since (`ricir`, `martin`) has required its own by-hand scale/penalty tuning
  (`validate.py:412-416`) with no general safeguard against repeating the exp_4 failure mode.
- Safe modification: Before shipping a new fitness metric, run a smoke check that a meaningful
  population of seed-derived mutants actually clears the archive's improvement threshold (a
  pre-flight script pattern already exists for other purposes —
  `scripts/preflight_martin_fitness.py`, `scripts/preflight_recency_span.py` — but there is no
  standing "does this metric's scale support MAP-Elites acceptance" check).

**`ALPHA_FITNESS_METRIC=calmar` remains the silent default despite being the
empirically-worst-performing choice on record:**
- Files: `src/alpha_factors/validate.py:42`, `src/alpha_factors_exp13/validate.py:42`,
  `src/alpha_factors_exp14/validate.py:42` (`os.environ.get("ALPHA_FITNESS_METRIC", "calmar")`
  in all three problem dirs).
- Why fragile: Calmar-as-fitness degeneration toward a quasi-cash, micro-drawdown optimum is
  documented repeatedly and explicitly in this project's own record — exp_7 (calmar + long-short
  top-K) failed pool PBO at both observed snapshots (0.751, then 0.505) while the
  net_pnl/signal-weight A/B arm (exp_8) passed; exp_9 diagnostics found fit→V1 Calmar transfer
  literally negative (rho -0.06) with the top fitness decile mapping to the *worst* V1 IC; and
  `docs/factor_evolution_fitness_benchmarks.md` names this pattern directly ("вырождение
  Calmar-фитнеса в микро-DD квази-кэш") while surveying 19 external papers, none of which use a
  full walk-forward trading-metric fitness for evolution at all. The project's own trajectory
  (`rank_ic` → `net_pnl` → `ricir` → `martin`) is a direct consequence of moving away from Calmar.
  Yet a fresh invocation that forgets to set `ALPHA_FITNESS_METRIC` gets Calmar silently.
- Safe modification: Change the code default away from `"calmar"` (e.g. to `"ricir"`, the current
  best-documented choice), or fail loudly if the env var is unset rather than defaulting.

**Stage-2 Table-4 gate thresholds are internally inconsistent on daily MOEX data by the
methodology's own admission:**
- Files: `src/factor_research/pool.py:719-722` (docstring), `pool.py:600-649`
  (`fit_consistency_gate`, `cross_span_ic_stability` — the deviation-#10 partial mitigation).
- Why fragile: ADF (tests mean-reversion of factor *levels*) and the rank-autocorrelation gate
  (requires *persistent*, sticky rankings, ≥0.8) actively contradict each other on ~1000-bar
  windows — a genuinely slow, persistent factor looks like a unit-root failure to ADF precisely
  because it is persistent. The project resolved this by demoting ADF to a diagnostic column
  (documented, pre-registered deviation from the source report), but it means the literal
  Table-4 thresholds as published cannot simultaneously gate any realistic slow factor — a
  structural tension in the statistical-selection design, not a one-off bug.

**Trainable combiners are raced every run despite consistently losing to the simplest formulaic
blend at current library sizes:**
- Files: `scripts/run_stage3.py` (`combiner_comparison` block, written to every
  `research_metrics.json`/`test_metrics.json`), `src/factor_portfolio/combiner.py`.
- Why fragile: exp_1 (`ic_blend` 0.955 vs. `lightgbm` 0.70 vs. `ridge` 0.37), exp_3 (ridge won
  the margin race on V2 but failed the V1-consistency check and was rejected in favor of
  `ic_blend`), and the exp_11/12 combiner comparison (RUNBOOK.md 2026-07-10: "обучаемые
  проигрывают формулам ICIR на библиотеках из 6-10 факторов") all show the same pattern — with
  4-21 admitted factors, ridge/ElasticNet/LightGBM/LambdaRank overfit the training regime
  (documented worst case: LightGBM on a 4-factor library scored TEST Sharpe -0.83). The full
  ladder (`ic_blend`, rolling-ICIR, ridge ×3 alphas, ElasticNet ×2, LightGBM ×3 configs,
  LambdaRank — 11 combinations, `run_stage3.py` `COMBINER_GRID`) is still raced on every run.
- Safe modification: This is by design a defensive default (never silently pick an overfit
  combiner), so the current "race everything, default to the margin-tested winner" behavior is
  reasonable; flagged here because the trainable arms add real wall-clock cost for an outcome
  that has not once (as of the latest documented run) actually changed the champion.

**GIL/event-loop stall can defeat `dag_timeout` entirely (historical, 2026-07-03, no code-level
fix on record):**
- What happens: A single candidate's computation pegged the evolution process's main thread at
  100% of one core while child worker processes sat idle; `run.log` kept a fresh mtime (writes
  continued) but stopped emitting `"epoch=N done"` lines, and `dag_timeout` did not fire because
  the scheduler's own `asyncio` loop was starved by the same hold.
- Why it's wrong here: Recovery is entirely manual and order-sensitive (documented procedure:
  kill `postrun_exp_N` first — otherwise it auto-triggers stage2/3, including a possible holdout
  unlock, on the dying process's exit — then the watcher, then `kill -9` the evolution process
  and its children, delete the `<prefix>:__instance_lock__` key, restart with
  `redis.resume=true`). None of this is encoded as an automatic recovery path; it lives only as
  operator knowledge plus general-purpose watchdogs (`scripts/watchdog_exp78.sh`,
  `scripts/resume_exp9_10.sh`) that detect the *symptom* (epoch-timestamp staleness) but do not
  address the *cause*.
- Do this instead: If the true root cause is validate.py performing CPU-bound work
  synchronously in the same process/thread as the scheduler's event loop (rather than fully
  isolated in the `WorkerPool` subprocess model), moving that work fully off the main event
  loop thread would let `dag_timeout` pre-empt it; this has not been re-verified against the
  current execution path as part of this audit.

**`task_description.txt` is cached at process start; a mid-run resume silently changes it:**
- Files: prompt fetching via `FixedDirPromptFetcher` (`/prompt_fetcher: fixed` in every
  experiment config), `src/alpha_factors/task_description.txt` and its exp13/exp14 counterparts.
- Why fragile: Editing `task_description.txt` while an evolution process is running has no
  effect on that process (the fetcher caches the file once at startup) — but a
  `redis.resume=true` restart re-reads it from disk, so if the file was edited between the
  original launch and a later crash/resume, the "same experiment" silently runs under different
  mutation-prompt conditions for its remaining epochs. This was an explicit, logged caveat when
  deviation-#10 gates were added mid-run to exp_7/exp_8 (2026-07-03).
- Safe modification: Treat any `task_description.txt` edit as implicitly requiring a fresh
  experiment (new Redis db / experiment name) unless the prompt change is intentionally meant to
  apply retroactively to an in-progress run; consider snapshotting the prompt actually used per
  epoch into the experiment's Redis metadata for auditability.

**Large, high-blast-radius single files:**
- `src/foundation/ast_guard.py` — 1,707 lines (see Tech Debt: dead for this repo's own
  experiments, but still the largest file and a maintenance trap if ever revived).
- `src/factor_research/pool.py` — 826 lines; this single module implements every Stage-2
  statistical gate (Newey-West t-stats, DSR, ADF, autocorrelation, PBO/CSCV, the deviation-#10
  cross-span consistency gates, style-overlap). Every published headline admitted-factor count
  passes through this one file — a defect here silently changes every experiment's results.
- `scripts/diagnose_experiment.py` — 693 lines, the diagnostic/decomposition tooling built for
  the exp_9 holdout post-mortem (2026-07-09); not covered by the `tests/` suite (no
  `test_diagnose_experiment*.py` found).
- `src/foundation/walkforward.py` — 566 lines; a second, pairs-oriented walk-forward harness
  distinct from `src/foundation/tz_walkforward.py` (202 lines, the one actually used by
  `alpha_factors`) — the near-identical naming (`walkforward.py` vs. `tz_walkforward.py`) is
  itself a source of navigation risk for anyone grepping the codebase.

## Scaling Limits

**Bounded MAP-Elites archive vs. high candidate throughput:**
- Current capacity: 60 cells (`factor_3d.yaml`, 5×4×3, +10% dynamic expansion) hold the entire
  behavioral diversity of a run; single-island, single Redis instance, single evolution process
  per experiment (`max_concurrent_dags=20` typical, `engine_config.max_in_flight=20`).
- Limit: See "MAP-Elites archive displacement" above — throughput (1,000+ candidates/run) is
  roughly 15-20x the archive's cell count, so most valid candidates are transient by design and
  must be captured by stage2 at the right moment or lost.
- Scaling path: Multi-island configuration exists in the engine (`multi_island.py`,
  `migration_bus`) but is disabled for `alpha_factors` (`migration_bus: disabled` in every
  experiment config read); enabling it plus widening the behavioral axes would reduce forced
  eviction, at the cost of more Redis memory (see Performance Bottlenecks — RDB size is already
  near its documented crash threshold).

**Small trading universe (49-60 MOEX names) versus the literature's typical benchmark scale:**
- Current capacity: `data/1_day_ticker_data.zip` covers 49 MOEX names; the report's own target
  was ~50 (`RESULTS.md`: "universe is 49 names versus the report's interim 18 (the report itself
  plans 50)"). `docs/factor_evolution_fitness_benchmarks.md` notes external benchmarks
  (CSI300/CSI500/S&P500) run 300-1000+ names.
- Limit: With `top_k <= 30` (`src/factor_portfolio/tz_sim.py:54`) and a ≤20%-per-name cap, the
  long leg alone can be 1-2 names away from the entire liquid universe in a long-short book,
  compressing genuine cross-sectional diversification.
- Scaling path: No universe-expansion work is in progress per the current codebase (confirmed
  absence of any additional data-source wiring beyond `scripts/fetch_ohlcv.py`/
  `fetch_market_indices.py` against MOEX ISS).

## Dependencies at Risk

**`gigaevo` (the evolution engine) is consumed two different ways with no single source of
truth:**
- Risk: `pyproject.toml:54-58` declares it as a local editable path (`src/gigaevo_core`);
  `requirements.lock.txt:37` declares it as an editable git+https checkout of *this repository*
  at a specific old commit. Both files are present and neither is marked as the canonical one.
- Impact: Depending on which file someone provisions from, they get either the live local code
  or a frozen 2026-07-02 snapshot missing every fix made since (see Tech Debt above).
- Migration plan: Standardize on the local editable path (`pyproject.toml`'s approach, which
  matches how every experiment is actually run per RUNBOOK.md) and regenerate
  `requirements.lock.txt` to match, or drop the lock file if `uv`/`pyproject.toml` is the
  intended reproducibility mechanism going forward.

**Python pinned to an exact minor version with a narrow window:**
- Risk: `pyproject.toml:6` requires `>=3.12,<3.13` and `.python-version` pins `3.12` exactly.
  Reasonable for reproducibility, but means the `.venv` cannot be rebuilt against a newer
  Python without an explicit, deliberate version-range change plus a full dependency
  re-resolution (`uv` lock).

## Missing Critical Features

**No CI/automated test execution:**
- Problem: No `.github/workflows/`, `.gitlab-ci.yml`, or equivalent found anywhere in the repo.
  The 215-test suite (`PYTHONPATH=src .venv/bin/python -m pytest tests/`, confirmed collecting
  cleanly with the documented `PYTHONPATH=src` invocation) only runs when a human remembers to
  run it locally before/after a change to `src/gigaevo_core`, `src/factor_portfolio`,
  `src/factor_research`, or `src/foundation` — all of which are shared across every running and
  future experiment.
- Blocks: Regression protection for exactly the class of subtle, hard-to-notice bugs documented
  throughout this file (status-set drift, archive displacement, dead config keys).

**No automated Redis/NFS artifact lifecycle management:**
- Problem: Nothing in `scripts/` deletes stale experiment Redis databases, RDB snapshots, or
  `experiments/logs/*.log` files once an experiment is abandoned or superseded. The 14 GiB
  `.redis_runtime/alpha.rdb` from the dead exp_7/exp_8 run (2026-07-03) is still present on NFS
  as of this analysis (2026-07-17), 14 days after those experiments were replaced by exp_9/exp_10.
- Blocks: NFS capacity planning (currently 89% utilized workspace-wide) and makes "which Redis db
  is actually live" a matter of checking process lists / recent memory notes rather than
  something the repository state makes obvious.

## Test Coverage Gaps

**Operational failure modes have essentially no automated regression coverage:**
- What's not tested: Of the incident classes documented above — orphan-discard loops,
  MAP-Elites archive displacement, the RDB-fork-crash/cascading-premature-holdout sequence,
  GIL/event-loop stalls defeating `dag_timeout`, `task_description` cache invalidation on
  resume, the dead `entrypoint_timeout_sec` config path, and the funding-convention provenance
  gap — only the first has any test at all
  (`tests/test_gigaevo_status_set_repair.py`), and that test is skipped whenever a live Redis on
  port `:6391` is not reachable (`pytestmark = pytest.mark.skipif(not _redis_up(), ...)`, so it
  does not run in a default `pytest tests/` invocation without extra setup).
- Files: `tests/test_gigaevo_status_set_repair.py:36`; absence confirmed by grep across
  `tests/*.py` for `DANGEROUS_PATTERNS`, `entrypoint_timeout_sec`, `ALPHA_RUONIA_HAIRCUT`,
  `all_elites`, `sync_status_sets` (only the status-set-repair test references the underlying
  fix directly).
- Risk: These are exactly the failure modes that have historically cost multi-hour to
  multi-day delays (redis crashes, orphan loops, lost candidates) — the fixes that exist today
  are one bad refactor away from silently regressing.
- Priority: High for archive-displacement and status-set-drift coverage (both have already
  recurred 2-3 times each per operator run-logs); Medium for the dead-config and
  funding-convention-provenance gaps (lower recurrence risk, but zero cost to add an assertion).

---

*Concerns audit: 2026-07-17*
