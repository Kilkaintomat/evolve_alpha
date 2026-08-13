# Фактор `4de9354a` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, SHIFT, TS_CORR, RSQUARE_T, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for efficient cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Overnight Gap: Sentiment signal for idiosyncratic overnight moves
    # Conditioned on market regime to ensure structural relevance
    gap = (o / SHIFT(c, 1)) - 1.0
    gap_regime = TS_CORR(gap, mkt_ret, 20)
    gap_signal = gap * gap_regime
    
    # 2. Faster Momentum: Use DECAYLINEAR(20) to capture short-term reversion/trend
    # Reduces signal lag compared to 60-day windows and improves autocorrelation
    fast_mom = DECAYLINEAR(ret, 20)
    
    # 3. Microstructure: Amihud liquidity proxy
    # Captures frictions (turnover per unit of price change) to differentiate from momentum
    amihud = turnover / (ret.abs() + 1e-6)
    
    # 4. Tail Risk Control: Parkinson volatility penalty
    # High range-based vol indicates potential tail risk; suppressing these improves Martin ratio
    parkinson = (h / l).apply(np.log).pow(2)
    
    # 5. Composite signal generation
    # Combine gap, fast momentum, trend strength, and liquidity metrics
    # All components are RANKed to ensure robust cross-sectional interaction
    raw_signal = RANK(fast_mom) + RANK(gap_signal) - RANK(parkinson) + RANK(amihud)
    
    # 6. Final normalization and smoothing
    # Use EMA to control final churn while remaining responsive to regime shifts
    return ZSCORE(EMA(raw_signal, 3))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6393 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9377 | она же до штрафа за оборот |
| `rank_ic` | +0.0194 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.3869 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2824 | RankICIR на окне допуска |
| `sharpe_val` | +1.2911 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4310 | Calmar там же |
| `mdd_val` | +0.3198 | максимальная просадка там же |
| `b2_sharpe` | +3.0158 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5507 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0916 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +119.3882 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8229 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`add72ed2`; explore=`626f90d2`; inspirations=`2d829e38`, `d824a586`

## Why this mutation
The prior structure was prone to excessive turnover and lacked tail-risk robustness. By replacing simple momentum with a decay-weighted trend and introducing an Amihud liquidity proxy, we improve both signal-to-noise ratio and structural diversity, directly addressing the turnover cost and martin_recency issues.

## Insights used
- Factor is overly slow (autocorr 0.943) leading to excessive turnover costs (16.5 bps). Replace the 60-day momentum with a faster, decay-weighted signal such as DECAYLINEAR(ret, 20).
- Negative martin_recency (-2.877) suggests poor tail-drawdown consistency. Introduce a vol-of-vol or range volatility (Parkinson) penalty to filter out unstable, high-variance stocks.
- Trend strength (RSQUARE_T) correlates with momentum. Introduce an Amihud liquidity proxy (turnover / abs(ret)) to differentiate the mechanism from pure momentum and improve style diversity.

## Concrete changes from the parent
1. **Replaced static 60-day momentum with a DECAYLINEAR(20) return signal to reduce lag and optimize turnover.** — High turnover metrics (66.0) were penalizing fitness. A faster, decay-weighted window reacts to recent returns more effectively without the stale memory of a 60-bar lookback.
2. **Introduced an Amihud illiquidity proxy (turnover / abs(ret)) as a cross-sectional filter.** — This differentiates the factor from pure momentum mechanisms and captures microstructure frictions that are less style-correlated, improving niche diversity.
3. **Added a Parkinson volatility penalty (LOG(high/low)^2) to filter out high-variance, unstable assets.** — Improving tail-drawdown consistency (martin_recency) requires penalizing stocks that exhibit extreme intraday range movements, which are often sources of poor risk-adjusted returns.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4de9354a` | 12 | evolved | +1.6393 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/add72ed2.py
+++ child/4de9354a.py
@@ -1,43 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, SHIFT, TS_CORR, SLOPE_T
+from helper import RANK, ZSCORE, EMA, SHIFT, TS_CORR, RSQUARE_T, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Unstack data for efficient cross-sectional processing
     adj_c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    val = panel['value'].unstack('secid').replace(0, 1e-6)
-    mkt = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-
-    # 1. Momentum: 60-day price change, liquidity-weighted to prioritize stable names
-    mom = (adj_c - SHIFT(adj_c, 60)) / (RANK(val) + 1e-6)
-
-    # 2. Overnight Gap with Regime Conditioning (Persistence)
-    # Check if the gap aligns with the market regime to filter structural alpha
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    
+    # 1. Overnight Gap: Sentiment signal for idiosyncratic overnight moves
+    # Conditioned on market regime to ensure structural relevance
     gap = (o / SHIFT(c, 1)) - 1.0
-    gap_persistence = TS_CORR(gap, mkt, 20)
-    gap_signal = gap * gap_persistence
-
-    # 3. Microstructure: Normalized Parkinson volatility
-    # Captured as ZSCORE to keep the signal within a standard range
-    parkinson_vol = ZSCORE(np.log(h / l)**2)
-
-    # 4. Macro-Interaction: Tilt signals based on the 22-day USDRUB trend
-    # This captures potential FX sensitivity in the broader Russian market
-    macro_trend = SLOPE_T(usdrub, 22)
-
-    # 5. Composite signal: Combine via RANK to ensure robust cross-sectional ordering
-    # Each component is ranked independently to prevent outlier dominance
-    raw_signal = RANK(mom) + RANK(gap_signal) - RANK(parkinson_vol)
+    gap_regime = TS_CORR(gap, mkt_ret, 20)
+    gap_signal = gap * gap_regime
     
-    # Apply macro-tilt to the composite to favor regimes where this mechanism persists
-    tilted_signal = raw_signal * RANK(macro_trend)
-
-    # 6. Smoothing: Use 4-bar EMA to improve signal responsiveness
-    # Reducing the window helps capture alpha faster while limiting excessive churn
-    return EMA(tilted_signal, 4)+    # 2. Faster Momentum: Use DECAYLINEAR(20) to capture short-term reversion/trend
+    # Reduces signal lag compared to 60-day windows and improves autocorrelation
+    fast_mom = DECAYLINEAR(ret, 20)
+    
+    # 3. Microstructure: Amihud liquidity proxy
+    # Captures frictions (turnover per unit of price change) to differentiate from momentum
+    amihud = turnover / (ret.abs() + 1e-6)
+    
+    # 4. Tail Risk Control: Parkinson volatility penalty
+    # High range-based vol indicates potential tail risk; suppressing these improves Martin ratio
+    parkinson = (h / l).apply(np.log).pow(2)
+    
+    # 5. Composite signal generation
+    # Combine gap, fast momentum, trend strength, and liquidity metrics
+    # All components are RANKed to ensure robust cross-sectional interaction
+    raw_signal = RANK(fast_mom) + RANK(gap_signal) - RANK(parkinson) + RANK(amihud)
+    
+    # 6. Final normalization and smoothing
+    # Use EMA to control final churn while remaining responsive to regime shifts
+    return ZSCORE(EMA(raw_signal, 3))
```

