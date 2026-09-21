"""Вырез окон из окна обучения: эволюция не должна видеть вырезанные бары.

Задача В-1: прогнать эволюцию так, чтобы часть окна обучения была ей недоступна, а новое
окно допуска собиралось ровно из этих кусков. Тесты фиксируют контракт:

  * ALPHA_FIT_EXCLUDE вырезает окна из панели ДО передачи её в entrypoint/validate;
  * train и «дыры» не пересекаются и вместе дают исходную панель;
  * эмбарго расширяет то, что скрыто ОТ ЭВОЛЮЦИИ, и НЕ расширяет окно допуска;
  * опечатка в спецификации падает громко, а не превращается в прогон без выреза.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from foundation.splits import (
    drop_exclude_windows,
    exclude_embargo_from_env,
    exclude_window_dates,
    exclude_windows_from_env,
    hidden_mask,
    in_windows,
    keep_exclude_windows,
    parse_exclude_windows,
)


def _panel(start: str = "2013-01-01", periods: int = 900) -> pd.DataFrame:
    """Мини-панель (begin, secid) с двумя бумагами — форма как у настоящей."""
    dates = pd.bdate_range(start, periods=periods, name="begin")
    idx = pd.MultiIndex.from_product([dates, ["AAA", "BBB"]], names=["begin", "secid"])
    rng = np.random.default_rng(0)
    return pd.DataFrame({"ret": rng.normal(0, 0.01, len(idx))}, index=idx)


class TestParseExcludeWindows:
    def test_month_form_expands_to_whole_months(self):
        (lo, hi), = parse_exclude_windows("2013-04:2013-06")
        assert (lo, hi) == (pd.Timestamp("2013-04-01"), pd.Timestamp("2013-06-30"))

    def test_day_form_is_taken_literally(self):
        (lo, hi), = parse_exclude_windows("2015-03-10:2015-05-20")
        assert (lo, hi) == (pd.Timestamp("2015-03-10"), pd.Timestamp("2015-05-20"))

    def test_empty_spec_excludes_nothing(self):
        assert parse_exclude_windows("") == []
        assert parse_exclude_windows("  ,  ") == []

    def test_windows_are_sorted(self):
        got = parse_exclude_windows("2014-07:2014-09,2013-04:2013-06")
        assert [lo.year for lo, _ in got] == [2013, 2014]

    @pytest.mark.parametrize("spec", [
        "2013-04",                              # нет второй границы
        "2013/04:2013/06",                      # чужой разделитель
        "2013-06:2013-04",                      # конец раньше начала
        "2013-04:2013-06,2013-05:2013-07",      # окна пересекаются
    ])
    def test_malformed_spec_raises(self, spec):
        with pytest.raises(ValueError):
            parse_exclude_windows(spec)


class TestSplitPanel:
    def test_train_and_holes_are_disjoint_and_exhaustive(self):
        panel = _panel()
        windows = parse_exclude_windows("2013-04:2013-06,2014-07:2014-09")
        seen, holes = drop_exclude_windows(panel, windows), keep_exclude_windows(panel, windows)

        assert len(seen) + len(holes) == len(panel)
        assert seen.index.intersection(holes.index).empty
        assert holes.index.union(seen.index).equals(panel.index.sort_values())

    def test_holes_contain_exactly_the_requested_months(self):
        windows = parse_exclude_windows("2013-04:2013-06")
        holes = keep_exclude_windows(_panel(), windows)
        months = {(d.year, d.month) for d in holes.index.get_level_values("begin")}
        assert months == {(2013, 4), (2013, 5), (2013, 6)}

    def test_no_windows_keeps_panel_untouched(self):
        panel = _panel()
        assert drop_exclude_windows(panel, []).equals(panel)
        assert keep_exclude_windows(panel, []).empty


class TestEmbargo:
    """Эмбарго скрывает БОЛЬШЕ от эволюции и НЕ добавляет баров в окно допуска."""

    def test_embargo_hides_extra_bars_from_evolution(self):
        panel = _panel()
        windows = parse_exclude_windows("2013-04:2013-06")
        plain = drop_exclude_windows(panel, windows)
        with_emb = drop_exclude_windows(panel, windows, embargo_bars=5)
        # 5 баров слева + 5 справа, по две бумаги на бар
        assert len(plain) - len(with_emb) == 10 * 2

    def test_embargo_does_not_widen_the_gate_window(self):
        panel = _panel()
        windows = parse_exclude_windows("2013-04:2013-06")
        gate = keep_exclude_windows(panel, windows)
        months = {(d.year, d.month) for d in gate.index.get_level_values("begin")}
        assert months == {(2013, 4), (2013, 5), (2013, 6)}

    def test_zero_embargo_is_identical_to_no_embargo(self):
        panel = _panel()
        windows = parse_exclude_windows("2014-07:2014-09")
        assert drop_exclude_windows(panel, windows, embargo_bars=0).equals(
            drop_exclude_windows(panel, windows))

    def test_hidden_mask_grows_symmetrically(self):
        dates = pd.bdate_range("2013-01-01", periods=200)
        windows = parse_exclude_windows("2013-04:2013-04")
        base = in_windows(dates, windows)
        grown = hidden_mask(dates, windows, embargo_bars=3)
        assert grown.sum() == base.sum() + 6
        assert (grown | base == grown).all()

    def test_negative_embargo_raises(self, monkeypatch):
        monkeypatch.setenv("ALPHA_FIT_EXCLUDE_EMBARGO", "-1")
        with pytest.raises(ValueError):
            exclude_embargo_from_env()


class TestGateWindowDates:
    """Окно допуска из дыр: хвост режется у КАЖДОЙ дыры, а не у склейки."""

    def test_tail_is_trimmed_per_hole(self):
        dates = pd.bdate_range("2013-01-01", periods=900)
        windows = parse_exclude_windows("2013-04:2013-06,2014-07:2014-09")
        raw = in_windows(dates, windows).sum()
        got = exclude_window_dates(dates, windows)
        assert len(got) == raw - 2 * 2          # два бара на каждую из двух дыр
        assert in_windows(got, windows).all()   # ни одного лишнего бара

    def test_result_is_sorted_and_unique(self):
        dates = pd.bdate_range("2013-01-01", periods=900)
        windows = parse_exclude_windows("2014-07:2014-09,2013-04:2013-06")
        got = exclude_window_dates(dates, windows)
        assert got.is_monotonic_increasing and got.is_unique

    def test_no_windows_gives_empty(self):
        dates = pd.bdate_range("2013-01-01", periods=10)
        assert len(exclude_window_dates(dates, [])) == 0


class TestBuildContextHidesExcludedBars:
    """Главный контракт: вырезанный бар не доходит до кандидатского кода."""

    @staticmethod
    def _patch_loader(monkeypatch, panel):
        import foundation.panel_loader as pl
        monkeypatch.setattr(pl, "load_panel", lambda *a, **k: panel)

    def test_excluded_bars_never_reach_the_candidate(self, monkeypatch):
        panel = _panel()
        self._patch_loader(monkeypatch, panel)
        monkeypatch.setenv("ALPHA_FIT_EXCLUDE", "2013-04:2013-06,2014-07:2014-09")
        monkeypatch.setenv("ALPHA_FITNESS_END", "")

        import alpha_factors.context as ctx
        monkeypatch.setattr(ctx, "FITNESS_END", "")
        seen = ctx.build_context()

        begins = pd.DatetimeIndex(seen.index.get_level_values("begin"))
        windows = parse_exclude_windows("2013-04:2013-06,2014-07:2014-09")
        assert not in_windows(begins, windows).any()
        assert len(seen) < len(panel)          # вырез действительно что-то убрал

    def test_embargo_from_env_is_applied(self, monkeypatch):
        panel = _panel()
        self._patch_loader(monkeypatch, panel)
        monkeypatch.setenv("ALPHA_FIT_EXCLUDE", "2013-04:2013-06")
        monkeypatch.setenv("ALPHA_FIT_EXCLUDE_EMBARGO", "4")

        import alpha_factors.context as ctx
        monkeypatch.setattr(ctx, "FITNESS_END", "")
        with_emb = len(ctx.build_context())

        monkeypatch.setenv("ALPHA_FIT_EXCLUDE_EMBARGO", "0")
        assert len(ctx.build_context()) - with_emb == 8 * 2

    def test_disabled_exclusion_is_a_no_op(self, monkeypatch):
        """Регрессия: без переменной поведение прежнее, exp11/exp12 сопоставимы."""
        panel = _panel()
        self._patch_loader(monkeypatch, panel)
        monkeypatch.delenv("ALPHA_FIT_EXCLUDE", raising=False)

        import alpha_factors.context as ctx
        monkeypatch.setattr(ctx, "FITNESS_END", "")
        assert len(ctx.build_context()) == len(panel)

    def test_bad_spec_fails_loud_instead_of_running_on_full_train(self, monkeypatch):
        """Опечатка в окне не должна тихо превратиться в прогон без выреза."""
        self._patch_loader(monkeypatch, _panel())
        monkeypatch.setenv("ALPHA_FIT_EXCLUDE", "2013-04")

        import alpha_factors.context as ctx
        monkeypatch.setattr(ctx, "FITNESS_END", "")
        with pytest.raises(ValueError):
            ctx.build_context()

    def test_env_is_read_per_call_not_at_import(self, monkeypatch):
        """FITNESS_END читается на импорте, вырез — нет: это разное поведение нарочно."""
        monkeypatch.setenv("ALPHA_FIT_EXCLUDE", "2013-04:2013-06")
        assert len(exclude_windows_from_env()) == 1
        monkeypatch.delenv("ALPHA_FIT_EXCLUDE")
        assert exclude_windows_from_env() == []
