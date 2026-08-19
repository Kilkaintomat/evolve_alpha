# Фактор `ea4cdcce` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_102`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""GTJA #102: Guotai-Junan Alpha191 factor. Data: v."""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import SHIFT
from seed_pools.ops import GREATER, SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")
    return SMA_CN(GREATER(v - SHIFT(v, 1), 0.0), 6, 1) / SMA_CN(np.abs(v - SHIFT(v, 1)), 6, 1) * 100
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -5.9717 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7641 | она же до штрафа за оборот |
| `rank_ic` | +0.0076 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7192 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0506 | RankICIR на окне допуска |
| `sharpe_val` | +0.7146 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2903 | Calmar там же |
| `mdd_val` | +0.5221 | максимальная просадка там же |
| `b2_sharpe` | -6.4918 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.8578 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0203 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2694.3 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.2564 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a191_102`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

