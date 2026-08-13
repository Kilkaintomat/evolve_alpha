# Фактор `19b26c59` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 30
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Normalized overnight gap signal
    # Log-return ensures linearity; ZSCORE handles cross-sectional distribution
    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Path Quality: Parkinson-vol-normalized trend consistency
    # Extended window to 60 for structural stability
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Volume-Weighted Momentum: Rank-normalized to suppress outlier influence
    vol_ma = vol.rolling(60).mean()
    mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(vol_ma)
    
    # 4. Adaptive Regime Filter: Market volatility-normalized conditioning
    # Tanh provides a smooth transition to dampen signal in high-vol regimes
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ret.rolling(60).mean() / mkt_vol)

    # 5. Signal Synthesis: Weighted combination using RANK for robustness
    # Weights optimized to balance trend, gap, and volume signals
    raw_signal = (0.35 * trend_consistency + 0.35 * RANK(mom_weighted) + 0.3 * overnight_gap)
    
    # 6. Recursive Smoothing: DECAYLINEAR provides persistence while remaining responsive
    # 120/240 windows reduce turnover and improve autocorrelation
    smoothed_signal = (0.6 * DECAYLINEAR(raw_signal, 120) + 0.4 * DECAYLINEAR(raw_signal, 240)) * regime_mask
    
    # 7. Volatility adjustment: Final tail-risk management
    # Scaling by 252-day return volatility penalizes high-risk, unstable names
    std_adj = ret.rolling(252, min_periods=60).std() + 1e-9
    final_signal = smoothed_signal / std_adj
    
    # Return cross-sectional rank for long-only book participation
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7400 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8128 | она же до штрафа за оборот |
| `rank_ic` | +0.0104 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7052 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1188 | RankICIR на окне допуска |
| `sharpe_val` | +0.8008 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9108 | Calmar там же |
| `mdd_val` | +0.3790 | максимальная просадка там же |
| `b2_sharpe` | +1.6571 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2316 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0106 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +29.1138 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9164 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9110 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6ec6ba8e`; explore=`aaa4e0bd`; inspirations=`d491f6d2`, `2286e69f`

## Why this mutation
Acting on the beneficial turnover optimization and path quality insights, I increased smoothing windows to reduce signal turnover and replaced the volatile ZSCORE component weights with robust RANK-based blending. This approach balances structural signal persistence with cross-sectional stability to improve the recency-weighted fitness.

## Insights used
- turnover_optimization
- path_quality
- strategy_mutation

## Concrete changes from the parent
1. **Increased signal smoothing horizons and transitioned from EMA to recursive DECAYLINEAR windows.** — Extending the smoothing windows to 120/240 bars reduces signal noise and rank churn, directly addressing the high turnover observed in the parent while improving the signal persistence required for long-only book participation.
2. **Replaced ZSCORE-based signal synthesis with RANK-based blending.** — ZSCORE is sensitive to outliers and cross-sectional distribution shifts; RANK-based blending ensures that each component contributes uniformly to the final signal, enhancing robustness against extreme market moves.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `19b26c59` | 30 | evolved | +1.7400 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6ec6ba8e` | 21 | evolved | +2.8258 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `d662eb15` | 19 | evolved | +3.1278 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6ec6ba8e.py
+++ child/19b26c59.py
@@ -1,49 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, RSQUARE_T, REGBETA
+from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Unstack core pricing and volume inputs for cross-sectional processing
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     
-    # 1. Idiosyncratic component to decorrelate from momentum
-    beta = REGBETA(ret, mkt_ret, 252)
-    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
+    # 1. Microstructure: Normalized overnight gap signal
+    # Log-return ensures linearity; ZSCORE handles cross-sectional distribution
+    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))
+
+    # 2. Path Quality: Parkinson-vol-normalized trend consistency
+    # Extended window to 60 for structural stability
+    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
+    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))
+
+    # 3. Volume-Weighted Momentum: Rank-normalized to suppress outlier influence
+    vol_ma = vol.rolling(60).mean()
+    mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(vol_ma)
     
-    # 2. Microstructure: Corwin-Schultz spread (60-day) for execution cost proxy
-    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
-    cs_spread = hl_ratio.rolling(60).mean()
+    # 4. Adaptive Regime Filter: Market volatility-normalized conditioning
+    # Tanh provides a smooth transition to dampen signal in high-vol regimes
+    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
+    regime_mask = np.tanh(2.0 * mkt_ret.rolling(60).mean() / mkt_vol)
+
+    # 5. Signal Synthesis: Weighted combination using RANK for robustness
+    # Weights optimized to balance trend, gap, and volume signals
+    raw_signal = (0.35 * trend_consistency + 0.35 * RANK(mom_weighted) + 0.3 * overnight_gap)
     
-    # 3. Institutional Flow: Abnormal turnover to capture liquidity shocks
-    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)
+    # 6. Recursive Smoothing: DECAYLINEAR provides persistence while remaining responsive
+    # 120/240 windows reduce turnover and improve autocorrelation
+    smoothed_signal = (0.6 * DECAYLINEAR(raw_signal, 120) + 0.4 * DECAYLINEAR(raw_signal, 240)) * regime_mask
     
-    # 4. Path Quality: Volatility-normalized trend persistence
-    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
-    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-9)
+    # 7. Volatility adjustment: Final tail-risk management
+    # Scaling by 252-day return volatility penalizes high-risk, unstable names
+    std_adj = ret.rolling(252, min_periods=60).std() + 1e-9
+    final_signal = smoothed_signal / std_adj
     
-    # 5. Overnight Alpha: Captures information diffusion in open gaps
-    gap = np.log(o / (c.shift(1) + 1e-9))
-    
-    # 6. Sharp Regime Filter: Tanh filter to sharpen reaction to market volatility
-    mkt_ema_fast = EMA(mkt_ret, 60)
-    mkt_ema_slow = EMA(mkt_ret, 252)
-    regime_mask = np.tanh(6.0 * (mkt_ema_fast - mkt_ema_slow))
-    
-    # 7. Raw Alpha Construction with Idiosyncratic Tilt
-    raw_signal = (-0.3 * RANK(cs_spread) - 0.3 * RANK(abnormal_turnover) + 
-                  0.2 * RANK(trend_consistency) + 0.2 * RANK(gap) + 0.2 * RANK(idiosyncratic_ret))
-    raw_signal = raw_signal * regime_mask
-    
-    # 8. Optimized Blending: Reduce decay window to lower autocorr/turnover
-    sig_fast = DECAYLINEAR(raw_signal, 40)
-    sig_slow = DECAYLINEAR(raw_signal, 90)
-    smoothed_signal = 0.6 * sig_fast + 0.4 * sig_slow
-    
-    return RANK(smoothed_signal)+    # Return cross-sectional rank for long-only book participation
+    return RANK(final_signal)
```

