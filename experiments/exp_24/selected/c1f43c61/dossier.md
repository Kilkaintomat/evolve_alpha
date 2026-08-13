# Фактор `c1f43c61` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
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
| `fitness` | -1.7224 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.3466 | она же до штрафа за оборот |
| `rank_ic` | -0.0050 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.7940 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1293 | RankICIR на окне допуска |
| `sharpe_val` | +0.0008 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3042 | Calmar там же |
| `mdd_val` | +0.3770 | максимальная просадка там же |
| `b2_sharpe` | -1.5332 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1743 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0361 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +150.3133 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6743 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9992 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a101_087`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

