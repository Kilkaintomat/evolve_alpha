# Фактор `4e6815d7` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_071`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha#71 (Kakushadze 2016): max(Ts_Rank(decay_linear(correlation(Ts_Rank(close, 3.43976), Ts_Rank(adv180, 12.0647), 18.0175), 4.20501), 15.6948), Ts_Rank(decay_linear((rank(((low + open) - (vwap + vwap)))^2), 16.4662), 4.4388)).

Data: open, close, low, vwap, value (adv180).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, DECAYLINEAR, TS_CORR
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    c = panel["close"].unstack("secid")  # цены закрытия
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv180 = TS_MEAN(val, 180)
    a = TS_RANK(DECAYLINEAR(TS_CORR(TS_RANK(c, 3), TS_RANK(adv180, 12), 18), 4), 15)
    b = TS_RANK(DECAYLINEAR(RANK((lo + o) - (vw + vw)) ** 2, 16), 4)
    return GREATER(a, b)  # максимум сглаженных сигналов (корреляция close/adv и позиция low+open)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.6568 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7922 | она же до штрафа за оборот |
| `rank_ic` | +0.0079 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5571 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0456 | RankICIR на окне допуска |
| `sharpe_val` | +0.4859 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2235 | Calmar там же |
| `mdd_val` | +0.3750 | максимальная просадка там же |
| `b2_sharpe` | -8.0101 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.8556 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0076 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1779.6 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5789 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7751 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a101_071`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

