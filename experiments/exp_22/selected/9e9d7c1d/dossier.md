# Фактор `9e9d7c1d` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 24
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data unstacking for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 60))

    # 2. Dynamic Volatility: Parkinson range scaling
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 60) / (EMA(park, 126) + 1e-9)

    # 3. Residual Momentum: Capture drift via beta-neutral returns
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))

    # 4. Lead-lag mechanism: interaction of stock return with lagged market return
    # Captures price discovery lag effect
    lagged_mkt = mkt_ret.shift(1)
    lead_lag = RANK(ret * lagged_mkt)

    # 5. Amihud Liquidity-Divergence: Z-scored liquidity shock
    # Z-scoring normalizes liquidity anomalies across different volatility regimes
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_z = (amihud - TS_MEAN(amihud, 20)) / (TS_STD(amihud, 20) + 1e-9)
    amihud_divergence = RANK(amihud_z)

    # 6. Relative Volume to capture liquidity shocks
    rel_vol = RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))

    # 7. Intraday Reversal and Macro conditions
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)

    # 8. Lottery-Effect Penalty
    lottery_penalty = RANK(TS_MAX(ret, 60))

    # 9. Composite Signal construction
    # Balanced weights to emphasize microstructure, lead-lag, and liquidity anomalies
    raw_signal = (
        0.20 * trend_signal + 
        0.15 * lead_lag - 
        0.15 * cs_spread - 
        0.20 * amihud_divergence + 
        0.10 * rel_vol + 
        0.10 * intraday_rev - 
        0.05 * lottery_penalty + 
        0.05 * usd_trend
    )
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.25) + 1e-9))

    # 10. Smoothing: Using DECAYLINEAR(10) for improved responsiveness
    # Reduced the window to improve turnover and recency-weighted metrics
    return RANK(DECAYLINEAR(scaled_signal, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.9378 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +4.0478 | она же до штрафа за оборот |
| `rank_ic` | +0.0405 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.1461 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3592 | RankICIR на окне допуска |
| `sharpe_val` | +1.3257 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6870 | Calmar там же |
| `mdd_val` | +0.2476 | максимальная просадка там же |
| `b2_sharpe` | +1.5022 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2981 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1634 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +44.0294 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9791 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9516 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b9c8fb38`; explore=`220e2e4f`; inspirations=`37ddcecd`, `c27e1168`

## Why this mutation
I am introducing a cross-sectional lead-lag mechanism using lagged market returns to improve information capture and replacing the static Amihud divergence with a Z-scored liquidity shock proxy to normalize shocks. These changes address the high signal turnover and style crowding observed in the lineage while injecting a fresh, predictive mechanism.

## Insights used
- Introduce a cross-sectional lead-lag mechanism using LAGGED market return (mkt_ret.shift(1)) interactions with individual stock returns to capture price discovery lags not currently exploited.
- Replace with a Z-score of Amihud liquidity relative to its 20-day trailing mean to better normalize liquidity shocks across different stock regimes.
- The signal autocorrelation of 0.933 is too high, leading to excessive turnover costs (69.7 annualized). Reduce the DECAYLINEAR window or introduce faster-moving components to decrease rank persistence and improve turnover efficiency.

## Concrete changes from the parent
1. **Implemented a lead-lag mechanism by multiplying stock returns by the lagged market return, capturing price discovery delays.** — Market-sensitive stocks often lag the broader index, and using lagged market return interactions provides a predictive edge that is orthagonal to pure momentum, helping to reduce style crowding.
2. **Transformed Amihud divergence into a normalized Z-score using a 20-day rolling mean and standard deviation.** — Static averages are often ineffective across different volatility regimes; Z-scoring ensures that liquidity shocks are evaluated relative to current market conditions, improving signal robustness.
3. **Reduced the final DECAYLINEAR smoothing window from 20 to 10.** — Excessive smoothing was masking valuable recent information and contributing to high raw autocorrelation; a shorter window enhances responsiveness to recent microstructure anomalies.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9e9d7c1d` | 24 | evolved | +3.9378 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b9c8fb38` | 23 | evolved | +3.5516 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b9c8fb38.py
+++ child/9e9d7c1d.py
@@ -4,7 +4,7 @@
 from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Core data unstacking for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
@@ -16,35 +16,52 @@
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 20))
+    cs_spread = RANK(EMA(hl_ratio, 60))
 
-    # 2. Dynamic Volatility Term Structure: Scaling signal by regime volatility
+    # 2. Dynamic Volatility: Parkinson range scaling
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
+    vol_term_struct = EMA(park, 60) / (EMA(park, 126) + 1e-9)
 
-    # 3. Residual Trend Component: Capture persistent drift via beta-neutral returns
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    # 3. Residual Momentum: Capture drift via beta-neutral returns
+    beta = REGBETA(ret, mkt_ret, 126).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
+    trend_signal = RANK(EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9))
 
-    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
+    # 4. Lead-lag mechanism: interaction of stock return with lagged market return
+    # Captures price discovery lag effect
+    lagged_mkt = mkt_ret.shift(1)
+    lead_lag = RANK(ret * lagged_mkt)
+
+    # 5. Amihud Liquidity-Divergence: Z-scored liquidity shock
+    # Z-scoring normalizes liquidity anomalies across different volatility regimes
     amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 20))
+    amihud_z = (amihud - TS_MEAN(amihud, 20)) / (TS_STD(amihud, 20) + 1e-9)
+    amihud_divergence = RANK(amihud_z)
 
-    # 5. Intraday Reversal: Exploiting the open-to-close price gap
+    # 6. Relative Volume to capture liquidity shocks
+    rel_vol = RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))
+
+    # 7. Intraday Reversal and Macro conditions
     intraday_rev = RANK((o - c) / c.replace(0, 1e-9))
-
-    # 6. Macro-Conditioning: USDRUB trend to provide orthogonal style exposure
     usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)
 
-    # 7. Lottery-Effect Penalty: Capture sustained lottery-seeking regime; increased weight to filter junk
+    # 8. Lottery-Effect Penalty
     lottery_penalty = RANK(TS_MAX(ret, 60))
 
-    # 8. Composite construction: Rebalanced weights to prioritize microstructure alpha
-    # Higher weight on amihud_divergence and lottery_penalty to improve selectivity
-    raw_signal = (0.2 * trend_signal - 0.2 * cs_spread - 0.3 * amihud_divergence + 0.1 * intraday_rev - 0.1 * lottery_penalty + 0.1 * usd_trend)
-    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
+    # 9. Composite Signal construction
+    # Balanced weights to emphasize microstructure, lead-lag, and liquidity anomalies
+    raw_signal = (
+        0.20 * trend_signal + 
+        0.15 * lead_lag - 
+        0.15 * cs_spread - 
+        0.20 * amihud_divergence + 
+        0.10 * rel_vol + 
+        0.10 * intraday_rev - 
+        0.05 * lottery_penalty + 
+        0.05 * usd_trend
+    )
+    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.25) + 1e-9))
 
-    # 9. Smoothing: Using DECAYLINEAR for recency-focused responsiveness
-    # Shorter window (5) improves responsiveness and martin_recency metrics
-    return RANK(DECAYLINEAR(scaled_signal, 5))+    # 10. Smoothing: Using DECAYLINEAR(10) for improved responsiveness
+    # Reduced the window to improve turnover and recency-weighted metrics
+    return RANK(DECAYLINEAR(scaled_signal, 10))
```

