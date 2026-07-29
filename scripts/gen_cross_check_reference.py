#!/usr/bin/env python
"""Пересчёт эталона перекрёстной сверки пула сидов на текущей панели.

Зачем нужен второй счёт. Формулы пула считаются операторами `alpha_factors.helper` и
`seed_pools.ops`, и ошибка в самом операторе одинаково исказит все формулы разом: сверять
пул с самим собой бессмысленно. Эталон даёт второй, независимый счёт тех же формул и
ловит расхождение операторов.

Что здесь независимо. Операторы переписаны заново на numpy: скользящие окна собираются
через ``sliding_window_view`` и сворачиваются функциями ``np.nan*``, корреляция и бета
считаются явными масками и моментами, взвешенные средние явными суммами весов. Это другой
код и другой алгоритм, чем у pandas.rolling в helper.py и ops.py; совпадение чисел с ним
означает, что оператор делает то, что заявлено.

Что берётся из репозитория. Формулы alpha158 и alpha101 записаны здесь прямо из источников
(qlib ``Alpha158DL.get_feature_config``; Kakushadze 2016, arXiv:1601.00991, Appendix A).
Формулы GTJA берутся выражением из ``experiments/seed_pools/alpha191_formula_inventory.md``:
это зафиксированная расшифровка отчёта Guotai Junan, она же и есть предмет проверки на
уровне операторов. Реализация референсного кода при этом своя.

Политика min_periods повторяет соглашение пула (скользящие статистики max(2, n//2),
корреляции и беты max(5, n//2), взвешенные средние и TS_RANK полное окно), иначе маски
доступности разойдутся и сверка будет ловить не математику, а границы окон.

Эталон привязан к отпечатку панели: величины кросс-секционных формул зависят от состава
кросс-секции, поэтому валидатор сравнивает отпечатки и на чужой панели помечает такие
проверки stale-reference, а не провалом.

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/gen_cross_check_reference.py
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from foundation.panel_loader import load_panel          # noqa: E402  (доверенный офлайн-скрипт)
from panel_fingerprint import panel_fingerprint         # noqa: E402

INVENTORY = ROOT / "experiments" / "seed_pools" / "alpha191_formula_inventory.md"
OUT = ROOT / "experiments" / "seed_pools" / "cross_check_reference.json"
ASOF = ("2019-12-24", "2019-12-25", "2019-12-26", "2019-12-27", "2019-12-30")

_MP_STAT = lambda w: max(2, w // 2)                       # noqa: E731
_MP_PAIR = lambda w: max(5, w // 2)                       # noqa: E731


# --- независимый слой операторов -------------------------------------------------

def _win(a: np.ndarray, w: int) -> np.ndarray:
    """Окна длины w по столбцу: строка i это бары (i-w+1 .. i), начало добито NaN."""
    pad = np.full(w - 1, np.nan)
    return np.lib.stride_tricks.sliding_window_view(np.concatenate([pad, a]), w)


def _roll(x, w: int, fn, min_periods: int):
    """Свернуть каждое окно функцией fn; окно с недобором наблюдений даёт NaN."""
    def col(a: np.ndarray) -> np.ndarray:
        W = _win(a.astype(float), w)
        cnt = np.sum(~np.isnan(W), axis=1)
        with np.errstate(all="ignore"):
            out = fn(W)
        return np.where(cnt >= min_periods, out, np.nan)
    if isinstance(x, pd.DataFrame):
        return pd.DataFrame({c: col(x[c].to_numpy()) for c in x.columns},
                            index=x.index, columns=x.columns)
    return pd.Series(col(np.asarray(x, dtype=float)), index=x.index)


def _roll2(x, y, w: int, fn, min_periods: int):
    """Парная свёртка двух выровненных рядов (корреляция, ковариация, бета)."""
    yy = y
    if isinstance(x, pd.DataFrame) and isinstance(y, pd.Series):
        yy = pd.DataFrame({c: y for c in x.columns}, index=x.index)

    def col(a: np.ndarray, b: np.ndarray) -> np.ndarray:
        A, B = _win(a.astype(float), w), _win(b.astype(float), w)
        ok = ~np.isnan(A) & ~np.isnan(B)
        A = np.where(ok, A, np.nan)
        B = np.where(ok, B, np.nan)
        with np.errstate(all="ignore"):
            out = fn(A, B, ok.sum(axis=1))
        return np.where(ok.sum(axis=1) >= min_periods, out, np.nan)
    if isinstance(x, pd.DataFrame):
        return pd.DataFrame({c: col(x[c].to_numpy(), yy[c].to_numpy()) for c in x.columns},
                            index=x.index, columns=x.columns)
    return pd.Series(col(np.asarray(x, float), np.asarray(yy, float)), index=x.index)


def _moments(A, B, n):
    """Средние, центрированные суммы и их произведение по окну без NaN."""
    ma, mb = np.nanmean(A, axis=1), np.nanmean(B, axis=1)
    da, db = A - ma[:, None], B - mb[:, None]
    return (np.nansum(da * db, axis=1), np.nansum(da * da, axis=1),
            np.nansum(db * db, axis=1), n)


def RANK(x):
    return x.rank(axis=1, pct=True) if isinstance(x, pd.DataFrame) else x.rank(pct=True)


def TS_MEAN(x, w): return _roll(x, w, lambda W: np.nanmean(W, axis=1), _MP_STAT(w))
def TS_SUM(x, w): return _roll(x, w, lambda W: np.nansum(W, axis=1), _MP_STAT(w))
def TS_MAX(x, w): return _roll(x, w, lambda W: np.nanmax(W, axis=1), _MP_STAT(w))
def TS_MIN(x, w): return _roll(x, w, lambda W: np.nanmin(W, axis=1), _MP_STAT(w))


def TS_STD(x, w):
    return _roll(x, w, lambda W: np.nanstd(W, axis=1, ddof=1), _MP_STAT(w))


def QUANTILE(x, w, q):
    return _roll(x, w, lambda W: np.nanquantile(W, q, axis=1, method="linear"), _MP_STAT(w))


def TS_RANK(x, w):
    # доля значений окна, не превышающих текущее (слабый ранг helper.TS_RANK), полное окно
    return _roll(x, w, lambda W: np.nanmean((W <= W[:, -1][:, None]).astype(float), axis=1), w)


def SHIFT(x, k): return x.shift(k)
def DELTA(x, k): return x - x.shift(k)
def SIGN(x): return np.sign(x)
def LOG(x): return np.log(x.where(x > 0))
def GREATER(x, y): return np.maximum(x, y)
def LESS(x, y): return np.minimum(x, y)


def TS_CORR(a, b, w):
    def fn(A, B, n):
        sab, saa, sbb, _ = _moments(A, B, n)
        den = np.sqrt(saa * sbb)
        return np.where(den > 0, sab / np.where(den > 0, den, 1.0), np.nan)
    return _roll2(a, b, w, fn, _MP_PAIR(w))


CORR = TS_CORR


def COVARIANCE(a, b, w):
    def fn(A, B, n):
        sab, _, _, _ = _moments(A, B, n)
        return np.where(n > 1, sab / np.maximum(n - 1, 1), np.nan)
    return _roll2(a, b, w, fn, _MP_PAIR(w))


def REGBETA(y, x, w):
    def fn(A, B, n):
        sab, _, sbb, _ = _moments(A, B, n)
        return np.where(sbb > 0, sab / np.where(sbb > 0, sbb, 1.0), np.nan)
    return _roll2(y, x, w, fn, _MP_PAIR(w))


def DECAYLINEAR(x, w):
    wt = np.arange(1, w + 1, dtype=float)
    wt /= wt.sum()
    return _roll(x, w, lambda W: W @ wt, w)


def WMA_CN(x, w):
    wt = 0.9 ** np.arange(w - 1, -1, -1, dtype=float)
    wt /= wt.sum()
    return _roll(x, w, lambda W: W @ wt, w)


def COUNT(cond, w):
    return _roll(cond.astype(float), w, lambda W: np.nansum(W, axis=1), _MP_STAT(w))


def PRODUCT(x, w):
    return _roll(x, w, lambda W: np.prod(W, axis=1), _MP_STAT(w))


def IMAX(x, w):
    return _roll(x, w, lambda W: np.nanargmax(np.where(np.isnan(W), -np.inf, W), axis=1)
                 .astype(float), _MP_STAT(w))


def IMIN(x, w):
    return _roll(x, w, lambda W: np.nanargmin(np.where(np.isnan(W), np.inf, W), axis=1)
                 .astype(float), _MP_STAT(w))


def INDNEUTRALIZE(x, groups=None):
    if groups is None:
        return x.sub(x.mean(axis=1), axis=0)
    g = groups.reindex(index=x.index, columns=x.columns)
    out = x.sub(x.mean(axis=1), axis=0)
    for lab in sorted({s for s in np.unique(g.to_numpy().astype(str)) if s not in ("", "nan")}):
        m = (g.astype(str) == lab)
        grp = x.where(m & x.notna())
        out = out.mask(m, x.sub(grp.mean(axis=1), axis=0))
    return out


# --- формулы alpha158 и alpha101 прямо из источников ------------------------------

def _sources(w: dict) -> dict[str, callable]:
    c, o, h, lo, vw, v = (w["close"], w["open"], w["high"], w["low"], w["vwap"], w["volume"])
    return {
        # qlib Alpha158DL.get_feature_config
        "seed_a158_kmid.py":  lambda: (c - o) / o,
        "seed_a158_ma20.py":  lambda: TS_MEAN(c, 20) / c,
        "seed_a158_std20.py": lambda: TS_STD(c, 20) / c,
        "seed_a158_roc10.py": lambda: SHIFT(c, 10) / c,
        "seed_a158_rsv5.py":  lambda: (c - TS_MIN(lo, 5)) / (TS_MAX(h, 5) - TS_MIN(lo, 5) + 1e-12),
        "seed_a158_qtlu5.py": lambda: QUANTILE(c, 5, 0.8) / c,
        # Kakushadze 2016, Appendix A
        "seed_a101_006.py": lambda: -1.0 * TS_CORR(o, v, 10),
        "seed_a101_012.py": lambda: SIGN(DELTA(v, 1)) * (-1.0 * DELTA(c, 1)),
        "seed_a101_033.py": lambda: RANK(-1.0 * ((1.0 - (o / c)) ** 1)),
        "seed_a101_041.py": lambda: ((h * lo) ** 0.5) - vw,
        "seed_a101_054.py": lambda: (-1.0 * ((lo - c) * (o ** 5))) / ((lo - h) * (c ** 5)),
        "seed_a101_101.py": lambda: (c - o) / ((h - lo) + 0.001),
    }


# --- выражения GTJA из зафиксированной расшифровки отчёта --------------------------

def _inventory_exprs() -> dict[int, str]:
    out: dict[int, str] = {}
    for line in INVENTORY.read_text().splitlines():
        m = re.match(r"^\|\s*(\d+)\s*\|\s*(.+?)\s*\|\s*[\w ]*\|\s*(computable|benchmark-adapt|"
                     r"inapplicable-missing-field)\s*\|", line)
        if m:
            out[int(m.group(1))] = m.group(2)
    return out


def _gtja(num: int, expr: str, w: dict):
    """Вычислить выражение GTJA независимыми операторами."""
    c, bm = w["close"], w["bm"]
    env = {
        "np": np, "pd": pd,
        "c": c, "o": w["open"], "h": w["high"], "l": w["low"], "v": w["volume"],
        "vw": w["vwap"], "val": w["value"], "ret": c.pct_change(fill_method=None),
        "pc": c.shift(1), "bm": bm, "bmret": bm.pct_change(fill_method=None),
        "RANK": RANK, "TS_MEAN": TS_MEAN, "TS_STD": TS_STD, "TS_SUM": TS_SUM,
        "TS_MAX": TS_MAX, "TS_MIN": TS_MIN, "TS_RANK": TS_RANK, "TS_CORR": TS_CORR,
        "CORR": CORR, "COVARIANCE": COVARIANCE, "REGBETA": REGBETA, "DELTA": DELTA,
        "SHIFT": SHIFT, "SIGN": SIGN, "LOG": LOG, "GREATER": GREATER, "LESS": LESS,
        "DECAYLINEAR": DECAYLINEAR, "WMA_CN": WMA_CN, "COUNT": COUNT, "PRODUCT": PRODUCT,
        "IMAX": IMAX, "IMIN": IMIN, "QUANTILE": QUANTILE, "INDNEUTRALIZE": INDNEUTRALIZE,
    }
    return eval(expr, env)  # noqa: S307 — выражение из версионируемого файла репозитория


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()

    prev = json.loads(Path(args.out).read_text()) if Path(args.out).exists() else {"checks": []}
    panel = load_panel("train", include_warmup=True)
    w = {col: panel[col].unstack("secid") for col in
         ("close", "open", "high", "low", "vwap", "volume", "value")}
    w["bm"] = panel["imoex"].groupby(level="begin").first()
    srcs = _sources(w)
    inv = _inventory_exprs()

    dates = [pd.Timestamp(d) for d in ASOF]
    checks = []
    for chk in prev["checks"]:
        rec = {k: chk[k] for k in ("pool", "file", "formula", "confidence",
                                   "tolerance_class", "rtol", "atol", "note")}
        if chk.get("panel_dependent"):
            rec["panel_dependent"] = True
        if chk["file"] in srcs:
            F = srcs[chk["file"]]()
        else:
            # номер формулы это ПОСЛЕДНЯЯ группа цифр: в имени seed_a191_004.py первая
            # группа это номер пула, и по ней все формулы GTJA свелись бы к одной
            m = re.search(r"_(\d+)\.py$", chk["file"])
            if m is None:
                raise ValueError(f"не разобрать номер формулы из имени {chk['file']}")
            num = int(m.group(1))
            F = _gtja(num, inv[num], w)
        F = F.astype(float)
        vals: dict[str, dict[str, float]] = {}
        for ts in dates:
            if ts not in F.index:
                continue
            row = F.loc[ts]
            row = row[np.isfinite(row.to_numpy())]
            vals[str(ts.date())] = {str(k): float(x) for k, x in row.items()}
        rec["values"] = vals
        checks.append(rec)
        n = sum(len(x) for x in vals.values())
        print(f"  {chk['pool']:8s} {chk['file']:22s} {n:5d} значений")

    digest = panel_fingerprint("data/panel")["digest"]
    doc = {
        "generated_at": pd.Timestamp(panel.index.get_level_values("begin").max()).isoformat(),
        "method": (
            "Значения посчитаны независимой реализацией операторов на numpy "
            "(sliding_window_view + np.nan*, явные маски и моменты для корреляций, бет и "
            "взвешенных средних): другой код и другой алгоритм, чем pandas.rolling в "
            "helper.py и seed_pools.ops. Формулы alpha158 записаны из qlib "
            "Alpha158DL.get_feature_config, alpha101 из Kakushadze 2016 (arXiv:1601.00991, "
            "Appendix A), GTJA взяты выражением из committed alpha191_formula_inventory.md. "
            "Код референса лежит в scripts/gen_cross_check_reference.py."),
        "min_periods_policy": (
            "Повторяет соглашение пула: скользящие статистики max(2, n//2), корреляции, "
            "ковариации и беты max(5, n//2), DECAYLINEAR, WMA и TS_RANK полное окно. Это "
            "политика окон, а не математика формул."),
        "sma_note": ("Формулы на SMA_CN в сверку не берутся (рекурсия GTJA расходится с любым "
                     "ewm-приближением); среди выбранных формул их нет."),
        "asof_dates": list(ASOF),
        "panel": {"partition": "train", "include_warmup": True},
        "panel_fingerprint": digest,
        "checks": checks,
    }
    Path(args.out).write_text(json.dumps(doc, ensure_ascii=False, indent=1))
    print(f"эталон записан: {args.out} ({len(checks)} формул, отпечаток панели {digest[:12]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
