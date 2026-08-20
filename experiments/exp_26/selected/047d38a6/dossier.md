# Фактор `047d38a6` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_055`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""GTJA #55: Guotai-Junan Alpha191 factor. Data: c o h l pc."""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import TS_SUM, SHIFT
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    pc = c.shift(1)
    return TS_SUM(16 * (c - pc + (c - o) / 2 + pc - SHIFT(o, 1)) / (np.abs(h - SHIFT(l, 1)) + np.abs(pc - SHIFT(o, 1)) / 4).where(~((np.abs(l - pc) > np.abs(h - SHIFT(l, 1))) & (np.abs(l - pc) > np.abs(h - pc))), np.abs(l - pc) + np.abs(h - pc) / 2 + np.abs(pc - SHIFT(o, 1)) / 4).where(~((np.abs(h - pc) > np.abs(l - pc)) & (np.abs(h - pc) > np.abs(h - SHIFT(l, 1)))), np.abs(h - pc) + np.abs(l - pc) / 2 + np.abs(pc - SHIFT(o, 1)) / 4) * GREATER(np.abs(h - pc), np.abs(l - pc)), 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.2827 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4019 | она же до штрафа за оборот |
| `rank_ic` | +0.0092 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0186 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1421 | RankICIR на окне допуска |
| `sharpe_val` | +0.3822 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6700 | Calmar там же |
| `mdd_val` | +0.3106 | максимальная просадка там же |
| `b2_sharpe` | +1.0818 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1447 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0750 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +47.6840 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9298 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Seed factor** (`seed_a191_055`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

