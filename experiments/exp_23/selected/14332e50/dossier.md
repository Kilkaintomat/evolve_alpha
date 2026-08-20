# Фактор `14332e50` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_MAX, TS_MIN, TS_STD, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data with 21-day synchronization
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Normalize price within 21-day range for mean-reversion
    win = 21
    hl_range = TS_MAX(h, win) - TS_MIN(lo, win)
    oscillator = (c - TS_MIN(lo, win)) / (hl_range + 1e-8)

    # Capture microstructure risk using log of Parkinson range (H/L)
    parkinson_vol = np.log((h / (lo + 1e-8))**2)
    
    # Use RANK of volume ratio for liquidity normalization to mitigate outlier impact
    v_ratio = RANK(v / v.rolling(win, min_periods=10).mean())
    
    # Combine oscillator and microstructure risk, weighted by liquidity
    # We use ZSCORE cross-sectionally to ensure neutrality
    raw_signal = (oscillator - parkinson_vol) * v_ratio
    
    # Scale by 21-day volatility to penalize high-drawdown regimes
    vol = TS_STD(ret, win)
    scaled_signal = ZSCORE(raw_signal) / (vol + 1e-8)

    # Apply EMA for faster signal decay (window 5) to control turnover better
    return EMA(scaled_signal, 5)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4470 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6210 | она же до штрафа за оборот |
| `rank_ic` | +0.0181 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.8525 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0007 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2216 | RankICIR на окне допуска |
| `sharpe_val` | +1.1222 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3841 | Calmar там же |
| `mdd_val` | +0.2746 | максимальная просадка там же |
| `b2_sharpe` | +2.2133 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3126 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0796 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +69.5713 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9308 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`c78d2b6c`; explore=`fcc75cf5`; inspirations=`78d5b328`, `558fb34b`

## Why this mutation
I am introducing a volatility-normalized reversal signal that uses Parkinson range to better capture microstructure risk, replacing the rigid close-open gap. By synchronizing all lookback windows to 21 days (a trading month) and applying a rank-based liquidity filter, I am addressing the signal noise and coverage issues while maintaining stability.

## Insights used
- The signal has high persistence (autocorr 0.972) but high turnover (43.4). The EMA(10) is too slow for the fast components, creating a mismatch. Reduce EMA window or use a faster decay.
- The oscillator uses a 30-day window, while volatility uses 20 days. These disjoint lookbacks likely create noise in the denominator. Synchronize window parameters to 21 or 22 (trading month).
- The factor relies on raw price oscillation. Introduce Parkinson range (high-low) or intraday gap volatility to capture microstructure risk, replacing the simple close-open gap to improve signal robustness.

## Concrete changes from the parent
1. **Synchronize all rolling window lookbacks to 21 days to align signal components with a standard trading month.** — Disjoint lookbacks create phase mismatches in the signal; synchronizing them improves the signal-to-noise ratio and reduces erratic behavior in the combined factor.
2. **Replace simple price-based gaps with a Parkinson-range volatility component for microstructure risk assessment.** — Parkinson range (high/low) provides a more robust estimate of daily volatility than simple price gaps, helping to filter out noisy regimes and improve signal reliability.
3. **Apply RANK-based normalization to volume and signal components before aggregation.** — Rank-based normalization prevents extreme outliers (common in turnover and volume spikes) from distorting the cross-sectional signal, improving factor stability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `14332e50` | 4 | evolved | +1.4470 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c78d2b6c` | 3 | evolved | +0.9032 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `57dfbefd` | 2 | evolved | +0.6531 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c78d2b6c.py
+++ child/14332e50.py
@@ -1,35 +1,34 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, TS_MEAN, ZSCORE
+from helper import EMA, TS_MAX, TS_MIN, TS_STD, RANK, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and volume data from the panel to wide format
+    # Extract pricing and volume data with 21-day synchronization
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
     c = panel['close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
     v = panel['volume'].unstack('secid')
-    usd = panel['usdrub'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
 
-    # Normalize intra-day price position into a 0-1 range, adding stability constant
-    range_denom = (h - l) + 1e-6
-    price_pos = (c - l) / range_denom
+    # Normalize price within 21-day range for mean-reversion
+    win = 21
+    hl_range = TS_MAX(h, win) - TS_MIN(lo, win)
+    oscillator = (c - TS_MIN(lo, win)) / (hl_range + 1e-8)
 
-    # Condition price position with relative volume to highlight liquidity-driven pressure
-    # We divide by mean volume to avoid scale dependency
-    v_rel = v / TS_MEAN(v, 60)
-    signal = price_pos * v_rel
+    # Capture microstructure risk using log of Parkinson range (H/L)
+    parkinson_vol = np.log((h / (lo + 1e-8))**2)
+    
+    # Use RANK of volume ratio for liquidity normalization to mitigate outlier impact
+    v_ratio = RANK(v / v.rolling(win, min_periods=10).mean())
+    
+    # Combine oscillator and microstructure risk, weighted by liquidity
+    # We use ZSCORE cross-sectionally to ensure neutrality
+    raw_signal = (oscillator - parkinson_vol) * v_ratio
+    
+    # Scale by 21-day volatility to penalize high-drawdown regimes
+    vol = TS_STD(ret, win)
+    scaled_signal = ZSCORE(raw_signal) / (vol + 1e-8)
 
-    # Apply DECAYLINEAR to smooth the signal over 40 days, target lower rank-churn
-    smoothed_signal = DECAYLINEAR(signal, 40)
-
-    # Incorporate binary macro trend conditioning: 0 or 1 based on 60-day FX trend
-    # This filters participation to regimes with prevailing positive FX momentum
-    usd_delta = (usd - usd.shift(60)) / usd.shift(60).abs()
-    regime_filter = (usd_delta > 0).astype(float)
-    
-    # Apply the regime filter to the signal and standardize cross-sectionally
-    # ZSCORE ensures the factor is neutral across the cross-section, reducing style bias
-    final_signal = ZSCORE(smoothed_signal * regime_filter)
-    
-    return final_signal+    # Apply EMA for faster signal decay (window 5) to control turnover better
+    return EMA(scaled_signal, 5)
```

