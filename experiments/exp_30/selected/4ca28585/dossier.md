# Фактор `4ca28585` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_051`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""Alpha#51 (Kakushadze 2016): (((((delay(close, 20) - delay(close, 10)) / 10) - ((delay(close, 10) - close) / 10)) < (-1 * 0.05)) ? 1 : ((-1 * 1) * (close - delay(close, 1)))).

Data: close.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import SHIFT


def _ite(cond, a, b):
    """Elementwise ternary cond ? a : b over aligned (begin x secid) frames."""
    return pd.DataFrame(np.where(cond.to_numpy(dtype=bool), a, b),
                        index=cond.index, columns=cond.columns)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    metric = (SHIFT(c, 20) - SHIFT(c, 10)) / 10 - (SHIFT(c, 10) - c) / 10  # кривизна тренда
    return _ite(metric < -0.05, 1.0, -1.0 * (c - SHIFT(c, 1)))  # как #49, порог -0.05
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.1848 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6126 | она же до штрафа за оборот |
| `rank_ic` | +0.0161 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +10.6108 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1440 | RankICIR на окне допуска |
| `sharpe_val` | +0.5977 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2889 | Calmar там же |
| `mdd_val` | +0.3962 | максимальная просадка там же |
| `b2_sharpe` | -5.5236 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7979 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0108 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2319.0 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.2473 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9934 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a101_051`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

