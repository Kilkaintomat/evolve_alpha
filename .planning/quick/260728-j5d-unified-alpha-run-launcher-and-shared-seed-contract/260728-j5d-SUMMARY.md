---
phase: quick/260728-j5d
plan: 01
status: complete
subsystem: run-orchestration
tags: [contract-builder, seed-pools, launcher, postrun, tmux, holdout-lock, openrouter, walk-forward]

# Dependency graph
requires:
  - path: src/alpha_factors/
    provides: the single source contract (validate.py with the tk branch, context.py, helper.py, metrics.yaml, task_description.txt)
  - path: src/seed_pools/
    provides: the five seed pools (alpha101 101, alpha158 158, alpha191 191, alpha_150 150, alpha_448 448) and ops.py
  - path: scripts/make_tk_problems.py
    provides: the snapshot-building logic this generalizes (HELPER_EXT, HELPERS line, TK_METRIC_SPECS, BOOK_TEXT, the two regexes)
  - path: scripts/postrun_auto_171819.sh
    provides: the six-stage post-run chain and its threshold comments
provides:
  - "scripts/build_run_contract.py: build_contract(fitness, pool, out, src, ulcer_lambda) assembles a problem directory and returns its manifest"
  - "scripts/postrun_alpha.sh: the post-run chain for one experiment id, holdout closed by default"
  - "scripts/run_alpha.sh: one command from contract to plots, inside its own detached tmux session"
  - "src/gigaevo_core/config/llm/openrouter.yaml: any OpenRouter model id through ALPHA_LLM_MODEL"
  - "tests/test_run_contract.py: 33 tests over assembly, drift detection, idempotency and the helper re-export"
affects: [every future evolution run, the offline stage-2/stage-3 helper resolution, the 2024+ holdout lock]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Contract built at launch instead of snapshotted: src/alpha_factors stays the only source, copies are sha256-verified, anchors are asserted by name"
    - "Seeds by relative symlink, never copied: one pool directory, no per-experiment duplicate"
    - "Argument validation before the tmux re-exec, so a bad flag fails in the user's terminal rather than inside a detached session"

key-files:
  created:
    - scripts/build_run_contract.py
    - tests/test_run_contract.py
    - src/gigaevo_core/config/llm/openrouter.yaml
    - scripts/postrun_alpha.sh
    - scripts/run_alpha.sh
  modified:
    - .gitignore

key-decisions:
  - "The builder copies validate.py unchanged and only asserts the tk branch is present: the branch was ported into src/alpha_factors on 2026-07-23, so no source patching is needed"
  - "COMMON_ENV in postrun_alpha.sh is a bash array, not a word-split string: the contract path reaches env as one quoted token"
  - "The post-run idempotency marker depends on the holdout mode: fig_growth_compare_val.pdf when the holdout is closed, fig_growth_compare_test.pdf when --open-holdout was passed. The copied check keyed only on the test pdf, which the default mode never produces"
  - "A pool without index.json (alpha_150) falls back to the directory listing instead of failing the build"
  - "The builder refuses to wipe a non-empty --out that has no BUILD_INFO.json, and refuses the source, src/ and the repo root outright: the wipe is an rmtree"
  - "--dry-run in run_alpha.sh warns about an existing experiments/exp_<N> instead of aborting; the real run aborts"

patterns-established:
  - "A prose table keyed by validate.py's _VALID_FITNESS, checked for drift in both directions at build time and pinned by a unit test"

requirements-completed: [QUICK-260728-j5d]

# Metrics
duration: ~30min
completed: 2026-07-28
---

# Quick 260728-j5d: Unified alpha run launcher and shared seed contract Summary

**One command (`scripts/run_alpha.sh`) now builds the run contract from `src/alpha_factors` plus a seed pool, starts a dedicated Redis, runs the evolution in its own tmux session and chains the six post-run stages; the built `helper.py` re-exports the 18 pool operators, which is the import that failed 212-259 times per run on exp_17/18/19.**

## Performance

- 3 tasks, 5 commits (3 per task, 1 follow-up fix, 1 metadata), 6 files (5 created, 1 modified), about 30 minutes.
- Test suite: 514 passed / 2 skipped before, 547 passed / 2 skipped after (+33), 33.1 s.

## What Was Built

### Task 1: the contract builder (commit 6629388)

