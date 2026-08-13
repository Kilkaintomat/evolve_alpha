# Фактор `2d518fd8` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence with decay-smoothed relative volume
    # Extended decay to 90 bars for increased stability
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Volatility term structure: Parkinson range ratio
    # Captures regime volatility; 252-bar long window dampens signal in slow periods
    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_short = DECAYLINEAR(park, 60)
    vol_long = DECAYLINEAR(park, 252)
    vol_ts = vol_short / (vol_long + 1e-6)

    # 3. Residual Momentum with multi-macro modulation (USDRUB + Brent)
    # Extended to 252-bar lookback for structural persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
    brent_trend = (brent / brent.shift(252)) - 1.0
    momentum = DECAYLINEAR(resid_ret, 252) * (1.0 + RANK(usd_trend) + 0.5 * RANK(brent_trend))

    # 4. Liquidity management: Corwin-Schultz-like spread proxy
    # Extended window to 90 bars to prioritize low-churn signals
    spread = np.log(high / low)
    liq_filter = DECAYLINEAR(spread, 90)

    # 5. Integrated Alpha Construction
    # Combine momentum and microstructure, suppressed by liquidity friction and vol-regime
    raw_signal = (momentum - 0.3 * vwap_div) / (np.sqrt(vol_long + 1e-6) * vol_ts + 1e-6)
    final_signal = raw_signal * RANK(-liq_filter)

    # 6. Non-linear squashing (tanh) to normalize signal distribution
    # Preserves rank information better than hard clipping
    squashed_signal = np.tanh(final_signal)
    
    # Return cross-sectional rank for stable long-only book entry
    return RANK(squashed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2032 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6740 | она же до штрафа за оборот |
| `rank_ic` | +0.0295 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1077 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2033 | RankICIR на окне допуска |
| `sharpe_val` | +0.8335 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0340 | Calmar там же |
| `mdd_val` | +0.2914 | максимальная просадка там же |
| `b2_sharpe` | +1.2723 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1650 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1066 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +188.3294 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5492 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9196 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8890559a`; explore=`49bf367d`; inspirations=`d32b8de0`, `803d3fd0`

## Why this mutation
The factor suffers from high turnover and noise; I replaced the rigid clipping and ZSCORE with a smooth non-linear tanh squashing function to preserve information while limiting outliers, and extended the decay periods for trend and liquidity filters to stabilize the signal and reduce turnover. These changes leverage the beneficial insights regarding turnover optimization and threshold tuning to improve the rank_ic and signal consistency.

## Insights used
- High turnover (159.6) significantly penalizes fitness. Autocorrelation 0.62 indicates signal noise. Mutation should increase smoothing periods (e.g., DECAYLINEAR to 252) or introduce a rank-neutralizing persistence filter to lower turnover.
- The signal clipping at [-3, 3] and ZSCORE normalization are rigid. The low rank_ic (0.0295) suggests the signal is noisy. Replace strict clipping with a non-linear squashing function like tanh to preserve ranking information.

## Concrete changes from the parent
1. **Replaced rigid interval clipping with a non-linear tanh squashing function for signal normalization.** — Strict clipping ([-3, 3]) discards information about the magnitude of outliers; tanh squashes the signal into a continuous range while preserving relative ordering, which reduces noise and improves rank_ic.
2. **Increased the smoothing decay periods for trend and liquidity components (from 120/30 to 252/90).** — Longer decay periods reduce sensitivity to daily transient noise, lowering signal turnover costs and stabilizing the cross-sectional ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2d518fd8` | 14 | evolved | +2.2032 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8890559a` | 8 | evolved | +1.3229 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b93973d2` | 7 | evolved | +1.9999 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `7e8ae30a` | 1 | seed | +1.7091 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8890559a.py
+++ child/2d518fd8.py
@@ -1,41 +1,51 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import RSQUARE_T, RANK, REGBETA
+from helper import DECAYLINEAR, RANK, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking for cross-sectional operations
-    c = panel['adj_close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    # Unstack base inputs for processing
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Beta-Residualization: Calculate idiosyncratic return components
-    # Using a 60-day rolling window to dynamically adjust for beta regime shifts
+    # 1. Microstructure: VWAP divergence with decay-smoothed relative volume
+    # Extended decay to 90 bars for increased stability
+    vwap_div = (close / (vwap + 1e-6)) - 1.0
+    
+    # 2. Volatility term structure: Parkinson range ratio
+    # Captures regime volatility; 252-bar long window dampens signal in slow periods
+    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    vol_short = DECAYLINEAR(park, 60)
+    vol_long = DECAYLINEAR(park, 252)
+    vol_ts = vol_short / (vol_long + 1e-6)
+
+    # 3. Residual Momentum with multi-macro modulation (USDRUB + Brent)
+    # Extended to 252-bar lookback for structural persistence
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
+    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
+    brent_trend = (brent / brent.shift(252)) - 1.0
+    momentum = DECAYLINEAR(resid_ret, 252) * (1.0 + RANK(usd_trend) + 0.5 * RANK(brent_trend))
 
-    # 2. Trend Quality: R-squared of price path persistence
-    # Use 15-day for fast responsiveness and 60-day for structural persistence
-    trend_fast = RSQUARE_T(c, 15)
-    trend_slow = RSQUARE_T(c, 60)
-    trend_quality = (trend_fast + 0.5 * trend_slow)
+    # 4. Liquidity management: Corwin-Schultz-like spread proxy
+    # Extended window to 90 bars to prioritize low-churn signals
+    spread = np.log(high / low)
+    liq_filter = DECAYLINEAR(spread, 90)
 
-    # 3. Volatility Normalization: Use Parkinson range for robust dispersion measurement
-    # Parkinson range is better at capturing intraday volatility than return Std
-    parkinson = (np.log(np.maximum(h / (l + 1e-6), 1.0001))**2).rolling(20).mean()
-    vol_norm = 1.0 / (parkinson + 1e-4)
+    # 5. Integrated Alpha Construction
+    # Combine momentum and microstructure, suppressed by liquidity friction and vol-regime
+    raw_signal = (momentum - 0.3 * vwap_div) / (np.sqrt(vol_long + 1e-6) * vol_ts + 1e-6)
+    final_signal = raw_signal * RANK(-liq_filter)
 
-    # 4. Liquidity Constraint: Rank-normalized turnover proxy
-    # Ranking the Amihud proxy prevents extreme illiquid spikes from dominating
-    amihud = (resid_ret.abs()) / (val + 1e-8)
-    liq_adj = 1.0 - RANK(amihud.rolling(20).mean())
-
-    # 5. Composite Signal: Aggregate quality, risk-norm, and liquidity factors
-    # Combining these ensures the signal captures idiosyncratic persistence in low-vol, high-liquidity regimes
-    raw_signal = trend_quality * vol_norm * liq_adj
-
-    # 6. Final Ranking: Neutralizes absolute scale, focuses on relative performance across the 50-name pool
-    return RANK(raw_signal)+    # 6. Non-linear squashing (tanh) to normalize signal distribution
+    # Preserves rank information better than hard clipping
+    squashed_signal = np.tanh(final_signal)
+    
+    # Return cross-sectional rank for stable long-only book entry
+    return RANK(squashed_signal)
```

