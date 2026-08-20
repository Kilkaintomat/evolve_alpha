# Фактор `c7525b07` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_044`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""GTJA #44: Guotai-Junan Alpha191 factor. Data: l v vw."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN, TS_RANK, DELTA, DECAYLINEAR, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return TS_RANK(DECAYLINEAR(TS_CORR(l, TS_MEAN(v, 10), 7), 6), 4) + TS_RANK(DECAYLINEAR(DELTA(vw, 3), 10), 15)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.9612 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.3879 | она же до штрафа за оборот |
| `rank_ic` | +0.0039 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.0917 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0017 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0669 | RankICIR на окне допуска |
| `sharpe_val` | +1.4185 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7579 | Calmar там же |
| `mdd_val` | +0.4428 | максимальная просадка там же |
| `b2_sharpe` | -4.3708 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7034 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0024 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1339.7 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7706 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8308 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a191_044`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

