# Фактор `b80ca5cb` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_rank10`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha158 RANK10: percentile of the current close within its trailing 10 bars. qlib Alpha158DL.get_feature_config() feature; time-series rank of the price level. Data: close."""
from __future__ import annotations

import pandas as pd

from helper import TS_RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    return TS_RANK(c, 10)  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -7.0562 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.5738 | она же до штрафа за оборот |
| `rank_ic` | -0.0257 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -14.7058 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2246 | RankICIR на окне допуска |
| `sharpe_val` | +0.7088 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3054 | Calmar там же |
| `mdd_val` | +0.4652 | максимальная просадка там же |
| `b2_sharpe` | -9.6600 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.9394 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0130 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1793.0 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6071 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9124 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a158_rank10`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

