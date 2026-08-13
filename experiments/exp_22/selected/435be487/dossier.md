# Фактор `435be487` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_082`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""GTJA #82: Guotai-Junan Alpha191 factor. Data: h c l."""
from __future__ import annotations

import pandas as pd

from helper import TS_MAX, TS_MIN
from seed_pools.ops import SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    return SMA_CN((TS_MAX(h, 6) - c) / (TS_MAX(h, 6) - TS_MIN(l, 6)) * 100, 20, 1)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.8064 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.7248 | она же до штрафа за оборот |
| `rank_ic` | -0.0272 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -6.5653 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.3204 | RankICIR на окне допуска |
| `sharpe_val` | -0.5870 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0723 | Calmar там же |
| `mdd_val` | +0.5210 | максимальная просадка там же |
| `b2_sharpe` | -3.1341 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3879 | накопленная доходность B2 |
| `b2_realized_beta` | +0.1110 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +32.6393 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9881 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a191_082`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

