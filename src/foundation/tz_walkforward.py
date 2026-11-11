# Developed by Iana Kulichenko, Pavel Vokhmyanin and Denis Rakhmankin (evolve_alpha).
"""Симуляция книги ТЗ с 2014-01-01 и блочная статистика по 30-дневным отрезкам.

Исторически это был walk-forward по ТЗ п.4-6: окно [mini-train 70 | val 30 | minitest 30]
сдвигалось шагом 30 дней, и перед каждым тестовым отрезком на mini-train+val подбирались
параметры слоя стратегии. Подбирать больше нечего: книга контура зафиксирована на
top_k=10 / drop_n=1 (TUNE_GRID ниже, ALPHA_TK_TOPK / ALPHA_TK_NDROP в
factor_portfolio/stage2_book.py), у самого фактора свободных параметров нет.

Замер 2026-07-28 (scripts/audit_wf_vs_continuous.py, 8 факторов exp_20): при сетке из
одной точки результат этой функции СОВПАДАЕТ со сплошной симуляцией того же периода бит
в бит, максимум |разницы| по equity 0.000e+00, по calmar / sharpe / net_pnl / mdd /
pnl_ulcer тоже 0.000e+00. То есть нарезка на окна не влияет на торговлю и не даёт
out-of-sample дисциплины: обучения внутри окна нет. Она нужна только для блочной
статистики block_pos_frac / worst_block_mdd (диагностика в отчёте stage-2; гейт по
ней удалён из кода 2026-08-13) и стоит 0.42 c против 0.29 c на кандидата.

Геометрия окон меняет метрики только через стартовый бар: при lookback 250 симуляция
начинается позже, траектория та же (максимум |разницы| по mdd 3.7e-10 против 1.0e-01 по
calmar на укороченном периоде). Ключи --walkforward / --wf-* в лончере отключены.

Первый тестовый день это SIM_START (2014-01-01, п.3); прогрев до него берётся из 2013
года, который ТЗ отводит только под обучение. Отложенная выборка (с 2025-01-01) не попадает сюда,
пока вызывающий явно не передаст отложенный период.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from itertools import product

import numpy as np
import pandas as pd

from foundation.annualization import ANNUAL_BARS
from foundation.scoring import calmar_from_path, sharpe_from_returns
from factor_portfolio.tz_sim import TZData, TZParams, TZPortfolioSim, build_tz_data

_LOOKBACK = int(os.environ.get("ALPHA_WF_LOOKBACK", "100"))
VAL_LEN   = 30
MINI_TRAIN = _LOOKBACK - VAL_LEN
MINITEST  = int(os.environ.get("ALPHA_WF_TEST", "30"))
STEP      = int(os.environ.get("ALPHA_WF_STEP", str(MINITEST)))
ULCER_LAMBDA = float(os.environ.get("ALPHA_ULCER_LAMBDA", "12.4"))

# Book mode (п.10): "long" = стратегия 'лонги' (default), "long_short" = стратегия 'шорты'
# (top-K long + bottom-K short, dollar-neutral). Set ALPHA_BOOK=long_short at launch.
# Read at call time so a driver (run_stage3 --book) can flip it after import.
_BOOK_ALIASES = {"long_only": "long", "ls": "long_short", "longshort": "long_short"}


def book_side() -> str:
    raw = os.environ.get("ALPHA_BOOK", "long").strip().lower()
    return _BOOK_ALIASES.get(raw, raw)


def weight_scheme() -> str:
    """Portfolio former: "topk" (ТЗ п.10/п.14 discrete book, default), "signal"
    (report _2 continuous dollar-neutral transformer) or "signal_long" (exp_14:
    equal-weight top signal_tail fraction long, remainder in RUONIA cash). ALPHA_WEIGHTS."""
    raw = os.environ.get("ALPHA_WEIGHTS", "topk").strip().lower()
    if raw in ("signal_long", "long_tail", "tail_long"):
        return "signal_long"
    return "signal" if raw in ("signal", "continuous", "sw") else "topk"

# ONE grid of the strategy layer for every book in the pipeline (the factor body has no free
# parameters). Since 2026-07-28 it holds a single point: the book is top_k=10, the same size
# the top-k/drop-n contour trades (ALPHA_TK_TOPK=10 / ALPHA_TK_NDROP=1 in
# factor_portfolio/stage2_book.py and alpha_factors/validate.py), and nothing is picked per
# window. History: до 2026-07-02 отбор тюнил {10,30}, а чемпион перебирал 5..30 x 3 порога,
# то есть кандидатов ранжировали под одним тюнером, а разворачивали под другим; затем сетку
# свели к трём значениям top_k, а теперь к одному. Аргумент против перебора прежний и
# измеренный: argmax по 30-барному val-блоку это шум (SE 30-барного годового Sharpe ~2.9).
# Вернуть перебор = добавить значения в кортеж, ветка выбора в run_walkforward включится сама.
TUNE_GRID: dict[str, tuple] = {"top_k": (10,), "threshold": (0.01,)}
DEFAULT_GRID = TUNE_GRID   # compat alias (fitness loop)
FULL_GRID = TUNE_GRID      # compat alias (champion cards)


@dataclass
class WalkForwardResult:
    daily: pd.DataFrame            # minitest-day rows of the continuous book (п.5)
    metrics: dict                  # п.7: calmar (main), sharpe, mdd, pnl
    schedule: pd.DataFrame         # chosen params per window
    blocks: list[dict]             # per-minitest {start,end,net_pnl,mdd} on that segment's OWN equity path


def _combos(grid: dict[str, tuple]) -> list[TZParams]:
    scheme = weight_scheme()
    if scheme == "signal":
        # the continuous transformer has no top_k: collapse that grid axis so the
        # per-window tuner does not simulate identical books three times
        grid = {k: v for k, v in grid.items() if k != "top_k"} or {"threshold": (0.01,)}
    keys = sorted(grid)
    return [TZParams(side=book_side(), weight_scheme=scheme, **dict(zip(keys, vals)))
            for vals in product(*(grid[k] for k in keys))]


# Подбор параметров по val-блоку отключён 2026-07-28 вместе с фиксацией книги на
# top_k=10 / drop_n=1: выбирать не из чего, сетка TUNE_GRID состоит из одной точки.
# Код оставлен закомментированным, чтобы решение было видно и обратимо. Вернуть перебор =
# раскомментировать эту функцию и ветку выбора в run_walkforward и добавить значения в
# TUNE_GRID.
# def _val_score(data: TZData, scores: np.ndarray, p: TZParams,
#                i_tune_start: int, i_val_start: int, i_val_stop: int
#                ) -> tuple[float, float, float]:
#     """Fresh-book sim over [tune_start, val_stop); returns (val PnL, val Calmar, PnL SE).
#
#     PnL leads the ranking (registered deviation-within-letter: ТЗ п.5 fixes the window
#     structure, not the window metric): a 30-bar Calmar is an extreme statistic of an
#     extreme statistic (terminal wealth ^ 8.4 over max drawdown of ~30 points) and made the
#     per-window argmax near-random. Calmar breaks ties; the SE feeds switch hysteresis.
#     """
#     sim = TZPortfolioSim(data)
#     out = sim.run(i_tune_start, i_val_stop, p, scores)
#     val = out.iloc[i_val_start - i_tune_start:]
#     path = val["equity"].values
#     if len(path) < 5 or path[0] <= 0:
#         return (-1e9, -1e9, float("inf"))
#     pnl = path[-1] / path[0] - 1.0
#     rets = val["ret"].fillna(0.0).values
#     se = float(np.std(rets, ddof=1) * np.sqrt(max(len(rets), 1)))
#     return (float(pnl), float(calmar_from_path(path / path[0])), se)


