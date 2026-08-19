# Фактор `a1e8f0b6` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_053`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""Alpha#53 (Kakushadze 2016): (-1 * delta((((close - low) - (high - close)) / (close - low)), 9)).

Data: close, high, low.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    x = ((c - lo) - (h - c)) / (c - lo).replace(0.0, np.nan)  # позиция close в диапазоне (защита от 0)
    return -1.0 * DELTA(x, 9)  # минус 9-дн. изменение позиции close в дневном диапазоне
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.4730 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0690 | она же до штрафа за оборот |
| `rank_ic` | +0.0307 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +16.3511 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2682 | RankICIR на окне допуска |
| `sharpe_val` | +0.4635 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1867 | Calmar там же |
| `mdd_val` | +0.4252 | максимальная просадка там же |
| `b2_sharpe` | -5.2911 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7484 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0004 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +3016.8 | годовой оборот сигнальной книги |
| `rank_autocorr` | -0.0278 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7523 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a101_053`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

