# Фактор `4cdfa66b` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_060`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""Alpha#60 (Kakushadze 2016): (0 - (1 * ((2 * scale(rank(((((close - low) - (high - close)) / (high - low)) * volume)))) - scale(rank(ts_argmax(close, 10)))))).

Data: close, high, low, volume.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, SCALE, TS_ARGMAX


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    rng = (h - lo).replace(0.0, np.nan)  # дневной диапазон (защита от 0)
    x = (((c - lo) - (h - c)) / rng) * v
    part = 2.0 * SCALE(RANK(x)) - SCALE(RANK(10 - TS_ARGMAX(c, 10)))  # WorldQuant ts_argmax = индекс 10-дн. максимума от старшего бара
    return 0.0 - part  # минус баланс денежного потока против свежести 10-дн. максимума
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.1562 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9772 | она же до штрафа за оборот |
| `rank_ic` | +0.0298 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +19.5439 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2925 | RankICIR на окне допуска |
| `sharpe_val` | +0.9547 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5117 | Calmar там же |
| `mdd_val` | +0.4113 | максимальная просадка там же |
| `b2_sharpe` | -2.8255 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.5587 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0030 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2853.3 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.0671 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9221 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a101_060`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

