# Фактор `a05a51cf` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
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
| `fitness` | -0.5418 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.2335 | она же до штрафа за оборот |
| `rank_ic` | -0.0085 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.3656 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2459 | RankICIR на окне допуска |
| `sharpe_val` | -0.3553 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0677 | Calmar там же |
| `mdd_val` | +0.4260 | максимальная просадка там же |
| `b2_sharpe` | -2.0343 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2271 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0493 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +123.3294 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7476 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9322 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a101_094`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

