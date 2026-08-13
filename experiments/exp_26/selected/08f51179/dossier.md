# Фактор `08f51179` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_125`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""GTJA #125: Guotai-Junan Alpha191 factor. Data: vw v c."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, DELTA, DECAYLINEAR, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return RANK(DECAYLINEAR(TS_CORR(vw, TS_MEAN(v, 80), 17), 20)) / RANK(DECAYLINEAR(DELTA(c * 0.5 + vw * 0.5, 3), 16))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.4410 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.3126 | она же до штрафа за оборот |
| `rank_ic` | -0.0092 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.9491 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1810 | RankICIR на окне допуска |
| `sharpe_val` | -0.8694 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.1660 | Calmar там же |
| `mdd_val` | +0.4798 | максимальная просадка там же |
| `b2_sharpe` | -2.7992 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2994 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0414 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +51.3488 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9369 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9948 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a191_125`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

