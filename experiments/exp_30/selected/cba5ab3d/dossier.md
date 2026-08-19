# Фактор `cba5ab3d` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_056`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""Alpha#56 (Kakushadze 2016): (0 - (1 * (rank((sum(returns, 10) / sum(sum(returns, 2), 3))) * rank((returns * cap))))).

Data: close, cap. cap = close * as-of shares outstanding (panel column 'cap').
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_SUM


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    cap = panel["cap"].unstack("secid")
    r = c.pct_change(fill_method=None)
    t1 = RANK(TS_SUM(r, 10) / TS_SUM(TS_SUM(r, 2), 3))
    t2 = RANK(r * cap)
    return -1.0 * (t1 * t2)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -5.1445 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2689 | она же до штрафа за оборот |
| `rank_ic` | +0.0227 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +13.0482 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1865 | RankICIR на окне допуска |
| `sharpe_val` | +0.1640 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0351 | Calmar там же |
| `mdd_val` | +0.3737 | максимальная просадка там же |
| `b2_sharpe` | -6.5659 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.8030 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0250 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2965.4 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.1066 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9706 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a101_056`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

