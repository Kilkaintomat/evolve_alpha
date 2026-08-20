# Фактор `ac2d905b` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_135`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""GTJA #135: Guotai-Junan Alpha191 factor. Data: c."""
from __future__ import annotations

import pandas as pd

from helper import SHIFT
from seed_pools.ops import SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    return SMA_CN(SHIFT(c / SHIFT(c, 20), 1), 20, 1)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7704 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8122 | она же до штрафа за оборот |
| `rank_ic` | +0.0244 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2172 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0308 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1581 | RankICIR на окне допуска |
| `sharpe_val` | +1.1602 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5558 | Calmar там же |
| `mdd_val` | +0.2839 | максимальная просадка там же |
| `b2_sharpe` | +2.3418 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4880 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0806 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +16.7135 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9960 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Seed factor** (`seed_a191_135`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

