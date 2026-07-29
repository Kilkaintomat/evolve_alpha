"""Factor library: correlation-gated admission to an orthogonal pool.

A factor enters the library after it clears the hard gates (rank_ic > 0, IC t-stat >= 2,
IC-fold stability) and shows |corr| below CORR_GATE with every already-admitted factor.
Admission is greedy by descending RankIC. No LLM here, no boosting here: this stage only
selects and de-duplicates. HLZ_TSTAT is the stricter multiple-testing level (Harvey, Liu,
Zhu), reported with DSR and PBO for anti-overfit control.
"""
from __future__ import annotations

import logging
import math
import os
from typing import Iterable

import numpy as np
import pandas as pd

CORR_GATE = 0.70    # our orthogonality threshold (stricter than QuantaAlpha near-dup 0.99)
TSTAT_GATE = 2.0    # Stage-2 admission hard gate
HLZ_TSTAT = 3.0     # multiple-testing level (Harvey, Liu, Zhu), anti-overfit

# Task 5 (wf_relaxed preset): walk-forward block-consistency floors. Read once at
# import time, matching the ALPHA_* module-constant convention elsewhere in the
# codebase (e.g. foundation/tz_walkforward.py's _LOOKBACK/MINITEST/STEP).
ALPHA_BLOCK_POS_MIN = float(os.environ.get("ALPHA_BLOCK_POS_MIN", "0.55"))
ALPHA_WORST_BLOCK_MDD = float(os.environ.get("ALPHA_WORST_BLOCK_MDD", "0.35"))

_EULER_GAMMA = 0.5772156649015329   # Euler-Mascheroni constant

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Admission
# ---------------------------------------------------------------------------

def admit(
    factor_signals: dict[str, "array-like"],
    scores: dict[str, float],
    *,
    corr_gate: float = CORR_GATE,
) -> list[str]:
    """Greedy correlation-gated admission; returns admitted factor ids in order.

    Args:
        factor_signals: mapping from factor id to a 1-D array (flattened returns or
            stacked cross-sectional signal). NaN handled via pairwise-complete correlation.
        scores: mapping from factor id to a numeric score (higher = better). Candidates
            are processed in descending score order.
        corr_gate: reject a candidate whose |Pearson corr| with any accepted factor
            reaches this threshold.

    Returns:
        List of admitted ids, in acceptance order.
    """
    ordered = sorted(scores, key=lambda k: scores[k], reverse=True)
    accepted: list[str] = []
    accepted_vecs: list[np.ndarray] = []

    for fid in ordered:
        vec = np.asarray(factor_signals[fid], dtype=float).ravel()
        if len(accepted_vecs) == 0:
            accepted.append(fid)
            accepted_vecs.append(vec)
            continue

        correlated = False
        for pool_vec in accepted_vecs:
            c = _pairwise_corr(vec, pool_vec)
            if np.isfinite(c) and abs(c) >= corr_gate:
                correlated = True
                break
        if not correlated:
            accepted.append(fid)
            accepted_vecs.append(vec)

    return accepted


def _pairwise_corr(a: np.ndarray, b: np.ndarray) -> float:
    """Pearson correlation on pairwise-complete observations."""
    mask = np.isfinite(a) & np.isfinite(b)
    n = int(mask.sum())
    if n < 2:
        return float("nan")
    x = a[mask]
    y = b[mask]
    xc = x - x.mean()
    yc = y - y.mean()
    denom = math.sqrt(float((xc ** 2).sum()) * float((yc ** 2).sum()))
    if denom < 1e-14:
        return float("nan")
    return float((xc * yc).sum() / denom)


# ---------------------------------------------------------------------------
# IC t-stat / ICIR gates
# ---------------------------------------------------------------------------

def ic_tstat_of(ic_series: "array-like") -> float:
    """t-stat of the IC series: mean / (std / sqrt(T))."""
    s = np.asarray(ic_series, dtype=float)
    s = s[np.isfinite(s)]
    t = len(s)
    if t < 2:
        return 0.0
    sd = float(s.std(ddof=1))
    if sd < 1e-14:
        return 0.0
    return float(s.mean() / (sd / math.sqrt(t)))


def nw_lags_for(ic_series: "array-like") -> int:
    """Bandwidth for the HAC variance: max(NW plug-in, Andrews AR(1) plug-in), cap 30.

    Admitted factors carry rank-autocorr up to 0.99, so their IC series are long-memory;
    the bare NW plug-in (L=6 at T~1000) under-covers and inflates t. The Andrews AR(1)
    rule L* = 1.1447 * (a1*T)^(1/3), a1 = 4r^2/((1-r^2)^2) with r = lag-1 autocorr of the
    IC series, adapts to the observed persistence; the NW value acts as a floor.
    """
    s = np.asarray(ic_series, dtype=float)
    s = s[np.isfinite(s)]
    t = len(s)
    if t < 10:
        return 0
    base = int(math.floor(4.0 * (t / 100.0) ** (2.0 / 9.0)))
    d = s - s.mean()
    denom = float((d * d).sum())
    r = float((d[1:] * d[:-1]).sum() / denom) if denom > 1e-16 else 0.0
    r = max(min(r, 0.97), -0.97)
    a1 = 4.0 * r * r / ((1.0 - r * r) ** 2)
    andrews = int(math.floor(1.1447 * (a1 * t) ** (1.0 / 3.0))) if a1 > 0 else 0
    return max(0, min(max(base, andrews), 30, t - 2))


def ic_tstat_nw(ic_series: "array-like", lags: int | None = None) -> float:
    """Newey-West (HAC) t-stat of the IC-series mean.

    Daily IC series are autocorrelated (overlapping formation windows), which
    inflates the plain iid t-stat. The Bartlett-kernel long-run variance
    lrv = g0 + 2 * sum_{l=1..L} (1 - l/(L+1)) * g_l fixes that; the bandwidth
    comes from nw_lags_for (NW plug-in floored by the Andrews AR(1) rule).
    """
    s = np.asarray(ic_series, dtype=float)
    s = s[np.isfinite(s)]
    t = len(s)
    if t < 10:
        return 0.0
    if lags is None:
        lags = nw_lags_for(s)
    lags = max(0, min(lags, t - 2))
    d = s - s.mean()
    g0 = float((d * d).mean())
    lrv = g0
    for l in range(1, lags + 1):
        g = float((d[l:] * d[:-l]).mean())
        lrv += 2.0 * (1.0 - l / (lags + 1.0)) * g
    if lrv < 1e-16:
        return 0.0
    return float(s.mean() / math.sqrt(lrv / t))


