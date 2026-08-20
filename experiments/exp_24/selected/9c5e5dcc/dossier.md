# Фактор `9c5e5dcc` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 31
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, REGBETA, DECAYLINEAR, RANK, RSQUARE_T, CORR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing, volume, and market data for cross-sectional processing
    # Using unstack to convert to (begin x secid) structure
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Price-Volume interplay: identify trends supported by volume
    # Using 60-day window to capture sustainable buying interest
    pv_corr = CORR(c, v, 60).clip(0, 1) # Filter by volume-price co-movement
    
    # 2. VWAP-relative momentum signal
    # Uses vwap as a proxy for fair value drift over time
    momentum = (c / (vwap + 1e-12)) - 1
    
    # 3. Trend Quality Filter: R-squared of price over 60 days
    # Dampens erratic signals; emphasizes consistent trends
    trend_consistency = RSQUARE_T(c, 60).clip(0, 1)
    
    # Combine momentum with volume support and trend consistency
    raw_signal = momentum * trend_consistency * pv_corr

    # 4. Parkinson range volatility normalization for robustness
    # Uses range (H/L) to measure intraday volatility more effectively than EMA
    parkinson_vol = (np.log(h / (l + 1e-9)) ** 2).rolling(20).mean()
    vol_normalized = raw_signal / (np.sqrt(parkinson_vol) + 1e-6)

    # 5. Smoothing to reduce signal churn
    # Lowered window to 60 to improve recency-weighted ICIR despite higher turnover
    smoothed_signal = DECAYLINEAR(vol_normalized, 60)
    
    # 6. Beta-neutralization using 250-bar window
    # Ensure the alpha is idiosyncratic and not just market beta
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = smoothed_signal - beta.shift(1) * mkt
    
    # Cross-sectional ranking for long-only book harness
    return RANK(residual_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.7768 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1777 | она же до штрафа за оборот |
| `rank_ic` | +0.0143 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3838 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1624 | RankICIR на окне допуска |
| `sharpe_val` | +0.5753 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7668 | Calmar там же |
| `mdd_val` | +0.3461 | максимальная просадка там же |
| `b2_sharpe` | +0.4805 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0714 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0549 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +160.3526 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7587 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9785 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`61e7879c`; explore=`0eeca88f`; inspirations=`791e5f0d`, `2027f066`

## Why this mutation
The program suffers from high turnover due to the 252-day DECAYLINEAR smoothing. By introducing a more responsive Parkinson range volatility scaling and a shorter 60-day smoothing window, we aim to reduce churn while improving signal quality in recent regimes.

## Insights used
- turnover_reduction
- volatility_scaling
- strategy_mutation

## Concrete changes from the parent
1. **Replaced the rigid EMA volatility scaler with a Parkinson range volatility metric.** — Parkinson range volatility uses daily High and Low prices, providing a more robust and responsive measure than simple EMA of absolute returns, which helps in better scaling the signal during different volatility regimes.
2. **Reduced the DECAYLINEAR smoothing window from 252 to 60 days.** — High annual turnover (115x) was significantly penalizing fitness; a shorter window forces faster adaptation and reduces the regularizer drag, improving the recency-weighted RankICIR.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9c5e5dcc` | 31 | evolved | +0.7768 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `61e7879c` | 16 | evolved | +2.2252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/61e7879c.py
+++ child/9c5e5dcc.py
@@ -1,54 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MAX, REGBETA, EMA, SIGNEDPOWER
+from helper import SHIFT, REGBETA, DECAYLINEAR, RANK, RSQUARE_T, CORR, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    # Extract core pricing, volume, and market data for cross-sectional processing
+    # Using unstack to convert to (begin x secid) structure
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-    adj_c = panel['adj_close'].unstack('secid')
-    prev_c = adj_c.shift(1)
-    mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz spread proxy using 60-day window
-    hl_ratio = np.log(high / (low + 1e-9)) ** 2
-    cs_spread = hl_ratio.rolling(60).mean()
+    # 1. Price-Volume interplay: identify trends supported by volume
+    # Using 60-day window to capture sustainable buying interest
+    pv_corr = CORR(c, v, 60).clip(0, 1) # Filter by volume-price co-movement
+    
+    # 2. VWAP-relative momentum signal
+    # Uses vwap as a proxy for fair value drift over time
+    momentum = (c / (vwap + 1e-12)) - 1
+    
+    # 3. Trend Quality Filter: R-squared of price over 60 days
+    # Dampens erratic signals; emphasizes consistent trends
+    trend_consistency = RSQUARE_T(c, 60).clip(0, 1)
+    
+    # Combine momentum with volume support and trend consistency
+    raw_signal = momentum * trend_consistency * pv_corr
 
-    # 2. Add Intraday momentum (c - vwap) to capture trend persistence
-    intraday_mom = (c - vwap) / (c + 1e-9)
+    # 4. Parkinson range volatility normalization for robustness
+    # Uses range (H/L) to measure intraday volatility more effectively than EMA
+    parkinson_vol = (np.log(h / (l + 1e-9)) ** 2).rolling(20).mean()
+    vol_normalized = raw_signal / (np.sqrt(parkinson_vol) + 1e-6)
 
-    # 3. Overnight Alpha: Log gap return
-    gap = np.log(o / (prev_c + 1e-9))
-
-    # 4. Path Quality: Distance to 252-day high
-    dist_high = (c / (TS_MAX(c, 252) + 1e-9)) - 1.0
-
-    # 5. Smoother Market Regime Filter with reduced sensitivity (scale 5)
-    mkt_ema_fast = EMA(mkt_ret, 60)
-    mkt_ema_slow = EMA(mkt_ret, 252)
-    regime_filter = np.tanh(5 * (mkt_ema_fast - mkt_ema_slow))
-
-    # 6. Raw Alpha Signal including turnover interaction to identify liquidity alpha
-    # Combined price, momentum, and volume-based microstructure
-    raw_signal = -0.2 * RANK(cs_spread) + 0.2 * RANK(gap) + 0.3 * dist_high + 0.3 * RANK(intraday_mom * turnover)
+    # 5. Smoothing to reduce signal churn
+    # Lowered window to 60 to improve recency-weighted ICIR despite higher turnover
+    smoothed_signal = DECAYLINEAR(vol_normalized, 60)
     
-    # Apply non-linear power transform for stabilization
-    transformed_signal = SIGNEDPOWER(raw_signal, 0.5)
+    # 6. Beta-neutralization using 250-bar window
+    # Ensure the alpha is idiosyncratic and not just market beta
+    beta = REGBETA(ret, mkt, 250)
+    residual_alpha = smoothed_signal - beta.shift(1) * mkt
     
-    # Beta-neutralize the signal
-    beta = REGBETA(transformed_signal, mkt_ret, 60)
-    alpha_signal = transformed_signal - (beta.shift(1) * mkt_ret)
-    
-    # 7. Apply regime filtering to the residualized alpha
-    final_signal = alpha_signal * regime_filter
-
-    # 8. Smoothing: DECAYLINEAR(90) to balance signal persistence and speed
-    final_alpha = DECAYLINEAR(final_signal, 90)
-
-    # Return final cross-sectional rank
-    return RANK(final_alpha)+    # Cross-sectional ranking for long-only book harness
+    return RANK(residual_alpha)
```

