"""Тесты дисциплины exp31_score_smoothing (все четыре — гейт, не диагностика).

1. Паритет span=1: обе реализации побитово воспроизводят exp30_extended_rankers
   на всех четырёх руках и пяти окнах эталона PARITY_WINDOWS (медленный, требует
   панели). Описательное окно w2025only эталона в exp30 не имеет и в паритет
   не входит — см. docs/protocol/exp31_score_smoothing_addendum_w2025.md.
2. Причинность сглаживания: бар t не зависит ни от одного бара > t.
3. Правило выбора span не читает доходности: сигнатура, AST, поведение.
4. Предохранитель записи: пять замороженных каталогов поднимают SystemExit.

Запуск: PYTHONPATH=src .venv/bin/python -m pytest tests/test_exp31_score_smoothing.py -q
"""
from __future__ import annotations

import ast
import inspect
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import exp31_score_smoothing as runner  # noqa: E402 - stdlib-only на верхнем уровне
from factor_portfolio.score_smoothing import (SPAN_LADDER, SPAN_MAX,  # noqa: E402
                                              SpanSelection, select_span,
                                              smooth_scores)

SCORES_ROOT = ROOT / "experiments" / "holdout26_combiners" / "exp30_extended_rankers"
LIBRARIES = ("base", "strong")
IMPLS = ("ema_raw", "ema_rank")
EXACT_METRICS = ("turnover_ann", "net_pnl", "sharpe", "max_drawdown")
# окна, для которых существует эталон exp30_extended_rankers; w2025only добавлен
# позже и эталона не имеет — паритет на нём проверять не с чем
PARITY_WINDOWS = ("fit", "val", "w202501", "w202601", "w202603")


