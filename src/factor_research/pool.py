# Developed by Iana Kulichenko, Pavel Vokhmyanin and Denis Rakhmankin (evolve_alpha).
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
from typing import Iterable

import numpy as np
import pandas as pd

CORR_GATE = 0.70    # our orthogonality threshold (stricter than QuantaAlpha near-dup 0.99)
TSTAT_GATE = 2.0    # Stage-2 admission hard gate
HLZ_TSTAT = 3.0     # multiple-testing level (Harvey, Liu, Zhu), anti-overfit

_EULER_GAMMA = 0.5772156649015329   # Euler-Mascheroni constant

log = logging.getLogger(__name__)

# Реестр проверок (10.09.2026): роли gate/diagnostic, эффективные пороги и ограничители
# применимости объявлены в одном месте; конъюнкция gate_regime_admit и отчёт stage 2
# читают только его.
from factor_research.gate_registry import (HOLE_SIGN_ALPHA, candidate_gate_fields,  # noqa: E402
                                           check_applicable, sign_threshold)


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


# ---------------------------------------------------------------------------
# Батарея стадии 2 на вырезанных окнах (exp_907/908, protocol/exp907_cv_cutout_evolution.md
# §4.2). Единица независимости на вырезе — дыра: ~48 баров одного года, между дырами
# годы. Всё ниже либо пулит по дырам, либо ресэмплит дыры целиком, и ничего не
# предполагает о непрерывности ряда внутри OOS-выборки.


def window_blocks(index, windows) -> list[np.ndarray]:
    """Позиции строк `index` внутри каждого окна, в порядке окон; пустые окна опущены.

    Границы включительно, как в foundation.splits.exclude_window_dates; хвостовая обрезка
    П-7 уже сидит в самом индексе окна допуска, здесь она не повторяется.
    """
    idx = pd.DatetimeIndex(index)
    pos = np.arange(len(idx))
    out: list[np.ndarray] = []
    for lo, hi in windows:
        m = (idx >= pd.Timestamp(lo)) & (idx <= pd.Timestamp(hi))
        if m.any():
            out.append(pos[m])
    return out


def _bartlett_lrv(d: np.ndarray, lags: int) -> float:
    """Долгосрочная дисперсия Бартлетта уже отцентрированного ряда d."""
    g0 = float((d * d).mean())
    lrv = g0
    for l in range(1, lags + 1):
        g = float((d[l:] * d[:-l]).mean())
        lrv += 2.0 * (1.0 - l / (lags + 1.0)) * g
    return lrv


def ic_tstat_nw_blocks(ic_series: pd.Series, blocks: list[np.ndarray]) -> float:
    """t-статистика среднего IC с HAC-дисперсией, посчитанной ВНУТРИ блоков.

    Среднее берётся по всем барам всех блоков. Дисперсия среднего: блоки независимы,
    поэтому Var(sum) = sum_b n_b * lrv_b, где lrv_b — Бартлетт внутри блока b с полосой
    nw_lags_for(блок) (не длиннее блока). Ряд центрируется общим средним: это проверка
    H0 «среднее IC = 0», и межблочный разброс среднего — часть свидетельства, а не шум.
    На одном блоке совпадает с ic_tstat_nw.
    """
    x = np.asarray(ic_series, dtype=float)
    rows = [np.asarray(b, dtype=int) for b in blocks if len(b) > 0]
    if not rows:
        return 0.0
    allpos = np.concatenate(rows)
    vals = x[allpos]
    vals_ok = np.isfinite(vals)
    if vals_ok.sum() < 10:
        return 0.0
    mean = float(vals[vals_ok].mean())
    n_total = 0
    var_sum = 0.0
    for b in rows:
        xb = x[b]
        xb = xb[np.isfinite(xb)]
        nb = len(xb)
        if nb == 0:
            continue
        n_total += nb
        if nb < 2:
            continue
        lags = min(nw_lags_for(xb), nb - 2)
        var_sum += nb * _bartlett_lrv(xb - mean, max(0, lags))
    if var_sum < 1e-16 or n_total == 0:
        return 0.0
    return float(mean * n_total / math.sqrt(var_sum))


