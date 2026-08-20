# Фактор `9cbed0db` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_135`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""GTJA #135: Guotai-Junan Alpha191 factor. Data: c."""
from __future__ import annotations

import pandas as pd

from helper import SHIFT
from seed_pools.ops import SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    return SMA_CN(SHIFT(c / SHIFT(c, 20), 1), 20, 1)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.0413 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7222 | она же до штрафа за оборот |
| `rank_ic` | +0.0072 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.2453 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0535 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0297 | RankICIR на окне допуска |
| `sharpe_val` | +2.1391 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.1649 | Calmar там же |
| `mdd_val` | +0.2982 | максимальная просадка там же |
| `b2_sharpe` | +1.7155 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.8503 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0559 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +272.3733 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9953 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a191_135`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