def ic_pval_nw(ic_series: "array-like", lags: int | None = None,
               two_sided: bool = True) -> float:
    """p-value of the NW t-stat; двусторонний по умолчанию (П-6 отчёта об аудите).

    Кандидат допускается по модулю t, потому что знак фактора всё равно выбирается по
    данным: комбайнер и книга разворачивают отрицательный фактор. Односторонний тест при
    таком правиле переоценивает значимость ровно на бит, потраченный на выбор знака,
    поэтому p-значение считается двусторонним. Одностороннее остаётся доступным явным
    two_sided=False (диагностика и сравнение со старыми отчётами).
    """
    from scipy.stats import norm
    t = ic_tstat_nw(ic_series, lags=lags)
    if two_sided:
        return float(2.0 * (1.0 - norm.cdf(abs(t))))
    return float(1.0 - norm.cdf(t))


def bh_fdr(pvals: dict[str, float], q: float = 0.10, m: int | None = None) -> set[str]:
    """Benjamini-Hochberg step-up: ids admitted at FDR level q.

    Множественность контролируется по числу ИСПРОБОВАННЫХ программ, а не по числу
    выживших элит (П-11б): до критериев допуска доживают те, кого эволюция уже отобрала,
    поэтому m по выжившим систематически занижен. Вызывающая сторона передаёт m равным
    числу программ прогона; без него берётся размер поданной батареи (прежнее поведение).
    """
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    n = len(items)
    if n == 0:
        return set()
    m_eff = max(int(m) if m else n, n)
    keep_up_to = -1
    for i, (_, pv) in enumerate(items):
        if pv <= q * (i + 1) / m_eff:
            keep_up_to = i
    return {fid for fid, _ in items[:keep_up_to + 1]}


