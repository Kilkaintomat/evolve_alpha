# Фактор `63e22b1f` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_028`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""GTJA #28: Guotai-Junan Alpha191 factor. Data: c l h."""
from __future__ import annotations

import pandas as pd

from helper import TS_MAX, TS_MIN
from seed_pools.ops import SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    return 3 * SMA_CN((c - TS_MIN(l, 9)) / (TS_MAX(h, 9) - TS_MIN(l, 9)) * 100, 3, 1) - 2 * SMA_CN(SMA_CN((c - TS_MIN(l, 9)) / (TS_MAX(h, 9) - TS_MIN(l, 9)) * 100, 3, 1), 3, 1)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.0939 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.3435 | она же до штрафа за оборот |
| `rank_ic` | +0.0051 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.2210 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0114 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2818 | RankICIR на окне допуска |
| `sharpe_val` | +0.8955 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9420 | Calmar там же |
| `mdd_val` | +0.3636 | максимальная просадка там же |
| `b2_sharpe` | +2.9701 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4552 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0315 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +99.8147 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8628 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Seed factor** (`seed_a191_028`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

