# Фактор `29f48167` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 26
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for factor calculation
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Corwin-Schultz Spread Proxy: Estimate liquidity based on daily range
    # High-low ratios serve as a proxy for the structural bid-ask spread
    high_low_sum = (np.log(high / (low + 1e-9))**2)
    c_s_spread = EMA(high_low_sum, span=20)

    # 2. Parkinson Volatility: Tracking regime-specific dispersion
    # EMA allows for more fluid regime adaptation compared to static windows
    parkinson = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
    vol_regime = EMA(parkinson, span=60)

    # 3. Market Trend Deviation: Capture directional regime context
    # Modulating trend strength by how far the market has deviated from its recent mean
    mkt_trend = mkt_ret - TS_MEAN(mkt_ret, 60)

    # 4. Liquidity and Vol-Adjusted Momentum
    # Combine trend with liquidity costs and market regime context
    trend_strength = EMA(ret, span=20)
    raw_signal = (trend_strength * (1 + mkt_trend)) / (c_s_spread + 1e-9) / (vol_regime + 1e-9)

    # 5. Long-Horizon Smoothing: 90-day EMA to reduce churn
    # Reducing churn is essential for minimizing the turnover regularizer penalty
    smoothed = EMA(raw_signal, span=90)

    # 6. Final Ranking for Beta-Neutral projection
    # ZSCORE keeps the cross-sectional distribution intact for the projection engine
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.5486 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.5768 | она же до штрафа за оборот |
| `rank_ic` | +0.0326 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.7016 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0125 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3349 | RankICIR на окне допуска |
| `sharpe_val` | +1.0379 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3976 | Calmar там же |
| `mdd_val` | +0.2475 | максимальная просадка там же |
| `b2_sharpe` | +1.1879 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1868 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1156 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.2775 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9977 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`0df13fa1`; explore=`913a75a7`; inspirations=`413b2e9d`, `3fd93053`

## Why this mutation
I am introducing a dynamic regime-switching mechanism by modulating the liquidity-adjusted momentum with the market's recent trend deviation. This improves responsiveness while preserving the low-churn stability achieved by the 90-day EMA.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Integrated market regime modulation by scaling trend strength with the deviation of current market returns from their 60-day mean.** — This allows the factor to dampen momentum in range-bound market regimes and amplify it during directional trends, improving the signal's information content without increasing the turnover penalty.
2. **Replaced the linear RANK of the smoothed signal with a ZSCORE transform.** — ZSCORE preserves relative signal magnitude across the cross-section, ensuring that strong conviction signals are more aggressively weighted in the beta-neutral projection than with a uniform RANK.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `29f48167` | 26 | evolved | +0.5486 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `0df13fa1` | 25 | evolved | -0.8577 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `6bc9d324` | 20 | evolved | -0.6345 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0df13fa1.py
+++ child/29f48167.py
@@ -1,34 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, CORR, TS_RANK, DECAYLINEAR, ZSCORE
+from helper import RANK, EMA, TS_MEAN, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack primitives with alignment for cross-sectional operations
+    # Unpack primitives for factor calculation
     close = panel['close'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    
-    # 1. Institutional Flow Proxy: 30-day return-turnover correlation
-    # Captures persistent movement signatures to identify accumulation/distribution
-    flow = RANK(CORR(ret, val, 30))
-    
-    # 2. Mean Reversion: 20-day return reversal
-    # Extended window to 20 bars to match information decay, reducing excessive churn
-    mean_reversion = -1 * RANK(TS_RANK(ret, 20))
-    
-    # 3. Liquidity/Volume Quality: Relative turnover stability
-    # Using rank-based relative volume to gate signal conviction
-    turnover = panel['turnover'].unstack('secid')
-    liq_gate = RANK(turnover.rolling(60).median())
-    
-    # 4. Additive Composite: Combines institutional flow and mean-reversion
-    # Additive structure prevents component cancellation common in multiplicative models
-    raw_signal = (flow + mean_reversion) * liq_gate
-    
-    # 5. Temporal Smoothing: 20-bar decay
-    # Balances responsiveness against the need for lower rank turnover
-    smoothed = DECAYLINEAR(raw_signal, 20)
-    
-    # Final ranking for beta-neutral projection stability
-    return RANK(smoothed)+    mkt_ret = panel['mkt_ret'].unstack('secid')
+
+    # 1. Corwin-Schultz Spread Proxy: Estimate liquidity based on daily range
+    # High-low ratios serve as a proxy for the structural bid-ask spread
+    high_low_sum = (np.log(high / (low + 1e-9))**2)
+    c_s_spread = EMA(high_low_sum, span=20)
+
+    # 2. Parkinson Volatility: Tracking regime-specific dispersion
+    # EMA allows for more fluid regime adaptation compared to static windows
+    parkinson = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
+    vol_regime = EMA(parkinson, span=60)
+
+    # 3. Market Trend Deviation: Capture directional regime context
+    # Modulating trend strength by how far the market has deviated from its recent mean
+    mkt_trend = mkt_ret - TS_MEAN(mkt_ret, 60)
+
+    # 4. Liquidity and Vol-Adjusted Momentum
+    # Combine trend with liquidity costs and market regime context
+    trend_strength = EMA(ret, span=20)
+    raw_signal = (trend_strength * (1 + mkt_trend)) / (c_s_spread + 1e-9) / (vol_regime + 1e-9)
+
+    # 5. Long-Horizon Smoothing: 90-day EMA to reduce churn
+    # Reducing churn is essential for minimizing the turnover regularizer penalty
+    smoothed = EMA(raw_signal, span=90)
+
+    # 6. Final Ranking for Beta-Neutral projection
+    # ZSCORE keeps the cross-sectional distribution intact for the projection engine
+    return ZSCORE(smoothed)
```

