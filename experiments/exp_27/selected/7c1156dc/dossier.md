# Фактор `7c1156dc` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_078`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""GTJA #78: Guotai-Junan Alpha191 factor. Data: h l c."""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    return ((h + l + c) / 3 - TS_MEAN((h + l + c) / 3, 12)) / (0.015 * TS_MEAN(np.abs(c - TS_MEAN((h + l + c) / 3, 12)), 12))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.5478 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.2969 | она же до штрафа за оборот |
| `rank_ic` | +0.0118 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.6610 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0240 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2735 | RankICIR на окне допуска |
| `sharpe_val` | +1.5177 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.9249 | Calmar там же |
| `mdd_val` | +0.2708 | максимальная просадка там же |
| `b2_sharpe` | +3.6381 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6991 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0577 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +100.3641 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8545 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9999 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a191_078`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

