"""TS-native признаковое пространство: только собственная история имени.

Гипотеза 2 серии 2026-07-29: кросс-секционные ранги сид-факторов по
построению малоинформативны вдоль времени одной акции; признаки,
нормализованные на собственную историю имени (моментумы, вола, объёмные
отношения, положение в диапазоне), могут нести time-series сигнал.

Каждая функция возвращает wide DataFrame (begin x secid), безразмерный:
отношение, z-score по трейлинг-окну собственной истории или доля. Все
окна каузальны (rolling по прошлому, min_periods >= половины окна).
Маскировка вселенной: как в features.py, apply_universe при сборке кэша.

Сборка кэша: build_tsnative_cache() пишет по одному float32-parquet на
признак в <out>/features/ в том же формате, что кэш сид-факторов, плюс
ranking/top100.json со списком всех признаков: каталог подключается к
ts_alpha_model_bench.py через --baseline без изменений кода бенча.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from foundation.universe import apply_universe


def _z(df: pd.DataFrame, win: int) -> pd.DataFrame:
    mp = max(win // 2, 10)
    mu = df.rolling(win, min_periods=mp).mean()
    sd = df.rolling(win, min_periods=mp).std()
    return (df - mu) / sd.where(sd > 1e-12)


def _ema(df: pd.DataFrame, span: int) -> pd.DataFrame:
    return df.ewm(span=span, min_periods=span // 2).mean()


def build_features(panel: pd.DataFrame) -> dict[str, pd.DataFrame]:
    ret = panel["ret"].unstack("secid")
    px = panel["adj_close"].unstack("secid")
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")
    open_ = panel["open"].unstack("secid")
    close = panel["close"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    value = panel["value"].unstack("secid")
    logp = np.log(px.where(px > 0))
    logv = np.log1p(value.clip(lower=0))

    out: dict[str, pd.DataFrame] = {}

    # моментум / реверсал (компаунд лог-доходности за окно)
    for w in (5, 21, 63, 126, 252):
        out[f"tsn_mom{w}"] = logp - logp.shift(w)
    out["tsn_mom252ex21"] = (logp.shift(21) - logp.shift(252))
    out["tsn_rev1"] = -ret
    out["tsn_rev5"] = -(logp - logp.shift(5))

    # положение цены относительно собственной истории
    out["tsn_z_close63"] = _z(logp, 63)
    for w in (20, 50):
        ma = px.rolling(w, min_periods=w // 2).mean()
        out[f"tsn_dist_ma{w}"] = px / ma - 1.0
    ma20 = px.rolling(20, min_periods=10).mean()
    ma50 = px.rolling(50, min_periods=25).mean()
    out["tsn_ma20_50"] = ma20 / ma50 - 1.0
    out["tsn_price_pos252"] = (px.rolling(252, min_periods=126)
                               .rank(pct=True))

    # волатильность
    rv21 = ret.rolling(21, min_periods=10).std()
    rv63 = ret.rolling(63, min_periods=30).std()
    out["tsn_rv21"] = _z(rv21, 252)
    out["tsn_rv63"] = _z(rv63, 252)
    out["tsn_rv_ratio"] = rv21 / rv63.where(rv63 > 1e-12)
    down = ret.where(ret < 0)
    out["tsn_downvol63"] = (down.rolling(63, min_periods=20).std()
                            / rv63.where(rv63 > 1e-12))
    out["tsn_volofvol"] = _z(rv21.rolling(63, min_periods=30).std(), 252)

    # диапазон бара
    tr = pd.concat([(high - low),
                    (high - close.shift(1)).abs(),
                    (low - close.shift(1)).abs()], axis=0
                   ).groupby(level=0).max()
    out["tsn_atr14"] = (tr.rolling(14, min_periods=7).mean()
                        / close.where(close > 0))
    out["tsn_hl_z63"] = _z((high - low) / close.where(close > 0), 63)
    ll14 = low.rolling(14, min_periods=7).min()
    hh14 = high.rolling(14, min_periods=7).max()
    rng = (hh14 - ll14)
    out["tsn_stoch14"] = (close - ll14) / rng.where(rng > 1e-12)
    out["tsn_gap"] = open_ / close.shift(1) - 1.0

    # объём и ликвидность
    out["tsn_val_z63"] = _z(logv, 63)
    v5 = value.rolling(5, min_periods=3).mean()
    v63 = value.rolling(63, min_periods=30).mean()
    out["tsn_val_trend"] = v5 / v63.where(v63 > 0) - 1.0
    amihud = (ret.abs() / value.where(value > 0)).replace(np.inf, np.nan)
    out["tsn_amihud_z"] = _z(np.log(amihud.where(amihud > 0)), 252)
    out["tsn_volu_z63"] = _z(np.log1p(volume.clip(lower=0)), 63)

    # просадка / набег
    roll_max = px.rolling(252, min_periods=126).max()
    roll_min = px.rolling(252, min_periods=126).min()
    out["tsn_dd252"] = px / roll_max - 1.0
    out["tsn_runup252"] = px / roll_min - 1.0
    out["tsn_dd63"] = px / px.rolling(63, min_periods=30).max() - 1.0

    # высшие моменты и структура ряда
    out["tsn_skew63"] = ret.rolling(63, min_periods=30).skew()
    out["tsn_kurt63"] = ret.rolling(63, min_periods=30).kurt()
    mean21 = ret.rolling(21, min_periods=10).mean()
    out["tsn_sharpe21"] = mean21 / rv21.where(rv21 > 1e-12)
    out["tsn_trendq63"] = ((logp - logp.shift(63))
                           / (ret.abs().rolling(63, min_periods=30).sum()
                              .where(lambda x: x > 1e-12)))
    lag = ret.shift(1)
    cov = (ret * lag).rolling(63, min_periods=30).mean() - \
        ret.rolling(63, min_periods=30).mean() * \
        lag.rolling(63, min_periods=30).mean()
    var = ret.rolling(63, min_periods=30).var(ddof=0)
    out["tsn_acorr1_63"] = cov / var.where(var > 1e-12)

    # осцилляторы
    up = ret.clip(lower=0).rolling(14, min_periods=7).mean()
    dn = (-ret.clip(upper=0)).rolling(14, min_periods=7).mean()
    rs = up / dn.where(dn > 1e-12)
    out["tsn_rsi14"] = 100.0 - 100.0 / (1.0 + rs)
    out["tsn_macd"] = (_ema(px, 12) - _ema(px, 26)) / px.where(px > 0)

    return out


def build_tsnative_cache(panel: pd.DataFrame, out_root: Path,
                         tuning_src: Path | None = None) -> list[str]:
    """Каталог-baseline для бенча: features/ + ranking/ (+ tuning/ копией)."""
    feats = build_features(panel)
    fdir = out_root / "features"
    fdir.mkdir(parents=True, exist_ok=True)
    names = sorted(feats)
    for name in names:
        F = apply_universe(feats[name].astype(float), panel)
        F.astype("float32").to_parquet(fdir / f"{name}.parquet")
    rdir = out_root / "ranking"
    rdir.mkdir(exist_ok=True)
    (rdir / "top100.json").write_text(json.dumps(
        {"seeds": names,
         "note": "ts-native features, per-stock history only; "
                 "no selection (all features used)"}, indent=1))
    if tuning_src is not None:
        import shutil
        tdir = out_root / "tuning"
        if not tdir.exists():
            shutil.copytree(tuning_src, tdir)
    return names