def hole_sign_stats(ic_series: pd.Series, blocks: list[np.ndarray], *,
                    alpha: float = HOLE_SIGN_ALPHA) -> dict:
    """Знак среднего IC в каждой дыре против якоря; порог из биномиального хвоста.

    Якорь — знак среднего IC по всем дырам вместе (направление, на котором кандидат
    допускается; та же конвенция, что у cross_span_ic_stability). Замена скользящему окну
    63 бара на вырезе: окно не помещается в дыру из ~48 баров и ложится через шов между
    годами, а дыра — естественный блок. Под нулём знак каждой дыры — монетка, поэтому
    порог задаётся не долей, а объявленным уровнем: s = min s с P(Bin(K, 1/2) >= s) <= alpha
    (gate_registry.sign_threshold). При K=9 и alpha=0.30 это 6 (P=0.254) —
    предрегистрированное «6 из 9»; при K=5 — 4, при K=20 — 12. Мощность несёт
    t-статистика, этот гейт отсекает «знак живёт в одном году». Меньше двух дыр или
    недостижимый порог — тест не применим, гейт закрыт.
    """
    x = np.asarray(ic_series, dtype=float)
    idx = ic_series.index if isinstance(ic_series, pd.Series) else None
    rows = [np.asarray(b, dtype=int) for b in blocks if len(b) > 0]
    k = len(rows)
    s_thr, p_thr = sign_threshold(k, alpha)
    applicable, reason = check_applicable(
        "hole_sign", n_blocks=k, min_block_bars=min((len(b) for b in rows), default=0),
        alpha=alpha)
    out = {"hole_n": k, "hole_anchor": 0.0, "hole_sign_count": 0, "hole_sign_frac": 0.0,
           "hole_sign_k": k, "hole_sign_s": s_thr, "hole_sign_alpha": float(alpha),
           "hole_sign_p": p_thr, "hole_sign_applicable": bool(applicable),
           "hole_sign_reason": reason, "hole_sign_pass": False, "hole_rows": []}
    if not rows:
        return out
    allv = x[np.concatenate(rows)]
    allv = allv[np.isfinite(allv)]
    if len(allv) == 0:
        return out
    anchor = 1.0 if float(allv.mean()) >= 0.0 else -1.0
    hole_rows = []
    ok = 0
    for b in rows:
        xb = x[b]
        fin = np.isfinite(xb)
        mb = float(xb[fin].mean()) if fin.any() else float("nan")
        sign_ok = bool(np.isfinite(mb) and np.sign(mb) == anchor)
        ok += int(sign_ok)
        hole_rows.append({
            "start": str(pd.Timestamp(idx[b[0]]).date()) if idx is not None else None,
            "end": str(pd.Timestamp(idx[b[-1]]).date()) if idx is not None else None,
            "bars": int(fin.sum()),
            "ic_mean": mb,
            "ic_tstat_nw": float(ic_tstat_nw(xb[fin])) if fin.sum() >= 10 else float("nan"),
            "sign_ok": sign_ok,
        })
    out.update(hole_anchor=anchor, hole_sign_count=int(ok), hole_sign_frac=float(ok / k),
               hole_sign_pass=bool(applicable and s_thr is not None and ok >= s_thr),
               hole_rows=hole_rows)
    return out


def _blocks_of(geometry, index) -> list[np.ndarray]:
    """Позиции блоков из BlockGeometry или из списка окон (обратная совместимость)."""
    if hasattr(geometry, "blocks"):
        return geometry.blocks(index)
    return window_blocks(index, geometry)


