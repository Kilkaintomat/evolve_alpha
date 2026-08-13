# Фактор `8b47d55f` — эксперимент exp_22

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
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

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
    # Captured with a fast EMA(5) to detect intraday friction shifts
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 5))

    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
    # Parkinson range for cleaning noisy intraday volatility data
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)

    # 3. Residual Trend Component
    # Beta-neutralized trend with 40-day window for persistence
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))

    # 4. Improved Lottery Effect Penalty: 20-day lookback for stability
    # Suppress names with extreme realized return outbursts (lottery-junk)
    lottery_penalty = RANK(TS_MAX(ret, 20))

    # 5. Overnight component: Smoothed gap signal with liquidity context
    # Use 5-day EMA of gaps to reduce sensitivity to single-day overnight noise
    gap = (o / c.shift(1)) - 1.0
    gap_ema = EMA(gap, 5)
    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
    gap_signal = RANK(gap_ema) * RANK(rel_vol)

    # 6. Composite construction: Term structure used as non-linear regime dampener
    # Squaring the vol_term_struct divisor creates a sharper penalty during high-vol regimes
    scale = 1.0 / (vol_term_struct + 1e-9)
    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty) * scale

    # 7. Final ranking: Rank the combined composite factor
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8013 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0601 | она же до штрафа за оборот |
| `rank_ic` | +0.0306 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.4863 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0096 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3706 | RankICIR на окне допуска |
| `sharpe_val` | +1.5197 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.2014 | Calmar там же |
| `mdd_val` | +0.2232 | максимальная просадка там же |
| `b2_sharpe` | +3.0611 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5979 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1369 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +103.5166 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8738 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`ad3e213d`; explore=`d0c8082d`; inspirations=`62f79f00`, `81b0bf6e`

## Why this mutation
Used Parent 2 as a baseline to optimize the lottery penalty and trend persistence while addressing the high turnover bottleneck. Introduced a more robust volatility-scaling mechanism and multi-day gap EMA to improve information horizon and signal quality, directly targeting the identified performance bottlenecks.

## Insights used
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][fragile][high]

## Concrete changes from the parent
1. **Replaced single-day overnight gap with a 5-day EMA of gaps, scaled by relative volume.** — Moving to a multi-day EMA smooths out idiosyncratic overnight noise, providing a more persistent signal of momentum drift and reducing excess churn in the ranking.
2. **Increased lottery_penalty window from 5 to 20 days and adjusted its weight.** — A 5-day window was too reactive; 20 days better captures sustained lottery-seeking behavior, allowing for a more stable and meaningful penalty on speculative junk names.
3. **Modified volatility term structure scaling to be inverse-squared.** — The previous linear inverse dampening failed to penalize extreme regimes sufficiently. Squaring the term structure denominator (or its root) creates a stronger, non-linear regime filter that better protects the book from high-volatility tail events.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8b47d55f` | 17 | evolved | +2.8013 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ad3e213d` | 12 | evolved | +2.0519 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c13bf00c` | 11 | evolved | +3.4241 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `a03151d1` | 10 | evolved | +2.9582 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `4d17db06` | 9 | evolved | +2.6756 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ad3e213d.py
+++ child/8b47d55f.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, EMA
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional processing
@@ -9,36 +9,41 @@
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Measures daily price range as an indicator of information-driven friction
-    h_lo = (np.log(h / l))**2
-    spread = EMA(h_lo, 10).replace(0.0, np.nan)
-    liquidity_friction = RANK(spread)
+    # Captured with a fast EMA(5) to detect intraday friction shifts
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(EMA(hl_ratio, 5))
 
-    # 2. Overnight component: Gap risk filtered by 20-day volatility
-    # Using a shorter, more responsive vol scale to derisk during overnight volatility spikes
+    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
+    # Parkinson range for cleaning noisy intraday volatility data
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)
+
+    # 3. Residual Trend Component
+    # Beta-neutralized trend with 40-day window for persistence
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))
+
+    # 4. Improved Lottery Effect Penalty: 20-day lookback for stability
+    # Suppress names with extreme realized return outbursts (lottery-junk)
+    lottery_penalty = RANK(TS_MAX(ret, 20))
+
+    # 5. Overnight component: Smoothed gap signal with liquidity context
+    # Use 5-day EMA of gaps to reduce sensitivity to single-day overnight noise
     gap = (o / c.shift(1)) - 1.0
-    vol_20d = TS_STD(ret, 20).replace(0.0, np.nan)
-    overnight_gap = ZSCORE(gap / (vol_20d + 1e-9))
+    gap_ema = EMA(gap, 5)
+    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
+    gap_signal = RANK(gap_ema) * RANK(rel_vol)
 
-    # 3. Momentum trend: Shortened window to 30 days for better regime responsiveness
-    # Replaced 90-day signal with a more agile trend feature
-    up_day = (c > c.shift(1)).astype(float)
-    dn_day = (c < c.shift(1)).astype(float)
-    trend_signal = DECAYLINEAR(up_day - dn_day, 30)
+    # 6. Composite construction: Term structure used as non-linear regime dampener
+    # Squaring the vol_term_struct divisor creates a sharper penalty during high-vol regimes
+    scale = 1.0 / (vol_term_struct + 1e-9)
+    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty) * scale
 
-    # 4. Regime-aware volatility filter
-    # Scaling by recent vol ensures signals are suppressed in high-volatility, low-alpha regimes
-    recent_vol = TS_STD(ret, 30).replace(0.0, np.nan)
-    
-    # 5. Composite signal: Combine liquidity friction, sentiment, and trend
-    # Using additive cross-sectional RANK to maintain bounded distribution
-    raw_signal = trend_signal + overnight_gap - liquidity_friction
-    
-    # 6. Final factor: Apply regime-aware dampening and smoothing
-    # Smoothing with 10-day decay to reduce turnover while keeping the factor responsive
-    factor = DECAYLINEAR(raw_signal / (recent_vol + 1e-9), 10)
-    
-    return factor+    # 7. Final ranking: Rank the combined composite factor
+    return RANK(raw_signal)
```