`scripts/build_run_contract.py`. `build_contract(fitness=, pool=, out=, src=, ulcer_lambda=)`
returns the manifest; `main()` is an argparse wrapper. Ten steps, each failing with the
anchor name on drift:

1. `_VALID_FITNESS` parsed out of `<src>/validate.py` (regex plus `ast.literal_eval`), then
   both prose tables checked against it in both directions.
2. Seed pool read from `index.json` (`count` versus `len(files)`, every file present), with a
   directory-listing fallback for `alpha_150`, which ships no index.
3. `--out` wiped (`rmtree` for a directory, `unlink` for a symlink), then recreated.
4. `initial_programs` created as a relative symlink into `src/seed_pools/<pool>`.
5. `context.py` and `validate.py` copied and sha256-compared against the source; for a `tk_*`
   fitness the copy must also contain `TK_MODE`, `_tk_card_from_wf` and
   `FITNESS_METRIC == "tk_martin"`.
6. `helper.py` = source helper plus the `HELPER_EXT` re-export block; `helper.py` and
   `validate.py` are `py_compile`d.
7. `seed_pools/ops.py` copied, `seed_pools/__init__.py` written.
8. `task_description.txt`: FITNESS body replaced from `FITNESS_TEXT[fitness]`, HELPERS line
   extended with the pool operators, a two-line pool note inserted after the title.
9. `metrics.yaml`: fitness description replaced from `METRICS_FIT[fitness]`, the four tk specs
   appended for a `tk_*` fitness.
10. `BUILD_INFO.json` with the fitness, pool, seed count, lambda, source path and four sha256s.

`FITNESS_TEXT` and `METRICS_FIT` carry all nine `_VALID_FITNESS` keys. Production prose was
lifted verbatim where it exists: `ricir` from `src/alpha_factors/task_description.txt` (so
`--fitness ricir` round-trips byte for byte), `rank_ic` from `src/alpha_factors_exp19`,
`tk_pnl_ulcer` from `src/alpha_factors_exp17` with `12.4` turned into a `{lam}` slot,
`tk_martin` from `make_tk_problems.py`. The five walk-forward metrics (calmar, sharpe,
net_pnl, sortino, martin) were written from what `validate.py` computes, with the numbers
taken from the code: 70/30/30 windows, 3 bp per side (`tz_sim.COMMISSION`), 20% per-name cap,
dividends x0.87, and for martin the 126-bar blocks, half-life 2 blocks, dispersion 0.5,
turnover 0.005.

`tests/test_run_contract.py`, 33 tests in five classes: the ricir identity, the nine-fitness
build sweep, the symlink and no-copy property, the sha256 equality, the helper import (all 18
pool operators plus RANK and TS_MEAN, with `sys.modules` popped so `tests/test_seed_pools.py`'s
collection-time `sys.path` insert cannot shadow the built copies), the tk metric specs, the
lambda substitution, the rebuild wipe, and five drift cases.

### Task 2: model-from-env config and the post-run chain (commit 090ddcc)

`src/gigaevo_core/config/llm/openrouter.yaml` is `gemini31_flash_lite.yaml` with
`model: ${oc.env:ALPHA_LLM_MODEL}` and no default, so an unset variable raises at compose
time. It is the only file this plan adds under `src/gigaevo_core/`.

`scripts/postrun_alpha.sh` is `postrun_auto_171819.sh` for one experiment id:
`--exp`, `--fitness`, `--redis-port`, `--contract-dir` required, `--run-log`,
`--open-holdout`, `--dry-run` optional, unknown flags rejected with the usage block and
exit 2. The six stages keep their order and their threshold comments (ALPHA_MAX_MDD=0.40,
research_relaxed, the leak-clean fallback). Dropped: `port_of`/`fit_of`,
`engine_alive`/`wait_done`, the `for n in 17 18 19` loop and the A/B/C chart.

The holdout is closed by default: `run_stage3 --skip-holdout`, `plot_growth_selected` without
`--include-holdout`, and neither `ALPHA_HOLDOUT_OK` nor `ALPHA_PARTITION` set, so
`holdout_lock.sanction_holdout_open` cannot fire. `--open-holdout` adds all three.

### Task 3: the single command (commit 0643f6f)

