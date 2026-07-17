# Phase 4: Пулы сидов Alpha158 / Alpha101 / Alpha191 - Pattern Map

**Mapped:** 2026-07-17
**Files analyzed:** 11 distinct file kinds (3 generated in bulk → ~450 seed files from 1 template pattern)
**Analogs found:** 11 / 11 (10 exact / role-match, 1 sub-capability with no exact analog)

> Downstream note (planner/executor): all new domain code lives in `src/seed_pools/` +
> `scripts/` + `tests/`, following the **domain/research** convention population (English
> docstrings, Russian per-line comments, `from __future__ import annotations`, numpy/pandas,
> NO pydantic, NO stdlib logging). Do **NOT** edit `src/gigaevo_core/gigaevo/` (frozen core-v1)
> and do **NOT** edit `src/alpha_factors/helper.py` (fixing the LLM DSL vocabulary — SEED-04).

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/seed_pools/__init__.py` | package-init | n/a | `src/factor_research/__init__.py` | exact |
| `src/seed_pools/ops.py` | utility (operator DSL library) | transform | `src/alpha_factors/helper.py` | exact (role + flow) |
| `src/seed_pools/families.py` | utility (factory/closure builders) | transform | `helper.py` composition + seed bodies | role-match |
| `src/seed_pools/alpha158/seed_a158_*.py` | model (seed factor) | transform | `initial_programs/seed_32_rsv_channel.py`, `seed_33_trend_quality.py`, `seed_31_cord_retvol.py` | exact |
| `src/seed_pools/alpha101/seed_a101_*.py` | model (seed factor) | transform | `initial_programs/seed_23_alpha101.py`, `seed_24_alpha006.py`, `seed_38_alpha012.py` | exact |
| `src/seed_pools/alpha191/seed_a191_*.py` | model (seed factor) | transform | `initial_programs/seed_4_resid_mom.py` (benchmark/market series), `seed_49_close_vs_vwap.py` | exact |
| `src/seed_pools/{alpha158,alpha101,alpha191}/__init__.py` | package-init | n/a | `src/factor_research/__init__.py` | exact |
| `src/seed_pools/manifest.json` | config (subset manifest) | file-I/O | `scripts/export_library.py:158-163` (`json.dumps`+`write_text`) | role-match |
| `scripts/gen_seed_pools.py` | script (code generator) | file-I/O (emits `*.py`) | `scripts/export_library.py` | role-match |
| `scripts/validate_seed_pools.py` | script (offline harness) | batch / request-response | `scripts/smoke_eval.py` (per-seed exec+validate+leak) + `scripts/run_stage2.py` (panel load, json+md report) | exact (two analogs) |
| `tests/test_pool_operators.py` | test | request-response | `tests/test_new_operators.py` | exact |
| `tests/test_seed_pools.py` | test | request-response | `tests/test_leakcheck.py` (`TestPrefixReplay`, `check_factor_code`) + `scripts/smoke_eval.py` loop | exact |

---

## Pattern Assignments

### `src/seed_pools/__init__.py` and the three subpackage `__init__.py` (package-init)

**Analog:** `src/factor_research/__init__.py` — a **single one-line docstring, no re-exports** (CONVENTIONS.md: "`__init__.py` files are minimal … no barrel-file re-export pattern anywhere").

```python
# src/factor_research/__init__.py  (the entire file)
"""factor_research: standalone IC metrics + correlation-gated pool."""
```
```python
# src/alpha_factors/__init__.py  (the entire file)
"""alpha_factors: mutable factor domain (the evolution atom)."""
```
Copy verbatim with a new one-liner, e.g. `"""seed_pools: canonical Alpha158/101/191 formula pools as initial_programs-contract seeds."""`. Do NOT add `__all__` (used ONLY in `helper.py`) and do NOT re-export the subpackages.

---

### `src/seed_pools/ops.py` (utility / operator DSL library)

**Analog:** `src/alpha_factors/helper.py` — exact role+flow match. Mirror its module docstring, `__all__`, `_mp` min-periods helper, one-line imperative operator docstrings, and the "trailing/past-only, NaN-safe, never reads the future" contract on every op.

**Module header + `__all__`** (`helper.py:1-26`) — copy this shape (new op names in `__all__`):
```python
"""Operator vocabulary exposed to factor candidates via `from seed_pools.ops import ...`.
... one paragraph: cross-sectional act per bar (axis=1); time-series roll strictly into the
past; all operators are NaN-safe and never read the future.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

__all__ = [ "COVARIANCE", "SIGNEDPOWER", "PRODUCT", "SLOPE_T", "RSQUARE_T", "RESI_T",
    "QUANTILE", "GREATER", "LESS", "IMAX", "IMIN",
    "SMA_CN", "WMA_CN", "COUNT", "SUMIF", "HIGHDAY", "LOWDAY", "REGRESI", ]


def _mp(window: int, frac: float = 0.5, floor: int = 2) -> int:   # copy helper.py:25-26
    return max(floor, int(window * frac))
```

**Trailing-rolling op pattern** (`helper.py:57-64`, `72-84`) — every new rolling op uses `.rolling(window, min_periods=_mp(window))` exactly like this:
```python
def TS_MEAN(x, window: int):
    """Trailing rolling mean over *window* bars."""
    return x.rolling(window, min_periods=_mp(window)).mean()

def TS_STD(x, window: int):
    """Trailing rolling standard deviation over *window* bars."""
    return x.rolling(window, min_periods=_mp(window)).std()
```
→ `COVARIANCE(x,y,d)` = `x.rolling(d, min_periods=_mp(d)).cov(y)`; `PRODUCT(x,d)` = `x.rolling(d, min_periods=_mp(d)).apply(np.prod, raw=True)`; `QUANTILE(x,d,q)` = `x.rolling(d, min_periods=_mp(d)).quantile(q)`.

**Rolling regression-on-time pattern** for `SLOPE_T/RSQUARE_T/RESI_T` — the existing `seed_33_trend_quality.py:16-21` already regresses log-price on a time ramp with `CORR`+`REGBETA`; port that idea into standalone ops. `REGBETA` itself (`helper.py:130-141`) is the template for a rolling cov/var slope:
```python
def REGBETA(y, x, window: int):
    """Trailing rolling regression slope of *y* on *x* over *window* bars."""
    mp = max(5, _mp(window))
    cov = y.rolling(window, min_periods=mp).cov(x)
    var = x.rolling(window, min_periods=mp).var()
    if isinstance(cov, pd.DataFrame) and isinstance(var, pd.Series):
        return cov.div(var, axis=0)
    return cov / var
```

**`.apply(raw=True)` for index-of-extreme ops** (`helper.py:92-101`) — `IMAX/IMIN/HIGHDAY/LOWDAY` follow `TS_ARGMAX/TS_ARGMIN`, BUT mind the convention (RESEARCH Pitfall 7: qlib `IdxMax` = index-in-window, `TS_ARGMAX` = bars-since; do NOT blindly reuse):
```python
def TS_ARGMAX(x, window: int):
    """Bars since the maximum of the trailing *window* (0 = the max is the current bar)."""
    return x.rolling(window, min_periods=_mp(window)).apply(
        lambda a: float(len(a) - 1 - np.nanargmax(a)), raw=True)
```

**Linear-decay weighting** (`helper.py:123-127`) — reuse for `WMA_CN` (GTJA `0.9^i` weights) by swapping the weight vector:
```python
def DECAYLINEAR(x, window: int):
    w = np.arange(1, window + 1, dtype=float)
    w /= w.sum()
    return x.rolling(window).apply(lambda a: float(np.dot(a, w)), raw=True)
```

**Elementwise op pattern** (`helper.py:156-163`) — for `GREATER/LESS` (`np.maximum/np.minimum`, scalar `y` allowed) and `SIGNEDPOWER`:
```python
def SIGN(x):
    """Elementwise sign."""
    return np.sign(x)

def LOG(x):
    """Natural log; non-positive inputs map to NaN."""
    return np.log(x.where(x > 0))
```
> `SMA_CN(x,n,m)` is a **recursion** `Y_t=(m·x_t+(n−m)·Y_{t−1})/n` (RESEARCH Pitfall 2 + Assumption A3) — NOT `ewm(span=2n−1)`. Implement as an explicit past-only cumulative recursion (still causal → passes prefix-replay). Unit-test each op on a hand example (Pitfall 7).

---

### `src/seed_pools/alpha158/seed_a158_*.py` (model / seed factor) — 158 generated files

**Analogs (exact — these three seeds already port qlib Alpha158 families):**
- `initial_programs/seed_32_rsv_channel.py` — qlib Alpha158 **RSV** (channel position)
- `initial_programs/seed_33_trend_quality.py` — qlib Alpha158 **RSQR + BETA** (regression on time)
- `initial_programs/seed_31_cord_retvol.py` — qlib Alpha158 **CORD**

**Full seed contract** (`seed_32_rsv_channel.py`, the entire file — this is the template every generated Alpha158 file must match):
```python
"""Seed #32 (L. Technical): channel position / RSV (Donchian; Qlib Alpha158 RSV).

