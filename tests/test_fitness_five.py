"""Пять канонических функций приспособленности (Э-3) и общий регуляризатор оборота (П-18).

Заменяет tests/test_fitness_tk.py: член Ulcer убран (П-1), варианты tk_pnl_ulcer и
tk_martin вместе с ALPHA_ULCER_LAMBDA удалены, набор функций оценки сведён к пяти формулам.
Импорт валидатора идёт в подпроцессе: модуль читает окружение на импорте, и подмена
переменной внутри сессии pytest протекала бы в другие тесты.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIVE = ["f1_net_pnl", "f2_ic", "f3_icir", "f4_ricir", "f5_martin"]


def _import_validate(metric):
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    if metric is None:
        env.pop("ALPHA_FITNESS_METRIC", None)
    else:
        env["ALPHA_FITNESS_METRIC"] = metric
    code = ("import alpha_factors.validate as v;"
            "print(v.FITNESS_METRIC, sorted(v._VALID_FITNESS))")
    return subprocess.run([sys.executable, "-c", code], env=env,
                          capture_output=True, text=True)


def test_unknown_metric_raises_at_import():
    r = _import_validate("bogus_metric")
    assert r.returncode != 0
    assert "not a recognized fitness metric" in r.stderr


@pytest.mark.parametrize("metric", FIVE)
def test_each_of_the_five_imports(metric):
    r = _import_validate(metric)
    assert r.returncode == 0, r.stderr
    assert r.stdout.split()[0] == metric


@pytest.mark.parametrize("removed", ["tk_pnl_ulcer", "tk_martin", "calmar", "sharpe", "sortino"])
def test_removed_fitness_names_are_rejected(removed):
    """П-1 и решение от 2026-07-28: старые ключи больше не задают функцию оценки."""
    r = _import_validate(removed)
    assert r.returncode != 0
    assert "not a recognized fitness metric" in r.stderr


@pytest.mark.parametrize("alias,canonical", [
    ("ricir", "f4_ricir"), ("rank_ic", "f2_ic"), ("net_pnl", "f1_net_pnl"),
    ("martin", "f5_martin"), ("icir", "f3_icir"), ("f1", "f1_net_pnl"),
])
def test_aliases_resolve(alias, canonical):
    r = _import_validate(alias)
    assert r.returncode == 0, r.stderr
    assert r.stdout.split()[0] == canonical


def test_valid_set_is_exactly_five():
    r = _import_validate(None)
    assert r.returncode == 0, r.stderr
    printed = r.stdout.split("[", 1)[1].rstrip("]\n")
    names = [s.strip().strip("'") for s in printed.split(",")]
    assert names == FIVE


def test_launcher_reads_the_same_set():
    """Лончер печатает набор функций оценки из validate.py: источник правды один."""
    src = (ROOT / "scripts" / "run_alpha.sh").read_text()
    assert "_VALID_FITNESS" in src
    assert "--ulcer-lambda" not in src and "ALPHA_ULCER_LAMBDA" not in src
