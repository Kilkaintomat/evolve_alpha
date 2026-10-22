"""Economic/accounting regressions discovered by comparison with Exp44."""
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from foundation.data_schema import validate_panel
from foundation.panel_contract import (harmonize_legacy_iss, check_units, preserve_history,
                                        write_certificate, verify_certificate)
from foundation.splits import mask_exclude_windows, evaluation_mask
from foundation.eval_protocol import calendar_target
from factor_portfolio.vwap_execution import simulate_vwap


def bars(n=6):
    dates = pd.bdate_range("2020-01-01", periods=n)
    idx = pd.MultiIndex.from_product([dates, ["A", "B"]], names=["begin", "secid"])
    p = pd.DataFrame(dict(close=100., vwap=100., volume=10000., value=1e6,
                          ret=0., dividend=0., ruonia=0., cap=1e8, turnover=.01), index=idx)
    f = pd.DataFrame([[2., 1.]] * n, index=dates, columns=["A", "B"])
    return p, f


def strategy():
    return {"capital_rub": 100., "sim_start": "2020-01-01",
            "book": {"k_per_side": 1, "side_weight": .5},
            "costs": {"fee": 0., "adv_window": 1, "participation": 1.,
                      "short_div_tax_gap": .13, "spread_bps": 0., "borrow_rate_annual": 0.}}


def execute(p, f, cfg=None):
    return simulate_vwap(f, p, f.notna(), cfg or strategy())


def test_irao_legacy_unit_conversion_and_idempotence():
    p, _ = bars(3)
    p["shares_factor"], p["iss_split_factor"] = .01, 1.
    p["dividend"], p["cap"], p["turnover"] = .00325999263608046, 1e10, .0001
    with pytest.raises(ValueError, match="mixed"):
        check_units(p)
    fixed = harmonize_legacy_iss(p)
    assert fixed.dividend.iloc[0] == pytest.approx(.325999263608046)
    assert fixed.cap.iloc[0] == pytest.approx(1e8)
    assert fixed.turnover.iloc[0] == pytest.approx(.01)
    check_units(fixed)
    pd.testing.assert_frame_equal(fixed, harmonize_legacy_iss(fixed))


def test_certificate_rejects_changed_content_and_history(tmp_path):
    p, _ = bars(3)
    p.to_parquet(tmp_path / "train.parquet")
    write_certificate(tmp_path)
    assert verify_certificate(tmp_path, required=True)["version"] == 1
    with pytest.raises(ValueError, match="contour"):
        verify_certificate(tmp_path, contour="intraday_hour")
    changed = p.copy()
    changed.iloc[0, 0] += 1
    with pytest.raises(ValueError, match="revised history"):
        preserve_history(p, changed)
    changed.to_parquet(tmp_path / "train.parquet")
    with pytest.raises(ValueError, match="changed"):
        verify_certificate(tmp_path)
    preserve_history(p.iloc[:2], p)


def test_daily_and_hourly_contracts_are_distinct(monkeypatch):
    p, _ = bars(3)
    validate_panel(p, contour="daily")
    p.index = pd.MultiIndex.from_arrays([p.index.get_level_values(0) + pd.Timedelta(hours=10),
                                        p.index.get_level_values(1)], names=p.index.names)
    validate_panel(p, contour="intraday_hour")
    monkeypatch.setenv("ALPHA_EVAL_RESAMPLE", "1h")
    validate_panel(p)  # same default path used by the loader and preflight
    with pytest.raises(ValueError, match="00:00"):
        validate_panel(p, contour="daily")
    p.index = pd.MultiIndex.from_arrays([p.index.get_level_values(0) + pd.Timedelta(minutes=5),
                                        p.index.get_level_values(1)], names=p.index.names)
    with pytest.raises(ValueError, match="start of an hour"):
        validate_panel(p, contour="intraday_hour")


