# Фактор `d59bed17` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_006`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""GTJA #6: Guotai-Junan Alpha191 factor. Data: o h."""
from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, SIGN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    return -1 * RANK(SIGN(DELTA(o * 0.85 + h * 0.15, 4)))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.3365 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.9371 | она же до штрафа за оборот |
| `rank_ic` | -0.0085 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.3936 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2482 | RankICIR на окне допуска |
| `sharpe_val` | +0.0917 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3400 | Calmar там же |
| `mdd_val` | +0.4049 | максимальная просадка там же |
| `b2_sharpe` | -1.4485 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1704 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0807 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +159.7362 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4932 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9995 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a191_006`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

