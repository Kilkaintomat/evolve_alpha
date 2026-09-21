"""Стадия 2 на вырезанных окнах (В-1.5, В-1.6): окно допуска и ряд FIT.

Проверяется проводка, а не статистика: без ALPHA_FIT_EXCLUDE поведение стадии 2 обязано
остаться прежним (отчёты старых прогонов воспроизводятся), а с вырезом окно допуска
становится объединением дыр, ряд FIT для stab9y — окном обучения без дыр, и пролёт книги
растягивается на весь вырез.

`GATE_START`/`GATE_END`/`FIT_END` в `scripts/run_stage2.py` вычисляются на импорте, как и
константы `foundation.splits`, поэтому каждая проверка идёт в своём подпроцессе. С
10.09.2026 они псевдонимы одного объекта `GEOM` (foundation.block_geometry.BlockGeometry),
который один читает окружение; тестовое окно кампании (ALPHA_CAMPAIGN_TEST) обязано не
пересекаться с дырами — иначе импорт падает (ошибка exp_902).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]

PROBE = r"""
import json, sys
sys.path.insert(0, "src"); sys.path.insert(0, "scripts")
import run_stage2 as s2
print("@@" + json.dumps({
    "gate_start": str(s2.GATE_START.date()),
    "gate_end": str(s2.GATE_END.date()),
    "fit_end": str(s2.FIT_END.date()),
    "n_windows": len(s2.GATE_WINDOWS),
    "embargo": s2.GATE_EMBARGO,
    "gate_panel": s2.gate_panel_name(s2.GATE_START),
    "n_blocks": s2.GEOM.n_blocks,
    "campaign_test": s2.GEOM.describe()["campaign_test"],
}))
"""


def _probe(env_extra: dict[str, str]) -> dict:
    env = {**os.environ, "PYTHONPATH": "src", **env_extra}
    out = subprocess.run([sys.executable, "-c", PROBE], cwd=ROOT, env=env,
                         capture_output=True, text=True)
    line = next((l for l in out.stdout.splitlines() if l.startswith("@@")), None)
    if line is None:  # pragma: no cover - диагностика падения импорта
        raise AssertionError(f"проба не отдала результат:\n{out.stdout}\n{out.stderr}")
    return json.loads(line[2:])


SPEC_11Y = ",".join(f"{y}-04-01:{y}-06-09" for y in range(2014, 2025))   # 10 недель на год


class TestDefaultContourUnchanged:
    """Без выреза стадия 2 обязана остаться ровно той же: П-7, окно допуска 2023-2024."""

    def test_gate_window_is_the_p7_admission_window(self):
        got = _probe({"ALPHA_FIT_EXCLUDE": ""})
        assert got["gate_start"] == "2023-01-01"
        assert got["gate_end"] == "2024-12-31"
        assert got["n_windows"] == 0

    def test_fit_end_is_train_end(self):
        assert _probe({"ALPHA_FIT_EXCLUDE": ""})["fit_end"] == "2022-12-31"

    def test_gate_panel_stays_val(self):
        assert _probe({"ALPHA_FIT_EXCLUDE": ""})["gate_panel"] == "val"

    def test_fitness_end_alone_does_not_move_the_fit_span(self):
        """ALPHA_FITNESS_END в окружении не должен менять стадию 2 без выреза."""
        got = _probe({"ALPHA_FIT_EXCLUDE": "", "ALPHA_FITNESS_END": "2024-12-31"})
        assert got["fit_end"] == "2022-12-31"


class TestCutoutContour:
    def test_gate_span_covers_the_whole_cutout(self):
        got = _probe({"ALPHA_FIT_EXCLUDE": SPEC_11Y})
        assert got["n_windows"] == 11
        assert got["gate_start"] == "2014-04-01"
        assert got["gate_end"] == "2024-06-09"

    def test_early_gate_span_switches_the_physical_panel_to_train_val(self):
        """gate_panel_name обязан отдать train_val: одной val.parquet 2014 год не покрыть."""
        assert _probe({"ALPHA_FIT_EXCLUDE": SPEC_11Y})["gate_panel"] == "train_val"

    def test_fit_end_follows_the_evolution_window(self):
        got = _probe({"ALPHA_FIT_EXCLUDE": SPEC_11Y, "ALPHA_FITNESS_END": "2024-12-31"})
        assert got["fit_end"] == "2024-12-31"

    def test_empty_fitness_end_means_no_cut_at_all(self):
        got = _probe({"ALPHA_FIT_EXCLUDE": SPEC_11Y, "ALPHA_FITNESS_END": ""})
        assert got["fit_end"] == "2024-12-31"          # до конца окна допуска П-7

    def test_fit_end_defaults_to_train_end_when_unset(self):
        env = {"ALPHA_FIT_EXCLUDE": SPEC_11Y}
        os.environ.pop("ALPHA_FITNESS_END", None)
        assert _probe(env)["fit_end"] == "2022-12-31"

    def test_embargo_is_picked_up(self):
        got = _probe({"ALPHA_FIT_EXCLUDE": SPEC_11Y, "ALPHA_FIT_EXCLUDE_EMBARGO": "5"})
        assert got["embargo"] == 5

    def test_malformed_spec_fails_the_import_loudly(self):
        env = {**os.environ, "PYTHONPATH": "src", "ALPHA_FIT_EXCLUDE": "2014-04"}
        out = subprocess.run([sys.executable, "-c", PROBE], cwd=ROOT, env=env,
                             capture_output=True, text=True)
        assert out.returncode != 0
        assert "bad exclude window" in out.stderr


class TestGateAndFitDatesAreDisjoint:
    """Ключевое свойство: гейты судят по барам, которых нет в ряду FIT, и наоборот."""

    def test_gate_dates_and_fit_dates_do_not_intersect(self):
        from foundation.splits import (exclude_window_dates, hidden_mask,
                                       parse_exclude_windows)

        dates = pd.bdate_range("2013-01-01", "2024-12-31")
        windows = parse_exclude_windows(SPEC_11Y)
        gate = exclude_window_dates(dates, windows)
        fit = dates[(dates >= pd.Timestamp("2014-01-01"))
                    & (dates <= pd.Timestamp("2024-12-31"))]
        fit = fit[~hidden_mask(fit, windows, embargo_bars=0)]
        assert len(gate.intersection(fit)) == 0
        assert len(gate) > 0 and len(fit) > 0

    def test_embargo_widens_only_the_fit_side(self):
        from foundation.splits import (exclude_window_dates, hidden_mask,
                                       parse_exclude_windows)

        dates = pd.bdate_range("2013-01-01", "2024-12-31")
        windows = parse_exclude_windows(SPEC_11Y)
        gate = exclude_window_dates(dates, windows)
        fit0 = dates[~hidden_mask(dates, windows, embargo_bars=0)]
        fit5 = dates[~hidden_mask(dates, windows, embargo_bars=5)]
        assert len(fit5) < len(fit0)
        assert len(exclude_window_dates(dates, windows)) == len(gate)   # окно допуска то же


class TestCampaignTestLock:
    def test_hole_inside_the_campaign_test_window_fails_the_import(self):
        env = {**os.environ, "PYTHONPATH": "src", "ALPHA_FIT_EXCLUDE": SPEC_11Y,
               "ALPHA_CAMPAIGN_TEST": "2023-01-01:2024-12-31"}
        out = subprocess.run([sys.executable, "-c", PROBE], cwd=ROOT, env=env,
                             capture_output=True, text=True)
        assert out.returncode != 0
        assert "тестовом окне кампании" in out.stderr

    def test_declared_window_is_carried_in_the_geometry(self):
        spec9 = ",".join(f"{y}-04-01:{y}-06-09" for y in range(2014, 2023))
        got = _probe({"ALPHA_FIT_EXCLUDE": spec9,
                      "ALPHA_CAMPAIGN_TEST": "2023-01-01:2024-12-31"})
        assert got["campaign_test"] == ["2023-01-01", "2024-12-31"]
        assert got["n_blocks"] == 9

    def test_flat_contour_carries_no_blocks(self):
        got = _probe({"ALPHA_FIT_EXCLUDE": ""})
        assert got["n_blocks"] == 0 and got["campaign_test"] is None
