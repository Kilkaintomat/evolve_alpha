# Фактор `2de303aa` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_157`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""GTJA #157: Guotai-Junan Alpha191 factor. PROD and SUM over a window of 1 are identities (ops floor rolling min_periods at 2); collapsed to the inner term. Data: c ret."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MIN, TS_RANK, DELTA, SHIFT, LOG
from seed_pools.ops import LESS


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    ret = c.pct_change(fill_method=None)
    return LESS(RANK(RANK(LOG(TS_MIN(RANK(RANK(-1 * RANK(DELTA(c - 1, 5)))), 2)))), 5) + TS_RANK(SHIFT(-1 * ret, 6), 5)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.9707 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.4537 | она же до штрафа за оборот |
| `rank_ic` | -0.0075 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.3367 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1543 | RankICIR на окне допуска |
| `sharpe_val` | -0.3498 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0658 | Calmar там же |
| `mdd_val` | +0.4323 | максимальная просадка там же |
| `b2_sharpe` | -1.6431 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1963 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0493 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +206.8204 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5356 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9991 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a191_157`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

