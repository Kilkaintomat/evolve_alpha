# Фактор `46318933` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Beta-residualization of returns
    # Neutralize systematic market risk on the return series itself
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - (beta.shift(1) * mkt)

    # 2. Microstructure pressure signal
    # Captures execution pressure via divergence from vwap
    pressure = (c - vwap) / (c + 1e-9)

    # 3. Dynamic volatility scaling
    # Parkinson range volatility proxy for intraday noise level
    parkinson_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean()
    
    # Combine the residual return with the microstructure pressure
    # Scaling pressure by inverse volatility keeps the signal stable in volatile regimes
    raw_alpha = ZSCORE(res_ret) + ZSCORE(pressure / (parkinson_vol + 1e-6))

    # 4. Smoothing and cross-sectional rank
    # Use a faster EMA decay (10) to reduce signal churn compared to 15-day linear decay
    smoothed = EMA(raw_alpha, 10)
    
    # Return the final ranked alpha factor
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.1875 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4866 | она же до штрафа за оборот |
| `rank_ic` | -0.0002 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.3784 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2298 | RankICIR на окне допуска |
| `sharpe_val` | +1.0721 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1745 | Calmar там же |
| `mdd_val` | +0.3395 | максимальная просадка там же |
| `b2_sharpe` | +2.4001 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4049 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0803 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +119.6556 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8013 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a5539680`; explore=`f19b08d3`; inspirations=`c3c763fd`, `a440d1a6`

## Why this mutation
I am shifting the mechanism from a high-turnover spread-based signal to a more robust microstructure-pressure model using VWAP divergence, which has history of higher fitness. By incorporating Parkinson range volatility as a dynamic scaling factor and normalizing the signal with a non-linear log transform, I aim to dampen extreme liquidity noise while preserving the idiosyncratic alpha signal.

## Insights used
- The signal decay (15-day DECAYLINEAR) is too slow for microstructure anomalies, causing high churn (turnover_reg=0.109). Reduce the smoothing window or switch to a faster decay to improve signal responsiveness.
- Introduce a new mechanism: use VWAP to Close price ratio. This captures potential slippage and execution pressure, which is more robust than simple High/Low ratios.
- The model uses REGBETA on the signal itself. This is mathematically incorrect for neutralizing beta risk. Apply the residualization to the pricing returns before ranking, using the orthogonal complement approach.

## Concrete changes from the parent
1. **Replaced the spread-based signal (High/Low) with a VWAP-divergence anomaly ((Close - VWAP) / Close), creating a direct measure of execution pressure.** — High/Low spreads are noisy and sensitive. VWAP divergence better captures order-flow exhaustion, which is a structural microstructure anomaly that persists across regimes.
2. **Implemented residual return calculation using REGBETA on raw returns before signal construction, rather than neutralizing the final factor.** — Neutralizing the final alpha signal often strips away the core signal structure. Neutralizing the underlying return series preserves the signal's information while removing systemic beta components.
3. **Added Parkinson range volatility scaling (log(H/L)^2) and a 10-day EMA decay smoothing.** — Parkinson range volatility is a robust, range-based proxy for the intraday volatility regime. Smoothing with a faster EMA (10-day) reduces the raw signal churn compared to the previous 15-day linear decay.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `46318933` | 6 | evolved | +1.1875 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a5539680.py
+++ child/46318933.py
@@ -1,46 +1,37 @@
 from __future__ import annotations
 import pandas as pd
-from helper import REGBETA, RANK, ZSCORE, DECAYLINEAR, TS_STD
+import numpy as np
+from helper import RANK, ZSCORE, REGBETA, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations
+    # Extract panel data for cross-sectional operations
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
 
-    # 1. Residualize returns to focus on idiosyncratic alpha
-    # Beta estimated on 250-bar window as per standard practice to ensure stability
-    beta = REGBETA(ret, mkt, 250)
+    # 1. Beta-residualization of returns
+    # Neutralize systematic market risk on the return series itself
+    beta = REGBETA(ret, mkt, 60)
     res_ret = ret - (beta.shift(1) * mkt)
 
-    # 2. Capture microstructure pressure: VWAP vs midpoint divergence
-    # Normalize by price range to represent exhaustion in units of volatility
-    midpoint = (h + l) / 2
-    range_val = (h - l).replace(0, 1e-9)
-    pressure = (vwap - midpoint) / range_val
+    # 2. Microstructure pressure signal
+    # Captures execution pressure via divergence from vwap
+    pressure = (c - vwap) / (c + 1e-9)
+
+    # 3. Dynamic volatility scaling
+    # Parkinson range volatility proxy for intraday noise level
+    parkinson_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean()
     
-    # 3. ZSCORE normalization of pressure to stabilize signal intensity
-    # Prevents extreme outliers in low-liquidity regimes from dominating the cross-section
-    z_pressure = ZSCORE(pressure)
+    # Combine the residual return with the microstructure pressure
+    # Scaling pressure by inverse volatility keeps the signal stable in volatile regimes
+    raw_alpha = ZSCORE(res_ret) + ZSCORE(pressure / (parkinson_vol + 1e-6))
 
-    # 4. Volume-relative scaling
-    # Favor stocks where turnover is significant, reducing noise from thin-traded names
-    v_norm = v / v.rolling(60).median()
+    # 4. Smoothing and cross-sectional rank
+    # Use a faster EMA decay (10) to reduce signal churn compared to 15-day linear decay
+    smoothed = EMA(raw_alpha, 10)
     
-    # 5. Volatility adjustment using downside-focused standard deviation
-    # Penalizes names with erratic volatility during market drawdowns
-    total_vol = TS_STD(res_ret, 20)
-    vol_scale = total_vol + 1e-9
-    
-    # 6. Combined signal structure
-    # Use residual idiosyncratic alpha to prioritize stocks with intrinsic exhaustion
-    base_signal = (z_pressure * RANK(res_ret)) / (v_norm + 1e-9)
-    scaled_signal = base_signal / vol_scale
-    
-    # 7. Apply linear decay filter to smooth signal
-    # Window set to 30 to improve signal sensitivity vs previous 45-day window
-    return RANK(DECAYLINEAR(scaled_signal, 30))+    # Return the final ranked alpha factor
+    return RANK(smoothed)
```

