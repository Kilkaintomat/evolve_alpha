"""The final-select ledger and report use the same native B2 return and weight paths."""
import json
from types import SimpleNamespace

import pandas as pd
import pytest

import finale_b2


def test_intraday_net_journal_reconciles_with_positions_and_nav(tmp_path, monkeypatch):
    times = pd.date_range("2021-01-04 10:00", periods=3, freq="h")
    returns = pd.Series([0.1, -0.2, 0.05], index=times)
    weights = pd.DataFrame({"long": 0.45, "short": -0.45}, index=times)
    turnover = pd.Series([1, 0.2, 0.4], index=times)
    def simulate(signal, panel, *, sim_start, cost_mode):
        assert cost_mode == "net"
        return SimpleNamespace(net=returns, weights=weights, turnover=turnover, metrics={"fee": 0.0003})
    monkeypatch.setenv("ALPHA_REPORT_COSTS", "net")
    monkeypatch.setattr(finale_b2.beta_neutral, "simulate_beta_neutral", simulate)
    day = times[0].normalize()
    finale_b2.publish(tmp_path, None, None, label="selected", windows={"val": (day, day)},
                      strategy={"selection": {"mode": "monthly_top"}, "capital_rub": 100, "sim_start": str(day)},
                      rate=returns * 0, signs={"a": 1}, selections=[], observation=False)
    assert json.loads((tmp_path / "status.json").read_bytes())["execution_book"] == "b2"
    ledger = tmp_path / "portfolio_1_net"
    daily = pd.read_parquet(ledger / "daily.parquet")
    pos = pd.read_parquet(ledger / "positions.parquet").pivot(index="date", columns="secid", values="value")
    assert (pos["long"] / daily.equity).tolist() == pytest.approx([0.45] * 3)
    assert (pos["short"] / daily.equity).tolist() == pytest.approx([-0.45] * 3)
    assert (pos.sum(axis=1) + daily.cash).tolist() == pytest.approx(daily.equity.tolist())
    assert daily.equity.iloc[-1] == pytest.approx(92.4)
    row = pd.read_csv(tmp_path / "metrics.csv").iloc[0]
    assert row["P&L, ₽"] == pytest.approx(-7.6)
    assert row["B2 NAV drawdown, %"] == pytest.approx(20)
    assert row["Оборот, ₽"] == pytest.approx(100 + 22 + 35.2)
