"""Smoke tests for the generated Alpha158/101/191 seed pools (Plan 04-05).

A deterministic sample of generated seeds from each pool must (a) carry a source clean
under the Stage-2 static scan (leakcheck.scan_source, case-sensitive), (b) carry a source
with zero matches of the gigaevo DANGEROUS_PATTERNS compiled with re.IGNORECASE (the
evolution-time guard — docstring prose must not trip it, RESEARCH Pitfall 4), and
(c) pass check_factor_code (compile + static scan + prefix-replay causal consistency)
on a synthetic (begin, secid) panel carrying every column the seeds read.

The full 450-formula sweep lives in scripts/validate_seed_pools.py; this is the fast
pytest gate over a representative subset.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "alpha_factors"))
# The venv installs gigaevo editable from the SIBLING repo (evolve_strategies), whose
# DANGEROUS_PATTERNS carries 17 entries and none of the look-ahead, PIT or partition-escape
# guards. A run resolves gigaevo from THIS repo (43 patterns) because
# `python src/gigaevo_core/run.py` puts the script directory on sys.path[0]. Without this
# insert the pool would be cleared against a list the evolution never enforces.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "gigaevo_core"))

from factor_research.leakcheck import check_factor_code, scan_source
from gigaevo.programs.constants import DANGEROUS_PATTERNS
from seed_pools import manifest

POOLS = ("alpha158", "alpha101", "alpha191")
RX_GATE2 = [re.compile(p, re.IGNORECASE) for p in DANGEROUS_PATTERNS]


def _panel(n_bars: int = 320, n_names: int = 8, seed: int = 7) -> pd.DataFrame:
    """Synthetic (begin, secid) panel with every column the pool seeds read.

    Mirrors tests/test_leakcheck.py:_panel, extended to full OHLCV + vwap + value + imoex
    + sector + cap so that any seed of any pool (incl. the Alpha101 industry/cap factors)
    can execute on it.
    """
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2015-01-05", periods=n_bars, freq="B")
    cols = [f"S{i}" for i in range(n_names)]
    close = pd.DataFrame(
        100 * np.exp(np.cumsum(rng.normal(0, 0.02, (n_bars, n_names)), axis=0)),
        index=dates, columns=cols)
    opn = close * (1 + rng.normal(0, 0.005, close.shape))
    hi = np.maximum(opn, close) * (1 + np.abs(rng.normal(0, 0.004, close.shape)))
    lo = np.minimum(opn, close) * (1 - np.abs(rng.normal(0, 0.004, close.shape)))
    volume = pd.DataFrame(rng.integers(1_000, 100_000, close.shape).astype(float),
                          index=dates, columns=cols)
    vwap = (hi + lo + close) / 3
    imoex = pd.Series(3000 * np.exp(np.cumsum(rng.normal(0, 0.01, n_bars))), index=dates)

    def _long(df: pd.DataFrame) -> pd.Series:
        s = df.stack()
        s.index.names = ["begin", "secid"]
        return s

    out = pd.DataFrame({
        "open": _long(opn), "high": _long(pd.DataFrame(hi, index=dates, columns=cols)),
        "low": _long(pd.DataFrame(lo, index=dates, columns=cols)), "close": _long(close),
        "volume": _long(volume), "vwap": _long(vwap),
        "value": _long(vwap * volume),
    })
    out["imoex"] = imoex.reindex(out.index.get_level_values("begin")).to_numpy()
    out["ret"] = out["close"].groupby(level="secid").pct_change()
    out["cap"] = out["close"] * 1e6  # positive market-cap proxy (close x synthetic shares)
    _sectors = ["financials", "oil_gas", "metals_mining", "it"]  # a few real groups for INDNEUTRALIZE
    _sec_map = {c: _sectors[i % len(_sectors)] for i, c in enumerate(cols)}
    out["sector"] = out.index.get_level_values("secid").map(_sec_map).astype(str)
    return out.sort_index()


def _sample(pool: str, k: int = 8) -> list[Path]:
    """Deterministic stride sample of k files across the pool manifest order."""
    files = manifest.select(pool)
    step = max(1, len(files) // k)
    return files[::step][:k]


# Stride samples plus one declared alpha101 stub (industry) so the stub path is exercised.
SAMPLED: list[Path] = [p for pool in POOLS for p in _sample(pool)]
SAMPLED += manifest.select("alpha101", subset=["seed_a101_048.py"])
_IDS = [p.stem for p in SAMPLED]


@pytest.fixture(scope="module")
def panel() -> pd.DataFrame:
    return _panel()


def test_manifests_cover_450_files():
    counts = {pool: len(manifest.select(pool)) for pool in POOLS}
    assert counts == {"alpha158": 158, "alpha101": 101, "alpha191": 191}
    assert sum(counts.values()) == 450


@pytest.mark.parametrize("path", SAMPLED, ids=_IDS)
def test_static_scan_clean(path: Path):
    """Gate 1 static half: leakcheck.scan_source finds nothing in the generated source."""
    assert scan_source(path.read_text()) == []


@pytest.mark.parametrize("path", SAMPLED, ids=_IDS)
def test_dangerous_patterns_zero_match(path: Path):
    """Gate 2: no DANGEROUS_PATTERNS match under re.IGNORECASE (docstrings included)."""
    text = path.read_text()
    hits = [rx.pattern for rx in RX_GATE2 if rx.search(text)]
    assert hits == [], f"{path.name} trips the evolution-time guard: {hits}"


@pytest.mark.parametrize("path", SAMPLED, ids=_IDS)
def test_check_factor_code_ok(path: Path, panel: pd.DataFrame):
    """Seeds import, execute, and stay causally consistent under the prefix replay."""
    res = check_factor_code(path.read_text(), panel)
    assert res["static_findings"] == []
    assert res["replay"]["error"] is None, res["replay"]
    assert res["ok"], res["replay"]
