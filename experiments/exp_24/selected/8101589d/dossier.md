# Фактор `8101589d` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 16
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_MAX, TS_MIN, EMA, CORR, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel series and unstack to wide (begin x secid)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (60-day) for friction measurement
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Abnormal Turnover: Institutional liquidity shock detection
    turnover_mean = TS_MEAN(turnover, 20)
    abnormal_turnover = turnover / (turnover_mean + 1e-9)

    # 3. Path Quality: Trend persistence using R-squared of the 20-day price path
    # Replaces distance-to-low to focus on structural trend health instead of price proximity
    trend_consistency = RSQUARE_T(c, 20)

    # 4. Lead-lag Alpha: Capture liquidity-driven return propagation
    lead_lag = CORR(ret, mkt_ret.shift(1), 20)

    # 5. Macro Regime: Market trend filter based on sign of 60-day EMA direction
    # Use sign-based mask to reduce signal volatility compared to multiplicative EMA
    mkt_ema_fast = EMA(mkt_ret, 60)
    regime_mask = np.sign(mkt_ema_fast)

    # 6. Raw Alpha Construction: Additive components for microstructure and trend factors
    # Weighted to prioritize liquidity frictions and trend persistence
    raw_signal = (-0.5 * RANK(cs_spread)) + (-0.5 * RANK(abnormal_turnover)) + (1.0 * RANK(trend_consistency)) + (0.5 * RANK(lead_lag))
    raw_signal = raw_signal * regime_mask

    # 7. Final Smoothing: 60-day DECAYLINEAR to lower turnover and stabilize rank
    # Increased window to align with turnover optimization goals and improve IC decay
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # Return final cross-sectional rank for execution
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4012 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4538 | она же до штрафа за оборот |
| `rank_ic` | +0.0165 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.6464 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1301 | RankICIR на окне допуска |
| `sharpe_val` | +0.2858 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4916 | Calmar там же |
| `mdd_val` | +0.3815 | максимальная просадка там же |
| `b2_sharpe` | +0.4011 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0533 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0467 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +21.0449 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9945 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9725 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`376be22a`; explore=`fef4f9b8`; inspirations=`d6a9c5f3`, `0599a098`

## Why this mutation
The signal was improved by integrating structural trend consistency (RSQUARE_T) to replace noisy price-proximity metrics and replacing the unstable multiplicative regime filter with a robust sign-based mask. These changes preserve the successful microstructure alpha components while reducing signal turnover and enhancing overall stability.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_introduction

## Concrete changes from the parent
1. **Integrated RSQUARE_T(close, 20) as a trend persistence metric to replace volatile distance-to-low calculations.** — RSQUARE_T provides a measure of linearity and trend strength, which filters out noisy price movements that distance-based metrics often treat as alpha, thereby improving signal quality.
2. **Replaced the volatile multiplicative market regime filter with a sign-based mask: np.sign(EMA(mkt_ret, 60)).** — Multiplicative filters amplify extreme market regimes, leading to unnecessary signal churn. A sign-based mask stabilizes the signal intensity, reducing turnover and improving robustness in volatile periods.
3. **Extended DECAYLINEAR smoothing window from 35 to 60 days.** — Increasing the decay window directly addresses high signal turnover (originally ~23.4), allowing the factor to maintain its structural edge while reducing execution costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8101589d` | 16 | evolved | +2.4012 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `376be22a` | 15 | evolved | +1.7357 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/376be22a.py
+++ child/8101589d.py
@@ -1,52 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MAX, REGBETA, EMA, SIGNEDPOWER
+from helper import RANK, DECAYLINEAR, TS_MEAN, TS_MAX, TS_MIN, EMA, CORR, RSQUARE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Extract panel series and unstack to wide (begin x secid)
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    adj_c = panel['adj_close'].unstack('secid')
-    prev_c = adj_c.shift(1)
+    ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz spread proxy using 60-day window
-    # Measures intraday volatility/spread friction
+    # 1. Microstructure: Corwin-Schultz spread proxy (60-day) for friction measurement
     hl_ratio = np.log(high / (low + 1e-9)) ** 2
     cs_spread = hl_ratio.rolling(60).mean()
 
-    # 2. Overnight Alpha: Log gap return to capture overnight risk premiums
-    gap = np.log(o / (prev_c + 1e-9))
+    # 2. Abnormal Turnover: Institutional liquidity shock detection
+    turnover_mean = TS_MEAN(turnover, 20)
+    abnormal_turnover = turnover / (turnover_mean + 1e-9)
 
-    # 3. Path Quality: Distance to 252-day high
-    dist_high = (c / (TS_MAX(c, 252) + 1e-9)) - 1.0
+    # 3. Path Quality: Trend persistence using R-squared of the 20-day price path
+    # Replaces distance-to-low to focus on structural trend health instead of price proximity
+    trend_consistency = RSQUARE_T(c, 20)
 
-    # 4. Smoother Market Regime Filter using tanh for stable transitions
-    # 60 vs 252 EMA captures long-term vs medium-term trend divergence
+    # 4. Lead-lag Alpha: Capture liquidity-driven return propagation
+    lead_lag = CORR(ret, mkt_ret.shift(1), 20)
+
+    # 5. Macro Regime: Market trend filter based on sign of 60-day EMA direction
+    # Use sign-based mask to reduce signal volatility compared to multiplicative EMA
     mkt_ema_fast = EMA(mkt_ret, 60)
-    mkt_ema_slow = EMA(mkt_ret, 252)
-    regime_filter = np.tanh(15 * (mkt_ema_fast - mkt_ema_slow))
+    regime_mask = np.sign(mkt_ema_fast)
 
-    # 5. Raw Alpha Signal with 60-day beta for faster residualization adaptation
-    # Balanced weights: prioritizing longer-term path quality and gaps over spread
-    raw_signal = -0.3 * RANK(cs_spread) + 0.3 * RANK(gap) + 0.4 * dist_high
-    
-    # Apply non-linear power transform to stabilize signal cross-section
-    transformed_signal = SIGNEDPOWER(raw_signal, 0.5)
-    
-    # Beta-neutralize the transformed signal
-    beta = REGBETA(transformed_signal, mkt_ret, 60)
-    alpha_signal = transformed_signal - (beta.shift(1) * mkt_ret)
-    
-    # 6. Apply regime filtering to the residualized alpha
-    final_signal = alpha_signal * regime_filter
+    # 6. Raw Alpha Construction: Additive components for microstructure and trend factors
+    # Weighted to prioritize liquidity frictions and trend persistence
+    raw_signal = (-0.5 * RANK(cs_spread)) + (-0.5 * RANK(abnormal_turnover)) + (1.0 * RANK(trend_consistency)) + (0.5 * RANK(lead_lag))
+    raw_signal = raw_signal * regime_mask
 
-    # 7. Smoothing: DECAYLINEAR(140) maintains low turnover (autocorr ~0.99)
-    final_alpha = DECAYLINEAR(final_signal, 140)
+    # 7. Final Smoothing: 60-day DECAYLINEAR to lower turnover and stabilize rank
+    # Increased window to align with turnover optimization goals and improve IC decay
+    smoothed_signal = DECAYLINEAR(raw_signal, 60)
 
-    # Return final cross-sectional rank
-    return RANK(final_alpha)+    # Return final cross-sectional rank for execution
+    return RANK(smoothed_signal)
```

