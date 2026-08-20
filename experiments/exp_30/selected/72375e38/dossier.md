# Фактор `72375e38` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_038`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""Alpha#38 (Kakushadze 2016): ((-1 * rank(Ts_Rank(close, 10))) * rank((close / open))).

Data: open, close.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    c = panel["close"].unstack("secid")  # цены закрытия
    return (-1.0 * RANK(TS_RANK(c, 10))) * RANK(c / o)  # минус позиция close за 10 дней × ранг внутридневного роста
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.8112 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.8804 | она же до штрафа за оборот |
| `rank_ic` | +0.0388 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +22.3015 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3441 | RankICIR на окне допуска |
| `sharpe_val` | +0.1613 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0196 | Calmar там же |
| `mdd_val` | +0.4630 | максимальная просадка там же |
| `b2_sharpe` | -1.5830 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4355 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0431 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2676.6 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.2488 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9124 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a101_038`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

