# Фактор `3dcac121` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_sumd5`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""Alpha158 SUMD5: gain minus loss over the absolute total move across 5 bars. qlib Alpha158DL.get_feature_config() feature; RSI-style net ratio. Data: close."""
from __future__ import annotations

import pandas as pd

from helper import TS_SUM, SHIFT
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    dc = c - SHIFT(c, 1)                 # дневное приращение close
    return (TS_SUM(GREATER(dc, 0.0), 5) - TS_SUM(GREATER(-dc, 0.0), 5)) / (TS_SUM(dc.abs(), 5) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.0806 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.2675 | она же до штрафа за оборот |
| `rank_ic` | +0.0026 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.8367 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0417 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2252 | RankICIR на окне допуска |
| `sharpe_val` | +1.1646 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3291 | Calmar там же |
| `mdd_val` | +0.3175 | максимальная просадка там же |
| `b2_sharpe` | +2.5952 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4417 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0599 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +139.2312 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7441 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a158_sumd5`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

