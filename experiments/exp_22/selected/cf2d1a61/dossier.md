# Фактор `cf2d1a61` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 17
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, TS_SKEW

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 5))

    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
    # Use as a direct penalty rather than an inverse multiplier to dampen high-volatility names
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend Component with Skewness Filter
    # Adding skewness modulation to distinguish trend persistence from erratic spikes
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_strength = EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9)
    skew_filter = TS_SKEW(res_ret, 60).clip(-1, 1)
    trend_signal = RANK(trend_strength * (1.0 + skew_filter))

    # 4. Lottery Effect Penalty: Suppress high-volatility junk
    # Increased window to 10 days to capture more consistent lottery seeking
    lottery_penalty = RANK(TS_MAX(ret, 10))

    # 5. Overnight component: Sentiment divergence with liquidity context
    # Replaced 1-day gap with a 20-day EMA to reduce churn
    gap = (o / c.shift(1)) - 1.0
    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
    gap_signal = RANK(EMA(gap, 20)) * RANK(rel_vol)

    # 6. Composite construction: combine signals with vol-penalty weighting
    # Volatility term structure now acts as a direct dampener
    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty)
    final_signal = raw_signal / (1.0 + vol_term_struct)

    # 7. Final ranking: normalized signal for the long-only engine
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7896 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0311 | она же до штрафа за оборот |
| `rank_ic` | +0.0303 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.8716 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0048 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3356 | RankICIR на окне допуска |
| `sharpe_val` | +1.4873 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.9542 | Calmar там же |
| `mdd_val` | +0.2509 | максимальная просадка там же |
| `b2_sharpe` | +2.8939 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5364 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1198 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +96.6069 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8977 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9999 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`09de4a53`; explore=`d0c8082d`; inspirations=`62f79f00`, `57e0a781`

## Why this mutation
The current signal has excessive turnover and high volatility sensitivity. I am introducing a multi-day EMA for the gap signal to improve signal persistence, adding a skewness filter to distinguish trend quality, and adjusting volatility-scaling to penalize high-volatility regimes rather than amplifying them.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (131.5) and factor_autocorr_raw (0.770) drag fitness via turnover_reg. Current signal is too noisy; implement adaptive smoothing or longer-term decay for constituent components.
- [strategy_mutation][beneficial][medium]: The overnight gap_signal (RANK(gap) * RANK(rel_vol)) uses 1-day momentum. Replace with a multi-day EMA of gaps to improve information horizon and reduce excess churn.
- [strategy_mutation][beneficial][low]: The trend_signal (EMA(res_ret, 40) / TS_STD) is the strongest component. Optimize this by adding a skewness filter to distinguish between trend persistence and volatile exhaustion.
- [threshold_tuning][fragile][medium]: The vol_term_struct divisor (1.0/(vol_term_struct.pow(0.5) + 1e-9)) is currently amplifying volatility-prone names. Re-evaluate this scaling to penalize, not boost, high-volatility regimes.

## Concrete changes from the parent
1. **Replaced 1-day momentum gap signals with a multi-day EMA (window 20) to smooth information absorption.** — High turnover is a primary fitness drag. Using a multi-day EMA for gap signals reduces sensitivity to daily micro-noise, increasing signal autocorrelation and reducing churn.
2. **Integrated a trend-skewness filter (TS_SKEW(res_ret, 60)) to modulate the primary trend signal.** — Trend persistence is often invalidated by extreme volatility. Scaling the trend signal by recent return skewness helps filter out momentum driven by transient exhaustion.
3. **Inverted the volatility term structure scaling factor from 1/vol_term_struct to a direct penalty scaling factor.** — Amplify-volatility logic was identified as fragile; re-orienting the scaling ensures that high-volatility regimes are actively penalized in the ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cf2d1a61` | 17 | evolved | +2.7896 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `09de4a53` | 11 | evolved | +1.9927 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `88597396` | 10 | evolved | +2.5668 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/09de4a53.py
+++ child/cf2d1a61.py
@@ -1,45 +1,49 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, ZSCORE, TS_MAX, TS_RANK
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, TS_SKEW
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core market primitives for microstructure processing
+    # Unstack data for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    prev_c = c.shift(1)
+    vol = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 1. Microstructure: Mean reversion to VWAP
-    # Deviation from vwap captures short-term over/underpricing
-    vwap_dev = c / vwap - 1.0
+    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(EMA(hl_ratio, 5))
 
-    # 2. Dual-Leg Gap-Fill Mechanism
-    # Gap captures structural inefficiency; split into overnight and intraday legs to isolate mean-reversion
-    overnight_gap = (o / prev_c) - 1.0
-    intraday_gap = (c / o) - 1.0
-    gap_signal = overnight_gap - intraday_gap
+    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
+    # Use as a direct penalty rather than an inverse multiplier to dampen high-volatility names
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
 
-    # 3. Path Quality: Distance to rolling high
-    # Extended to 60-day window to capture slower trend-following components
-    dist_high = c / TS_MAX(h, 60) - 1.0
+    # 3. Residual Trend Component with Skewness Filter
+    # Adding skewness modulation to distinguish trend persistence from erratic spikes
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend_strength = EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9)
+    skew_filter = TS_SKEW(res_ret, 60).clip(-1, 1)
+    trend_signal = RANK(trend_strength * (1.0 + skew_filter))
 
-    # 4. Abnormal Volume: Conviction filter
-    # Scales signals by recent abnormal activity to avoid low-conviction noise
-    abnormal_vol = TS_RANK(v, 20)
+    # 4. Lottery Effect Penalty: Suppress high-volatility junk
+    # Increased window to 10 days to capture more consistent lottery seeking
+    lottery_penalty = RANK(TS_MAX(ret, 10))
 
-    # 5. Composite Signal Construction
-    # Use RANK-based combination to ensure cross-sectional robustness
-    # Abnormal volume acts as a multiplier to weight high-conviction microstructure moves
-    raw_signal = (RANK(-vwap_dev) + RANK(gap_signal) + RANK(dist_high)) * abnormal_vol
+    # 5. Overnight component: Sentiment divergence with liquidity context
+    # Replaced 1-day gap with a 20-day EMA to reduce churn
+    gap = (o / c.shift(1)) - 1.0
+    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
+    gap_signal = RANK(EMA(gap, 20)) * RANK(rel_vol)
 
-    # 6. Smoothing: Reduced window (4 bars) to improve reactivity to residual returns
-    # EMA(4) allows for quicker liquidation of ineffective signals reducing turnover cost
-    smoothed = EMA(raw_signal, 4)
+    # 6. Composite construction: combine signals with vol-penalty weighting
+    # Volatility term structure now acts as a direct dampener
+    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty)
+    final_signal = raw_signal / (1.0 + vol_term_struct)
 
-    # Final normalization into a cross-sectional ZSCORE
-    # Ensures consistent cross-sectional distribution for the long-only engine
-    return ZSCORE(smoothed)+    # 7. Final ranking: normalized signal for the long-only engine
+    return RANK(final_signal)
```

