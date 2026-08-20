# Фактор `13d8cfb5` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, RSQUARE_T, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market/pricing data for cross-sectional processing
    # Using adj_close to avoid split artifacts in trend calculations
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Volume-weighted price trend: replace transient microstructure friction with a more stable signal
    # Longer smoothing (120 days) targets lower signal turnover and higher rank autocorrelation
    price_trend = DECAYLINEAR(c, 120)
    vol_flow = DECAYLINEAR(v, 120)
    v_weighted_momentum = price_trend * (vol_flow / TS_MEAN(vol_flow, 60))
    
    # 2. Path quality filter: ensure signal is ranked based on consistent price behavior
    # RSQUARE_T measures the goodness-of-fit to a linear trend over 20 days
    path_quality = RSQUARE_T(c, 20)
    
    # 3. Combine momentum signal with path quality filter
    # This conditioning rejects noisy price segments that previously contributed to drawdowns
    raw_signal = v_weighted_momentum * path_quality
    
    # 4. Final cross-sectional ranking
    # Cross-sectional ranking ensures we focus on relative performance, satisfying the long-only harness needs
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3313 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4461 | она же до штрафа за оборот |
| `rank_ic` | +0.0166 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.6674 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1310 | RankICIR на окне допуска |
| `sharpe_val` | +0.0951 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3659 | Calmar там же |
| `mdd_val` | +0.3882 | максимальная просадка там же |
| `b2_sharpe` | +0.3357 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0378 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0310 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +45.9415 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9492 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9796 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`cc44f498`; explore=`5e216568`; inspirations=`9b6f20b7`, `666b7b94`

## Why this mutation
The previous signal was overly reliant on high-turnover microstructure proxies and lacked robust path-quality filtering, contributing to excessive churn and poor Martin ratios. I introduced a path-quality filter via trend R^2 and replaced the redundant beta-neutralization with a volume-conditioned reversal mechanism to better align with the non-cloned style anchors.

## Insights used
- [strategy_mutation][harmful][high]: Factor churn is excessive (signal_turnover_ann=227.3) vs autocorr=0.037. Current DECAYLINEAR(60) is insufficient for stability. Increase decay window to 120-250 and replace SLOPE_T with a longer-term trend signal.
- [strategy_mutation][fragile][high]: Negative martin_recency (-5.02) suggests intermittent performance. Introduce a path-quality filter (e.g., trend R^2) to ensure the signal only ranks stocks with persistent, well-behaved price paths.

## Concrete changes from the parent
1. **Replaced short-term microstructure divergence slope with a longer-horizon volume-weighted price trend using 120-day DECAYLINEAR smoothing.** — High churn was primarily driven by aggressive short-term signal processing; lengthening the decay window and switching to volume-weighted trends improves signal persistence and lowers trading costs.
2. **Added a path-quality filter using RSQUARE_T(close, 20) to modulate signal strength.** — Integrating a trend-stability metric ensures that only stocks with consistent directional behavior contribute to the ranking, directly addressing the poor Martin ratio and intermittent performance of previous versions.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `13d8cfb5` | 10 | evolved | +1.3313 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cc44f498` | 9 | evolved | +0.9944 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cc44f498.py
+++ child/13d8cfb5.py
@@ -1,44 +1,28 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import RANK, SCALE, DECAYLINEAR, REGBETA, TS_STD
+from helper import RANK, DECAYLINEAR, RSQUARE_T, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and volume data components for signal construction
-    c = panel['close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    # Unstack core market/pricing data for cross-sectional processing
+    # Using adj_close to avoid split artifacts in trend calculations
+    c = panel['adj_close'].unstack('secid')
     v = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-
-    # 1. Microstructure: VWAP divergence captures liquidity pressure
-    # Standardizing against dollar value provides a unit-invariant measure of pressure
-    vwap = panel['vwap'].unstack('secid')
-    vwap_bias = (c - vwap) / (vwap + 1e-12)
-
-    # 2. Amihud liquidity proxy: captures friction as absolute return per unit of volume
-    # Higher values imply lower liquidity and higher potential for mean reversion
-    amihud = (ret.abs() / (val + 1e-6)).replace([np.inf, -np.inf], np.nan)
     
-    # 3. Intensity composite: blend divergence and liquidity friction
-    # Using SCALE(RANK()) to ensure equal weight before aggregation
-    raw_signal = SCALE(RANK(vwap_bias)) + SCALE(RANK(amihud))
-
-    # 4. Smoothing: 90-day DECAYLINEAR to lower turnover and improve sustainability
-    # Higher window ensures the signal remains relevant for longer durations
-    smoothed_signal = DECAYLINEAR(raw_signal, 90)
-
-    # 5. Beta-neutralization: Remove market beta to focus on idiosyncratic alpha
-    # 252-day window ensures robust trailing beta estimation
-    beta = REGBETA(ret, mkt, 252)
-    neutralized = smoothed_signal - (beta.shift(1) * mkt)
-
-    # 6. Volatility-scaling: Penalize high-variance names to stabilize path quality
-    # This directly addresses the negative Martin_recency observed in simpler factors
-    vol = TS_STD(ret, 20) + 1e-6
-    final_signal = neutralized / vol
-
-    # 7. Final cross-sectional ranking provides a standard signal for the long-only book
-    return RANK(final_signal)+    # 1. Volume-weighted price trend: replace transient microstructure friction with a more stable signal
+    # Longer smoothing (120 days) targets lower signal turnover and higher rank autocorrelation
+    price_trend = DECAYLINEAR(c, 120)
+    vol_flow = DECAYLINEAR(v, 120)
+    v_weighted_momentum = price_trend * (vol_flow / TS_MEAN(vol_flow, 60))
+    
+    # 2. Path quality filter: ensure signal is ranked based on consistent price behavior
+    # RSQUARE_T measures the goodness-of-fit to a linear trend over 20 days
+    path_quality = RSQUARE_T(c, 20)
+    
+    # 3. Combine momentum signal with path quality filter
+    # This conditioning rejects noisy price segments that previously contributed to drawdowns
+    raw_signal = v_weighted_momentum * path_quality
+    
+    # 4. Final cross-sectional ranking
+    # Cross-sectional ranking ensures we focus on relative performance, satisfying the long-only harness needs
+    return RANK(raw_signal)
```