def _synthetic_frame(n_rows: int = 120, n_cols: int = 8, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    values = rng.normal(size=(n_rows, n_cols))
    values[rng.random((n_rows, n_cols)) < 0.25] = np.nan
    frame = pd.DataFrame(values, index=pd.bdate_range("2020-01-01", periods=n_rows),
                         columns=[f"S{i}" for i in range(n_cols)])
    frame.index.name, frame.columns.name = "begin", "secid"
    return frame


def _read_scores(path: Path) -> pd.DataFrame:
    if not path.is_file():
        pytest.fail(f"нет матрицы скорингов: {path}")
    frame = pd.read_parquet(path)
    frame.index = pd.DatetimeIndex(frame.index)
    frame.index.name, frame.columns.name = "begin", "secid"
    return frame


# ---------------------------------------------------------------------------
# Тест 1. Паритет span=1 с exp30_extended_rankers (медленный: панель + симуляции)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def sim_ctx():
    runner._bootstrap_env(22)
    from foundation.holdout_lock import require_unlocked
    from foundation.panel_loader import load_panel
    from factor_portfolio.beta_neutral import FEE, simulate_beta_neutral
    from factor_portfolio.dual_rank import simulate_dual_rank_beta_neutral

    require_unlocked(22)
    assert abs(float(FEE) * 1e4 - 3.0) < 1e-6, "комиссия книги не 3 бп"

    panel = load_panel("train_val_test")
    begin_lv = panel.index.get_level_values("begin")
    sim_stop = begin_lv.unique().sort_values()[-1]
    windows: dict[str, tuple[pd.Timestamp, pd.Timestamp]] = {}
    panels: dict[str, pd.DataFrame] = {}
    for name, (start, raw_stop) in runner.WINDOW_DEFS.items():
        stop = sim_stop if raw_stop is None else min(pd.Timestamp(raw_stop), sim_stop)
        windows[name] = (pd.Timestamp(start), stop)
        panels[name] = panel if stop >= sim_stop else panel[begin_lv <= stop]

    smoothed_cache: dict[tuple[str, str, str], object] = {}

    def scores_span1(library: str, arm: str, impl: str):
        key = (library, arm, impl)
        if key not in smoothed_cache:
            lib_dir = SCORES_ROOT / library
            if arm in runner.DUAL_ARMS:
                raw = tuple(_read_scores(lib_dir / f"scores_{arm}__{head}.parquet")
                            for head in ("long", "short"))
                smoothed_cache[key] = tuple(
                    smooth_scores(m, span=1, impl=impl) for m in raw)
            else:
                raw = _read_scores(lib_dir / f"scores_{arm}.parquet")
                smoothed_cache[key] = smooth_scores(raw, span=1, impl=impl)
        return smoothed_cache[key]

    def simulate(scores, win: str):
        start, stop = windows[win]
        if isinstance(scores, tuple):
            return simulate_dual_rank_beta_neutral(
                scores[0], scores[1], panels[win], sim_start=start, sim_stop=stop,
                top_k=3, n_drop=2)
        return simulate_beta_neutral(scores, panels[win], sim_start=start,
                                     sim_stop=stop, top_k=3, n_drop=2)

    return SimpleNamespace(scores_span1=scores_span1, simulate=simulate)


# Измеренная и задокументированная НАХОДКА теста 1 (раздел 10.1 протокола):
# книга ema_rank@span1 у dual-руки расходится с книгой сырого скора (= exp30).
# Механизм — dual_rank.select_disjoint_sleeves: конфликт голов (имя в top-k обеих)
# рвётся парой (confidence, strength); confidence — внутриголовная позиция,
# инвариант к монотонному преобразованию, а strength — робастный z сырых ЗНАЧЕНИЙ
# скора, к перцентильному рангу НЕ инвариантен. На барах, где конфликтное имя
# занимает одинаковую позицию в обеих головах, ничья рвётся иначе, состав
# флипается и тянется гистерезисом удержания. Находка выведена в отчёт
# (summary.md, раздел «Находка теста 1»), здесь она закреплена точно: пары ниже
# обязаны расходиться РОВНО в этих окнах и ровно на этом числе дней; любое другое
# расхождение — красный тест. Одиночные руки и ema_raw — побитовый паритет.
SPAN1_DIVERGENCE_FINDING: dict[tuple[str, str, str], dict[str, int]] = {
    ("strong", "dual_catboost_yetirank_wf", "ema_rank"): {"fit": 5, "w202501": 4},
    ("base", "dual_catboost_yetirank_wf", "ema_rank"): {"fit": 12, "val": 9,
                                                        "w202501": 2},
}


@pytest.mark.slow
@pytest.mark.parametrize("impl", IMPLS)
@pytest.mark.parametrize("arm", runner.ARMS)
@pytest.mark.parametrize("library", LIBRARIES)
class TestSpan1Parity:
    """span=1 обязан побитово воспроизводить карты exp30_extended_rankers.

    Для ema_raw это тождество (вместе с маской NaN), для ema_rank — содержательное
    утверждение: ранг монотонен внутри бара, состав книги решается порядком.
    Расхождение ema_rank у dual-руки — реальная находка про обработку связей
    (SPAN1_DIVERGENCE_FINDING выше): она не глушится, а закрепляется побитово.
    """

    def test_all_windows(self, sim_ctx, library: str, arm: str, impl: str):
        card_path = SCORES_ROOT / library / f"{arm}.json"
        reference = json.loads(card_path.read_text())["windows"]
        scores = sim_ctx.scores_span1(library, arm, impl)
        finding = SPAN1_DIVERGENCE_FINDING.get((library, arm, impl), {})
        for win in PARITY_WINDOWS:
            # round_trip: дефолтный парсер pandas теряет последний ULP, и побитовое
            # сравнение с живой симуляцией ложно срабатывало бы на ~98% значений
            expected = pd.read_csv(SCORES_ROOT / library / f"daily_{arm}_{win}.csv",
                                   index_col=0, parse_dates=True,
                                   float_precision="round_trip")["net"]
            res = sim_ctx.simulate(scores, win)
            if win in finding:
                assert res.net.index.equals(expected.index), (
                    f"{library}/{arm}/{impl}/{win}: индексы разошлись")
                n_diff = int((res.net != expected).sum())
                assert n_diff == finding[win], (
                    f"{library}/{arm}/{impl}/{win}: находка span=1 изменилась — "
                    f"{n_diff} дней расхождения вместо задокументированных "
                    f"{finding[win]}; перепроверь SPAN1_DIVERGENCE_FINDING и "
                    "отчёт")
                continue
            pd.testing.assert_series_equal(
                res.net, expected, check_exact=True, check_names=False,
                check_freq=False,
                obj=f"{library}/{arm}/{impl}/{win} net (span=1)")
            path_arr = (1.0 + res.net).cumprod().to_numpy()
            computed = {"turnover_ann": float(res.metrics["turnover_ann"]),
                        "net_pnl": float(path_arr[-1] - 1.0),
                        "sharpe": float(res.metrics["sharpe"]),
                        "max_drawdown": float(res.metrics["max_drawdown"])}
            for metric in EXACT_METRICS:
                assert computed[metric] == reference[win][metric], (
                    f"{library}/{arm}/{impl}/{win}: {metric} span=1 разошёлся с "
                    f"exp30: {computed[metric]!r} != {reference[win][metric]!r}")


# ---------------------------------------------------------------------------
# Тест 2. Причинность: значение на баре t не зависит ни от одного бара > t
# ---------------------------------------------------------------------------

class TestCausality:
    @pytest.mark.parametrize("impl", IMPLS)
    @pytest.mark.parametrize("span", (3, 10))
    def test_synthetic(self, impl: str, span: int):
        frame = _synthetic_frame()
        base = smooth_scores(frame, span=span, impl=impl)
        rng = np.random.default_rng(11)
        for t_pos in (30, 77, 118):
            t_stamp = frame.index[t_pos]
            tail = frame.index > t_stamp
            for mode in ("random", "plus1e6"):
                tampered = frame.copy()
                if mode == "random":
                    tampered.loc[tail] = rng.normal(
                        size=(int(tail.sum()), frame.shape[1]))
                else:
                    tampered.loc[tail] = tampered.loc[tail] + 1e6
                sm = smooth_scores(tampered, span=span, impl=impl)
                pd.testing.assert_frame_equal(
                    sm.loc[:t_stamp], base.loc[:t_stamp], check_exact=True,
                    obj=f"causality {impl} span={span} T={t_stamp.date()} {mode}")

    @pytest.mark.parametrize("impl", IMPLS)
    @pytest.mark.parametrize("head", ("long", "short"))
    def test_dual_heads_real_matrices(self, impl: str, head: str):
        frame = _read_scores(
            SCORES_ROOT / "strong"
            / f"scores_dual_catboost_yetirank_wf__{head}.parquet")
        base = smooth_scores(frame, span=7, impl=impl)
        rng = np.random.default_rng(13)
        for t_pos in (1000, 3000):
            t_stamp = frame.index[t_pos]
            tail = frame.index > t_stamp
            for mode in ("random", "plus1e6"):
                tampered = frame.copy()
                if mode == "random":
                    tampered.loc[tail] = rng.normal(
                        size=(int(tail.sum()), frame.shape[1]))
                else:
                    tampered.loc[tail] = tampered.loc[tail] + 1e6
                sm = smooth_scores(tampered, span=7, impl=impl)
                pd.testing.assert_frame_equal(
                    sm.loc[:t_stamp], base.loc[:t_stamp], check_exact=True,
                    obj=f"dual {head} {impl} T={t_stamp.date()} {mode}")

    def test_mask_and_span1_identity(self):
        """Маска NaN обязательна, и с ней ema_raw@span1 — тождество."""
        frame = _synthetic_frame(seed=21)
        for impl in IMPLS:
            sm = smooth_scores(frame, span=5, impl=impl)
            assert sm.isna().equals(frame.isna()), (
                f"{impl}: маска пропусков не совпала с сырой матрицей")
        pd.testing.assert_frame_equal(
            smooth_scores(frame, span=1, impl="ema_raw"), frame, check_exact=True)


# ---------------------------------------------------------------------------
# Тест 3. Правило выбора span не читает доходности
# ---------------------------------------------------------------------------

FORBIDDEN_NAMES = {"net", "net_pnl", "sharpe", "sortino", "calmar", "max_drawdown",
                   "mdd", "equity", "martin", "ulcer", "cagr", "pnl", "ret", "return"}


def _counting(fn):
    calls: list[int] = []

    def wrapped(span: int) -> float:
        calls.append(span)
        return fn(span)

    return wrapped, calls


def _brute_force(fn, target: float, span_max: int) -> int | None:
    return next((s for s in range(1, span_max + 1) if fn(s) <= target), None)


class TestSelectorBlindToPerformance:
    def test_signature_takes_only_callback_and_target(self):
        sig = inspect.signature(select_span)
        params = list(sig.parameters.values())
        assert [p.name for p in params] == ["turnover_of_span", "target",
                                            "ladder", "span_max"]
        assert params[0].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
        assert params[1].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
        assert params[2].kind is inspect.Parameter.KEYWORD_ONLY
        assert params[3].kind is inspect.Parameter.KEYWORD_ONLY
        assert "Callable[[int], float]" in str(params[0].annotation)
        assert "float" in str(params[1].annotation)

    def test_module_ast_has_no_performance_names(self):
        source_path = (ROOT / "src" / "factor_portfolio" / "score_smoothing.py")
        tree = ast.parse(source_path.read_text())
        found: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                found.add(node.id)
            elif isinstance(node, ast.Attribute):
                found.add(node.attr)
            elif isinstance(node, ast.arg):
                found.add(node.arg)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
                                   ast.ClassDef)):
                found.add(node.name)
            elif isinstance(node, ast.alias):
                found.add(node.asname or node.name)
            elif isinstance(node, ast.keyword) and node.arg:
                found.add(node.arg)
        bad = {name for name in found if name.lower() in FORBIDDEN_NAMES}
        assert not bad, (f"score_smoothing.py содержит имена метрик результата: "
                         f"{sorted(bad)}")

    def test_monotone_bisection_returns_declared_answer(self):
        fn, calls = _counting(lambda s: 300.0 / s)
        sel = select_span(fn, 25.0)
        assert isinstance(sel, SpanSelection)
        assert sel.span == _brute_force(lambda s: 300.0 / s, 25.0, SPAN_MAX) == 12
        assert sel.reached and sel.monotone_on_ladder
        assert sel.alpha == 2.0 / 13.0 and sel.target == 25.0
        # каждый span считается не более одного раза, журнал в порядке вычисления
        assert len(calls) == len(set(calls)) == sel.n_evaluations
        assert tuple(s for s, _ in sel.probed) == tuple(calls)
        # лестница + бисекция, а не полный перебор
        assert sel.n_evaluations <= len(SPAN_LADDER) + 8

    def test_turnover_at_span1_already_below_target(self):
        sel = select_span(lambda s: 50.0, 100.0)
        assert sel.span == 1 and sel.reached and sel.monotone_on_ladder

    def test_target_unreachable_freezes_span_max(self):
        sel = select_span(lambda s: 500.0, 100.0)
        assert sel.span == SPAN_MAX and not sel.reached and sel.monotone_on_ladder

    def test_nonmonotone_falls_back_to_full_sweep(self):
        def bumpy(s: int) -> float:
            return 200.0 if s < 5 else (250.0 if s < 8 else 50.0)

        ladder = (1, 2, 3, 5, 8, 13, 21, 30)
        sel = select_span(bumpy, 60.0, ladder=ladder, span_max=30)
        assert not sel.monotone_on_ladder
        assert sel.span == _brute_force(bumpy, 60.0, 30) == 8
        assert sel.reached
        spans = [s for s, _ in sel.probed]
        assert len(spans) == len(set(spans)), "повторные вызовы колбэка"

    def test_nonmonotone_and_unreachable(self):
        def bumpy(s: int) -> float:
            return 600.0 if s == 5 else 500.0

        sel = select_span(bumpy, 100.0, ladder=(1, 2, 3, 5, 8), span_max=8)
        assert not sel.monotone_on_ladder
        assert sel.span == 8 and not sel.reached


# ---------------------------------------------------------------------------
# Тест 4. Предохранитель записи: пять замороженных каталогов
# ---------------------------------------------------------------------------

class TestWriteGuard:
    def test_five_frozen_dirs_declared(self):
        assert len(runner.FROZEN_DIRS) == 5
        names = {p.name for p in runner.FROZEN_DIRS}
        assert names == {"b2_k3n2", "b2_k3n2_strong", "b2_k3n2_exp30_extended_base",
                         "b2_k3n2_exp30_extended_strong", "exp30_extended_rankers"}

    @pytest.mark.parametrize("frozen", runner.FROZEN_DIRS,
                             ids=[p.name for p in runner.FROZEN_DIRS])
    def test_write_raises_system_exit(self, frozen: Path):
        with pytest.raises(SystemExit):
            runner._assert_writable(frozen / "anything.csv")
        with pytest.raises(SystemExit):
            runner._assert_writable(frozen)
        with pytest.raises(SystemExit):
            runner._assert_writable(frozen / "deep" / "nested" / "file.json")

    def test_own_output_root_is_writable(self):
        out = ROOT / "experiments" / "holdout26_combiners" / "exp31_score_smoothing"
        assert runner._assert_writable(out / "strong" / "x.json") is not None
