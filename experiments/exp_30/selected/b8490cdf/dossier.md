# Фактор `b8490cdf` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Beta-neutralization to isolate idiosyncratic alpha using a 250-bar window
    # This removes market-beta noise from the return signal
    beta = REGBETA(ret, mkt, 250)
    resid_ret = ret - (SHIFT(beta, 1) * mkt)
    
    # Intraday-overnight reversal mechanism: -((Open/Close_prev) + (Close/Open))
    # This captures mean reversion from overnight gaps and intraday moves
    reversal = -((o / SHIFT(c, 1) - 1) + (c / o - 1))
    
    # Amihud-style liquidity conditioning: scale by relative trading cost
    # Using ZSCORE to normalize liquidity filter magnitude
    liq_cost = ZSCORE(abs(ret) / (val + 1e-9))
    
    # Combine the reversal signal with residual returns using additive rank-based logic
    # This avoids the instability of product interactions observed in the parent
    combined_signal = ZSCORE(reversal) + ZSCORE(resid_ret) - ZSCORE(liq_cost)
    
    # Apply 20-bar DECAYLINEAR to enforce a faster information horizon
    # This reduces signal turnover and better reflects short-term microstructure alpha
    smoothed_signal = DECAYLINEAR(combined_signal, 20)
    
    # Final cross-sectional ZSCORE to stabilize relative ranking
    # and ensure robustness for the long-only portfolio construction
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.2646 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1510 | она же до штрафа за оборот |
| `rank_ic` | +0.0315 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +19.4597 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2538 | RankICIR на окне допуска |
| `sharpe_val` | +0.9246 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5149 | Calmar там же |
| `mdd_val` | +0.3733 | максимальная просадка там же |
| `b2_sharpe` | -2.7386 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.6057 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0117 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +2166.2 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7238 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8530 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`38a9a6fb`; explore=`aca1bf4b`; inspirations=`3b15289a`, `328fe90e`

## Why this mutation
The factor suffers from excessive signal turnover and persistence, likely due to a 60-bar decay window and unstable interaction terms. By replacing the product interaction with a rank-based additive combination and shortening the decay window to 20 bars, we directly address the high-turnover/high-autocorrelation issues while maintaining structural integrity.

## Insights used
- [strategy_mutation][harmful][high]: The signal incorporates a 60-bar mean of residual returns, which creates extreme persistence (factor_autocorr_raw=0.970). This causes high turnover costs that erode fitness. Shift to faster, lower-autocorrelation momentum mechanisms.
- [strategy_mutation][harmful][high]: Current signal decay (DECAYLINEAR(60)) is too slow given the high signal turnover (214.7). Shorten the decay window to 5-10 bars to better match the intraday alpha decay horizon.
- [matrix_reinitialization][fragile][medium]: The combined_signal product interaction is unstable. Using division or additive rank-based combination might improve cross-sectional ordering robustness and reduce the impact of outliers in the liq_cost term.

## Concrete changes from the parent
1. **Replaced product-based signal combination with rank-based additive logic; specifically, transformed reversal and residual components to ZSCORES before summing them.** — Product interactions are hyper-sensitive to outliers in either term, leading to unstable signal values. Adding ZSCORES ensures both components contribute proportionally to the final ranking, increasing robustness.
2. **Reduced the DECAYLINEAR smoothing window from 60 to 20 bars.** — A 60-bar window induced excessive signal persistence (autocorrelation 0.97), leading to high turnover penalties. A 20-bar window allows the factor to capture intraday and short-term microstructure shifts more responsively.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b8490cdf` | 7 | evolved | -2.2646 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `38a9a6fb` | 5 | evolved | -0.0284 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `91deef92` | 2 | evolved | -0.3526 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `96233962` | 1 | seed | -0.7173 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/38a9a6fb.py
+++ child/b8490cdf.py
@@ -1,44 +1,36 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA, LOG
+from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking necessary price and volume metrics
+    # Unstacking to wide format for cross-sectional operations
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    v = panel['vwap'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    val = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     
-    # Beta-neutralization: compute trailing 250-bar beta to isolate idiosyncratic returns
-    # This addresses the lack of beta-neutral skill in previous iterations
+    # Beta-neutralization to isolate idiosyncratic alpha using a 250-bar window
+    # This removes market-beta noise from the return signal
     beta = REGBETA(ret, mkt, 250)
-    resi_ret = ret - beta.shift(1) * mkt
+    resid_ret = ret - (SHIFT(beta, 1) * mkt)
     
-    # Calculate components of reversal: overnight gap and intraday pressure
-    # These capture microstructure inefficiencies that revert over time
-    overnight_ret = (o / SHIFT(c, 1)) - 1
-    intraday_pressure = (c / v) - 1
+    # Intraday-overnight reversal mechanism: -((Open/Close_prev) + (Close/Open))
+    # This captures mean reversion from overnight gaps and intraday moves
+    reversal = -((o / SHIFT(c, 1) - 1) + (c / o - 1))
     
-    # Base reversal signal combined with robust liquidity weighting
-    # Log-transforming value makes the filter less sensitive to volume outliers
-    raw_alpha = - (overnight_ret + intraday_pressure + resi_ret)
-    liquidity_filter = (ret.abs() / (LOG(val + 1) + 1))
+    # Amihud-style liquidity conditioning: scale by relative trading cost
+    # Using ZSCORE to normalize liquidity filter magnitude
+    liq_cost = ZSCORE(abs(ret) / (val + 1e-9))
     
-    # Parkinson Volatility conditioning
-    # Use a clamped log-transformed range to penalize instability
-    parkinson_vol = LOG(h / (l + 1e-9) + 1)**2
-    conditioned_alpha = (raw_alpha * liquidity_filter) / (parkinson_vol + 1e-3)
+    # Combine the reversal signal with residual returns using additive rank-based logic
+    # This avoids the instability of product interactions observed in the parent
+    combined_signal = ZSCORE(reversal) + ZSCORE(resid_ret) - ZSCORE(liq_cost)
     
-    # Rank-transform before smoothing to ensure robust cross-sectional distribution
-    ranked_alpha = ZSCORE(conditioned_alpha)
+    # Apply 20-bar DECAYLINEAR to enforce a faster information horizon
+    # This reduces signal turnover and better reflects short-term microstructure alpha
+    smoothed_signal = DECAYLINEAR(combined_signal, 20)
     
-    # Increased decay window (120 bars) to force signal persistence
-    # This directly addresses high turnover and improves signal-to-noise ratio
-    smoothed_alpha = DECAYLINEAR(ranked_alpha, 120)
-    
-    # Final cross-sectional normalization
-    return ZSCORE(smoothed_alpha)+    # Final cross-sectional ZSCORE to stabilize relative ranking
+    # and ensure robustness for the long-only portfolio construction
+    return ZSCORE(smoothed_signal)
```