def test_reserved_bars_keep_calendar_and_purge_targets_crossing_gap():
    p, f = bars(8)
    dates = f.index
    masked = mask_exclude_windows(p, [(dates[3], dates[4])])
    assert masked.index.equals(p.index)
    assert masked.loc[(slice(dates[3], dates[4]), slice(None)), :].isna().all().all()
    active = evaluation_mask(masked)
    # One reserved bar also blocks a long target even if both endpoints are observed.
    target = pd.DataFrame(np.arange(16).reshape(8, 2), index=dates, columns=f.columns)
    shifted = calendar_target(target, 3, eligible=active)
    assert shifted.loc[dates[2]].isna().all()
    assert shifted.loc[dates[0]].isna().all()
    assert calendar_target(target, 2, eligible=active).loc[dates[0], "A"] == target.loc[dates[2], "A"]
    rolling = masked.close.unstack().rolling(3, min_periods=3).mean()
    assert rolling.loc[dates[5]].isna().all()


def test_b1_closes_at_gap_and_charges_exit_fee(monkeypatch):
    from factor_portfolio import topk_sim as mod
    p, f = bars(8)
    dates = f.index
    monkeypatch.setattr(mod, "apply_universe", lambda f, p: f)
    monkeypatch.setattr(mod, "position_cap", lambda p: p.close.unstack() * 0 + 1)
    masked = mask_exclude_windows(p, [(dates[3], dates[4])])
    result = mod.simulate_topk_dropout(f.where(masked.close.unstack().notna()), masked, k=1, fee=.01)
    assert dates[3] not in result["net"].index
    assert dates[4] not in result["net"].index
    assert result["invested"].loc[dates[2]] == 0
    assert result["invested"].loc[dates[5]] == 0
    assert result["net"].loc[dates[2]] < 0  # exit commission was not discarded
    assert result["equity"].loc[dates[5]] == result["equity"].loc[dates[2]]


def test_vwap_order_cannot_read_execution_day_close():
    p, f = bars(3)
    original = execute(p, f)
    changed = p.copy()
    changed.loc[(f.index[-1], "A"), "close"] = 110
    altered = execute(changed, f)
    pd.testing.assert_frame_equal(original["orders"], altered["orders"])
    pd.testing.assert_frame_equal(original["trades"], altered["trades"])
    assert altered["daily"].iloc[-1].tau == 0
    assert altered["daily"].iloc[-1].r == pytest.approx(.05)


def test_untradeable_name_does_not_block_other_fills():
    p, f = bars(3)
    f.iloc[1] = [1., 2.]  # yesterday's signal calls for swapping both legs today
    p.loc[(f.index[2], "A"), ["value", "volume", "vwap"]] = [0., 0., np.nan]
    result = execute(p, f)
    orders = result["orders"].query("date == @f.index[2]").set_index("secid")
    assert orders.loc["A", "order_quantity"] != 0
    assert orders.loc["A", "filled_quantity"] == 0
    assert orders.loc["B", "filled_quantity"] != 0
    positions = result["positions"].query("date == @f.index[2]").set_index("secid")
    assert positions.loc["A", "quantity"] == pytest.approx(.5)


def test_dividends_commissions_and_cash_reconcile_exactly():
    p, f = bars(4)
    p.loc[(f.index[2], "A"), "dividend"] = 2.
    p.loc[(f.index[2], "B"), "dividend"] = 1.
    cfg = strategy()
    cfg["costs"].update(fee=.001, spread_bps=2., borrow_rate_annual=.1)
    result = execute(p, f, cfg)
    daily = result["daily"]
    assert daily.loc[f.index[2], "dividend_cash"] == pytest.approx(.5 * 2 * .87 - .5)
    assert daily.commission.sum() == pytest.approx(result["trades"].commission.sum())
    assert daily.spread.sum() == pytest.approx(result["trades"].spread.sum())
    np.testing.assert_allclose(100 + 100 * daily.r.cumsum(), daily.equity)
    components = daily.price_pnl + daily.execution_pnl + daily.dividend_cash - daily.commission - daily.spread - daily.borrow
    np.testing.assert_allclose(components, 100 * daily.r)
    costlier = simulate_vwap(f, p, f.notna(), cfg, fee_multiplier=2)["daily"]
    assert costlier.equity.iloc[-1] < daily.equity.iloc[-1]


