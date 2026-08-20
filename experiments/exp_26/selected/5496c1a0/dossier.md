# Фактор `5496c1a0` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_127`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""GTJA #127: Guotai-Junan Alpha191 factor. GTJA #127 MEAN has no explicit window in the report; we use a trailing 12-bar mean. Data: c."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN, TS_MAX


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    return TS_MEAN((100 * (c - TS_MAX(c, 12)) / TS_MAX(c, 12)) ** 2, 12) ** 0.5
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.4229 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.3326 | она же до штрафа за оборот |
| `rank_ic` | -0.0223 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -7.2598 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.3508 | RankICIR на окне допуска |
| `sharpe_val` | -0.4881 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0626 | Calmar там же |
| `mdd_val` | +0.5381 | максимальная просадка там же |
| `b2_sharpe` | -3.3519 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4133 | накопленная доходность B2 |
| `b2_realized_beta` | +0.1592 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +36.1068 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9796 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a191_127`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

