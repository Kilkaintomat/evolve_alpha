"""Tests for the exp_11 in-loop diversity kit: clone gate + style niche axis."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

import alpha_factors.validate as v


@pytest.fixture()
def frames():
    rng = np.random.default_rng(5)
    dates = pd.bdate_range("2020-01-01", periods=300)
    cols = [f"S{i}" for i in range(20)]
    f = pd.DataFrame(rng.normal(size=(300, 20)), index=dates, columns=cols)
    listed = pd.DataFrame(True, index=dates, columns=cols)
    return f, listed


class TestCloneSignature:
    def test_identical_factor_corr_one(self, frames):
        f, listed = frames
        a = v._clone_signature(f, listed)
        b = v._clone_signature(f.copy() * 3.7 + 1.0, listed)   # monotone rescale
        assert float(np.dot(a, b) / len(a)) == pytest.approx(1.0, abs=1e-6)

    def test_different_factor_low_corr(self, frames):
        f, listed = frames
        rng = np.random.default_rng(6)
        g = pd.DataFrame(rng.normal(size=f.shape), index=f.index, columns=f.columns)
        a, b = v._clone_signature(f, listed), v._clone_signature(g, listed)
        assert abs(float(np.dot(a, b) / len(a))) < 0.2


class TestCloneCache:
    def test_scan_and_gate_logic(self, frames, tmp_path, monkeypatch):
        f, listed = frames
        monkeypatch.setattr(v, "CLONE_CACHE", str(tmp_path))
        monkeypatch.setattr(v, "CLONE_CORR", 0.95)
        sig = v._clone_signature(f, listed)
        # empty cache: no match
        corr, fit = v._clone_scan(sig)
        assert corr < 0.95 and fit == -np.inf
        # cached with fitness 1.0 -> exact clone matches with that fitness
        v._clone_save(sig, 1.0)
        corr, fit = v._clone_scan(sig)
        assert corr == pytest.approx(1.0, abs=1e-6)
        assert fit == pytest.approx(1.0, rel=1e-6)
        # gate rule: reject when fitness_pre <= cached + eps, allow when it improves
        assert 0.8 <= fit + 1e-6                # lateral clone -> rejected branch
        assert not (1.5 <= fit + 1e-6)          # improved clone -> accepted branch
        # saving is idempotent (same sha1 name)
        v._clone_save(sig, 1.0)
        assert len(list(tmp_path.glob("*.npz"))) == 1

    def test_scan_survives_garbage_file(self, frames, tmp_path, monkeypatch):
        f, listed = frames
        monkeypatch.setattr(v, "CLONE_CACHE", str(tmp_path))
        (tmp_path / "junk.npz").write_bytes(b"not a real npz")
        sig = v._clone_signature(f, listed)
        corr, fit = v._clone_scan(sig)        # must not raise
        assert fit == -np.inf


class TestStyleAxis:
    def _panel(self, px: pd.DataFrame) -> pd.DataFrame:
        idx = pd.MultiIndex.from_product([px.index, px.columns],
                                         names=["begin", "secid"])
        ret = px.pct_change()
        panel = pd.DataFrame({
            "adj_close": px.values.ravel(),
            "close": px.values.ravel(),
            "ret": ret.values.ravel(),
            "value": 1e9,
            "mkt_ret": np.tile(ret.mean(axis=1).values, (px.shape[1], 1)).T.ravel(),
        }, index=idx)
        return panel

    def test_momentum_clone_scores_high_novel_scores_low(self):
        rng = np.random.default_rng(7)
        dates = pd.bdate_range("2018-01-01", periods=600)
        cols = [f"S{i}" for i in range(20)]
        px = pd.DataFrame(
            100 * np.exp(np.cumsum(rng.normal(0.0003, 0.02, (600, 20)), axis=0)),
            index=dates, columns=cols)
        panel = self._panel(px)
        ret_wide = panel["ret"].unstack("secid")
        mom_clone = (px.shift(21) / px.shift(252) - 1.0).rank(axis=1, pct=True)
        noise = pd.DataFrame(rng.normal(size=px.shape), index=dates, columns=cols)
        c_clone = v._style_max_corr(mom_clone, panel, ret_wide)
        c_noise = v._style_max_corr(noise, panel, ret_wide)
        assert c_clone > 0.9
        assert c_noise < 0.2
