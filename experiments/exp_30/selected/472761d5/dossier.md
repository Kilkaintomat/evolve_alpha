# Фактор `472761d5` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_qtld10`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""Alpha158 QTLD10: 20th percentile of close over 10 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; lower quantile band of the price. Data: close."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import QUANTILE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    return QUANTILE(c, 10, 0.2) / c  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.6122 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0464 | она же до штрафа за оборот |
| `rank_ic` | +0.0305 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +17.5441 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2682 | RankICIR на окне допуска |
| `sharpe_val` | +0.0442 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0378 | Calmar там же |
| `mdd_val` | +0.4682 | максимальная просадка там же |
| `b2_sharpe` | -2.5200 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.6316 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0291 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1463.4 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7393 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Seed factor** (`seed_a158_qtld10`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

