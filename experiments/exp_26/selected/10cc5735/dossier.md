# Фактор `10cc5735` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_061`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha#61 (Kakushadze 2016): (rank((vwap - ts_min(vwap, 16.1219))) < rank(correlation(vwap, adv180, 17.9282))).

Data: vwap, value (adv180).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_MIN, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv180 = TS_MEAN(val, 180)
    lhs = RANK(vw - TS_MIN(vw, 16))  # окно floor(16.12)=16
    rhs = RANK(TS_CORR(vw, adv180, 17))  # окно floor(17.93)=17
    return (lhs < rhs).astype(float)  # булев: рост vwap над минимумом против связи vwap с оборотом
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.5070 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.3458 | она же до штрафа за оборот |
| `rank_ic` | -0.0074 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.7791 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0015 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1313 | RankICIR на окне допуска |
| `sharpe_val` | +0.7127 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7342 | Calmar там же |
| `mdd_val` | +0.4232 | максимальная просадка там же |
| `b2_sharpe` | -0.6710 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0795 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0146 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +64.4740 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7709 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a101_061`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

