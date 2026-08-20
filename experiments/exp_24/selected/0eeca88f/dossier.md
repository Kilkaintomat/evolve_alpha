# Фактор `0eeca88f` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 30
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
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Price-Volume interplay: identify trends supported by volume
    # Using 60-day window to capture sustainable buying interest
    pv_corr = CORR(c, v, 60)
    
    # 2. VWAP-relative momentum signal
    # Uses vwap as a proxy for fair value drift over time
    momentum = (c / (vwap + 1e-12)) - 1
    
    # 3. Trend Quality Filter: R-squared of price over 60 days
    # Dampens erratic signals; emphasizes consistent trends
    trend_consistency = RSQUARE_T(c, 60).clip(0, 1)
    
    # Combine momentum with volume support and trend consistency
    raw_signal = momentum * trend_consistency * pv_corr.clip(0, 1)

    # 4. Long-term smoothing to reduce signal churn
    # 252-bar DECAYLINEAR minimizes turnover while honoring the fitness half-life
    smoothed_signal = DECAYLINEAR(raw_signal, 252)
    
    # 5. Decay-weighted volatility normalization
    # Replace 20-day range scaling with a more persistent 126-day EMA intensity
    vol_scaler = EMA(ret.abs(), 126)
    vol_normalized = smoothed_signal / (vol_scaler + 1e-6)

    # 6. Beta-neutralization using 250-bar window
    # Ensure the alpha is idiosyncratic and not just market beta
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = vol_normalized - beta.shift(1) * mkt
    
    # Cross-sectional ranking for long-only book harness
    return RANK(residual_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2639 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5513 | она же до штрафа за оборот |
| `rank_ic` | +0.0234 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1834 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1935 | RankICIR на окне допуска |
| `sharpe_val` | +0.0210 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3276 | Calmar там же |
| `mdd_val` | +0.3758 | максимальная просадка там же |
| `b2_sharpe` | -1.2791 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1844 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0484 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +114.9932 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8911 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9112 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`91914eac`; explore=`67dcd87e`; inspirations=`f7fa82e9`, `d7ec2147`

## Why this mutation
The current factor suffers from excessive turnover (232.0) despite using DECAYLINEAR(252). I am replacing the raw momentum signal with a correlation-filtered trend signal and replacing the Parkinson-style range normalization with a longer, decay-weighted volatility measure to improve stability and reduce turnover.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Integrated a price-volume correlation filter (CORR(price, volume, 60)) to ensure momentum is supported by volume, filtering out noise-driven price moves.** — High-conviction trends are typically accompanied by volume; using a correlation filter reduces exposure to low-volume, noisy price spikes that trigger excessive turnover.
2. **Replaced short-window (20-day) Parkinson normalization with a 126-day decay-weighted volatility measure.** — A longer window provides a more stable denominator for signal scaling, preventing the signal from reacting too sharply to transient volatility spikes that cause frequent churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0eeca88f` | 30 | evolved | +1.2639 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `91914eac` | 15 | evolved | +3.8000 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/91914eac.py
+++ child/0eeca88f.py
@@ -1,48 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA
+from helper import SHIFT, REGBETA, DECAYLINEAR, RANK, RSQUARE_T, CORR, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core pricing and volume inputs to wide format (begin x secid)
-    c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    prev_c = c.shift(1)
-    vw = panel['vwap'].unstack('secid')
+    # Extract core pricing, volume, and market data for cross-sectional processing
+    c = panel['close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Microstructure: Normalized VWAP divergence proxy for execution efficiency
-    pressure = ZSCORE((c - vw) / (c + 1e-9))
+    # 1. Price-Volume interplay: identify trends supported by volume
+    # Using 60-day window to capture sustainable buying interest
+    pv_corr = CORR(c, v, 60)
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
+    raw_signal = momentum * trend_consistency * pv_corr.clip(0, 1)
 
-    # 2. Overnight Alpha: Gap return anomaly filtered by volume intensity
-    vol_avg = vol.rolling(20, min_periods=5).mean() + 1e-9
-    vol_ratio = vol / vol_avg
-    gap = ZSCORE(np.log(o / (prev_c + 1e-9)) * np.log(1 + vol_ratio))
+    # 4. Long-term smoothing to reduce signal churn
+    # 252-bar DECAYLINEAR minimizes turnover while honoring the fitness half-life
+    smoothed_signal = DECAYLINEAR(raw_signal, 252)
+    
+    # 5. Decay-weighted volatility normalization
+    # Replace 20-day range scaling with a more persistent 126-day EMA intensity
+    vol_scaler = EMA(ret.abs(), 126)
+    vol_normalized = smoothed_signal / (vol_scaler + 1e-6)
 
-    # 3. Idiosyncratic Alpha: Beta-neutral residual return for market orthogonality
-    beta = REGBETA(ret, mkt, 20)
-    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
-
-    # 4. Amihud Liquidity Measure to penalize execution costs in thin names
-    amihud = ZSCORE(abs(ret) / (val + 1e-6))
-
-    # 5. Dynamic Volatility Regime: Parkinson range stability dampener
-    # Removed +0.5 constant to prevent excessive signal suppression during low volatility
-    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()
-    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)
-
-    # 6. Alpha Assembly: Combine idiosyncratic return, microstructure, and gap signals
-    raw_signal = (0.4 * res_ret + 0.3 * pressure + 0.3 * gap) - 0.2 * amihud
-    scaled_signal = raw_signal / (vol_dampener + 1e-6)
-
-    # 7. Smoothing: Reduced window (60-day) to improve recency-weighted RankICIR capture
-    # This balances the turnover penalty while reducing the excessive lag found in the 120-day variant
-    smoothed = EMA(scaled_signal, 60)
-
-    # Return cross-sectional rank for long-only book participation
-    return RANK(smoothed)+    # 6. Beta-neutralization using 250-bar window
+    # Ensure the alpha is idiosyncratic and not just market beta
+    beta = REGBETA(ret, mkt, 250)
+    residual_alpha = vol_normalized - beta.shift(1) * mkt
+    
+    # Cross-sectional ranking for long-only book harness
+    return RANK(residual_alpha)
```

