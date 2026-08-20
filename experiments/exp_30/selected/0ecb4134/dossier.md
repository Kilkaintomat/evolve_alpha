# Фактор `0ecb4134` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_034`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""Alpha#34 (Kakushadze 2016): rank(((1 - rank((stddev(returns, 2) / stddev(returns, 5)))) + (1 - rank(delta(close, 1))))).

Data: close (returns).
Source: arXiv:1601.00991 Appendix A. returns = close.pct_change().
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_STD, DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)
    ratio = TS_STD(r, 2) / TS_STD(r, 5).replace(0.0, np.nan)  # коротко/долгая волатильность
    return RANK((1.0 - RANK(ratio)) + (1.0 - RANK(DELTA(c, 1))))  # ранг сочетания стабильности волатильности и реверсала
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -5.7008 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2307 | она же до штрафа за оборот |
| `rank_ic` | +0.0223 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +14.7983 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2108 | RankICIR на окне допуска |
| `sharpe_val` | +0.7256 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3548 | Calmar там же |
| `mdd_val` | +0.4068 | максимальная просадка там же |
| `b2_sharpe` | -4.7564 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7286 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0223 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +3172.6 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.0482 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9803 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a101_034`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

