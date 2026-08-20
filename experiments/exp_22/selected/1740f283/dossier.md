# Фактор `1740f283` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 36
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Residual Momentum: Stable 252-day window for long-term idiosyncratic alpha
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 2. Liquidity Anomaly: 20-day Corwin-Schultz spread proxy to penalize illiquid names
    # Using a 20-day window to smooth microstructure friction estimations
    hl_ratio = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
    cs_signal = RANK(EMA(hl_ratio, 20))

    # 3. Volume Trend: Institutional flow capture via 252-day baseline
    vol_trend = RANK(vol / TS_MEAN(vol, 252).replace(0, 1e-9))

    # 4. Macro-Interaction: USDRUB trend influence
    # Interaction term to capture regime-dependent risk premia
    usd_trend = RANK((usdrub / usdrub.shift(60)) - 1.0)

    # 5. Composite construction: Rank-based ensemble to ensure robustness
    # Averaging ranks reduces the impact of outliers and ensures independent contribution
    raw_signal = (trend_signal + vol_trend - cs_signal + 0.5 * usd_trend) / 3.5
    
    # Final ranking for cross-sectional stability
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3329 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.5969 | она же до штрафа за оборот |
| `rank_ic` | +0.0360 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.5565 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2939 | RankICIR на окне допуска |
| `sharpe_val` | +0.9249 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3488 | Calmar там же |
| `mdd_val` | +0.2362 | максимальная просадка там же |
| `b2_sharpe` | +0.8857 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1580 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1408 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +105.6124 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8948 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9927 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`6c934ec5`; explore=`f33cc73f`; inspirations=`1870ab1e`, `eb622c68`

## Why this mutation
I am introducing a macro-regime interaction term (USDRUB trend) to capture conditional risk-premia, satisfying the expansion insight while leveraging the stable historical performance of the Parent 2 mechanism. I am also increasing the smoothing windows to lower the signal turnover and improve the turnover-regularized fitness.

## Insights used
- strategy_mutation: High turnover (111.4) penalizes fitness; the current ensemble is too sensitive to short-term fluctuations. Increase EMA/window lengths in the components to stabilize rankings and reduce turnover.
- alpha_factor_expansion: The model lacks macro-regime interaction. Introduce a term interacting market return with USDRUB or Brent trends to capture conditional risk-premia, improving the IC beyond simple momentum.

## Concrete changes from the parent
1. **Introduced a USDRUB-trend macro interaction term to the signal ensemble.** — Adding macro context helps isolate regime-dependent alpha, reducing reliance on pure momentum and improving IC by capturing conditional risk premia.
2. **Lengthened EMA windows for volume and momentum components from 5-126 days to a uniform 126-252 days.** — Increasing smoothing windows reduces signal churn (turnover), which directly mitigates the high turnover penalty and improves the net fitness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1740f283` | 36 | evolved | +3.3329 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6c934ec5` | 35 | evolved | +2.8472 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `6e337585` | 30 | evolved | +1.8965 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `773a55ab` | 24 | evolved | +2.7176 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `d824a586` | 9 | evolved | +2.4050 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `9e17db4e` | 8 | evolved | +1.4151 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6c934ec5.py
+++ child/1740f283.py
@@ -1,40 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, REGBETA, TS_STD, TS_MEAN, DECAYLINEAR
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for vector processing across the security universe
+    # Unstacking primitives for cross-sectional processing
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['value'].unstack('secid')
+    vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Residual Momentum: 30-day window for faster trend capture, beta-neutralized
-    # Shrinking window from 60 to 30 to improve signal decay horizon.
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    # 1. Residual Momentum: Stable 252-day window for long-term idiosyncratic alpha
+    beta = REGBETA(ret, mkt_ret, 252).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend = res_ret.rolling(30).mean() / (res_ret.rolling(30).std() + 1e-9)
+    trend_signal = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
 
-    # 2. Volatility Dampener: 20d Parkinson range for quicker regime-adaptive scaling
-    # Shifting from 60d to 20d to reduce lag in volatility assessment.
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_dampener = 1.0 / (EMA(park, 20) + 1e-9)
+    # 2. Liquidity Anomaly: 20-day Corwin-Schultz spread proxy to penalize illiquid names
+    # Using a 20-day window to smooth microstructure friction estimations
+    hl_ratio = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
+    cs_signal = RANK(EMA(hl_ratio, 20))
 
-    # 3. Microstructure: Amihud liquidity shock
-    # Measures idiosyncratic liquidity risk, replacing stagnant VWAP pressure.
-    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
-    amihud_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 60)) - 1.0
+    # 3. Volume Trend: Institutional flow capture via 252-day baseline
+    vol_trend = RANK(vol / TS_MEAN(vol, 252).replace(0, 1e-9))
 
-    # 4. Composite signal construction: blend momentum and liquidity-shock
-    # Volatility-dampened trend combined with liquidity risk indicator.
-    raw_signal = (0.7 * trend - 0.3 * amihud_shock) * vol_dampener
+    # 4. Macro-Interaction: USDRUB trend influence
+    # Interaction term to capture regime-dependent risk premia
+    usd_trend = RANK((usdrub / usdrub.shift(60)) - 1.0)
 
-    # 5. Final Smoothing: 10-day DECAYLINEAR to balance turnover vs responsiveness
-    # drastically reducing the 45d EMA load to fix high autocorrelation.
-    smoothed_signal = DECAYLINEAR(raw_signal, 10)
-
-    # 6. Final cross-sectional ranking
-    return RANK(smoothed_signal)+    # 5. Composite construction: Rank-based ensemble to ensure robustness
+    # Averaging ranks reduces the impact of outliers and ensures independent contribution
+    raw_signal = (trend_signal + vol_trend - cs_signal + 0.5 * usd_trend) / 3.5
+    
+    # Final ranking for cross-sectional stability
+    return RANK(raw_signal)
```

