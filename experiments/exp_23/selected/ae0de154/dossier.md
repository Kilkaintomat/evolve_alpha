# Фактор `ae0de154` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 29
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data into (time x secid) structure
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Parkinson Range volatility as a liquidity-friction proxy
    # Captured over a 20-day window to smooth structural liquidity suppression
    parkinson = np.log(high / low.replace(0, 1e-8))**2
    liq_friction = parkinson.rolling(20).mean()
    
    # 2. Residual Momentum with Trend Quality filtering
    # Using R-squared (RSQUARE_T) to prioritize high-conviction trends over drift
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    adj_momentum = resid_ret / (TS_STD(ret, 20) + 1e-9)
    trend_quality = RSQUARE_T(close, 60)
    momentum_signal = DECAYLINEAR(adj_momentum * trend_quality, 180)

    # 3. Overnight Return (Gap) as complementary alpha component
    overnight_ret = np.log(open_p / close_prev.replace(0, 1e-8))
    
    # 4. Amihud Shock as relative liquidity impact indicator
    amihud = (ret.abs() / (val + 1e-9))
    amihud_shock = amihud / amihud.rolling(60).mean()
    
    # 5. Composite Alpha Mechanism: All components mapped to RANK space
    # Ensuring cross-sectional stationarity by ranking each sub-component before combination
    raw_signal = RANK(momentum_signal) - 0.4 * RANK(liq_friction) - 0.2 * RANK(amihud_shock) + 0.4 * RANK(overnight_ret)
    
    # 6. Final smoothing (EMA 25): Reducing high-frequency noise while maintaining signal horizon
    smoothed_signal = EMA(raw_signal, 25)
    
    # Return final ZSCORE for consistent long-only book interface
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0810 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1104 | она же до штрафа за оборот |
| `rank_ic` | +0.0371 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.0453 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2443 | RankICIR на окне допуска |
| `sharpe_val` | +0.8679 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2398 | Calmar там же |
| `mdd_val` | +0.2632 | максимальная просадка там же |
| `b2_sharpe` | +1.4466 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2467 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1189 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.7322 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9977 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`286ad8c7`; explore=`595e7fa7`; inspirations=`bad3242a`, `88f744ca`

## Why this mutation
I have reinforced the signal by replacing the noisy 3-day Corwin-Schultz spread with a more robust Parkinson-range volatility measure to capture structural liquidity suppression. Furthermore, I introduced a rank-based normalization to ensure cross-sectional stationarity and integrated a trend-quality filter (R-squared) to prioritize stable trends over volatile drifts, effectively addressing the consistency issues seen in previous iterations.

## Insights used
- [strategy_mutation] (beneficial) (medium): The 3-day Corwin-Schultz spread proxy is noisy. Substitute this with a 20-day range-based volatility measure (Parkinson Range) to capture structural liquidity suppression rather than transient microstructure noise.
- [strategy_mutation] (beneficial) (medium): Add a new mechanism: 'Trend Quality' using the R-squared of the 60-day price return. Multiply the momentum component by this score to prioritize high-conviction trends over volatile price drifts.
- [policy_bias_optimization] (fragile) (medium): The current alpha combines ZSCORE, RANK, and raw values. Map all components to RANK before combining to ensure cross-sectional stationarity and prevent one extreme outlier from dominating the rank order.

