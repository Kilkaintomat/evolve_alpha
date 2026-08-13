# Фактор `237fcc5c` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_rsv60`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""Alpha158 RSV60: where the close sits in the 60-bar high-low channel, in [0, 1]. qlib Alpha158DL.get_feature_config() feature; stochastic channel position. Data: high, low, close."""
from __future__ import annotations

import pandas as pd

from helper import TS_MAX, TS_MIN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")    # максимумы дня
    lo = panel["low"].unstack("secid")   # минимумы дня
    c = panel["close"].unstack("secid")   # цены закрытия
    return (c - TS_MIN(lo, 60)) / (TS_MAX(h, 60) - TS_MIN(lo, 60) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9755 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1303 | она же до штрафа за оборот |
| `rank_ic` | +0.0184 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.1549 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0159 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3595 | RankICIR на окне допуска |
| `sharpe_val` | +1.7189 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.2667 | Calmar там же |
| `mdd_val` | +0.2530 | максимальная просадка там же |
| `b2_sharpe` | +3.5473 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6979 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0803 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +61.8966 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9296 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a158_rsv60`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

