# Фактор `c8ebed70` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_092`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""GTJA #92: Guotai-Junan Alpha191 factor. Data: c vw v."""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, DELTA, DECAYLINEAR, TS_CORR
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return -1 * GREATER(RANK(DECAYLINEAR(DELTA(c * 0.35 + vw * 0.65, 2), 3)), TS_RANK(DECAYLINEAR(np.abs(TS_CORR(TS_MEAN(v, 180), c, 13)), 5), 15))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.7310 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.4263 | она же до штрафа за оборот |
| `rank_ic` | -0.0043 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.5124 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1183 | RankICIR на окне допуска |
| `sharpe_val` | -0.3373 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0753 | Calmar там же |
| `mdd_val` | +0.4511 | максимальная просадка там же |
| `b2_sharpe` | -0.5802 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0807 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0088 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +121.8672 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7710 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9987 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a191_092`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

