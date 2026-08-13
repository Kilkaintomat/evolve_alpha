# Фактор `dfab20f2` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, TS_STD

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
    
    # 1. Decomposition: Overnight gap and Intraday momentum
    # Captured as separate components to differentiate regime information
    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
    intraday_ret = (c - o) / (o + 1e-9)
    
    # 2. Beta-neutral residual return (60-day window)
    # Shortening the window to 60 days to align with recency-weighted performance
    beta = REGBETA(ret, mkt_ret, 60)
    alpha_ret = ret - beta.shift(1) * mkt_ret
    
    # 3. Microstructure signals
    exec_pressure = (c - vwap) / (c + 1e-9)
    impact_bias = (val / (vol + 1e-9)) / (c + 1e-9)
    
    # Combine signals and standardize
    raw_signal = ZSCORE(exec_pressure) + ZSCORE(alpha_ret) + ZSCORE(overnight_gap) + ZSCORE(intraday_ret) - ZSCORE(impact_bias)
    
    # 4. Parkinson range volatility (20-day window)
    # Shortening to 20 days for more rapid adjustment to volatility shocks
    parkinson_vol = (np.log(h / (lo + 1e-9))**2).rolling(20).mean()
    
    # Apply scaling and smoothing
    # DECAYLINEAR(20) provides faster turnover compared to the legacy 60-day configuration
    adaptive = raw_signal / (parkinson_vol + 1e-9)
    smoothed = DECAYLINEAR(adaptive, 20)
    
    # Final cross-sectional rank for long-only eligibility
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5859 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6449 | она же до штрафа за оборот |
| `rank_ic` | +0.0168 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.8589 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2102 | RankICIR на окне допуска |
| `sharpe_val` | +0.6156 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9074 | Calmar там же |
| `mdd_val` | +0.2823 | максимальная просадка там же |
| `b2_sharpe` | +1.6167 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2295 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0225 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +23.6189 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9966 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9907 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`86ac325a`; explore=`9d9b51f8`; inspirations=`619733cd`, `a1bf802e`

## Why this mutation
This mutation improves signal reactivity by shortening the beta-residual estimation and volatility scaling windows, addressing the sluggish behavior identified in the lineage. By incorporating an overnight-intraday decomposition, we explicitly capture microstructure alpha that was previously ignored, balancing the proven stability of the current mechanism with targeted responsiveness enhancements.

## Insights used
- strategy_mutation[harmful][high]: Factor displays extreme rank autocorrelation (0.998) and a long information decay (40 bars). The mechanism is too sluggish; reduce DECAYLINEAR window from 60 to 20 to capture faster regime pivots.
- new_mechanism[beneficial][high]: Introduce overnight/intraday split: calculate the return gap (open/prev-close) versus the intraday return (close/open). The existing model ignores overnight information, which is a significant alpha source.
- policy_bias_optimization[fragile][medium]: The beta-neutral component uses a massive 252-day REGBETA. This is essentially long-term momentum. Switch to a 60-day window to better align with the recency-weighted fitness metric.

## Concrete changes from the parent
1. **Reduced lookback windows for beta neutralization and volatility scaling to increase signal responsiveness; moved from 252/120-day windows to 60/20-day windows.** — Longer windows effectively dampening regimes, but contribute to signal sluggishness. Shorter windows allow the factor to adapt faster to recent market shifts, which is critical for maximizing recency-weighted fitness.
2. **Integrated an overnight-intraday return decomposition to capture information leakage.** — Market behavior often diverges between overnight gaps and intraday trading; capturing both separately provides a more complete microstructure picture and adds a new source of uncorrelated alpha.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `dfab20f2` | 6 | evolved | +2.5859 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `86ac325a` | 4 | evolved | +1.4414 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a5ab777b` | 1 | seed | +1.6695 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/86ac325a.py
+++ child/dfab20f2.py
@@ -1,41 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE
+from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core microstructure inputs: close, open, high, low, vwap, volume, value
+    # Unstack core inputs to wide format for cross-sectional processing
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    prev_c = c.shift(1)
     vwap = panel['vwap'].unstack('secid')
     val = panel['value'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
     
-    # 1. Execution pressure: Relative deviation from VWAP signaling intraday institutional pressure
+    # 1. Decomposition: Overnight gap and Intraday momentum
+    # Captured as separate components to differentiate regime information
+    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
+    intraday_ret = (c - o) / (o + 1e-9)
+    
+    # 2. Beta-neutral residual return (60-day window)
+    # Shortening the window to 60 days to align with recency-weighted performance
+    beta = REGBETA(ret, mkt_ret, 60)
+    alpha_ret = ret - beta.shift(1) * mkt_ret
+    
+    # 3. Microstructure signals
     exec_pressure = (c - vwap) / (c + 1e-9)
+    impact_bias = (val / (vol + 1e-9)) / (c + 1e-9)
     
-    # 2. Overnight Gap: Incorporate overnight returns to capture information flow outside trading sessions
-    prev_c = c.shift(1)
-    gap = (o - prev_c) / (prev_c + 1e-9)
+    # Combine signals and standardize
+    raw_signal = ZSCORE(exec_pressure) + ZSCORE(alpha_ret) + ZSCORE(overnight_gap) + ZSCORE(intraday_ret) - ZSCORE(impact_bias)
     
-    # 3. Reactive Parkinson Volatility: Use instantaneous daily high-low range as it responds faster to shocks
-    # than rolling volatility standard deviations.
-    parkinson_vol = (np.log(h + 1e-9) - np.log(l + 1e-9))**2
+    # 4. Parkinson range volatility (20-day window)
+    # Shortening to 20 days for more rapid adjustment to volatility shocks
+    parkinson_vol = (np.log(h / (lo + 1e-9))**2).rolling(20).mean()
     
-    # 4. Liquidity: Amihud-style liquidity proxy using value/volume impact
-    impact = (val / (v + 1e-9))
+    # Apply scaling and smoothing
+    # DECAYLINEAR(20) provides faster turnover compared to the legacy 60-day configuration
+    adaptive = raw_signal / (parkinson_vol + 1e-9)
+    smoothed = DECAYLINEAR(adaptive, 20)
     
-    # Normalize components using ZSCORE to balance their influence in the final product
-    z_exec = ZSCORE(exec_pressure)
-    z_gap = ZSCORE(gap)
-    z_impact = ZSCORE(1.0 / (impact + 1e-4))
-    z_vol = ZSCORE(1.0 / (parkinson_vol + 1e-9))
-    
-    # Combine signals: Multiplication captures the interaction of these microstructure anomalies
-    # We use ranked combination to maintain stability and low turnover.
-    raw_signal = z_exec * z_gap * z_impact * z_vol
-    
-    # Final cross-sectional ranking provides a stable long-only book input
-    return RANK(raw_signal)+    # Final cross-sectional rank for long-only eligibility
+    return RANK(smoothed)
```

