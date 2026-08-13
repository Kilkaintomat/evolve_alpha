# Фактор `91fb311c` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_185`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""GTJA #185: Guotai-Junan Alpha191 factor. Data: o c."""
from __future__ import annotations

import pandas as pd

from helper import RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    return RANK(-1 * (1 - o / c) ** 2)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.1755 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8646 | она же до штрафа за оборот |
| `rank_ic` | +0.0089 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4349 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1326 | RankICIR на окне допуска |
| `sharpe_val` | +0.4411 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6173 | Calmar там же |
| `mdd_val` | +0.3604 | максимальная просадка там же |
| `b2_sharpe` | -0.3088 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0513 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0418 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +275.6414 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.1659 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a191_185`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

