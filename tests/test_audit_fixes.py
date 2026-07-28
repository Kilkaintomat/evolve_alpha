"""Правки отчёта об аудите (docs/fitness_and_selection_audit.pdf, 2026-07-28).

Файл собирает проверки по номерам правок: П-7 (границы окон и пропуск на границе),
П-21 (комбайнер зафиксирован до прогонов). Проверки остальных правок добавляются сюда
же по мере внедрения, чтобы у каждой был один адрес.
"""
from __future__ import annotations

import pandas as pd
import pytest

from foundation import splits as S
from foundation.eval_protocol import EVAL_PROTOCOL, trim_window_tail


class TestP7Windows:
    def test_three_windows_do_not_overlap(self):
        assert S.SIM_START < S.TRAIN_END < S.VAL_START < S.VAL_END < S.TEST_START
        assert (S.TRAIN_END + pd.Timedelta("1D")) == S.VAL_START
        assert (S.VAL_END + pd.Timedelta("1D")) == S.TEST_START

    def test_2022_break_sits_inside_the_training_window(self):
        # П-7: окно допуска не должно стоять на структурном разрыве
        break_day = pd.Timestamp("2022-02-24")
        assert S.SIM_START < break_day < S.TRAIN_END

    def test_window_lengths_are_two_years_each(self):
        assert 700 <= (S.VAL_END - S.VAL_START).days <= 740
        assert (S.TRAIN_END - S.SIM_START).days > 8 * 365

    def test_gate_window_is_one_window(self):
        # гонка комбайнера убрана, значит делить окно допуска не на что (П-21)
        assert S.GATE_START == S.VAL_START and S.GATE_END == S.VAL_END


class TestBoundarySkip:
    def test_skip_is_two_bars(self):
        assert EVAL_PROTOCOL.boundary_skip_bars == 2
        assert (EVAL_PROTOCOL.boundary_skip_bars
                == EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars)

    def test_trim_drops_exactly_the_tail(self):
        idx = pd.bdate_range("2023-01-02", periods=50)
        out = trim_window_tail(idx)
        assert len(out) == len(idx) - 2
        assert out[0] == idx[0] and out[-1] == idx[-3]

    def test_trim_is_a_noop_on_a_short_window(self):
        idx = pd.bdate_range("2023-01-02", periods=2)
        assert len(trim_window_tail(idx)) == 2


class TestP21Combiner:
    def _stage3(self):
        import importlib.util
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        spec = importlib.util.spec_from_file_location(
            "run_stage3_p21", root / "scripts" / "run_stage3.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def _wides(self):
        dates = pd.bdate_range("2023-01-02", periods=8)
        cols = ["A", "B", "C", "D"]
        a = pd.DataFrame([[1.0, 2.0, 3.0, 4.0]] * len(dates), index=dates, columns=cols)
        b = pd.DataFrame([[4.0, 3.0, 2.0, 1.0]] * len(dates), index=dates, columns=cols)
        return {"fa": a, "fb": b}

    def test_equal_rank_ignores_weight_magnitude(self):
        mod = self._stage3()
        wides = self._wides()
        big = mod._composite_on_panel("equal_rank", None, {}, {"fa": 9.0, "fb": 0.1}, None,
                                      wides=wides)
        small = mod._composite_on_panel("equal_rank", None, {}, {"fa": 0.2, "fb": 5.0}, None,
                                        wides=wides)
        pd.testing.assert_frame_equal(big, small)

    def test_equal_rank_uses_the_sign(self):
        mod = self._stage3()
        wides = self._wides()
        plus = mod._composite_on_panel("equal_rank", None, {}, {"fa": 1.0, "fb": 1.0}, None,
                                       wides=wides)
        flipped = mod._composite_on_panel("equal_rank", None, {}, {"fa": 1.0, "fb": -1.0},
                                          None, wides=wides)
        # fa и fb противоположны: при одинаковых знаках композит вырождается в ноль,
        # при развороте знака второго они складываются
        assert plus.abs().to_numpy().max() < 1e-12
        assert flipped.abs().to_numpy().max() > 0.1

    def test_no_race_arguments(self):
        mod = self._stage3()
        import inspect
        src = inspect.getsource(mod)
        assert "--full-race" not in src
        assert "combiner_val_scores" not in src
