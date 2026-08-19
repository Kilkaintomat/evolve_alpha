# Фактор `f3afb3c5` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_036`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""Alpha#36 (Kakushadze 2016): (((((2.21 * rank(correlation((close - open), delay(volume, 1), 15))) + (0.7 * rank((open - close)))) + (0.73 * rank(Ts_Rank(delay((-1 * returns), 6), 5)))) + rank(abs(correlation(vwap, adv20, 6)))) + (0.6 * rank((((sum(close, 200) / 200) - open) * (close - open))))).

Data: open, close, volume, vwap, value (adv20).
Source: arXiv:1601.00991 Appendix A. returns = close.pct_change(). adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, TS_RANK, SHIFT, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)
    adv20 = TS_MEAN(val, 20)  # средний оборот
    t1 = 2.21 * RANK(TS_CORR(c - o, SHIFT(v, 1), 15))
    t2 = 0.7 * RANK(o - c)
    t3 = 0.73 * RANK(TS_RANK(SHIFT(-1.0 * r, 6), 5))
    t4 = RANK(np.abs(TS_CORR(vw, adv20, 6)))
    t5 = 0.6 * RANK((TS_SUM(c, 200) / 200 - o) * (c - o))
    return t1 + t2 + t3 + t4 + t5  # многофакторная взвешенная сумма (импульс/реверсал/объём)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.6786 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.9200 | она же до штрафа за оборот |
| `rank_ic` | +0.0092 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.2925 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1117 | RankICIR на окне допуска |
| `sharpe_val` | +0.2238 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0581 | Calmar там же |
| `mdd_val` | +0.4396 | максимальная просадка там же |
| `b2_sharpe` | -6.0212 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.8051 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0165 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1839.4 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6706 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9447 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a101_036`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