Where the close sits inside the trailing 20-day high-low channel, in [0, 1]: near the top is
a breakout-style trend signal ... Long high channel position. Medium decay.
Data: high, low, close.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MAX, TS_MIN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    hi = panel["high"].unstack("secid")        # максимумы дня
    lo = panel["low"].unstack("secid")         # минимумы дня
    c = panel["close"].unstack("secid")        # закрытия
    top = TS_MAX(hi, 20)                       # верх 20-дневного канала
    bot = TS_MIN(lo, 20)                       # низ канала
    width = (top - bot).where((top - bot) > 0)  # ширина канала (вырожденную в NaN)
    pos = (c - bot) / width                    # позиция закрытия в канале: 0 — у низа, 1 — у верха
    return RANK(pos)                           # ранг: пробойные (у верха канала) — наверху
```

**Regression-on-time family** (`seed_33_trend_quality.py:16-21`) — the pattern for Alpha158 BETA/RSQR/RESI when a bespoke op is not used:
```python
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = LOG(panel["adj_close"].unstack("secid"))                    # лог-цены (даты x бумаги)
    ramp = pd.Series(np.arange(len(px.index), dtype=float), index=px.index)  # «время»: 0,1,2,...
    r = CORR(px, ramp, 63)                                           # корреляция цены со временем
    slope = REGBETA(px, ramp, 63)                                    # наклон тренда (знак направления)
    return RANK(SIGN(slope) * r ** 2)                                # R² со знаком наклона
