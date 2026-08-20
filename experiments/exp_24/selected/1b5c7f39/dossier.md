# Фактор `1b5c7f39` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, SIGNEDPOWER, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Decomposition: Overnight gap and Intraday momentum
    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
    intraday_ret = (c - o) / (o + 1e-9)
    
    # 2. Beta-neutral residual return (60-day window)
    beta = REGBETA(ret, mkt_ret, 60)
    alpha_ret = ret - beta.shift(1) * mkt_ret
    
    # 3. Microstructure signals
    exec_pressure = (c - vwap) / (c + 1e-9)
    impact_bias = (val / (vol + 1e-9)) / (c + 1e-9)
    
    # Non-linear combination using SIGNEDPOWER to emphasize high-conviction moves
    raw_signal = (SIGNEDPOWER(ZSCORE(exec_pressure), 1.5) + 
                  SIGNEDPOWER(ZSCORE(alpha_ret), 1.5) + 
                  SIGNEDPOWER(ZSCORE(overnight_gap), 1.5) - 
                  SIGNEDPOWER(ZSCORE(impact_bias), 1.5))
    
    # 4. Regime-adaptive scaling factor based on USDRUB trend to improve Martin recency
    # This dampens signals during macro-volatile periods (regime-adaptive filter)
    fx_trend = TS_MEAN(usdrub.pct_change(10), 20)
    regime_mask = 1.0 / (1.0 + abs(fx_trend))
    
    # 5. Parkinson range volatility (20-day window)
    parkinson_vol = (np.log(h / (lo + 1e-9))**2).rolling(20).mean()
    
    # Apply scaling, smoothing, and regime adjustment
    # DECAYLINEAR(75) stabilizes churn and balances turnover regularizer penalty
    adaptive = (raw_signal * regime_mask) / (parkinson_vol + 1e-9)
    smoothed = DECAYLINEAR(adaptive, 75)
    
    # Final cross-sectional rank for long-only eligibility
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7421 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7744 | она же до штрафа за оборот |
| `rank_ic` | +0.0224 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.6533 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2353 | RankICIR на окне допуска |
| `sharpe_val` | +0.7642 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0973 | Calmar там же |
| `mdd_val` | +0.2633 | максимальная просадка там же |
| `b2_sharpe` | +0.8025 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1194 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0477 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +12.9262 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9986 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9737 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`f61b95f3`; explore=`dfab20f2`; inspirations=`d54947c2`, `9befcc03`

## Why this mutation
The current mechanism relies on an overly rigid Z-score summation and a slow decay window that generates high turnover and suboptimal recency-weighted Martin ratios. I introduced non-linear scaling via SIGNEDPOWER and adjusted the smoothing decay to balance turnover reduction with signal responsiveness, directly addressing the identified rigidities in the lineage.

## Insights used
- The signal combines flow divergence, gaps, and residual returns linearly. While effective, the component weighting (div+gap)/(vol+eps) + resid is rigid. Introduce non-linear scaling using SIGNEDPOWER to better capture extreme price-volume interactions.
- Signal turnover is 52.9, significantly higher than the typical <20-30 for slow factors. Increase the DECAYLINEAR window from 45 to 60-90 to stabilize signal churn and reduce the turnover regularizer penalty.
- Martin recency is poor (-1.671), indicating inconsistent performance across blocks. The mechanism lacks regime-adaptive filtering; introduce a conditional weight based on RUONIA or USDRUB trend to dampen signals during macro-volatile periods.

