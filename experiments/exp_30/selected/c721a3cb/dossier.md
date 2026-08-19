# Фактор `c721a3cb` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_resi5`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha158 RESI5: residual of close on the time ramp at the current bar over 5 bars, over close. qlib Alpha158DL.get_feature_config() feature; deviation from the fitted trend. Data: close."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import RESI_T


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    return RESI_T(c, 5) / c  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -11.1089 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.6912 | она же до штрафа за оборот |
| `rank_ic` | -0.0369 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -24.4692 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.3416 | RankICIR на окне допуска |
| `sharpe_val` | -1.6919 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.4914 | Calmar там же |
| `mdd_val` | +0.7032 | максимальная просадка там же |
| `b2_sharpe` | -13.0746 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.9934 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0583 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2967.1 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.1169 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9609 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a158_resi5`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

