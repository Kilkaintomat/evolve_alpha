# Фактор `2b547bd7` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_031`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha#31 (Kakushadze 2016): ((rank(rank(rank(decay_linear((-1 * rank(rank(delta(close, 10)))), 10)))) + rank((-1 * delta(close, 3)))) + sign(scale(correlation(adv20, low, 12)))).

Data: close, low, value (adv20).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, SCALE, TS_MEAN, DELTA, DECAYLINEAR, TS_CORR, SIGN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv20 = TS_MEAN(val, 20)  # средний оборот
    p1 = RANK(RANK(RANK(DECAYLINEAR(-1.0 * RANK(RANK(DELTA(c, 10))), 10))))  # сглаженный 10-дн. реверсал
    p2 = RANK(-1.0 * DELTA(c, 3))  # короткий реверсал
    p3 = SIGN(SCALE(TS_CORR(adv20, lo, 12)))  # знак связи оборота и low
    return p1 + p2 + p3  # сумма сглаженного реверсала, короткого реверсала и знака корреляции
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.0875 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.1949 | она же до штрафа за оборот |
| `rank_ic` | -0.0018 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.6990 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2125 | RankICIR на окне допуска |
| `sharpe_val` | -0.2882 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0837 | Calmar там же |
| `mdd_val` | +0.4643 | максимальная просадка там же |
| `b2_sharpe` | -1.9678 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2251 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0781 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +112.9616 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7725 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9979 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a101_031`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

