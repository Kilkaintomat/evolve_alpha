"""Розыгрыш окон выреза (стадия 0 задачи В-1) и его манифест.

Проверяется то, на чём держится воспроизводимость: одно семя — один и тот же вырез;
окна лежат внутри своих лет; смыкание через границу года видно в манифесте, а не
прячется; строка ALPHA_FIT_EXCLUDE разбирается тем же parse_exclude_windows, который
применяет build_context.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from foundation.splits import parse_exclude_windows

ROOT = Path(__file__).resolve().parents[1]


def _load_module():
    spec = importlib.util.spec_from_file_location(
        "cutout_windows", ROOT / "scripts" / "cutout_windows.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cw = _load_module()
DATES = pd.bdate_range("2013-01-01", "2024-12-31")
YEARS = list(range(2014, 2025))


class TestDrawYear:
    def test_glued_gives_one_block_of_ten_weeks(self):
        rng = np.random.default_rng(7)
        (lo, hi), = cw.draw_year(rng, 2017, variant="glued", cross_year=False)
        assert lo.year == hi.year == 2017
        assert (hi - lo).days == 7 * 10 - 1
        assert lo.dayofweek == 0 and hi.dayofweek == 6      # понедельник .. воскресенье

    def test_glued_without_cross_year_never_leaves_the_year(self):
        for seed in range(50):
            (lo, hi), = cw.draw_year(np.random.default_rng(seed), 2019,
                                     variant="glued", cross_year=False)
            assert lo.year == hi.year == 2019

    def test_glued_with_cross_year_can_leave_the_year(self):
        years = {cw.draw_year(np.random.default_rng(s), 2019, variant="glued",
                              cross_year=True)[0][1].year for s in range(200)}
        assert years == {2019, 2020}

    def test_separate_gives_ten_distinct_single_weeks(self):
        got = cw.draw_year(np.random.default_rng(3), 2016, variant="separate",
                           cross_year=False)
        assert len(got) == 10
        assert len({lo for lo, _ in got}) == 10
        for lo, hi in got:
            assert (hi - lo).days == 6 and lo.year == 2016

    def test_week_count_is_configurable(self):
        (lo, hi), = cw.draw_year(np.random.default_rng(1), 2018, variant="glued",
                                 cross_year=False, weeks=4)
        assert (hi - lo).days == 7 * 4 - 1

    def test_unknown_variant_raises(self):
        with pytest.raises(ValueError):
            cw.draw_year(np.random.default_rng(0), 2016, variant="stripes",
                         cross_year=False)


class TestMergeTouching:
    def test_touching_windows_merge_into_one_hole(self):
        got = cw.merge_touching([(pd.Timestamp("2019-10-01"), pd.Timestamp("2019-12-31")),
                                 (pd.Timestamp("2020-01-01"), pd.Timestamp("2020-03-31"))])
        assert got == [(pd.Timestamp("2019-10-01"), pd.Timestamp("2020-03-31"))]

    def test_separated_windows_stay_apart(self):
        pair = [(pd.Timestamp("2019-01-01"), pd.Timestamp("2019-03-31")),
                (pd.Timestamp("2019-07-01"), pd.Timestamp("2019-09-30"))]
        assert cw.merge_touching(pair) == pair


class TestManifest:
    def test_same_seed_gives_the_same_draw(self):
        a = cw.build_manifest(seed=11, variant="glued", years=YEARS, cross_year=False,
                              embargo_bars=0, dates=DATES)
        b = cw.build_manifest(seed=11, variant="glued", years=YEARS, cross_year=False,
                              embargo_bars=0, dates=DATES)
        assert a == b

    def test_different_seed_gives_a_different_draw(self):
        a = cw.build_manifest(seed=11, variant="glued", years=YEARS, cross_year=False,
                              embargo_bars=0, dates=DATES)
        b = cw.build_manifest(seed=12, variant="glued", years=YEARS, cross_year=False,
                              embargo_bars=0, dates=DATES)
        assert a["alpha_fit_exclude"] != b["alpha_fit_exclude"]

    def test_spec_parses_with_the_production_parser(self):
        m = cw.build_manifest(seed=5, variant="glued", years=YEARS, cross_year=False,
                              embargo_bars=0, dates=DATES)
        windows = parse_exclude_windows(m["alpha_fit_exclude"])
        assert len(windows) == m["holes_after_merge"]

    def test_glued_draws_one_window_per_year(self):
        m = cw.build_manifest(seed=2, variant="glued", years=YEARS, cross_year=False,
                              embargo_bars=0, dates=DATES)
        assert m["holes_drawn"] == len(YEARS)
        assert m["holes_after_merge"] <= len(YEARS)

    def test_separate_weeks_that_touch_are_merged_and_reported(self):
        """Две соседние недели одного года — одна дыра, и расхождение видно в манифесте."""
        merged = [cw.build_manifest(seed=s, variant="separate", years=YEARS,
                                    cross_year=False, embargo_bars=0, dates=DATES)
                  for s in range(10)]
        touched = [m for m in merged if m["holes_after_merge"] < m["holes_drawn"]]
        assert touched, "ни один розыгрыш не дал смыкания: тест перестал что-то проверять"
        for m in touched:
            windows = parse_exclude_windows(m["alpha_fit_exclude"])
            assert len(windows) == m["holes_after_merge"] < m["holes_drawn"]

    def test_separate_draws_ten_holes_per_year(self):
        m = cw.build_manifest(seed=2, variant="separate", years=YEARS, cross_year=False,
                              embargo_bars=0, dates=DATES)
        assert m["holes_drawn"] == 10 * len(YEARS)

    def test_trimmed_gate_loses_two_bars_per_hole(self):
        m = cw.build_manifest(seed=4, variant="glued", years=YEARS, cross_year=False,
                              embargo_bars=0, dates=DATES)
        assert (m["gate_bars_total"] - m["gate_bars_trimmed_total"]
                == 2 * m["holes_after_merge"])

    def test_gate_window_is_about_fifty_bars_per_year(self):
        m = cw.build_manifest(seed=9, variant="glued", years=YEARS, cross_year=False,
                              embargo_bars=0, dates=DATES)
        per_year = m["gate_bars_total"] / len(YEARS)
        assert 45 <= per_year <= 52          # десять недель рабочих дней

    def test_glued_and_separate_give_the_same_gate_size(self):
        """Форма окон меняется, суммарный размер окна допуска — нет (10 недель в год)."""
        glued = cw.build_manifest(seed=6, variant="glued", years=YEARS, cross_year=False,
                                  embargo_bars=0, dates=DATES)
        sep = cw.build_manifest(seed=6, variant="separate", years=YEARS, cross_year=False,
                                embargo_bars=0, dates=DATES)
        assert abs(glued["gate_bars_total"] - sep["gate_bars_total"]) < 25

    def test_holes_carry_ranges_and_fingerprints(self):
        m = cw.build_manifest(seed=1, variant="glued", years=YEARS, cross_year=False,
                              embargo_bars=0, dates=DATES)
        for h in m["holes"]:
            assert len(h["dates_sha256"]) == 64
            assert h["bars"] > 0 and h["first_bar"] <= h["last_bar"]
