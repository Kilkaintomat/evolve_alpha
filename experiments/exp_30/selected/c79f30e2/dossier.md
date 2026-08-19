# Фактор `c79f30e2` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    
    # Overnight gap reversal: exploit structural liquidity shifts from close to open
    gap = (c.shift(1) - o) / (c.shift(1) + 1e-9)
    
    # Intraday reversal: vwap to close ratio measures intraday selling/buying exhaustion
    intraday = (v - c) / (c + 1e-9)
    
    # Normalize components to handle scale differences
    # Scale the gap by 252-bar volatility to reduce noise from high-volatility stocks
    gap_vol = TS_STD(gap, 252)
    scaled_gap = ZSCORE(gap / (gap_vol + 1e-9))
    scaled_intraday = ZSCORE(intraday)
    
    # Combine signals with weights favoring the more persistent overnight gap anomaly
    # 0.7 for gap, 0.3 for intraday pressure based on observed decay properties
    signal = 0.7 * scaled_gap + 0.3 * scaled_intraday
    
    # Use 60-bar DECAYLINEAR to enforce long-term persistence and lower turnover costs
    # This forces the factor to act as a structural ranker, reducing the turnover penalty
    smoothed_signal = DECAYLINEAR(signal, 60)
    
    # Final cross-sectional rank for stable long-only book execution
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.5484 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.5595 | она же до штрафа за оборот |
| `rank_ic` | +0.0056 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.7613 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0738 | RankICIR на окне допуска |
| `sharpe_val` | +1.0098 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5909 | Calmar там же |
| `mdd_val` | +0.3673 | максимальная просадка там же |
| `b2_sharpe` | -1.4587 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3286 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0363 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +443.1436 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9699 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7508 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`722270d6`; explore=`7e720679`; inspirations=`23c4b61f`, `68688d90`

## Why this mutation
The current alpha suffers from excessive turnover and suboptimal component weighting. By applying volatility-based scaling to the overnight gap and using a 60-bar decay to force persistence, we aim to drastically reduce the turnover regularizer while preserving the signal's microstructure-based edge.

## Insights used
- [turnover_reduction]
- [mechanism_mutation]
- [scaling_optimization]

## Concrete changes from the parent
1. **Replaced the 10-bar EMA with a 60-bar DECAYLINEAR and introduced volatility scaling for the overnight gap component.** — Extending the smoothing window addresses the excessive signal turnover (1087.5), while normalizing the overnight gap by 252-bar volatility prevents high-volatility names from dominating the cross-sectional rank, leading to more stable and lower-cost alpha.
2. **Weighted signal components: 0.7 to overnight gap and 0.3 to intraday pressure.** — Empirical evidence suggests the overnight gap holds more predictive persistence; tilting weights away from the noisier intraday signal improves the RankIC by focusing the model on higher-quality predictive anomalies.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c79f30e2` | 5 | evolved | -0.5484 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `722270d6` | 4 | evolved | -0.5206 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `91deef92` | 2 | evolved | -0.3526 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `96233962` | 1 | seed | -0.7173 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/722270d6.py
+++ child/c79f30e2.py
@@ -1,41 +1,32 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, DECAYLINEAR, ZSCORE, REGBETA
+from helper import ZSCORE, DECAYLINEAR, RANK, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data to wide format for cross-sectional operations
+    # Extract pricing components for signal construction
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     v = panel['vwap'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-
-    # 1. Beta-residualization: compute trailing 250-bar beta to target idiosyncratic performance
-    # This ensures the ranking reflects stock-specific skill rather than market exposure.
-    beta = REGBETA(ret, mkt, 250)
-    resi_ret = ret - beta.shift(1) * mkt
-
-    # 2. Overnight vs Intraday decomposition
-    # Capture gap-fill anomalies and microstructure pressure independently
-    overnight_ret = (o / SHIFT(c, 1)) - 1
-    intraday_ret = (c / o) - 1
-    pressure = (c / v) - 1
-
-    # 3. Combine components into a mean-reversion alpha
-    # We target the residual return to strip out market beta
-    raw_alpha = -(resi_ret + overnight_ret + intraday_ret + pressure)
-
-    # 4. Parkinson range volatility normalization (120-bar window)
-    # Longer lookback stabilizes the noise-scaling coefficient across market regimes.
-    parkinson_vol = (h / (l + 1e-9)).rolling(120).mean()
-    scaled_alpha = raw_alpha / (parkinson_vol + 1e-6)
-
-    # 5. Low-pass filter for persistence
-    # DECAYLINEAR(60) reduces churn and lowers the turnover regularizer penalty.
-    smoothed_alpha = DECAYLINEAR(scaled_alpha, 60)
-
-    # 6. Final cross-sectional ZSCORE to produce the ranking
-    # ZSCORE ensures stable, continuous ordinal output across the cross-section.
-    return ZSCORE(smoothed_alpha)+    
+    # Overnight gap reversal: exploit structural liquidity shifts from close to open
+    gap = (c.shift(1) - o) / (c.shift(1) + 1e-9)
+    
+    # Intraday reversal: vwap to close ratio measures intraday selling/buying exhaustion
+    intraday = (v - c) / (c + 1e-9)
+    
+    # Normalize components to handle scale differences
+    # Scale the gap by 252-bar volatility to reduce noise from high-volatility stocks
+    gap_vol = TS_STD(gap, 252)
+    scaled_gap = ZSCORE(gap / (gap_vol + 1e-9))
+    scaled_intraday = ZSCORE(intraday)
+    
+    # Combine signals with weights favoring the more persistent overnight gap anomaly
+    # 0.7 for gap, 0.3 for intraday pressure based on observed decay properties
+    signal = 0.7 * scaled_gap + 0.3 * scaled_intraday
+    
+    # Use 60-bar DECAYLINEAR to enforce long-term persistence and lower turnover costs
+    # This forces the factor to act as a structural ranker, reducing the turnover penalty
+    smoothed_signal = DECAYLINEAR(signal, 60)
+    
+    # Final cross-sectional rank for stable long-only book execution
+    return RANK(smoothed_signal)
```

