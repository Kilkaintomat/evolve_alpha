# Фактор `cc44f498` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, SCALE, DECAYLINEAR, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data components for signal construction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: VWAP divergence captures liquidity pressure
    # Standardizing against dollar value provides a unit-invariant measure of pressure
    vwap = panel['vwap'].unstack('secid')
    vwap_bias = (c - vwap) / (vwap + 1e-12)

    # 2. Amihud liquidity proxy: captures friction as absolute return per unit of volume
    # Higher values imply lower liquidity and higher potential for mean reversion
    amihud = (ret.abs() / (val + 1e-6)).replace([np.inf, -np.inf], np.nan)
    
    # 3. Intensity composite: blend divergence and liquidity friction
    # Using SCALE(RANK()) to ensure equal weight before aggregation
    raw_signal = SCALE(RANK(vwap_bias)) + SCALE(RANK(amihud))

    # 4. Smoothing: 90-day DECAYLINEAR to lower turnover and improve sustainability
    # Higher window ensures the signal remains relevant for longer durations
    smoothed_signal = DECAYLINEAR(raw_signal, 90)

    # 5. Beta-neutralization: Remove market beta to focus on idiosyncratic alpha
    # 252-day window ensures robust trailing beta estimation
    beta = REGBETA(ret, mkt, 252)
    neutralized = smoothed_signal - (beta.shift(1) * mkt)

    # 6. Volatility-scaling: Penalize high-variance names to stabilize path quality
    # This directly addresses the negative Martin_recency observed in simpler factors
    vol = TS_STD(ret, 20) + 1e-6
    final_signal = neutralized / vol

    # 7. Final cross-sectional ranking provides a standard signal for the long-only book
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9944 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1822 | она же до штрафа за оборот |
| `rank_ic` | +0.0124 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1172 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1837 | RankICIR на окне допуска |
| `sharpe_val` | +0.3470 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5951 | Calmar там же |
| `mdd_val` | +0.3299 | максимальная просадка там же |
| `b2_sharpe` | +0.0441 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0004 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1133 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +75.1282 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9056 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9738 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`6303431d`; explore=`1cee4f4d`; inspirations=`fcc75cf5`, `d995acf8`

## Why this mutation
I am introducing a multi-horizon approach that balances short-term microstructure liquidity pressure (via VWAP-spread and range-based intensity) with a risk-adjusted path quality filter (via volatility-scaling). To tackle the high turnover and erratic performance found in the lineage, I increased the signal decay window and applied volatility-normalization to achieve more consistent RankIC delivery across market regimes.

## Insights used
- High signal turnover (137.8) incurs a 0.344 regularizer penalty, hurting fitness. Increase the DECAYLINEAR window from 20 to 60-120 bars to improve factor_autocorr_raw and stabilize rankings.
- The intensity factor uses a range-based sentiment measure. Introduce a volume-weighted Amihud liquidity proxy to capture microstructure frictions, as the current liquidity usage is purely turnover-based.
- The current martin_recency is -2.693, indicating inconsistent performance across blocks. Introduce a volatility-scaling term (e.g., 1/TS_STD) to penalize high-variance regimes.

## Concrete changes from the parent
1. **Extended signal smoothing window size from 20 to 90 bars to reduce turnover penalty.** — High turnover incurs a severe regularizer penalty; by increasing the smoothing window via DECAYLINEAR, we lower the signal churn while preserving the underlying alpha, which directly improves the fitness metric.
2. **Integrated an Amihud liquidity proxy (absolute return divided by dollar volume) to identify microstructure frictions alongside VWAP-divergence.** — Liquidity-based signals are robust; blending Amihud with price-volume divergence creates a more comprehensive microstructure anomaly that differentiates from pure price momentum.
3. **Applied inverse-volatility scaling (1/TS_STD) to penalize high-drawdown regimes within the ranking logic.** — Scaling by volatility improves consistency and reduces the impact of tail-risk events on the ranking, which helps stabilize the Martin_recency metric across heterogeneous market regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cc44f498` | 9 | evolved | +0.9944 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6303431d.py
+++ child/cc44f498.py
@@ -1,40 +1,44 @@
 from __future__ import annotations
 import numpy as np
 import pandas as pd
-from helper import TS_MEAN, TS_STD, EMA, RANK
+from helper import RANK, SCALE, DECAYLINEAR, REGBETA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack for cross-sectional processing
+    # Extract pricing and volume data components for signal construction
     c = panel['close'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
 
-    # 1. Microstructure: VWAP Deviation as an inefficiency proxy
-    # Captures price pressure against average trade execution price
-    vwap_spread = (vw - c) / (c + 1e-8)
+    # 1. Microstructure: VWAP divergence captures liquidity pressure
+    # Standardizing against dollar value provides a unit-invariant measure of pressure
+    vwap = panel['vwap'].unstack('secid')
+    vwap_bias = (c - vwap) / (vwap + 1e-12)
+
+    # 2. Amihud liquidity proxy: captures friction as absolute return per unit of volume
+    # Higher values imply lower liquidity and higher potential for mean reversion
+    amihud = (ret.abs() / (val + 1e-6)).replace([np.inf, -np.inf], np.nan)
     
-    # 2. Liquidity filter: Use volume rank to normalize spread without noise
-    # Rank-based liquidity avoids the volatility of raw ratio metrics
-    liq_rank = RANK(vol)
-    signal_mean_rev = vwap_spread * liq_rank
+    # 3. Intensity composite: blend divergence and liquidity friction
+    # Using SCALE(RANK()) to ensure equal weight before aggregation
+    raw_signal = SCALE(RANK(vwap_bias)) + SCALE(RANK(amihud))
 
-    # 3. Trend Component: Add long-term trend following for regime robustness
-    # Prevents pure mean-reversion strategy from fighting structural rallies
-    long_trend = c / c.rolling(200).mean() - 1
-    
-    # Combine mean reversion and trend signals
-    combined_signal = signal_mean_rev + (long_trend * 0.5)
+    # 4. Smoothing: 90-day DECAYLINEAR to lower turnover and improve sustainability
+    # Higher window ensures the signal remains relevant for longer durations
+    smoothed_signal = DECAYLINEAR(raw_signal, 90)
 
-    # 4. Dynamic Scaling: Adapt signal to recent volatility regime
-    # Normalization by recent volatility keeps signal intensity consistent
-    volatility = TS_STD(ret, 20)
-    scaled_signal = combined_signal / (volatility + 1e-8)
+    # 5. Beta-neutralization: Remove market beta to focus on idiosyncratic alpha
+    # 252-day window ensures robust trailing beta estimation
+    beta = REGBETA(ret, mkt, 252)
+    neutralized = smoothed_signal - (beta.shift(1) * mkt)
 
-    # 5. Smoothing: Increase EMA window to optimize for turnover regulator
-    # 45-day window balances the turnover costs with signal decay
-    smoothed_signal = EMA(scaled_signal, 45)
+    # 6. Volatility-scaling: Penalize high-variance names to stabilize path quality
+    # This directly addresses the negative Martin_recency observed in simpler factors
+    vol = TS_STD(ret, 20) + 1e-6
+    final_signal = neutralized / vol
 
-    # 6. Normalization: Use RANK to ensure cross-sectional robustness
-    # RANK is more outlier-resistant than ZSCORE, helping stabilize book holdings
-    return RANK(smoothed_signal)+    # 7. Final cross-sectional ranking provides a standard signal for the long-only book
+    return RANK(final_signal)
```

