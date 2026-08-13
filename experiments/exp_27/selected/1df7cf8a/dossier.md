# Фактор `1df7cf8a` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_159`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""GTJA #159: Guotai-Junan Alpha191 factor. Data: c l h pc."""
from __future__ import annotations

import pandas as pd

from helper import TS_SUM
from seed_pools.ops import GREATER, LESS


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    pc = c.shift(1)
    return ((c - TS_SUM(LESS(l, pc), 6)) / TS_SUM(GREATER(h, pc) - LESS(l, pc), 6) * 12 * 24 + (c - TS_SUM(LESS(l, pc), 12)) / TS_SUM(GREATER(h, pc) - LESS(l, pc), 12) * 6 * 24 + (c - TS_SUM(LESS(l, pc), 24)) / TS_SUM(GREATER(h, pc) - LESS(l, pc), 24) * 6 * 24) * 100 / (6 * 12 + 6 * 24 + 12 * 24)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -5.8905 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -5.7774 | она же до штрафа за оборот |
| `rank_ic` | -0.0214 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -6.3927 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2871 | RankICIR на окне допуска |
| `sharpe_val` | -0.0345 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1642 | Calmar там же |
| `mdd_val` | +0.5148 | максимальная просадка там же |
| `b2_sharpe` | -0.7199 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1345 | накопленная доходность B2 |
| `b2_realized_beta` | +0.1311 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +45.2104 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9729 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a191_159`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

