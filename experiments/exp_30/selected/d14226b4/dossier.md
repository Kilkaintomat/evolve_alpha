# Фактор `d14226b4` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_087`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha#87 (Kakushadze 2016): (max(rank(decay_linear(delta(((close * 0.369701) + (vwap * (1 - 0.369701))), 1.91233), 2.65461)), Ts_Rank(decay_linear(abs(correlation(IndNeutralize(adv81, IndClass.industry), close, 13.4132)), 4.89768), 14.4535)) * -1).

Data: close, vwap, value. IndNeutralize by per-bar MOEX sector (panel column 'sector', FROM-gated via scripts/fetch_sector.py); whole-market fallback where a name has no sector on a bar. adv{d}=TS_MEAN(value, d).
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, DELTA, TS_CORR, TS_MEAN, TS_RANK
from seed_pools.ops import INDNEUTRALIZE, GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    mix = c * 0.369701 + vw * (1 - 0.369701)
    t1 = RANK(DECAYLINEAR(DELTA(mix, 1), 2))
    corr = TS_CORR(INDNEUTRALIZE(TS_MEAN(val, 81), sec), c, 13)
    t2 = TS_RANK(DECAYLINEAR(corr.abs(), 4), 14)
    return GREATER(t1, t2) * -1.0
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.1486 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1150 | она же до штрафа за оборот |
| `rank_ic` | +0.0111 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.9408 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0811 | RankICIR на окне допуска |
| `sharpe_val` | -0.3650 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.1849 | Calmar там же |
| `mdd_val` | +0.5161 | максимальная просадка там же |
| `b2_sharpe` | -7.9451 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.8761 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0088 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1705.4 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6485 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9788 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a101_087`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

