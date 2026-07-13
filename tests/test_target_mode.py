"""ALPHA_TARGET_MODE: the ruonia_excess IC target and the untouched default path."""
import numpy as np
import pandas as pd
import pytest

from foundation.market_series import ic_target, ruonia_daily_rate, target_mode


def _toy_panel(n_days: int = 8, names: tuple[str, ...] = ("AAA", "BBB", "CCC")):
    dates = pd.bdate_range("2021-01-04", periods=n_days)
    rows = []
    rng = np.random.default_rng(7)
    rets = rng.normal(0.0, 0.01, size=(n_days, len(names)))
    for i, d in enumerate(dates):
        for j, s in enumerate(names):
            rows.append({"begin": d, "secid": s, "ret": rets[i, j],
                         "mkt_ret": rets[i].mean(), "ruonia": 16.0})
    return pd.DataFrame(rows).set_index(["begin", "secid"])


def test_default_mode_is_market(monkeypatch):
    monkeypatch.delenv("ALPHA_TARGET_MODE", raising=False)
    assert target_mode() == "market"


def test_unknown_mode_raises(monkeypatch):
    monkeypatch.setenv("ALPHA_TARGET_MODE", "bogus")
    with pytest.raises(ValueError):
        target_mode()


def test_default_matches_legacy_idiom(monkeypatch):
    """mode=market reproduces the legacy branch bit-for-bit."""
    from factor_research.ic_metrics import residualize_returns
    from foundation.market_series import market_return, market_clean_enabled

    monkeypatch.delenv("ALPHA_TARGET_MODE", raising=False)
    panel = _toy_panel()
    ret = panel["ret"].unstack("secid")
    got = ic_target(ret, panel, beta_window_bars=40)
    legacy = residualize_returns(ret, market_return(panel), window_bars=40) \
        if market_clean_enabled() else ret
    pd.testing.assert_frame_equal(got, legacy)

    monkeypatch.setenv("ALPHA_MARKET_CLEAN", "noresid")
    got_raw = ic_target(ret, panel, beta_window_bars=40)
    pd.testing.assert_frame_equal(got_raw, ret)


def test_ruonia_excess_subtracts_daily_rate(monkeypatch):
    monkeypatch.setenv("ALPHA_TARGET_MODE", "ruonia_excess")
    panel = _toy_panel()
    ret = panel["ret"].unstack("secid")
    got = ic_target(ret, panel)
    rate = ruonia_daily_rate(panel)
    # первый бар: cal_days=0 -> ставка 0; будни: 16%/100/365; понедельник: x3 дня
    assert rate.iloc[0] == 0.0
    assert rate.iloc[1] == pytest.approx(16.0 / 100.0 / 365.0)
    mon = [i for i, d in enumerate(rate.index) if d.dayofweek == 0 and i > 0][0]
    assert rate.iloc[mon] == pytest.approx(3 * 16.0 / 100.0 / 365.0)
    pd.testing.assert_frame_equal(got, ret.sub(rate, axis=0))


def test_ruonia_excess_keeps_daily_ranks(monkeypatch):
    """Вычитание общей для всех бумаг ставки не меняет ранги внутри дня."""
    monkeypatch.setenv("ALPHA_TARGET_MODE", "ruonia_excess")
    panel = _toy_panel()
    ret = panel["ret"].unstack("secid")
    got = ic_target(ret, panel)
    pd.testing.assert_frame_equal(got.rank(axis=1), ret.rank(axis=1))
    # а сами значения сдвинуты (Pearson-метрики режим различает)
    assert (got - ret).iloc[1:].abs().values.min() > 0
