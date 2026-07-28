"""Сборка панели: коэффициенты сплита, дивидендное покрытие, отпечаток для паспорта прогона.

Три вещи, которые проверяются здесь, ломались молча и уезжали в прогон вместе с панелью.

  * Коэффициент сплита у догруженных с ISS имён определяется по цене и объёму. Пока он
    округлялся к ближайшему ЦЕЛОМУ, бумага с простоем торгов вокруг сплита получала
    неверный коэффициент (TRNFP: 105 вместо 100, весь ход цены за неделю простоя ушёл в
    оценку), и после этого adj_close, cap и turnover были смещены на 5%.
  * Дивидендное покрытие определяет, с какого бара имя вообще входит во вселенную
    оценивания. Второй источник дивидендов должен эту границу двигать назад, а сверка с
    ISS на пересечении обязана ловить расхождение источников.
  * Паспорт прогона обязан привязывать прогон к состоянию данных: без отпечатка панели и
    коммита дерева задним числом не сказать, на чём считался архив.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

from build_panel import (  # noqa: E402
    _SPLIT_CANDIDATES, _detect_splits, _snap_split_ratio, _split_share_factor,
)


class TestSplitRatioSnapping:
    def test_grid_holds_only_round_ratios(self):
        # 105 не круглое число: именно оно и получалось у TRNFP при округлении к целому
        assert 100.0 in _SPLIT_CANDIDATES and 1000.0 in _SPLIT_CANDIDATES
        assert 105.0 not in _SPLIT_CANDIDATES and 110.0 not in _SPLIT_CANDIDATES
        assert any(abs(c - 1e-4) < 1e-12 for c in _SPLIT_CANDIDATES)   # обратный 10000:1

    def test_trnfp_gap_estimate_snaps_to_one_hundred(self):
        # 166850 -> 1583.5 через неделю простоя: сырая оценка 105.37
        raw = 166850.0 / 1583.5
        assert 105.0 < raw < 106.0
        assert _snap_split_ratio(raw, gap_days=6) == 100.0
        assert _snap_split_ratio(raw, gap_days=0) == 100.0

    def test_reverse_split_snaps_to_reciprocal(self):
        assert _snap_split_ratio(1.0 / 4980.0) == 1.0 / 5000.0
        assert _snap_split_ratio(0.01005) == 0.01

    def test_non_round_ratio_is_left_alone(self):
        # 15:1 круглым не считается, но и подменять его десяткой нельзя
        assert _snap_split_ratio(15.0) == 15.0

    def test_detector_marks_the_rebase_bar_with_the_round_factor(self):
        idx = pd.DatetimeIndex(
            [pd.Timestamp("2024-02-05") + pd.Timedelta(days=i) for i in range(10)]
            + [pd.Timestamp("2024-02-21"), pd.Timestamp("2024-02-22")])
        close = pd.Series([166850.0] * 10 + [1583.5, 1604.5], index=idx)
        volume = pd.Series([2e4] * 10 + [5.7e6, 1.7e6], index=idx)
        ratio = _detect_splits(close, volume)
        assert ratio.loc[pd.Timestamp("2024-02-21")] == 100.0
        assert (ratio.drop(pd.Timestamp("2024-02-21")) == 1.0).all()
        factor = _split_share_factor(close, ratio)
        assert factor.loc[pd.Timestamp("2024-02-14")] == 1.0
        assert factor.loc[pd.Timestamp("2024-02-21")] == 100.0
        # цена в непрерывных единицах: скачок сжимается до фактического хода за простой
        p = close * factor
        move = p.loc[pd.Timestamp("2024-02-21")] / p.loc[pd.Timestamp("2024-02-14")] - 1.0
        assert -0.10 < move < 0.0

    def test_news_crash_with_a_volume_spike_is_not_a_split(self):
        # Цена падает втрое и остаётся внизу, объём подскакивает на один день и возвращается
        # к прежнему уровню: сплит удержал бы объём втрое выше навсегда.
        idx = pd.date_range("2020-01-01", periods=60, freq="B")
        close = pd.Series([100.0] * 30 + [30.0] * 30, index=idx)
        volume = pd.Series([1e5] * 30 + [4e5] + [1e5] * 29, index=idx)
        assert (_detect_splits(close, volume) == 1.0).all()

    def test_price_move_without_volume_reaction_is_not_a_split(self):
        idx = pd.date_range("2020-01-01", periods=60, freq="B")
        close = pd.Series([100.0] * 30 + [30.0] * 30, index=idx)
        volume = pd.Series([1e5] * 60, index=idx)
        assert (_detect_splits(close, volume) == 1.0).all()


def _divs(secid: str, dates, values) -> pd.DataFrame:
    return pd.DataFrame({
        "secid": [secid] * len(dates),
        "registry_date": pd.to_datetime(list(dates)),
        "value": list(values),
        "currency": ["RUB"] * len(dates),
    })


class TestDividendBackfill:
    def _iss(self):
        return _divs("SBERP", ["2019-06-13", "2020-10-05"], [16.0, 18.7])

    def test_backfill_extends_history_without_double_counting(self):
        from fetch_dividends_backfill import merge_dividend_sources
        back = _divs("SBERP", ["2015-06-15", "2016-06-14", "2019-06-13", "2020-10-05"],
                     [0.45, 1.97, 16.0, 18.7])
        merged = merge_dividend_sources(self._iss(), back)
        assert len(merged) == 4                                  # ни одна отсечка не задвоена
        assert merged["registry_date"].min() == pd.Timestamp("2015-06-15")
        assert merged["value"].sum() == pytest.approx(0.45 + 1.97 + 16.0 + 18.7)

    def test_payment_missing_from_iss_is_added_on_the_same_record_date(self):
        # Северсталь 18.06.2024: биржа отдаёт только 191.51 за 2023 год, а на ту же отсечку
        # приходится ещё 38.30 за первый квартал 2024
        from fetch_dividends_backfill import merge_dividend_sources
        iss = _divs("CHMF", ["2024-06-18"], [191.51])
        back = _divs("CHMF", ["2024-06-18", "2024-06-18"], [191.51, 38.30])
        merged = merge_dividend_sources(iss, back)
        assert merged["value"].sum() == pytest.approx(229.81)

    def test_iss_aggregate_of_two_declarations_is_not_doubled(self):
        # Транснефть 20.07.2019: ISS складывает 1394.73 и 9311.22 в одну запись
        from fetch_dividends_backfill import check_against_iss, merge_dividend_sources
        iss = _divs("TRNFP", ["2019-07-20"], [10705.95])
        back = _divs("TRNFP", ["2019-07-20", "2019-07-20"], [1394.73, 9311.22])
        assert check_against_iss("TRNFP", iss, back)["disagree"] == 0
        assert merge_dividend_sources(iss, back)["value"].sum() == pytest.approx(10705.95)

    def test_rounded_iss_value_is_not_a_disagreement(self):
        # РусГидро 08.07.2014: ISS печатает 0.01 при фактических 0.01358751
        from fetch_dividends_backfill import check_against_iss, iss_rounding_tolerance
        assert iss_rounding_tolerance(0.01) == pytest.approx(0.005)
        assert iss_rounding_tolerance(0.016042926012) < 1e-11
        iss = _divs("HYDR", ["2014-07-08"], [0.01])
        back = _divs("HYDR", ["2014-07-08"], [0.01358751])
        rep = check_against_iss("HYDR", iss, back)
        assert rep["matched"] == 1 and rep["disagree"] == 0 and rep["verified"] is True

    def test_zero_valued_iss_records_are_skipped(self):
        # ФСК ЕЭС 16.07.2014: у биржи в величине стоит ноль, у второго источника 0.000343
        from fetch_dividends_backfill import check_against_iss
        iss = _divs("FEES", ["2014-07-16", "2018-07-18"], [0.0, 0.014815])
        back = _divs("FEES", ["2014-07-16", "2018-07-18"], [0.000343, 0.014815])
        rep = check_against_iss("FEES", iss, back)
        assert rep["iss_zero_records"] == 1
        assert rep["matched"] == 1 and rep["disagree"] == 0 and rep["verified"] is True

    def test_genuine_disagreement_rejects_the_name(self):
        # ЛСР 20.06.2017: ISS 40 руб. за выплату, источник 78 руб. итогом за год
        from fetch_dividends_backfill import check_against_iss
        iss = _divs("LSRG", ["2017-06-20"], [40.0])
        back = _divs("LSRG", ["2017-06-20"], [78.0])
        rep = check_against_iss("LSRG", iss, back)
        assert rep["matched"] == 1 and rep["disagree"] == 1 and rep["verified"] is False

    def test_name_without_overlap_is_not_verified(self):
        from fetch_dividends_backfill import check_against_iss
        empty = _divs("RSTI", [], [])
        back = _divs("RSTI", ["2016-07-19"], [0.0064])
        rep = check_against_iss("RSTI", empty, back)
        assert rep["verified"] is False and rep["note"]


class TestPrefixSplice:
    def _prefix(self, index, close):
        return pd.DataFrame({"close": close}, index=pd.DatetimeIndex(index))

    def test_matching_prices_splice_the_early_bars(self):
        from build_panel import _splice_prefix
        arch_idx = pd.date_range("2014-06-09", periods=40, freq="B")
        arch = pd.Series(np.linspace(100.0, 120.0, 40), index=arch_idx)
        pre_idx = pd.date_range("2013-01-08", periods=360, freq="B")
        pre = pd.Series(np.linspace(80.0, 100.0, 360), index=pre_idx)
        full = pd.concat([pre[pre.index < arch_idx[0]], arch])
        spliced = _splice_prefix("GAZP", arch, self._prefix(full.index, full.to_numpy()))
        assert spliced is not None
        assert spliced.index.min() == pd.Timestamp("2013-01-08")
        assert len(spliced) == len(full)
        # архивная часть не тронута
        pd.testing.assert_series_equal(spliced.loc[arch_idx], arch,
                                       check_names=False, check_freq=False)

    def test_price_mismatch_blocks_the_splice(self):
        from build_panel import _splice_prefix
        arch_idx = pd.date_range("2014-06-09", periods=40, freq="B")
        arch = pd.Series(np.linspace(100.0, 120.0, 40), index=arch_idx)
        pre_idx = pd.date_range("2013-01-08", periods=400, freq="B")
        other = pd.Series(np.linspace(8.0, 12.5, 400), index=pre_idx)   # другие единицы
        assert _splice_prefix("XXXX", arch, self._prefix(other.index, other.to_numpy())) is None

    def test_shifted_price_basis_blocks_the_splice(self):
        # Цены отличаются на десятую долю процента НА ВСЕХ барах: источники берут разные
        # доски, и приклеенный отрезок жил бы в другой основе цены
        from build_panel import _splice_prefix
        arch_idx = pd.date_range("2014-06-09", periods=40, freq="B")
        arch = pd.Series(np.linspace(100.0, 120.0, 40), index=arch_idx)
        pre_idx = pd.date_range("2013-01-08", periods=400, freq="B")
        full = pd.concat([pd.Series(np.linspace(80.0, 100.0, 400), index=pre_idx)
                          [pre_idx < arch_idx[0]], arch * 1.001])
        assert _splice_prefix("XXXX", arch, self._prefix(full.index, full.to_numpy())) is None

    def test_a_few_odd_bars_do_not_block_the_splice(self):
        # Основа цены та же, но на двух барах из сорока выгрузка взяла другую доску
        from build_panel import _splice_prefix
        arch_idx = pd.date_range("2014-06-09", periods=40, freq="B")
        arch = pd.Series(np.linspace(100.0, 120.0, 40), index=arch_idx)
        pre_idx = pd.date_range("2013-01-08", periods=360, freq="B")
        pre = pd.Series(np.linspace(80.0, 100.0, 360), index=pre_idx)
        over = arch.copy()
        over.iloc[5] *= 1.004
        over.iloc[17] *= 0.997
        full = pd.concat([pre[pre.index < arch_idx[0]], over])
        spliced = _splice_prefix("SIBN", arch, self._prefix(full.index, full.to_numpy()))
        assert spliced is not None and spliced.index.min() == pd.Timestamp("2013-01-08")

    def test_short_overlap_blocks_the_splice(self):
        from build_panel import _splice_prefix
        arch_idx = pd.date_range("2014-06-09", periods=40, freq="B")
        arch = pd.Series(np.linspace(100.0, 120.0, 40), index=arch_idx)
        pre_idx = pd.date_range("2013-01-08", periods=356, freq="B")     # без перекрытия
        pre = pd.Series(np.linspace(80.0, 99.0, 356), index=pre_idx)
        assert _splice_prefix("XXXX", arch, self._prefix(pre.index, pre.to_numpy())) is None


class TestPanelFingerprint:
    def test_fingerprint_changes_with_the_file_and_repo_state_is_recorded(self, tmp_path):
        from panel_fingerprint import panel_fingerprint, repo_state
        d = tmp_path / "panel"
        d.mkdir()
        idx = pd.MultiIndex.from_product(
            [pd.date_range("2020-01-01", periods=4, freq="D"), ["AAA", "BBB"]],
            names=["begin", "secid"])
        df = pd.DataFrame({"close": np.arange(8, dtype=float)}, index=idx)
        df.to_parquet(d / "train.parquet")
        first = panel_fingerprint(d)
        assert first["parts"]["train"]["rows"] == 8
        assert first["parts"]["train"]["names"] == 2
        assert len(first["digest"]) == 64
        df2 = df.copy()
        df2["close"] += 1.0
        df2.to_parquet(d / "train.parquet")
        assert panel_fingerprint(d)["digest"] != first["digest"]

        state = repo_state(REPO)
        assert set(state) >= {"commit", "branch", "dirty"}
        assert state["commit"] == "" or len(state["commit"]) == 40


class TestRaggedTail:
    def _panel(self, last_bar_by_name: dict) -> pd.DataFrame:
        parts = []
        for secid, last in last_bar_by_name.items():
            idx = pd.date_range("2026-05-01", last, freq="B")
            parts.append(pd.DataFrame({"close": np.arange(len(idx), dtype=float)},
                                      index=pd.MultiIndex.from_arrays(
                                          [idx, [secid] * len(idx)],
                                          names=["begin", "secid"])))
        return pd.concat(parts).sort_index()

    def test_tail_held_by_one_source_is_dropped(self):
        from build_panel import _trim_ragged_tail
        primary = pd.Timestamp("2026-06-01")
        panel = self._panel({"GAZP": primary, "SBER": primary,
                             "TGKA": pd.Timestamp("2026-07-27")})
        trimmed = _trim_ragged_tail(panel, primary)
        assert trimmed.index.get_level_values("begin").max() == primary
        assert set(trimmed.index.get_level_values("secid")) == {"GAZP", "SBER", "TGKA"}

    def test_aligned_sources_are_left_alone(self):
        from build_panel import _trim_ragged_tail
        last = pd.Timestamp("2026-06-01")
        panel = self._panel({"GAZP": last, "TGKA": last})
        assert len(_trim_ragged_tail(panel, last)) == len(panel)
