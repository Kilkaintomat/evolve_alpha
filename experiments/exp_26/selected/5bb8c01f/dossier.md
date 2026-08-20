# Фактор `5bb8c01f` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_047`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha#47 (Kakushadze 2016): ((((rank((1 / close)) * volume) / adv20) * ((high * rank((high - close))) / (sum(high, 5) / 5))) - rank((vwap - delay(vwap, 5)))).

Data: close, high, volume, vwap, value (adv20).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv20 = TS_MEAN(val, 20)  # средний оборот
    part = ((RANK(1.0 / c) * v) / adv20) * ((h * RANK(h - c)) / (TS_SUM(h, 5) / 5))
    return part - RANK(vw - SHIFT(vw, 5))  # дешевизна+объём и позиция к high минус ранг 5-дн. изменения vwap
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.6742 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.4211 | она же до штрафа за оборот |
| `rank_ic` | -0.0075 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.3315 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2430 | RankICIR на окне допуска |
| `sharpe_val` | -0.5532 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0027 | Calmar там же |
| `mdd_val` | +0.4217 | максимальная просадка там же |
| `b2_sharpe` | -2.2910 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2460 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0360 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +101.2374 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7828 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9993 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a101_047`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

