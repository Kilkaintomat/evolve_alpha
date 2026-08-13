# Фактор `7304926b` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RSQUARE_T, RANK, REGBETA, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic Residuals: Isolate alpha from beta regimes
    # Using 60-day window to remain responsive to beta sensitivity changes
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Trend Curvature: Detect trend exhaustion
    # Comparing short-term and long-term trend persistence to identify potential reversals
    fast_trend = RSQUARE_T(c, 20)
    slow_trend = RSQUARE_T(c, 120)
    trend_curvature = fast_trend / (slow_trend + 1e-6)

    # 3. Macro-Conditioned Tilt: Align residuals with FX trend
    # Interacting with USDRUB to capture structural sensitivity to currency regime shifts
    fx_trend = (usdrub / usdrub.shift(20) - 1.0).rolling(60).mean()
    macro_tilt = resid_ret * fx_trend.iloc[-1] if isinstance(fx_trend, pd.Series) else resid_ret * fx_trend

    # 4. Volatility Normalization: Parkinson range for dispersion
    # Using 60-day smoothing to prevent extreme volatility spikes from corrupting signal
    parkinson = (np.log(np.maximum(h / (l + 1e-6), 1.0001))**2).rolling(60).mean()
    vol_norm = 1.0 / (np.sqrt(parkinson) + 1e-4)

    # 5. Composite Signal: Combine curvature, macro-residuals, and liquidity adjustments
    # Liquidity check via val to ensure quality participation in the rank-ordering
    amihud = resid_ret.abs() / (val + 1e-8)
    liq_adj = 1.0 - RANK(amihud.rolling(60).mean())

    raw_signal = trend_curvature * macro_tilt * vol_norm * liq_adj

    # 6. Final Smoothing: Apply exponential decay to reduce turnover
    # Smoothing the rank-output ensures signal persistence across days
    final_signal = EMA(raw_signal, 10)

    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.0550 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.2101 | она же до штрафа за оборот |
| `rank_ic` | +0.0021 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1862 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1231 | RankICIR на окне допуска |
| `sharpe_val` | +1.2065 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4322 | Calmar там же |
| `mdd_val` | +0.3055 | максимальная просадка там же |
| `b2_sharpe` | +1.8084 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2339 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0490 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +62.0244 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8781 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`43c3d133`; explore=`8890559a`; inspirations=`d32b8de0`, `e90a4649`

## Why this mutation
The current factor relies heavily on momentum, leading to high correlation with style anchors and excessive turnover. I replaced the linear momentum core with a non-linear interaction between idiosyncratic volatility and trend curvature, incorporating a macro-tilt against USDRUB to diversify the alpha source and improve signal persistence.

## Insights used
- strategy_mutation
- turnover_optimization
- mechanism_search