## Concrete changes from the parent
1. **Replaced high-frequency microstructure spread with a range-based volatility measure; specifically substituted the 3-day Corwin-Schultz spread with a 20-day Parkinson range (log(high/low)^2).** — High-frequency microstructure proxies like Corwin-Schultz can be extremely noisy in daily bar data. Parkinson range is a more stable proxy for price discovery and execution friction, leading to a more consistent ranking.
2. **Integrated an R-squared trend-quality filter for momentum components; specifically multiplied the momentum signal by the RSQUARE_T of 60-day price returns.** — Filtering by trend R-squared ensures that the momentum signal is only active when price movement is persistent rather than erratic, significantly improving the 'Trend Quality' and reducing participation in noisy price reversals.
3. **Standardized all signal components to RANK space before final combination; ensured that every input to raw_signal is a result of a RANK operation.** — Mixing raw values, ZSCOREs, and RANKs leads to scaling instability where one component dominates the cross-section. Mapping every component to RANK ensures uniform impact regardless of the signal's original magnitude.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ae0de154` | 29 | evolved | +3.0810 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `286ad8c7` | 8 | evolved | +1.4107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/286ad8c7.py
+++ child/ae0de154.py
@@ -1,43 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, RANK, ZSCORE, REGBETA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD, RSQUARE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core inputs
-    c = panel['close'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
+    # Unstack base data into (time x secid) structure
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    close_prev = close.shift(1)
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # 1. Microstructure: Price pressure proxy using VWAP deviation
-    # Measures the distance of price to VWAP, capturing short-term liquidity imbalances.
-    vwap_spread = (vw - c) / (c + 1e-8)
+    # 1. Microstructure: Parkinson Range volatility as a liquidity-friction proxy
+    # Captured over a 20-day window to smooth structural liquidity suppression
+    parkinson = np.log(high / low.replace(0, 1e-8))**2
+    liq_friction = parkinson.rolling(20).mean()
     
-    # 2. Market Interaction: Sensitivity to prior market moves
-    # Captures lead-lag effects relative to systematic noise.
-    market_lag = mkt.shift(1)
-    signal = vwap_spread * market_lag
+    # 2. Residual Momentum with Trend Quality filtering
+    # Using R-squared (RSQUARE_T) to prioritize high-conviction trends over drift
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    adj_momentum = resid_ret / (TS_STD(ret, 20) + 1e-9)
+    trend_quality = RSQUARE_T(close, 60)
+    momentum_signal = DECAYLINEAR(adj_momentum * trend_quality, 180)
 
-    # 3. Volatility Normalization: Parkinson-range volatility
-    # Scales the signal by intraday range volatility to dampen noise during erratic regimes.
-    parkinson_var = (h / lo).apply(lambda x: 0.361 * (x**2)).rolling(20).mean()
-    parkinson_vol = (parkinson_var + 1e-9)**0.5
-    scaled_signal = signal / parkinson_vol
-
-    # 4. Idiosyncratic Alpha Extraction: Horizon-matched Residualization
-    # Using a 60-bar REGBETA window to remove beta exposure, ensuring the factor captures
-    # idiosyncratic alpha that adapts faster to regime shifts than a 252-bar window.
-    beta = REGBETA(ret, mkt, 60)
-    resid_signal = scaled_signal - beta.shift(1) * mkt
-
-    # 5. Adaptive Smoothing: 30-bar EMA
-    # Reduced from 60 to 30 to improve responsiveness and reduce rank persistence;
-    # this targets better alignment with recent price action.
-    smoothed = EMA(resid_signal, 30)
-
-    # 6. Final Ranking: Cross-sectional ZSCORE
-    # Ensures uniform exposure across the universe, providing stability for the book.
-    return ZSCORE(smoothed)+    # 3. Overnight Return (Gap) as complementary alpha component
+    overnight_ret = np.log(open_p / close_prev.replace(0, 1e-8))
+    
+    # 4. Amihud Shock as relative liquidity impact indicator
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_shock = amihud / amihud.rolling(60).mean()
+    
+    # 5. Composite Alpha Mechanism: All components mapped to RANK space
+    # Ensuring cross-sectional stationarity by ranking each sub-component before combination
+    raw_signal = RANK(momentum_signal) - 0.4 * RANK(liq_friction) - 0.2 * RANK(amihud_shock) + 0.4 * RANK(overnight_ret)
+    
+    # 6. Final smoothing (EMA 25): Reducing high-frequency noise while maintaining signal horizon
+    smoothed_signal = EMA(raw_signal, 25)
+    
+    # Return final ZSCORE for consistent long-only book interface
+    return ZSCORE(smoothed_signal)
```

