# Фактор `d21b6f81` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_resi60`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha158 RESI60: residual of close on the time ramp at the current bar over 60 bars, over close. qlib Alpha158DL.get_feature_config() feature; deviation from the fitted trend. Data: close."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import RESI_T


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    return RESI_T(c, 60) / c  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.6294 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.5046 | она же до штрафа за оборот |
| `rank_ic` | -0.0150 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -14.6569 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2099 | RankICIR на окне допуска |
| `sharpe_val` | +0.0595 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0277 | Calmar там же |
| `mdd_val` | +0.5688 | максимальная просадка там же |
| `b2_sharpe` | -3.0556 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7284 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0482 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +849.9378 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9105 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Seed factor** (`seed_a158_resi60`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

