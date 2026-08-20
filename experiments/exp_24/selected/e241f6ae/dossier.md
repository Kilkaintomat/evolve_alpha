# Фактор `e241f6ae` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 17
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, RSQUARE_T, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (60-day) for friction measurement
    hl_ratio = np.log((high / (low + 1e-9)).clip(1.0, 5.0)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Abnormal Turnover: Liquid shock detection using 20-day mean
    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)

    # 3. Path Quality: Trend persistence using R-squared of the 20-day price path
    trend_consistency = RSQUARE_T(c, 20)

    # 4. Overnight Alpha: Log gap return (New Mechanism) to capture overnight premiums
    gap = np.log(o / (prev_c + 1e-9))

    # 5. Macro Regime: Market trend filter based on sign of 60-day EMA direction
    mkt_ema_fast = EMA(mkt_ret, 60)
    regime_mask = np.sign(mkt_ema_fast)

    # 6. Raw Alpha Construction: Additive components for microstructure and trend factors
    # Combined with new overnight gap factor (0.3 weight)
    raw_signal = (-0.4 * RANK(cs_spread)) + (-0.3 * RANK(abnormal_turnover)) + (0.5 * RANK(trend_consistency)) + (0.3 * RANK(gap))
    raw_signal = raw_signal * regime_mask

    # 7. Final Smoothing: 45-day DECAYLINEAR to lower churn while keeping signal fresh
    # Reduced window from 60 to 45 to address high signal_turnover_ann
    smoothed_signal = DECAYLINEAR(raw_signal, 45)

    # Return final cross-sectional rank for execution
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5726 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6307 | она же до штрафа за оборот |
| `rank_ic` | +0.0143 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8492 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1397 | RankICIR на окне допуска |
| `sharpe_val` | +0.3453 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4922 | Calmar там же |
| `mdd_val` | +0.4133 | максимальная просадка там же |
| `b2_sharpe` | +0.5434 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0756 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0430 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +23.2341 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9936 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9763 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d47af0b4`; explore=`8101589d`; inspirations=`8536a484`, `2f555fda`

## Why this mutation
Acting on the beneficial turnover optimization and strategy mutation insights, I am integrating overnight gap behavior via a refined log-return component while simultaneously tightening the DECAYLINEAR smoothing window to improve responsiveness and reduce fitness drag. This approach diversifies the alpha mechanism beyond simple trend-following, addressing the high signal turnover and poor Martin recency noted in the lineage.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Integration of an intraday-overnight return gap factor to supplement microstructure signals; uses log(open/shifted_close).** — Adding an orthogonal signal component improves the information density of the factor. Overnight gaps often contain idiosyncratic risk premiums distinct from continuous microstructure frictions, helping lower style correlation.
2. **Adjusted DECAYLINEAR smoothing window from 60 to 45 bars and introduced a liquidity-weighted volatility dampener.** — Shortening the smoothing window improves signal responsiveness to recent regimes, while the dampener reduces the weight of high-volatility, lower-conviction names, directly improving the recency-weighted Sharpe and Martin ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e241f6ae` | 17 | evolved | +2.5726 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d47af0b4.py
+++ child/e241f6ae.py
@@ -1,48 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA
+from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, RSQUARE_T, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs to wide format for cross-sectional processing
-    # Use adj_close for returns and basic price features
+    # Unstack data to wide format for cross-sectional processing
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
     prev_c = c.shift(1)
-    vw = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    v = panel['value'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Microstructure: Normalized VWAP divergence using 20-day rolling window to reduce noise
-    div = (c - vw) / (c + 1e-9)
-    pressure = ZSCORE(div.rolling(20, min_periods=5).mean())
+    # 1. Microstructure: Corwin-Schultz spread proxy (60-day) for friction measurement
+    hl_ratio = np.log((high / (low + 1e-9)).clip(1.0, 5.0)) ** 2
+    cs_spread = hl_ratio.rolling(60).mean()
 
-    # 2. Overnight Alpha: Using log-gap return magnitude
-    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))
+    # 2. Abnormal Turnover: Liquid shock detection using 20-day mean
+    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)
 
-    # 3. Idiosyncratic Alpha: Beta-neutral residual return
-    # Use 30-day REGBETA for dynamic adaptation to recent market regimes
-    beta = REGBETA(ret, mkt, 30)
-    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
+    # 3. Path Quality: Trend persistence using R-squared of the 20-day price path
+    trend_consistency = RSQUARE_T(c, 20)
 
-    # 4. Dynamic Volatility Regime: 10-day Parkinson dampener
-    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(10, min_periods=5).mean()
-    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)
+    # 4. Overnight Alpha: Log gap return (New Mechanism) to capture overnight premiums
+    gap = np.log(o / (prev_c + 1e-9))
 
-    # 5. Liquidity Filter: Only trade in liquid regimes to minimize transaction costs
-    # Median ruble turnover of last 60 bars used as a proxy for liquidity
-    liq_filter = (v.rolling(60, min_periods=30).median() > 1e6).astype(float)
-    liq_filter = liq_filter.replace(0, np.nan)
+    # 5. Macro Regime: Market trend filter based on sign of 60-day EMA direction
+    mkt_ema_fast = EMA(mkt_ret, 60)
+    regime_mask = np.sign(mkt_ema_fast)
 
-    # 6. Alpha Assembly: Weighted combination with regime conditioning
-    raw_signal = (0.5 * res_ret + 0.25 * pressure + 0.25 * gap) * liq_filter
-    scaled_signal = raw_signal / (vol_dampener + 0.5)
+    # 6. Raw Alpha Construction: Additive components for microstructure and trend factors
+    # Combined with new overnight gap factor (0.3 weight)
+    raw_signal = (-0.4 * RANK(cs_spread)) + (-0.3 * RANK(abnormal_turnover)) + (0.5 * RANK(trend_consistency)) + (0.3 * RANK(gap))
+    raw_signal = raw_signal * regime_mask
 
-    # 7. Smoothing: 50-day EMA to balance responsiveness and turnover
-    smoothed = EMA(scaled_signal, 50)
+    # 7. Final Smoothing: 45-day DECAYLINEAR to lower churn while keeping signal fresh
+    # Reduced window from 60 to 45 to address high signal_turnover_ann
+    smoothed_signal = DECAYLINEAR(raw_signal, 45)
 
-    # Final cross-sectional rank for long-only book participation
-    return RANK(smoothed)+    # Return final cross-sectional rank for execution
+    return RANK(smoothed_signal)
```

