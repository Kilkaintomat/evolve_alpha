# Фактор `624092d4` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_031`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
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
| `fitness` | -2.1680 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0601 | она же до штрафа за оборот |
| `rank_ic` | +0.0106 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.5212 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1018 | RankICIR на окне допуска |
| `sharpe_val` | -0.0277 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0602 | Calmar там же |
| `mdd_val` | +0.4712 | максимальная просадка там же |
| `b2_sharpe` | -5.3883 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7301 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0196 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1291.2 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7483 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8574 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a101_031`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

