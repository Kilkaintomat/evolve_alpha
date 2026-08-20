# Фактор `e9e7e6b8` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_rsv10`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""Alpha158 RSV10: where the close sits in the 10-bar high-low channel, in [0, 1]. qlib Alpha158DL.get_feature_config() feature; stochastic channel position. Data: high, low, close."""
from __future__ import annotations

import pandas as pd

from helper import TS_MAX, TS_MIN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")    # максимумы дня
    lo = panel["low"].unstack("secid")   # минимумы дня
    c = panel["close"].unstack("secid")   # цены закрытия
    return (c - TS_MIN(lo, 10)) / (TS_MAX(h, 10) - TS_MIN(lo, 10) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.0409 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.7024 | она же до штрафа за оборот |
| `rank_ic` | +0.0051 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.5144 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0018 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2958 | RankICIR на окне допуска |
| `sharpe_val` | +1.0331 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0865 | Calmar там же |
| `mdd_val` | +0.3468 | максимальная просадка там же |
| `b2_sharpe` | +2.7303 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4633 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0707 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +135.4293 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7411 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a158_rsv10`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

