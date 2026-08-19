# Фактор `18e1374f` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_085`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""GTJA #85: Guotai-Junan Alpha191 factor. Data: v c."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN, TS_RANK, DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return TS_RANK(v / TS_MEAN(v, 20), 20) * TS_RANK(-1 * DELTA(c, 7), 8)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.0586 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8182 | она же до штрафа за оборот |
| `rank_ic` | +0.0282 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +11.4382 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1628 | RankICIR на окне допуска |
| `sharpe_val` | -0.5287 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.2446 | Calmar там же |
| `mdd_val` | +0.5367 | максимальная просадка там же |
| `b2_sharpe` | -3.6715 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.6428 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0340 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2350.8 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4347 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8574 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a191_085`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

