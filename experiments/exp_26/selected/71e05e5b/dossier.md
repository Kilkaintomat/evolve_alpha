# Фактор `71e05e5b` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_klow`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha158 KLOW: lower shadow, the lesser of open and close minus low over open. qlib Alpha158DL.get_feature_config() feature; length of the lower wick below the body. Data: open, low, close."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import LESS


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")    # цены открытия
    lo = panel["low"].unstack("secid")   # минимумы дня
    c = panel["close"].unstack("secid")   # цены закрытия
    return (LESS(o, c) - lo) / o  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.8492 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.1525 | она же до штрафа за оборот |
| `rank_ic` | -0.0136 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.0432 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1813 | RankICIR на окне допуска |
| `sharpe_val` | -0.4085 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0046 | Calmar там же |
| `mdd_val` | +0.5089 | максимальная просадка там же |
| `b2_sharpe` | -0.6918 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0988 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0670 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +278.6912 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.1368 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a158_klow`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

