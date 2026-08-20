# Фактор `90756a0f` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # 1. Microstructure pressure: Close vs VWAP deviation
    # Captured as a percentage to normalize across price levels
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Overnight information: Gap signal
    # Captures significant overnight movements often ignored by intraday VWAP
    gap = (o - prev_c) / (prev_c + 1e-9)

    # 3. Volatility adjustment via Parkinson range (High/Low)
    # Normalized range helps identify if price deviation is noise-driven or structural
    parkinson_vol = (h / (l + 1e-9)).rolling(20).apply(lambda x: np.sqrt((np.log(x)**2).mean()))
    
    # Combine raw components and normalize by volatility to weight against risk
    raw_signal = (pressure + gap) / (parkinson_vol + 1e-9)

    # 4. Smoothing to reduce noise and enhance persistence (40-bar window)
    # Longer lookback significantly reduces turnover and churn penalty
    smoothed = TS_MEAN(raw_signal, 40)

    # 5. Final cross-sectional normalization using ZSCORE
    # ZSCORE provides robust scaling without the aggressive clipping of log-based functions
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.5320 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.4117 | она же до штрафа за оборот |
| `rank_ic` | +0.0178 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.9403 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0346 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2736 | RankICIR на окне допуска |
| `sharpe_val` | +1.3900 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7115 | Calmar там же |
| `mdd_val` | +0.2809 | максимальная просадка там же |
| `b2_sharpe` | +2.7351 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4585 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0817 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +48.1091 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9658 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9957 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`775c3483`; explore=`d75ecbe2`; inspirations=`6788978b`, `1d5052f5`

## Why this mutation
The current mechanism relies on high-turnover microstructure pressure signals that suffer from high regularizer costs. I am introducing a longer-window smoothing (40-day) and a Parkinson range volatility adjustment to dampen noise, which stabilizes the factor ranking and reduces churn.

## Insights used
- strategy_mutation
- turnover_reduction
- mechanism_change

## Concrete changes from the parent
1. **Introduce Parkinson range volatility normalization to the microstructure pressure.** — Dividing the price-VWAP deviation by the Parkinson volatility (ratio of High/Low) normalizes the signal against intraday noise, ensuring that the alpha is derived from meaningful price movement rather than volatility spikes.
2. **Extend smoothing window from 10 to 40 bars using TS_MEAN.** — The current 10-bar window is too reactive, leading to excessive turnover. By increasing the memory to 40 bars, we stabilize the ranking, reduce the turnover regularizer, and improve the signal's persistence.
3. **Replace absolute dampening with ZSCORE-based clipping.** — Replacing aggressive log-dampening with standard ZSCORE normalization makes the signal behavior more predictable across the cross-section, reducing the impact of extreme outliers.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `90756a0f` | 6 | evolved | -2.5320 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `775c3483` | 1 | seed | -0.9596 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/775c3483.py
+++ child/90756a0f.py
@@ -1,13 +1,35 @@
-"""GTJA #112: Guotai-Junan Alpha191 factor. Data: c pc."""
 from __future__ import annotations
-
+import pandas as pd
 import numpy as np
-import pandas as pd
-
-from helper import TS_SUM
-
+from helper import SHIFT, ZSCORE, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    pc = c.shift(1)
-    return (TS_SUM((c - pc).where(c > pc, 0.0), 12) - TS_SUM(np.abs(c - pc).where(c < pc, 0.0), 12)) / (TS_SUM((c - pc).where(c > pc, 0.0), 12) + TS_SUM(np.abs(c - pc).where(c < pc, 0.0), 12)) * 100+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    prev_c = SHIFT(c, 1)
+
+    # 1. Microstructure pressure: Close vs VWAP deviation
+    # Captured as a percentage to normalize across price levels
+    pressure = (c - vwap) / (c + 1e-9)
+
+    # 2. Overnight information: Gap signal
+    # Captures significant overnight movements often ignored by intraday VWAP
+    gap = (o - prev_c) / (prev_c + 1e-9)
+
+    # 3. Volatility adjustment via Parkinson range (High/Low)
+    # Normalized range helps identify if price deviation is noise-driven or structural
+    parkinson_vol = (h / (l + 1e-9)).rolling(20).apply(lambda x: np.sqrt((np.log(x)**2).mean()))
+    
+    # Combine raw components and normalize by volatility to weight against risk
+    raw_signal = (pressure + gap) / (parkinson_vol + 1e-9)
+
+    # 4. Smoothing to reduce noise and enhance persistence (40-bar window)
+    # Longer lookback significantly reduces turnover and churn penalty
+    smoothed = TS_MEAN(raw_signal, 40)
+
+    # 5. Final cross-sectional normalization using ZSCORE
+    # ZSCORE provides robust scaling without the aggressive clipping of log-based functions
+    return ZSCORE(smoothed)
```

