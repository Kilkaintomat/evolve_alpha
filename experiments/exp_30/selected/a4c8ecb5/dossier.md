# Фактор `a4c8ecb5` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_018`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""Alpha#18 (Kakushadze 2016): (-1 * rank(((stddev(abs((close - open)), 5) + (close - open)) + correlation(close, open, 10)))).

Data: open, close.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_STD, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    c = panel["close"].unstack("secid")  # цены закрытия
    diff = c - o  # тело свечи
    return -1.0 * RANK(TS_STD(np.abs(diff), 5) + diff + TS_CORR(c, o, 10))  # минус ранг волатильности тела свечи и корреляции close/open
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.3904 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4643 | она же до штрафа за оборот |
| `rank_ic` | +0.0146 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +9.7039 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1383 | RankICIR на окне допуска |
| `sharpe_val` | +0.4784 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2086 | Calmar там же |
| `mdd_val` | +0.4082 | максимальная просадка там же |
| `b2_sharpe` | -5.6933 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.8027 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0301 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2341.9 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.2501 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a101_018`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

