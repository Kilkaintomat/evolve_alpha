# Фактор `79d6caf7` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_imxd60`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""Alpha158 IMXD60: signed gap between the high and low positions in the 60-bar window over 60. qlib Alpha158DL.get_feature_config() feature; Aroon oscillator proxy. Data: high, low."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import IMAX, IMIN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")    # максимумы дня
    lo = panel["low"].unstack("secid")   # минимумы дня
    return (IMAX(h, 60) - IMIN(lo, 60)) / 60  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -5.1820 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -5.1074 | она же до штрафа за оборот |
| `rank_ic` | +0.0189 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4345 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0188 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2226 | RankICIR на окне допуска |
| `sharpe_val` | +1.2300 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6528 | Calmar там же |
| `mdd_val` | +0.2640 | максимальная просадка там же |
| `b2_sharpe` | +1.6470 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2545 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0893 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +29.8401 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9503 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a158_imxd60`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