def apply_cutout_battery(rep: dict, ic_series: pd.Series, geometry, *,
                         tstat_gate: float, hole_sign_alpha: float = HOLE_SIGN_ALPHA) -> dict:
    """Переписать карту factor_gate_report под вырез. Меняет rep на месте и возвращает его.

    `geometry` — foundation.block_geometry.BlockGeometry (или список окон). Что меняется:
      * ic_tstat_nw / ic_pval_nw / ic_sign / ic_tstat_pass / hlz_pass — по HAC внутри дыр;
        плоские значения остаются рядом как *_flat. Если хотя бы один блок короче
        gate_registry.MIN_BLOCK_BARS_HAC, тест не применим: t = nan, оба гейта закрыты,
        причина в ic_tstat_reason;
      * добавляются hole_* (знак по дырам, порог s(K, alpha) из биномиального хвоста);
      * admissible = ic_tstat_pass AND hole_sign_pass. Скользящее окно 63
        (stability_pass) остаётся полем отчёта, но в допуск больше не входит.
    Что НЕ меняется: DSR, autocorr, ADF, хвосты (П-20), cross_span_ic_stability — они
    считаются вызывающей стороной и здесь не пересчитываются.
    """
    from scipy.stats import norm
    blocks = _blocks_of(geometry, ic_series.index)
    bars = [int(len(b)) for b in blocks]
    min_bars = min(bars) if bars else 0
    rep["ic_tstat_nw_flat"] = float(rep.get("ic_tstat_nw", float("nan")))
    rep["ic_pval_nw_flat"] = float(rep.get("ic_pval_nw", float("nan")))
    rep["block_n"] = int(len(blocks))
    rep["block_bars_min"] = int(min_bars)
    applicable, reason = check_applicable("ic_tstat_nw", n_blocks=len(blocks),
                                          min_block_bars=min_bars)
    rep["ic_tstat_applicable"] = bool(applicable)
    rep["ic_tstat_reason"] = reason
    if applicable:
        t = ic_tstat_nw_blocks(ic_series, blocks)
        p_two = float(2.0 * (1.0 - norm.cdf(abs(t))))
        rep["ic_tstat_nw"] = float(t)
        rep["ic_pval_nw"] = p_two
        rep["ic_pval_nw_one_sided"] = float(1.0 - norm.cdf(t))
        rep["ic_sign"] = 1.0 if t >= 0 else -1.0
        rep["ic_tstat_pass"] = bool(abs(t) >= tstat_gate)
        rep["hlz_pass"] = bool(abs(t) >= HLZ_TSTAT)
    else:
        rep["ic_tstat_nw"] = float("nan")
        rep["ic_pval_nw"] = float("nan")
        rep["ic_pval_nw_one_sided"] = float("nan")
        rep["ic_tstat_pass"] = False
        rep["hlz_pass"] = False
    rep["nw_mode"] = "within_holes"
    rep.update(hole_sign_stats(ic_series, blocks, alpha=hole_sign_alpha))
    rep["stability_roll_diagnostic_only"] = True
    rep["admissible"] = bool(rep["ic_tstat_pass"] and rep["hole_sign_pass"])
    return rep


# --- отчётные поля выреза (§4.3 постановки): не гейты, считаются рядом с допуском ------

CRISIS_WINDOWS = [
    # Объявлены до счёта; пометка нужна, чтобы кризисную альфу называть кризисной, а не
    # отсеивать. Границы — календарные, с запасом на хвост движения.
    {"name": "ruble_2014", "start": "2014-11-10", "end": "2015-01-31"},
    {"name": "covid_2020", "start": "2020-02-20", "end": "2020-04-30"},
    {"name": "war_2022", "start": "2022-02-21", "end": "2022-04-30"},
]


