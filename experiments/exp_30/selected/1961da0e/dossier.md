# Фактор `1961da0e` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_032`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha#32 (Kakushadze 2016): (scale(((sum(close, 7) / 7) - close)) + (20 * scale(correlation(vwap, delay(close, 5), 230)))).

Data: close, vwap.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import SCALE, TS_SUM, SHIFT, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    return SCALE(TS_SUM(c, 7) / 7 - c) + 20.0 * SCALE(TS_CORR(vw, SHIFT(c, 5), 230))  # реверсал к недельному среднему плюс долгая связь vwap с лагом close
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.9119 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7951 | она же до штрафа за оборот |
| `rank_ic` | +0.0080 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4473 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0630 | RankICIR на окне допуска |
| `sharpe_val` | +0.0283 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0435 | Calmar там же |
| `mdd_val` | +0.5137 | максимальная просадка там же |
| `b2_sharpe` | -3.3336 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.6099 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0470 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +682.7961 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8689 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9999 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a101_032`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

