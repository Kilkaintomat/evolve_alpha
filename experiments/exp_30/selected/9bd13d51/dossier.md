# Фактор `9bd13d51` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_017`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""GTJA #17: Guotai-Junan Alpha191 factor. Data: vw c."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MAX, DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return RANK(vw - TS_MAX(vw, 15)) ** DELTA(c, 5)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.3350 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8499 | она же до штрафа за оборот |
| `rank_ic` | +0.0185 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.0957 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1128 | RankICIR на окне допуска |
| `sharpe_val` | -0.7067 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.3064 | Calmar там же |
| `mdd_val` | +0.5281 | максимальная просадка там же |
| `b2_sharpe` | -4.6472 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7178 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0125 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1674.0 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5975 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9902 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a191_017`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