def hole_bootstrap_ci(ic_series: pd.Series, blocks: list[np.ndarray], *,
                      n_boot: int = 2000, seed: int = 0, alpha: float = 0.05) -> dict:
    """Интервал среднего IC бутстрапом ПО ДЫРАМ: дыры ресэмплируются целиком с возвратом.

    Единственный интервал, который уважает зависимость внутри дыры и независимость между
    ними. Ширина — честная мера того, сколько известно при девяти годах.
    """
    x = np.asarray(ic_series, dtype=float)
    rows = [np.asarray(b, dtype=int) for b in blocks if len(b) > 0]
    out = {"boot_n": int(n_boot), "ic_ci_lo": float("nan"), "ic_ci_hi": float("nan"),
           "ic_boot_sd": float("nan")}
    # Ограничитель применимости: при K < 5 число различных ресэмплов C(2K-1, K) не
    # превышает 35, и ширина интервала задаётся числом блоков, а не данными.
    applicable, reason = check_applicable(
        "hole_bootstrap", n_blocks=len(rows),
        min_block_bars=min((len(b) for b in rows), default=0))
    out.update(ic_ci_applicable=bool(applicable), ic_ci_reason=reason)
    if not applicable:
        return out
    sums = np.array([float(np.nansum(x[b])) for b in rows])
    cnts = np.array([int(np.isfinite(x[b]).sum()) for b in rows], dtype=float)
    if cnts.sum() == 0:
        return out
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(rows), size=(int(n_boot), len(rows)))
    tot = cnts[idx].sum(axis=1)
    means = sums[idx].sum(axis=1) / np.where(tot > 0, tot, np.nan)
    means = means[np.isfinite(means)]
    if len(means) == 0:
        return out
    out.update(ic_ci_lo=float(np.quantile(means, alpha / 2)),
               ic_ci_hi=float(np.quantile(means, 1 - alpha / 2)),
               ic_boot_sd=float(means.std(ddof=1)) if len(means) > 1 else float("nan"))
    return out


def leave_one_hole_out(ic_series: pd.Series, blocks: list[np.ndarray]) -> dict:
    """t по HAC внутри дыр без каждой дыры по очереди: живёт ли свидетельство в одном году."""
    rows = [np.asarray(b, dtype=int) for b in blocks if len(b) > 0]
    applicable, reason = check_applicable(
        "leave_one_hole_out", n_blocks=len(rows),
        min_block_bars=min((len(b) for b in rows), default=0))
    if not applicable:
        return {"loo_tstat": [], "loo_min_tstat": float("nan"), "loo_min_hole": None,
                "loo_applicable": False, "loo_reason": reason}
    ts = [float(ic_tstat_nw_blocks(ic_series, rows[:i] + rows[i + 1:]))
          for i in range(len(rows))]
    i_min = int(np.argmin(np.abs(ts))) if ts else None
    return {"loo_tstat": ts, "loo_min_tstat": ts[i_min], "loo_min_hole": i_min,
            "loo_applicable": True, "loo_reason": ""}


def edge_trim_ic(ic_series: pd.Series, blocks: list[np.ndarray], *,
                 trims=(0, 2, 5)) -> dict:
    """Средний IC без первых и последних k баров каждой дыры: живёт ли число на швах."""
    x = np.asarray(ic_series, dtype=float)
    out = {}
    for k in trims:
        keep = [b[k:len(b) - k] for b in blocks if len(b) > 2 * k]
        if not keep:
            out[f"ic_mean_trim{k}"] = float("nan")
            continue
        v = x[np.concatenate(keep)]
        v = v[np.isfinite(v)]
        out[f"ic_mean_trim{k}"] = float(v.mean()) if len(v) else float("nan")
    return out


def tag_crisis_holes(hole_rows: list[dict], crisis=None) -> list[dict]:
    """Пометить дыры, пересекающиеся с объявленными кризисными окнами (поле crisis)."""
    crisis = CRISIS_WINDOWS if crisis is None else crisis
    for r in hole_rows:
        r["crisis"] = None
        if not r.get("start") or not r.get("end"):
            continue
        lo, hi = pd.Timestamp(r["start"]), pd.Timestamp(r["end"])
        for c in crisis:
            if lo <= pd.Timestamp(c["end"]) and hi >= pd.Timestamp(c["start"]):
                r["crisis"] = c["name"]
                break
    return hole_rows


