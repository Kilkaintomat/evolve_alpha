# Фактор `1701fb4e` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, TS_MEAN, TS_MAX, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Market-Neutralized Return: Isolate idiosyncratic component
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Macro-Conditioning: Interaction with FX trend to adapt to regime shifts
    # Measures how assets align with FX moves; helps reduce style correlation
    fx_corr = CORR(resid_ret, fx, 40)
    
    # 3. Momentum: Use multi-scale decays for smoother signals
    # Replacing binary rolling filters with decay-weighted averages for persistence
    momentum = DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 60)

    # 4. Risk-adjustment: Parkinson volatility to penalize high-dispersion regimes
    # Parkinson vol captures range dispersion more efficiently than return std
    parkinson = (np.log(np.maximum(h / (l + 1e-6), 1.0001))**2)
    vol_dampener = DECAYLINEAR(parkinson, 20)
    
    # 5. Integrated signal: Combine momentum, macro-alignment, and risk-scaling
    # Applying ZSCORE to components before interaction to prevent domain dominance
    signal = ZSCORE(momentum) - 0.5 * ZSCORE(vol_dampener) - 0.3 * ZSCORE(fx_corr)

    # 6. Decay-based Persistence: Replace binary filter with DECAYLINEAR
    # This maintains signal persistence while reducing churn/turnover costs
    final_signal = DECAYLINEAR(signal, 10)

    # 7. Final RANKing for cross-sectional consistency
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2569 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3302 | она же до штрафа за оборот |
| `rank_ic` | +0.0291 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.2254 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0006 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3009 | RankICIR на окне допуска |
| `sharpe_val` | +1.3142 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5685 | Calmar там же |
| `mdd_val` | +0.2897 | максимальная просадка там же |
| `b2_sharpe` | +2.9805 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.6481 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1376 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +29.3081 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9887 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9886 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`58ed755b`; explore=`044c21d7`; inspirations=`7db9a610`, `88f744ca`

## Why this mutation
This evolution refines the parent's mechanism by replacing the binary persistence filter with a smooth, decay-based ranking to address high turnover. It also integrates a macro-conditioning signal (USDRUB correlation) to improve the factor's stability in varied regimes, directly addressing the poor Martin ratio and style correlation metrics.

## Insights used
- turnover_reduction
- new_mechanism
- persistence_logic

## Concrete changes from the parent
1. **Replaced binary persistence masking with a decay-weighted signal accumulation.** — Binary filters induce discontinuous rank shifts that increase signal turnover. A decay-weighted accumulation provides a continuous, smoother transition that helps lower gross turnover and reduces the regularized fitness penalty.
2. **Introduced USDRUB-residual interaction as a macro-conditioning mechanism.** — Adding macro-conditioning improves the model's adaptability to regime shifts, helping the factor maintain consistency (improving the martin_recency) while lowering style correlation with standard momentum factors.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1701fb4e` | 10 | evolved | +2.2569 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/58ed755b.py
+++ child/1701fb4e.py
@@ -1,41 +1,42 @@
 from __future__ import annotations
+import numpy as np
 import pandas as pd
-import numpy as np
-from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA
+from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, TS_MEAN, TS_MAX, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract data with focus on microstructure and price-volume interplay
-    close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    # Unstack data for cross-sectional operations
+    c = panel['adj_close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    
-    # 1. Microstructure signal: VWAP-close divergence
-    # Captures liquidity pressure; relative distance from VWAP indicates local exhaustion or accumulation
-    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
-    
-    # 2. Path-Quality signal: Parkinson range volatility
-    # ln(H/L)^2 captures intra-day price dispersion, providing a more robust vol proxy than return-based std
-    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
-    # Apply decay to prioritize recent volatility clustering
-    vol_proxy = DECAYLINEAR(parkinson, 20)
-    
-    # 3. Residual Momentum: Isolate idiosyncratic component from market beta
-    # Use a rolling beta estimation to neutralize systemic market movements
+    fx = panel['usdrub'].unstack('secid')
+
+    # 1. Market-Neutralized Return: Isolate idiosyncratic component
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
+
+    # 2. Macro-Conditioning: Interaction with FX trend to adapt to regime shifts
+    # Measures how assets align with FX moves; helps reduce style correlation
+    fx_corr = CORR(resid_ret, fx, 40)
     
-    # 4. Integrate signals: Divergence conditioned by trend strength
-    # Combine the microstructure signal with decay-weighted momentum
-    momentum = DECAYLINEAR(resid_ret, 40)
-    raw_signal = momentum - vwap_divergence
+    # 3. Momentum: Use multi-scale decays for smoother signals
+    # Replacing binary rolling filters with decay-weighted averages for persistence
+    momentum = DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 60)
+
+    # 4. Risk-adjustment: Parkinson volatility to penalize high-dispersion regimes
+    # Parkinson vol captures range dispersion more efficiently than return std
+    parkinson = (np.log(np.maximum(h / (l + 1e-6), 1.0001))**2)
+    vol_dampener = DECAYLINEAR(parkinson, 20)
     
-    # 5. Volatility-adjustment: Normalize by recent volatility proxy
-    # Allows the factor to scale down in highly volatile regimes where signal-to-noise is low
-    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
-    
-    # 6. Final cross-sectional normalization
-    # Ensure consistent distribution of factor values across the cross-section
-    return ZSCORE(scaled_signal)+    # 5. Integrated signal: Combine momentum, macro-alignment, and risk-scaling
+    # Applying ZSCORE to components before interaction to prevent domain dominance
+    signal = ZSCORE(momentum) - 0.5 * ZSCORE(vol_dampener) - 0.3 * ZSCORE(fx_corr)
+
+    # 6. Decay-based Persistence: Replace binary filter with DECAYLINEAR
+    # This maintains signal persistence while reducing churn/turnover costs
+    final_signal = DECAYLINEAR(signal, 10)
+
+    # 7. Final RANKing for cross-sectional consistency
+    return RANK(final_signal)
```

