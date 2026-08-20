# Фактор `f3528711` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_sumn10`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: —

## Код

```python
"""Alpha158 SUMN10: total loss over the absolute total move across 10 bars. qlib Alpha158DL.get_feature_config() feature; RSI-style down ratio. Data: close."""
from __future__ import annotations

import pandas as pd

from helper import TS_SUM, SHIFT
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    dc = c - SHIFT(c, 1)                 # дневное приращение close
    return TS_SUM(GREATER(-dc, 0.0), 10) / (TS_SUM(dc.abs(), 10) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.8082 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.1169 | она же до штрафа за оборот |
| `rank_ic` | +0.0012 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.5274 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1241 | RankICIR на окне допуска |
| `sharpe_val` | -0.6179 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.2814 | Calmar там же |
| `mdd_val` | +0.5580 | максимальная просадка там же |
| `b2_sharpe` | -5.0523 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.8243 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0264 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1170.0 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8388 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a158_sumn10`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

