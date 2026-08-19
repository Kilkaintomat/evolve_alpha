# Фактор `1678ed9f` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_rank30`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha158 RANK30: percentile of the current close within its trailing 30 bars. qlib Alpha158DL.get_feature_config() feature; time-series rank of the price level. Data: close."""
from __future__ import annotations

import pandas as pd

from helper import TS_RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    return TS_RANK(c, 30)  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.0311 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.1023 | она же до штрафа за оборот |
| `rank_ic` | -0.0110 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -10.0745 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0080 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1529 | RankICIR на окне допуска |
| `sharpe_val` | +1.7054 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0515 | Calmar там же |
| `mdd_val` | +0.4207 | максимальная просадка там же |
| `b2_sharpe` | -5.6966 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.8306 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0257 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1171.5 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8105 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8206 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a158_rank30`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

