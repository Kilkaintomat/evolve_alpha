# Фактор `d9a733fc` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_052`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha#52 (Kakushadze 2016): ((((-1 * ts_min(low, 5)) + delay(ts_min(low, 5), 5)) * rank(((sum(returns, 240) - sum(returns, 20)) / 220))) * ts_rank(volume, 5)).

Data: close, low, volume (returns).
Source: arXiv:1601.00991 Appendix A. returns = close.pct_change().
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MIN, TS_SUM, TS_RANK, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)
    tmin = TS_MIN(lo, 5)  # 5-дн. минимум low
    p1 = (-1.0 * tmin) + SHIFT(tmin, 5)
    p2 = RANK((TS_SUM(r, 240) - TS_SUM(r, 20)) / 220)
    return p1 * p2 * TS_RANK(v, 5)  # сдвиг 5-дн. минимума × среднесрочная доходность × всплеск объёма
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -5.1637 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.9308 | она же до штрафа за оборот |
| `rank_ic` | -0.0077 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.0816 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1432 | RankICIR на окне допуска |
| `sharpe_val` | -0.3823 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0845 | Calmar там же |
| `mdd_val` | +0.3468 | максимальная просадка там же |
| `b2_sharpe` | -1.3493 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1613 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0724 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +93.1710 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7899 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9996 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a101_052`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

