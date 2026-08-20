# Фактор `cab9bfe9` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_rank5`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""Alpha158 RANK5: percentile of the current close within its trailing 5 bars. qlib Alpha158DL.get_feature_config() feature; time-series rank of the price level. Data: close."""
from __future__ import annotations

import pandas as pd

from helper import TS_RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    return TS_RANK(c, 5)  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.3962 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.8948 | она же до штрафа за оборот |
| `rank_ic` | -0.0017 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0435 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1850 | RankICIR на окне допуска |
| `sharpe_val` | +0.7324 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8975 | Calmar там же |
| `mdd_val` | +0.3445 | максимальная просадка там же |
| `b2_sharpe` | +2.2275 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3524 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0358 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +200.5732 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4609 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9997 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a158_rank5`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

