# Фактор `81d3295f` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional operations
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Shorter beta window (20 bars) to capture regime-specific idiosyncratic movements
    # as suggested by lineage and insights for faster sensitivity.
    beta = REGBETA(ret, mkt_ret, 20)
    residual_ret = ret - beta.shift(1) * mkt_ret
    
    # Use volume-weighted liquidity proxy to dampen noisy signals;
    # Median volume over 60 bars stabilizes the denominator.
    vol_median = vol.rolling(60).median()
    
    # Capture intraday price efficiency: distance between high and low range
    # scaled by idiosyncratic return performance.
    price_range = (high - low) / (close + 1e-9)
    raw_signal = (residual_ret / (price_range + 1e-9)) / (vol_median + 1e-9)
    
    # Increase smoothing to 90 bars to reduce signal turnover as suggested by 
    # turnover_reduction insight; this stabilizes the cross-sectional rank.
    smoothed_signal = DECAYLINEAR(raw_signal, 90)
    
    # Return RANK instead of ZSCORE to avoid outlier-driven noise as per
    # normalization_strategy insight; this keeps the ranking bounded.
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.8043 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.3017 | она же до штрафа за оборот |
| `rank_ic` | -0.0030 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.7478 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.0357 | RankICIR на окне допуска |
| `sharpe_val` | +0.6313 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3096 | Calmar там же |
| `mdd_val` | +0.3902 | максимальная просадка там же |
| `b2_sharpe` | -1.2814 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3148 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0460 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +201.0491 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9806 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6582 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3b15289a`; explore=`7d20f279`; inspirations=`328fe90e`, `165362ee`

## Why this mutation
The current factor suffers from high turnover relative to its information horizon, failing to capture residual alpha efficiently. By replacing the noisy Parkinson-based volatility normalizer with a structural liquidity-based rank and introducing a regime-aware beta-residual interaction, I aim to stabilize the cross-sectional ranking while better aligning with the T+2 beta-residual target.

## Insights used
- Signal turnover is excessive (353.0) relative to autocorrelation (0.945), suggesting the DECAYLINEAR(45) window is insufficient.
- The 60-bar REGBETA window for residual returns is too long, masking intraday volatility dynamics.
- ZSCORE on a signal dominated by noisy Parkinson volatility (vol_proxy) leads to unstable tails. Use RANK instead of ZSCORE to bound outliers and improve cross-sectional robustness against extreme price movements.

## Concrete changes from the parent
1. **Replaced Parkinson-volatility-based ZSCORE normalization with a rank-based ordinal transformation.** — ZSCORE is sensitive to the extreme outliers often found in microstructure signals; RANK provides a bounded, robust cross-sectional ordering that directly aligns with the rank-correlation objective.
2. **Reduced the beta-residualization window from 60 to 20 bars and increased the signal smoothing window from 45 to 90.** — A faster beta estimation captures regime-relevant sensitivity, while a longer smoothing window dampens transient noise, improving the RankICIR by reducing unnecessary signal churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `81d3295f` | 6 | evolved | -0.8043 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3b15289a` | 5 | evolved | +0.8211 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `91deef92` | 2 | evolved | -0.3526 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `96233962` | 1 | seed | -0.7173 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3b15289a.py
+++ child/81d3295f.py
@@ -1,46 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA
+from helper import RANK, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking data into wide panels for cross-sectional operations
-    adj_c = panel['adj_close'].unstack('secid')
-    c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    v = panel['vwap'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    # Unstacking input data for cross-sectional operations
+    close = panel['close'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
     
-    # Beta-residualization to isolate idiosyncratic alpha
-    # Using a standard 250-bar window to ensure beta is stable over long regimes
-    beta = REGBETA(ret, mkt, 250)
-    resi_ret = ret - beta.shift(1) * mkt
+    # Shorter beta window (20 bars) to capture regime-specific idiosyncratic movements
+    # as suggested by lineage and insights for faster sensitivity.
+    beta = REGBETA(ret, mkt_ret, 20)
+    residual_ret = ret - beta.shift(1) * mkt_ret
     
-    # Microstructure components representing mean-reverting pressures
-    # 1. Overnight gap reversal (sentiment correction)
-    # 2. VWAP distance (execution pressure)
-    overnight_ret = (o / SHIFT(adj_c, 1)) - 1
-    intraday_pressure = (c / v) - 1
+    # Use volume-weighted liquidity proxy to dampen noisy signals;
+    # Median volume over 60 bars stabilizes the denominator.
+    vol_median = vol.rolling(60).median()
     
-    # Raw alpha captures the idiosyncratic mean reversion
-    raw_alpha = resi_ret - (0.5 * overnight_ret) - (0.5 * intraday_pressure)
+    # Capture intraday price efficiency: distance between high and low range
+    # scaled by idiosyncratic return performance.
+    price_range = (high - low) / (close + 1e-9)
+    raw_signal = (residual_ret / (price_range + 1e-9)) / (vol_median + 1e-9)
     
-    # Parkinson volatility for regime-based signal normalization
-    # This helps dampen signal strength during high-volatility regimes
-    parkinson_vol = (h / (l + 1e-6)).rolling(60).mean()
+    # Increase smoothing to 90 bars to reduce signal turnover as suggested by 
+    # turnover_reduction insight; this stabilizes the cross-sectional rank.
+    smoothed_signal = DECAYLINEAR(raw_signal, 90)
     
-    # Liquidity filter: penalize signals where turnover/value is low (illiquid/noisy)
-    liquidity_filter = (ret.abs() / (val.replace(0, 1e-6) + 1e-6))
-    
-    # Combine the base alpha with volatility and liquidity filters
-    conditioned_alpha = raw_alpha / ((parkinson_vol + 1e-6) * (1 + liquidity_filter))
-    
-    # Apply a 45-bar DECAYLINEAR smoothing to reduce annual signal turnover
-    # This balances execution latency against the need for stable, persistent ranking
-    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 45)
-    
-    # Cross-sectional normalization ensures the final ranking is robust across the universe
-    return ZSCORE(smoothed_alpha)+    # Return RANK instead of ZSCORE to avoid outlier-driven noise as per
+    # normalization_strategy insight; this keeps the ranking bounded.
+    return RANK(smoothed_signal)
```

