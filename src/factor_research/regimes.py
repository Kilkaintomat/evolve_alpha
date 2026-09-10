"""Разметка баров по рыночным режимам и разрез результата по ним.

ЗАЧЕМ. Отбор меряет фактор ОДНИМ числом на всё окно допуска: средний IC, t-статистика,
доходность книги. Фактор, который зарабатывает на растущем спокойном рынке и симметрично
теряет на падающем, даёт в среднем ровно то же, что фактор, работающий везде понемногу, —
и допуск их не различает. На девятилетнем спане МосБиржи это не гипотеза: 2014-12,
2020-03 и 2022-02 меняют кросс-секцию так, что механизм, живший до разлома, после него
может не значить ничего.

ЧТО СЧИТАЕТСЯ. Бары окна размечаются на четыре режима пересечением двух признаков рынка:
направления (знак скользящей доходности индекса) и напряжения (скользящая волатильность
индекса выше или ниже порога). Внутри каждого режима считаются те же величины, что и на
всём окне: средний RankIC, доля баров с верным знаком, доходность книги. Разрез идёт по
УЖЕ посчитанным рядам, поэтому фактор второй раз не вычисляется и стадия 2 не дорожает.

ПОРОГИ. Медиана волатильности и окно скользящей доходности берутся с ОКНА ОБУЧЕНИЯ и
замораживаются: если считать их по окну допуска, разметка подстроится под те самые бары,
на которых потом выносится вердикт. Окно обучения приспособленность и так видела.

ЧЕГО МОДУЛЬ НЕ ДЕЛАЕТ. Не решает, сколько режимов кандидат обязан пройти: это порог
допуска, он объявляется до прогона ключом --regime-gate и живёт в отчёте.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

# Окно скользящих признаков рынка в БАРАХ рабочего горизонта. 250 баров это год на
# дневной сетке и пять недель на часовой: признак обязан мерить режим на том же
# масштабе, на котором работает книга, поэтому величина берётся из окружения контура.
DIRECTION_WINDOW = 250
VOL_WINDOW = 60

REGIMES = ("bull_calm", "bull_stress", "bear_calm", "bear_stress")


@dataclass(frozen=True)
class RegimeScheme:
    """Замороженная разметка: пороги с окна обучения плюс сами метки по барам."""

    vol_threshold: float
    direction_window: int
    vol_window: int
    labels: pd.Series          # индекс = бары, значение = имя режима

    def counts(self) -> dict[str, int]:
        return {r: int((self.labels == r).sum()) for r in REGIMES}


def _market_features(mkt: pd.Series, direction_window: int, vol_window: int
                     ) -> tuple[pd.Series, pd.Series]:
    """Скользящие доходность и волатильность индекса, ТОЛЬКО по прошлому."""
    ret = mkt.astype(float)
    direction = ret.rolling(direction_window, min_periods=direction_window // 2).sum()
    vol = ret.rolling(vol_window, min_periods=vol_window // 2).std()
    return direction, vol


def fit_scheme(mkt_fit: pd.Series, *, direction_window: int = DIRECTION_WINDOW,
               vol_window: int = VOL_WINDOW) -> float:
    """Порог напряжения = медиана скользящей волатильности на окне ОБУЧЕНИЯ."""
    _, vol = _market_features(mkt_fit, direction_window, vol_window)
    v = vol.dropna()
    if v.empty:
        raise ValueError("окно обучения не дало ни одного значения волатильности")
    return float(v.median())


def label_bars(mkt: pd.Series, vol_threshold: float, *,
               direction_window: int = DIRECTION_WINDOW,
               vol_window: int = VOL_WINDOW) -> RegimeScheme:
    """Метка режима на каждый бар. Бары без полного окна признаков остаются без метки."""
    direction, vol = _market_features(mkt, direction_window, vol_window)
    up = direction > 0
    stress = vol > vol_threshold
    labels = pd.Series(pd.NA, index=mkt.index, dtype="object")
    ok = direction.notna() & vol.notna()
    labels[ok & up & ~stress] = "bull_calm"
    labels[ok & up & stress] = "bull_stress"
    labels[ok & ~up & ~stress] = "bear_calm"
    labels[ok & ~up & stress] = "bear_stress"
    return RegimeScheme(vol_threshold=float(vol_threshold),
                        direction_window=int(direction_window),
                        vol_window=int(vol_window), labels=labels)


def regime_breakdown(ics: pd.Series, scheme: RegimeScheme, *,
                     book_returns: pd.Series | None = None,
                     min_bars: int = 30) -> dict[str, dict]:
    """Разрез уже посчитанных рядов по режимам.

    ics это ряд побарового RankIC (тот же, по которому считается t-статистика допуска),
    book_returns — побаровая чистая доходность книги кандидата, если она есть.
    Режим с числом баров меньше min_bars помечается thin=True: вывод по нему не делается,
    и в счёт пройденных режимов он не идёт — иначе допуск определялся бы двумя барами.
    """
    out: dict[str, dict] = {}
    for r in REGIMES:
        idx = scheme.labels.index[scheme.labels == r]
        s = ics.reindex(ics.index.intersection(idx)).dropna()
        row: dict = {"bars": int(len(s)), "thin": bool(len(s) < min_bars)}
        row["ic_mean"] = float(s.mean()) if len(s) else float("nan")
        row["ic_pos_frac"] = float((s > 0).mean()) if len(s) else float("nan")
        if book_returns is not None:
            b = book_returns.reindex(book_returns.index.intersection(idx)).dropna()
            row["book_bars"] = int(len(b))
            row["book_net_pnl"] = float(np.prod(1.0 + b.to_numpy()) - 1.0) if len(b) else float("nan")
        out[r] = row
    return out


def regimes_passed(breakdown: dict[str, dict], sign: float) -> int:
    """Сколько НЕтонких режимов сохранили знак кандидата в среднем IC.

    Знак берётся тот же, что и в допуске (ic_sign отчёта): фактор с устойчиво
    отрицательным IC разворачивается ниже по течению, и требовать от него плюса значило
    бы отсекать за направление, а не за нестабильность.
    """
    n = 0
    for row in breakdown.values():
        if row["thin"] or row["ic_mean"] != row["ic_mean"]:
            continue
        if np.sign(row["ic_mean"]) == np.sign(sign):
            n += 1
    return n


def regimes_available(breakdown: dict[str, dict]) -> int:
    """Сколько режимов вообще представлено на окне достаточным числом баров."""
    return sum(1 for row in breakdown.values() if not row["thin"])
