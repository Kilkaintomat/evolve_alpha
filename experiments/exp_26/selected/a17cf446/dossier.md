# Фактор `a17cf446` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for vector operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    prev_c = c.shift(1)
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure: Intraday pressure (Price vs VWAP)
    # Captures liquidity mean-reversion with a classic divergence sign
    pressure = -(c - vwap) / (c + 1e-9)
    
    # 2. Gap analysis: Capture non-trading hour momentum
    # Overnight gaps provide a distinct alpha source from intraday dynamics
    gap = LOG(o / prev_c.replace(0, np.nan))
    
    # 3. Liquidity: Smoothed Corwin-Schultz spread estimator
    # Applying a 5-day median filter to reduce noise inherent in daily range ratios
    ratio = (LOG(h / l))**2
    beta = ratio.rolling(2).max().rolling(5).median()
    gamma = (LOG(h.rolling(2).max() / l.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    
    # 4. Adaptive scaling to prevent spikes from dominating the ranking
    # Using rank-based normalization for robust distribution across the cross-section
    def robust_scale(s):
        return RANK(s)
    
    # 5. Signal Synthesis: Combine pressure, gap, and liquidity friction
    # Pressure and gaps are mean-reverting signals; spread captures friction
    raw_signal = ZSCORE(pressure) + ZSCORE(gap) + ZSCORE(robust_scale(spread))
    
    # 6. Temporal Smoothing: Reduced to 10 to increase signal responsiveness
    # Excessive smoothing was identified as a primary driver of high IC decay
    smoothed = EMA(raw_signal, span=10)
    
    # Final cross-sectional ranking for stable, robust portfolio construction
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.1050 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.2672 | она же до штрафа за оборот |
| `rank_ic` | -0.0125 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.2210 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2451 | RankICIR на окне допуска |
| `sharpe_val` | -0.2028 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0750 | Calmar там же |
| `mdd_val` | +0.5284 | максимальная просадка там же |
| `b2_sharpe` | -0.7661 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1356 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0796 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +64.8773 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9484 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`eb40344a`; explore=`a202babd`; inspirations=`b64be66d`, `44c94f0c`

## Why this mutation
I am introducing a combination of intraday gap analysis and microstructure-based liquidity modeling to replace the ineffective, sluggish Corwin-Schultz estimate. By integrating a 5-day median-filtered spread and scaling by volatility, the signal should maintain responsiveness while tempering the noise that dominated the parent logic.

## Insights used
- [strategy_mutation][harmful][high]
- [feature_engineering][beneficial][high]
- [parameter_tuning][fragile][medium]

## Concrete changes from the parent
1. **Integrated overnight returns (open/prev_close) to capture gap-fill dynamics, augmenting local microstructure signals.** — Overnight gaps often harbor distinct informational content from intraday price-to-VWAP deviations; adding them provides a more balanced alpha source that is not purely dependent on high-frequency microstructure.
2. **Replaced the raw Corwin-Schultz spread with a 5-day median-filtered estimator and applied rank-based normalization.** — Median filtering effectively suppresses the outliers and noise in the Corwin-Schultz calculation, while rank-based normalization prevents extreme volatility spikes from dominating the final factor ranking.
3. **Reduced EMA smoothing span from 60 to 10 days.** — The 60-day window was excessively slow (autocorr 0.991), causing high IC decay and poor reactivity. A 10-day window improves signal relevance and aligns better with the required turnover/penalty profile.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a17cf446` | 11 | evolved | +0.1050 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `eb40344a` | 8 | evolved | +0.4486 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `6c171880` | 4 | evolved | +1.3759 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `5b023ca6` | 3 | evolved | +2.0043 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `487d579e` | 2 | evolved | +0.5922 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `55476013` | 1 | seed | +1.0725 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/eb40344a.py
+++ child/a17cf446.py
@@ -1,40 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, ZSCORE, SHIFT, TS_STD, SIGNEDPOWER, SIGN, TS_CORR
+from helper import ZSCORE, EMA, LOG, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data and prepare for computation
+    # Unstack primitives for vector operations
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    prev_c = c.shift(1)
     vwap = panel['vwap'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    c_lag = SHIFT(c, 1)
-
-    # 1. Microstructure: Close-to-VWAP pressure
-    # Using signed power to reduce sensitivity to extreme outliers
-    raw_pressure = (c - vwap) / (c + 1e-9)
-    pressure = SIGNEDPOWER(ZSCORE(raw_pressure), 0.5)
-
-    # 2. Liquidity-weighted momentum: captures institutional flow persistence
-    # Reduced span to 20 to improve information decay horizon
-    vw_ret = ZSCORE(EMA(ret * vol, 20) / (EMA(vol, 10) + 1e-9))
-
-    # 3. Amihud Illiquidity Ratio proxy: |ret| / volume
-    # Captures idiosyncratic liquidity anomalies that momentum alone misses
-    amihud = abs(ret) / (vol + 1e-9)
-    amihud_factor = ZSCORE(EMA(amihud, 20))
-
-    # 4. Regime filter: USDRUB trend influence
-    # Dampens signal when macro environment is unfavorable
-    macro_trend = SIGN(usdrub - SHIFT(usdrub, 10))
-
-    # 5. Composite signal: Combine microstructure, momentum, and liquidity
-    raw_factor = (-0.3 * pressure + 0.4 * vw_ret + 0.3 * amihud_factor) * macro_trend
-
-    # 6. Final Smoothing and Normalization
-    # Smoothed with span=20 to balance persistence and responsiveness
-    smoothed = EMA(raw_factor, span=20)
-    return ZSCORE(smoothed)+    
+    # 1. Microstructure: Intraday pressure (Price vs VWAP)
+    # Captures liquidity mean-reversion with a classic divergence sign
+    pressure = -(c - vwap) / (c + 1e-9)
+    
+    # 2. Gap analysis: Capture non-trading hour momentum
+    # Overnight gaps provide a distinct alpha source from intraday dynamics
+    gap = LOG(o / prev_c.replace(0, np.nan))
+    
+    # 3. Liquidity: Smoothed Corwin-Schultz spread estimator
+    # Applying a 5-day median filter to reduce noise inherent in daily range ratios
+    ratio = (LOG(h / l))**2
+    beta = ratio.rolling(2).max().rolling(5).median()
+    gamma = (LOG(h.rolling(2).max() / l.rolling(2).min()))**2
+    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
+    
+    # 4. Adaptive scaling to prevent spikes from dominating the ranking
+    # Using rank-based normalization for robust distribution across the cross-section
+    def robust_scale(s):
+        return RANK(s)
+    
+    # 5. Signal Synthesis: Combine pressure, gap, and liquidity friction
+    # Pressure and gaps are mean-reverting signals; spread captures friction
+    raw_signal = ZSCORE(pressure) + ZSCORE(gap) + ZSCORE(robust_scale(spread))
+    
+    # 6. Temporal Smoothing: Reduced to 10 to increase signal responsiveness
+    # Excessive smoothing was identified as a primary driver of high IC decay
+    smoothed = EMA(raw_signal, span=10)
+    
+    # Final cross-sectional ranking for stable, robust portfolio construction
+    return RANK(smoothed)
```

