"""Information-coefficient metrics on market-beta-residual forward returns.

RankIC is the mean over bars of the cross-sectional Spearman correlation between the factor
and the residual forward return. It is a diagnostic here (the evolution selection metric is
the factor's long-short Sharpe), reported alongside ic, icir, rank_icir, ic_tstat, ic decay
half-life, positive-IC fraction, quantile spread, and factor autocorrelation. Per-bar
correlations are vectorized (rank then Pearson) to avoid a Python bar loop.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

MIN_NAMES = 5  # a bar needs at least this many valid pairs to contribute an IC


def _xs_corr(a: pd.DataFrame, b: pd.DataFrame, *, method: str = "pearson",
             min_names: int = MIN_NAMES) -> pd.Series:
    """Per-bar cross-sectional correlation between two aligned wide frames."""
    a, b = a.align(b, join="inner")
    mask = a.notna() & b.notna()
    a, b = a.where(mask), b.where(mask)
    if method == "spearman":
        a = a.rank(axis=1)
        b = b.rank(axis=1)
    am = a.where(mask)
    bm = b.where(mask)
    n = mask.sum(axis=1)
    da = am.sub(am.mean(axis=1), axis=0)
    db = bm.sub(bm.mean(axis=1), axis=0)
    cov = (da * db).sum(axis=1)
    denom = np.sqrt((da ** 2).sum(axis=1) * (db ** 2).sum(axis=1))
    corr = cov / denom.replace(0.0, np.nan)
    corr[n < min_names] = np.nan
    return corr


def residualize_returns(returns: pd.DataFrame, market: pd.Series, *, window_bars: int = 250,
                        ret_cap: float = 1.0) -> pd.DataFrame:
    """Return r - beta * r_market using a trailing rolling beta, lagged one bar (no look-ahead).

    Raw returns are clipped to +-ret_cap first so a corporate-action data glitch (e.g. a
    mishandled reverse split) cannot blow up the rolling beta and the residual.

    The beta of a name is estimated on the bars where the name itself traded: taking the
    covariance over the common bars and the variance over every bar of the market scales the
    slope by (n_market - 1) / (n_common - 1), so a halted or newly listed name would get a
    residual target that is not its own.
    """
    if ret_cap is not None:
        returns = returns.clip(-ret_cap, ret_cap)
    market = market.reindex(returns.index)
    beta = shrunk_beta(returns, market, window_bars=window_bars, ret_cap=None)
    return returns.sub(beta.shift(1).mul(market, axis=0))


def shrunk_beta(returns: pd.DataFrame, market: pd.Series, *, window_bars: int = 250,
                min_periods: int | None = None, ret_cap: float | None = 1.0,
                shrink: bool = True) -> pd.DataFrame:
    """ЕДИНСТВЕННАЯ оценка беты в контуре. Возвращается БЕЗ лага.

    До 2026-07-29 бет было две. Цель предсказания резидуализировалась сырой оценкой МНК на
    обрезанных доходностях, а книга B2 нейтрализовалась оценкой со сжатием Вашичека на
    необрезанных. Книга гасила не ту бету, против которой оценивался фактор: в резидуале
    цели оставалась рыночная часть, которую книга не хеджировала, и наоборот. Обе меры
    гигиены нужны и обе теперь применяются в одном месте:

      обрезка доходностей до +-ret_cap  одна ошибка корпоративного действия иначе портит
                                        окно на 250 баров (приложение А.2);
      сжатие Вашичека к среднему по     оценка по 250 барам на полусотне имён шумная, а
      кросс-секции                      ошибка нейтрализации пропорциональна ошибке беты
                                        (приложение А.3, шаг 0').

    Вес оценки w_i = sigma2_cs / (sigma2_cs + sigma2_i), где sigma2_i выборочная дисперсия
    самой оценки для имени i, а sigma2_cs дисперсия оценок по кросс-секции: чем шумнее
    оценка отдельного имени, тем сильнее она притягивается к среднему.

    Лаг ставит вызывающая сторона: резидуализация применяет бету к доходности следующего
    бара, книга к весам того же бара, и совмещать эти два места нельзя.
    """
    if ret_cap is not None:
        returns = returns.clip(-ret_cap, ret_cap)
    market = market.reindex(returns.index)
    mp = min_periods if min_periods is not None else max(20, window_bars // 2)
    beta_hat = rolling_beta(returns, market, window_bars, mp)
    if not shrink:
        return beta_hat

    # Дисперсия оценки МНК: sigma2_resid / (T * var(mkt)). Остаточную дисперсию берём как
    # var(ret) * (1 - rho^2) на том же окне.
    var_m = market.rolling(window_bars, min_periods=mp).var()
    var_r = returns.rolling(window_bars, min_periods=mp).var()
    corr = returns.rolling(window_bars, min_periods=mp).corr(market)
    resid_var = var_r * (1.0 - corr.pow(2)).clip(lower=0.0)
    var_beta = resid_var.div((var_m * float(window_bars)).where(var_m > 0), axis=0)

    mean_cs = beta_hat.mean(axis=1)
    var_cs = beta_hat.var(axis=1)
    w = var_cs.to_numpy()[:, None] / (var_cs.to_numpy()[:, None] + var_beta.to_numpy())
    w = np.clip(np.nan_to_num(w, nan=0.0), 0.0, 1.0)
    shrunk = w * beta_hat.to_numpy() + (1.0 - w) * mean_cs.to_numpy()[:, None]
    return pd.DataFrame(shrunk, index=returns.index,
                        columns=returns.columns).where(beta_hat.notna())


def rolling_beta(returns: pd.DataFrame, market: pd.Series, window_bars: int,
                 min_periods: int) -> pd.DataFrame:
    """Скользящая бета имени к рынку по барам, где имя торговало.

    Моменты считаются суммами по общей маске, поэтому числитель и знаменатель берут одно и
    то же подмножество баров. Возвращается величина БЕЗ лага: сдвиг на бар делает вызывающая
    сторона, потому что резидуализация и книга применяют его в разных местах.
    """
    mkt = pd.DataFrame({c: market for c in returns.columns}, index=returns.index)
    both = returns.notna() & mkt.notna()
    ym, xm = returns.where(both), mkt.where(both)
    n = both.rolling(window_bars, min_periods=1).sum()
    nz = n.where(n > 0)
    sx = xm.rolling(window_bars, min_periods=1).sum()
    sy = ym.rolling(window_bars, min_periods=1).sum()
    cov = (xm * ym).rolling(window_bars, min_periods=1).sum() - sx * sy / nz
    var = (xm * xm).rolling(window_bars, min_periods=1).sum() - sx * sx / nz
    return (cov / var.where(var > 0)).where(n >= min_periods)


def ic_series(factor: pd.DataFrame, resid_fwd_return: pd.DataFrame, *, method: str = "spearman") -> pd.Series:
    """Per-bar cross-sectional IC series (NaN bars dropped)."""
    return _xs_corr(factor, resid_fwd_return, method=method).dropna()


def rank_ic(factor: pd.DataFrame, resid_fwd_return: pd.DataFrame) -> float:
    s = ic_series(factor, resid_fwd_return, method="spearman")
    return float(s.mean()) if len(s) else float("nan")


def ic(factor: pd.DataFrame, resid_fwd_return: pd.DataFrame) -> float:
    s = ic_series(factor, resid_fwd_return, method="pearson")
    return float(s.mean()) if len(s) else float("nan")


def icir(factor: pd.DataFrame, resid_fwd_return: pd.DataFrame, *, method: str = "spearman") -> float:
    s = ic_series(factor, resid_fwd_return, method=method)
    sd = float(s.std())
    return float(s.mean() / sd) if len(s) > 1 and sd > 1e-12 else 0.0


def ic_tstat(factor: pd.DataFrame, resid_fwd_return: pd.DataFrame, *, method: str = "spearman") -> float:
    s = ic_series(factor, resid_fwd_return, method=method)
    sd = float(s.std())
    return float(s.mean() / sd * np.sqrt(len(s))) if len(s) > 1 and sd > 1e-12 else 0.0


def pos_ic_bars(factor: pd.DataFrame, resid_fwd_return: pd.DataFrame) -> float:
    s = ic_series(factor, resid_fwd_return, method="spearman")
    return float((s > 0).mean()) if len(s) else 0.0


def quantile_spread(factor: pd.DataFrame, resid_fwd_return: pd.DataFrame, *, q: int = 5) -> float:
    """Mean over bars of (top quantile mean fwd return) minus (bottom quantile mean)."""
    f, r = factor.align(resid_fwd_return, join="inner")
    ranks = f.rank(axis=1, pct=True)
    top = r.where(ranks >= 1.0 - 1.0 / q).mean(axis=1)
    bot = r.where(ranks <= 1.0 / q).mean(axis=1)
    spread = (top - bot).dropna()
    return float(spread.mean()) if len(spread) else 0.0


def topk_spread(factor: pd.DataFrame, resid_fwd_return: pd.DataFrame, *,
                k: int = 10) -> dict[str, float]:
    """Торгуемая часть распределения рядом с полным RankIC (П-20 отчёта об аудите).

    Полный RankIC считается по всем парам имён, а книга держит верхние k из вселенной,
    то есть торгует один хвост. Фактор может иметь сильный полный RankIC за счёт верного
    упорядочивания середины и ошибаться ровно в верхней десятке. Здесь считаются две
    величины на тех же данных:

      top_minus_universe: средняя форвардная резидуальная доходность верхних k имён
        минус среднее по вселенной — то, что зарабатывает книга B1;
      universe_minus_bottom: среднее по вселенной минус средняя доходность нижних k —
        то, что добавляет короткая нога B2.

    Требование к вердикту: знак полного RankIC совпадает со знаком обеих величин.
    """
    f, r = factor.align(resid_fwd_return, join="inner")
    ranks = f.rank(axis=1, ascending=False)          # 1 = лучшее имя бара
    n_live = f.notna().sum(axis=1)
    uni = r.where(f.notna()).mean(axis=1)
    top = r.where(ranks <= k).mean(axis=1)
    bot_ranks = f.rank(axis=1, ascending=True)
    bot = r.where(bot_ranks <= k).mean(axis=1)
    live = n_live >= max(2 * k, 4)
    top_d = (top - uni)[live].dropna()
    bot_d = (uni - bot)[live].dropna()
    return {"top_minus_universe": float(top_d.mean()) if len(top_d) else 0.0,
            "universe_minus_bottom": float(bot_d.mean()) if len(bot_d) else 0.0,
            "bars": float(len(top_d))}


def factor_autocorr(factor: pd.DataFrame) -> float:
    """Mean lag-1 cross-sectional rank autocorrelation of the factor (turnover proxy)."""
    ranks = factor.rank(axis=1)
    c = _xs_corr(ranks, ranks.shift(1), method="pearson").dropna()
    return float(c.mean()) if len(c) else 0.0


def forward_return(resid: pd.DataFrame, *, skip_bars: int | None = None,
                   horizon_bars: int | None = None) -> pd.DataFrame:
    """Цель предсказания: НАКОПЛЕННАЯ остаточная доходность горизонта, выровненная на бар t.

    Кандидат решает по закрытию бара t, сделка проходит на t+1, первый заработанный бар это
    t + skip_bars + 1. Если книга держит состав horizon_bars баров, то заработанное это
    сумма остаточных доходностей баров [t+skip+1, t+skip+H], и именно её обязан ранжировать
    фактор. Сдвиг resid на один бар вперёд (прежнее поведение) это частный случай H=1, он
    воспроизводится побитово: rolling(1).sum() тождественен самому ряду.

    Величины складываются, а не перемножаются: остаточная доходность это уже разность
    доходности имени и его рыночной части, произведение таких разностей арифметического
    смысла не имеет. Сумма задаёт аддитивную цель IC; фактический PnL книги считается
    отдельно с геометрическим накоплением доходности, поэтому это разные величины.
    """
    from foundation.eval_protocol import EVAL_PROTOCOL
    if skip_bars is None:
        skip_bars = EVAL_PROTOCOL.ic_skip_bars
    if horizon_bars is None:
        horizon_bars = EVAL_PROTOCOL.horizon_bars
    h = max(int(horizon_bars), 1)
    s = int(skip_bars)
    if h == 1:
        return resid.shift(-(s + 1))
    return resid.rolling(h, min_periods=h).sum().shift(-(s + h))


def ic_decay(factor: pd.DataFrame, resid: pd.DataFrame, *, horizons: tuple[int, ...] = (1, 5, 10, 20, 40),
             skip_bars: int | None = None) -> dict[int, float]:
    """RankIC at each tradable forward horizon (resid shifted back by skip + h).

    skip_bars is the execution gap of the protocol (decide at t, fill at t+1 close means the
    first earnable bar is t+2, skip = 1); defaults to EVAL_PROTOCOL.ic_skip_bars.
    """
    if skip_bars is None:
        from foundation.eval_protocol import EVAL_PROTOCOL
        skip_bars = EVAL_PROTOCOL.ic_skip_bars
    return {h: rank_ic(factor, resid.shift(-(skip_bars + h))) for h in horizons}


def ic_half_life(decay: dict[int, float]) -> float:
    """Bars at which RankIC falls to half its shortest-horizon value (linear interp)."""
    hs = sorted(decay)
    base = decay[hs[0]]
    if base is None or base != base or base <= 0:
        return float(hs[0])
    half = 0.5 * base
    prev_h, prev_v = hs[0], base
    for h in hs[1:]:
        v = decay[h]
        if v is not None and v == v and v <= half:
            if prev_v == v:
                return float(h)
            frac = (prev_v - half) / (prev_v - v)
            return float(prev_h + frac * (h - prev_h))
        prev_h, prev_v = h, v
    return float(hs[-1])


def ic_report(factor: pd.DataFrame, resid: pd.DataFrame, *,
              horizons: tuple[int, ...] = (1, 5, 10, 20, 40),
              skip_bars: int | None = None,
              horizon_bars: int | None = None,
              rank_series: pd.Series | None = None) -> dict[str, float]:
    """Full diagnostic panel. *resid* is the same-bar residual return; forward shifts here.

    The 1-bar IC target respects the execution gap: with the ТЗ convention (decide at t,
    fill at t+1 close) the factor is scored against ret(t+2), not ret(t+1).

    horizon_bars это горизонт удержания книги (EVAL_PROTOCOL.horizon_bars, по умолчанию 1
    на дневном контуре и 10 на часовом): целью служит накопленная остаточная доходность
    этих баров. Ряд decay остаётся ПОБАРОВЫМ по построению — он меряет, как быстро гаснет
    предсказание, и обязан смотреть на одиночные бары, иначе ось ниш измеряла бы горизонт
    книги, а не свойство фактора.
    """
    if skip_bars is None:
        from foundation.eval_protocol import EVAL_PROTOCOL
        skip_bars = EVAL_PROTOCOL.ic_skip_bars
    fwd = forward_return(resid, skip_bars=skip_bars, horizon_bars=horizon_bars)
    decay = ic_decay(factor, resid, horizons=horizons, skip_bars=skip_bars)
    # Rank once per target: five report fields used to repeat identical large-frame work.
    ranks = (ic_series(factor, fwd, method="spearman") if rank_series is None
             else rank_series.reindex(factor.index).dropna())
    pearson = ic_series(factor, fwd, method="pearson")
    rank_mean = float(ranks.mean()) if len(ranks) else float("nan")
    rank_sd = float(ranks.std())
    pearson_mean = float(pearson.mean()) if len(pearson) else float("nan")
    pearson_sd = float(pearson.std())
    rank_ratio = rank_mean / rank_sd if len(ranks) > 1 and rank_sd > 1e-12 else 0.0
    return {
        "rank_ic": rank_mean,
        "ic": pearson_mean,
        "rank_icir": float(rank_ratio),
        "icir": float(pearson_mean / pearson_sd) if len(pearson) > 1 and pearson_sd > 1e-12 else 0.0,
        "ic_tstat": float(rank_ratio * np.sqrt(len(ranks))),
        "pos_ic_bars": float((ranks > 0).mean()) if len(ranks) else 0.0,
        "quantile_spread": quantile_spread(factor, fwd),
        "ic_decay_horizon": ic_half_life(decay),
        "factor_autocorr": factor_autocorr(factor),
    }