def effective_factors(series_matrix: np.ndarray) -> float:
    """Эффективное число независимых факторов библиотеки (participation ratio
    собственных чисел корреляции рядов IC). Библиотека из копий одного механизма = 1.
    Меньше двух столбцов — nan: считать нечего."""
    mat = np.asarray(series_matrix, dtype=float)
    if mat.ndim != 2 or mat.shape[1] < 2:
        return float("nan")
    return float(effective_trials(mat))


def book_pnl_drop_top(returns, blocks: list[np.ndarray], *, drop=(1, 3, 5)) -> dict:
    """PnL книги на барах блоков без N лучших баров (сделка = торговый бар книги).

    Формулы «усечённого Кальмара без лучших сделок» в постановке нет
    (cv_cutout_windows_design.md, вопрос 31); здесь объявлено простейшее: доходность
    книги компаундируется по барам блоков, из ряда выбрасываются N самых доходных баров,
    и рядом печатается доля PnL, которую они несли. Число, живущее на 1-3 барах — не альфа.
    Не гейт.
    """
    r = np.asarray(returns, dtype=float)
    rows = [np.asarray(b, dtype=int) for b in blocks if len(b) > 0]
    out: dict = {"book_bars_blocks": 0, "book_pnl_blocks": float("nan")}
    for n in drop:
        out[f"book_pnl_drop_top{n}"] = float("nan")
        out[f"book_top{n}_share"] = float("nan")
    if not rows or len(r) == 0:
        return out
    v = r[np.concatenate(rows)]
    v = v[np.isfinite(v)]
    if len(v) == 0:
        return out
    total = float(np.prod(1.0 + v) - 1.0)
    out["book_bars_blocks"] = int(len(v))
    out["book_pnl_blocks"] = total
    order = np.argsort(v)[::-1]
    for n in drop:
        if n >= len(v):
            continue
        rest = np.delete(v, order[:n])
        pnl = float(np.prod(1.0 + rest) - 1.0)
        out[f"book_pnl_drop_top{n}"] = pnl
        out[f"book_top{n}_share"] = (float((total - pnl) / abs(total))
                                     if abs(total) > 1e-12 else float("nan"))
    return out


def bh_fdr(pvals: dict[str, float], q: float = 0.10, m: int | None = None) -> set[str]:
    """Benjamini-Hochberg step-up: ids admitted at FDR level q.

    Множественность контролируется по числу ИСПРОБОВАННЫХ программ, а не по числу
    выживших элит (П-11б): до критериев допуска доживают те, кого эволюция уже отобрала,
    поэтому m по выжившим систематически занижен. Вызывающая сторона передаёт m равным
    числу программ прогона; без него берётся размер поданной батареи (прежнее поведение).

    Нефинитные p отбрасываются ДО сортировки и остаются в знаменателе семейства как
    непройденные. Оставлять их в списке нельзя: сравнения с nan все ложны, поэтому
    sorted() оставляет список локально монотонным, но глобально несортированным (после
    nan начинается второй отсортированный сегмент с самыми маленькими p), и процедура
    идёт по перемешанному порядку. На отчётах выреза это давало 152 прошедших вместо 1
    (exp_908, один nan) и 267 вместо 0 (exp_905, пять nan); среди «прошедших» BH при
    q=0.15 встречались p=0.979.
    """
    n_family = len(pvals)
    if n_family == 0:
        return set()
    items = sorted(((fid, float(pv)) for fid, pv in pvals.items() if np.isfinite(pv)),
                   key=lambda kv: kv[1])
    n = len(items)
    if n == 0:
        return set()
    # знаменатель по ВСЕМУ поданному семейству: выброшенное nan не должно тихо смягчать
    # поправку, уменьшая множественность
    m_eff = max(int(m) if m else n_family, n_family)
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
    blocks: "list[np.ndarray] | None" = None,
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
        blocks: готовые блоки строк (позиции), например дыры выреза
            (window_blocks). Тогда n_blocks и минимальный размер блока не применяются:
            границы блоков и есть границы дыр, через швы ничего не режется. Нечётное число
            блоков сводится к чётному слиянием двух последних (CSCV делит блоки пополам).
            Блоки обязаны не пересекаться. Ограничитель применимости
            (pbo_blocks_applicability): после слияния не меньше четырёх блоков и каждый
            не короче gate_registry.MIN_BLOCK_BARS_PBO баров, иначе nan.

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

    if blocks is not None:
        block_indices = [np.asarray(b, dtype=int) for b in blocks if len(b) > 0]
        flat = np.concatenate(block_indices) if block_indices else np.array([], dtype=int)
        if len(flat) != len(np.unique(flat)) or (len(flat) and flat.max() >= t):
            raise ValueError("pbo_cscv: блоки пересекаются или выходят за число строк")
        app = pbo_blocks_applicability(block_indices)
        if not app["applicable"]:
            log.info("pbo_cscv: %s", app["reason"])
            return float("nan")
        if app["merged_last_two"]:
            block_indices = block_indices[:-2] + [np.concatenate(block_indices[-2:])]
        s = len(block_indices)
    else:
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


