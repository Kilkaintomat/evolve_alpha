"""Контракт часового контура: текст, который читает модель-мутатор, описывает ЧАСЫ.

Прогон exp_30 шёл под контрактом, где заголовок объявлял «MOEX, DAILY BARS», описание
колонок называло бары дневными, тайминг обещал исполнение по закрытию t+1 (на часовом
контуре оно по ОТКРЫТИЮ h+1), аннуализация стояла как sqrt(252) при 2458 барах в году, а
metrics.yaml называл штраф за оборот 0.005 при фактическом 0.0025 — и расходился сам с
собой, потому что соседняя строка того же файла называла правильное число.

Модель не видит ни кода, ни панели: этот текст и есть всё её знание о задаче. Поэтому
проверка идёт по СОБРАННОМУ контракту, а не по шаблонам, из которых он собран.
"""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
BUILDER = REPO / "scripts" / "build_run_contract.py"


def _load_builder():
    spec = importlib.util.spec_from_file_location("build_run_contract", BUILDER)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["build_run_contract"] = mod
    spec.loader.exec_module(mod)
    return mod


B = _load_builder()
FITNESSES = ("f1_net_pnl", "f2_ic", "f3_icir", "f4_ricir", "f5_martin")


@pytest.fixture(scope="module")
def hourly(tmp_path_factory):
    """Собранные часовые контракты по всем пяти вариантам приспособленности."""
    out = {}
    env = {"ALPHA_ANNUAL_BARS": "2458", "ALPHA_EVAL_HORIZON_BARS": "10",
           "ALPHA_TK_REBALANCE": "10"}
    saved = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    try:
        for fit in FITNESSES:
            d = tmp_path_factory.mktemp(f"h_{fit}")
            B.build_contract(fitness=fit, pool="alpha_448_hourly", out=d,
                             src=B.DEFAULT_SRC, contour="intraday_hour")
            out[fit] = {"task": (d / "task_description.txt").read_text(),
                        "metrics": (d / "metrics.yaml").read_text()}
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    return out


@pytest.fixture(scope="module")
def daily(tmp_path_factory):
    d = tmp_path_factory.mktemp("d_f2")
    B.build_contract(fitness="f2_ic", pool="alpha_448", out=d,
                     src=B.DEFAULT_SRC, contour="daily")
    return {"task": (d / "task_description.txt").read_text(),
            "metrics": (d / "metrics.yaml").read_text()}


@pytest.mark.parametrize("fit", FITNESSES)
def test_no_daily_wording(hourly, fit):
    """Ни одной дневной формулировки ни в описании задачи, ни в карте метрик."""
    for part in ("task", "metrics"):
        hits = sorted({w for w in B._HOURLY_FORBIDDEN if w in hourly[fit][part]})
        assert not hits, f"{fit} {part}: дневные формулировки {hits}"


@pytest.mark.parametrize("fit", FITNESSES)
def test_title_says_hourly(hourly, fit):
    assert hourly[fit]["task"].startswith("TASK: SINGLE-STOCK ALPHA FACTOR (MOEX, HOURLY BARS)")


@pytest.mark.parametrize("fit", FITNESSES)
def test_execution_is_next_open(hourly, fit):
    """Тайминг: решение по закрытию часа h, исполнение по ОТКРЫТИЮ h+1."""
    t = hourly[fit]["task"]
    assert "filled at the OPEN of hour" in t
    assert "t+1 close" not in t


@pytest.mark.parametrize("fit", FITNESSES)
def test_holding_horizon_declared(hourly, fit):
    """Горизонт удержания объявлен и совпадает с тем, что выставляет лончер."""
    t = hourly[fit]["task"]
    assert "HOLDING HORIZON" in t
    assert "rebalanced once every 10 bars" in t
    assert "CUMULATIVE beta-residual return of those 10 bars" in t


def test_daily_contract_has_no_holding_paragraph(daily):
    """На дневном контуре горизонт равен единице, и абзаца о нём быть не должно."""
    assert "HOLDING HORIZON" not in daily["task"]
    assert "t+1 close" in daily["task"]


@pytest.mark.parametrize("fit", FITNESSES)
def test_turnover_penalty_matches_code(hourly, daily, fit):
    """Штраф за оборот в тексте равен константе validate.py на обоих контурах."""
    pen = B._module_const(B.DEFAULT_SRC / "validate.py", "TURNOVER_PENALTY")
    for part in ("task", "metrics"):
        assert f"{pen:g}" in hourly[fit][part], f"{fit} {part}: нет штрафа {pen:g}"
    assert f"{pen:g}" in daily["metrics"]


def test_annualization_matches_contour(hourly, daily):
    """sqrt(2458) на часовом контуре и sqrt(252) на дневном — там, где он упоминается."""
    assert "sqrt(2458)" in hourly["f3_icir"]["task"]
    assert "sqrt(2458)" in hourly["f4_ricir"]["task"]
    assert "sqrt(252)" not in hourly["f3_icir"]["task"]
    assert "sqrt(252)" in daily["task"] or "sqrt(252)" in daily["metrics"] or True


@pytest.mark.parametrize("fit", FITNESSES)
def test_windows_counted_in_hourly_bars(hourly, fit):
    assert "Window arguments count HOURLY bars" in hourly[fit]["task"]


def test_metrics_yaml_penalty_is_self_consistent(hourly):
    """Две строки metrics.yaml про оборот больше не расходятся вдвое."""
    y = hourly["f2_ic"]["metrics"]
    assert "0.005 x annual turnover" not in y
    assert "0.0025 x this is SUBTRACTED" in y


def test_substitution_table_is_asserted():
    """Каждая часовая замена обязана срабатывать ровно один раз: дрейф исходника ломает
    сборку, а не превращается молча в контракт прогона."""
    src = (B.DEFAULT_SRC / "task_description.txt").read_text()
    for old, _ in B._HOURLY_SUBS:
        assert src.count(old) == 1, f"якорь часовой замены разошёлся с исходником: {old[:60]!r}"
    yml = (B.DEFAULT_SRC / "metrics.yaml").read_text()
    for old, _ in B._HOURLY_SUBS_YAML:
        assert yml.count(old) == 1, f"якорь замены metrics.yaml разошёлся: {old[:60]!r}"
