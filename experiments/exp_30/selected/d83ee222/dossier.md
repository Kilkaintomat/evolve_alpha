# Фактор `d83ee222` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_007`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha#7 (Kakushadze 2016): ((adv20 < volume) ? ((-1 * ts_rank(abs(delta(close, 7)), 60)) * sign(delta(close, 7))) : (-1 * 1)).

Data: close, volume, value (adv20).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import TS_MEAN, TS_RANK, DELTA, SIGN


def _ite(cond, a, b):
    """Elementwise ternary cond ? a : b over aligned (begin x secid) frames."""
    return pd.DataFrame(np.where(cond.to_numpy(dtype=bool), a, b),
                        index=cond.index, columns=cond.columns)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv20 = TS_MEAN(val, 20)  # средний рублёвый оборот за 20 дней (adv20)
    tval = (-1.0 * TS_RANK(np.abs(DELTA(c, 7)), 60)) * SIGN(DELTA(c, 7))  # ветка при adv20<volume
    return _ite(adv20 < v, tval, -1.0)  # по знаку 7-дн. изменения close при высоком обороте, иначе -1
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.6711 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.7532 | она же до штрафа за оборот |
| `rank_ic` | -0.0075 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.8532 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.0527 | RankICIR на окне допуска |
| `sharpe_val` | +0.8215 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4577 | Calmar там же |
| `mdd_val` | +0.3694 | максимальная просадка там же |
| `b2_sharpe` | -4.6086 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7114 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0534 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +767.1583 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8788 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9770 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a101_007`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

