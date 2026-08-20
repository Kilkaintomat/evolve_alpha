# Фактор `f8ff31da` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_094`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha#94 (Kakushadze 2016): ((rank((vwap - ts_min(vwap, 11.5783)))^Ts_Rank(correlation(Ts_Rank(vwap, 19.6462), Ts_Rank(adv60, 4.02992), 18.0926), 2.70756)) * -1).

Data: vwap, value (adv60).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_MIN, TS_RANK, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv60 = TS_MEAN(val, 60)
    base = RANK(vw - TS_MIN(vw, 11))  # floor(11.58)=11
    expo = TS_RANK(TS_CORR(TS_RANK(vw, 19), TS_RANK(adv60, 4), 18), 2)
    return (base ** expo) * -1.0  # минус степенная позиция vwap над минимумом с корреляционным показателем
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.3989 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.1779 | она же до штрафа за оборот |
| `rank_ic` | +0.0018 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3198 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0445 | RankICIR на окне допуска |
| `sharpe_val` | +0.3056 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1109 | Calmar там же |
| `mdd_val` | +0.3972 | максимальная просадка там же |
| `b2_sharpe` | -7.0666 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.8268 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0380 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1430.7 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7259 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8448 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a101_094`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

