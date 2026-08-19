# Фактор `2a4e18f0` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_010`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""Alpha#10 (Kakushadze 2016): rank(((0 < ts_min(delta(close, 1), 4)) ? delta(close, 1) : ((ts_max(delta(close, 1), 4) < 0) ? delta(close, 1) : (-1 * delta(close, 1))))).

Data: close.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_MAX, TS_MIN, DELTA


def _ite(cond, a, b):
    """Elementwise ternary cond ? a : b over aligned (begin x secid) frames."""
    return pd.DataFrame(np.where(cond.to_numpy(dtype=bool), a, b),
                        index=cond.index, columns=cond.columns)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    d1 = DELTA(c, 1)  # дневное изменение close
    inner = _ite(TS_MAX(d1, 4) < 0, d1, -1.0 * d1)  # тренд при 4-дн. max<0, иначе реверсал
    return RANK(_ite(0 < TS_MIN(d1, 4), d1, inner))  # ранг условного momentum/реверсала (окно 4)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -5.4579 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3229 | она же до штрафа за оборот |
| `rank_ic` | +0.0232 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +15.4186 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2146 | RankICIR на окне допуска |
| `sharpe_val` | +0.9107 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5204 | Calmar там же |
| `mdd_val` | +0.3666 | максимальная просадка там же |
| `b2_sharpe` | -4.0814 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.6931 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0252 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +3112.3 | годовой оборот сигнальной книги |
| `rank_autocorr` | -0.0534 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9902 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a101_010`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

