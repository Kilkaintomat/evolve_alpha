# Фактор `479f1a8b` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_041`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""GTJA #41: Guotai-Junan Alpha191 factor. MAX(DELTA(VWAP,3),5) is TSMAX over a 5-bar window, not the elementwise maximum with the constant 5 (audit 2026-07-23). Data: vw."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MAX, DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    vw = panel["vwap"].unstack("secid")
    return -1 * RANK(TS_MAX(DELTA(vw, 3), 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.9088 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.7499 | она же до штрафа за оборот |
| `rank_ic` | -0.0075 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.5084 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1229 | RankICIR на окне допуска |
| `sharpe_val` | -0.1483 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1889 | Calmar там же |
| `mdd_val` | +0.4138 | максимальная просадка там же |
| `b2_sharpe` | -1.5833 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1786 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0362 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +63.5501 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8585 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9996 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a191_041`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

