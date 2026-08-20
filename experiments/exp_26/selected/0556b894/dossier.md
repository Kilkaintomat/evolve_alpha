# Фактор `0556b894` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_010`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""GTJA #10: Guotai-Junan Alpha191 factor. Data: c ret."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_STD, TS_MAX


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    ret = c.pct_change(fill_method=None)
    return RANK(TS_MAX((c.where(ret >= 0, TS_STD(ret, 20))) ** 2, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.0223 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.0327 | она же до штрафа за оборот |
| `rank_ic` | +0.0153 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8138 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1321 | RankICIR на окне допуска |
| `sharpe_val` | +0.3377 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5509 | Calmar там же |
| `mdd_val` | +0.3608 | максимальная просадка там же |
| `b2_sharpe` | +0.5483 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0651 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0037 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +22.0185 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9388 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a191_010`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

