# Фактор `5d94029f` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_corr10`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha158 CORR10: correlation of close with log volume over 10 bars. qlib Alpha158DL.get_feature_config() feature; price-volume co-movement. Data: close, volume."""
from __future__ import annotations

import pandas as pd

from helper import TS_CORR, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    return TS_CORR(c, LOG(v + 1), 10)  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.9578 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8801 | она же до штрафа за оборот |
| `rank_ic` | +0.0088 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.5871 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0133 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0336 | RankICIR на окне допуска |
| `sharpe_val` | +1.7962 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0883 | Calmar там же |
| `mdd_val` | +0.4362 | максимальная просадка там же |
| `b2_sharpe` | -2.0834 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4708 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0125 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1135.2 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8078 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Seed factor** (`seed_a158_corr10`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

