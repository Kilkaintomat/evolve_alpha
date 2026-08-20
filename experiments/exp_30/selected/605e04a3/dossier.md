# Фактор `605e04a3` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_063`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha#63 (Kakushadze 2016): ((rank(decay_linear(delta(IndNeutralize(close, IndClass.industry), 2.25164), 8.22237)) - rank(decay_linear(correlation(((vwap * 0.318108) + (open * (1 - 0.318108))), sum(adv180, 37.2467), 13.557), 12.2883))) * -1).

Data: close, open, vwap, value. IndNeutralize by per-bar MOEX sector (panel column 'sector', FROM-gated via scripts/fetch_sector.py); whole-market fallback where a name has no sector on a bar. adv{d}=TS_MEAN(value, d).
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, DELTA, TS_CORR, TS_SUM, TS_MEAN
from seed_pools.ops import INDNEUTRALIZE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    t1 = RANK(DECAYLINEAR(DELTA(INDNEUTRALIZE(c, sec), 2), 8))
    mix = vw * 0.318108 + o * (1 - 0.318108)
    corr = TS_CORR(mix, TS_SUM(TS_MEAN(val, 180), 37), 13)
    t2 = RANK(DECAYLINEAR(corr, 12))
    return (t1 - t2) * -1.0
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.1945 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.5134 | она же до штрафа за оборот |
| `rank_ic` | +0.0051 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4223 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0468 | RankICIR на окне допуска |
| `sharpe_val` | -0.4972 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.2397 | Calmar там же |
| `mdd_val` | +0.5233 | максимальная просадка там же |
| `b2_sharpe` | -5.0363 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7486 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0175 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1083.1 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8802 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9123 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a101_063`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

