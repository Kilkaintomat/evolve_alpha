# Фактор `ca71c957` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_033`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""GTJA #33: Guotai-Junan Alpha191 factor. Data: l ret v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MIN, TS_SUM, TS_RANK, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    ret = c.pct_change(fill_method=None)
    return (-1 * TS_MIN(l, 5) + SHIFT(TS_MIN(l, 5), 5)) * RANK((TS_SUM(ret, 240) - TS_SUM(ret, 20)) / 220) * TS_RANK(v, 5)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.8531 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.6202 | она же до штрафа за оборот |
| `rank_ic` | -0.0077 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.0816 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1432 | RankICIR на окне допуска |
| `sharpe_val` | -0.3823 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0845 | Calmar там же |
| `mdd_val` | +0.3468 | максимальная просадка там же |
| `b2_sharpe` | -1.3493 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1613 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0724 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +93.1710 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7899 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9996 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a191_033`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

