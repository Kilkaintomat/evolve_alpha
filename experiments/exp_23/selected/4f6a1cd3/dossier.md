# Фактор `4f6a1cd3` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 27
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread estimator (simplified proxy)
    # Uses range of daily highs/lows to estimate intraday bid-ask spread
    hl_ratio = np.log(high / low.replace(0, 1e-8))**2
    spread = DECAYLINEAR(hl_ratio, 20)

    # 2. Residual Momentum with adaptive vol-adjustment
    # Penalizes momentum signals by the standard deviation of idiosyncratic returns
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    resid_vol = TS_STD(resid_ret, 60)
    adj_momentum = resid_ret / (resid_vol + 1e-9)
    momentum = DECAYLINEAR(adj_momentum, 180)

    # 3. Liquidity-weighted price imbalance
    # Reduces sensitivity to illiquid names by ranking by volume
    price_imbalance = (close / (panel['vwap'].unstack('secid') + 1e-6) - 1.0) * RANK(val)

    # 4. Composite signal generation
    # Balancing microstructure spread (mean-reversion) with volatility-adjusted momentum (trend)
    # Reduced coefficients for imbalance to prevent overfitting to market noise
    raw_signal = momentum - 0.1 * price_imbalance - 0.2 * RANK(spread)

    # 5. Smoothing for stability
    # EMA(10) maintains sufficient reactivity while reducing churn
    smoothed_signal = EMA(raw_signal, 10)

    # 6. Final cross-sectional normalization
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8817 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9131 | она же до штрафа за оборот |
| `rank_ic` | +0.0360 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.3202 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3135 | RankICIR на окне допуска |
| `sharpe_val` | +1.0097 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4245 | Calmar там же |
| `mdd_val` | +0.2399 | максимальная просадка там же |
| `b2_sharpe` | +2.1711 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3966 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1614 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +12.5807 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9979 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`69a9b5e1`; explore=`0c56f0bd`; inspirations=`94dd0eae`, `ff58441d`

## Why this mutation
The current alpha heavily relies on market-beta lead-lag and simple price-imbalance, which are style-correlated and yield poor beta-neutral performance. This mutation replaces the brittle lead-lag mechanism with a more robust microstructure-based relative pricing signal and introduces volatility-adjusted momentum to improve tail-performance and recency-weighted Martin ratio.

## Insights used
- strategy_mutation: The 'overnight - intraday' component is a known reversal mechanism. Since this signal is currently style-correlated (0.716), replace it with a microstructure-based spread estimator like Corwin-Schultz.
- strategy_mutation: Martin_recency is -4.649, indicating poor performance in recent blocks. Replace the static 360-day momentum decay with a volatility-adjusted momentum (e.g., divide by TS_STD of residuals).
- policy_bias: The weight of 'price_imbalance' (-0.2 coefficient) and 'lead_lag' (0.5 multiplier) may be over-optimized.

## Concrete changes from the parent
1. **Replaced the lead-lag component with an estimate of effective bid-ask spreads using the Corwin-Schultz (2012) high-low range estimator.** — Corwin-Schultz spreads capture microstructure liquidity frictions that are less style-correlated than momentum/lead-lag. This diversification aims to lower style_max_corr and improve beta-neutral book performance.
2. **Transformed momentum from a static DECAYLINEAR to a volatility-adjusted residual return using TS_STD of the residuals.** — Volatility-adjusted momentum penalizes signals derived from high-noise periods, which is critical for stabilizing the Martin ratio during periods of market stress.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4f6a1cd3` | 27 | evolved | +2.8817 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `69a9b5e1` | 12 | evolved | +1.3863 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/69a9b5e1.py
+++ child/4f6a1cd3.py
@@ -1,49 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, REGBETA, SIGNEDPOWER, SCALE
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core components for cross-sectional processing
+    # Unstack base data for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
-    close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-    fx = panel['usdrub'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # 1. Microstructure friction: Parkinson range / turnover interaction
-    # Measures intraday price range relative to volume, proxy for execution stress
-    parkinson = np.log(high / low.replace(0, 1e-8))**2
-    micro_friction = (parkinson / (turnover + 1e-9))
+    # 1. Microstructure: Corwin-Schultz spread estimator (simplified proxy)
+    # Uses range of daily highs/lows to estimate intraday bid-ask spread
+    hl_ratio = np.log(high / low.replace(0, 1e-8))**2
+    spread = DECAYLINEAR(hl_ratio, 20)
 
-    # 2. Institutional pressure: VWAP divergence
-    # Relative deviation from VWAP signals institutional liquidity-driven price movement
-    vwap_spread = (close - vwap) / (vwap + 1e-9)
+    # 2. Residual Momentum with adaptive vol-adjustment
+    # Penalizes momentum signals by the standard deviation of idiosyncratic returns
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    resid_vol = TS_STD(resid_ret, 60)
+    adj_momentum = resid_ret / (resid_vol + 1e-9)
+    momentum = DECAYLINEAR(adj_momentum, 180)
 
-    # 3. Macro-Conditioning: FX-trend filter
-    # Captures regime-specific alpha by conditioning on the 20-day USDRUB momentum
-    fx_trend = (fx - fx.shift(20)) / (fx.shift(20).abs() + 1e-8)
-    regime_filter = np.sign(fx_trend)
+    # 3. Liquidity-weighted price imbalance
+    # Reduces sensitivity to illiquid names by ranking by volume
+    price_imbalance = (close / (panel['vwap'].unstack('secid') + 1e-6) - 1.0) * RANK(val)
 
-    # 4. Alpha formulation: Combine friction and pressure with non-linear power scaling
-    # Signed power amplifies high-conviction signals and reduces noise in tails
-    raw_alpha = SIGNEDPOWER(vwap_spread, 2) * RANK(micro_friction) * regime_filter
+    # 4. Composite signal generation
+    # Balancing microstructure spread (mean-reversion) with volatility-adjusted momentum (trend)
+    # Reduced coefficients for imbalance to prevent overfitting to market noise
+    raw_signal = momentum - 0.1 * price_imbalance - 0.2 * RANK(spread)
 
-    # 5. Residualization: Isolate idiosyncratic component from beta
-    # Use 60-day window to remain responsive to market regime shifts
-    beta = REGBETA(ret, mkt, 60)
-    resid_alpha = raw_alpha - (beta.shift(1) * mkt)
+    # 5. Smoothing for stability
+    # EMA(10) maintains sufficient reactivity while reducing churn
+    smoothed_signal = EMA(raw_signal, 10)
 
-    # 6. Volatility Scaling: Rank-based scaling to normalize distributions
-    # Avoids TS_STD sensitivity and stabilizes the signal for ranking
-    scaled_alpha = SCALE(resid_alpha)
-
-    # 7. Smoothing: Increase decay to 60 days to lower turnover
-    # Aligns with structural information decay and reduces regularizer penalty
-    smoothed = DECAYLINEAR(scaled_alpha, 60)
-
-    # 8. Final Output: RANK-based consistency for cross-sectional superiority
-    return RANK(smoothed)+    # 6. Final cross-sectional normalization
+    return ZSCORE(smoothed_signal)
```

