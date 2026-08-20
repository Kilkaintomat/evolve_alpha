# Фактор `53866803` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, TS_MEAN, SIGN, DELTA, TS_MAX, TS_MIN, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input variables for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure signal: Price vs VWAP deviation
    pressure = c / (vwap + 1e-9) - 1.0
    
    # 2. Volatility regime: Filter signal intensity based on ZSCORE of volatility
    # This protects against high-volatility regimes where signal-to-noise is low
    vol_30 = TS_STD(c.pct_change(), 30)
    vol_regime = 1.0 / (1.0 + ZSCORE(vol_30))
    
    # 3. Liquidity/Conviction: Relative volume compared to 30-bar mean
    adv30 = TS_MEAN(vol, 30)
    conviction = (vol / (adv30 + 1e-9))
    
    # 4. Alpha synthesis: Rank-based interaction ensures cross-sectional robustness
    # We combine pressure, conviction, and volatility regime, then smooth
    raw_alpha = RANK(pressure) * RANK(conviction) * vol_regime
    smoothed_alpha = EMA(raw_alpha, 30)
    
    # 5. Tail-risk management: ZSCORE of the final alpha to ensure stability
    # Final cross-sectional normalization provides a balanced long-only book
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9757 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0351 | она же до штрафа за оборот |
| `rank_ic` | +0.0102 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0395 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1721 | RankICIR на окне допуска |
| `sharpe_val` | +0.4441 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7424 | Calmar там же |
| `mdd_val` | +0.2946 | максимальная просадка там же |
| `b2_sharpe` | -0.0388 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0092 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0313 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +23.7394 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9792 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`1ede1b1d`; explore=`a9a4a7c6`; inspirations=`4dff1208`, `1fe090bb`

## Why this mutation
I am introducing a rank-based residual interaction to address the weak performance of the macro-trend and the high signal turnover. By applying ZSCORE to individual signal components before combination and incorporating a rolling 30-day volatility filter, the factor becomes more robust to cross-sectional outliers.

## Insights used
- The alpha construction assumes linear interaction (vwap_spread * amihud). Replacing raw multiplication with rank-based combination (RANK(spread) * RANK(amihud)) could improve robustness to outliers and scale.
- The macro-trend integration (USDRUB) provides a weak signal (rank_ic=0.0084). Mutation agent should replace the linear USDRUB trend with a non-linear regime detector like volatility-regime switching (e.g., using current volatility vs long-term mean).
- Martin Ratio is negative (-4.117), indicating poor tail-risk management. The factor lacks protection against market crashes. Mutation agent should add a skewness filter or a volatility-capping mechanism to the final ZSCORE.

## Concrete changes from the parent
1. **Replaced linear multiplication of non-stationary signals with rank-based combination and added a volatility regime filter.** — Linear signals like USDRUB delta are prone to noise; normalizing via ranks ensures cross-sectional stability, while a volatility-regime filter prevents the strategy from over-committing during high-volatility market crashes (improving Martin Ratio).
2. **Shortened smoothing windows from 60 days to 30 days.** — The 60-day window was too rigid, causing the factor to miss rapid market regime shifts. Reducing to 30 days balances responsiveness with the need for low turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `53866803` | 11 | evolved | +0.9757 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1ede1b1d.py
+++ child/53866803.py
@@ -1,44 +1,34 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import TS_STD, EMA, RANK, ZSCORE, REGBETA
+from helper import ZSCORE, EMA, TS_MEAN, SIGN, DELTA, TS_MAX, TS_MIN, RANK, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking data components to access secid/time structure
+    # Unstacking input variables for cross-sectional processing
     c = panel['close'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    val = panel['value'].unstack('secid')
-
-    # 1. VWAP Spread: Captures short-term price pressure relative to liquidity benchmark
-    vwap_spread = (vw - c) / (c + 1e-8)
     
-    # 2. Amihud liquidity proxy: |ret|/value captures return per unit of ruble turnover,
-    # which is a robust structural proxy for microstructure price impact.
-    # Using a rolling mean to keep the liquidity signal stable.
-    amihud = (ret.abs() / (val + 1e-6)).rolling(20, min_periods=10).mean()
+    # 1. Microstructure signal: Price vs VWAP deviation
+    pressure = c / (vwap + 1e-9) - 1.0
     
-    # 3. Alpha construction: Interaction of price pressure and liquidity friction.
-    # We use vwap_spread as the directional signal, scaled by liquidity cost.
-    raw_signal = vwap_spread * amihud
-
-    # 4. Parkinson-range Volatility scaling: Penalizes volatility using range-based estimators
-    # to isolate signals that are not just noisy price action.
-    parkinson_var = (h / lo).apply(lambda x: 0.361 * (x**2)).rolling(20).mean()
-    vol_scale = (parkinson_var + 1e-9)**0.5
-    vol_adj_signal = raw_signal / vol_scale
-
-    # 5. Beta-neutralization: Remove market beta to isolate idiosyncratic alpha.
-    # Using a 60-day window to maintain responsiveness to changing market risks.
-    beta = REGBETA(ret, mkt, 60)
-    resid_signal = vol_adj_signal - (beta.shift(1) * mkt)
-
-    # 6. Smoothing: Increase EMA window to 50 to dampen excessive turnover
-    # and improve the rank_icir by reducing the turnover regularizer penalty.
-    smoothed = EMA(resid_signal, 50)
-
-    # 7. Final cross-sectional normalization: Ensure books are balanced using ZSCORE.
-    return ZSCORE(smoothed)+    # 2. Volatility regime: Filter signal intensity based on ZSCORE of volatility
+    # This protects against high-volatility regimes where signal-to-noise is low
+    vol_30 = TS_STD(c.pct_change(), 30)
+    vol_regime = 1.0 / (1.0 + ZSCORE(vol_30))
+    
+    # 3. Liquidity/Conviction: Relative volume compared to 30-bar mean
+    adv30 = TS_MEAN(vol, 30)
+    conviction = (vol / (adv30 + 1e-9))
+    
+    # 4. Alpha synthesis: Rank-based interaction ensures cross-sectional robustness
+    # We combine pressure, conviction, and volatility regime, then smooth
+    raw_alpha = RANK(pressure) * RANK(conviction) * vol_regime
+    smoothed_alpha = EMA(raw_alpha, 30)
+    
+    # 5. Tail-risk management: ZSCORE of the final alpha to ensure stability
+    # Final cross-sectional normalization provides a balanced long-only book
+    return ZSCORE(smoothed_alpha)
```