```

**Key contract facts (verified `panel_loader.py:26-30`, `seed_*.py`):**
- Signature: `def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:` returning a **wide `(begin × secid)`** frame.
- Data access: `panel["<col>"].unstack("secid")`. **Columns a seed may read** (`_EXPOSED_COLUMNS`): `close, adj_close, ret, dividend, div_yield, shares_factor, open, high, low, volume, value, vwap, turnover, imoex, mkt_ret, usdrub, ruonia, brent`. NOTE: `num_trades` and `mcftrr` are **NOT** exposed to seeds. `value` = ruble amount (Alpha101 `adv{d}` / Alpha191 AMOUNT).
- Imports: `from __future__ import annotations`, `import pandas as pd` (and `numpy as pd`→`np` when needed), then `from helper import RANK, ...` (bare `helper`, NOT `alpha_factors.helper`) and, for new ops, `from seed_pools.ops import COVARIANCE, ...`.
- Docstring = English with academic citation + a `Data: <cols>` line; per-line comments = Russian (CONVENTIONS.md line 396-408). The generator must **sanitise** docstrings — see Shared Pattern "Guard-safe docstrings".
- Epsilon idiom for degenerate denominators: `.where(x > 0)` (as above) or `+ 1e-3` (see `seed_23`, below).

---

### `src/seed_pools/alpha101/seed_a101_*.py` (model / seed factor) — 101 generated files (82 real + 19 documented stubs)

**Analogs (exact — these seeds already port Kakushadze/WorldQuant formulas):**
- `initial_programs/seed_23_alpha101.py` — Alpha#101 (intraday pressure), shows the `+1e-3` epsilon
- `initial_programs/seed_24_alpha006.py` — Alpha#6 (`-correlation(open, volume, 10)`)
- `initial_programs/seed_38_alpha012.py` — Alpha#12 (`sign(delta(volume)) * -delta(price)`)

**Template** (`seed_23_alpha101.py`, entire file — note the epsilon `+ 1e-3`):
```python
"""Seed #23 (L. Technical): smoothed Alpha#101 (Kakushadze 2016 / WorldQuant).
... Data: open, high, low, close.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")             # цены открытия
    c = panel["close"].unstack("secid")            # цены закрытия
    h = panel["high"].unstack("secid")             # максимумы дня
    lo = panel["low"].unstack("secid")             # минимумы дня
    press = (c - o) / ((h - lo) + 1e-3)            # внутридневное давление: закрытие у хая ~ +1, у лоя ~ -1
    return RANK(DECAYLINEAR(press, 10))            # линейно-взвешенное среднее за 10 дней и ранг
```

**Correlation family** (`seed_24_alpha006.py:14-18`) — `TS_CORR` is elementwise per-secid; `RANK(-corr)` sign convention:
```python
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")      # цены открытия
    v = panel["volume"].unstack("secid")    # объёмы в штуках
    corr = TS_CORR(o, v, 10)                # 10-дневная корреляция цены открытия и объёма
    return RANK(-corr)                      # минус corr и ранг: «тихое накопление» — наверху
```

**Sign×delta family** (`seed_38_alpha012.py:16-20`) — `SIGN(DELTA(...))` and return-normalisation `/ px.shift(1)`:
```python
    raw = SIGN(DELTA(vol, 1)) * (-DELTA(px, 1) / px.shift(1))  # дневной реверсал, включаемый ростом объёма
    return RANK(DECAYLINEAR(raw, 10))
```

**Alpha101-specific rules (RESEARCH Pool Inventory §Alpha101):**
- `adv{d}` → `TS_MEAN(panel["value"].unstack("secid"), d)` (value = dollar volume; NOT `turnover`).
- New ops needed: `COVARIANCE, SIGNEDPOWER, PRODUCT` (rest in `helper.py`).
- `returns` → prefer `close.pct_change()` for paper fidelity (Open Question 5); note the choice in the docstring.
- **19 documented stubs** (18 industry `[48,58,59,63,67,69,70,76,79,80,82,87,89,90,91,93,97,100]` + 1 cap `[56]`): the file still exists, its module docstring names the missing field + formula number, and its `entrypoint` returns an all-NaN wide frame (or a documented cross-sectional-demean proxy). The harness records these as `inapplicable-missing-field`, **not** execution errors (RESEARCH §Validation Harness step 3).

---

### `src/seed_pools/alpha191/seed_a191_*.py` (model / seed factor) — 191 generated files

**Analogs (exact):**
- `initial_programs/seed_4_resid_mom.py` — the **benchmark / market-series** access pattern (Alpha191 needs `imoex` as the CSI300 substitute)
- `initial_programs/seed_49_close_vs_vwap.py` — minimal vwap seed (RESEARCH Pattern 1 reference)

**Market/benchmark series access** (`seed_4_resid_mom.py:14-20`) — the one-per-date series idiom for benchmark-dependent GTJA formulas (#75, #182). `mkt_ret`/`imoex` are one value per bar → `.groupby(level="begin").first()`:
```python
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")                  # дневные полные доходности бумаг
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # дневная доходность IMOEX (одна на дату)
    beta = REGBETA(ret, mkt, 250)                        # скользящая годовая бета каждой бумаги к рынку
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))      # остаток: доходность минус вчерашняя бета x рынок
    mom = TS_SUM(resid, 252) - TS_SUM(resid, 21)         # сумма остатков за год минус последний месяц (12-1)
    return RANK(mom)
```
> For GTJA benchmark close use `panel["imoex"].groupby(level="begin").first()`; the benchmark **open is MISSING** (RESEARCH schema) → approximate "index up-day" as `imoex > imoex.shift(1)` and document the adaptation (SEED-03). `prev_close` → `close.shift(1)`. amount → `value`.

**Alpha191-specific:** new ops `SMA_CN, WMA_CN, COUNT, SUMIF, HIGHDAY, LOWDAY, REGRESI` (+ shared `COVARIANCE, PRODUCT, GREATER/LESS`, `REGBETA` reuse). No industry/cap. Do NOT port the wpwpwp reference literally (pandas<0.18 APIs + unlicensed — reimplement full-panel maths from the report).

---

### `scripts/gen_seed_pools.py` (script / code generator)

**Analog:** `scripts/export_library.py` (role-match: the closest script that **writes `.py` files + json + md**; it copies code strings, it does not render new bodies — so template *rendering* itself has no exact analog, see "No Analog Found").

**Script skeleton** (`export_library.py:13-23, 76-83`) — `from __future__`, argparse, `ROOT = Path(__file__).resolve().parent.parent`:
```python
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPERIMENTS = ROOT / "experiments"
...
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=int, required=True)
    ...
    args = ap.parse_args()
```

**Writing a `.py` file + a JSON manifest** (`export_library.py:107, 158-163`) — the `write_text` + `json.dumps(..., default=float)` idiom for the seed files and `manifest.json`:
```python
        (out_dir / f"strategy_{fid}.py").write_text(code)
...
    (out_dir / "library.json").write_text(json.dumps({
        "exp": args.exp, "combiner": research.get("combiner"),
        ...
        "factors": lib_rows}, indent=2, ensure_ascii=False, default=float))
```
Mirror `build_experiment.py:61` too (`(d / "strategy.py").write_text(...)`) — same one-liner. `mkdir(parents=True, exist_ok=True)` before writing (`export_library.py:94-95`).

**Generator responsibilities (RESEARCH §Generation Strategy):** iterate `families.py` builders × params/windows `[5,10,20,30,60]`; render each closure body into a `.py` file with `from __future__ import annotations`, imports, a **sanitised** one-line docstring, and the `entrypoint`. Deterministic filenames: `seed_a158_std20.py`, `seed_a101_006.py`, `seed_a191_042.py`. Write into `src/seed_pools/{pool}/` — **never** into `initial_programs/` (Anti-Pattern below). Emit `src/seed_pools/manifest.json` listing files per pool.

---

### `src/seed_pools/families.py` (utility / closure builders)

**Analog:** `helper.py` operator composition + the seed bodies above (role-match). RESEARCH Pattern 2 is the canonical shape — one function per family returning a closure `entrypoint`:
```python
# RESEARCH.md Pattern 2 (Alpha158 rolling group)
def make_std(d):
    def entrypoint(panel):
        c = panel["close"].unstack("secid")
        return TS_STD(c, d) / c            # qlib Std($close, d)/$close
    return entrypoint
```
Each family builder composes `helper`/`seed_pools.ops` operators exactly as the seed `entrypoint` bodies do. Keep bodies short (one expression each). The generator introspects/renders these into standalone files.

---

### `scripts/validate_seed_pools.py` (script / offline transfer-validation harness — SEED-05 deliverable)

**Two analogs (both exact):**
1. `scripts/smoke_eval.py` — the **per-seed exec → entrypoint → validate → leakcheck loop with a fail-loud exit** (closest to the SEED-05 "every formula runs, verdict each, zero errors" contract).
2. `scripts/run_stage2.py` — **panel loading, env-var discipline, and json+md report emission** (the trusted-offline-harness shape).

**Per-seed loop with leak + validate + verdict + `sys.exit(1)` on failure** (`smoke_eval.py:28-67`, the core to copy):
```python
def main() -> None:
    from factor_research.leakcheck import prefix_consistency, scan_source

    panel = build_context()
    print(f"panel {panel.shape}, names {panel.index.get_level_values('secid').nunique()}\n")
    seeds = sorted(SEED_DIR.glob("seed_*.py"), key=lambda p: int(p.stem.split("_")[1]))
    n_valid, failures = 0, []
    for path in seeds:
        try:
            entry = _entrypoint(path)
            metrics = validate(panel, entry(panel))
            static_hits = scan_source(path.read_text())
            replay = prefix_consistency(entry, panel)
            leak_ok = replay["ok"] and not static_hits
        except Exception as exc:  # noqa: BLE001 - a seed must never raise
            failures.append((path.stem, repr(exc)))
            print(f"{path.stem:24s} ERROR {exc!r:.100}")
            continue
        ...
    if failures:
        print("\nFAILURES (each seed must execute and be valid):")
        for name, why in failures:
            print(f"  {name}: {why}")
        sys.exit(1)
```

**Loading a factor from a file** (`smoke_eval.py:21-25`, importlib) OR from source text (`run_stage2.py:56-65`, exec) — pick the file variant since pools are `.py` on disk:
```python
def _entrypoint(path: Path):                          # smoke_eval.py:21-25
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.entrypoint
```
```python
def _factor_wide(code: str, panel: pd.DataFrame) -> pd.DataFrame:   # run_stage2.py:62-65
    F = _entrypoint(code)(panel)
    return F.unstack("secid") if isinstance(F, pd.Series) else F
```

**Panel loading (train, warmup) + report json+md** (`run_stage2.py:40-52, 252, 339, 493, 532`):
```python
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "alpha_factors"))  # factor code resolves `from helper import *`

from foundation.panel_loader import load_panel
from factor_research.leakcheck import check_factor_code
...
val_panel = load_panel("val", include_warmup=True)     # harness is TRUSTED — may import foundation
fit_panel = load_panel("train", include_warmup=True)   # SEED-05: run seeds on the real TRAIN panel
...
(out_dir / "stage2_report.json").write_text(json.dumps(report, indent=2, default=float))
(out_dir / "stage2_report.md").write_text("\n".join(lines) + "\n")
```

**Leak check call** (`run_stage2.py:272`): `leak = check_factor_code(f["code"], val_panel)` → returns `{ok, static_findings, replay}`. Use `leak["ok"]` as the causality gate.

**Harness specifics (RESEARCH §Validation Harness):**
- Run as `PYTHONPATH=src .venv/bin/python scripts/validate_seed_pools.py` (default `ALPHA_PARTITION=train_val`; the TEST parquet stays physically locked by `panel_loader._resolve_partition` — **never** `load_panel("test")`).
- The harness's `sys.path` must include **both** `src` and `src/alpha_factors` so seeds resolve `from helper import ...` AND `from seed_pools.ops import ...` (`run_stage2.py:41` inserts `src/alpha_factors`; add `src` too, or set `PYTHONPATH=src`).
- Verdict per seed: `valid` / `high-NaN` (coverage < `COVERAGE_MIN`=0.5, see `validate.py:28,315-321`) / `inapplicable-missing-field` (stub declares it). Zero-exception rule applies to the ~432 **applicable** formulas.
- Report location: `experiments/seed_pools/validation_report.{json,md}` (mirrors `experiments/exp_N/…report.{json,md}`).

---

### `tests/test_pool_operators.py` (test / unit tests for `ops.py`)

**Analog:** `tests/test_new_operators.py` (exact — the existing unit tests for the last operators added). Copy its `_wide` random-frame fixture and its sign/value-assertion style.

**Full pattern** (`test_new_operators.py:1-37`):
```python
"""Unit tests for the operators added for ... TS_SKEW and TS_CORR."""
from __future__ import annotations

import numpy as np
import pandas as pd

from alpha_factors.helper import TS_SKEW, TS_CORR   # -> `from seed_pools.ops import COVARIANCE, ...`


def _wide(seed: int = 0, n_bars: int = 200, n_names: int = 6) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2015-01-01", periods=n_bars, freq="B")
    return pd.DataFrame(rng.standard_normal((n_bars, n_names)), index=idx,
                        columns=[f"S{i}" for i in range(n_names)])


def test_ts_corr_is_elementwise():
    a = _wide(2)
    same = TS_CORR(a, a * 1.0, 30).iloc[-1]       # identical -> per-column corr = 1
    anti = TS_CORR(a, -a, 30).iloc[-1]            # negated -> corr = -1
    assert np.allclose(same.values, 1.0, atol=1e-6)
    assert np.allclose(anti.values, -1.0, atol=1e-6)
    assert list(TS_CORR(a, a, 30).columns) == list(a.columns)
```
Write one focused test per new op with a **hand-computed** expectation where the convention matters (`IMAX/IMIN/HIGHDAY/LOWDAY/SMA_CN` — RESEARCH Pitfall 7, Assumptions A2/A3/A5). Import path: `from seed_pools.ops import ...` (runs under `PYTHONPATH=src`).

---

### `tests/test_seed_pools.py` (test / smoke: generated seeds import, run, pass leakcheck)

**Analogs (exact):** `tests/test_leakcheck.py` (`TestPrefixReplay` + `check_factor_code` end-to-end) and the `smoke_eval.py` seed loop.

**Leak-clean assertion pattern** (`test_leakcheck.py:34-84`) — assert every generated seed is causal AND its source is guard-clean:
```python
from factor_research.leakcheck import prefix_consistency, scan_source, check_factor_code

class TestPrefixReplay:
    def test_causal_factor_passes(self):
        def entry(panel):
            px = panel["adj_close"].unstack("secid")
            return (px / px.rolling(20, min_periods=10).mean()).rank(axis=1, pct=True)
        rep = prefix_consistency(entry, _panel())
        assert rep["error"] is None
        assert rep["ok"], rep

class TestStaticScan:
    def test_clean_source_unflagged(self):
        assert scan_source("F = RANK(px.shift(21) / px.shift(252) - 1.0)") == []
```
`test_leakcheck.py:23-31` shows the synthetic `(begin, secid)` panel builder to reuse if you don't want to load the real parquet in the test. Assert `scan_source(open(seed_file).read()) == []` for a sample of generated files (Pitfall 4: docstrings must not trip the IGNORECASE guard), and `check_factor_code(...)["ok"]` for a representative subset.

---

## Shared Patterns

### Imports & module header (all new domain files)
**Source:** CONVENTIONS.md lines 101-123; every `initial_programs/seed_*.py`.
**Apply to:** ops.py, families.py, all seeds, both scripts, both tests.
- First line after docstring: `from __future__ import annotations`.
- Grouping: stdlib → third-party (`numpy`, `pandas`) → first-party, blank line between.
- Modern typing only: `list[str]`, `dict[str, float]`, `X | None` (never `Optional/List/Dict`).
- **Seed files** import operators bare: `from helper import RANK, ...` and `from seed_pools.ops import COVARIANCE, ...`. **Test/harness files** import `from seed_pools.ops import ...` (and, if needed, `from alpha_factors.helper import ...`) under `PYTHONPATH=src`.

### Causality / leak guard (all seeds + harness + tests)
**Source:** `src/factor_research/leakcheck.py:21-52` (`LOOKAHEAD_PATTERNS`), `55-68` (`scan_source`), `148-163` (`check_factor_code`).
**Apply to:** every generated seed (must pass), the harness (runs it), `test_seed_pools.py` (asserts it).
- Forbidden in seed source (regex, `re.IGNORECASE`): negative `shift/diff/pct_change`, `SHIFT/DELTA(...,-)`, `.bfill/backfill/.interpolate/center=True/[::-1]/sort_index(ascending=False)`, `read_parquet/read_csv/read_pickle/read_hdf/load_panel/panel_loader`, `from/import foundation`, `foundation.`, `import splits`, `pathlib`, and any `"20[2-3]\d-\d\d-\d\d"` / `Timestamp("20[2-3]…")` literal.
- All new ops are trailing/causal → seeds pass prefix-replay. `SMA_CN` recursion is past-only → also passes.

### Guard-safe docstrings (generator + seeds)
**Source:** RESEARCH Pitfall 4 / Anti-Patterns; `leakcheck.LOOKAHEAD_PATTERNS`.
**Apply to:** `gen_seed_pools.py` docstring rendering; asserted by `test_seed_pools.py`.
- `scan_source` matches inside comments/docstrings too. Prose like "the **open (**auction) price", "**input (**...)", "**file (**...)", "**pathlib**", "**foundation**", or a `2020-…` date literal will silently reject the seed. The generator MUST sanitise emitted prose; a test asserts zero `scan_source` findings on every generated file.

### Post-entrypoint contract (harness verdicts)
**Source:** `src/alpha_factors/validate.py:28` (`COVERAGE_MIN`), `315-321` (coverage gate); `panel_loader.py:26-30` (`_EXPOSED_COLUMNS`).
**Apply to:** the harness verdict logic.
- Factor must be a wide `(begin × secid)` frame (or a `(begin,secid)` Series; `leakcheck._to_wide:71-78` / `validate._to_wide:89` normalise).
- `coverage < COVERAGE_MIN` (0.5) → not `valid`; use for the `high-NaN` verdict threshold.

### Comment language split (all domain files)
**Source:** CONVENTIONS.md lines 380-408.
**Apply to:** all new files.
- English module docstring (with academic citation for seeds) + a `Data: <cols>` line; **Russian** per-line `#` comments explaining each transform (seed convention). Test/script docstrings may cite `ТЗ`/`exp_N`. Do NOT add Russian to anything under `src/gigaevo_core/`.

### Test-lock discipline (harness only)
**Source:** `panel_loader.py:34-42` (`_resolve_partition`).
**Apply to:** `scripts/validate_seed_pools.py`.
- The harness is trusted offline code and MAY `from foundation.panel_loader import load_panel`. It must load only `train`/`val` (default `ALPHA_PARTITION=train_val`); loading `test` raises `PermissionError`. Seeds themselves must NEVER import `foundation` (leak guard).

---

## Anti-Patterns to Avoid (from RESEARCH)

- **Do NOT write generated seeds into `src/alpha_factors/initial_programs/`.** `DirectoryProgramLoader` globs `initial_programs/*.py` and would activate all ~450 as live evolution seeds → SEED-04 violation. Pools live in `src/seed_pools/`; activation is a deliberate copy (deferred phase).
- **Do NOT edit `src/alpha_factors/helper.py`.** New ops go in `src/seed_pools/ops.py` so the LLM DSL vocabulary stays byte-identical (exp11/12 comparability).
- **Do NOT edit `src/gigaevo_core/gigaevo/`** (frozen core-v1).
- **Do NOT vendor/commit the wpwpwp reference `.py`** (unlicensed + pandas<0.18). Reimplement from the paper/report maths; cross-check via an uncommitted scratch port.
- **Do NOT map GTJA amount/turnover → panel `turnover`** (a ratio). Amount = `value`.

---

## No Analog Found

| File / capability | Role | Data Flow | Reason |
|-------------------|------|-----------|--------|
| `gen_seed_pools.py` — **template rendering of new `entrypoint` bodies** | codegen | file-I/O | No existing script *synthesises* factor `.py` bodies from parametric templates. `export_library.py:107` / `build_experiment.py:61` only **copy** existing code strings; `scripts/build_panel.py` generates *data*, not code. The file/json/md **write** mechanics have an analog (`export_library.py`); the body-rendering (family closure → source string, deterministic filenames, sanitised docstrings) is new — follow RESEARCH §Generation Strategy + Pattern 2, not a codebase analog. |
| `src/seed_pools/manifest.json` | config | file-I/O | No existing manifest of this exact shape; emission mechanics = `export_library.py:158-163` (`json.dumps(..., default=float)` + `write_text`). Trivial, no design risk. |

(Every source `.py`/`__init__.py`/test file has a concrete exact or role-match analog above; only the codegen *rendering* sub-capability and the manifest schema are genuinely new, both low-risk.)

---

## Metadata

**Analog search scope:** `src/alpha_factors/` (helper.py, validate.py, context.py, initial_programs/), `src/foundation/panel_loader.py`, `src/factor_research/leakcheck.py`, `scripts/` (run_stage2.py, smoke_eval.py, export_library.py, build_experiment.py, +38 others listed), `tests/` (test_new_operators.py, test_leakcheck.py, +15 others), `.planning/codebase/CONVENTIONS.md`, `CLAUDE.md`.
**Files scanned (read in full or targeted):** 16 source/test/script files + 3 planning/convention docs + 2 directory listings.
**Key facts surfaced for the planner:**
- Seeds read via `_EXPOSED_COLUMNS` (18 cols) — `value`/`vwap`/`imoex`/`mkt_ret`/`turnover` available; `num_trades`/`mcftrr` NOT.
- Seed import is bare `from helper import ...`; new ops via `from seed_pools.ops import ...` — both resolve because evolution `sys.path = [src/alpha_factors, src/]`.
- `smoke_eval.py` is the single closest analog for the SEED-05 harness (per-seed exec+validate+leak+fail-loud); `run_stage2.py` for panel-load + json/md report.
- No codebase precedent for factor-body codegen → follow RESEARCH generation strategy.
**Pattern extraction date:** 2026-07-17
