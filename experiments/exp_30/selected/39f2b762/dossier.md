# Фактор `39f2b762` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_039`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""GTJA #39: Guotai-Junan Alpha191 factor. Data: c vw o v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, DELTA, DECAYLINEAR, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return -1 * (RANK(DECAYLINEAR(DELTA(c, 2), 8)) - RANK(DECAYLINEAR(TS_CORR(vw * 0.3 + o * 0.7, TS_SUM(TS_MEAN(v, 180), 37), 14), 12)))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.4516 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7469 | она же до штрафа за оборот |
| `rank_ic` | +0.0075 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3082 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0438 | RankICIR на окне допуска |
| `sharpe_val` | -0.5593 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.2569 | Calmar там же |
| `mdd_val` | +0.5405 | максимальная просадка там же |
| `b2_sharpe` | -4.5364 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.6969 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0164 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +879.3955 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8850 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9123 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a191_039`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