def selection_series(daily: pd.DataFrame, mkt: pd.Series, side: str) -> pd.Series:
    """Candidate comparison series for the corr-gate / PBO / DSR, book-aware.

    Long-only books share the market through their invested fraction — subtract
    realized beta (1 - cash_frac) * mkt so candidates are compared on selection
    alpha, not on the common beta (full-mkt subtraction leaves a common
    -cash_frac*mkt residual). A long-short book is already ~dollar-neutral:
    subtracting the market would INJECT a common component and push pairwise
    correlations toward 1, over-pruning the library.
    """
    ret = daily["ret"].fillna(0.0)
    if side == "long_short":
        return ret
    invested = (1.0 - daily["cash_frac"].clip(0.0, 1.0)).reindex(ret.index).fillna(1.0)
    return ret - invested * mkt.reindex(ret.index).fillna(0.0)


def tz_metrics_from_path(path):
    import numpy as np
    peak = np.maximum.accumulate(path)
    dd = path/peak - 1.0
    ulcer = float(np.sqrt(np.mean(dd**2)))
    net_pnl = float(path[-1] - 1.0)
    return {"ulcer": ulcer, "net_pnl": net_pnl,
            "pnl_ulcer_fitness": net_pnl - ULCER_LAMBDA*ulcer}


def tz_metrics(daily: pd.DataFrame, *, ruonia_daily: pd.Series | None = None) -> dict:
    """п.7 metric card over the concatenated minitest days.

    Sharpe и Sortino считаются по сырой доходности книги (решение 2026-07-30).
    Прежняя конвенция вычитала RUONIA, и на книге, которая часть времени стоит в
    деньгах, это измеряло ставку, а не отбор. RUONIA осталась строкой бенчмарка
    и стоимостью финансирования короткой ноги (ls_frictions), но не базой метрики.
    Параметр ruonia_daily сохранён в подписи: его передают вызовы по всему репозиторию,
    и он нужен Martin ratio, где вычет ставки входит в определение (topk_sim).
    """
    eq = daily["equity"]
    ret = daily["ret"].fillna(0.0)
    path = (eq / eq.iloc[0]).values if len(eq) else np.array([1.0])
    peak = np.maximum.accumulate(path)
    mdd = float((1.0 - path / peak).max()) if len(path) else 0.0
    from foundation.trading_calendar import metric_observations
    ret = metric_observations(ret)
    downside = ret[ret < 0]
    sortino = (float(ret.mean() / downside.std(ddof=1) * np.sqrt(ANNUAL_BARS))
               if len(downside) > 2 and float(downside.std(ddof=1)) > 1e-12 else float("nan"))
    return {
        "calmar": float(calmar_from_path(path)),                    # главная метрика (п.7)
        "sharpe": float(sharpe_from_returns(ret.values)),           # по сырой доходности книги
        "sortino": sortino,
        "max_drawdown": mdd,
        "cagr": float(path[-1] ** (ANNUAL_BARS / max(len(path), 1)) - 1.0),
        "mean_cash_frac": float(daily["cash_frac"].mean()),
        "mean_n_held": float(daily["n_held"].mean()),
        "fees_total": float(daily["fee"].sum()),
        "days": int(len(daily)),
        **tz_metrics_from_path(path),                                # ulcer / net_pnl / pnl_ulcer_fitness
    }