def ic_matrix_for_blocks(ic_paths: dict, dates, blocks: "list[np.ndarray] | None",
                         *, coverage_min: float = 0.90) -> tuple[pd.DataFrame, dict]:
    """Матрица рядов IC для блочных пуловых тестов: отсев КОЛОНОК, без пересечения строк.

    Прежний сбор (`pd.DataFrame(ic_paths).dropna(how="any")`) пересекал покрытие всех
    481-687 колонок разом. Достаточно нескольких колонок с дырявым покрытием, чтобы от
    окна допуска осталась пятая часть баров: на exp_905 422 строки превращались в 122, а
    блоки — в 32/27/32/23/8, то есть ниже полосы HAC, после чего CSCV возвращал nan.

    Здесь строки не пересекаются вовсе: блочные средние считаются nan-устойчиво
    (_col_means), поэтому геометрия блоков сохраняется полностью. Отбираются колонки, и
    критерий поблочный — доля конечных баров в КАЖДОМ блоке не ниже coverage_min. Среднее
    покрытие по окну этого не гарантирует: колонка с пропусками, собранными в одном годе,
    проходит по среднему и обнуляет именно этот блок.

    Возвращает (матрица, справка о том, что отсеяно) — справка идёт в отчёт, чтобы отбор
    колонок был виден числом, а не подразумевался.
    """
    df = pd.DataFrame({fid: s for fid, s in ic_paths.items()})
    if df.shape[1] == 0:
        return df, {"coverage_min": float(coverage_min), "cols_in": 0, "cols": 0,
                    "cols_dropped": 0, "bars": 0, "rule": "per_block"}
    df = df.reindex(pd.DatetimeIndex(dates))
    ok = df.notna()
    if blocks:
        cov = pd.concat([ok.iloc[b].mean() for b in blocks], axis=1).min(axis=1)
        rule = "per_block"
    else:
        cov = ok.mean()
        rule = "whole_window"
    keep = cov >= float(coverage_min)
    mat = df.loc[:, keep]
    return mat, {"coverage_min": float(coverage_min), "cols_in": int(df.shape[1]),
                 "cols": int(mat.shape[1]), "cols_dropped": int(df.shape[1] - mat.shape[1]),
                 "bars": int(len(mat)), "rule": rule}


def pbo_blocks_applicability(blocks) -> dict:
    """Годится ли CSCV при данных блоках: чётность после слияния, K >= 4, блок >= 10 баров."""
    rows = [np.asarray(b, dtype=int) for b in blocks if len(b) > 0]
    k = len(rows)
    merged = k % 2 == 1 and k > 1
    k_eff = k - 1 if merged else k
    min_bars = min((len(b) for b in rows), default=0)
    applicable, reason = check_applicable("pbo_cscv", n_blocks=k_eff,
                                          min_block_bars=min_bars)
    return {"applicable": bool(applicable), "reason": reason, "n_blocks": k,
            "n_blocks_effective": k_eff, "merged_last_two": bool(merged),
            "min_block_bars": int(min_bars)}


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

