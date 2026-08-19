# Фактор `3c599b1d` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_003`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""GTJA #3: Guotai-Junan Alpha191 factor. Data: c l h pc."""
from __future__ import annotations

import pandas as pd

from helper import TS_SUM
from seed_pools.ops import GREATER, LESS


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    pc = c.shift(1)
    return TS_SUM((c - LESS(l, pc).where(c > pc, GREATER(h, pc))).where(c != pc, 0.0), 6)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.8262 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.3796 | она же до штрафа за оборот |
| `rank_ic` | -0.0138 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -6.9797 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.0957 | RankICIR на окне допуска |
| `sharpe_val` | +1.1827 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6252 | Calmar там же |
| `mdd_val` | +0.4244 | максимальная просадка там же |
| `b2_sharpe` | -5.1687 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7764 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0063 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1378.6 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6961 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9999 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a191_003`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

