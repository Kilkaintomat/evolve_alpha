# Фактор `be7118c7` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 36
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, RSQUARE_T, DECAYLINEAR, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure: Normalized overnight gap signal, ranked to suppress outliers
    overnight_gap = RANK(np.log((o / (c_prev + 1e-9)).clip(0.9, 1.1)))

    # 2. Trend: Parkinson-vol-normalized consistency for structural trend capture
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Liquidity Anomaly: Abnormal turnover ratio captures potential liquidity shocks
    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)
    
    # 4. Regime Filter: Market volatility normalization via EWMA for dynamic macro adaptation
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.ewm(span=60, adjust=False).mean() / mkt_vol)

    # 5. Signal Synthesis: Combined components with 360-day decay to reduce turnover
    # Blending gap, trend, and abnormal turnover to maximize information diversity
    raw_signal = (0.3 * DECAYLINEAR(overnight_gap, 360) + 
                  0.4 * DECAYLINEAR(trend_consistency, 360) + 
                  0.3 * RANK(abnormal_turnover)) * regime_mask
    
    # 6. Risk Adjustment: Parkinson volatility dampener to penalize intraday tail risks
    dampener = 1.0 / (1.0 + RANK(parkinson.rolling(60).mean()))
    final_signal = raw_signal * dampener
    
    # Final cross-sectional rank for long-only participation
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0154 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.3414 | она же до штрафа за оборот |
| `rank_ic` | +0.0090 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.5835 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1447 | RankICIR на окне допуска |
| `sharpe_val` | -0.1425 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1857 | Calmar там же |
| `mdd_val` | +0.4492 | максимальная просадка там же |
| `b2_sharpe` | +1.0064 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1387 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0343 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +130.3838 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8269 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8520 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ca907563`; explore=`628f8741`; inspirations=`6ec6ba8e`, `8a90f8b8`

## Why this mutation
Increased signal decay windows to 360 days to stabilize turnover and leverage the benefits of longer-term persistence, while introducing a volume-to-turnover ratio anomaly to capture microstructure liquidity signals. These changes address the high signal turnover and missing liquidity anomalies observed in the lineage, targeting an improvement in fitness through reduced costs and enhanced signal diversity.

## Insights used
- High signal turnover (37.1) penalizes fitness. Current mechanism combines gap and trend with 240-day decay. Increasing decay window to 360+ or using adaptive decay could lower turnover and improve net fitness.
- The factor ignores volume-based anomalies. Incorporating 'turnover' (volume/shares outstanding) or 'vwap' deviation as a conditioning factor could capture microstructure alpha distinct from the current price-only logic.

## Concrete changes from the parent
1. **Increased decay window for signal synthesis from 240 days to 360 days.** — Extending the decay window stabilizes the signal by reducing high-frequency noise, which lowers signal turnover and the associated penalty, directly addressing the lineage insight regarding excessive turnover.
2. **Integrated an abnormal turnover liquidity anomaly as a conditioning factor.** — By incorporating a ratio of current turnover to its 20-day mean, the factor captures liquidity-driven anomalies and microstructure information that was previously ignored, diversifying the alpha source.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `be7118c7` | 36 | evolved | +1.0154 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ca907563` | 31 | evolved | +1.7117 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `2313b27b` | 2 | evolved | +2.1194 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ca907563.py
+++ child/be7118c7.py
@@ -1,48 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD
+from helper import RANK, RSQUARE_T, DECAYLINEAR, TS_STD, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core pricing and volume inputs for cross-sectional processing
+    # Unstack inputs for cross-sectional processing
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    
-    # 1. Microstructure: Normalized overnight gap signal
-    # Log-return ensures linearity; ZSCORE handles cross-sectional distribution
-    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))
+    turnover = panel['turnover'].unstack('secid')
+    c_prev = c.shift(1)
 
-    # 2. Path Quality: Parkinson-vol-normalized trend consistency
-    # Extended window to 60 for structural stability
-    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
+    # 1. Microstructure: Normalized overnight gap signal, ranked to suppress outliers
+    overnight_gap = RANK(np.log((o / (c_prev + 1e-9)).clip(0.9, 1.1)))
+
+    # 2. Trend: Parkinson-vol-normalized consistency for structural trend capture
+    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
+    parkinson = log_range.rolling(60, min_periods=20).mean()
     trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))
 
-    # 3. Volume-Weighted Momentum: Rank-normalized to suppress outlier influence
-    vol_ma = vol.rolling(60).mean()
-    mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(vol_ma)
+    # 3. Liquidity Anomaly: Abnormal turnover ratio captures potential liquidity shocks
+    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)
     
-    # 4. Adaptive Regime Filter: Market volatility-normalized conditioning
-    # Tanh provides a smooth transition to dampen signal in high-vol regimes
+    # 4. Regime Filter: Market volatility normalization via EWMA for dynamic macro adaptation
     mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
-    regime_mask = np.tanh(2.0 * mkt_ret.rolling(60).mean() / mkt_vol)
+    regime_mask = np.tanh(2.0 * mkt_ret.ewm(span=60, adjust=False).mean() / mkt_vol)
 
-    # 5. Signal Synthesis: Weighted combination using RANK for robustness
-    raw_signal = (0.35 * trend_consistency + 0.35 * RANK(mom_weighted) + 0.3 * overnight_gap)
+    # 5. Signal Synthesis: Combined components with 360-day decay to reduce turnover
+    # Blending gap, trend, and abnormal turnover to maximize information diversity
+    raw_signal = (0.3 * DECAYLINEAR(overnight_gap, 360) + 
+                  0.4 * DECAYLINEAR(trend_consistency, 360) + 
+                  0.3 * RANK(abnormal_turnover)) * regime_mask
     
-    # 6. Recursive Smoothing: DECAYLINEAR provides persistence while remaining responsive
-    # Increased to 240/480 to significantly reduce annual turnover and improve signal decay
-    smoothed_signal = (0.6 * DECAYLINEAR(raw_signal, 240) + 0.4 * DECAYLINEAR(raw_signal, 480)) * regime_mask
+    # 6. Risk Adjustment: Parkinson volatility dampener to penalize intraday tail risks
+    dampener = 1.0 / (1.0 + RANK(parkinson.rolling(60).mean()))
+    final_signal = raw_signal * dampener
     
-    # 7. Volatility adjustment: Final tail-risk management
-    # Scaling by 252-day total vol and 20-day current vol to penalize high-risk, unstable names immediately
-    std_adj_long = ret.rolling(252, min_periods=60).std() + 1e-9
-    std_adj_short = ret.rolling(20, min_periods=5).std() + 1e-9
-    final_signal = smoothed_signal / (std_adj_long * (1.0 + 0.5 * RANK(std_adj_short)))
-    
-    # Return cross-sectional rank for long-only book participation
+    # Final cross-sectional rank for long-only participation
     return RANK(final_signal)
```

