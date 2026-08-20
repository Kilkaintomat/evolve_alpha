# Фактор `56b2b346` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_017`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha#17 (Kakushadze 2016): (((-1 * rank(ts_rank(close, 10))) * rank(delta(delta(close, 1), 1))) * rank(ts_rank((volume / adv20), 5))).

Data: close, volume, value (adv20).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv20 = TS_MEAN(val, 20)  # средний оборот
    p1 = -1.0 * RANK(TS_RANK(c, 10))  # минус позиция close за 10 дней
    p2 = RANK(DELTA(DELTA(c, 1), 1))  # ранг второй разности close
    p3 = RANK(TS_RANK(v / adv20, 5))  # ранг всплеска относительного объёма
    return p1 * p2 * p3  # комбо позиции close, ускорения цены и всплеска объёма
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -5.7759 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -5.0460 | она же до штрафа за оборот |
| `rank_ic` | +0.0000 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.9821 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1319 | RankICIR на окне допуска |
| `sharpe_val` | -0.3443 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0795 | Calmar там же |
| `mdd_val` | +0.4326 | максимальная просадка там же |
| `b2_sharpe` | -2.8166 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2987 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0562 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +291.9587 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.0580 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9991 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a101_017`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