def run_walkforward(panel: pd.DataFrame, factor_wide: pd.DataFrame, *,
                    sim_start: pd.Timestamp, sim_stop: pd.Timestamp | None = None,
                    grid: dict[str, tuple] | None = None,
                    price_basis: str = "close",
                    mini_train: int = MINI_TRAIN, val: int = VAL_LEN, minitest: int = MINITEST,
                    step: int = STEP,
                    ) -> WalkForwardResult:
    """Full ТЗ protocol over [sim_start, sim_stop] for one score matrix."""
    data = build_tz_data(panel, price_basis=price_basis)
    scores = factor_wide.reindex(index=data.dates, columns=data.names).values
    combos = _combos(grid or DEFAULT_GRID)

    t_end = len(data.dates) if sim_stop is None else int(data.dates.searchsorted(sim_stop, side="right"))
    lookback = mini_train + val
    # If the panel starts later than sim_start allows, begin at the first bar with a full
    # tuning window (production panels carry 2013 history before SIM_START, so this clamp
    # only fires on short synthetic panels).
    t0 = max(int(data.dates.searchsorted(sim_start)), lookback)
    if t_end - t0 < 1:
        raise ValueError(f"no simulatable bars: panel has {len(data.dates)} rows, "
                         f"tuning lookback {lookback}, sim_start {sim_start}")

    main = TZPortfolioSim(data)
    pieces: list[pd.DataFrame] = []
    sched: list[dict] = []
    blocks: list[dict] = []
    ruonia = pd.Series(data.ruonia_daily, index=data.dates)

    i = t0
    best = combos[0]
    if len(combos) > 1:
        raise ValueError(
            f"TUNE_GRID даёт {len(combos)} комбинаций, а ветка выбора отключена "
            "2026-07-28: раскомментируйте _val_score и блок выбора ниже")
    while i < t_end:
        stop = min(i + minitest, t_end)
        # Отключено вместе с _val_score: книга фиксирована, выбирать не из чего.
        # if len(combos) > 1:
        #     scored = {id(p): _val_score(data, scores, p, i - lookback, i - val, i)
        #               for p in combos}
        #     ranked = sorted(combos, key=lambda p: scored[id(p)][:2], reverse=True)
        #     best = ranked[0]
        #     # switch hysteresis: keep the incumbent unless the challenger clears it by
        #     # half a standard error of the val-block PnL — the 30-bar argmax alone is
        #     # too noisy to justify param churn (and its turnover)
        #     if incumbent is not None and incumbent in combos and best is not incumbent:
        #         inc_pnl, _, inc_se = scored[id(incumbent)]
        #         best_pnl = scored[id(best)][0]
        #         if np.isfinite(inc_se) and best_pnl < inc_pnl + 0.5 * inc_se:
        #             best = incumbent
        # incumbent = best
        seg = main.run(i, stop, best, scores)
        pieces.append(seg)
        sched.append({"minitest_start": data.dates[i], "top_k": best.top_k,
                      "threshold": best.threshold})
        # per-block consistency (this minitest segment's OWN equity path, not the
        # stitched curve): net_pnl = block end/start - 1, mdd = max drawdown within it
        block_path = (seg["equity"] / seg["equity"].iloc[0]).values
        block_peak = np.maximum.accumulate(block_path)
        blocks.append({
            "start": seg.index[0],
            "end": seg.index[-1],
            "net_pnl": float(block_path[-1] - 1.0),
            "mdd": float((1.0 - block_path / block_peak).max()),
        })
        i = min(i + step, t_end)

    daily = pd.concat(pieces)
    daily["ret"] = daily["equity"].pct_change()   # recompute across segment seams
    metrics = tz_metrics(daily, ruonia_daily=ruonia)
    metrics["block_pos_frac"] = (float(np.mean([b["net_pnl"] > 0 for b in blocks]))
                                 if blocks else 0.0)
    metrics["worst_block_mdd"] = float(max(b["mdd"] for b in blocks)) if blocks else 0.0
    return WalkForwardResult(daily=daily, metrics=metrics,
                             schedule=pd.DataFrame(sched), blocks=blocks)
