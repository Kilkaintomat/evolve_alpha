# Фактор `0eca6886` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_rank20`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""Alpha158 RANK20: percentile of the current close within its trailing 20 bars. qlib Alpha158DL.get_feature_config() feature; time-series rank of the price level. Data: close."""
from __future__ import annotations

import pandas as pd

from helper import TS_RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    return TS_RANK(c, 20)  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4430 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7422 | она же до штрафа за оборот |
| `rank_ic` | +0.0120 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.6230 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.2370 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2899 | RankICIR на окне допуска |
| `sharpe_val` | +1.5396 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8020 | Calmar там же |
| `mdd_val` | +0.2992 | максимальная просадка там же |
| `b2_sharpe` | +3.6345 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6161 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0656 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +119.6840 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7931 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9980 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | да | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a158_rank20`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