def rank_autocorr(F_wide: pd.DataFrame, prev: pd.DataFrame | None = None) -> float:
    """Mean lag-1 cross-sectional rank autocorrelation (factor turnover proxy).

    Thin wrapper over ic_metrics.factor_autocorr; `prev` carries the previous-bar values
    when F_wide's index is glued out of blocks (see that function).
    """
    from factor_research.ic_metrics import factor_autocorr
    return factor_autocorr(F_wide, prev=prev)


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


def cross_span_ic_stability(ics_fit: pd.Series, ics_val: pd.Series, *,
                            min_year_frac: float = 0.6,
                            roll_pos_frac: float = 0.55,
                            year_frac_span: str = "full") -> dict:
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
            majority sign, over the span chosen by year_frac_span.
        roll_pos_frac: floor on the share of positive rolling-63 mean ICs.
        year_frac_span: "full" (default) counts the year fraction over the
            concatenated fit+V1 years — historical behaviour, where the V1
            years match their own anchor almost automatically ("2 бесплатных
            года"). "fit" counts it over the FIT years only (anchor still from
            V1), so 0.6 means 6 of 9 honest years; the rolling component and
            the pooled t-stat stay on the concatenated span either way.
            Пресет strong ставит "fit".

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
    if year_frac_span not in ("full", "fit"):
        raise ValueError(f"year_frac_span={year_frac_span!r}: допустимо 'full' или 'fit'")
    anchor = 1.0 if float(val.mean()) >= 0 else -1.0
    year_src = fit if year_frac_span == "fit" else ics
    yearly = year_src.groupby(year_src.index.year).mean()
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
    fwd_wide: pd.DataFrame,
    *,
    ls_returns: "array-like",
    n_trials: int,
    style_signals: dict[str, "array-like"] | None = None,
    prev_wide: pd.DataFrame | None = None,
    tstat_gate: float = HLZ_TSTAT,
    adf_alpha: float = 0.05,
    adf_pass_frac: float = 0.5,
    dsr_gate: float = 0.95,
    autocorr_gate: float = 0.8,
    stability_year_frac: float = 0.75,
    stability_roll_frac: float = 0.55,
    sr_var_trials: float | None = None,
    style_flag: float = 0.6,
    stability_use_year: bool = False,
    quantile_spread: float | None = None,
) -> dict:
    """Assemble every statistic + boolean gate of report Table 4 into one dict.

    Gates (revised 2026-07-28 по П-6, П-9, П-10, П-11 отчёта об аудите):
      admissible = ic_tstat_pass AND stability_pass
    где ic_tstat_pass это ДВУСТОРОННИЙ |t_NW| >= tstat_gate (знак фактора всё равно
    выбирается по данным, П-6), а stability_pass на окне допуска считается без годового
    компонента (П-11а).

    deflated_sharpe и rank_autocorr выведены из конъюнкции в диагностику (П-9,
    2026-07-28): ни на одном из трёх разобранных архивов они не отсеяли ни одного
    кандидата сверх остальных условий. Они продолжают считаться и попадать в отчёт;
    решение принимается по t с поправкой на множественность. Гейты по блочной
    устойчивости, Calmar окна обучения (fit_consistency), ICIR-растяжке и потолку
    просадки окна обучения удалены из кода совсем (2026-08-13).

    ADF is computed and reported as a DIAGNOSTIC but no longer gates: per-name
    ADF of factor LEVELS tests level mean-reversion, which cross-sectional
    ranking is invariant to, contradicts the autocorr>=0.7 persistence gate,
    and empirically anti-selected the strongest (persistent momentum) family in
    exp_3. Its place in the conjunction is taken by ic_stability — sign
    consistency of the predictive relation across years and rolling windows.

    Notes on the statistics (fixes of 2026-07-01):
      * The IC series is computed against the FORWARD residual return. Since 2026-09-11
        the caller passes the ALREADY SHIFTED frame (foundation.eval_protocol.
        forward_target) and this function does not shift anything: the shift has to run
        on the full trading axis, while what arrives here is usually restricted to the
        block window. Shifting a glued index scored the last bars of a block against the
        first bars of the NEXT block, a year later in the cutout contour.
      * The significance t-stat is Newey-West (Bartlett kernel), robust to
        the autocorrelation of daily ICs; default gate is the
        Harvey-Liu-Zhu multiple-testing level 3.0 (report Table 4).
      * ADF runs per stock and aggregates (median p and pass fraction);
        an ADF on the raveled panel is not a time-series test.
      * Rank autocorrelation gate is >= (stable ranking, low turnover),
        matching the report's direction.

    Args:
        F_wide: wide (begin x secid) factor values.
        fwd_wide: wide (begin x secid) FORWARD market-residual returns, already shifted by
            the caller on the full trading axis (foundation.eval_protocol.forward_target)
            and aligned to F_wide's index.
        ls_returns: per-bar long-short net return series of the factor's book.
        n_trials: number of candidates evaluated in the run (for DSR).
        style_signals: optional {style: flattened signal} for overlap flags.
        prev_wide: previous-bar factor values for the lag-1 rank autocorrelation, aligned
            to F_wide's index. Needed when that index is glued out of blocks; see
            ic_metrics.factor_autocorr.
        sr_var_trials: cross-trial variance of per-bar Sharpes (for DSR).

    Returns:
        Flat dict of statistics and gate booleans.
    """
    from factor_research.ic_metrics import ic_series as _ic_series

    fwd = fwd_wide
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
    ac = rank_autocorr(F_wide, prev=prev_wide)

    # П-6: допуск по модулю t. Знак кандидата записывается отдельным полем и уходит в
    # таблицу метрик: книга и комбайнер разворачивают отрицательный фактор, поэтому
    # решение о допуске от знака не зависит, а решение о применении зависит.
    ic_tstat_pass = abs(tstat_nw) >= tstat_gate
    ic_sign = 1.0 if tstat_nw >= 0 else -1.0
    hlz_pass = abs(tstat_nw) >= HLZ_TSTAT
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

    return report


