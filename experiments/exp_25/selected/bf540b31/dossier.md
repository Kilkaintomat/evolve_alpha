# Фактор `bf540b31` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, ZSCORE, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to compute microstructure-based signals
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. VWAP Price Pressure: measure how much the close price deviates from the average execution price.
    # Persistent deviations often indicate liquidity imbalances.
    vwap_pressure = (close / vwap) - 1.0
    
    # 2. Smooth the signal to filter out microstructure noise and improve persistence.
    # Using a 60-bar window (approx 3 months of trading) to capture more stable anomaly regimes.
    smoothed_pressure = EMA(vwap_pressure, 60)
    
    # 3. Apply a decay linear filter to further stabilize the ranking and reduce turnover.
    # This forces the signal to have a longer memory, lowering the annual churn rate.
    final_factor = DECAYLINEAR(smoothed_pressure, 60)
    
    # 4. Normalize across the cross-section to ensure robust ranking for the long-only book.
    # ZSCORE transforms the signal into a relative ranking space per bar.
    return ZSCORE(final_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.4205 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.3998 | она же до штрафа за оборот |
| `rank_ic` | +0.0217 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4569 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2001 | RankICIR на окне допуска |
| `sharpe_val` | +0.4348 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6202 | Calmar там же |
| `mdd_val` | +0.3613 | максимальная просадка там же |
| `b2_sharpe` | +0.1145 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0129 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0701 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +8.2833 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9989 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3e304395`; explore=`d7390f6d`; inspirations=`3f7be14a`, `2f11b1b9`

## Why this mutation
This model abandons the high-churn volume-ratio approach of the inspiration in favor of a microstructure-based 'VWAP Pressure' signal. By calculating the deviation of closing prices from the volume-weighted average price (VWAP) and smoothing it with a long-horizon EMA, we capture persistent liquidity leakage while reducing turnover through path-quality-aware regularization.

## Insights used
- The volume RSI logic is a style clone of momentum/reversal. Introduce microstructure data like vwap-to-close deviation or Corwin-Schultz spread to capture genuine liquidity-driven anomalies.
- Signal turnover (54.3) is too high for the current logic, leading to a significant turnover penalty (0.136). Increase EMA window or apply stronger smoothing to force a lower-churn ranking (autocorr target > 0.9).
- Introducing a DECAYLINEAR or EMA on the final factor output will slow the ranking, reducing turnover and potentially improving the Martin ratio.

## Concrete changes from the parent
1. **Implemented 'VWAP Price Pressure' as the primary signal: (Close/VWAP - 1) smoothed over a 60-bar window.** — VWAP pressure captures microstructure-level liquidity imbalances that are distinct from standard momentum, reducing our style correlation with saturated factors.
2. **Applied stronger temporal smoothing using DECAYLINEAR(60) to the final rankable factor.** — High turnover was the primary drag on fitness. Smoothing the signal across a quarter-year horizon forces lower churn, aligning with the target autocorrelation (>0.9) and reducing turnover penalties.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bf540b31` | 4 | evolved | -4.4205 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3e304395` | 3 | evolved | -2.0416 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `79e71138` | 2 | evolved | -1.6168 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3e304395.py
+++ child/bf540b31.py
@@ -1,28 +1,25 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import SHIFT, ZSCORE, EMA
+from helper import SHIFT, ZSCORE, EMA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing, volume, and macro context for the mechanism
-    c = panel['close'].unstack('secid')
-    v = panel['turnover'].unstack('secid')
-    fx = panel['usdrub'].unstack('secid')  # Macro context: exchange rate
-
-    # Calculate volume-weighted price trend over a 60-day window
-    # EWM(adjust=False) provides a stable, long-memory signal for momentum
-    # This reduces signal churn compared to raw 7-day windows
-    price_ret = (c - SHIFT(c, 1)) / SHIFT(c, 1)
-    vw_trend = EMA(price_ret * v, 60)
-
-    # Calculate regime-aware multiplier using USDRUB trend
-    # USDRUB is common across names, acting as a structural filter
-    fx_trend = (fx - SHIFT(fx, 60)) / SHIFT(fx, 60)
+    # Extract pricing and volume data to compute microstructure-based signals
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     
-    # Interaction: scale the volume-weighted trend by the macro environment
-    # This aligns the factor with regime-sensitive risk premia
-    macro_signal = vw_trend * fx_trend
-
-    # Add a cross-sectional ZSCORE to ensure the ranking is robust to outliers
-    # and that the factor is normalized across the cross-section per bar
-    return ZSCORE(macro_signal)+    # 1. VWAP Price Pressure: measure how much the close price deviates from the average execution price.
+    # Persistent deviations often indicate liquidity imbalances.
+    vwap_pressure = (close / vwap) - 1.0
+    
+    # 2. Smooth the signal to filter out microstructure noise and improve persistence.
+    # Using a 60-bar window (approx 3 months of trading) to capture more stable anomaly regimes.
+    smoothed_pressure = EMA(vwap_pressure, 60)
+    
+    # 3. Apply a decay linear filter to further stabilize the ranking and reduce turnover.
+    # This forces the signal to have a longer memory, lowering the annual churn rate.
+    final_factor = DECAYLINEAR(smoothed_pressure, 60)
+    
+    # 4. Normalize across the cross-section to ensure robust ranking for the long-only book.
+    # ZSCORE transforms the signal into a relative ranking space per bar.
+    return ZSCORE(final_factor)
```

