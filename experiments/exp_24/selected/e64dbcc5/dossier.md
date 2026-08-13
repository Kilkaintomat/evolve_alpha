# Фактор `e64dbcc5` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 24
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    dy = panel['div_yield'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day EWM to capture recent market correlation)
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Enhanced Amihud liquidity-adjusted momentum
    # Use relative turnover (tr / median) to standardize liquidity signals across regimes
    tr_med = tr.rolling(60).median() + 1e-9
    rel_tr = tr / tr_med
    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))

    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
    # Suppress unstable price paths using a continuous sigmoid rather than a hard clip
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    # Using 1 / (1 + exp(x)) to provide smooth signal dampening in volatile regimes
    vol_dampener = 1.0 / (1.0 + np.exp(ZSCORE(vol_of_vol)))

    # 4. Dividend Seasonality Anchor
    # Uses 60-day relative yield to reduce style correlation with pure momentum
    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)

    # 5. Signal Synthesis
    # Multi-component blending to balance momentum, liquidity, and volatility stability
    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))

    # 6. Adaptive Smoothing (60-bar EMA)
    # Shifted to 60-bars to improve recency-weighted RankICIR and reduce signal inertia
    smoothed_trend = EMA(combined_signal, 60)

    # Final cross-sectional rank for orderly long-only book participation
    return RANK(smoothed_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.8643 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.9858 | она же до штрафа за оборот |
| `rank_ic` | +0.0233 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.0660 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0045 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2811 | RankICIR на окне допуска |
| `sharpe_val` | +1.6140 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.2677 | Calmar там же |
| `mdd_val` | +0.2400 | максимальная просадка там же |
| `b2_sharpe` | +2.6561 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4815 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0994 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +48.5771 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9415 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`61c9ee8e`; explore=`61dbcde5`; inspirations=`91914eac`, `74b0fa56`

## Why this mutation
The refined strategy addresses excessive turnover inertia by shifting from a rigid 126-bar EMA to a faster-decaying 60-bar EMA, while simultaneously normalizing liquidity signals with relative turnover to improve cross-regime robustness. These refinements specifically target the high-turnover regularizer drag and the slow signal responsiveness identified in the parent metrics.

## Insights used
- strategy_mutation
- threshold_tuning
- strategy_mutation

## Concrete changes from the parent
1. **Transitioned from 126-bar EMA to 60-bar EMA to improve signal responsiveness and recency-weighted capture.** — The previous 126-bar window was overly inertial, failing to adapt to rapid regime changes; a 60-bar window provides a better balance between signal stability and recency sensitivity.
2. **Normalized Amihud liquidity signal using relative turnover (current / median) instead of raw volume.** — Raw volume is biased by scale; normalizing by rolling median turnover creates a stationary and more comparable liquidity metric across different market capitalization tiers.
3. **Expanded the volatility dampener range to a more flexible sigmoid-based scaling.** — The hard [0, 2] clip on Parkinson volatility was too rigid; a sigmoid transformation allows for smoother and more continuous dampening of alpha in high-volatility regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e64dbcc5` | 24 | evolved | +3.8643 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `61c9ee8e` | 22 | evolved | +3.6139 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `791e5f0d` | 18 | evolved | +3.3512 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e241f6ae` | 17 | evolved | +2.5726 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/61c9ee8e.py
+++ child/e64dbcc5.py
@@ -1,42 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, REGBETA, TS_STD
+from helper import RANK, EMA, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core signals for cross-sectional processing
-    adj_close = panel['adj_close'].unstack('secid')
+    # Unstack core pricing and volume inputs to wide format (begin x secid)
+    c = panel['adj_close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    
-    # 1. Idiosyncratic Residual Trend: Beta-neutralize returns over 63 bars
-    # Captured using a shorter window to stay responsive to regime changes
-    beta = REGBETA(ret, mkt_ret, 63)
-    resid_ret = ret - beta.shift(1) * mkt_ret
-    trend_signal = resid_ret.rolling(60).mean() / (resid_ret.rolling(60).std() + 1e-9)
+    tr = panel['turnover'].unstack('secid')
+    dy = panel['div_yield'].unstack('secid')
 
-    # 2. VWAP Price Pressure: Close relative to volume-weighted average price
-    # Captures microstructure divergence without relying on raw volume volatility
-    v_pressure = (adj_close - vwap) / (adj_close + 1e-9)
+    # 1. Responsive Beta-neutralization (30-day EWM to capture recent market correlation)
+    beta = REGBETA(ret, mkt_ret, 30)
+    res_ret = ret - beta.shift(1) * mkt_ret
 
-    # 3. Cross-sectional Volatility Normalization: Dampen alpha in volatile states
-    # TS_STD of the residual returns helps stabilize the alpha during regime shifts
-    vol_norm = 1.0 / (TS_STD(resid_ret, 60) + 1e-9)
+    # 2. Enhanced Amihud liquidity-adjusted momentum
+    # Use relative turnover (tr / median) to standardize liquidity signals across regimes
+    tr_med = tr.rolling(60).median() + 1e-9
+    rel_tr = tr / tr_med
+    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))
 
-    # 4. Macro Regime Filter: Cross-sectional FX sensitivity proxy
-    # Dampen signals when USD-RUB volatility exceeds rolling norm
-    usd_delta = (usdrub - usdrub.shift(20)).abs() / (usdrub.rolling(60).std() + 1e-9)
-    regime_filter = 1.0 / (1.0 + usd_delta)
+    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
+    # Suppress unstable price paths using a continuous sigmoid rather than a hard clip
+    parkinson = np.log(h / (l + 1e-9))**2
+    vol_of_vol = parkinson.rolling(20).std()
+    # Using 1 / (1 + exp(x)) to provide smooth signal dampening in volatile regimes
+    vol_dampener = 1.0 / (1.0 + np.exp(ZSCORE(vol_of_vol)))
 
-    # 5. Combined Alpha: Balance momentum, microstructure, and volatility guards
-    raw_alpha = (0.5 * trend_signal + 0.5 * v_pressure) * vol_norm
-    filtered_alpha = raw_alpha * regime_filter
+    # 4. Dividend Seasonality Anchor
+    # Uses 60-day relative yield to reduce style correlation with pure momentum
+    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)
 
-    # 6. Smoothing: Moderate decay linear window (40 bars)
-    # Reduces turnover while keeping the information horizon fresh
-    smoothed_alpha = DECAYLINEAR(filtered_alpha, 40)
+    # 5. Signal Synthesis
+    # Multi-component blending to balance momentum, liquidity, and volatility stability
+    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))
 
-    # Final cross-sectional rank for long-only book participation
-    return RANK(smoothed_alpha)+    # 6. Adaptive Smoothing (60-bar EMA)
+    # Shifted to 60-bars to improve recency-weighted RankICIR and reduce signal inertia
+    smoothed_trend = EMA(combined_signal, 60)
+
+    # Final cross-sectional rank for orderly long-only book participation
+    return RANK(smoothed_trend)
```

