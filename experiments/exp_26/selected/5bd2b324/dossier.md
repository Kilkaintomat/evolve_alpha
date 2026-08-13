# Фактор `5bd2b324` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_079`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha#79 (Kakushadze 2016): (rank(delta(IndNeutralize(((close * 0.60733) + (open * (1 - 0.60733))), IndClass.sector), 1.23438)) < rank(correlation(Ts_Rank(vwap, 3.60973), Ts_Rank(adv150, 9.18637), 14.6644))).

Data: close, open, vwap, value. IndNeutralize by per-bar MOEX sector (panel column 'sector', FROM-gated via scripts/fetch_sector.py); whole-market fallback where a name has no sector on a bar. adv{d}=TS_MEAN(value, d).
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_CORR, TS_RANK, TS_MEAN
from seed_pools.ops import INDNEUTRALIZE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    mix = c * 0.60733 + o * (1 - 0.60733)
    t1 = RANK(DELTA(INDNEUTRALIZE(mix, sec), 1))
    t2 = RANK(TS_CORR(TS_RANK(vw, 3), TS_RANK(TS_MEAN(val, 150), 9), 14))
    out = (t1 < t2).astype(float)
    return out.where(t1.notna() & t2.notna())
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.3611 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.0249 | она же до штрафа за оборот |
| `rank_ic` | +0.0074 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.6938 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1167 | RankICIR на окне допуска |
| `sharpe_val` | +0.4853 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7036 | Calmar там же |
| `mdd_val` | +0.3447 | максимальная просадка там же |
| `b2_sharpe` | -0.5344 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0615 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0052 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +154.3735 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4147 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9503 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a101_079`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

