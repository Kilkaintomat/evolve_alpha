# Фактор `d5cfb8d3` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_030`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""Alpha#30 (Kakushadze 2016): (((1.0 - rank(((sign((close - delay(close, 1))) + sign((delay(close, 1) - delay(close, 2)))) + sign((delay(close, 2) - delay(close, 3)))))) * sum(volume, 5)) / sum(volume, 20)).

Data: close, volume.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_SUM, SHIFT, SIGN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    s = SIGN(c - SHIFT(c, 1)) + SIGN(SHIFT(c, 1) - SHIFT(c, 2)) + SIGN(SHIFT(c, 2) - SHIFT(c, 3))  # сумма знаков 3 дней
    return ((1.0 - RANK(s)) * TS_SUM(v, 5)) / TS_SUM(v, 20)  # обратный трёхдневный momentum, взвешенный относительным объёмом
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.2173 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3940 | она же до штрафа за оборот |
| `rank_ic` | +0.0239 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +13.6627 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1869 | RankICIR на окне допуска |
| `sharpe_val` | +0.6586 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2646 | Calmar там же |
| `mdd_val` | +0.5125 | максимальная просадка там же |
| `b2_sharpe` | -3.5947 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.6718 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0217 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1844.5 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6476 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9706 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a101_030`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

