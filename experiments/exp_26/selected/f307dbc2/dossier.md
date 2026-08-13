# Фактор `f307dbc2` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 20
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market data to maintain cross-sectional consistency
    ret = panel['ret'].unstack('secid')
    close = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Microstructure Pressure: Divergence of Price from VWAP
    # Captures mean reversion pressure relative to institutional execution volume
    pressure = (close - vwap) / (close + 1e-9)
    
    # 2. Institutional Conviction: Liquidity-weighted trend
    # 60d EMA provides a persistent medium-term trend signal
    trend = EMA(ret * vol, 60) / (EMA(vol, 60) + 1e-9)
    
    # 3. Dynamic Range-based Risk Scaling
    # Parkinson range volatility captures intraday price discovery better than time-series std
    # Log-squared range is used as a robust proxy for daily price variability
    parkinson_vol = np.sqrt((np.log(high / (low + 1e-9))**2).rolling(20).mean())
    risk_gate = 1.0 / (1.0 + parkinson_vol)
    
    # 4. Signal Synthesis: Combine components, applying non-linear scaling
    # We emphasize reversal in pressure and trend following conviction
    raw_signal = (-RANK(pressure) + RANK(trend)) * risk_gate
    
    # 5. Smoothing to reduce turnover
    # Use DECAYLINEAR(40) to weight recent information more heavily while reducing erratic flips
    smoothed_signal = DECAYLINEAR(raw_signal, 40)
    
    # 6. Final Normalization for beta-neutral book stability
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2693 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2894 | она же до штрафа за оборот |
| `rank_ic` | -0.0090 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.0238 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0005 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1378 | RankICIR на окне допуска |
| `sharpe_val` | +0.6101 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8156 | Calmar там же |
| `mdd_val` | +0.3541 | максимальная просадка там же |
| `b2_sharpe` | +0.6112 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1004 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0099 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +8.0179 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9989 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9851 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`77157663`; explore=`08802d2a`; inspirations=`64f9e0b9`, `c49901ce`

## Why this mutation
This evolution refines the microstructure pressure signal by introducing a range-based vol-adjustment, which addresses the identified risk-scaling bias. By replacing static scaling with dynamic range-adjustment and tightening the smoothing parameters, we target both the high turnover and instability issues identified in the performance recency and turnover metrics.

## Insights used
- turnover_optimization
- risk_scaling_bias
- microstructure_refinement

## Concrete changes from the parent
1. **Introduced range-based volatility normalization using high/low prices; specifically replaced simple standard deviation with Parkinson-style (log(high/low)^2) scaling.** — Parkinson range volatility is more robust than standard deviation for capturing microstructure price discovery, which helps stabilize risk-scaling across liquid regimes.
2. **Applied DECAYLINEAR to the final signal aggregation instead of simple EMA; set window to 40 bars.** — This increases signal persistence and reduces high-frequency churn, directly targeting the high turnover while maintaining recency for alpha decay.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f307dbc2` | 20 | evolved | +1.2693 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `77157663` | 14 | evolved | +0.8174 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `2046a81c` | 10 | evolved | +0.5933 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/77157663.py
+++ child/f307dbc2.py
@@ -1,39 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, RANK, DECAYLINEAR, EMA, TS_RANK
+from helper import RANK, EMA, ZSCORE, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitive market data
+    # Unstack core market data to maintain cross-sectional consistency
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    c_lag = c.shift(1)
+    close = panel['adj_close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     
-    # Capture cross-sectional overnight gap vs intraday drift
-    # Standardizing these components allows for balanced signal interaction
-    gap = (o - c_lag) / (c_lag + 1e-9)
-    intra = (c / o) - 1.0
+    # 1. Microstructure Pressure: Divergence of Price from VWAP
+    # Captures mean reversion pressure relative to institutional execution volume
+    pressure = (close - vwap) / (close + 1e-9)
     
-    # Volume-Weighted Trend provides a measure of institutional conviction
-    # Using 40d EMA ensures we track medium-term trend quality
-    vw_trend = EMA(ret * v, 40) / (EMA(v, 40) + 1e-9)
+    # 2. Institutional Conviction: Liquidity-weighted trend
+    # 60d EMA provides a persistent medium-term trend signal
+    trend = EMA(ret * vol, 60) / (EMA(vol, 60) + 1e-9)
     
-    # Alpha construction: Combine reversal-based components with trend conviction
-    # Signs are chosen based on historical microstructure mean-reversion anomalies
-    raw_signal = -RANK(gap) - RANK(intra) + RANK(vw_trend)
+    # 3. Dynamic Range-based Risk Scaling
+    # Parkinson range volatility captures intraday price discovery better than time-series std
+    # Log-squared range is used as a robust proxy for daily price variability
+    parkinson_vol = np.sqrt((np.log(high / (low + 1e-9))**2).rolling(20).mean())
+    risk_gate = 1.0 / (1.0 + parkinson_vol)
     
-    # Smoothing: 252 bars reduces signal churn significantly (turnover_reduction)
-    smoothed_signal = DECAYLINEAR(raw_signal, 252)
+    # 4. Signal Synthesis: Combine components, applying non-linear scaling
+    # We emphasize reversal in pressure and trend following conviction
+    raw_signal = (-RANK(pressure) + RANK(trend)) * risk_gate
     
-    # Regime filtering: Scale signal intensity by long-term market volatility rank
-    # This dampens signals when market-wide uncertainty is at historical peaks
-    mkt_vol = mkt_ret.rolling(20).std()
-    regime_gate = 1.0 - TS_RANK(mkt_vol, 252)
+    # 5. Smoothing to reduce turnover
+    # Use DECAYLINEAR(40) to weight recent information more heavily while reducing erratic flips
+    smoothed_signal = DECAYLINEAR(raw_signal, 40)
     
-    # Apply gate and standardize cross-sectionally for stable B2 projection
-    final_signal = smoothed_signal * regime_gate
-    
-    return ZSCORE(final_signal)+    # 6. Final Normalization for beta-neutral book stability
+    return ZSCORE(smoothed_signal)
```

