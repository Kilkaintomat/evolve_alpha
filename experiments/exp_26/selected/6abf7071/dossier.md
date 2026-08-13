# Фактор `6abf7071` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_039`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha#39 (Kakushadze 2016): ((-1 * rank((delta(close, 7) * (1 - rank(decay_linear((volume / adv20), 9)))))) * (1 + rank(sum(returns, 250)))).

Data: close, volume, value (adv20).
Source: arXiv:1601.00991 Appendix A. returns = close.pct_change(). adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, DELTA, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)
    adv20 = TS_MEAN(val, 20)  # средний оборот
    p1 = -1.0 * RANK(DELTA(c, 7) * (1.0 - RANK(DECAYLINEAR(v / adv20, 9))))
    p2 = 1.0 + RANK(TS_SUM(r, 250))
    return p1 * p2  # реверсал 7-дн. импульса с поправкой на объём и годовую доходность
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.8769 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.6130 | она же до штрафа за оборот |
| `rank_ic` | -0.0121 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.9343 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1815 | RankICIR на окне допуска |
| `sharpe_val` | -0.6689 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0775 | Calmar там же |
| `mdd_val` | +0.4697 | максимальная просадка там же |
| `b2_sharpe` | -2.1237 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2506 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0888 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +105.5385 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7784 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9992 | доля вселенной с непустым значением фактора |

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
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a101_039`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

