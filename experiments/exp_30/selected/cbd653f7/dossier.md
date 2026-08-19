# Фактор `cbd653f7` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_cntd60`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha158 CNTD60: up-day share minus down-day share over 60 bars. qlib Alpha158DL.get_feature_config() feature; net directional count. Data: close."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    up = (c > SHIFT(c, 1)).astype(float)  # дни роста
    dn = (c < SHIFT(c, 1)).astype(float)  # дни падения
    return TS_MEAN(up, 60) - TS_MEAN(dn, 60)  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.5941 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7289 | она же до штрафа за оборот |
| `rank_ic` | +0.0073 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0987 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0011 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0411 | RankICIR на окне допуска |
| `sharpe_val` | +1.3434 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8496 | Calmar там же |
| `mdd_val` | +0.3744 | максимальная просадка там же |
| `b2_sharpe` | -1.7852 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4199 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0124 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +529.2133 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9752 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a158_cntd60`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

