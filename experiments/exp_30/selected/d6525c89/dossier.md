# Фактор `d6525c89` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_beta60`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha158 BETA60: slope of close on the time ramp over 60 bars, over close. qlib Alpha158DL.get_feature_config() feature; trend speed per bar with the price unit removed. Data: close."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import SLOPE_T


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    return SLOPE_T(c, 60) / c  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.1268 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4993 | она же до штрафа за оборот |
| `rank_ic` | +0.0050 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8054 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0091 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0368 | RankICIR на окне допуска |
| `sharpe_val` | +1.7050 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4318 | Calmar там же |
| `mdd_val` | +0.3274 | максимальная просадка там же |
| `b2_sharpe` | +1.5202 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6822 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0420 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +250.4578 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9963 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a158_beta60`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

