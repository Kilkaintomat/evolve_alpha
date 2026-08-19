# Фактор `f1fe2fc6` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_086`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: —

## Код

```python
"""Alpha#86 (Kakushadze 2016): ((Ts_Rank(correlation(close, sum(adv20, 14.7444), 6.00049), 20.4195) < rank(((open + close) - (vwap + open)))) * -1).

Data: open, close, vwap, value (adv20).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, TS_RANK, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    c = panel["close"].unstack("secid")  # цены закрытия
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv20 = TS_MEAN(val, 20)
    lhs = TS_RANK(TS_CORR(c, TS_SUM(adv20, 14), 6), 20)  # окна floor
    rhs = RANK((o + c) - (vw + o))
    return (lhs < rhs).astype(float) * -1.0  # минус булев: корреляция close/adv vs (close-vwap)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.0661 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4221 | она же до штрафа за оборот |
| `rank_ic` | +0.0142 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +9.5122 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1357 | RankICIR на окне допуска |
| `sharpe_val` | +0.5711 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2520 | Calmar там же |
| `mdd_val` | +0.4068 | максимальная просадка там же |
| `b2_sharpe` | -8.3033 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.8828 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0000 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1795.3 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.3448 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a101_086`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

