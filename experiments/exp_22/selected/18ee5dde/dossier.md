# Фактор `18ee5dde` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_qtlu30`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha158 QTLU30: 80th percentile of close over 30 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; upper quantile band of the price. Data: close."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import QUANTILE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    return QUANTILE(c, 30, 0.8) / c  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.9512 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.7721 | она же до штрафа за оборот |
| `rank_ic` | -0.0177 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.8455 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2734 | RankICIR на окне допуска |
| `sharpe_val` | -0.8193 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.1994 | Calmar там же |
| `mdd_val` | +0.5481 | максимальная просадка там же |
| `b2_sharpe` | -3.7141 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4801 | накопленная доходность B2 |
| `b2_realized_beta` | +0.1280 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +71.6285 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9319 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Seed factor** (`seed_a158_qtlu30`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