def gate_regime_admit(rep: dict, *, gates: str, cutout: bool = False) -> bool:
    """Final admission bool for one candidate under a stage-2 gate regime.

    С 10.09.2026 конъюнкция не поддерживается здесь вручную: множество полей берётся из
    factor_research.gate_registry.candidate_gate_fields(preset, cutout), того же реестра,
    из которого отчёт печатает роли и пороги. Поэтому отчёт не может назвать отбирающий
    гейт диагностикой: у него нет второго списка. Состав тот же, что и раньше:

      * всегда: leak_ok, ic_tstat_pass (двусторонний |t_NW|, П-6), stability_full_pass
        (cross_span_ic_stability, "stab9y" — HARD под любым набором порогов с
        2026-07-28: допуск по модулю t обязан идти в паре с привязкой знака к
        направлению на окне допуска);
      * без выреза: stability_pass (скользящее 63 внутри окна допуска, П-11а);
      * с вырезом (cutout=True): вместо него hole_sign_pass из apply_cutout_battery —
        на дырах по ~48 баров окно 63 ложится через швы; если батарея выреза не
        применялась, поля нет — закрываемся, а не судим по окну 63;
      * strong (2026-08-13): плюс hlz_pass (|t_NW| >= 3.0), autocorr_pass и
        sign_agreement_pass (П-20) — в остальных пресетах они диагностика.

    Гейты по блочной устойчивости, Calmar окна обучения и ICIR-растяжке удалены из
    кода совсем (2026-08-13). FDR (пул, BH) и PBO пула (paper_strict) применяются
    вызывающей стороной после этой функции; их роли объявлены в том же реестре.

    `rep` is the dict factor_gate_report returns, updated in place by the caller with
    cross_span_ic_stability's output exactly as run_stage2.py's per-candidate loop does.
    Missing fields fail closed (default False), same discipline as the individual gates.
    """
    return all(bool(rep.get(f, False)) for f in candidate_gate_fields(gates, cutout))
