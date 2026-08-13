# Фактор `2b29ce27` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 28
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, RSQUARE_T, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format (begin x secid)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Amihud-based liquidity risk (res_ret / volume) to capture liquidity-driven leakage
    beta = REGBETA(ret, mkt_ret, 60) # Use 60-day window for more stable beta estimation
    res_ret = ret - beta.shift(1) * mkt_ret
    amihud = res_ret / (vol + 1e-9)

    # 2. Path Quality: Reactive Parkinson volatility (20-day) to capture recent trends
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(20, min_periods=5).mean()
    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)

    # 3. Volume-Weighted Momentum: Captures liquidity-sensitive trends
    mom = (c / c.shift(60) - 1)
    mom_weighted = mom * ZSCORE(vol.rolling(60).mean())

    # 4. Regime Mask: Market-volatility filtering using tanh on normalized market return
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)

    # 5. Signal Synthesis: Focus on microstructure and trend persistence
    # Increased weights on amihud and trend_consistency to improve RankIC
    raw_signal = (0.4 * ZSCORE(amihud) + 0.4 * ZSCORE(trend_consistency) + 0.2 * ZSCORE(mom_weighted))

    # 6. Optimized Smoothing: 252-bar DECAYLINEAR window filters noise to curb annual signal turnover
    # Longer windows stabilize rankings and reduce turnover penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 252) * regime_mask

    # Rank final cross-sectional output
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0803 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1695 | она же до штрафа за оборот |
| `rank_ic` | +0.0113 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6996 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1834 | RankICIR на окне допуска |
| `sharpe_val` | +0.2595 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4952 | Calmar там же |
| `mdd_val` | +0.3657 | максимальная просадка там же |
| `b2_sharpe` | -0.2117 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0414 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0371 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +35.6862 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9430 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9227 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e64dbcc5`; explore=`5bcf9b99`; inspirations=`9058fe78`, `e9551e30`

## Why this mutation
I am combining robust liquidity-risk features (Amihud) with improved path-quality measures to address the low RankIC of the parent, while simultaneously reducing signal turnover by extending the decay window and introducing a more reactive regime-filtering mechanism.

## Insights used
- turnover_optimization
- alpha_refining
- mechanism_expansion

## Concrete changes from the parent
1. **Integrated an Amihud-based liquidity risk component and a reactive Parkinson-volatility dampener to improve signal quality.** — Replacing the weak idiosyncratic return component with microstructure anomalies (like Amihud) captures liquidity-driven leakage that standard beta-neutral models miss, leading to higher RankIC.
2. **Transitioned to a more reactive volatility window (20 bars) and extended the smoothing decay window to a full 252-bar horizon.** — Shorter volatility windows allow for faster adjustment to structural regime shifts, while the longer decay window significantly optimizes turnover costs by smoothing out high-frequency noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2b29ce27` | 28 | evolved | +1.0803 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e64dbcc5` | 24 | evolved | +3.8643 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `61c9ee8e` | 22 | evolved | +3.6139 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `791e5f0d` | 18 | evolved | +3.3512 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e241f6ae` | 17 | evolved | +2.5726 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e64dbcc5.py
+++ child/2b29ce27.py
@@ -1,47 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, REGBETA, ZSCORE
+from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, RSQUARE_T, EMA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core pricing and volume inputs to wide format (begin x secid)
+    # Unstack core inputs to wide format (begin x secid)
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    tr = panel['turnover'].unstack('secid')
-    dy = panel['div_yield'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
 
-    # 1. Responsive Beta-neutralization (30-day EWM to capture recent market correlation)
-    beta = REGBETA(ret, mkt_ret, 30)
+    # 1. Microstructure: Amihud-based liquidity risk (res_ret / volume) to capture liquidity-driven leakage
+    beta = REGBETA(ret, mkt_ret, 60) # Use 60-day window for more stable beta estimation
     res_ret = ret - beta.shift(1) * mkt_ret
+    amihud = res_ret / (vol + 1e-9)
 
-    # 2. Enhanced Amihud liquidity-adjusted momentum
-    # Use relative turnover (tr / median) to standardize liquidity signals across regimes
-    tr_med = tr.rolling(60).median() + 1e-9
-    rel_tr = tr / tr_med
-    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))
+    # 2. Path Quality: Reactive Parkinson volatility (20-day) to capture recent trends
+    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(20, min_periods=5).mean()
+    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)
 
-    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
-    # Suppress unstable price paths using a continuous sigmoid rather than a hard clip
-    parkinson = np.log(h / (l + 1e-9))**2
-    vol_of_vol = parkinson.rolling(20).std()
-    # Using 1 / (1 + exp(x)) to provide smooth signal dampening in volatile regimes
-    vol_dampener = 1.0 / (1.0 + np.exp(ZSCORE(vol_of_vol)))
+    # 3. Volume-Weighted Momentum: Captures liquidity-sensitive trends
+    mom = (c / c.shift(60) - 1)
+    mom_weighted = mom * ZSCORE(vol.rolling(60).mean())
 
-    # 4. Dividend Seasonality Anchor
-    # Uses 60-day relative yield to reduce style correlation with pure momentum
-    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)
+    # 4. Regime Mask: Market-volatility filtering using tanh on normalized market return
+    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
+    regime_mask = np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)
 
-    # 5. Signal Synthesis
-    # Multi-component blending to balance momentum, liquidity, and volatility stability
-    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))
+    # 5. Signal Synthesis: Focus on microstructure and trend persistence
+    # Increased weights on amihud and trend_consistency to improve RankIC
+    raw_signal = (0.4 * ZSCORE(amihud) + 0.4 * ZSCORE(trend_consistency) + 0.2 * ZSCORE(mom_weighted))
 
-    # 6. Adaptive Smoothing (60-bar EMA)
-    # Shifted to 60-bars to improve recency-weighted RankICIR and reduce signal inertia
-    smoothed_trend = EMA(combined_signal, 60)
+    # 6. Optimized Smoothing: 252-bar DECAYLINEAR window filters noise to curb annual signal turnover
+    # Longer windows stabilize rankings and reduce turnover penalty
+    smoothed_signal = DECAYLINEAR(raw_signal, 252) * regime_mask
 
-    # Final cross-sectional rank for orderly long-only book participation
-    return RANK(smoothed_trend)+    # Rank final cross-sectional output
+    return RANK(smoothed_signal)
```

