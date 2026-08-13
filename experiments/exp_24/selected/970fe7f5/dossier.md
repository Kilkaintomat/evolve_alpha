# Фактор `970fe7f5` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_imin10`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha158 IMIN10: position of the lowest low inside the 10-bar window over 10. qlib Alpha158DL.get_feature_config() feature; Aroon-style recency of the low. Data: low."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import IMIN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    lo = panel["low"].unstack("secid")   # минимумы дня
    return IMIN(lo, 10) / 10  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.3315 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.0304 | она же до штрафа за оборот |
| `rank_ic` | -0.0103 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.9214 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1281 | RankICIR на окне допуска |
| `sharpe_val` | -0.4152 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0393 | Calmar там же |
| `mdd_val` | +0.4264 | максимальная просадка там же |
| `b2_sharpe` | -2.0342 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2316 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0477 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +120.4429 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7166 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Seed factor** (`seed_a158_imin10`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

