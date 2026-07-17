# Testing Patterns

**Analysis Date:** 2026-07-17

## Test Framework

**Runner:**
- pytest 9.1.1 (whatever version resolves from `gigaevo`'s `test` extra, `pytest>=8.0`
  transitively — the top-level `pyproject.toml` does not declare pytest directly).
- Config: **none**. There is no `pytest.ini`, no `[tool.pytest.ini_options]` in either
  `pyproject.toml`, and **no `conftest.py` anywhere in the repository** (verified by
  `find`). No custom markers are registered. Fixtures are either pytest builtins
  (`tmp_path`, `monkeypatch`) or ad hoc `@pytest.fixture()` defined per-file.
- Not installed in this venv despite being declared under `gigaevo`'s optional `test`
  extra in `src/gigaevo_core/pyproject.toml`: `pytest-asyncio`, `pytest-cov`,
  `pytest-timeout`. Practical consequences:
  - No `@pytest.mark.asyncio` — async code is tested by wrapping it in `asyncio.run(...)`
    from a plain sync test (see Async testing below).
  - No coverage measurement despite a full `[tool.coverage.*]` config existing in
    `src/gigaevo_core/pyproject.toml` (source=`["gigaevo"]`, `branch=true`,
    `fail_under=0`) — running `pytest --cov` will fail with "unrecognized arguments"
    until `pytest-cov` is installed.

**Assertion style:**
- Plain `assert` with pytest's assertion rewriting; no separate assertion library.
- `pytest.approx(...)` used pervasively for float comparisons (relative or absolute
  tolerance, e.g. `pytest.approx(0.6, abs=0.02)`, `pytest.approx(expected, rel=1e-6)`).
- `pd.testing.assert_frame_equal(...)` for DataFrame equality (`tests/test_target_mode.py`).
- `math.isfinite(...)` / `np.isfinite(...)` assertions guard against NaN/inf leaking out
  of a metric — this shows up in nearly every file that computes a ratio metric.

## Run Commands

```bash
# Full suite — this is the exact command documented in README.md
PYTHONPATH=src .venv/bin/python -m pytest tests/

# Single file
PYTHONPATH=src .venv/bin/python -m pytest tests/test_pool.py -q

# By keyword
PYTHONPATH=src .venv/bin/python -m pytest tests/ -k "Icir"

# List tests without running them
PYTHONPATH=src .venv/bin/python -m pytest tests/ --collect-only -q
```

**`PYTHONPATH=src` is mandatory, not optional.** `foundation`, `alpha_factors`,
`factor_portfolio`, `factor_research` are plain directories under `src/`, not installed
packages — only `gigaevo` (from `src/gigaevo_core`) is registered as an editable
dependency via `[tool.uv.sources]` in the root `pyproject.toml`. Verified: running
`pytest tests/test_pool.py` without `PYTHONPATH=src` fails at collection with
`ModuleNotFoundError: No module named 'factor_research'`.