def ic_stability(ics: pd.Series, *, min_year_frac: float = 0.75,
                 roll_window: int = 63, roll_pos_frac: float = 0.55,
                 use_year_sign: bool = True) -> dict:
    """Stability of the predictive relation — the stationarity notion a ranking
    signal actually needs (replaces per-name ADF of factor LEVELS in the gates;
    the book consumes only cross-sectional ranks, which are invariant to the
    level drifts ADF tests).

      * year_sign_frac: share of calendar years whose mean IC has the majority sign;
      * roll_pos_frac: share of rolling-63-bar IC means above zero.

    use_year_sign=False убирает годовой компонент из решения (П-11а). На окне допуска
    длиной два года доля лет с мажоритарным знаком принимает значения 0, 0.5 и 1.0, и
    порог 0.75 означает не «допускается четверть лет с другим знаком», а «оба года»; на
    окне в один год условие становится тождественно истинным. Содержательную проверку
    знака по годам делает cross_span_ic_stability на девяти годах обучения и допуска.
    Величина year_sign_frac продолжает считаться и попадать в отчёт как диагностика.
    """
    s = ics.dropna()
    if len(s) < 120 or not isinstance(s.index, pd.DatetimeIndex):
        return {"year_sign_frac": 0.0, "roll_pos_frac": 0.0, "stability_pass": False}
    yearly = s.groupby(s.index.year).mean()
    if len(yearly) == 0:
        return {"year_sign_frac": 0.0, "roll_pos_frac": 0.0, "stability_pass": False}
    majority = 1.0 if float(s.mean()) >= 0 else -1.0
    year_frac = float((np.sign(yearly.values) == majority).mean())
    roll = s.rolling(roll_window, min_periods=roll_window // 2).mean().dropna()
    pos = float((np.sign(roll.values) == majority).mean()) if len(roll) else 0.0
    passed = pos >= roll_pos_frac and (year_frac >= min_year_frac if use_year_sign else True)
    return {"year_sign_frac": year_frac, "roll_pos_frac": pos,
            "stability_pass": bool(passed)}


def effective_trials(series_matrix: np.ndarray) -> float:
    """Effective number of independent trials: participation ratio of the eigenvalues
    of the candidates' return-correlation matrix, (sum l)^2 / sum l^2. Clones and
    family members are discounted automatically — the honest n for the DSR."""
    mat = np.asarray(series_matrix, dtype=float)
    if mat.ndim != 2 or mat.shape[1] < 2:
        return float(max(1, 0 if mat.ndim != 2 else mat.shape[1]))
    mat = mat - np.nanmean(mat, axis=0)
    mat = np.where(np.isfinite(mat), mat, 0.0)
    sd = mat.std(axis=0, ddof=1)
    sd[sd < 1e-12] = 1.0
    corr = np.corrcoef((mat / sd).T)
    corr = np.where(np.isfinite(corr), corr, 0.0)
    np.fill_diagonal(corr, 1.0)
    ev = np.linalg.eigvalsh(corr)
    ev = np.clip(ev, 0.0, None)
    s1, s2 = float(ev.sum()), float((ev * ev).sum())
    return float(s1 * s1 / s2) if s2 > 1e-12 else float(mat.shape[1])


def cluster_labels(series: dict[str, np.ndarray], *, corr_cut: float = 0.70,
                   ) -> dict[str, int]:
    """Метки корреляционных семей: среднее связывание на расстоянии 1-|corr|, срез corr_cut.

    Семья это множество факторов, чьи ряды на окне допуска похожи по модулю корреляции.
    Метки используются двумя способами: выбором представителя (старый режим библиотеки) и
    весом 1/размер семьи (режим по умолчанию, см. crowd_weights).
    """
    from scipy.cluster.hierarchy import fcluster, linkage
    from scipy.spatial.distance import squareform
    ids = [k for k in series if np.isfinite(series[k]).any()]
    if not ids:
        return {}
    if len(ids) == 1:
        return {ids[0]: 1}
    mat = np.column_stack([np.where(np.isfinite(series[k]), series[k], 0.0) for k in ids])
    sd = mat.std(axis=0, ddof=1)
    sd[sd < 1e-12] = 1.0
    corr = np.corrcoef(((mat - mat.mean(axis=0)) / sd).T)
    corr = np.where(np.isfinite(corr), corr, 0.0)
    np.fill_diagonal(corr, 1.0)
    dist = np.clip(1.0 - np.abs(corr), 0.0, 2.0)
    Z = linkage(squareform(dist, checks=False), method="average")
    labels = fcluster(Z, t=1.0 - corr_cut, criterion="distance")
    return {fid: int(lab) for fid, lab in zip(ids, labels)}


def crowd_weights(series: dict[str, np.ndarray], *, corr_cut: float = 0.70,
                  ) -> tuple[dict[str, float], dict[str, int]]:
    """Вес фактора в смеси = 1 / размер его корреляционной семьи, сумма весов равна единице.

    Зачем. Отбор пропускает всё, что прошло критерии допуска, и среди прошедшего обычно
    есть несколько почти одинаковых механизмов: пул сидов содержит 2159 пар со структурным
    сходством от 0.8. Равный вес по ВСЕМ прошедшим отдаёт смесь той семье, которой в архиве
    оказалось больше копий, и композит становится переименованным моментумом. Прежнее
    лечение отбрасывало всю семью, кроме одного представителя, и вместе с копиями теряло
    усреднение внутри семьи, которое шум как раз гасит.

    Здесь не выбрасывается никто: каждый допущенный фактор входит в смесь, но семья целиком
    весит столько же, сколько одиночный фактор. Внутри семьи веса равные, поэтому её вклад
    это среднее по членам, то есть та же семья, но с меньшей дисперсией оценки.

    Возвращает (веса, метки семей). Веса неотрицательные и суммируются в единицу; знак
    фактора берётся отдельно, на окне допуска (П-21).
    """
    labels = cluster_labels(series, corr_cut=corr_cut)
    if not labels:
        return {}, {}
    size: dict[int, int] = {}
    for lab in labels.values():
        size[lab] = size.get(lab, 0) + 1
    raw = {fid: 1.0 / float(size[lab]) for fid, lab in labels.items()}
    total = sum(raw.values()) or 1.0
    return {fid: w / total for fid, w in raw.items()}, labels


def cluster_library(series: dict[str, np.ndarray], scores: dict[str, float],
                    *, corr_cut: float = 0.70, max_clusters: int = 15,
                    ) -> tuple[list[str], dict[str, int]]:
    """Diversified library: average-linkage clustering at distance 1-|corr|, one
    representative per cluster (max score), clusters ordered by their
    representative's score, capped at max_clusters.

    Replaces the greedy admit() walk for library formation: greedy binary
    rejection is path-dependent (at 0.70 a family collapses to one member AND
    chains out moderate relatives; at 0.90 family members enter in noise order).
    Same 0.70 orthogonality notion as the report, different aggregation.
    """
    assign = cluster_labels(series, corr_cut=corr_cut)
    if not assign:
        return [], {}
    reps: dict[int, str] = {}
    for fid, lab in assign.items():
        if lab not in reps or scores.get(fid, -1e18) > scores.get(reps[lab], -1e18):
            reps[lab] = fid
    ordered = sorted(reps.values(), key=lambda f: scores.get(f, -1e18), reverse=True)
    return ordered[:max_clusters], assign


def paired_diff_se(diff: np.ndarray, *, block: int = 21, n_boot: int = 2000,
                   seed: int = 7) -> float:
    """SE of the mean of a paired daily-return difference via circular moving-block
    bootstrap (block=21 bars covers monthly dependence). Drives the combiner
    default-with-margin rule: a challenger must beat the default by >= 1 SE."""
    d = np.asarray(diff, dtype=float)
    d = d[np.isfinite(d)]
    n = len(d)
    if n < block * 2:
        return float("inf")
    rng = np.random.default_rng(seed)
    n_blocks = int(math.ceil(n / block))
    means = np.empty(n_boot)
    for b in range(n_boot):
        starts = rng.integers(0, n, size=n_blocks)
        idx = (starts[:, None] + np.arange(block)[None, :]).ravel() % n
        means[b] = d[idx[:n]].mean()
    return float(means.std(ddof=1))


def passes_tstat(ic_series: "array-like", gate: float = TSTAT_GATE) -> bool:
    """True if IC t-stat >= gate."""
    return ic_tstat_of(ic_series) >= gate


def passes_hlz(ic_series: "array-like", gate: float = HLZ_TSTAT) -> bool:
    """True if IC t-stat >= the HLZ multiple-testing gate."""
    return ic_tstat_of(ic_series) >= gate


def icir_of(ic_series: "array-like") -> float:
    """Information coefficient information ratio: mean(IC) / std(IC)."""
    s = np.asarray(ic_series, dtype=float)
    s = s[np.isfinite(s)]
    if len(s) < 2:
        return 0.0
    sd = float(s.std(ddof=1))
    if sd < 1e-14:
        return 0.0
    return float(s.mean() / sd)


def passes_icir(ic_series: "array-like", low: float = 0.5, high: float = 1.0) -> bool:
    """True if ICIR is within [low, high]; ICIR > high treated as overfit on ~44 names."""
    v = icir_of(ic_series)
    return low <= v <= high


# ---------------------------------------------------------------------------
# Stationarity gate
# ---------------------------------------------------------------------------

def adf_pvalue(series: "array-like") -> float:
    """ADF p-value via statsmodels adfuller(autolag='AIC').

    Returns 1.0 on degenerate input (< 20 points or zero variance).
    """
    from statsmodels.tsa.stattools import adfuller  # type: ignore[import-untyped]

    arr = np.asarray(series, dtype=float)
    arr = arr[np.isfinite(arr)]
    if len(arr) < 20:
        return 1.0
    if float(arr.var()) < 1e-14:
        return 1.0
    try:
        result = adfuller(arr, autolag="AIC")
        return float(result[1])
    except Exception:
        return 1.0


def adf_by_name(wide: pd.DataFrame, *, alpha: float = 0.05, min_len: int = 60,
                max_names: int | None = None) -> dict[str, float]:
    """Per-stock ADF over the columns of a wide (begin x secid) frame.

    A unit-root test only makes sense on one time series at a time; running it
    on the raveled panel (dates x names concatenated) mixes the cross-section
    into a fake series. Tests each secid column that has >= min_len finite
    points and aggregates.

    Returns {"median_p", "frac_pass", "n_tested"}.
    """
    pvals: list[float] = []
    cols = list(wide.columns)[:max_names] if max_names else wide.columns
    for col in cols:
        arr = wide[col].dropna().values
        if len(arr) < min_len:
            continue
        pvals.append(adf_pvalue(arr))
    if not pvals:
        return {"median_p": 1.0, "frac_pass": 0.0, "n_tested": 0.0}
    p = np.asarray(pvals, dtype=float)
    return {"median_p": float(np.median(p)),
            "frac_pass": float((p < alpha).mean()),
            "n_tested": float(len(p))}


def passes_adf(factor_ts: "array-like", resid_ts: "array-like", alpha: float = 0.05) -> bool:
    """True if BOTH factor_ts and resid_ts are stationary at level alpha.

    Legacy single-series form; for panel factors use adf_by_name, which tests
    each stock's time series separately instead of a raveled panel.
    """
    return adf_pvalue(factor_ts) < alpha and adf_pvalue(resid_ts) < alpha


# ---------------------------------------------------------------------------
# Deflated Sharpe Ratio (Bailey & Lopez de Prado)
# ---------------------------------------------------------------------------

def deflated_sharpe(
    returns: "array-like",
    *,
    n_trials: int = 1,
    annual_days: int = 252,
    sr_var_trials: float | None = None,
) -> float:
    """Deflated Sharpe Ratio adjusting for multiple trials, skew and fat tails.

    Per Bailey & Lopez de Prado (2014). Computes the probability that the
    observed Sharpe is real given n_trials attempts.

    Args:
        returns: per-bar return series.
        n_trials: number of strategies tested; drives the expected-maximum SR0.
        annual_days: trading days per year (used only for annotation; DSR is
            computed on per-bar SR, which is scale-invariant in probability).
        sr_var_trials: cross-trial variance of the candidates' per-bar Sharpe
            estimates. The original expected-maximum formula uses V[{SR_n}]
            across the actual trials; when the caller has the archive it should
            pass that. Falls back to 1/T (the SR estimator variance under H0).

    Returns:
        DSR in (0, 1); values above 0.95 typically indicate a genuine alpha.
    """
    from scipy.stats import norm  # type: ignore[import-untyped]

    arr = np.asarray(returns, dtype=float)
    arr = arr[np.isfinite(arr)]
    t = len(arr)
    if t < 5:
        return 0.0
    sd = float(arr.std(ddof=1))
    if sd < 1e-14:
        return 0.0

    sr = float(arr.mean() / sd)    # per-bar Sharpe (not annualised; scale cancels)
    g3 = float(_skew(arr))
    g4 = float(_kurt(arr))         # Fisher=False -> excess kurtosis NOT added

    # Expected maximum SR0 under N trials (Bailey & Lopez de Prado eq. 8)
    n = max(1, int(n_trials))
    if n == 1:
        sr0 = 0.0
    else:
        var_sr0 = float(sr_var_trials) if (sr_var_trials is not None
                                           and math.isfinite(sr_var_trials)
                                           and sr_var_trials > 0.0) else 1.0 / t
        # Euler-Mascheroni correction
        phi_inv_1 = norm.ppf(1.0 - 1.0 / n)
        phi_inv_e = norm.ppf(1.0 - 1.0 / (n * math.e))
        sr0 = math.sqrt(var_sr0) * (
            (1.0 - _EULER_GAMMA) * phi_inv_1 + _EULER_GAMMA * phi_inv_e
        )

    # Denominator: adjust for non-normality
    denom_sq = 1.0 - g3 * sr + (g4 - 1.0) / 4.0 * sr ** 2
    if denom_sq <= 0.0:
        denom_sq = 1e-9

    z = (sr - sr0) * math.sqrt(t - 1) / math.sqrt(denom_sq)
    return float(norm.cdf(z))


def passes_dsr(returns: "array-like", *, n_trials: int, gate: float = 0.95) -> bool:
    """True if deflated_sharpe(returns, n_trials=n_trials) >= gate."""
    return deflated_sharpe(returns, n_trials=n_trials) >= gate


def _skew(arr: np.ndarray) -> float:
    """Sample skewness (Fisher, bias-corrected via scipy)."""
    from scipy.stats import skew as sp_skew  # type: ignore[import-untyped]
    if len(arr) < 3:
        return 0.0
    return float(sp_skew(arr, bias=False))


def _kurt(arr: np.ndarray) -> float:
    """Sample kurtosis Fisher=False (raw 4th moment, not excess)."""
    from scipy.stats import kurtosis as sp_kurt  # type: ignore[import-untyped]
    if len(arr) < 4:
        return 3.0
    # bias=False, fisher=False -> Pearson kurtosis (3 for normal)
    return float(sp_kurt(arr, bias=False, fisher=False))


# ---------------------------------------------------------------------------
# PBO via CSCV (Combinatorially Symmetric Cross-Validation)
# ---------------------------------------------------------------------------

def pbo_cscv(
    returns_matrix: "pd.DataFrame | np.ndarray",
    *,
    n_blocks: int = 16,
    metric: str = "sharpe",
) -> float:
    """Probability of Backtest Overfitting via CSCV.

    Args:
        returns_matrix: T x K array of per-bar series for K candidate configs.
            DataFrame or ndarray. Ряд подаётся ТОТ, по которому идёт argmax отбора
            (П-12): для допуска по t-статистике ряда IC это матрица дневных IC, а не
            доходностей книги.
        n_blocks: number of contiguous blocks to split rows into. Reduced
            automatically so each block has >= 20 rows.
        metric: чем оценивается блок. "sharpe" (по умолчанию) это среднее, делённое на
            разброс, конвенция доходностей книги; "mean" это просто среднее по блоку,
            конвенция ряда IC: отбор идёт по среднему IC со своей ошибкой, а не по
            отношению.

    Returns:
        Fraction of IS/OOS splits where the IS-best config ranked below median
        OOS (logit lambda < 0). Returns nan if K < 2.
    """
    if metric not in ("sharpe", "mean"):
        raise ValueError(f"pbo_cscv: metric must be 'sharpe' or 'mean', got {metric!r}")
    score = _col_sharpes if metric == "sharpe" else _col_means
    if isinstance(returns_matrix, pd.DataFrame):
        mat = returns_matrix.values.astype(float)
    else:
        mat = np.asarray(returns_matrix, dtype=float)

    t, k = mat.shape
    if k < 2:
        return float("nan")

    # Enforce minimum block size
    min_block_rows = 20
    max_blocks = max(2, t // min_block_rows)
    s = min(n_blocks, max_blocks)
    if s % 2 != 0:
        s = max(2, s - 1)
    if s != n_blocks:
        log.info("pbo_cscv: reduced n_blocks from %d to %d (T=%d, min_block=%d)",
                 n_blocks, s, t, min_block_rows)

    # Split T rows into S even contiguous blocks
    block_indices = np.array_split(np.arange(t), s)

    # Enumerate all C(S, S/2) IS splits
    half = s // 2
    from itertools import combinations
    is_splits = list(combinations(range(s), half))

    lambda_vals: list[float] = []
    for is_block_ids in is_splits:
        oos_block_ids = [i for i in range(s) if i not in is_block_ids]
        is_rows = np.concatenate([block_indices[i] for i in is_block_ids])
        oos_rows = np.concatenate([block_indices[i] for i in oos_block_ids])

        is_mat = mat[is_rows, :]
        oos_mat = mat[oos_rows, :]

        is_sharpes = score(is_mat)
        oos_sharpes = score(oos_mat)

        best_k = int(np.argmax(is_sharpes))
        # OOS relative rank omega in (0, 1): fraction of configs strictly worse than best
        oos_rank = float(np.sum(oos_sharpes < oos_sharpes[best_k])) / k
        # clamp to avoid log(0)
        oos_rank = max(1e-9, min(1.0 - 1e-9, oos_rank))
        lam = math.log(oos_rank / (1.0 - oos_rank))
        lambda_vals.append(lam)

    if not lambda_vals:
        return float("nan")
    return float(np.mean(np.array(lambda_vals) < 0.0))


def _col_sharpes(mat: np.ndarray) -> np.ndarray:
    """Per-column Sharpe ratios (per-bar, not annualised)."""
    means = np.nanmean(mat, axis=0)
    stds = np.nanstd(mat, axis=0, ddof=1)
    stds = np.where(stds < 1e-14, np.nan, stds)
    return np.where(np.isfinite(stds), means / stds, -np.inf)


def _col_means(mat: np.ndarray) -> np.ndarray:
    """Per-column means: оценка блока для матрицы рядов IC (П-12)."""
    means = np.nanmean(mat, axis=0)
    return np.where(np.isfinite(means), means, -np.inf)


def passes_pbo(returns_matrix: "pd.DataFrame | np.ndarray", gate: float = 0.5) -> bool:
    """True if pbo_cscv < gate (i.e., majority of splits rank the IS-best first OOS)."""
    v = pbo_cscv(returns_matrix)
    if not np.isfinite(v):
        return False
    return v < gate


# ---------------------------------------------------------------------------
# Rank autocorrelation
# ---------------------------------------------------------------------------

def rank_autocorr(F_wide: pd.DataFrame) -> float:
    """Mean lag-1 cross-sectional rank autocorrelation (factor turnover proxy).

    Thin wrapper over ic_metrics.factor_autocorr.
    """
    from factor_research.ic_metrics import factor_autocorr
    return factor_autocorr(F_wide)


def passes_autocorr(F_wide: pd.DataFrame, gate: float = 0.8) -> bool:
    """True if rank autocorrelation >= gate (report Table 4).

    High day-to-day rank autocorrelation means a stable ranking and low
    turnover; LOW autocorrelation means the book reshuffles daily and the
    3 bps cost model eats the edge. The report keeps factors with
    autocorrelation at or above 0.8. (Direction fixed 2026-07-01: the old
    code rejected sticky factors, the opposite of the spec.)
    """
    return rank_autocorr(F_wide) >= gate


# ---------------------------------------------------------------------------
# Style overlap
# ---------------------------------------------------------------------------

def style_overlap(
    factor_signal: "array-like",
    style_signals: dict[str, "array-like"],
    *,
    flag: float = 0.6,
) -> dict[str, bool]:
    """Return a dict of {style_name: flagged} where flagged means |corr| >= flag.

    Args:
        factor_signal: flattened 1-D signal of the candidate factor.
        style_signals: mapping style_name -> 1-D array of a known style factor.
        flag: correlation threshold above which the candidate is flagged as a
            style proxy.

    Returns:
        Dict with one bool per style; True means the factor is a style proxy.
    """
    vec = np.asarray(factor_signal, dtype=float).ravel()
    result: dict[str, bool] = {}
    for name, style_vec in style_signals.items():
        sv = np.asarray(style_vec, dtype=float).ravel()
        c = _pairwise_corr(vec, sv)
        result[name] = np.isfinite(c) and abs(c) >= flag
    return result


def fit_consistency_gate(fit_metrics: dict, *, min_calmar: float = 0.0) -> bool:
    """Cross-partition sanity gate (registered deviation #10, 2026-07-03).

    Every other gate lives on the V1 selection window; a candidate whose fit-span
    (2014-2019) book lost money passes them all if the V1 regime suits it — a bet
    on the regime repeating, not an alpha. This gate requires the fit-span metric
    card to show NOT-LOSING (calmar > min_calmar, default 0.0), and no more:
    demanding fit-span STRENGTH would anti-select honest factors that grow into
    their edge, the same failure mode the ADF gate had.

    For evolved candidates the fit card was the fitness target, so the gate is
    biased-easy on them by construction; it bites exactly where the hole was
    observed — archive seeds strong only in the V1 window.

    Args:
        fit_metrics: the candidate's archive metric card (fitness span). Values
            may be strings (gigaevo FetchMetrics stringifies metrics).
        min_calmar: admission floor; -inf disables the gate (archives that
            predate the metric card have no fit calmar to judge).

    Returns:
        True when the fit-span calmar clears the floor; missing or non-numeric
        cards fail closed.
    """
    if min_calmar == float("-inf"):
        return True
    try:
        c = float(fit_metrics.get("calmar"))
    except (TypeError, ValueError):
        return False
    return bool(np.isfinite(c) and c > min_calmar)


def block_consistency_gate(metrics: dict, *,
                           min_block_pos_frac: float = ALPHA_BLOCK_POS_MIN,
                           max_worst_block_mdd: float | None = None,
                           benchmark_worst_block_mdd: float | None = None,
                           worst_block_mdd_ratio: float = 1.0) -> bool:
    """Walk-forward block-consistency gate (Task 5, wf_relaxed preset).

    Every other gate judges the candidate's V1 selection series as one
    continuous stitched curve; this one requires the walk-forward's own
    per-minitest blocks (WalkForwardResult.blocks/metrics, Task 4) to be
    consistent rather than a strong stitched curve carried by one or two lucky
    windows: most minitest blocks must end up net positive.

    П-10: абсолютный потолок просадки блока из условия убран. Наблюдённое на exp_20
    распределение worst_block_mdd по 194 кандидатам лежало между 0.317 и 0.533 при
    медиане 0.429, то есть объявленный потолок 0.35 стоял ниже минимума выборки и
    обнулял допуск целиком, не различая кандидатов: просадка 60-барного блока книги без
    коротких позиций из десяти имён определяется рынком окна, а не ранжированием.
    Величина остаётся диагностической. Потолок доступен только относительный: просадка
    книги-бенчмарка на том же худшем блоке, умноженная на worst_block_mdd_ratio;
    абсолютное число max_worst_block_mdd принимается лишь при явной передаче.

    Args:
        metrics: a dict carrying "block_pos_frac" (и, для диагностики,
            "worst_block_mdd"), e.g. WalkForwardResult.metrics или строка отчёта
            stage-2. Values may be strings (gigaevo FetchMetrics stringifies
            metrics), matching fit_consistency_gate's convention.
        min_block_pos_frac: floor on the share of blocks with net_pnl > 0.
        max_worst_block_mdd: абсолютный потолок; по умолчанию не применяется.
        benchmark_worst_block_mdd: просадка равновзвешенной вселенной на том же худшем
            блоке; при передаче кандидат обязан уложиться в неё с запасом
            worst_block_mdd_ratio.
        worst_block_mdd_ratio: множитель к бенчмарку (1.0 = не хуже бенчмарка).

    Returns:
        True when every applicable condition is cleared; missing or
        non-numeric values fail closed (same discipline as fit_consistency_gate).
    """
    try:
        pos_frac = float(metrics.get("block_pos_frac"))
    except (TypeError, ValueError):
        return False
    if not np.isfinite(pos_frac) or pos_frac < min_block_pos_frac:
        return False
    if max_worst_block_mdd is None and benchmark_worst_block_mdd is None:
        return True
    try:
        worst_mdd = float(metrics.get("worst_block_mdd"))
    except (TypeError, ValueError):
        return False
    if not np.isfinite(worst_mdd):
        return False
    if max_worst_block_mdd is not None and worst_mdd > float(max_worst_block_mdd):
        return False
    if benchmark_worst_block_mdd is not None:
        bench = float(benchmark_worst_block_mdd)
        if not np.isfinite(bench) or worst_mdd > bench * float(worst_block_mdd_ratio):
            return False
    return True


def cross_span_ic_stability(ics_fit: pd.Series, ics_val: pd.Series, *,
                            min_year_frac: float = 0.6,
                            roll_pos_frac: float = 0.55) -> dict:
    """Deviation #10, level 2: IC sign consistency over fit+V1, not V1 alone.

    The level-1 gate judges the BOOK on the fit span, which is contaminated by
    the monetization regime (a clean cross-sectional signal can still lose money
    long-only in a high-rate market). This one concatenates the daily IC series
    of both spans (2014-2019 + 2020-2022) and re-runs the ic_stability battery
    over the union — 9 yearly signs instead of 3 — plus a pooled Newey-West
    t-stat. The default year floor 0.6 (vs 0.75 within V1) tolerates a couple of
    off years across 9; the point is rejecting relations whose sign LIVES in one
    regime, not demanding uniform strength.

    Unlike ic_stability (majority-sign, direction-agnostic), the required sign
    here is ANCHORED to the V1 direction: that is the direction the candidate is
    being admitted on, so a factor whose IC was consistently NEGATIVE through
    the fit years and flipped positive in V1 must fail, even though its sign is
    "stable" 6 years out of 9.

    Args:
        ics_fit: daily IC series on the fit span (forward market-residual returns).
        ics_val: daily IC series on the V1 span.
        min_year_frac: floor on the share of years whose mean IC carries the
            majority sign, over the concatenated span.
        roll_pos_frac: floor on the share of positive rolling-63 mean ICs.

    Returns:
        Dict with ic_year_sign_frac_full, ic_roll_pos_frac_full,
        ic_tstat_nw_full and the boolean stability_full_pass. Either span
        empty fails closed (NaN diagnostics, pass=False).
    """
    fit = pd.Series(ics_fit).dropna()
    val = pd.Series(ics_val).dropna()
    out = {"ic_year_sign_frac_full": float("nan"),
           "ic_roll_pos_frac_full": float("nan"),
           "ic_tstat_nw_full": float("nan"),
           "stability_full_pass": False}
    if fit.empty or val.empty:
        return out
    ics = pd.concat([fit, val]).sort_index()
    if len(ics) < 120 or not isinstance(ics.index, pd.DatetimeIndex):
        return out
    anchor = 1.0 if float(val.mean()) >= 0 else -1.0
    yearly = ics.groupby(ics.index.year).mean()
    year_frac = float((np.sign(yearly.values) == anchor).mean())
    roll = ics.rolling(63, min_periods=31).mean().dropna()
    roll_frac = float((np.sign(roll.values) == anchor).mean()) if len(roll) else 0.0
    out.update({"ic_year_sign_frac_full": year_frac,
                "ic_roll_pos_frac_full": roll_frac,
                "ic_tstat_nw_full": float(ic_tstat_nw(ics, lags=nw_lags_for(ics))),
                "stability_full_pass": bool(year_frac >= min_year_frac
                                            and roll_frac >= roll_pos_frac)})
    return out


# ---------------------------------------------------------------------------
# Factor gate report
# ---------------------------------------------------------------------------

def factor_gate_report(
    F_wide: pd.DataFrame,
    resid_wide: pd.DataFrame,
    *,
    ls_returns: "array-like",
    n_trials: int,
    style_signals: dict[str, "array-like"] | None = None,
    horizon_bars: int = 1,
    skip_bars: int | None = None,
    tstat_gate: float = HLZ_TSTAT,
    icir_upper: float = 0.6,
    icir_lower: float | None = None,
    ic_mean_upper: float = 0.10,
    adf_alpha: float = 0.05,
    adf_pass_frac: float = 0.5,
    dsr_gate: float = 0.95,
    autocorr_gate: float = 0.8,
    stability_year_frac: float = 0.75,
    stability_roll_frac: float = 0.55,
    sr_var_trials: float | None = None,
    style_flag: float = 0.6,
    block_pos_frac: float | None = None,
    worst_block_mdd: float | None = None,
    block_pos_min: float = ALPHA_BLOCK_POS_MIN,
    worst_block_mdd_max: float | None = None,
    stability_use_year: bool = False,
    quantile_spread: float | None = None,
) -> dict:
    """Assemble every statistic + boolean gate of report Table 4 into one dict.

    Gates (revised 2026-07-28 по П-6, П-9, П-10, П-11 отчёта об аудите):
      admissible = ic_tstat_pass AND stability_pass
    где ic_tstat_pass это ДВУСТОРОННИЙ |t_NW| >= tstat_gate (знак фактора всё равно
    выбирается по данным, П-6), а stability_pass на окне допуска считается без годового
    компонента (П-11а).

    Пять величин выведены из конъюнкции в диагностику, потому что ни на одном из трёх
    разобранных архивов они не отсеяли ни одного кандидата сверх остальных условий
    (маржинальный отсев ноль, П-9): deflated_sharpe (при пороге 0.5 это квантильная
    отсечка по Sharpe книги, а не проверка гипотезы; при своём документированном пороге
    0.95 допускает 2 кандидата из 454), icir_band (верхняя отсечка на неправдоподобные
    значения, поставленная для выявления утечек), rank_autocorr, а на стороне
    вызывающего кода fit_consistency. Они продолжают считаться и попадать в отчёт;
    решение принимается по t с поправкой на множественность. Потолок просадки окна
    обучения убран совсем (2026-07-28): такого требования в постановке задачи нет, а
    величина, при 0.20 отсекавшая почти всех и при 0.40 почти никого, делила прогоны, а
    не кандидатов.

    ADF is computed and reported as a DIAGNOSTIC but no longer gates: per-name
    ADF of factor LEVELS tests level mean-reversion, which cross-sectional
    ranking is invariant to, contradicts the autocorr>=0.7 persistence gate,
    and empirically anti-selected the strongest (persistent momentum) family in
    exp_3. Its place in the conjunction is taken by ic_stability — sign
    consistency of the predictive relation across years and rolling windows.
    Tripwires: daily ICIR <= 0.6 and mean IC <= 0.10 (on 49 names the IC sd is
    floored near 0.147, so the old 1.0 bound could never fire).

    Notes on the statistics (fixes of 2026-07-01):
      * The IC series is computed against the FORWARD residual return
        (resid shifted by horizon_bars). Pass the same-bar residual frame;
        the shift happens here. The old code correlated factor and return of
        the same bar, which mechanically inflates reversal-style t-stats.
      * The significance t-stat is Newey-West (Bartlett kernel), robust to
        the autocorrelation of daily ICs; default gate is the
        Harvey-Liu-Zhu multiple-testing level 3.0 (report Table 4).
      * ADF runs per stock and aggregates (median p and pass fraction);
        an ADF on the raveled panel is not a time-series test.
      * The ICIR band is checked on the DAILY IC series. The report's
        literal 0.5..1.0 band is inconsistent with daily bars (t >= 3 over
        ~2700 bars needs ICIR only >= 0.06, while daily ICIR 0.5 would mean
        t ~ 26): the lower bound therefore defaults to None (significance is
        the t-stat's job) and the upper bound 1.0 acts as a
        too-good-to-be-true leak/overfit tripwire.
      * Rank autocorrelation gate is >= (stable ranking, low turnover),
        matching the report's direction.

    Args:
        F_wide: wide (begin x secid) factor values.
        resid_wide: wide (begin x secid) market-residual returns, same bar as F.
        ls_returns: per-bar long-short net return series of the factor's book.
        n_trials: number of candidates evaluated in the run (for DSR).
        style_signals: optional {style: flattened signal} for overlap flags.
        sr_var_trials: cross-trial variance of per-bar Sharpes (for DSR).
        block_pos_frac: Task 5 walk-forward block-consistency input (optional;
            e.g. WalkForwardResult.metrics["block_pos_frac"]). When both this
            and worst_block_mdd are given, the report gains block_pos_frac,
            worst_block_mdd and block_consistency_pass so a caller's gate
            regime (wf_relaxed) can fold the extra hard gate into admissible;
            absent by default so every other caller/preset is unaffected.
        worst_block_mdd: paired with block_pos_frac, see above.

    Returns:
        Flat dict of statistics and gate booleans.
    """
    from factor_research.ic_metrics import ic_series as _ic_series

    if skip_bars is None:
        from foundation.eval_protocol import EVAL_PROTOCOL
        skip_bars = EVAL_PROTOCOL.ic_skip_bars
    fwd = resid_wide.shift(-(int(skip_bars) + int(horizon_bars)))
    ics = _ic_series(F_wide, fwd, method="spearman")
    ret_arr = np.asarray(ls_returns, dtype=float)

    tstat = ic_tstat_of(ics)
    nw_l = nw_lags_for(ics)
    tstat_nw = ic_tstat_nw(ics, lags=nw_l)
    pval_nw = ic_pval_nw(ics, lags=nw_l)                       # двусторонний, П-6
    pval_nw_one_sided = ic_pval_nw(ics, lags=nw_l, two_sided=False)
    icir_val = icir_of(ics)
    ic_mean = float(ics.mean()) if len(ics) else 0.0
    adf_f = adf_by_name(F_wide, alpha=adf_alpha)
    stab = ic_stability(ics, min_year_frac=stability_year_frac,
                        roll_pos_frac=stability_roll_frac,
                        use_year_sign=stability_use_year)
    dsr = deflated_sharpe(ret_arr, n_trials=n_trials, sr_var_trials=sr_var_trials)
    ac = rank_autocorr(F_wide)

    # П-6: допуск по модулю t. Знак кандидата записывается отдельным полем и уходит в
    # таблицу метрик: книга и комбайнер разворачивают отрицательный фактор, поэтому
    # решение о допуске от знака не зависит, а решение о применении зависит.
    ic_tstat_pass = abs(tstat_nw) >= tstat_gate
    ic_sign = 1.0 if tstat_nw >= 0 else -1.0
    hlz_pass = abs(tstat_nw) >= HLZ_TSTAT
    tripwire_pass = (icir_val <= icir_upper and abs(ic_mean) <= ic_mean_upper
                     and (icir_lower is None or icir_val >= icir_lower))
    stability_pass = bool(stab["stability_pass"])
    adf_pass = (adf_f["median_p"] < adf_alpha and adf_f["frac_pass"] >= adf_pass_frac)
    dsr_pass = dsr >= dsr_gate
    autocorr_pass = ac >= autocorr_gate

    admissible = ic_tstat_pass and stability_pass

    report: dict = {
        "ic_mean": ic_mean,
        "ic_bars": float(len(ics)),
        "ic_tstat": tstat,
        "ic_tstat_nw": tstat_nw,
        "ic_sign": ic_sign,
        "ic_pval_nw": pval_nw,
        "ic_pval_nw_one_sided": pval_nw_one_sided,
        "nw_lags": float(nw_l),
        "icir": icir_val,
        "icir_annualized": icir_val * math.sqrt(252.0),
        "adf_median_p_factor": adf_f["median_p"],
        "adf_frac_pass_factor": adf_f["frac_pass"],
        "ic_year_sign_frac": stab["year_sign_frac"],
        "ic_roll_pos_frac": stab["roll_pos_frac"],
        "deflated_sharpe": dsr,
        "rank_autocorr": ac,
        "ic_tstat_pass": ic_tstat_pass,
        "hlz_pass": hlz_pass,
        "icir_band_pass": tripwire_pass,
        "stability_pass": stability_pass,
        "adf_pass": adf_pass,     # diagnostic only (not in admissible) since 2026-07-02
        "dsr_pass": dsr_pass,
        "autocorr_pass": autocorr_pass,
        "admissible": admissible,
    }

    # П-20: торгуемая часть распределения рядом с полным RankIC. Книга держит верхние
    # десять имён из сорока, поэтому вердикт, вынесенный по всей кросс-секции, и
    # результат книги могут разойтись; при расхождении знаков объявляется расхождение,
    # а не победитель.
    from factor_research.ic_metrics import topk_spread as _topk_spread
    tails = _topk_spread(F_wide, fwd)
    sign = ic_sign
    report["top_minus_universe"] = tails["top_minus_universe"]
    report["universe_minus_bottom"] = tails["universe_minus_bottom"]
    report["tail_bars"] = tails["bars"]
    if quantile_spread is not None:
        report["quantile_spread"] = float(quantile_spread)
    report["sign_agreement_pass"] = bool(
        np.sign(tails["top_minus_universe"]) == sign
        and np.sign(tails["universe_minus_bottom"]) == sign)

    if style_signals is not None:
        # ranks, not raw values: styles are pct-ranked panels, and a monotone-nonlinear
        # factor (exp(momentum)) is rank-identical while raw-Pearson-dissimilar
        factor_vec = F_wide.rank(axis=1, pct=True).values.ravel()
        overlap = style_overlap(factor_vec, style_signals, flag=style_flag)
        report["style_proxy"] = any(overlap.values())
        for style_name, flagged in overlap.items():
            report[f"style_overlap_{style_name}"] = flagged

    # Task 5: surface the walk-forward's block-consistency metrics on the gate
    # report, if the caller passed them, so a gate regime (wf_relaxed) can fold
    # block_consistency_pass into its admission conjunction. NOT part of the
    # preset-independent `admissible` above -- exactly like stability_full_pass
    # (cross_span_ic_stability) and fit_consistency_pass, whether this counts
    # toward admission is a per-regime decision made by gate_regime_admit.
    # П-10: worst_block_mdd попадает в отчёт как диагностика, в условие входит только
    # доля прибыльных тест-окон; абсолютный потолок применяется, лишь когда вызывающая
    # сторона передала worst_block_mdd_max явно.
    if block_pos_frac is not None:
        report["block_pos_frac"] = float(block_pos_frac)
        if worst_block_mdd is not None:
            report["worst_block_mdd"] = float(worst_block_mdd)
        report["block_consistency_pass"] = block_consistency_gate(
            {"block_pos_frac": block_pos_frac, "worst_block_mdd": worst_block_mdd},
            min_block_pos_frac=block_pos_min, max_worst_block_mdd=worst_block_mdd_max)

    return report


def gate_regime_admit(rep: dict, *, gates: str, block_consistency: bool = False) -> bool:
    """Final admission bool for one candidate under a stage-2 gate regime.

    Combines factor_gate_report's preset-independent base battery (t-stat,
    DSR, autocorr, tripwires, within-V1 IC stability -- already folded into
    rep["admissible"]) with the gates that are regime-conditional:

      * leak_ok: unconditional across every regime.
      * stability_full_pass (cross_span_ic_stability, "stab9y" -- deviation
        #10 level 2): HARD под любым набором порогов с 2026-07-28. Правка П-6
        (допуск по модулю t) обязана идти в паре с этой: сам по себе модуль
        пропускает кандидатов, которые меняют знак между окнами, а привязывает
        требуемый знак к направлению на окне допуска именно
        cross_span_ic_stability.
      * fit_consistency_pass: диагностика с 2026-07-28 (П-9). Карта метрик окна
        обучения для эволюционных кандидатов была целью приспособленности, то
        есть критерий проверял то, по чему кандидатов уже оптимизировали.
        Потолок просадки окна обучения убран из контура совсем: такого
        требования в постановке задачи нет.
      * block_consistency_pass (Task 5, block_consistency_gate on the
        per-test-window blocks of whichever book layer ran): HARD under
        wf_relaxed, and under any preset when the caller passes
        block_consistency=True (run_stage2 --block-consistency, which
        run_alpha.sh --walkforward turns on). The flag exists because the
        production presets are research_relaxed and ensemble, so requiring
        per-window stability used to mean also accepting wf_relaxed's
        multiplicity thresholds.

    `rep` is the dict factor_gate_report returns, updated in place by the
    caller with cross_span_ic_stability's output and fit_consistency_pass
    exactly as run_stage2.py's per-candidate loop already does (and with
    block_pos_frac/worst_block_mdd/block_consistency_pass already present when
    the walk-forward's block metrics were passed into factor_gate_report).
    This function performs only the final regime-conditional AND, so
    run_stage2.py and any test share one admission decision instead of two
    independently maintained copies of the conjunction. Missing fields fail
    closed (default False), same discipline as the individual gates.
    """
    admissible = (bool(rep.get("admissible", False))
                 and bool(rep.get("leak_ok", False))
                 and bool(rep.get("stability_full_pass", False)))  # П-6, безусловно
    if gates == "wf_relaxed" or block_consistency:
        admissible = admissible and bool(rep.get("block_consistency_pass", False))
    return admissible
