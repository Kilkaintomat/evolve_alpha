"""Единицы измерения ценовых колонок и календарь панели.

Две вещи, которые ломали факторы молча и не ловились ни одним гейтом.

  * Цены в панели лежали сырыми, а сплит перебазирует котировку в разы: у GMKN 2024-04-08
    сырая цена падает на 98.98% при фактическом ходе +1.63%, у VTBR 2024-07-15 растёт в
    4650 раз при фактическом ходе −6.98%. Обе даты лежат в окне допуска, а 315 файлов пула
    читают ``close``. Оригиналы Alpha158 и Alpha101 определены на скорректированных ценах:
    у qlib и у WorldQuant данные приходят adjusted.
  * В календаре стояли бары, когда биржа не работала (праздники и остановка торгов
    2022-02-28..2022-03-23). У них перенесённая цена, нулевой объём и нулевая доходность:
    волатильность занижается, а деление на объём даёт бесконечность.

Проверяется преобразование, снятие нерабочих сессий и то, что величины в рублях и штуках
(value, turnover, cap) остаются в прежних единицах.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "src"))

from build_panel import _drop_closed_sessions, _to_continuous_units  # noqa: E402


def _panel(rows: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(rows)
    df["begin"] = pd.to_datetime(df["begin"])
    return df.set_index(["begin", "secid"]).sort_index()


def _split_panel() -> pd.DataFrame:
    """Две бумаги, у одной сплит 100:1 на третьем баре."""
    rows = []
    for i, day in enumerate(pd.date_range("2024-04-04", periods=4, freq="D")):
        pre = i < 2
        px = 15000.0 if pre else 150.0
        vol = 1_000.0 if pre else 100_000.0
        rows.append(dict(begin=day, secid="AAA", close=px, open=px, high=px * 1.01,
                         low=px * 0.99, vwap=px, dividend=0.0, volume=vol,
                         value=px * vol, turnover=0.01, cap=1.5e12,
                         shares_factor=1.0 if pre else 100.0))
        rows.append(dict(begin=day, secid="BBB", close=200.0, open=200.0, high=202.0,
                         low=198.0, vwap=200.0, dividend=0.0, volume=5_000.0,
                         value=1e6, turnover=0.02, cap=2e11, shares_factor=1.0))
    return _panel(rows)


class TestContinuousUnits:
    def test_split_bar_stops_being_a_price_jump(self):
        panel = _to_continuous_units(_split_panel())
        c = panel["close"].unstack("secid")["AAA"]
        moves = c.pct_change(fill_method=None).abs().dropna()
        assert float(moves.max()) < 1e-9          # был скачок −99%

    def test_ruble_volume_is_preserved_by_the_scaling(self):
        panel = _to_continuous_units(_split_panel())
        w = {c: panel[c].unstack("secid") for c in ("close", "volume", "value", "vwap")}
        # цена растёт в sf раз, объём в штуках падает в sf раз: рублёвый оборот тот же
        assert np.allclose((w["close"] * w["volume"]).to_numpy(), w["value"].to_numpy())
        assert np.allclose((w["vwap"] * w["volume"]).to_numpy(), w["value"].to_numpy())

    def test_turnover_and_cap_stay_in_their_own_units(self):
        raw = _split_panel()
        panel = _to_continuous_units(raw.copy())
        for col in ("turnover", "cap", "value"):
            assert np.allclose(panel[col].to_numpy(), raw[col].to_numpy()), col

    def test_ohlc_ordering_survives(self):
        panel = _to_continuous_units(_split_panel())
        assert bool((panel["high"] >= panel["low"]).all())
        assert bool((panel["high"] >= panel["close"]).all())

    def test_dividend_follows_the_price_scale(self):
        raw = _split_panel()
        raw.loc[(pd.Timestamp("2024-04-07"), "AAA"), "dividend"] = 3.0
        panel = _to_continuous_units(raw)
        # дивиденд на акцию пересчитан в те же единицы, что и цена: отношение сохранилось
        d = panel.loc[(pd.Timestamp("2024-04-07"), "AAA")]
        assert d["dividend"] / d["close"] == pytest.approx(3.0 / 150.0)

    def test_panel_without_shares_factor_is_untouched(self):
        raw = _split_panel().drop(columns=["shares_factor"])
        assert _to_continuous_units(raw.copy()).equals(raw)


class TestClosedSessions:
    def _with_holiday(self) -> pd.DataFrame:
        rows = []
        for i, day in enumerate(pd.date_range("2022-02-25", periods=4, freq="D")):
            closed = i in (1, 2)                      # два бара биржа не работала
            for sec in ("AAA", "BBB"):
                rows.append(dict(begin=day, secid=sec, close=100.0, volume=0.0 if closed else 1e4,
                                 value=0.0 if closed else 1e6, ret=0.0 if closed else 0.01))
        return _panel(rows)

    def test_bars_without_a_single_trade_leave_the_calendar(self):
        panel = _drop_closed_sessions(self._with_holiday())
        left = panel.index.get_level_values("begin").unique()
        assert list(left) == [pd.Timestamp("2022-02-25"), pd.Timestamp("2022-02-28")]

    def test_a_single_traded_name_keeps_the_bar(self):
        raw = self._with_holiday()
        raw.loc[(pd.Timestamp("2022-02-26"), "AAA"), ["volume", "value"]] = [10.0, 1e3]
        panel = _drop_closed_sessions(raw)
        assert pd.Timestamp("2022-02-26") in panel.index.get_level_values("begin")

    def test_panel_without_turnover_columns_is_untouched(self):
        raw = self._with_holiday().drop(columns=["value", "volume"])
        assert _drop_closed_sessions(raw.copy()).equals(raw)


class TestPointInTime:
    """Единицы и членство во вселенной на баре не должны зависеть от будущих баров."""

    def _make(self, n_bars: int = 500) -> pd.DataFrame:
        days = pd.date_range("2019-01-01", periods=n_bars, freq="B")
        rng = np.random.default_rng(11)
        rows = []
        for i, day in enumerate(days):
            for j, sec in enumerate(("AAA", "BBB", "CCC")):
                split = 10.0 if (sec == "AAA" and i >= 400) else 1.0   # сплит в будущем
                px = float(100 + j * 10 + rng.normal(0, 1))
                rows.append(dict(begin=day, secid=sec, close=px / split, open=px / split,
                                 high=px * 1.01 / split, low=px * 0.99 / split,
                                 vwap=px / split, dividend=0.0, volume=1e5 * split,
                                 value=1e5 * px, ret=0.001, div_covered=True,
                                 shares_factor=split))
        return _panel(rows)

    def test_continuous_units_of_a_bar_do_not_depend_on_later_bars(self):
        full = _to_continuous_units(self._make())
        cut = full.index.get_level_values("begin").unique()[350]
        raw = self._make()
        prefix = _to_continuous_units(raw[raw.index.get_level_values("begin") <= cut])
        shared = prefix.index
        assert np.allclose(full.loc[shared, "close"].to_numpy(),
                           prefix["close"].to_numpy(), equal_nan=True)

    def test_universe_membership_of_a_bar_does_not_depend_on_later_bars(self):
        from foundation.universe import liquid_mask
        panel = self._make()
        begins = panel.index.get_level_values("begin")
        cut = begins.unique()[350]
        full = liquid_mask(panel)
        prefix = liquid_mask(panel[begins <= cut])
        assert full.loc[prefix.index].equals(prefix.reindex(columns=full.columns))


class TestUniverseSkipsUntradedBars:
    def _panel(self, zero_bar: bool) -> pd.DataFrame:
        days = pd.date_range("2020-01-01", periods=400, freq="B")
        rows = []
        for i, day in enumerate(days):
            for sec in ("AAA", "BBB", "CCC"):
                vol = 1e5
                if zero_bar and sec == "AAA" and i == 350:
                    vol = 0.0
                rows.append(dict(begin=day, secid=sec, ret=0.001, value=5e8 if vol else 0.0,
                                 volume=vol, div_covered=True))
        return _panel(rows)

    def test_name_that_did_not_trade_is_out_of_the_universe_on_that_bar(self):
        from foundation.universe import liquid_mask
        m = liquid_mask(self._panel(zero_bar=True))
        bar = m.index[350]
        assert not bool(m.loc[bar, "AAA"])
        assert bool(m.loc[bar, "BBB"]) and bool(m.loc[bar, "CCC"])
        assert bool(m.iloc[349]["AAA"]) and bool(m.iloc[351]["AAA"])   # соседние бары целы

    def test_without_the_zero_bar_the_name_stays(self):
        from foundation.universe import liquid_mask
        m = liquid_mask(self._panel(zero_bar=False))
        assert bool(m.iloc[350]["AAA"])