`scripts/run_alpha.sh` validates every argument, then creates `tmux new-session -d -s
alpha_<name>` and re-runs itself inside with `ALPHA_RUN_IN_TMUX=1`, teeing to
`experiments/logs/<name>_launch.log`. Inside: preflight, contract build, Redis on the first
free port in 6400..6499 (`connect_ex` probe that also skips ports written into another
`.redis_runtime_*/redis.conf`), `run.py` in the background with `wait "$PID"`, then
`postrun_alpha.sh`. The evolution exit status is logged and the post-run chain runs anyway; the
script's own exit status carries the failure.

Guards: `--name` must match `^(exp)?[0-9]+$`, `--fitness` is checked against `_VALID_FITNESS`
read out of `validate.py` so the launcher and the builder cannot disagree, `--seeds` must be a
directory under `src/seed_pools/`, the numeric flags must be positive integers, `--model`
travels only as `ALPHA_LLM_MODEL`, `--wf-*` require `--walkforward`, and a lookback of 30 or
less is rejected naming `VAL_LEN=30`. `--dags` defaults to `nproc / 4` (14 on this 56-core
host). `.gitignore` gained `src/alpha_factors_run/`.

## Verification

All output below is real, produced in this session.

**Test suite** (`PYTHONPATH=src .venv/bin/python -m pytest tests/ -q`):

```
547 passed, 2 skipped, 57 warnings in 33.09s
```

Baseline before the change was 514 passed / 2 skipped, so the 33 new tests are the whole delta
and nothing regressed. `tests/test_run_contract.py -x -q` alone: `33 passed in 0.84s`.

**Syntax**: `bash -n scripts/run_alpha.sh scripts/postrun_alpha.sh` prints nothing.

**openrouter.yaml**:

```
openrouter.yaml resolves ALPHA_LLM_MODEL
unset ALPHA_LLM_MODEL fails loudly: InterpolationResolutionError
```

**postrun_alpha.sh dry run**: default mode emits
`scripts/run_stage3.py --exp 99 ... --skip-holdout` and `plot_growth_selected.py` with no
`--include-holdout` and no `ALPHA_HOLDOUT_OK`; `--open-holdout` emits
`ALPHA_HOLDOUT_OK=1 ALPHA_PARTITION=test ... --include-holdout` and no `--skip-holdout`. A dry
run against an unused id created nothing: no `experiments/exp_9999`, no
`experiments/logs/postrun_9999.log`. Argument errors exit 2 (`unknown flag exit=2`,
`missing --exp exit=2`, `--exp: нужно целое, получено 'abc'`).

**run_alpha.sh --help** (exact text):

```
scripts/run_alpha.sh --name <expN|N> --model <vendor/model> --epochs <N>
                     --candidates <N> --parallel <N> --fitness <metric>
                     [--seeds <pool>] [--dags <N>]
                     [--walkforward [--wf-lookback <N>] [--wf-test <N>]]
                     [--open-holdout] [--resume] [--dry-run] [--help]

  --name expN|N     номер прогона; стадии постран-цепочки принимают --exp <int>, поэтому
                    имя обязано быть числом (папка experiments/exp_<N>)
  --model id        любой OpenRouter model id; уходит в ALPHA_LLM_MODEL (llm=openrouter)
  --epochs N        max_generations
  --candidates N    max_mutations_per_generation
  --parallel N      engine_config.max_in_flight
  --fitness metric  фитнес прогона (набор берётся из src/alpha_factors/validate.py)
  --seeds pool      пул семян под src/seed_pools (по умолчанию alpha_448)
  --dags N          max_concurrent_dags (по умолчанию nproc/4)
  --walkforward     переопределить геометрию walk-forward (иначе дефолты 100/30/30)
  --wf-lookback N   окно обучения+валидации, строго больше 30 (VAL_LEN=30)
  --wf-test N       длина форвард-блока; шаг STEP берётся равным ему
  --open-holdout    вскрыть выборку 2024+ (ОДИН раз на номер эксперимента)
  --resume          продолжить прогон: тот же redis и тот же номер эксперимента
  --dry-run         напечатать план и выйти, ничего не запуская
```

**run_alpha.sh dry run** prints the resolved arguments, the contract build command, the port
it would take (6400), the full `run.py` argv including `llm=openrouter` and
`problem.dir=/home/kulichenko/trading/evolve_alpha/src/alpha_factors_run/exp99`, and the
`postrun_alpha.sh` argv. Guards:

