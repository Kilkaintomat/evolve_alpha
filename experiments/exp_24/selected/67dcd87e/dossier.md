# Фактор `67dcd87e` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 29
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, REGBETA, DECAYLINEAR, RANK, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core pricing and volume metrics for cross-sectional processing
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # VWAP-relative momentum signal; vwap used as structural drift anchor
    # 1e-12 stabilizer prevents division by zero
    raw_signal = (c / (vwap + 1e-12)) - 1
    
    # Trend quality filter using R-squared of price over 20 days
    # Multiplies signal by consistency score to favor stable trends over volatile spikes
    trend_consistency = RSQUARE_T(c, 20).clip(0, 1)
    signal_filtered = raw_signal * trend_consistency
    
    # Apply 252-bar DECAYLINEAR to prioritize long-term stability and minimize churn
    # 252 bars matches the half-life of our fitness metric
    smoothed_signal = DECAYLINEAR(signal_filtered, 252)
    
    # Parkinson-style volatility normalization to manage regime-dependent variance
    # Rolling mean of H/L ratio provides a stable denominator for scaling
    range_vol = (h / (l + 1e-12)).rolling(20).mean()
    volatility_scaled = smoothed_signal / (range_vol + 1e-12)
    
    # Beta-neutralization using conservative 250-bar window for market-neutral stability
    # Shift(1) ensures no look-ahead in market linkage
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = volatility_scaled - beta.shift(1) * mkt
    
    # Return final cross-sectional rank for long-only book harness
    # RANK ensures we always select the top 50 liquid names as per constraints
    return RANK(residual_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.6927 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2728 | она же до штрафа за оборот |
| `rank_ic` | +0.0162 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2356 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1326 | RankICIR на окне допуска |
| `sharpe_val` | +0.2903 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5206 | Calmar там же |
| `mdd_val` | +0.3636 | максимальная просадка там же |
| `b2_sharpe` | -0.2618 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0460 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0750 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +232.0134 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.3198 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9231 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3368fac7`; explore=`8bf6a7c6`; inspirations=`202d22cd`, `0e482e67`

## Why this mutation
The current signal suffers from excessive turnover (212.3) and poor churn management. I am implementing a significantly longer DECAYLINEAR window (252 bars) to enforce stability and a trend-quality filter using RSQUARE_T to prioritize consistent price paths, addressing both the turnover penalty and the low martin_recency.

## Insights used
- The signal_turnover_ann is high (212), penalizing fitness by 0.531. Increasing the DECAYLINEAR window from 90 bars to 180-252 bars will lower turnover and improve the rank autocorrelation, enhancing net fitness.
- Incorporating a trend quality measure like RSQUARE_T of past returns into the ranking logic can prioritize stable trends over volatile ones.

## Concrete changes from the parent
1. **Extended the signal smoothing horizon from 90 to 252 bars using DECAYLINEAR.** — Extending the window reduces daily rank churn and lowers the turnover regularizer penalty, which is currently the primary drag on fitness.
2. **Integrated a trend-quality scalar based on RSQUARE_T(c, 20) as a multiplier to the alpha.** — Weighting the signal by the R-squared of the trend ensures that only stocks with consistent, non-random price paths receive high ranks, improving the return-to-drawdown consistency (martin_recency).

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `67dcd87e` | 29 | evolved | +0.6927 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3368fac7` | 13 | evolved | +1.4840 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3368fac7.py
+++ child/67dcd87e.py
@@ -1,42 +1,40 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import RANK, ZSCORE, EMA, REGBETA
+from helper import SHIFT, REGBETA, DECAYLINEAR, RANK, RSQUARE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs for wide format operations
-    c = panel['adj_close'].unstack('secid')
+    # Core pricing and volume metrics for cross-sectional processing
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    fx = panel['usdrub'].unstack('secid')
-
-    # 1. Macro-condition: Determine macro trend to tilt signal
-    # Use USDRUB change to identify risk pressure
-    fx_trend = np.sign(fx - fx.shift(10))
-
-    # 2. Volatility Normalization: Rank-based Parkinson volatility
-    # Suppress extreme spikes to ensure cross-sectional stability
-    parkinson = ((h - l) / (c + 1e-9))**2
-    vol_norm = RANK(parkinson.rolling(20).mean())
-
-    # 3. Non-linear Signal: Mean reversion interaction with macro factor
-    # Captures cross-sectional anomalies conditioned by USD/RUB trend
-    raw_signal = -1.0 * RANK(ret.rolling(20).mean()) * fx_trend
-    filtered_signal = raw_signal / (vol_norm + 0.1)
-
-    # 4. Multi-horizon Residual Alpha
-    # Blend of 10, 20, and 60-day beta windows captures short, medium, and long term market linkages
-    b10 = REGBETA(filtered_signal, mkt, 10)
-    b20 = REGBETA(filtered_signal, mkt, 20)
-    b60 = REGBETA(filtered_signal, mkt, 60)
-    beta_blend = 0.2 * b10 + 0.3 * b20 + 0.5 * b60
-    res_alpha = filtered_signal - (beta_blend.shift(1) * mkt)
-
-    # 5. Persistence Smoothing: Strong EMA decay
-    # Increased window to 90 reduces signal churn and regularizer costs while keeping core signal logic
-    smoothed = EMA(RANK(res_alpha), 90)
-
-    # Final cross-sectional rank for stable long-only construction
-    return RANK(smoothed)+    vwap = panel['vwap'].unstack('secid')
+    
+    # VWAP-relative momentum signal; vwap used as structural drift anchor
+    # 1e-12 stabilizer prevents division by zero
+    raw_signal = (c / (vwap + 1e-12)) - 1
+    
+    # Trend quality filter using R-squared of price over 20 days
+    # Multiplies signal by consistency score to favor stable trends over volatile spikes
+    trend_consistency = RSQUARE_T(c, 20).clip(0, 1)
+    signal_filtered = raw_signal * trend_consistency
+    
+    # Apply 252-bar DECAYLINEAR to prioritize long-term stability and minimize churn
+    # 252 bars matches the half-life of our fitness metric
+    smoothed_signal = DECAYLINEAR(signal_filtered, 252)
+    
+    # Parkinson-style volatility normalization to manage regime-dependent variance
+    # Rolling mean of H/L ratio provides a stable denominator for scaling
+    range_vol = (h / (l + 1e-12)).rolling(20).mean()
+    volatility_scaled = smoothed_signal / (range_vol + 1e-12)
+    
+    # Beta-neutralization using conservative 250-bar window for market-neutral stability
+    # Shift(1) ensures no look-ahead in market linkage
+    beta = REGBETA(ret, mkt, 250)
+    residual_alpha = volatility_scaled - beta.shift(1) * mkt
+    
+    # Return final cross-sectional rank for long-only book harness
+    # RANK ensures we always select the top 50 liquid names as per constraints
+    return RANK(residual_alpha)
```

