# Фактор `10bdc9c3` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_048`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""Alpha#48 (Kakushadze 2016): (indneutralize(((correlation(delta(close, 1), delta(delay(close, 1), 1), 250) * delta(close, 1)) / close), IndClass.subindustry) / sum(((delta(close, 1) / delay(close, 1))^2), 250)).

Data: close. IndNeutralize by per-bar MOEX sector (panel column 'sector', FROM-gated via scripts/fetch_sector.py); whole-market fallback where a name has no sector on a bar.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import DELTA, SHIFT, TS_CORR, TS_SUM
from seed_pools.ops import INDNEUTRALIZE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    dc1 = DELTA(c, 1)
    corr = TS_CORR(dc1, DELTA(SHIFT(c, 1), 1), 250)
    num = INDNEUTRALIZE((corr * dc1) / c, sec)
    den = TS_SUM((dc1 / SHIFT(c, 1)) ** 2, 250)
    return num / den
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -6.3227 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9147 | она же до штрафа за оборот |
| `rank_ic` | +0.0191 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +12.7801 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1810 | RankICIR на окне допуска |
| `sharpe_val` | +0.6802 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2922 | Calmar там же |
| `mdd_val` | +0.4527 | максимальная просадка там же |
| `b2_sharpe` | -5.2332 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7455 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0169 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +3295.0 | годовой оборот сигнальной книги |
| `rank_autocorr` | -0.0764 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9899 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a101_048`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