```
FATAL: ALPHA_WF_LOOKBACK=20: lookback должен быть строго больше 30 (VAL_LEN=30 в src/foundation/tz_walkforward.py:29, MINI_TRAIN = lookback - 30)
FATAL: ключи --wf-* требуют --walkforward
FATAL: --fitness 'bogus': неизвестный фитнес; допустимы: calmar martin net_pnl rank_ic ricir sharpe sortino tk_martin tk_pnl_ulcer
FATAL: --name 'my-run': имя должно быть вида exp20 или 20 — стадии (build_experiment/run_stage2/run_stage3/plot_growth_selected) принимают --exp <int>
FATAL: --seeds 'nope': нет пула src/seed_pools/nope (есть: alpha101 alpha158 alpha191 alpha_150 alpha_448 )
```

**Contract smoke build** (`--fitness tk_pnl_ulcer --seeds alpha_448` into the scratchpad):

```
OK: .../contract_smoke (fitness=tk_pnl_ulcer, pool=alpha_448, 448 seeds symlinked, ops embedded)
tk_martin: 1
initial_programs -> .../src/seed_pools/alpha_448
validate.py True 6dad73899d2c
context.py True 461c5fddd4f3
```

End-to-end proof of the incident fix: a real pool seed imported against that contract.

```
seed: src/seed_pools/alpha_448/seed_a101_001.py
helper from: .../contract_smoke/helper.py
seed imported OK, entrypoint: True
from helper import SIGNEDPOWER/RSQUARE_T/SLOPE_T/REGRESI: OK
```

**Protected paths**: `git status --porcelain` prints nothing for `src/alpha_factors`,
`src/alpha_factors_exp13|14|17|18|19`, `src/alpha_factors_tk_martin`,
`src/alpha_factors_tk_ulcer`, and nothing for `src/gigaevo_core` beyond the added
`config/llm/openrouter.yaml` (`git show --name-only 090ddcc -- src/gigaevo_core` lists that one
file).

**Nothing was launched**: `tmux ls` shows no `alpha_*` session, no port in 6400..6499 is
listening, and no `gigaevo_core/run.py` process exists.

## Deviations from Plan

### Auto-fixed issues

**1. [Rule 1 - Bug] The copied post-run idempotency marker never fires with the holdout closed**

- Found during: Task 2.
- Issue: the plan says to keep the `postrun_auto_171819.sh` skip check verbatim (both
  `plots/fig_growth_compare_test.pdf` and `plots/evo_children.png` present means skip). With
  the holdout closed, `plot_growth_selected.py` builds `fig_growth_compare_test.pdf` only under
  `--include-holdout` (`scripts/plot_growth_selected.py:181`), so the marker would never
  appear and a re-run would redo stage 2 and stage 3.
- Fix: the marker is mode-dependent, `fig_growth_compare_val.pdf` when the holdout is closed
  and `fig_growth_compare_test.pdf` under `--open-holdout`, with a comment stating why.
- Files: `scripts/postrun_alpha.sh`.
- Commit: 090ddcc.

**2. [Rule 3 - Blocking] `alpha_150` has no `index.json`**

- Found during: Task 1.
- Issue: the plan's step 2 reads `src/seed_pools/<pool>/index.json` unconditionally, but
  `alpha_150` holds 150 `.py` files and no index, so `--seeds alpha_150` would fail although
  the plan lists it among the five valid pools.
- Fix: a directory-listing fallback when `index.json` is absent, pinned by
  `test_alpha_150_builds_without_an_index_json`.
- Files: `scripts/build_run_contract.py`, `tests/test_run_contract.py`.
- Commit: 6629388.

**3. [Rule 2 - Missing safety] The builder wipes `--out` with `rmtree`**

- Found during: Task 1.
- Issue: `--out src/alpha_factors` would have deleted the source of truth. The plan's step 3
  says to wipe unconditionally.
- Fix: `_wipe` refuses the repo root, `src/`, the source directory, its parents and
  `src/seed_pools`, and refuses any non-empty directory that has no `BUILD_INFO.json`.
  Two tests cover it.
- Files: `scripts/build_run_contract.py`, `tests/test_run_contract.py`.
- Commit: 6629388.

**4. [Rule 2 - Missing safety] `COMMON_ENV` as a word-split string**

