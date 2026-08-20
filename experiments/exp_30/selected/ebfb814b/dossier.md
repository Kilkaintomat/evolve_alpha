# Фактор `ebfb814b` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_vsumd30`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha158 VSUMD30: volume rise minus drop over the absolute total volume move across 30 bars. qlib Alpha158DL.get_feature_config() feature; volume RSI net ratio. Data: volume."""
from __future__ import annotations

import pandas as pd

from helper import TS_SUM, SHIFT
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    dv = v - SHIFT(v, 1)                 # дневное приращение объёма
    return (TS_SUM(GREATER(dv, 0.0), 30) - TS_SUM(GREATER(-dv, 0.0), 30)) / (TS_SUM(dv.abs(), 30) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -5.0259 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6240 | она же до штрафа за оборот |
| `rank_ic` | +0.0062 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0722 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0409 | RankICIR на окне допуска |
| `sharpe_val` | +0.7673 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3517 | Calmar там же |
| `mdd_val` | +0.4944 | максимальная просадка там же |
| `b2_sharpe` | -4.3180 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7503 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0287 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2260.0 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4491 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a158_vsumd30`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

