# Фактор `4c274e5f` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional processing
    # Using adjusted prices for momentum and volume for liquidity filtering
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Regime Trigger: 60-day USDRUB trend as a smooth momentum multiplier
    # Using tanh to provide a continuous, stable transition function instead of discrete sign flip
    usd_delta = (usdrub - usdrub.shift(60)) / (usdrub.shift(60) + 1e-9)
    macro_regime = np.tanh(usd_delta * 10.0) 

    # 2. Beta-neutralized trend component with extended 120-day window
    # Longer window reduces churn and captures more persistent structural drift
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))

    # 3. Liquidity-weighted gap component with increased 120-day smoothing
    # Improved smoothing reduces signal turnover for the overnight component
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 120)) * RANK(vol / TS_MEAN(vol, 120).replace(0, 1e-9))

    # 4. Parkinson Volatility Dampening
    # Parkinson range used to scale the signal, reducing exposure to volatile, junk assets
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (EMA(park, 60) + 1e-9)

    # 5. Composite signal construction
    # Combining trend and gap with macro-regime interaction and volatility dampening
    raw_signal = (0.7 * trend_signal * macro_regime + 0.3 * gap_signal) * vol_dampener

    # 6. Final ranking to ensure cross-sectional stability
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0383 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2595 | она же до штрафа за оборот |
| `rank_ic` | +0.0126 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.8165 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2634 | RankICIR на окне допуска |
| `sharpe_val` | +0.9121 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2681 | Calmar там же |
| `mdd_val` | +0.2634 | максимальная просадка там же |
| `b2_sharpe` | +1.4656 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2329 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0636 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +88.4650 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9326 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9938 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b37f8fc3`; explore=`04eb3115`; inspirations=`25844ca2`, `332284ef`

## Why this mutation
I am combining the structural robustness of the Parkinson volatility scaling with a refined macro-interaction mechanism to improve drawdown consistency. By replacing the unstable hard sign() function with a smoother tanh transform and extending smoothing windows, I aim to reduce excessive turnover while capturing macro-driven drifts.

## Insights used
- High factor_autocorr_raw (0.937) and significant turnover_reg (0.169) indicate excessive signal persistence.
- The macro_regime multiplier uses a hard sign() function on USDRUB trends, causing binary, unstable signal flips.
- The signal_turnover_ann (79.4) is inefficient given the RankIC (0.0126). Increase EMA smoothing windows (e.g., from 60 to 120+) on gap_signal and raw_signal to improve factor_autocorr_raw.

## Concrete changes from the parent
1. **Replaced hard sign-flipping with a smooth tanh-based macro-regime scaling factor.** — Hard binary triggers induce excessive turnover and instability. A tanh-based transformation allows for a differentiable, smooth regime-switching logic that is more robust to noise.
2. **Increased EMA smoothing windows on gap and trend components to 120 days.** — Longer smoothing windows reduce signal churn (turnover), directly addressing the high autocorrelation and improving trade-cost efficiency while maintaining structural alpha capture.
3. **Re-integrated Parkinson-range volatility scaling as a dampening layer.** — Volatility-based normalization provides a structural filter against high-volatility regimes, improving drawdown resilience compared to unscaled signals.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4c274e5f` | 21 | evolved | +1.0383 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b37f8fc3` | 19 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b37f8fc3.py
+++ child/4c274e5f.py
@@ -1,42 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives for processing
+    # Unstack core data for cross-sectional processing
+    # Using adjusted prices for momentum and volume for liquidity filtering
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 10))
+    # 1. Macro-Regime Trigger: 60-day USDRUB trend as a smooth momentum multiplier
+    # Using tanh to provide a continuous, stable transition function instead of discrete sign flip
+    usd_delta = (usdrub - usdrub.shift(60)) / (usdrub.shift(60) + 1e-9)
+    macro_regime = np.tanh(usd_delta * 10.0) 
 
-    # 2. Dynamic Volatility: Parkinson range stability
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term = EMA(park, 10) / (EMA(park, 60) + 1e-9)
-
-    # 3. Residual Trend: Beta-neutral momentum scaled by volatility
+    # 2. Beta-neutralized trend component with extended 120-day window
+    # Longer window reduces churn and captures more persistent structural drift
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))
+    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))
 
-    # 4. Lottery Effect: Penalty for speculative bubbles
-    lottery = RANK(TS_MAX(ret, 5))
+    # 3. Liquidity-weighted gap component with increased 120-day smoothing
+    # Improved smoothing reduces signal turnover for the overnight component
+    gap = (o / c.shift(1)) - 1.0
+    gap_signal = RANK(EMA(gap, 120)) * RANK(vol / TS_MEAN(vol, 120).replace(0, 1e-9))
 
-    # 5. Vol-Volume Interaction: Style diversification
-    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))
+    # 4. Parkinson Volatility Dampening
+    # Parkinson range used to scale the signal, reducing exposure to volatile, junk assets
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_dampener = 1.0 / (EMA(park, 60) + 1e-9)
 
-    # 6. Composite Signal: Weighted combination of structural mechanisms
-    raw_signal = (0.3 * trend + 0.3 * vol_int - 0.2 * cs_spread - 0.4 * lottery) * (1.0 / (vol_term.pow(0.5) + 1e-9))
+    # 5. Composite signal construction
+    # Combining trend and gap with macro-regime interaction and volatility dampening
+    raw_signal = (0.7 * trend_signal * macro_regime + 0.3 * gap_signal) * vol_dampener
 
-    # 7. Refinement: Apply Z-score normalization for tail stability
-    normed = ZSCORE(raw_signal)
-
-    # 8. Adaptive Smoothing: Use shorter decay for responsiveness to improve Martin ratio
-    # Using DECAYLINEAR(5) to prioritize recent regimes over static averages
-    return RANK(DECAYLINEAR(normed, 5))+    # 6. Final ranking to ensure cross-sectional stability
+    return RANK(raw_signal)
```