## Concrete changes from the parent
1. **Replaced linear summation of Z-scored components with a non-linear combination using SIGNEDPOWER to amplify high-conviction signals and dampen noise.** — Linear combinations often wash out idiosyncratic signals by averaging out divergent movements; SIGNEDPOWER preserves the directional sign while providing sensitivity to larger price/volume anomalies.
2. **Increased the DECAYLINEAR smoothing window from 45/20 to 75 bars to stabilize signal churn and lower annual turnover.** — High turnover incurs a direct fitness penalty; increasing the window stabilizes the rank order, reducing the turnover regularizer while maintaining the core informational signal.
3. **Added a regime-adaptive scaling factor based on the 20-day trend of USDRUB.** — The poor Martin recency suggests instability across macro regimes; scaling by FX trends dampens signal exposure during volatile periods, improving consistency across sub-windows.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1b5c7f39` | 7 | evolved | +2.7421 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f61b95f3` | 4 | evolved | +2.0446 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `2313b27b` | 2 | evolved | +2.1194 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f61b95f3.py
+++ child/1b5c7f39.py
@@ -1,34 +1,52 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, TS_MEAN, EMA, DECAYLINEAR, REGBETA
+import numpy as np
+from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, SIGNEDPOWER, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel components
-    c = panel['close'].unstack('secid')
-    v = panel['vwap'].unstack('secid')
+    # Unstack core inputs to wide format for cross-sectional processing
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = c.shift(1)
+    vwap = panel['vwap'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Decomposition: Overnight gap and Intraday momentum
+    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
+    intraday_ret = (c - o) / (o + 1e-9)
     
-    # 1. Beta-neutralization: Remove market beta to focus on idiosyncratic residual return
-    beta = REGBETA(ret, mkt_ret, 252)
-    res_ret = ret - beta.shift(1) * mkt_ret
+    # 2. Beta-neutral residual return (60-day window)
+    beta = REGBETA(ret, mkt_ret, 60)
+    alpha_ret = ret - beta.shift(1) * mkt_ret
     
-    # 2. Institutional flow pressure: Close-to-VWAP divergence
-    div = (c - v) / v
+    # 3. Microstructure signals
+    exec_pressure = (c - vwap) / (c + 1e-9)
+    impact_bias = (val / (vol + 1e-9)) / (c + 1e-9)
     
-    # 3. Overnight Gap: Incorporate gap behavior as a distinct signal
-    gap = (o - c.shift(1)) / c.shift(1)
+    # Non-linear combination using SIGNEDPOWER to emphasize high-conviction moves
+    raw_signal = (SIGNEDPOWER(ZSCORE(exec_pressure), 1.5) + 
+                  SIGNEDPOWER(ZSCORE(alpha_ret), 1.5) + 
+                  SIGNEDPOWER(ZSCORE(overnight_gap), 1.5) - 
+                  SIGNEDPOWER(ZSCORE(impact_bias), 1.5))
     
-    # 4. Adaptive scaling: Volatility-adjusted range using EMA
-    range_vol = EMA((h - l) / c, 20)
+    # 4. Regime-adaptive scaling factor based on USDRUB trend to improve Martin recency
+    # This dampens signals during macro-volatile periods (regime-adaptive filter)
+    fx_trend = TS_MEAN(usdrub.pct_change(10), 20)
+    regime_mask = 1.0 / (1.0 + abs(fx_trend))
     
-    # 5. Combined Mechanism: Multi-factor signal combining residual return, flow divergence, and gap
-    # We use longer DECAYLINEAR to lower turnover and meet the autocorrelation target >= 0.9
-    raw_factor = (div + gap) / (range_vol + 1e-9) + res_ret
-    smoothed_factor = DECAYLINEAR(raw_factor, 45)
+    # 5. Parkinson range volatility (20-day window)
+    parkinson_vol = (np.log(h / (lo + 1e-9))**2).rolling(20).mean()
     
-    # Return the ranked cross-sectional factor
-    return RANK(smoothed_factor)+    # Apply scaling, smoothing, and regime adjustment
+    # DECAYLINEAR(75) stabilizes churn and balances turnover regularizer penalty
+    adaptive = (raw_signal * regime_mask) / (parkinson_vol + 1e-9)
+    smoothed = DECAYLINEAR(adaptive, 75)
+    
+    # Final cross-sectional rank for long-only eligibility
+    return RANK(smoothed)
```