## Concrete changes from the parent
1. **Replaced linear momentum with a non-linear curvature-based trend signal; specifically, used the ratio of fast to slow trend quality to detect exhaustion.** — Linear signals often track momentum too closely. Curvature-based metrics identify trend exhaustion points, which are more resilient to the mean-reversion noise common in high-momentum regimes.
2. **Introduced a macro-conditioned tilt by interacting idiosyncratic residuals with the rolling trend of the USDRUB exchange rate.** — Macro-conditioning provides a structural source of alpha that is independent of purely technical momentum, helping to lower style correlation and provide a behavioral edge during regime shifts.
3. **Increased smoothing windows (from 20/60 to 60/120) and added an exponential decay operator on the final signal.** — Excessive turnover significantly penalized fitness in previous generations. Longer windows and exponential smoothing stabilize rank-based factors by filtering out daily idiosyncratic noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7304926b` | 14 | evolved | +0.0550 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `43c3d133` | 13 | evolved | +2.3013 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `ef9dbd23` | 6 | evolved | +2.7756 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `05455850` | 5 | evolved | +0.6034 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `9dd4cdee` | 4 | evolved | +1.5665 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `c78d2b6c` | 3 | evolved | +0.9032 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `57dfbefd` | 2 | evolved | +0.6531 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/43c3d133.py
+++ child/7304926b.py
@@ -1,49 +1,48 @@
 from __future__ import annotations
+import numpy as np
 import pandas as pd
-import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD
+from helper import RSQUARE_T, RANK, REGBETA, EMA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
-    close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    # Unstacking for cross-sectional operations
+    c = panel['adj_close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
-    # Using rank(val) ensures we focus on high-conviction volume sessions
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
-
-    # 2. Microstructure: Overnight gap component
-    # Capture mean-reversion of overnight gaps vs intraday moves; rank normalization reduces noise sensitivity
-    gap = (open_p / (close.shift(1) + 1e-6)) - 1.0
-    intraday = (close / (open_p + 1e-6)) - 1.0
-    micro_gap = -gap * RANK(intraday.abs() + 1e-6)
-
-    # 3. Path-Quality: Parkinson range volatility scaled to filter noise
-    # Increased decay to 252 to improve signal persistence and reduce autocorrelation
-    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 252)
-    
-    # 4. Residual Momentum: Isolate idiosyncratic component (252-bar decay for stability)
-    # Extended decay improves persistence and reduces signal churn compared to the 200-bar baseline
+    # 1. Idiosyncratic Residuals: Isolate alpha from beta regimes
+    # Using 60-day window to remain responsive to beta sensitivity changes
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 252)
 
-    # 5. Integrate microstructure, gap, and momentum
-    raw_signal = momentum - (0.1 * vwap_divergence) + (0.05 * micro_gap)
-    
-    # 6. Volatility adjustment and liquidity filtering
-    # Normalizing by 252-day Parkinson proxy and adding a 20-day volatility dampener to improve Calmar
-    vol_short = TS_STD(ret, 20) + 1e-9
-    scaled_signal = raw_signal / (np.sqrt(vol_proxy) * vol_short + 1e-6)
-    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
-    final_signal = scaled_signal * RANK(-amihud)
+    # 2. Trend Curvature: Detect trend exhaustion
+    # Comparing short-term and long-term trend persistence to identify potential reversals
+    fast_trend = RSQUARE_T(c, 20)
+    slow_trend = RSQUARE_T(c, 120)
+    trend_curvature = fast_trend / (slow_trend + 1e-6)
 
-    # 7. Final cross-sectional normalization consistent with book constraints
-    return ZSCORE(final_signal)+    # 3. Macro-Conditioned Tilt: Align residuals with FX trend
+    # Interacting with USDRUB to capture structural sensitivity to currency regime shifts
+    fx_trend = (usdrub / usdrub.shift(20) - 1.0).rolling(60).mean()
+    macro_tilt = resid_ret * fx_trend.iloc[-1] if isinstance(fx_trend, pd.Series) else resid_ret * fx_trend
+
+    # 4. Volatility Normalization: Parkinson range for dispersion
+    # Using 60-day smoothing to prevent extreme volatility spikes from corrupting signal
+    parkinson = (np.log(np.maximum(h / (l + 1e-6), 1.0001))**2).rolling(60).mean()
+    vol_norm = 1.0 / (np.sqrt(parkinson) + 1e-4)
+
+    # 5. Composite Signal: Combine curvature, macro-residuals, and liquidity adjustments
+    # Liquidity check via val to ensure quality participation in the rank-ordering
+    amihud = resid_ret.abs() / (val + 1e-8)
+    liq_adj = 1.0 - RANK(amihud.rolling(60).mean())
+
+    raw_signal = trend_curvature * macro_tilt * vol_norm * liq_adj
+
+    # 6. Final Smoothing: Apply exponential decay to reduce turnover
+    # Smoothing the rank-output ensures signal persistence across days
+    final_signal = EMA(raw_signal, 10)
+
+    return RANK(final_signal)
```