def test_public_objective_aliases_and_conflicts():
    from run_config import render, normalize
    new = {"evolution": {"objective": "f2_ic", "evaluation_book": "b1", "init_by": "objective"},
           "evaluation_book": {"tk_topk": 10}, "data": {"evaluation_end": "2022-12-31", "contour": "intraday_hour"}}
    assert render(new) == render(normalize(new))
    assert "CONTOUR=intraday_hour" in render(new)
    with pytest.raises(SystemExit, match="conflicting aliases"):
        render({"evolution": {"objective": "f2_ic", "fitness": "f1_net_pnl"}})


def test_resume_refuses_legacy_or_different_evaluation_code(tmp_path):
    from panel_fingerprint import run_stamp
    from check_resume import check
    panel_dir = tmp_path / "panel"
    panel_dir.mkdir()
    p, _ = bars(3)
    p.to_parquet(panel_dir / "train.parquet")
    write_certificate(panel_dir)
    stamp = run_stamp(ROOT, panel_dir)
    stamp["random_seed"] = 42
    meta = tmp_path / "run_meta.json"
    meta.write_text(json.dumps(stamp))
    check(meta, panel_dir, "examples")
    stamp.pop("evaluation_contract")
    meta.write_text(json.dumps(stamp))
    with pytest.raises(ValueError, match="legacy archive"):
        check(meta, panel_dir, "examples")


def test_actual_context_hides_values_without_compressing_axis(monkeypatch):
    from alpha_factors import context
    from foundation import panel_loader
    p, f = bars(10)
    monkeypatch.setattr(panel_loader, "load_panel", lambda *args, **kwargs: p)
    monkeypatch.setenv("ALPHA_FIT_EXCLUDE", f"{f.index[3].date()}:{f.index[4].date()}")
    monkeypatch.setenv("ALPHA_FIT_EXCLUDE_EMBARGO", "1")
    masked = context.build_context()
    assert masked.index.equals(p.index)
    active = evaluation_mask(masked)
    assert active.tolist() == [True, True, False, False, False, False, True, True, True, True]


def test_b2_does_not_carry_positions_through_reserved_period(monkeypatch):
    from factor_portfolio import beta_neutral as mod
    dates = pd.bdate_range("2020-01-01", periods=10)
    names = list("ABCDEF")
    idx = pd.MultiIndex.from_product([dates, names], names=["begin", "secid"])
    p = pd.DataFrame(dict(ret=0., value=1e6, close=100.), index=idx)
    p = mask_exclude_windows(p, [(dates[4], dates[5])])
    f = pd.DataFrame([range(6)] * len(dates), index=dates, columns=names).where(p.close.unstack().notna())
    monkeypatch.setattr(mod, "market_return", lambda p: pd.Series(0., index=dates))
    monkeypatch.setattr(mod, "liquid_mask", lambda p: p.close.unstack().notna())
    monkeypatch.setattr(mod, "shrink_beta", lambda ret, mkt: ret * 0 + 1)
    result = mod.simulate_beta_neutral(f, p, top_k=2, n_drop=1, fee=.001)
    assert dates[4] not in result.net.index and dates[5] not in result.net.index
    assert result.weights.loc[dates[3]].abs().sum() == 0
    assert result.weights.loc[dates[6]].abs().sum() == 0
    assert result.net.loc[dates[3]] < 0


def test_correlation_abstains_on_zero_variance_and_keeps_prefix():
    from alpha_factors.helper import TS_CORR, CORR
    dates = pd.bdate_range("2020-01-01", periods=100)
    a = pd.DataFrame({"A": [1.01, .99, 1.03] * 20 + [1.] * 40}, index=dates)
    b = pd.DataFrame({"A": np.linspace(1., 3., len(dates))}, index=dates)
    for output in (TS_CORR(a, b, 10), CORR(a, b.A, 10)):
        assert not np.isinf(output.to_numpy()).any()
        assert output.iloc[-20:].isna().all().all()
    pd.testing.assert_frame_equal(TS_CORR(a, b, 10).iloc[:85], TS_CORR(a.iloc[:85], b.iloc[:85], 10))