- Found during: Task 2.
- Issue: `postrun_auto_171819.sh` relies on `env $COMMON_ENV` splitting on whitespace. With
  the contract path interpolated into `PYTHONPATH` and `ALPHA_HELPER_DIR`, a path containing a
  space would break the stage invocation. The plan's own threat register (T-j5d-01) requires
  every expansion quoted.
- Fix: `COMMON_ENV` is a bash array expanded as `env "${COMMON_ENV[@]}"`.
- Files: `scripts/postrun_alpha.sh`.
- Commit: 090ddcc.

**5. [Rule 1 - Bug] `--dry-run` wrote to `experiments/logs/postrun_<N>.log`**

- Found during: Task 2 verification.
- Issue: the stage banners used `log ... | tee -a "$LOG"`, so a dry run created the log file,
  contradicting "creates nothing".
- Fix: a `logt()` helper that tees only outside dry-run mode.
- Files: `scripts/postrun_alpha.sh`.
- Commit: 090ddcc.

**6. [Rule 1 - Bug] A non-numeric `--dags` was silently coerced to 1**

- Found during: Task 3 verification.
- Issue: the floor was written as `[ "$DAGS" -ge 1 ] 2>/dev/null || DAGS=1`, so
  `--dags abc` failed the integer comparison and fell through to `DAGS=1` instead of
  aborting. The plan requires every numeric flag to be a positive integer.
- Fix: a user-supplied `--dags` is validated and rejected on failure; the `nproc / 4`
  floor applies only to the computed default. `--dags abc` and `--dags 0` now print
  `FATAL: --dags 'abc': нужно целое >= 1` and exit 1, the default still resolves to 14.
- Files: `scripts/run_alpha.sh`.
- Commit: 3de77cb.

### Plan steps that could not be run as written

**`experiments/exp_99` already exists.** Task 3's verification asserts
`! ls experiments/exp_99` after a dry run. That directory exists in the repository since
2026-07-23 10:34 (`all_elites/`, `exp_meta.json`, `stage2_rehearsal.log`) and predates this
work by five days. The dry run did not create or touch it. The equivalent property was proven
with an unused id instead: after
`scripts/postrun_alpha.sh --exp 9999 ... --dry-run` there is no `experiments/exp_9999` and no
`experiments/logs/postrun_9999.log`, and after
`scripts/run_alpha.sh --name exp99 ... --dry-run` there is no `src/alpha_factors_run`, no
`.redis_runtime_exp99`, no `experiments/logs/exp99_run.log` and no `alpha_exp99` tmux session.
Consequently `run_alpha.sh --dry-run` warns about a pre-existing `experiments/exp_<N>` rather
than aborting, so the plan's own verification command still runs; the real (non-dry) run
aborts on it.

**TDD gate order.** Task 1 is marked `tdd="true"`, but its `<action>` block orders the work as
"write `scripts/build_run_contract.py` ... then write `tests/test_run_contract.py`", and the
plan's `<output>` allocates exactly one commit to the task. The action order was followed, so
there is no separate RED commit: implementation and tests landed together in 6629388.

## Known Stubs

None. No placeholder value, empty return or "coming soon" string was introduced. The one
deliberately unpopulated surface is documented rather than stubbed: `tk_ruonia_cagr` and
`tk_swaps` are emitted by `validate.py` and left unspecified in `metrics.yaml`, which
`EnsureMetricsStage` tolerates and which `test_tk_specs_appended_for_a_tk_fitness` asserts.

## Threat Flags

None. The one new listening socket is the per-run Redis, bound to 127.0.0.1 on a port in
6400..6499, which the plan's register already covers as T-j5d-05. No new network endpoint,
auth path or schema change at a trust boundary.

## Self-Check: PASSED

Files:

```
FOUND: scripts/build_run_contract.py
FOUND: tests/test_run_contract.py
FOUND: src/gigaevo_core/config/llm/openrouter.yaml
FOUND: scripts/postrun_alpha.sh
FOUND: scripts/run_alpha.sh
```

Commits:

```
FOUND: 6629388 feat(contract): build the run problem dir from src/alpha_factors and a seed pool
FOUND: 090ddcc feat(launcher): openrouter model from env + parameterized postrun chain
FOUND: 0643f6f feat(launcher): run_alpha.sh runs contract, evolution and postrun in one tmux session
```

No commit in this task deleted a tracked file
(`git diff --diff-filter=D --name-only` is empty for all three).
