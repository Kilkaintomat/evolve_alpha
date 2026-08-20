# Фактор `6d96de15` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_180`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""GTJA #180: Guotai-Junan Alpha191 factor. Data: v c."""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import TS_MEAN, TS_RANK, DELTA, SIGN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return ((-1 * TS_RANK(np.abs(DELTA(c, 7)), 60)) * SIGN(DELTA(c, 7))).where(TS_MEAN(v, 20) < v, -1 * v)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -5.0841 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8149 | она же до штрафа за оборот |
| `rank_ic` | +0.0081 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.8417 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1219 | RankICIR на окне допуска |
| `sharpe_val` | +0.4146 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1681 | Calmar там же |
| `mdd_val` | +0.3974 | максимальная просадка там же |
| `b2_sharpe` | -5.0021 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7486 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0264 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2359.6 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.3961 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9092 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a191_180`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

