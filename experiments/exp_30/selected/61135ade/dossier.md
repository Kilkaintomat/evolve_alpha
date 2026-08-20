# Фактор `61135ade` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_019`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha#19 (Kakushadze 2016): ((-1 * sign(((close - delay(close, 7)) + delta(close, 7)))) * (1 + rank((1 + sum(returns, 250))))).

Data: close (returns).
Source: arXiv:1601.00991 Appendix A. returns = close.pct_change().
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_SUM, DELTA, SHIFT, SIGN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)
    s = SIGN((c - SHIFT(c, 7)) + DELTA(c, 7))  # знак 7-дн. импульса
    return (-1.0 * s) * (1.0 + RANK(1.0 + TS_SUM(r, 250)))  # знак 7-дн. импульса × ранг годовой доходности
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.4402 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0743 | она же до штрафа за оборот |
| `rank_ic` | +0.0107 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.6849 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0760 | RankICIR на окне допуска |
| `sharpe_val` | +0.1490 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0202 | Calmar там же |
| `mdd_val` | +0.4317 | максимальная просадка там же |
| `b2_sharpe` | -4.6373 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7983 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0148 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1405.8 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6445 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9901 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a101_019`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

