"""Validator for a candidate factor program: the evolution read-out (the fitness seam).

The engine executes entrypoint(panel) to obtain the factor matrix F[begin, secid], then calls
validate(panel, F). The candidate is scored on the DELIVERED book: one pass of
simulate_topk_dropout(k=10, n_drop=1, fee=3bp) over the fit window (П-4, П-5), with the IC
family measured against beta-residual forward returns (П-3).

Пять объявленных функций оценки (Э-3 отчёта об аудите), выстроенных лестницей:
каждая соседняя пара различается ровно одним решением, поэтому разницу между ними есть к
чему отнести.

    f1_net_pnl  net_pnl - R          контроль: накопленная доходность книги B1
    f2_ic       rank_ic * 100 - R    кросс-секционное ранжирование вместо доходности книги
    f3_icir     rank_icir - R        деление среднего IC на его собственное отклонение
    f4_ricir    ricir - R            взвешивание наблюдений по свежести (HL = 252 бара)
    f5_martin   martin_recency - R   риск-скорректированная доходность рыночно-нейтральной
                                     надстройки над B1 (селекционный ряд, П-2)

R = TURNOVER_PENALTY * signal_turnover_ann входит во ВСЕ пять одинаково (П-18), поэтому
различий между вариантами не создаёт; он регуляризатор против частой перестановки рангов,
а не модель издержек (издержки живут внутри симулятора, 3 базисных пункта с обеих сторон).

Член Ulcer убран (П-1): при изменении его коэффициента в сто раз будущая просадка
отобранных факторов держалась в полосе 0.422-0.433, то есть член не работал ни при каком
значении. Роль критерия риска несёт f5_martin, считаемый на селекционном ряде.

Never raises: on any failure it returns sentinels so the candidate is recorded as invalid.
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from foundation.annualization import ANNUAL_BARS
from foundation.eval_protocol import EVAL_PROTOCOL
from foundation.fitness_book import fitness_book
from foundation.market_series import market_return, market_clean_enabled, ic_target
from foundation.splits import SIM_START
from foundation.universe import liquid_mask
from foundation.behavior_axes import to_uniform
# run_walkforward больше не участвует в оценке (П-4/П-5 отчёта об аудите):
# книга кандидата считается одним проходом simulate_topk_dropout.
# from foundation.tz_walkforward import run_walkforward
from factor_portfolio.topk_sim import simulate_topk_dropout
from factor_portfolio.beta_neutral import simulate_beta_neutral
from factor_research.ic_metrics import (residualize_returns, ic_report, ic_series, _xs_corr,
                                        shrunk_beta as _shrunk_beta)

COVERAGE_MIN = float(os.environ.get("ALPHA_COVERAGE_MIN", "0.5"))
# Point-in-time universe (2026-07-24 leak fix). A causal factor ABSTAINS (NaN) on a name
# it is not trading on a bar; the panel is point-in-time, so a not-yet-listed or delisted
# name has no row and unstacks to NaN. A factor that fills those structural NaNs (the
# unstack(...).fillna(0) idiom) injects a future-listed name into PAST cross-sections, so
# the rank of the live names depends on which names will list in the FUTURE — a look-ahead
# leak. We defend in three precise layers, NOT with a fitness-time hard gate on "did the
# factor touch a non-live cell": that proxy has a 98% false-positive rate (52 of 53 seeds
# it flags are prefix-replay-clean at max_abs_diff 0.0 — Alpha101 IndNeutralize / Alpha158
# COUNT fills that never move a live rank), so gating on it would discard valid mechanisms.
# The layers: (1) mask the factor to the live universe here, so the fitness itself is
# point-in-time (phantom cells are NaN before any metric); (2) a static scan rejects the
# dominant unstack(...).fillna(const) idiom at evolution time (constants.DANGEROUS_PATTERNS,
# absent from all 448 seeds); (3) the stage-2 prefix-replay is the authoritative hard gate.
# pit_fill_frac (share of non-live cells the raw factor painted) is reported, not gated.
# Пять объявленных вариантов оценки (Э-3). Старые ключи (calmar, sharpe,
# sortino, tk_martin, tk_pnl_ulcer) больше не задают функцию оценки: член Ulcer
# убран (П-1), а calmar/sharpe/sortino остались полями карты метрик. Решение пользователя
# от 2026-07-28: пять канонических формул, старые прогоны не воспроизводим.
_VALID_FITNESS = {"f1_net_pnl", "f2_ic", "f3_icir", "f4_ricir", "f5_martin"}
_FITNESS_ALIASES = {
    "net_pnl": "f1_net_pnl", "pnl": "f1_net_pnl", "f1": "f1_net_pnl",
    "rank_ic": "f2_ic", "rankic": "f2_ic", "ic": "f2_ic", "f2": "f2_ic",
    "rank_icir": "f3_icir", "icir": "f3_icir", "f3": "f3_icir",
    "ricir": "f4_ricir", "rank_icir_recency": "f4_ricir", "icir_recency": "f4_ricir",
    "f4": "f4_ricir",
    "martin": "f5_martin", "martin_recency": "f5_martin", "upi": "f5_martin",
    "f5": "f5_martin",
}
FITNESS_METRIC = os.environ.get("ALPHA_FITNESS_METRIC", "f4_ricir").strip().lower() or "f4_ricir"
FITNESS_METRIC = _FITNESS_ALIASES.get(FITNESS_METRIC, FITNESS_METRIC)
# Книга, с которой оценка берёт числа (Э-4, второй вопрос: дала бы эволюция,
# оптимизирующая на бета-нейтральной книге, лучшие факторы). Меняет ровно два варианта:
# f1 берёт накопленную доходность выбранной книги, f5 берёт Martin её дневного ряда.
# f2, f3 и f4 книжной величины не содержат вовсе, поэтому для них ключ бессмысленен и
# сборка контракта его отклоняет: прогон, помеченный «F2 на B2», был бы побитовой копией
# «F2 на B1» и засорял бы сравнение.
#
# У B1 ряд для f5 это СЕЛЕКЦИОННЫЙ ряд, то есть путь книги за вычетом рыночной части
# (П-2): книга инвестирована почти всё время, и без вычитания в оценке
# доминировала бы общая для всех кандидатов бета. У B2 вычитать нечего, она нейтральна по
# построению, поэтому берётся её собственный дневной ряд в консервативной конвенции
# (выручка от продажи в короткую не возвращается).
#
# Поставляемая книга и таблица метрик от ключа НЕ зависят: обе книги считаются для каждого
# кандидата на каждом окне (П-13), меняется только источник числа для f1 и f5.
# Разбор ключа живёт в foundation.fitness_book: стадии 2 и 3 обязаны понимать его ровно
# так же, как эволюция, иначе прогон, помеченный b2, будет отобран по книге B1.
FITNESS_BOOK = fitness_book()
TK_TOPK = int(os.environ.get("ALPHA_TK_TOPK", "10"))
TK_NDROP = int(os.environ.get("ALPHA_TK_NDROP", "1"))
TK_FEE = float(os.environ.get("ALPHA_TK_FEE_BPS", "3")) / 10000.0
# Fail loud at import if the fitness key is unknown: a silent fallback would optimize a
# different objective than the one the run is labelled with.
if FITNESS_METRIC not in _VALID_FITNESS and FITNESS_METRIC != "custom":
    raise ValueError(
        f"ALPHA_FITNESS_METRIC={FITNESS_METRIC!r} is not a recognized fitness metric; "
        f"valid: {sorted(_VALID_FITNESS)} (плюс псевдонимы {sorted(_FITNESS_ALIASES)})")
from foundation.objective import load_objective, evaluate_objective
CUSTOM_OBJECTIVE = load_objective()[0] if FITNESS_METRIC == "custom" else None
# Recency half-life (trading days) for the "ricir" fitness: a bar HL days old weighs 0.5.
FITNESS_HALFLIFE = float(os.environ.get("ALPHA_FITNESS_HALFLIFE", "252"))
# Pre-backtest clone gate (2026-07-09, exp_11; QuantaAlpha-style reject-and-rewrite):
# when ALPHA_CLONE_CACHE points to a directory, every valid candidate's rank signature
# (last CLONE_SIG_BARS bars of cross-sectional ranks) is cached, and a new candidate
# whose signature correlates >= ALPHA_CLONE_CORR with a cached one is rejected EARLY
# (before the expensive walk-forward) UNLESS it improves that clone-family's fitness —
# hill-climbing survives, budget-burning re-spellings do not.
CLONE_CACHE = os.environ.get("ALPHA_CLONE_CACHE", "").strip()
CLONE_CORR = float(os.environ.get("ALPHA_CLONE_CORR", "0.95"))
CLONE_SIG_BARS = int(os.environ.get("ALPHA_CLONE_SIG_BARS", "252"))
# Регуляризатор оборота R = TURNOVER_PENALTY * signal_turnover_ann. Входит во все пять
# вариантов одинаково (П-18), поэтому различий между ними не создаёт. Это НЕ модель
# издержек: издержки берутся внутри симулятора (3 базисных пункта с обеих сторон), а
# вычитание из отношения имело бы неопределённую размерность. Значение калибруется ВНУТРИ
# окна обучения (П-16, scripts/calibrate_fitness_window.py), а не по качеству на окне
# допуска, как это делал прежний scripts/calibrate_fitness_exp9.py.
# Значение 0.0025 КОНСТРУКТИВНОЕ, а не откалиброванное. При капитале книги 1 млн руб кривая
# переноса плоская: 0.332 при нуле, 0.349 при 0.0025, 0.352 при 0.005, 0.330 при 0.01 при
# стандартной ошибке бутстрапа 0.029, то есть данные этих значений не различают, и правило
# бережливости выбирает ноль. Ноль снимает единственное давление на оборот у F2, F3 и F4: книжной
# величины они не содержат, комиссия симулятора их не касается, и выиграть могло бы
# ранжирование с полной переборкой книги каждый день. Поэтому член оставлен и входит во все
# пять вариантов одинаково (П-18), а в отчёте о результатах называется величиной, не
# подтверждённой данными. Отчёт калибровки: docs/protocol/p16_calibration.json.
TURNOVER_PENALTY = float(os.environ.get("ALPHA_TURNOVER_PENALTY", "0.0025"))
SIGNAL_TAIL = float(os.environ.get("ALPHA_SIGNAL_TAIL", "1.0"))
# martin fitness knobs: half-year blocks, recency half-life in blocks (~252 bars),
# dispersion penalty (пересчитывается внутри окна обучения, П-16)
MARTIN_BLOCK = int(os.environ.get("ALPHA_MARTIN_BLOCK", "126"))
MARTIN_HALFLIFE_BLOCKS = float(os.environ.get("ALPHA_MARTIN_HALFLIFE_BLOCKS", "2.0"))
# Значение выбрано правилом бережливости, записанным до взгляда на кривую: наименьшее
# значение сетки, чей перенос не ниже максимума минус одна стандартная ошибка бутстрапа по
# факторам. Подбор на 2014-2019, проверка на 2020-2022, пул alpha_448 (443 фактора), капитал
# книги 1 млн руб. Перенос порядка кандидатов по f5:
#
#     lambda_d    0      0.25    0.5     1.0     1.5     2.0     3.0
#     перенос   +0.007  +0.008  +0.009  +0.051  +0.101  +0.111  +0.094
#     ошибка     0.044   0.044   0.044   0.045   0.047   0.046   0.044
#
# Максимум 0.111 при 2.0, порог 0.111 - 0.046 = 0.065, поэтому правило берёт 1.5. Голый
# аргмаксимум дал бы 2.0, разница между ними внутри одной ошибки. Просмотрено 7 значений,
# отчёт docs/protocol/p16_calibration.json.
#
# Величина пересчитана после перехода на капитал книги 1 млн руб: штраф за разброс считается
# по селекционному ряду, то есть по книге, и при прежних 50 млн потолок веса по обороту
# держал 9% капитала вне бумаг, из-за чего кривая переноса шла иначе (правило выбирало 0.5,
# затем 1.0).
MARTIN_LAMBDA_D = float(os.environ.get("ALPHA_MARTIN_LAMBDA_D", "1.5"))
SENTINEL = -10.0
_RATIO_KEYS = ("fitness", "fitness_core", "sharpe", "calmar", "sortino", "rank_ic", "ic",
               "icir", "rank_icir", "rank_icir_recency", "martin_recency", "b2_sharpe",
               # Величины книги B2 тоже служебные при провале: ноль читался бы как
               # «книга вышла в ноль», тогда как её просто нет.
               "b2_net_pnl", "b2_martin_recency")
_MISSING = object()


def _sentinels() -> dict[str, float]:
    out = {k: SENTINEL for k in _RATIO_KEYS}
    out.update({
        "mdd": 1.0, "net_pnl": -1.0, "ic_tstat": 0.0, "pos_ic_bars": 0.0,
        "quantile_spread": 0.0, "coverage": 0.0, "ic_decay_horizon": 1.0,
        "factor_autocorr": 0.0, "is_valid": 0.0, "signal_turnover_ann": 0.0,
        "style_max_corr": 1.0, "clone_rejected": 0.0, "pit_fill_frac": 0.0,
        "selection_pnl": -1.0, "ulcer": 1.0, "turnover_ann": 0.0, "turnover_reg": 0.0,
        "ic_decay_horizon_raw": 1.0, "factor_autocorr_raw": 0.0, "style_max_corr_raw": 1.0,
        # Карта невалидного кандидата: числа книг служебные, а не правдоподобные. b2_ok = 0
        # означает, что бета-нейтральной книги у этого кандидата нет вовсе.
        "b2_net_pnl": SENTINEL, "b2_mdd": 1.0, "b2_realized_beta": SENTINEL,
        "b2_turnover_ann": 0.0, "b2_realized_beta_tstat": SENTINEL,
        "b2_martin_recency": SENTINEL, "b2_ok": 0.0,
        "b2_long_excess": SENTINEL, "b2_short_excess": SENTINEL,
        "b2_signal_retention": 0.0,
        "fitness_book": 2.0 if FITNESS_BOOK == "b2" else 1.0,
    })
    return out


def _to_wide(result) -> pd.DataFrame:
    if isinstance(result, pd.DataFrame):
        return result.iloc[:, 0].unstack("secid") if isinstance(result.index, pd.MultiIndex) else result
    if isinstance(result, pd.Series) and isinstance(result.index, pd.MultiIndex):
        return result.unstack("secid")
    raise ValueError("factor must return a wide (begin x secid) frame or a (begin, secid) Series")


def pit_fill_fraction(factor: pd.DataFrame, listed: pd.DataFrame) -> float:
    """Share of non-listed (structurally absent) cells the factor assigns a finite value.

    A point-in-time-clean factor abstains (NaN) on a name it is not trading, so this is 0.0.
    The unstack(...).fillna(0) look-ahead idiom paints every pre-listing / post-delisting
    cell with a number, so this approaches 1.0. `listed` is ret.notna() aligned to `factor`.
    """
    nonlive = ~listed
    n = float(nonlive.to_numpy().sum())
    if n <= 0.0:
        return 0.0
    return float((factor.notna() & nonlive).to_numpy().sum()) / n


def _signal_weights_wide(factor: pd.DataFrame, listed: pd.DataFrame,
                         tail: float) -> pd.DataFrame:
    """Vectorized twin of tz_sim.target_weights_signal (pre-threshold, pre-cap).

    rank -> centered confidence s -> (optional tail mask, re-demeaned) -> w = s/sum|s|.
    Used for the fitness turnover penalty; the simulator itself keeps its own loop.
    """
    ranks = factor.where(listed).rank(axis=1, pct=True)
    s = 2.0 * ranks - 1.0
    s = s.sub(s.mean(axis=1), axis=0)
    if tail < 1.0 - 1e-12:
        keep = (ranks <= tail) | (ranks > 1.0 - tail)   # symmetric, mirrors tz_sim
        s = s.where(keep)
        s = s.sub(s.mean(axis=1), axis=0)
    s = s.fillna(0.0)
    denom = s.abs().sum(axis=1)
    return s.div(denom.where(denom > 1e-12), axis=0).fillna(0.0)


def _style_max_corr(factor: pd.DataFrame, panel: pd.DataFrame,
                    ret_wide: pd.DataFrame) -> float:
    """MAP axis (exp_11): |cross-sectional Spearman| of the factor to its NEAREST
    canonical style anchor (momentum 12-1, 1m reversal, 21d vol, 250d beta, Amihud),
    mean over bars. ~0 = a mechanism unlike any canonical style, ~1 = a style clone.
    Replaces complexity_score as the third niche axis so the archive separates
    MECHANISMS, not spellings (exp_9: momentum clones spread over all cells).
    Returns 1.0 on failure (broken metrics must not be rewarded with a 'novel' cell).
    """
    try:
        mkt = market_return(panel)
        px = panel["adj_close"].unstack("secid").reindex(columns=ret_wide.columns)
        value = panel["value"].unstack("secid").reindex(columns=ret_wide.columns)
        anchors = {
            "momentum": px.shift(21) / px.shift(252) - 1.0,
            "reversal": -(px / px.shift(21) - 1.0),
            "volatility": ret_wide.rolling(21, min_periods=10).std(),
            # та же оценка беты, что у цели предсказания и у книги B2: стилевой якорь
            # обязан быть той же величиной, иначе ось ниш меряет не то
            "beta": _shrunk_beta(ret_wide, mkt, window_bars=250, min_periods=125),
            "liquidity": (ret_wide.abs() / value.where(value > 0))
                         .rolling(21, min_periods=10).mean(),
        }
        best = 0.0
        for anchor in anchors.values():
            c = _xs_corr(factor, anchor, method="spearman").dropna()
            if len(c) >= 60:
                best = max(best, abs(float(c.mean())))
        return float(min(best, 1.0))
    except Exception:  # noqa: BLE001 - the axis must never crash the validator
        return 1.0


def _clone_signature(factor: pd.DataFrame, listed: pd.DataFrame) -> np.ndarray:
    """Normalized rank fingerprint of the factor's recent cross-sectional behavior.

    Last CLONE_SIG_BARS bars of percentile ranks (NaN -> 0.5 neutral), flattened and
    z-scored, so the correlation of two signatures is a plain dot product / length.
    All candidates in a run share the panel grid, so signatures are comparable.
    """
    ranks = factor.where(listed).rank(axis=1, pct=True).iloc[-CLONE_SIG_BARS:]
    v = ranks.fillna(0.5).values.astype(np.float32).ravel()
    sd = float(v.std())
    if sd < 1e-9:
        return np.zeros_like(v)
    return (v - v.mean()) / sd


def _clone_scan(sig: np.ndarray) -> tuple[float, float]:
    """Best (corr, cached_fitness) over the cache; (-1, -inf) when nothing matches."""
    from pathlib import Path
    best_corr, best_fit = -1.0, -np.inf
    n = float(len(sig))
    for p in Path(CLONE_CACHE).glob("*.npz"):
        try:
            z = np.load(p)
            cached = z["sig"]
            if cached.shape != sig.shape:
                continue
            corr = float(np.dot(cached, sig) / n)
            if corr >= CLONE_CORR and float(z["fitness"]) > best_fit:
                best_corr, best_fit = corr, float(z["fitness"])
        except Exception:  # noqa: BLE001 - a torn write must not kill the validator
            continue
    return best_corr, best_fit


def _clone_save(sig: np.ndarray, fitness: float) -> None:
    """Atomically record a signature (sha1 of bytes -> idempotent, race-safe)."""
    import hashlib
    from pathlib import Path
    d = Path(CLONE_CACHE)
    d.mkdir(parents=True, exist_ok=True)
    name = hashlib.sha1(sig.tobytes()).hexdigest()[:16]
    tmp = d / f".{name}.{os.getpid()}.tmp.npz"
    np.savez(tmp, sig=sig, fitness=np.float32(fitness))
    os.replace(tmp, d / f"{name}.npz")


def _block_upis(net: pd.Series) -> np.ndarray:
    """Martin ratio (UPI = ann. return / Ulcer index) per MARTIN_BLOCK bars, newest last."""
    v = net.dropna().values
    n_blocks = len(v) // MARTIN_BLOCK
    if n_blocks < 2:
        return np.array([])
    v = v[len(v) - n_blocks * MARTIN_BLOCK:]
    upis = []
    for b in range(n_blocks):
        r = v[b * MARTIN_BLOCK:(b + 1) * MARTIN_BLOCK]
        path = np.cumprod(1.0 + r)
        if path[-1] <= 0:
            upis.append(-10.0)
            continue
        ann = path[-1] ** (ANNUAL_BARS / MARTIN_BLOCK) - 1.0
        peak = np.maximum.accumulate(np.r_[1.0, path])[1:]
        ulcer = float(np.sqrt(np.mean(((path - peak) / peak) ** 2)))
        upis.append(float(np.clip(ann / ulcer, -10.0, 10.0)) if ulcer > 1e-6 else 0.0)
    return np.asarray(upis)


def _recency_martin(net: pd.Series) -> float:
    """Recency-weighted mean of block UPIs minus the dispersion penalty (exp_12 core)."""
    upis = _block_upis(net)
    if len(upis) < 2:
        return SENTINEL
    age = np.arange(len(upis), dtype=float)[::-1]
    w = 0.5 ** (age / max(MARTIN_HALFLIFE_BLOCKS, 1e-9))
    mu = float(np.average(upis, weights=w))
    sd = float(np.sqrt(np.average((upis - mu) ** 2, weights=w)))
    return mu - MARTIN_LAMBDA_D * sd


def _recency_icir(ics: pd.Series, halflife: float) -> float:
    """Annualized RankICIR with exponential recency weights (bar HL days old weighs 0.5)."""
    v = ics.dropna().values
    if len(v) < 20:
        return SENTINEL
    age = np.arange(len(v), dtype=float)[::-1]
    w = 0.5 ** (age / max(halflife, 1.0))
    mu = float(np.average(v, weights=w))
    sd = float(np.sqrt(np.average((v - mu) ** 2, weights=w)))
    return float(mu / sd * np.sqrt(ANNUAL_BARS)) if sd > 1e-12 else SENTINEL


def _sortino(net: np.ndarray, annual_days: int = ANNUAL_BARS) -> float:
    r = net[np.isfinite(net)]
    if r.size < 2:
        return SENTINEL
    downside = r[r < 0]
    ds = float(downside.std()) if downside.size else 0.0
    return float(r.mean() / ds * np.sqrt(annual_days)) if ds > 1e-12 else SENTINEL


def validate(context, result=_MISSING, *, strict: bool = False, readout_start=None, check_clones=True) -> dict[str, float]:
    """Score one candidate factor. Accepts validate(panel, F) or validate(F) (loads the panel)."""
    try:
        if result is _MISSING:  # non-contextual fallback: only the factor was passed
            result = context
            from foundation.panel_loader import load_panel
            context = load_panel(os.environ.get("ALPHA_FITNESS_PARTITION", "train"),  # type: ignore[arg-type]
                                 include_warmup=True)
            fitness_end = os.environ.get("ALPHA_FITNESS_END", "").strip()
            if fitness_end:  # keep the manual-harness path on the fitness span too
                context = context[context.index.get_level_values("begin").normalize()
                                  <= pd.Timestamp(fitness_end)]
            # тот же вырез, что и в build_context: ручной прогон обязан видеть ровно
            # то же окно обучения, иначе числа с эволюционными несопоставимы
            from foundation.splits import (mask_exclude_windows, exclude_embargo_from_env,
                                           exclude_windows_from_env)
            context = mask_exclude_windows(context, exclude_windows_from_env(),
                                           embargo_bars=exclude_embargo_from_env())

        panel = context
        from foundation.splits import evaluation_mask
        eligible = evaluation_mask(panel)
        ret_wide = panel["ret"].unstack("secid")
        from foundation.data_schema import factor_frame
        factor = factor_frame(panel, result)

        # IC target under the configured mode: beta-residual vs the market (default),
        # raw, or excess over the RUONIA cash rate (ALPHA_TARGET_MODE=ruonia_excess).
        target = ic_target(ret_wide, panel,
                           beta_window_bars=EVAL_PROTOCOL.beta_window_bars)

        listed = ret_wide.notna()
        # Point-in-time mask: a not-yet-listed / delisted name (ret is NaN) can never enter a
        # cross-section. Masking here makes the whole fitness point-in-time — the book, the IC
        # series and the turnover book all see NaN where a name is not trading, exactly as a
        # live desk would. pit_fill_frac records how much of the RAW factor sat on non-live
        # cells (diagnostic only; the module note explains why it is not a gate) and stays on
        # the STRUCTURAL listing mask: painting an illiquid but listed name is not a leak.
        pit_fill_frac = pit_fill_fraction(factor.loc[readout_start:], listed.loc[readout_start:])
        # П-23: вселенная оценивания это не список имён панели, а членство по ликвидности,
        # пересчитанное на каждом баре (оборот, история, доля торговых баров). Маска ставится
        # здесь, поэтому ранги, IC, оборот и книга видят одну кросс-секцию.
        listed = liquid_mask(panel)
        factor = factor.where(listed)

        # A final window uses preceding observations for universe, beta and signal
        # warm-up. Only the dated readout contributes to the evaluation statistics.
        book_factor = factor
        book_start = SIM_START if readout_start is None else readout_start
        if readout_start is not None:
            factor, listed = factor.loc[readout_start:], listed.loc[readout_start:]
            target, eligible = target.loc[readout_start:], eligible.loc[readout_start:]
        from foundation.trading_calendar import metric_observations
        cov = (factor.notna() & listed).sum(axis=1) / listed.sum(axis=1).replace(0, np.nan)
        cov = metric_observations(cov)
        coverage = float(cov.dropna().mean()) if cov.notna().any() else 0.0

        # Scheme step 4 before step 5: cheap read-outs first, the expensive walk-forward
        # only for candidates that cover the universe at all.
        if coverage < COVERAGE_MIN:
            out = _sentinels()
            out["coverage"] = coverage
            return out

        rep = ic_report(factor, target, eligible=eligible)

        # Компоненты IC-семейства: дневной ряд RankIC, его recency-взвешенный ICIR и
        # годовой оборот книги сигнала. Оборот считается одинаково для всех пяти вариантов
        # (П-18), поэтому регуляризатор R не создаёт между ними различий.
        skip = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
        from foundation.eval_protocol import calendar_target
        ics = ic_series(factor, calendar_target(target, skip, eligible=eligible), method="spearman")
        rank_icir_recency = _recency_icir(ics, FITNESS_HALFLIFE)
        w_sig = _signal_weights_wide(factor, listed, SIGNAL_TAIL)
        from foundation.trading_calendar import trading_mask, metric_mask, metric_observations
        # Signal turnover is a proxy book: weights cannot change on a closed Sunday.
        allowed = trading_mask(w_sig.index)
        w_sig = w_sig.where(pd.Series(allowed, index=w_sig.index), axis=0).ffill().fillna(0.0)
        adjacent = eligible & eligible.shift(1, fill_value=False) & metric_mask(eligible.index)
        signal_turnover_ann = float(
            w_sig.diff().abs().sum(axis=1).loc[adjacent].mean() * ANNUAL_BARS)
        turnover_reg = TURNOVER_PENALTY * signal_turnover_ann

        # Клон-гейт до бэктеста работает только для вариантов, чья оценка
        # известна ДО симуляции книги, то есть для IC-семейства (f2, f3, f4). У f1 и f5
        # величина берётся из книги, поэтому отсекать клона раньше симуляции нечем.
        clone_sig = None
        fitness_pre = float(rank_icir_recency) - turnover_reg
        if check_clones and readout_start is None and CLONE_CACHE and FITNESS_METRIC in ("f2_ic", "f3_icir", "f4_ricir"):
            clone_sig = _clone_signature(factor, listed)
            corr, cached_fit = _clone_scan(clone_sig)
            if corr >= CLONE_CORR and fitness_pre <= cached_fit + 1e-6:
                out = _sentinels()
                out.update({
                    "coverage": coverage, "clone_rejected": 1.0,
                    "rank_icir_recency": float(rank_icir_recency),
                    "signal_turnover_ann": signal_turnover_ann,
                    "rank_ic": float(rep["rank_ic"]),
                    "factor_autocorr": float(rep["factor_autocorr"]),
                    "ic_decay_horizon": float(rep["ic_decay_horizon"]),
                })
                return out

        # Оценка считается на ПОСТАВЛЯЕМОЙ книге: long-only top-k/drop-n
        # (механика qlib TopkDropoutStrategy), k=10, n_drop=1, комиссия 3bp, один проход с
        # SIM_START (2014-01-01). Так предписывают П-4 и П-5 отчёта об аудите
        # (docs/fitness_and_selection_audit.pdf).
        #
        # П-4: walk-forward в оценке не давал out-of-sample. Скользящее окно
        # даёт его только тогда, когда в окне обучения что-то оценивается и применяется
        # вперёд; формула фактора фиксирована до контакта с данными, оценивался только
        # top_k, а он на 30-барном блоке не разрешается. Замер: run_walkforward с сеткой из
        # одного значения даёт побитово тот же путь капитала, что один сплошной вызов
        # симулятора (максимум разницы 0.000e+00 на 2521 баре).
        # П-5: до этой правки кандидат ранжировался по книге tz_sim (top_k из сетки, порог
        # ребалансировки 1%), а поставлялся в книге top-10/drop-1 из simulate_topk_dropout,
        # и расхождение нигде не контролировалось. Критерий приёмки из отчёта: метрики
        # оценки и финальной таблицы метрик на одном факторе совпадают до
        # машинной точности, что и даёт общий вызов одной функции.
        m = simulate_topk_dropout(book_factor, panel, k=TK_TOPK, n_drop=TK_NDROP,
                                  fee=TK_FEE, sim_start=book_start)
        sharpe = float(m["sharpe"])
        calmar = float(m["calmar"])
        net = m["net"].fillna(0.0)

        # П-2: селекционный ряд книги B1, то есть её дневной путь за вычетом рыночной
        # части. Книга инвестирована 99% времени, и 96% ранжируемой величины у всех
        # кандидатов общие: на research-спане книга без коротких позиций дала +1253%,
        # дельта-нейтральная составляющая того же сигнала +47%, вклад отбора 3.8%. Пока
        # оценка считалась на сыром пути, различия между факторами тонули в
        # шуме одного источника. Селекционный ряд это надстройка над той же книгой B1, а
        # не другая книга: invested это доля капитала в бумагах на баре.
        try:
            mkt = market_return(panel).reindex(net.index).fillna(0.0)
        except (KeyError, ValueError):
            # Панель без рыночного ряда (синтетические панели тестов): вычитать нечего,
            # селекционный ряд вырождается в сырой путь книги. На рабочей панели колонка
            # mkt_ret есть всегда, поэтому в прогоне эта ветка не срабатывает.
            mkt = pd.Series(0.0, index=net.index)
        invested = m["invested"].reindex(net.index).fillna(1.0)
        selection_net = net - invested * mkt
        # f5 меряет риск-скорректированную доходность именно вклада отбора; f1 намеренно
        # остаётся на сыром пути B1 как контрольный вариант, иначе сравнение теряет точку
        # отсчёта (П-2, область действия правки).
        martin_recency = float(_recency_martin(metric_observations(selection_net)))
        selection_pnl = float((1.0 + selection_net).prod() - 1.0)

        # П-13: карта метрик считается на ОБЕИХ книгах одним и тем же кодом по одному и
        # тому же сигналу. Оценка остаётся на B1 и объявлена до запуска, но
        # фактор, выигравший на B1, мог выиграть бетой, и без B2 это неразличимо.
        # Стоимость: около 0.5 с на кандидата против 0.3 с у B1.
        b2_martin = SENTINEL
        b2 = None
        try:
            b2 = simulate_beta_neutral(book_factor, panel, sim_start=book_start)
            # Martin дневного ряда B2 в консервативной конвенции. Вычитать рыночную часть
            # не нужно: книга нейтральна по построению, поэтому её путь это уже вклад
            # отбора. Число нужно и карте метрик, и оценке при
            # ALPHA_FITNESS_BOOK=b2.
            b2_martin = float(_recency_martin(metric_observations(b2.net)))
            b2_card = {
                "b2_net_pnl": float(b2.metrics["net_pnl"]),
                "b2_sharpe": float(b2.metrics["sharpe"]),
                "b2_mdd": float(b2.metrics["max_drawdown"]),
                "b2_realized_beta": float(b2.metrics["realized_beta"]),
                # шаг 7 приложения А.3: нейтральность по построению это свойство ВЕСОВ,
                # поэтому рядом идёт t-статистика реализованной беты книги
                "b2_realized_beta_tstat": float(b2.metrics["realized_beta_tstat"]),
                "b2_turnover_ann": float(b2.metrics["turnover_ann"]),
                "b2_martin_recency": b2_martin,
                # вклад ног за вычетом их рыночной части: односторонняя альфа видна
                # расхождением знаков, а симметричный гросс книги навязан конструкцией
                "b2_long_excess": float(b2.metrics["long_excess_ann"]),
                "b2_short_excess": float(b2.metrics["short_excess_ann"]),
                "b2_signal_retention": float(b2.metrics["signal_retention"]),
                "b2_ok": 1.0,
            }
        except Exception:  # noqa: BLE001 - вторая книга не должна ронять кандидата
            # Прежний откат ставил b2_net_pnl = -1.0 и b2_mdd = 1.0, то есть выдавал
            # упавшую книгу за посчитанную и худшую возможную. Для карты метрик это ложь:
            # кандидат, у которого B2 не построилась, неотличим от честно убыточного, а
            # сравнение книг (Э-4) считает его наравне с остальными. Теперь провал виден
            # полем b2_ok и служебными значениями-заглушками.
            b2_card = {"b2_net_pnl": SENTINEL, "b2_sharpe": SENTINEL, "b2_mdd": 1.0,
                       "b2_realized_beta": SENTINEL, "b2_realized_beta_tstat": SENTINEL,
                       "b2_turnover_ann": 0.0, "b2_martin_recency": SENTINEL,
                       "b2_long_excess": SENTINEL, "b2_short_excess": SENTINEL,
                       "b2_signal_retention": 0.0, "b2_ok": 0.0}
            # Если оценка берёт числа именно из этой книги, посчитать её нечем.
            # Возвращать заглушку по одному полю и валидную оценку по остальным значило бы
            # пустить кандидата в архив с оценкой, которой не существует.
            if FITNESS_BOOK == "b2":
                out = _sentinels()
                out.update({"coverage": coverage, "rank_ic": float(rep["rank_ic"]),
                            "signal_turnover_ann": signal_turnover_ann, "b2_ok": 0.0})
                return out
        # ТЗ п.7 metric card, computed inside the evolution loop for every candidate:
        # PnL (net_pnl), Sharpe over RUONIA, Calmar (primary by default), MDD, Sortino.
        sortino = float(m.get("sortino", float("nan")))
        if not np.isfinite(sortino):
            sortino = _sortino(metric_observations(net).values)
        out = {
            "sharpe": sharpe,
            "calmar": calmar,
            "mdd": float(m["max_drawdown"]),
            "net_pnl": float(m["net_pnl"]),
            "sortino": sortino,
            "rank_ic": float(rep["rank_ic"]),
            "ic": float(rep["ic"]),
            "icir": float(rep["icir"]),
            "rank_icir": float(rep["rank_icir"]),
            "ic_tstat": float(rep["ic_tstat"]),
            "pos_ic_bars": float(rep["pos_ic_bars"]),
            "quantile_spread": float(rep["quantile_spread"]),
            "coverage": coverage,
            "rank_icir_recency": float(rank_icir_recency),
            "martin_recency": float(martin_recency),
            "selection_pnl": selection_pnl,
            "ulcer": float(m["ulcer"]),
            "turnover_ann": float(m["turnover_ann"]),
            "signal_turnover_ann": signal_turnover_ann,
            "pit_fill_frac": float(pit_fill_frac),
            **b2_card,
        }
        # Поведенческие оси MAP-Elites подаются в сетку после преобразования Розенблатта
        # (П-22): занятая область в исходных метриках диагональная полоса, потому что оси
        # зависимы, и прямоугольная сетка держала занятыми 8-11% клеток из 480. После
        # преобразования каждая координата равномерна на [0,1], вторая очищена от
        # зависимости от первой, и линейное разбиение отрезка тождественно квантильному
        # разбиению исходной метрики. Узлы заморожены на опорной выборке пула
        # (foundation/behavior_knots.json), поэтому клетки сопоставимы между вариантами.
        raw_axes = {
            "ic_decay_horizon": float(rep["ic_decay_horizon"]),
            "factor_autocorr": float(rep["factor_autocorr"]),
            "style_max_corr": _style_max_corr(factor, panel, ret_wide),
        }
        out.update(to_uniform(raw_axes))
        out.update({f"{k}_raw": v for k, v in raw_axes.items()})
        # Пять объявленных формул (Э-3). Каждая минус один и тот же регуляризатор оборота
        # R (П-18), поэтому лестница сравнений различает ровно одно решение на ступеньку.
        # rank_ic умножается на 100 (единицы: процентные пункты RankIC): сырые дневные
        # RankIC лежат в 0.01-0.04, и на таком плоском ландшафте эволюция голодала
        # (exp_4: 8750 осиротевших мутаций к пятому поколению).
        # f3 берётся АННУАЛИЗИРОВАННЫМ (x sqrt(252)), как и f4: иначе соседние ступеньки
        # лестницы различались бы двумя решениями сразу, взвешиванием по свежести и
        # масштабом, и разницу между ними не к чему было бы отнести.
        # Книжные величины берутся из той книги, которая объявлена до запуска
        # (ALPHA_FITNESS_BOOK). У B1 для f5 берётся селекционный ряд, у B2 её собственный:
        # она нейтральна по построению, вычитать рыночную часть не из чего.
        if FITNESS_BOOK == "b2":
            book_net_pnl = float(b2_card["b2_net_pnl"])
            book_martin = float(b2_martin)
        else:
            book_net_pnl = float(m["net_pnl"])
            book_martin = float(martin_recency)
        fitness_core = {
            "f1_net_pnl": book_net_pnl,
            "f2_ic": float(rep["rank_ic"]) * 100.0,
            "f3_icir": float(rep["rank_icir"]) * np.sqrt(ANNUAL_BARS),
            "f4_ricir": float(rank_icir_recency),
            "f5_martin": book_martin,
        }.get(FITNESS_METRIC)
        if CUSTOM_OBJECTIVE is not None:
            fitness_core = evaluate_objective(
                CUSTOM_OBJECTIVE, metrics={**out, "turnover_reg": float(turnover_reg)},
                factor=factor, panel=panel if readout_start is None else panel.loc[readout_start:], returns={"b1": net, "b2": b2.net if b2 is not None else None})
        out["fitness"] = float(fitness_core if CUSTOM_OBJECTIVE is not None else fitness_core - turnover_reg)
        # Из какой книги взято число: 1 это B1, 2 это B2. Пишется в карту, чтобы архив сам
        # себя описывал и прогоны Э-4 нельзя было спутать с прогонами Э-3.
        out["fitness_book"] = 2.0 if FITNESS_BOOK == "b2" else 1.0
        out["fitness_core"] = float(fitness_core)
        out["turnover_reg"] = float(turnover_reg)

        # Lenient archive-validity: the candidate ran, covers enough names, and trades a live
        # book. The statistical admission gates (t-stat, ICIR, ADF, DSR, PBO) are Stage 2.
        runnable = (coverage >= COVERAGE_MIN and calmar > SENTINEL + 1e-6
                    and float(net.std()) > 0 and out["rank_ic"] == out["rank_ic"])
        out["is_valid"] = 1.0 if runnable else 0.0
        out["clone_rejected"] = 0.0
        if clone_sig is not None and runnable:
            try:
                _clone_save(clone_sig, fitness_pre)
            except OSError:
                pass  # a full/broken cache dir must not invalidate the candidate

        for k, v in out.items():
            if v is None or (isinstance(v, float) and not np.isfinite(v)):
                out[k] = SENTINEL if k in _RATIO_KEYS else 0.0
        return out
    except Exception as exc:
        if strict:
            raise
        import warnings
        warnings.warn(f"alpha validation failed: {type(exc).__name__}: {exc}", RuntimeWarning, stacklevel=2)
        return _sentinels()
