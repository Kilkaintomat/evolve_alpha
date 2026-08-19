# Фактор `f3f652d3` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_028`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""Alpha#28 (Kakushadze 2016): scale(((correlation(adv20, low, 5) + ((high + low) / 2)) - close)).

Data: close, high, low, value (adv20).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import SCALE, TS_MEAN, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv20 = TS_MEAN(val, 20)  # средний оборот
    return SCALE(TS_CORR(adv20, lo, 5) + (h + lo) / 2 - c)  # масштабированное отклонение середины диапазона от close
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.8238 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2243 | она же до штрафа за оборот |
| `rank_ic` | +0.0222 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +13.3650 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1942 | RankICIR на окне допуска |
| `sharpe_val` | +0.7373 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3600 | Calmar там же |
| `mdd_val` | +0.4184 | максимальная просадка там же |
| `b2_sharpe` | -4.4281 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7211 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0179 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2419.3 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.2082 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9599 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a101_028`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

