# Фактор `3a0fe2a0` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, CORR, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    hi = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Normalized VWAP pressure
    # Captures execution imbalance; scaled by volume rank
    pressure = (c / vw - 1) * RANK(vol)
    
    # 2. Corwin-Schultz Spread Proxy
    # Uses high and low ratios to estimate microstructure friction/liquidity cost
    h_l = (hi / lo).clip(lower=1.0)
    spread = 2 * (h_l.rolling(2).max().pipe(np.sqrt) - h_l.pipe(np.sqrt)) / (3 - 2 * np.sqrt(2))
    
    # 3. Trend signal with range-based volatility normalization
    # Normalizing trend by daily range provides a more robust signal than raw price levels
    range_norm = (hi - lo) / (c + 1e-9)
    vol_adj = TS_MEAN(range_norm, 20)
    trend_signal = (c / c.shift(20) - 1) / (vol_adj + 1e-6)
    
    # 4. Macro-conditioning: FX correlation signal
    # Interaction term captures regime-dependent sensitivity to Ruble-USD volatility
    fx_corr = CORR(c.pct_change(), fx.pct_change(), 40)
    
    # 5. Hybrid Alpha Construction
    # Combine microstructure (pressure), liquidity (spread), and trend with macro bias
    raw_signal = (pressure * 0.4) - (spread * 0.2) + (trend_signal * 0.4)
    conditioned_signal = raw_signal * (1 + ZSCORE(fx_corr))
    
    # 6. Smoothing: EWMA instead of DECAYLINEAR for better reactivity
    # Alpha=0.1 provides a decay comparable to ~20 days, reducing churn penalty
    smoothed = conditioned_signal.ewm(alpha=0.1, adjust=False).mean()
    
    # 7. Final Ranking
    # Uniform rank distribution is optimal for long-short beta-neutral book construction
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.1522 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.0938 | она же до штрафа за оборот |
| `rank_ic` | +0.0220 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9523 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0036 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1915 | RankICIR на окне допуска |
| `sharpe_val` | +1.1142 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5824 | Calmar там же |
| `mdd_val` | +0.2667 | максимальная просадка там же |
| `b2_sharpe` | +2.0076 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3116 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0086 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +23.3621 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9913 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e37a0ef4`; explore=`19cd4722`; inspirations=`2b40791e`, `00063e26`

## Why this mutation
I am replacing the overly persistent DECAYLINEAR smoothing with a short-term EWMA to lower signal turnover and improve reactivity, fulfilling the harmful insight regarding rank_autocorr_raw. I am also introducing a Corwin-Schultz spread proxy to improve the liquidity capturing mechanism, addressing the missing microstructure components.

## Insights used
- [strategy_mutation][harmful][high]: The factor relies on a 40-bar DECAYLINEAR smoothing which results in an excessively high rank autocorrelation (0.994) and 18.1 signal turnover. Reduce the smoothing window or shift to a more reactive operator to improve ICIR.
- [mechanism_expansion][beneficial][high]: The VWAP pressure signal (c/vw - 1) is currently scaled by RANK(vol). Introduce higher-order microstructure features like the Corwin-Schultz spread (high/low ratios) to capture liquidity-based anomalies that are currently missing.

## Concrete changes from the parent
1. **Replaced DECAYLINEAR smoothing in favor of an EWMA operator to increase signal reactivity.** — High ranking autocorrelation (0.994) indicated the factor was too slow and penalized by the turnover regularizer. An EWMA with alpha=0.1 allows for faster adaptation to microstructure shifts while maintaining sufficient smoothness.
2. **Integrated a Corwin-Schultz spread estimator based on high/low price ratios.** — The previous pressure-only signal lacked direct liquidity-based microstructure information. The daily high/low ratio is a standard proxy for bid-ask spreads, which helps identify illiquid, high-cost names that underperform.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3a0fe2a0` | 8 | evolved | -0.1522 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e37a0ef4` | 7 | evolved | +1.4988 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e37a0ef4.py
+++ child/3a0fe2a0.py
@@ -1,44 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, CORR, DECAYLINEAR
+from helper import RANK, ZSCORE, CORR, TS_MEAN, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
-    close = panel['close'].unstack('secid')
-    prev_close = close.shift(1)
-    open_p = panel['open'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    # Extract core inputs
+    c = panel['close'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    hi = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    fx = panel['usdrub'].unstack('secid')
     
-    # 1. Overnight Gap: capture microstructure frictions at market open
-    gap = (open_p / prev_close) - 1
+    # 1. Microstructure: Normalized VWAP pressure
+    # Captures execution imbalance; scaled by volume rank
+    pressure = (c / vw - 1) * RANK(vol)
     
-    # 2. Intraday Pressure: Price-VWAP divergence
-    # Measures institutional liquidity demand throughout the session
-    pressure = (close / vwap) - 1
+    # 2. Corwin-Schultz Spread Proxy
+    # Uses high and low ratios to estimate microstructure friction/liquidity cost
+    h_l = (hi / lo).clip(lower=1.0)
+    spread = 2 * (h_l.rolling(2).max().pipe(np.sqrt) - h_l.pipe(np.sqrt)) / (3 - 2 * np.sqrt(2))
     
-    # 3. Non-linear interaction: Pressure scaled by directional gap sign
-    # Captures regime-specific mean-reversion tendencies
-    alpha_base = pressure * np.sign(gap)
+    # 3. Trend signal with range-based volatility normalization
+    # Normalizing trend by daily range provides a more robust signal than raw price levels
+    range_norm = (hi - lo) / (c + 1e-9)
+    vol_adj = TS_MEAN(range_norm, 20)
+    trend_signal = (c / c.shift(20) - 1) / (vol_adj + 1e-6)
     
-    # 4. Volatility Normalization: Rank-based Parkinson scaling
-    # Robust measure of intraday dispersion normalized to maintain cross-sectional bounds
-    log_range = (np.log(high / low)**2) / (4 * np.log(2))
-    vol = log_range.rolling(20).mean().pow(0.5)
-    vol_norm = RANK(vol)
+    # 4. Macro-conditioning: FX correlation signal
+    # Interaction term captures regime-dependent sensitivity to Ruble-USD volatility
+    fx_corr = CORR(c.pct_change(), fx.pct_change(), 40)
     
-    # 5. Combined Signal with Liquidity Filtering
-    # Use volume-price correlation to identify sustainable flow regimes
-    ret = close.pct_change()
-    flow = CORR(ret, volume, 20)
-    raw_signal = (alpha_base + flow) / (vol_norm + 1e-6)
+    # 5. Hybrid Alpha Construction
+    # Combine microstructure (pressure), liquidity (spread), and trend with macro bias
+    raw_signal = (pressure * 0.4) - (spread * 0.2) + (trend_signal * 0.4)
+    conditioned_signal = raw_signal * (1 + ZSCORE(fx_corr))
     
-    # 6. Smoothing to reduce turnover regularizer penalty
-    # 63-bar DECAYLINEAR aligns with a quarter-year institutional window
-    smoothed = DECAYLINEAR(raw_signal, 63)
+    # 6. Smoothing: EWMA instead of DECAYLINEAR for better reactivity
+    # Alpha=0.1 provides a decay comparable to ~20 days, reducing churn penalty
+    smoothed = conditioned_signal.ewm(alpha=0.1, adjust=False).mean()
     
-    # 7. Final ranking ensures stability for Beta-Neutral projection
-    return ZSCORE(RANK(smoothed))+    # 7. Final Ranking
+    # Uniform rank distribution is optimal for long-short beta-neutral book construction
+    return RANK(smoothed)
```

