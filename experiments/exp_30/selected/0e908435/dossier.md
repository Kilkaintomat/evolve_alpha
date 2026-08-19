# Фактор `0e908435` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_064`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha#64 (Kakushadze 2016): ((rank(correlation(sum(((open * 0.178404) + (low * (1 - 0.178404))), 12.7054), sum(adv120, 12.7054), 16.6208)) < rank(delta(((((high + low) / 2) * 0.178404) + (vwap * (1 - 0.178404))), 3.69741))) * -1).

Data: open, high, low, vwap, value (adv120).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, DELTA, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv120 = TS_MEAN(val, 120)
    mix1 = o * 0.178404 + lo * (1 - 0.178404)
    lhs = RANK(TS_CORR(TS_SUM(mix1, 12), TS_SUM(adv120, 12), 16))  # окна floor
    mix2 = ((h + lo) / 2) * 0.178404 + vw * (1 - 0.178404)
    rhs = RANK(DELTA(mix2, 3))  # floor(3.697)=3
    return (lhs < rhs).astype(float) * -1.0  # минус булев по корреляции смеси цен с оборотом
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.8715 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8982 | она же до штрафа за оборот |
| `rank_ic` | +0.0090 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6923 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0510 | RankICIR на окне допуска |
| `sharpe_val` | +0.2604 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0710 | Calmar там же |
| `mdd_val` | +0.4781 | максимальная просадка там же |
| `b2_sharpe` | -6.5021 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.8077 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0052 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1107.9 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6514 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Seed factor** (`seed_a101_064`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

