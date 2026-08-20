# Фактор `270ace6e` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_021`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha#21 (Kakushadze 2016): ((((sum(close, 8) / 8) + stddev(close, 8)) < (sum(close, 2) / 2)) ? (-1 * 1) : (((sum(close, 2) / 2) < ((sum(close, 8) / 8) - stddev(close, 8))) ? 1 : (((1 < (volume / adv20)) || ((volume / adv20) == 1)) ? 1 : (-1 * 1)))).

Data: close, volume, value (adv20).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import TS_MEAN, TS_STD, TS_SUM


def _ite(cond, a, b):
    """Elementwise ternary cond ? a : b over aligned (begin x secid) frames."""
    return pd.DataFrame(np.where(cond.to_numpy(dtype=bool), a, b),
                        index=cond.index, columns=cond.columns)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv20 = TS_MEAN(val, 20)  # средний оборот
    ma8 = TS_SUM(c, 8) / 8  # 8-дн. среднее close
    sd8 = TS_STD(c, 8)  # 8-дн. волатильность close
    ma2 = TS_SUM(c, 2) / 2  # 2-дн. среднее close
    vr = v / adv20  # относительный объём
    c1 = (ma8 + sd8) < ma2  # верх канала пробит вверх
    c2 = ma2 < (ma8 - sd8)  # низ канала пробит вниз
    c3 = (1.0 < vr) | (vr == 1)  # объём не ниже среднего
    inner2 = _ite(c3, 1.0, -1.0)
    inner1 = _ite(c2, 1.0, inner2)
    return _ite(c1, -1.0, inner1)  # контртрендовый сигнал по каналу среднее±σ и всплеску объёма
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.4429 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.1227 | она же до штрафа за оборот |
| `rank_ic` | -0.0083 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.4826 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2021 | RankICIR на окне допуска |
| `sharpe_val` | -0.0127 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3096 | Calmar там же |
| `mdd_val` | +0.3650 | максимальная просадка там же |
| `b2_sharpe` | -3.0888 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3109 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0240 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +128.0599 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5824 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a101_021`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

