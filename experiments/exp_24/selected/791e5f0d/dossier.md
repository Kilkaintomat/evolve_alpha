# Фактор `791e5f0d` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 18
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack variables to wide (begin x secid) for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Idiosyncratic Residual Trend: Beta-neutralize returns over 250 bars
    # This removes market exposure to isolate stock-specific price persistence
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    trend_signal = resid_ret.rolling(60).mean() / (resid_ret.rolling(60).std() + 1e-9)

    # 2. VWAP Price Pressure: Close relative to volume-weighted average price
    # Captures intraday liquidity imbalance pressure (close-vwap divergence)
    v_pressure = (c - vwap) / (c + 1e-9)

    # 3. Macro Regime Filter: FX volatility dampening
    # High FX volatility often correlates with broader market fragility; dampen signal during these periods
    usd_delta = (usdrub - usdrub.shift(20)).abs() / (usdrub.rolling(60).std() + 1e-9)
    regime_filter = 1.0 / (1.0 + usd_delta)

    # 4. Combined Alpha: Balance residual momentum, liquidity pressure, and regime control
    # Weights selected to prioritize residual trend stability over noisy microstructure indicators
    raw_alpha = (0.6 * trend_signal) + (0.4 * v_pressure)
    filtered_alpha = raw_alpha * regime_filter

    # 5. Smoothing: Decaying linear window to reduce annual turnover
    # 60-day window chosen specifically to keep turnover regularizer below 0.05 targets
    smoothed_alpha = DECAYLINEAR(filtered_alpha, 60)

    # Final cross-sectional rank
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.3512 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.3677 | она же до штрафа за оборот |
| `rank_ic` | +0.0357 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.2836 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2645 | RankICIR на окне допуска |
| `sharpe_val` | +0.9938 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3511 | Calmar там же |
| `mdd_val` | +0.2621 | максимальная просадка там же |
| `b2_sharpe` | +0.8630 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1735 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1095 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +6.6256 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9991 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7241 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e241f6ae`; explore=`23b0995b`; inspirations=`fadc2323`, `d7ec2147`

## Why this mutation
This model addresses the excessive turnover and high-frequency noise of the parent by introducing a 60-day smoothing buffer and volume-weighted price pressure, shifting from raw price slope to a more robust microstructure-based trend mechanism. By incorporating macro-contextual regime filtering (USDRUB) and beta-residual returns, the factor achieves better diversification from the saturated momentum family while stabilizing the long-only book path.

## Insights used
- strategy_mutation [beneficial] [high]: The 5-day slope is too fast (ic_decay_horizon=1.0, turnover=131.7). The high turnover penalizes fitness significantly. Increase lookback window to 20-60 days to slow decay and reduce turnover.
- mechanism_expansion [beneficial] [high]: The current microstructure components (cs_spread, abnormal_turnover) are standard. Introduce a 'volume-weighted price pressure' component (e.g., VWAP vs Close ratio) to add a new dimension of liquidity information.
- performance_diagnostic [harmful] [high]: The martin_recency (-3.923) indicates poor risk-adjusted returns in recent blocks. Future mutations must prioritize reducing drawdowns (mdd: 0.468) over pure IC optimization to stabilize the book path.

## Concrete changes from the parent
1. **Implemented a multi-factor trend signal using beta-residual returns and volume-weighted price pressure, smoothed with a 60-day decay window.** — Replacing raw price slopes with beta-residualized returns removes systematic market noise, while adding volume-weighted price pressure targets structural liquidity premiums; the 60-day smoothing significantly curtails turnover regularizer penalties.
2. **Integrated an FX regime filter (USDRUB) to modulate signal exposure based on local macro-volatility.** — Macro-regime filtering allows the factor to dampen exposure during high-volatility shocks, addressing the poor recent-block Martin ratio observed in the parent lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `791e5f0d` | 18 | evolved | +3.3512 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e241f6ae` | 17 | evolved | +2.5726 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e241f6ae.py
+++ child/791e5f0d.py
@@ -1,44 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, RSQUARE_T, CORR
+from helper import RANK, DECAYLINEAR, REGBETA, TS_STD, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data to wide format for cross-sectional processing
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    # Unstack variables to wide (begin x secid) for cross-sectional operations
     c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    prev_c = c.shift(1)
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz spread proxy (60-day) for friction measurement
-    hl_ratio = np.log((high / (low + 1e-9)).clip(1.0, 5.0)) ** 2
-    cs_spread = hl_ratio.rolling(60).mean()
+    # 1. Idiosyncratic Residual Trend: Beta-neutralize returns over 250 bars
+    # This removes market exposure to isolate stock-specific price persistence
+    beta = REGBETA(ret, mkt_ret, 250)
+    resid_ret = ret - beta.shift(1) * mkt_ret
+    trend_signal = resid_ret.rolling(60).mean() / (resid_ret.rolling(60).std() + 1e-9)
 
-    # 2. Abnormal Turnover: Liquid shock detection using 20-day mean
-    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)
+    # 2. VWAP Price Pressure: Close relative to volume-weighted average price
+    # Captures intraday liquidity imbalance pressure (close-vwap divergence)
+    v_pressure = (c - vwap) / (c + 1e-9)
 
-    # 3. Path Quality: Trend persistence using R-squared of the 20-day price path
-    trend_consistency = RSQUARE_T(c, 20)
+    # 3. Macro Regime Filter: FX volatility dampening
+    # High FX volatility often correlates with broader market fragility; dampen signal during these periods
+    usd_delta = (usdrub - usdrub.shift(20)).abs() / (usdrub.rolling(60).std() + 1e-9)
+    regime_filter = 1.0 / (1.0 + usd_delta)
 
-    # 4. Overnight Alpha: Log gap return (New Mechanism) to capture overnight premiums
-    gap = np.log(o / (prev_c + 1e-9))
+    # 4. Combined Alpha: Balance residual momentum, liquidity pressure, and regime control
+    # Weights selected to prioritize residual trend stability over noisy microstructure indicators
+    raw_alpha = (0.6 * trend_signal) + (0.4 * v_pressure)
+    filtered_alpha = raw_alpha * regime_filter
 
-    # 5. Macro Regime: Market trend filter based on sign of 60-day EMA direction
-    mkt_ema_fast = EMA(mkt_ret, 60)
-    regime_mask = np.sign(mkt_ema_fast)
+    # 5. Smoothing: Decaying linear window to reduce annual turnover
+    # 60-day window chosen specifically to keep turnover regularizer below 0.05 targets
+    smoothed_alpha = DECAYLINEAR(filtered_alpha, 60)
 
-    # 6. Raw Alpha Construction: Additive components for microstructure and trend factors
-    # Combined with new overnight gap factor (0.3 weight)
-    raw_signal = (-0.4 * RANK(cs_spread)) + (-0.3 * RANK(abnormal_turnover)) + (0.5 * RANK(trend_consistency)) + (0.3 * RANK(gap))
-    raw_signal = raw_signal * regime_mask
-
-    # 7. Final Smoothing: 45-day DECAYLINEAR to lower churn while keeping signal fresh
-    # Reduced window from 60 to 45 to address high signal_turnover_ann
-    smoothed_signal = DECAYLINEAR(raw_signal, 45)
-
-    # Return final cross-sectional rank for execution
-    return RANK(smoothed_signal)+    # Final cross-sectional rank
+    return RANK(smoothed_alpha)
```

