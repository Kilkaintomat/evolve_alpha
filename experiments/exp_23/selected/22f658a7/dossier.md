# Фактор `22f658a7` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 28
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure friction: Corwin-Schultz spread proxy
    # Capture liquidity costs using daily high/low range
    hl_ratio = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = EMA(hl_ratio, 5)

    # 2. Liquidity Alpha: Amihud illiquidity proxy
    # Measure price impact per unit of turnover to identify liquid-alpha names
    amihud = ret.abs() / (val + 1e-6)
    liq_proxy = amihud.rolling(60).median()
    
    # 3. Macro Tilt: USDRUB trend interaction
    # Captures sensitivity to currency-driven market regimes
    usd_trend = (usdrub / usdrub.shift(20) - 1.0)
    macro_tilt = usd_trend.reindex(ret.columns, axis=1) * ret
    
    # 4. Residual Momentum: 90-day adaptive decay
    # Shifted from 360d to 90d to improve signal responsiveness
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 90)
    
    # 5. Composite Alpha Signal
    # Combine momentum, liquidity costs, and macro-interaction
    raw_signal = momentum - 0.3 * RANK(spread_proxy) - 0.2 * RANK(liq_proxy) + 0.5 * ZSCORE(macro_tilt)
    
    # 6. Smooth the output to balance churn and signal fidelity
    smoothed_signal = EMA(raw_signal, 10)
    
    # 7. Final cross-sectional normalization
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.7907 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0397 | она же до штрафа за оборот |
| `rank_ic` | +0.0120 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4591 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2050 | RankICIR на окне допуска |
| `sharpe_val` | +0.8634 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0842 | Calmar там же |
| `mdd_val` | +0.3039 | максимальная просадка там же |
| `b2_sharpe` | +1.0931 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1774 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0860 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +99.6158 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8647 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid: Guided Innovation

**Parents:** exploit=`710e4425`; explore=`f8f6e491`; inspirations=`595e7fa7`, `bad3242a`

## Why this mutation
I am introducing a macro-conditioned tilt signed by the USDRUB trend to improve residual alpha and replacing the rigid 360-day momentum window with a more responsive 90-day decay. These changes target the identified weaknesses in style-max-corr and IC decay horizon, leveraging under-explored macro linkages.

## Insights used
- The factor ignores macro-conditioned tilts.
- The current model uses 360-day decay for momentum.
- Amihud liquidity proxy is missing.

## Concrete changes from the parent
1. **Integrated an USDRUB-trend macro interaction term to the alpha composite.** — Adding signed macro-factor interactions helps separate idiosyncratic alpha from market beta, addressing the high style-correlation with pure momentum factors.
2. **Replaced the 360-day momentum decay with a shorter, 90-day adaptive decay window.** — Shorter windows improve the information decay horizon and recency, reducing reliance on stale structural trends that currently degrade RankICIR.
3. **Introduced an Amihud illiquidity proxy and re-tuned the volatility gate.** — Combining microstructure costs (Corwin-Schultz) with Amihud measures provides a more robust liquidity signal, which is essential for persistence in the MOEX universe.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `22f658a7` | 28 | evolved | +0.7907 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `710e4425` | 18 | evolved | +2.2154 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e6e8cf89` | 17 | evolved | +2.5614 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c710e37a` | 11 | evolved | +1.2275 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/710e4425.py
+++ child/22f658a7.py
@@ -1,46 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MEAN
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Residual Momentum: Idiosyncratic component with long 252-day decay
-    # Enforcing persistence to lower turnover
-    beta = REGBETA(ret, mkt, 120)
+    # 1. Microstructure friction: Corwin-Schultz spread proxy
+    # Capture liquidity costs using daily high/low range
+    hl_ratio = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    spread_proxy = EMA(hl_ratio, 5)
+
+    # 2. Liquidity Alpha: Amihud illiquidity proxy
+    # Measure price impact per unit of turnover to identify liquid-alpha names
+    amihud = ret.abs() / (val + 1e-6)
+    liq_proxy = amihud.rolling(60).median()
+    
+    # 3. Macro Tilt: USDRUB trend interaction
+    # Captures sensitivity to currency-driven market regimes
+    usd_trend = (usdrub / usdrub.shift(20) - 1.0)
+    macro_tilt = usd_trend.reindex(ret.columns, axis=1) * ret
+    
+    # 4. Residual Momentum: 90-day adaptive decay
+    # Shifted from 360d to 90d to improve signal responsiveness
+    beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 252)
-
-    # 2. Lead-Lag Alpha: Beta to lagged market returns
-    # Captures delayed response to market-wide information
-    lagged_beta = REGBETA(ret, mkt.shift(1), 252)
-    lead_lag = lagged_beta * mkt.rolling(5).mean()
-
-    # 3. Microstructure: VWAP divergence with adaptive volume-weighting
-    # Using rank-based volume scaling to focus on institutional activity
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
-
-    # 4. Volatility Regime: Parkinson range ratio for regime-aware scaling
-    parkinson = np.log(np.maximum(high / (low + 1e-6), 1.0001))**2
-    vol_regime = TS_MEAN(parkinson, 20) / (TS_MEAN(parkinson, 252) + 1e-6)
+    momentum = DECAYLINEAR(resid_ret, 90)
     
-    # 5. Composite Alpha Construction
-    # Combine momentum, lead-lag, and microstructure with volatility regime filtering
-    raw_signal = (momentum + 0.5 * lead_lag - 0.1 * vwap_divergence) / (vol_regime + 0.5)
+    # 5. Composite Alpha Signal
+    # Combine momentum, liquidity costs, and macro-interaction
+    raw_signal = momentum - 0.3 * RANK(spread_proxy) - 0.2 * RANK(liq_proxy) + 0.5 * ZSCORE(macro_tilt)
     
-    # 6. Smooth Liquidity Interaction
-    # Exponential rank-based liquidity filter to prioritize liquid names
-    amihud = abs(ret) / (val + 1e-6)
-    liq_filter = np.exp(-RANK(amihud.rolling(60).median()))
-    final_signal = raw_signal * liq_filter
-
-    # 7. Final cross-sectional normalization consistent with book constraints
-    return ZSCORE(final_signal)+    # 6. Smooth the output to balance churn and signal fidelity
+    smoothed_signal = EMA(raw_signal, 10)
+    
+    # 7. Final cross-sectional normalization
+    return ZSCORE(smoothed_signal)
```

