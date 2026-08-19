# Фактор `103fa28a` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_imax60`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha158 IMAX60: position of the highest high inside the 60-bar window over 60. qlib Alpha158DL.get_feature_config() feature; Aroon-style recency of the high. Data: high."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import IMAX


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")    # максимумы дня
    return IMAX(h, 60) / 60  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.2746 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8306 | она же до штрафа за оборот |
| `rank_ic` | +0.0083 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7439 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0714 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0482 | RankICIR на окне допуска |
| `sharpe_val` | +2.2069 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6211 | Calmar там же |
| `mdd_val` | +0.3913 | максимальная просадка там же |
| `b2_sharpe` | -1.6815 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3982 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0248 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +442.0684 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9362 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a158_imax60`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

