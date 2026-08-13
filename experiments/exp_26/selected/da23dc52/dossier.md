# Фактор `da23dc52` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_CORR, DECAYLINEAR, SLOPE_T, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for vectorized cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Momentum: Use DECAYLINEAR to prioritize recent trends while maintaining stability
    momentum = DECAYLINEAR(SLOPE_T(c, 30) / c, 30)
    
    # 2. VWAP pressure: Intraday liquidity pressure smoothed to reduce noise
    # 5-day EMA suppresses transient cross-sectional churn
    vwap_pressure = EMA((c / (vwap + 1e-6)) - 1.0, 5)
    
    # 3. Abnormal volume: Capture institutional conviction
    abnormal_vol = vol / EMA(vol, 60)
    
    # 4. Volatility regime: Parkinson volatility estimator for risk-scaling
    # Quantifies daily price range to dampen signals when market noise is high
    parkinson_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + parkinson_vol)
    
    # 5. Liquidity proxy: Median Amihud for price impact assessment
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
    
    # 6. Macro regime: Correlation with USDRUB, decoupled for independent scaling
    macro_tilt = TS_CORR(c, usdrub, 60)
    
    # 7. Composite Factor Synthesis: Weighted ensemble with volatility-based scaling
    # Components are Z-scored to ensure consistent influence across the cross-section
    raw_signal = vol_dampener * (
        (0.4 * ZSCORE(momentum)) +
        (0.2 * ZSCORE(vwap_pressure)) +
        (0.2 * ZSCORE(abnormal_vol)) +
        (0.2 * ZSCORE(macro_tilt / (amihud + 1e-6)))
    )
    
    # Return the ranked wide factor for stable cross-sectional ordering
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.6927 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.9384 | она же до штрафа за оборот |
| `rank_ic` | +0.0163 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9859 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1393 | RankICIR на окне допуска |
| `sharpe_val` | +0.3906 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6365 | Calmar там же |
| `mdd_val` | +0.3353 | максимальная просадка там же |
| `b2_sharpe` | +0.6943 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1205 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1020 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +98.2736 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8829 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9913 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`da075b88`; explore=`85a00c77`; inspirations=`c6de47e0`, `aaddc3a3`

## Why this mutation
I integrated a liquidity-adjusted volatility dampener and smoothed microstructure signals to address high turnover and inconsistent Martin ratios. The revised mechanism combines structural momentum with volatility-normalized liquidity feedback to ensure more stable, less crowded alpha generation.

## Insights used
- [turnover_optimization]
- [mechanism_diversification]
- [performance_smoothing]

## Concrete changes from the parent
1. **Introduced volatility-adjusted liquidity dampening; specifically scaled macro and momentum components by a Parkinson volatility estimator.** — This stabilizes the factor during high-volatility regimes where signals are typically noisy and prone to mean reversion, reducing signal turnover and improving risk-adjusted returns.
2. **Smoothed microstructure inputs using EMA; applied a 5-day EMA to VWAP pressure and liquidity metrics.** — Smoothing short-term microstructure noise directly addresses the high turnover identified in evaluation metrics, leading to more persistent cross-sectional rankings.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `da23dc52` | 14 | evolved | +0.6927 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/da075b88.py
+++ child/da23dc52.py
@@ -1,28 +1,48 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SLOPE_T, DELTA
+import numpy as np
+from helper import RANK, ZSCORE, EMA, TS_CORR, DECAYLINEAR, SLOPE_T, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract necessary features: close price and vwap
-    c = panel["close"].unstack("secid")
-    vwap = panel["vwap"].unstack("secid")
+    # Unstack core market primitives for vectorized cross-sectional operations
+    c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+
+    # 1. Momentum: Use DECAYLINEAR to prioritize recent trends while maintaining stability
+    momentum = DECAYLINEAR(SLOPE_T(c, 30) / c, 30)
     
-    # Trend component: measure the speed of price change over 30 days
-    # Slope_T captures the linear trend, divided by close to make unit-neutral
-    trend = SLOPE_T(c, 30) / c
+    # 2. VWAP pressure: Intraday liquidity pressure smoothed to reduce noise
+    # 5-day EMA suppresses transient cross-sectional churn
+    vwap_pressure = EMA((c / (vwap + 1e-6)) - 1.0, 5)
     
-    # Microstructure component: VWAP Pressure (Close/VWAP - 1)
-    # This captures short-term deviations from the volume-weighted average price
-    # and acts as a liquidity-aware signal for mean reversion or pressure
-    vwap_pressure = (c / vwap) - 1.0
+    # 3. Abnormal volume: Capture institutional conviction
+    abnormal_vol = vol / EMA(vol, 60)
     
-    # Reversal component: 1-day return (delta of log close or raw close)
-    # This adds reactivity to the model, replacing the rigid trend-only structure
-    reversal = DELTA(c, 1) / c
+    # 4. Volatility regime: Parkinson volatility estimator for risk-scaling
+    # Quantifies daily price range to dampen signals when market noise is high
+    parkinson_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean().pow(0.5)
+    vol_dampener = 1.0 / (1.0 + parkinson_vol)
     
-    # Combine the mechanisms: Trend speed (persistence) + VWAP pressure + 1-day reversal
-    # The reversal component has a negative sign to counteract the trend momentum
-    # creating a more balanced and dynamic factor
-    factor = trend - (0.5 * vwap_pressure) - (0.2 * reversal)
+    # 5. Liquidity proxy: Median Amihud for price impact assessment
+    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
     
-    return factor+    # 6. Macro regime: Correlation with USDRUB, decoupled for independent scaling
+    macro_tilt = TS_CORR(c, usdrub, 60)
+    
+    # 7. Composite Factor Synthesis: Weighted ensemble with volatility-based scaling
+    # Components are Z-scored to ensure consistent influence across the cross-section
+    raw_signal = vol_dampener * (
+        (0.4 * ZSCORE(momentum)) +
+        (0.2 * ZSCORE(vwap_pressure)) +
+        (0.2 * ZSCORE(abnormal_vol)) +
+        (0.2 * ZSCORE(macro_tilt / (amihud + 1e-6)))
+    )
+    
+    # Return the ranked wide factor for stable cross-sectional ordering
+    return RANK(raw_signal)
```

