# Фактор `7ffe6d6f` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a101_012`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha#12 (Kakushadze 2016): (sign(delta(volume, 1)) * (-1 * delta(close, 1))).

Data: close, volume.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import DELTA, SIGN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    return SIGN(DELTA(v, 1)) * (-1.0 * DELTA(c, 1))  # реверсал цены, включаемый знаком изменения объёма
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -7.5403 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.3580 | она же до штрафа за оборот |
| `rank_ic` | -0.0036 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.6810 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.0636 | RankICIR на окне допуска |
| `sharpe_val` | -0.3052 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.1704 | Calmar там же |
| `mdd_val` | +0.4966 | максимальная просадка там же |
| `b2_sharpe` | -9.9688 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.9374 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0143 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2872.9 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.0274 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Seed factor** (`seed_a101_012`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

