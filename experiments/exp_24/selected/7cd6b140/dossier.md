# Фактор `7cd6b140` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_061`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""GTJA #61: Guotai-Junan Alpha191 factor. Data: vw l v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, DELTA, DECAYLINEAR, TS_CORR
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return -1 * GREATER(RANK(DECAYLINEAR(DELTA(vw, 1), 12)), RANK(DECAYLINEAR(RANK(TS_CORR(l, TS_MEAN(v, 80), 8)), 17)))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.1354 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.9497 | она же до штрафа за оборот |
| `rank_ic` | -0.0046 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.2452 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1459 | RankICIR на окне допуска |
| `sharpe_val` | -0.5037 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0062 | Calmar там же |
| `mdd_val` | +0.4628 | максимальная просадка там же |
| `b2_sharpe` | -2.0676 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2290 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0595 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +74.2926 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8931 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9962 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a191_061`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