**Verified current state (2026-07-17, this environment):**
```
213 passed, 2 skipped, 59 warnings in 13.35s
```
215 test items collected across 16 files, 0 failures. The 59 warnings are third-party
deprecation noise (sklearn feature-name warning from LightGBM, matplotlib
`MatplotlibDeprecationWarning` from pandas' plotting backend) — not test-authored
warnings.

**The 2 skips are environment-gated (`pytest.mark.skipif`), not `xfail`:**
- `tests/test_gigaevo_status_set_repair.py` — needs a live Redis on `localhost:6391`
  (`pytestmark = pytest.mark.skipif(not _redis_up(), reason="redis :6391 not running")`,
  checked via a real `redis.Redis(...).ping()` call).
- `tests/test_backtest_integration.py` — needs `data/panel/val.parquet` to exist
  (`pytestmark = pytest.mark.skipif(not os.path.exists("data/panel/val.parquet"), ...)`).

Neither is available in a fresh checkout of this environment; both pass when their
infra/data prerequisite is present. When adding a test that needs Redis or the built
panel, use the same `pytestmark = pytest.mark.skipif(<cheap availability check>, reason=
"...")` module-level pattern rather than making the whole suite depend on external state.

## Test File Organization

**Location:** flat `tests/` directory at the repo root — no mirroring of the `src/`
package tree. `tests/__init__.py` exists but is empty (0 lines).

**Naming:** see `CONVENTIONS.md` — either 1:1 with the source module under test
(`test_pool.py`, `test_tz_sim.py`) or named after the dated audit/protocol change that
motivated it, spanning multiple modules (`test_protocol_2026_07.py`,
`test_selection_2026_07b.py`, `test_gigaevo_status_set_repair.py`).

**Current inventory (16 files, 186 `def test_*` statements, ~215 collected items after
parametrization):**

| File | Lines | Covers |
|---|---:|---|
| `tests/test_pool.py` | 349 | `factor_research/pool.py` gates: t-stat, ICIR, ADF, deflated Sharpe, PBO-CSCV, correlation admission, style overlap, rank autocorrelation |
| `tests/test_tz_sim.py` | 277 | `factor_portfolio/tz_sim.py` ТЗ simulator: execution lag, per-name cap, RUONIA cash accrual, dividends, splits, long/short book, signal-weight scheme |
| `tests/test_report.py` | 231 | `factor_portfolio/report.py` champion metrics (Sharpe/Calmar/CAGR/MDD/Sortino/hit-rate/turnover/realized beta/DSR/PBO) + plot file generation |
| `tests/test_selection_2026_07b.py` | 192 | V1/V2 split boundaries, IC-stability gate, correlation clustering, Benjamini-Hochberg FDR, tuner hysteresis |
| `tests/test_combiner.py` | 174 | `factor_portfolio/combiner.py`: ic_blend, ridge/enet (sklearn), lightgbm, lambdarank |
| `tests/test_leakcheck.py` | 127 | `factor_research/leakcheck.py`: prefix-replay leak detection, static source scan, Newey-West t-stat, per-name ADF |
| `tests/test_gigaevo_status_set_repair.py` | 119 | Regression tests for two specific 2026-07-03 production incidents (Redis status-set drift, chunked MGET drain) |
| `tests/test_backtest_integration.py` | 123 | Integration: momentum/reversal factor run through the real val-partition panel (skipped without built data) |
| `tests/test_diagnostics.py` | 103 | `factor_portfolio/ls_frictions.py`: honest long-short friction overlays (borrow spread, dividend tax gap, RUONIA excess) |
| `tests/test_ricir_fitness.py` | 104 | exp_11 tail-concentrated signal weights + recency-weighted ICIR fitness |
| `tests/test_partition_escape.py` | 99 | Functional proof of the 2026-07-09 leak-audit defenses: engine regex guard, stage-2 static scan, physical data isolation |
| `tests/test_diversity_loop.py` | 94 | exp_11 in-loop diversity kit: clone-signature gate + style-niche axis |
| `tests/test_target_mode.py` | 72 | `ALPHA_TARGET_MODE` switch: market-residual vs RUONIA-excess IC target |
| `tests/test_stage1_primitives.py` | 71 | Core operator primitives: RANK bounds, TS_MEAN trailing-only, REGBETA recovers a known slope, dollar-neutral L1 weights, residualization, rank-IC sign |
| `tests/test_new_operators.py` | 36 | `TS_SKEW`, `TS_CORR` operators added for the strengthened seed pool |
| `tests/test_protocol_2026_07.py` | 124 | End-to-end: execution-lag protocol, Calmar-default fitness switch, AST-based dedup |

## Test Structure

**Suite organization** — group related assertions into `class TestXxx:` (plain grouping
classes, not `unittest.TestCase`, no shared mutable state beyond fixtures/parameters), one
class per behavior under test:
```python
class TestIcTstat:
    def test_zero_on_single_element(self):
        assert ic_tstat_of([0.5]) == 0.0

    def test_known_value(self):
        s = np.array([1.0, 2.0, 3.0, 4.0])
        mean, std, t = s.mean(), s.std(ddof=1), len(s)
        expected = mean / (std / math.sqrt(t))
        assert abs(ic_tstat_of(s) - expected) < 1e-9
```
A handful of small/flat files use bare top-level `def test_xxx():` when there's no
natural grouping (`test_target_mode.py`, `test_new_operators.py`).

**Shared synthetic-data builders** are private module-level functions prefixed `_`,
defined once per file and reused by every test in it — **there is no conftest.py**, so
nothing is shared across files:
```python
def _mk_panel(n_bars=40, n_names=4, price=100.0, ruonia=0.0, seed=1):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2019-01-07", periods=n_bars, freq="B")
    ...
    return pan, px
```
Common builder names across the suite: `_mk_panel`, `_panel`, `_toy_panel`,
`_flat_factor`, `_make_returns`, `_wide`. When adding a test file, write your own
`_panel`/`_make_*` builder in that file rather than trying to import one from another
test module.

**Deterministic randomness:** every synthetic-data builder seeds
`np.random.default_rng(<int>)` explicitly — either a module-level constant
(`RNG = np.random.default_rng(42)` in `test_pool.py`) or a `seed` parameter threaded
through the builder function. There are no unseeded `np.random` calls in `tests/`.

**Docstrings as spec pointers:** test classes/functions frequently cite the exact ТЗ
clause being verified, e.g.:
```python
class TestExecutionTiming:
    def test_first_fill_is_second_bar(self):
        """Decision from bar0 signal fills on bar1 (п.9: день в день не случается сделка)."""
```
A test's docstring is effectively a pointer back to `../ТЗ.txt` or to the experiment
(`exp_N`) that motivated the test — keep this habit for new protocol/gate tests.

**Known-property construction:** tests build inputs with an analytically-known
closed-form answer (a random walk that must fail an ADF stationarity test, a synthetic
AR(1) series built to a target lag-1 autocorrelation, a two-column matrix where one
column is designed to look great in-sample and bad out-of-sample) rather than golden-file
or snapshot fixtures. There are no snapshot/golden-file tests anywhere in the suite.

**Parametrization:** `@pytest.mark.parametrize` is used sparingly (5 occurrences across
the suite), e.g. `tests/test_combiner.py::TestCombinerSklearn::test_basic_fit_predict` is
parametrized over `mode` (ridge/enet), and `tests/test_partition_escape.py` parametrizes
attack-pattern names over the engine-guard and stage-2-scan test classes.

## Mocking

**No `unittest.mock` / `MagicMock` / `@patch` anywhere in `tests/`.** Three substitution
mechanisms are used instead, chosen by what is being isolated:

**1. `monkeypatch` (pytest builtin) for environment variables and module-level config
constants.** Because modules like `alpha_factors/validate.py` read an env var into a
module-level constant once at import time (`FITNESS_METRIC = os.environ.get(...)`), a
test that wants a different value must `monkeypatch.setenv(...)` **and then
`importlib.reload(module)`**:
```python
def test_sharpe_switch(self, monkeypatch):
    import importlib
    import alpha_factors.validate as v
    monkeypatch.setenv("ALPHA_FITNESS_METRIC", "sharpe")
    importlib.reload(v)
    ...
    monkeypatch.delenv("ALPHA_FITNESS_METRIC", raising=False)
    importlib.reload(v)   # restore the module to its default state afterward
```
When the module is already imported and you just need to override an already-bound
constant (no reload needed), use `monkeypatch.setattr(module, "CONST_NAME", value)`
directly:
```python
def test_scan_and_gate_logic(self, frames, tmp_path, monkeypatch):
    monkeypatch.setattr(v, "CLONE_CACHE", str(tmp_path))
    monkeypatch.setattr(v, "CLONE_CORR", 0.95)
```

**2. Hand-written stub classes** (plain duck-typed classes, no mocking framework) for
isolating one collaborator by implementing only the methods the code under test actually
calls:
```python
class StubStorage:
    async def get_all_program_ids(self):
        return [f"id{i}" for i in range(437)]

    async def mget(self, ids, exclude=None):
        calls.append(len(ids))
        return []

tracker = MetricsTracker.__new__(MetricsTracker)   # bypass __init__, inject stub deps
tracker._storage = StubStorage()
```
(`tests/test_gigaevo_status_set_repair.py::TestMetricsTrackerChunkedMget`). Note the
`Class.__new__(Class)` + manual attribute injection pattern to construct an object
without running its real `__init__` when only specific internals need to be exercised.

**3. Real infrastructure behind `skipif`**, rather than faking it, for anything needing
Redis or on-disk data — see Run Commands above. This is a deliberate choice: `fakeredis`
is a declared dependency (`pyproject.toml`, `src/gigaevo_core/pyproject.toml`) and is
installed in this venv, but `tests/` does not use it — the one Redis-dependent test talks
to a **real** Redis instance and skips cleanly when it's absent, rather than mocking the
Redis protocol. If you add a test needing Redis, prefer the same
skip-if-unavailable-against-real-Redis pattern already established here over introducing
`fakeredis` into this test suite.

**Filesystem isolation:** `tmp_path` (pytest builtin fixture) is the standard way to
isolate file-producing code under test — used for the on-disk clone-signature cache
(`tests/test_diversity_loop.py::TestCloneCache`) and for plot-file assertions:
```python
class TestPlots:
    def test_plots_created(self, tmp_path):
        champion_report(ret, plots_dir=tmp_path)
        assert (tmp_path / "equity_curve.png").exists()
```

## Async Testing

No `pytest-asyncio` is installed, so `@pytest.mark.asyncio` is unavailable and unused.
The one file exercising async engine code
(`tests/test_gigaevo_status_set_repair.py::test_skipped_transition_repairs_stale_running_set`)
defines an inner `async def scenario(): ...` closure inside a plain **sync** `def
test_xxx():`, and drives it with `asyncio.run(...)`:
```python
def test_skipped_transition_repairs_stale_running_set(clean_db):
    async def scenario():
        storage = RedisProgramStorage(cfg)
        ...
        return bool(in_running), bool(in_discarded)

    in_running, in_discarded = asyncio.run(scenario())
    assert not in_running
    assert in_discarded
```
Follow this same wrapper pattern for any new test of `async def` code in
`gigaevo_core` — do not assume `pytest-asyncio` is available.

## Fixtures

There is no `conftest.py`, so all fixtures are `@pytest.fixture()`-decorated functions
defined locally in the file that uses them:
```python
@pytest.fixture()
def frames():
    rng = np.random.default_rng(5)
    dates = pd.bdate_range("2020-01-01", periods=300)
    f = pd.DataFrame(rng.normal(size=(300, 20)), index=dates, columns=cols)
    listed = pd.DataFrame(True, index=dates, columns=cols)
    return f, listed
```
A `scope="class"` fixture is used once, to load the (large, real) validation panel a
single time for a whole `TestIntegration` class rather than per test method
(`tests/test_backtest_integration.py`):
```python
class TestIntegration:
    @pytest.fixture(scope="class")
    @classmethod
    def panel(cls):
        return _load_val()
```
Redis-backed tests use a `yield`-style teardown fixture that cleans up both before and
after:
```python
@pytest.fixture()
def clean_db():
    r = sync_redis.Redis(port=6391, db=63)
    for k in r.scan_iter(f"{PREFIX}:*"):
        r.delete(k)
    yield
    for k in r.scan_iter(f"{PREFIX}:*"):
        r.delete(k)
```

## Coverage

**Not measured or enforced anywhere in this repository.** `pytest-cov` is not installed
in this venv. A coverage config block exists but only inside
`src/gigaevo_core/pyproject.toml` (the vendored engine package):
```toml
[tool.coverage.run]
source = ["gigaevo"]
branch = true
omit = ["tests/*", "gigaevo/*/__pycache__/*", "*/conftest.py"]

[tool.coverage.report]
fail_under = 0        # would not gate on a threshold even if run
exclude_lines = ["pragma: no cover", "if TYPE_CHECKING:", "@abstractmethod", ...]
```
There is no equivalent coverage configuration for `foundation` / `alpha_factors` /
`factor_portfolio` / `factor_research`, and no CI pipeline in the repo runs any of this
(`find` shows no `.github/`, no `.pre-commit-config.yaml`). If coverage is needed, install
`pytest-cov` and pass `--cov=foundation --cov=alpha_factors --cov=factor_portfolio
--cov=factor_research` explicitly — there is no config that will pick this up
automatically for the top-level packages.

## What Is Covered

- **ТЗ portfolio simulator mechanics** — execution lag, per-name cap, RUONIA cash
  accrual, dividends, splits, long/short book, continuous signal-weight scheme —
  `tests/test_tz_sim.py`.
- **Fitness/validator statistical primitives** — t-stat, ICIR, ADF, deflated Sharpe,
  PBO-CSCV, correlation-gated admission, style overlap, rank autocorrelation —
  `tests/test_pool.py`.
- **Leak detection** — prefix-replay simulation, static source scan, Newey-West t-stat,
  per-name ADF — `tests/test_leakcheck.py`.
- **Look-ahead attack surface** — three defense layers (engine regex guard, stage-2
  static scan, physical partition isolation) each proven against known attack patterns —
  `tests/test_partition_escape.py`.
- **Clone/diversity gates** — AST-based dedup, rank-signature clone cache, style-niche
  axis — `tests/test_ricir_fitness.py`, `tests/test_diversity_loop.py`.
- **End-to-end protocol** — execution-lag contract, Calmar-default fitness switch,
  AST dedup — `tests/test_protocol_2026_07.py`.
- **Champion reporting** — Sharpe/Calmar/CAGR/MDD/Sortino/hit-rate/turnover/realized
  beta/deflated Sharpe/PBO, plus PNG plot generation — `tests/test_report.py`.
- **Combiner models** — ic_blend, ridge/elastic-net (sklearn), LightGBM, LambdaRank —
  `tests/test_combiner.py`.
- **Selection/audit machinery** — V1/V2 split boundaries, IC-stability gate, correlation
  clustering, Benjamini-Hochberg FDR — `tests/test_selection_2026_07b.py`.
- **Redis engine regression tests** — status-set drift repair and chunked MGET drain,
  each a regression test for a specific dated production incident —
  `tests/test_gigaevo_status_set_repair.py` (skipped without live Redis).
- **Core operator primitives** — RANK bounds, TS_MEAN trailing-only, REGBETA recovers a
  known slope, dollar-neutral L1 weights, residualization, rank-IC sign, IC t-stat —
  `tests/test_stage1_primitives.py`, plus newer operators `TS_SKEW`/`TS_CORR` —
  `tests/test_new_operators.py`.
- **Target mode switch** — market-residual vs RUONIA-excess IC target —
  `tests/test_target_mode.py`.
- **Long-short friction overlays** — borrow spread, dividend tax gap, RUONIA excess —
  `tests/test_diagnostics.py`.
- **Integration** — momentum/reversal factor run through the real val-partition panel,
  checking finite metrics and near-zero realized beta — `tests/test_backtest_integration.py`
  (skipped without `data/panel/val.parquet`).

## What Is NOT Covered

- **`src/gigaevo_core/gigaevo/**` (the evolution engine itself) has no dedicated test
  suite in this repository.** There is no `tests/` directory under `src/gigaevo_core`,
  and nothing in the top-level `tests/` exercises engine classes directly except the two
  narrow regression tests in `tests/test_gigaevo_status_set_repair.py` (which import
  `gigaevo.*` ad hoc via `sys.path.insert` and require a live Redis). `EvolutionEngine`,
  the MAP-Elites strategies/selectors (`ArchiveSelector`, `EliteSelector`,
  `ParentSelector` implementations), the DAG scheduler, the Redis storage layer, the LLM
  mutation operators, and the memory subsystem are all effectively untested from this
  repo's point of view — treat `gigaevo_core` as an external, separately-tested
  dependency when deciding whether new engine-facing code needs its own test here.
- **`scripts/*.py`** (build_panel, build_experiment, run_stage2, run_stage3, fetch_ohlcv,
  fetch_market_indices, run_baselines, smoke_eval, ...) — the CLI/orchestration layer
  above the library code has no tests.
- **Prompt/LLM-facing code** (`gigaevo/prompts/**`, `gigaevo/llm/**`) is untested from
  this repo.
- **No coverage tool has been run**, so the true statement/branch coverage percentage is
  unknown; the inventory above is a manual reading of test file docstrings and content,
  not a coverage report.
- `src/alpha_factors_exp13/`, `src/alpha_factors_exp14/` (experiment-specific variants of
  `alpha_factors`) are not separately tested — only the canonical `src/alpha_factors/` is
  exercised by `tests/`.

---

*Testing analysis: 2026-07-17*
