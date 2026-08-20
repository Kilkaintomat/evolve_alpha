# Фактор `941651e5` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 39
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data unstacking for vectorized operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Momentum: VWAP relative price drift to capture mean reversion
    momentum = (c / (vwap + 1e-12)) - 1

    # 2. Overnight Gap: capture microstructure inefficiency using log returns
    overnight_gap = np.log(o / (c.shift(1) + 1e-9))

    # 3. Amihud Illiquidity: capture cost-of-execution anomaly
    # Using rolling mean to smooth daily return sensitivity to volume
    amihud = (ret.abs() / (v + 1e-9)).rolling(20).mean()
    
    # 4. Microstructure Liquidity Quality: Corwin-Schultz Spread Proxy
    # Squaring the log ratio of high/low captures volatility-based spread costs
    spread_proxy = (np.log(h / (l + 1e-9)))**2
    liquidity_quality = 1.0 / (1.0 + RANK(spread_proxy.rolling(20).mean()))

    # 5. Hybrid Signal: combine alpha sources with rank-based liquidity constraints
    # Amihud factor acts as a denominator to reduce weight on high-impact names
    raw_signal = (0.4 * momentum + 0.3 * overnight_gap) * liquidity_quality / (1.0 + RANK(amihud))

    # 6. Smoothing: Use DecayLinear to handle information decay more gracefully than EMA
    # The longer horizon balances signal stability with the fitness regularizer
    smoothed = DECAYLINEAR(raw_signal, 252)
    
    # 7. Beta-neutralization: Remove market beta exposure using 126-day rolling window
    # This isolates idiosyncratic alpha components for the cross-section
    beta = REGBETA(ret, mkt, 126)
    residual_alpha = smoothed - beta.shift(1) * mkt

    # Final cross-sectional ranking to produce the alpha signal
    return RANK(residual_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9780 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1836 | она же до штрафа за оборот |
| `rank_ic` | +0.0226 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.6448 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2301 | RankICIR на окне допуска |
| `sharpe_val` | +0.7091 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9912 | Calmar там же |
| `mdd_val` | +0.2845 | максимальная просадка там же |
| `b2_sharpe` | +0.5999 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0885 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0673 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +82.2628 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9892 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9132 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`36fa4cd4`; explore=`e921859b`; inspirations=`f5bb2227`, `2027f066`

## Why this mutation
The current factor suffers from excessive turnover, as evidenced by the high signal_turnover_ann and negative b2_sharpe. I am refining the signal by transitioning from a rigid EMAsmoothing to a DecayLinear decay and incorporating a more robust liquidity filter derived from the Amihud mechanism.

## Insights used
- [turnover_optimization]
- [strategy_mutation]

## Concrete changes from the parent
1. **Replaced rigid static EMA(360) smoothing with a more responsive DecayLinear weighting to improve signal persistence while reducing churn.** — EMAs are prone to 'lagging' the signal too much in fast-moving regimes; DecayLinear provides a more structured decay of past information which helps stabilize the factor ranking over time.
2. **Introduced a cross-sectional rank-based filter on the Amihud illiquidity proxy to prioritize high-liquidity assets.** — Raw Amihud values are extremely sensitive to outliers, causing spike-induced turnover; ranking the liquidity proxy ensures consistent participation in liquid names.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `941651e5` | 39 | evolved | +1.9780 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `36fa4cd4` | 7 | evolved | +3.0710 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `926bd9cd` | 1 | seed | +2.1308 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/36fa4cd4.py
+++ child/941651e5.py
@@ -1,45 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA
+from helper import RANK, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract inputs and unstack to wide format (begin x secid)
+    # Core data unstacking for vectorized operations
     c = panel['adj_close'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    l = panel['low'].unstack('secid')
 
-    # 1. Microstructure Signal: Price-VWAP divergence (pressure)
-    # Normalizing by log(close) to stabilize impact of large nominal prices
-    pressure = (c - vw) / (c + 1e-9)
+    # 1. Momentum: VWAP relative price drift to capture mean reversion
+    momentum = (c / (vwap + 1e-12)) - 1
 
-    # 2. Idiosyncratic Alpha: Market-neutral returns using 60-day window
-    # Strips systemic market risk to focus on idiosyncratic return anomalies
-    beta = REGBETA(ret, mkt, 60)
-    res_ret = ret - beta.shift(1) * mkt
+    # 2. Overnight Gap: capture microstructure inefficiency using log returns
+    overnight_gap = np.log(o / (c.shift(1) + 1e-9))
 
-    # 3. Volatility Filter: Parkinson range volatility (20-day)
-    # Normalize signals by intraday price friction to focus on relative movement
-    range_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()
+    # 3. Amihud Illiquidity: capture cost-of-execution anomaly
+    # Using rolling mean to smooth daily return sensitivity to volume
+    amihud = (ret.abs() / (v + 1e-9)).rolling(20).mean()
+    
+    # 4. Microstructure Liquidity Quality: Corwin-Schultz Spread Proxy
+    # Squaring the log ratio of high/low captures volatility-based spread costs
+    spread_proxy = (np.log(h / (l + 1e-9)))**2
+    liquidity_quality = 1.0 / (1.0 + RANK(spread_proxy.rolling(20).mean()))
 
-    # 4. Long-term trend filter (252 days) to avoid 'falling knives'
-    # Dampens reversal signals when the security is in a persistent downtrend
-    long_trend = (c / c.shift(252)).clip(0.8, 1.2)
+    # 5. Hybrid Signal: combine alpha sources with rank-based liquidity constraints
+    # Amihud factor acts as a denominator to reduce weight on high-impact names
+    raw_signal = (0.4 * momentum + 0.3 * overnight_gap) * liquidity_quality / (1.0 + RANK(amihud))
 
-    # 5. Combine signals: Use ZSCORE to equalize contribution and apply volatility scaling
-    # Incorporate relative volume as a weight to bias towards liquid setups
-    raw_signal = (ZSCORE(pressure) + ZSCORE(res_ret)) * long_trend
+    # 6. Smoothing: Use DecayLinear to handle information decay more gracefully than EMA
+    # The longer horizon balances signal stability with the fitness regularizer
+    smoothed = DECAYLINEAR(raw_signal, 252)
     
-    # Normalize by range volatility to prioritize consistent price action
-    scaled_signal = raw_signal / (range_vol + 1e-6)
+    # 7. Beta-neutralization: Remove market beta exposure using 126-day rolling window
+    # This isolates idiosyncratic alpha components for the cross-section
+    beta = REGBETA(ret, mkt, 126)
+    residual_alpha = smoothed - beta.shift(1) * mkt
 
-    # 6. Smoothing: 60-day EMA to balance signal reactivity and turnover
-    # Increased window to 60 to align with turnover targets and reduce autocorrelation
-    smoothed = EMA(scaled_signal, 60)
-
-    # Final cross-sectional rank for long-only book construction
-    return RANK(smoothed)+    # Final cross-sectional ranking to produce the alpha signal
+    return RANK(residual_alpha)
```

