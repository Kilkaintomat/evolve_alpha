# Фактор `29a95891` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_054`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""Alpha#54 (Kakushadze 2016): ((-1 * ((low - close) * (open^5))) / ((low - high) * (close^5))).

Data: open, close, high, low.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import numpy as np
import pandas as pd



def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    num = -1.0 * ((lo - c) * (o ** 5))
    den = (lo - h) * (c ** 5)
    return num / den.replace(0.0, np.nan)  # степенное отношение положения close/open в диапазоне
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.7079 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0263 | она же до штрафа за оборот |
| `rank_ic` | +0.0303 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +20.1216 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3210 | RankICIR на окне допуска |
| `sharpe_val` | +0.4643 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1752 | Calmar там же |
| `mdd_val` | +0.4635 | максимальная просадка там же |
| `b2_sharpe` | -4.1821 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.6571 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0204 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +3093.7 | годовой оборот сигнальной книги |
| `rank_autocorr` | -0.0128 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Seed factor** (`seed_a101_054`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

