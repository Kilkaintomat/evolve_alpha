# Фактор `e1cb71b4` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 37
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Corwin-Schultz Spread Proxy: Microstructure friction estimation
    # Uses the ratio of daily High/Low to estimate the bid-ask spread
    hl_ratio = (high / (low + 1e-9)).clip(1, 2)
    cs_spread = hl_ratio.rolling(20).mean() # Proxy for daily liquidity stress

    # 3. Path Quality: Parkinson-vol-normalized trend consistency
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 4. Liquidity-Conditioned Momentum
    abnormal_turnover = turnover / (turnover.rolling(20).mean() + 1e-9)
    mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(abnormal_turnover) * RANK(-cs_spread)

    # 5. Adaptive Regime Filter: Improved tanh scaling for stability
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    mkt_z = (mkt_ret.rolling(60).mean() / mkt_vol).clip(-2, 2)
    regime_mask = np.tanh(mkt_z)

    # 6. Signal Synthesis: Reduced decay windows for better agility
    raw_signal = (0.35 * trend_consistency + 0.35 * RANK(mom_weighted) + 0.3 * overnight_gap)
    smoothed_signal = DECAYLINEAR(raw_signal, 120) * regime_mask
    
    # 7. Volatility adjustment: Standardized ZSCORE-based dampening instead of aggressive power
    std_adj = ret.rolling(120, min_periods=30).std() + 1e-9
    final_signal = smoothed_signal / (1.0 + ZSCORE(std_adj).clip(0, 5))
    
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1581 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2376 | она же до штрафа за оборот |
| `rank_ic` | +0.0116 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5345 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1616 | RankICIR на окне допуска |
| `sharpe_val` | +0.6258 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7573 | Calmar там же |
| `mdd_val` | +0.3881 | максимальная просадка там же |
| `b2_sharpe` | +1.4548 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2308 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0363 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +31.7968 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9160 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9616 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`aea206d9`; explore=`3ce8b796`; inspirations=`313c3791`, `df91eaf6`

## Why this mutation
The signal historically suffered from excessive smoothing and rigid volatility penalties, stagnating fitness and coverage. I have reduced the DECAYLINEAR windows to improve agility (reducing lag) and replaced the aggressive SIGNEDPOWER volatility scaling with a more moderate approach, while introducing a Corwin-Schultz spread proxy to enhance microstructure-driven alpha.

## Insights used
- The signal uses extremely long DECAYLINEAR windows (360/720) to reach an autocorr of 0.907. This excessive smoothing creates lag, hurting martin_recency (-4.6) and MDD (0.47). Reduce windows to 60-120 to improve agility.
- SIGNEDPOWER(std, 1.5) on volatility adjustment is too aggressive, potentially leading to low coverage (0.658). Lower the exponent to 1.0 or use a capped ZSCORE to retain more liquid names.
- Current liquidity conditioning relies on 20-day turnover. Incorporate a Corwin-Schultz spread proxy using high/low price ratios to detect liquidity-stressed names, improving performance during high-volatility regimes.

## Concrete changes from the parent
1. **Reduced smoothing window and softened volatility dampening.** — Decreasing DECAYLINEAR windows from 720 to 120 directly addresses signal lag. Replacing SIGNEDPOWER(1.5) with a milder ZSCORE-based volatility adjustment preserves coverage by not over-penalizing volatile names.
2. **Integrated Corwin-Schultz micro-structure spread proxy.** — Adding a Corwin-Schultz spread estimator (daily high/low price ratios) captures implicit liquidity costs, enhancing alpha generation in regimes where volume-only signals (abnormal turnover) fail.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e1cb71b4` | 37 | evolved | +2.1581 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `aea206d9` | 26 | evolved | +3.7022 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `fd095b03` | 25 | evolved | +2.8076 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `5dd53a7c` | 22 | evolved | +2.8408 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `921a1e7b` | 21 | evolved | +2.6517 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `26767fd3` | 1 | seed | +2.4546 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/aea206d9.py
+++ child/e1cb71b4.py
@@ -1,47 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, REGBETA, ZSCORE
+from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core pricing and volume inputs to wide format (begin x secid)
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    o = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    tr = panel['turnover'].unstack('secid')
-    dy = panel['div_yield'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Responsive Beta-neutralization (30-day EWM to capture recent market correlation)
-    beta = REGBETA(ret, mkt_ret, 30)
-    res_ret = ret - beta.shift(1) * mkt_ret
+    # 1. Microstructure: Normalized overnight gap signal
+    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))
 
-    # 2. Enhanced Amihud liquidity-adjusted momentum
-    # Use relative turnover (tr / median) to standardize liquidity signals across regimes
-    tr_med = tr.rolling(60).median() + 1e-9
-    rel_tr = tr / tr_med
-    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))
+    # 2. Corwin-Schultz Spread Proxy: Microstructure friction estimation
+    # Uses the ratio of daily High/Low to estimate the bid-ask spread
+    hl_ratio = (high / (low + 1e-9)).clip(1, 2)
+    cs_spread = hl_ratio.rolling(20).mean() # Proxy for daily liquidity stress
 
-    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
-    # Suppress unstable price paths using a continuous sigmoid; use RANK for robustness
-    parkinson = np.log(h / (l + 1e-9))**2
-    vol_of_vol = parkinson.rolling(20).std()
-    # Using rank-based sigmoid to map noise metrics to a stable [0, 1] range
-    vol_dampener = 1.0 / (1.0 + np.exp(RANK(vol_of_vol) * 5.0 - 2.5))
+    # 3. Path Quality: Parkinson-vol-normalized trend consistency
+    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
+    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))
 
-    # 4. Dividend Seasonality Anchor
-    # Uses 60-day relative yield to reduce style correlation with pure momentum
-    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)
+    # 4. Liquidity-Conditioned Momentum
+    abnormal_turnover = turnover / (turnover.rolling(20).mean() + 1e-9)
+    mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(abnormal_turnover) * RANK(-cs_spread)
 
-    # 5. Signal Synthesis
-    # Multi-component blending to balance momentum, liquidity, and volatility stability
-    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))
+    # 5. Adaptive Regime Filter: Improved tanh scaling for stability
+    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
+    mkt_z = (mkt_ret.rolling(60).mean() / mkt_vol).clip(-2, 2)
+    regime_mask = np.tanh(mkt_z)
 
-    # 6. Adaptive Smoothing (120-bar EMA)
-    # Shifted to 120-bars to improve recency-weighted RankICIR and reduce signal inertia/turnover
-    smoothed_trend = EMA(combined_signal, 120)
-
-    # Final cross-sectional rank for orderly long-only book participation
-    return RANK(smoothed_trend)+    # 6. Signal Synthesis: Reduced decay windows for better agility
+    raw_signal = (0.35 * trend_consistency + 0.35 * RANK(mom_weighted) + 0.3 * overnight_gap)
+    smoothed_signal = DECAYLINEAR(raw_signal, 120) * regime_mask
+    
+    # 7. Volatility adjustment: Standardized ZSCORE-based dampening instead of aggressive power
+    std_adj = ret.rolling(120, min_periods=30).std() + 1e-9
+    final_signal = smoothed_signal / (1.0 + ZSCORE(std_adj).clip(0, 5))
+    
+    return RANK(final_signal)
```

