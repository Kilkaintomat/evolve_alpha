# Фактор `2d455f54` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_MAX, TS_MIN, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and return data from panel
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Normalize price using 21-day trading month window for consistency
    hl_range = TS_MAX(h, 21) - TS_MIN(lo, 21)
    oscillator = (c - TS_MIN(lo, 21)) / (hl_range + 1e-8)

    # Microstructure component: overnight gap standardized
    gap = (c - o) / (o + 1e-8)
    
    # Liquidity component: rank-normalized volume ratio to mitigate outliers
    v_ratio = RANK(v / v.rolling(21, min_periods=10).mean())
    
    # Multi-factor synthetic: combine oscillator, gap, and liquidity intensity
    signal = (oscillator + gap) * v_ratio

    # Volatility normalization: adjust for risk using 21-day trailing standard deviation
    vol = TS_STD(ret, 21)
    scaled_signal = signal / (vol + 1e-8)

    # Apply EMA smoothing to cross-sectional ranks rather than raw signal
    # This reduces churn while preserving the ranking order
    smoothed_ranks = RANK(scaled_signal).ewm(span=5, adjust=False).mean()

    return smoothed_ranks
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.5715 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.7505 | она же до штрафа за оборот |
| `rank_ic` | +0.0200 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.0072 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0041 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2759 | RankICIR на окне допуска |
| `sharpe_val` | +1.2271 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4401 | Calmar там же |
| `mdd_val` | +0.2758 | максимальная просадка там же |
| `b2_sharpe` | +0.9318 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1459 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1160 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +71.5956 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9448 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`4a47e48d`; explore=`fcc75cf5`; inspirations=`78d5b328`, `c78d2b6c`

## Why this mutation
Refined the successful multi-component mechanism by synchronizing window lookbacks to a 21-day trading month and introducing an EMA-based rank-smoothing to lower excessive turnover. These adjustments improve the stability of the signal while maintaining the robust price-volume interplay identified in the parent.

## Insights used
- The signal has high persistence (autocorr 0.972) but high turnover (43.4). The EMA(10) is too slow for the fast components, creating a mismatch. Reduce EMA window or use a faster decay.
- The oscillator uses a 30-day window, while volatility uses 20 days. These disjoint lookbacks likely create noise in the denominator. Synchronize window parameters to 21 or 22 (trading month).

## Concrete changes from the parent
1. **Synchronized window parameters to a 21-day trading month and applied an exponential decay smoothing to ranks.** — Aligning windows reduces noise from disjoint lookbacks, while smoothing ranks limits daily churn, directly addressing the high turnover and low-churn constraint.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2d455f54` | 4 | evolved | +1.5715 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `4a47e48d` | 1 | seed | +0.7846 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4a47e48d.py
+++ child/2d455f54.py
@@ -1,14 +1,36 @@
-"""GTJA #78: Guotai-Junan Alpha191 factor. Data: h l c."""
 from __future__ import annotations
-
+import pandas as pd
 import numpy as np
-import pandas as pd
-
-from helper import TS_MEAN
-
+from helper import EMA, TS_MAX, TS_MIN, TS_STD, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    return ((h + l + c) / 3 - TS_MEAN((h + l + c) / 3, 12)) / (0.015 * TS_MEAN(np.abs(c - TS_MEAN((h + l + c) / 3, 12)), 12))+    # Extract pricing, volume, and return data from panel
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+
+    # Normalize price using 21-day trading month window for consistency
+    hl_range = TS_MAX(h, 21) - TS_MIN(lo, 21)
+    oscillator = (c - TS_MIN(lo, 21)) / (hl_range + 1e-8)
+
+    # Microstructure component: overnight gap standardized
+    gap = (c - o) / (o + 1e-8)
+    
+    # Liquidity component: rank-normalized volume ratio to mitigate outliers
+    v_ratio = RANK(v / v.rolling(21, min_periods=10).mean())
+    
+    # Multi-factor synthetic: combine oscillator, gap, and liquidity intensity
+    signal = (oscillator + gap) * v_ratio
+
+    # Volatility normalization: adjust for risk using 21-day trailing standard deviation
+    vol = TS_STD(ret, 21)
+    scaled_signal = signal / (vol + 1e-8)
+
+    # Apply EMA smoothing to cross-sectional ranks rather than raw signal
+    # This reduces churn while preserving the ranking order
+    smoothed_ranks = RANK(scaled_signal).ewm(span=5, adjust=False).mean()
+
+    return smoothed_ranks
```

