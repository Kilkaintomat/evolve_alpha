# Фактор `53e4ac03` — эксперимент exp_22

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
from helper import RANK, EMA, REGBETA, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the security universe
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Momentum: 30-day window for faster trend capture, beta-neutralized
    # Uses 30d rolling mean to capture short-term trend strength.
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = res_ret.rolling(30).mean() / (res_ret.rolling(30).std() + 1e-9)

    # 2. Volatility Dampener: 10d Parkinson range for quicker regime-adaptive scaling
    # Shortened window from 20d to 10d to reduce lag in volatility assessment.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (EMA(park, 10) + 1e-9)

    # 3. Microstructure: Amihud liquidity shock
    # Measures idiosyncratic liquidity risk to isolate structural microstructure anomalies.
    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
    amihud_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 60)) - 1.0

    # 4. Overnight Gap: Capture panic-selling reversals
    # Diversifies alpha away from trend-following by looking at overnight price gaps.
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 20))

    # 5. Composite signal construction: blend momentum, liquidity-shock, and gap
    # Volatility-dampened trend combined with liquidity risk and overnight signals.
    raw_signal = (0.5 * trend - 0.25 * amihud_shock + 0.25 * gap_signal) * vol_dampener

    # 6. Final cross-sectional ranking
    # Direct ranking without secondary smoothing to maximize signal information horizon.
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8784 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4211 | она же до штрафа за оборот |
| `rank_ic` | +0.0242 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.5070 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0017 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3257 | RankICIR на окне допуска |
| `sharpe_val` | +1.1730 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6868 | Calmar там же |
| `mdd_val` | +0.2261 | максимальная просадка там же |
| `b2_sharpe` | +2.3765 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3111 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0786 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +217.0556 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4091 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9967 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4cb576fd`; explore=`6c934ec5`; inspirations=`5c9da624`, `05d678b1`

## Why this mutation
I am addressing the high signal autocorrelation and negative consistency (Martin_recency) by reducing the smoothing lag and introducing a volatility-weighted 'gap' feature to capture overnight information. This approach diversifies the alpha source while maintaining the proven residual momentum mechanism, with targeted lower windows to improve responsiveness to recent market regimes.

## Insights used
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Removed redundant signal smoothing and shortened volatility dampener window; specifically removed DECAYLINEAR(10) and shortened Parkinson window from 20d to 10d.** — High signal autocorrelation (0.941) suggests excessive lag; by removing the redundant DECAYLINEAR layer and accelerating the volatility dampener, the signal becomes more responsive to intraday/short-term price shifts and reduces MDD.
2. **Introduced an overnight gap signal (Open/Close ratio) to capture short-term microstructure reversals.** — The current mechanism relies solely on residual momentum and liquidity shocks; incorporating an overnight gap signal introduces an orthogonal source of alpha, helping to break style crowding and improve Martin_recency consistency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `53e4ac03` | 36 | evolved | +1.8784 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `4cb576fd` | 34 | evolved | +1.7885 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `934a92bb` | 30 | evolved | +2.3749 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b452be60` | 20 | evolved | +3.0771 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `b37f8fc3` | 19 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4cb576fd.py
+++ child/53e4ac03.py
@@ -1,44 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGN, DELTA, WMA_CN, CORR
+from helper import RANK, EMA, REGBETA, TS_STD, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitive market data for cross-sectional processing
+    # Unstacking primitives for vector processing across the security universe
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     v = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Macro-Conditioning: Smoothed USDRUB regime weight (252d trend)
-    # Captures broader macro-cycles to bias the momentum signal without introducing high-freq churn
-    usd_regime = EMA(DELTA(np.log(usdrub), 252), 60)
+    # 1. Residual Momentum: 30-day window for faster trend capture, beta-neutralized
+    # Uses 30d rolling mean to capture short-term trend strength.
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend = res_ret.rolling(30).mean() / (res_ret.rolling(30).std() + 1e-9)
 
-    # 2. Dual-Horizon Volatility Dampener: Combining 20d (reactive) and 252d (structural)
-    # Prevents signal saturation in volatile regimes by scaling conviction based on stability
+    # 2. Volatility Dampener: 10d Parkinson range for quicker regime-adaptive scaling
+    # Shortened window from 20d to 10d to reduce lag in volatility assessment.
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_dampener = 1.0 / (np.log1p(EMA(park, 20) + EMA(park, 252)) + 1.0)
+    vol_dampener = 1.0 / (EMA(park, 10) + 1e-9)
 
-    # 3. Structural Momentum: Rank-based beta-neutral trend
-    # Using a 252d lookback for residual returns to favor longer-term trend persistence
-    beta = REGBETA(ret, mkt_ret, 252).shift(1)
-    res_ret = ret - beta * mkt_ret
-    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
+    # 3. Microstructure: Amihud liquidity shock
+    # Measures idiosyncratic liquidity risk to isolate structural microstructure anomalies.
+    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
+    amihud_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 60)) - 1.0
 
-    # 4. Liquidity-Momentum Filter: Price-Volume Correlation (20d)
-    # Captures institutional accumulation/distribution patterns to refine trend signals
-    pv_corr = CORR(ret, v, 20)
-    
-    # 5. Composite Signal Construction: Weighted for stability and alpha source diversity
-    # Combining trend and conviction (PV correlation) scaled by the vol_dampener
-    raw_signal = (0.6 * trend + 0.4 * RANK(pv_corr)) * vol_dampener * SIGN(usd_regime)
+    # 4. Overnight Gap: Capture panic-selling reversals
+    # Diversifies alpha away from trend-following by looking at overnight price gaps.
+    gap = (o / c.shift(1)) - 1.0
+    gap_signal = RANK(EMA(gap, 20))
 
-    # 6. Final Smoothing: WMA_CN(60) to reduce high-frequency rank jitter
-    # Higher smoothing window actively targets the 57.0 annual turnover issue found in lineage
-    smoothed_signal = WMA_CN(raw_signal, 60)
+    # 5. Composite signal construction: blend momentum, liquidity-shock, and gap
+    # Volatility-dampened trend combined with liquidity risk and overnight signals.
+    raw_signal = (0.5 * trend - 0.25 * amihud_shock + 0.25 * gap_signal) * vol_dampener
 
-    # Final cross-sectional ranking ensures alpha remains book-neutral and stable
-    return RANK(smoothed_signal)+    # 6. Final cross-sectional ranking
+    # Direct ranking without secondary smoothing to maximize signal information horizon.
+    return RANK(raw_signal)
```

