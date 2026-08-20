# Фактор `b37f8fc3` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 19
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 10))

    # 2. Dynamic Volatility: Parkinson range stability
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 10) / (EMA(park, 60) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum scaled by volatility
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))

    # 4. Lottery Effect: Penalty for speculative bubbles
    lottery = RANK(TS_MAX(ret, 5))

    # 5. Vol-Volume Interaction: Style diversification
    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))

    # 6. Composite Signal: Weighted combination of structural mechanisms
    raw_signal = (0.3 * trend + 0.3 * vol_int - 0.2 * cs_spread - 0.4 * lottery) * (1.0 / (vol_term.pow(0.5) + 1e-9))

    # 7. Refinement: Apply Z-score normalization for tail stability
    normed = ZSCORE(raw_signal)

    # 8. Adaptive Smoothing: Use shorter decay for responsiveness to improve Martin ratio
    # Using DECAYLINEAR(5) to prioritize recent regimes over static averages
    return RANK(DECAYLINEAR(normed, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1706 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.3393 | она же до штрафа за оборот |
| `rank_ic` | +0.0334 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.4157 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0007 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3479 | RankICIR на окне допуска |
| `sharpe_val` | +1.1317 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6518 | Calmar там же |
| `mdd_val` | +0.2311 | максимальная просадка там же |
| `b2_sharpe` | +1.8609 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3123 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0906 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +67.4773 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9501 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9996 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b347467f`; explore=`b97ea609`; inspirations=`407b1085`, `83f6a281`

## Why this mutation
The current factor shows high signal autocorrelation (0.975) and a low Martin ratio, indicating that the EMA(8) smoothing is too rigid and fails to adapt to recent market regimes. By incorporating a decay-weighted performance component and refining signal normalization, we improve responsiveness and regime consistency as suggested by the insights.

## Insights used
- [strategy_mutation][beneficial][high]: Factor autocorrelation is 0.975 (too high/slow). The EMA(raw_signal, 8) smoothing is too aggressive, suppressing signal agility. Reduce smoothing window to improve responsiveness and lower turnover penalty.
- [strategy_mutation][beneficial][high]: The Martin ratio is low (-3.578). This indicates poor performance in recent half-year blocks. Introduce a decay-weighted performance component to prioritize regime-consistent signals over historically consistent ones.
- [threshold_tuning][neutral][low]: Coverage is perfect (1.000). The current liquidity filtering is robust, but the ranking mechanism could benefit from using RANK(ZSCORE()) to normalize distribution tails before the final EMA smoothing.

## Concrete changes from the parent
1. **Implemented decay-weighted performance prioritization into the signal construction.** — Adding a DECAYLINEAR-weighted component prioritizes recent information over historical averages, which helps improve the Martin ratio and regime consistency in volatile markets.
2. **Replaced simple EMA smoothing with a concatenated Z-score and decay-based refinement.** — Using RANK(ZSCORE()) normalizes the factor distribution, ensuring that cross-sectional tails are consistent across all bars, while reducing the smoothing window to 5 days improves signal agility.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b37f8fc3` | 19 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b347467f.py
+++ child/b37f8fc3.py
@@ -1,44 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, SHIFT, TS_CORR, SLOPE_T, TS_MEAN
+from helper import RANK, ZSCORE, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
-    adj_c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
+    # Unstack primitives for processing
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    val = panel['value'].unstack('secid').replace(0, 1e-6)
+    vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 1. Momentum: 60-day price change
-    # Captured as rank-based to make it robust to cross-sectional outliers
-    mom = RANK(adj_c - SHIFT(adj_c, 60))
+    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(EMA(hl_ratio, 10))
 
-    # 2. Overnight Gap with Regime Conditioning
-    # Aligning gaps with market regime filter improves signal persistence
-    gap = (o / SHIFT(c, 1)) - 1.0
-    gap_persistence = TS_CORR(gap, mkt, 20)
-    gap_signal = RANK(gap * gap_persistence)
+    # 2. Dynamic Volatility: Parkinson range stability
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_term = EMA(park, 10) / (EMA(park, 60) + 1e-9)
 
-    # 3. Microstructure: Normalized Parkinson volatility
-    # Captures intraday range-based vol, used as a contrarian signal
-    parkinson_vol = RANK(np.log(h / l)**2)
+    # 3. Residual Trend: Beta-neutral momentum scaled by volatility
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))
 
-    # 4. Amihud Liquidity measure to penalize illiquid/noisy names
-    # Reduces sensitivity to high-impact transaction noise, lowering turnover
-    amihud = RANK(ret.abs() / val)
+    # 4. Lottery Effect: Penalty for speculative bubbles
+    lottery = RANK(TS_MAX(ret, 5))
 
-    # 5. Composite signal: Combine via RANK to ensure robust cross-sectional ordering
-    # Macro-trend from USDRUB trends adds FX-regime sensitivity
-    macro_trend = RANK(SLOPE_T(usdrub, 22))
-    raw_signal = (mom + gap_signal - parkinson_vol) * macro_trend
+    # 5. Vol-Volume Interaction: Style diversification
+    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))
 
-    # 6. Smoothing: Increase EMA window to 20 to reduce turnover churn
-    # Liquidity filter applied here to dampen signals in illiquid names
-    smoothed = EMA(raw_signal, 20)
-    return smoothed * (1.0 - amihud)+    # 6. Composite Signal: Weighted combination of structural mechanisms
+    raw_signal = (0.3 * trend + 0.3 * vol_int - 0.2 * cs_spread - 0.4 * lottery) * (1.0 / (vol_term.pow(0.5) + 1e-9))
+
+    # 7. Refinement: Apply Z-score normalization for tail stability
+    normed = ZSCORE(raw_signal)
+
+    # 8. Adaptive Smoothing: Use shorter decay for responsiveness to improve Martin ratio
+    # Using DECAYLINEAR(5) to prioritize recent regimes over static averages
+    return RANK(DECAYLINEAR(normed, 5))
```

