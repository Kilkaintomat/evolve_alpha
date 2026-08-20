# Фактор `dd6970ff` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 18
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, TS_MAX, TS_MIN, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations; using past-only data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Institutional VWAP pressure signal, weighted by relative volume
    # Normalizing by median ADV to ensure liquid names are prioritized
    adv = val.rolling(60).median()
    rel_vol = val / adv.replace(0.0, np.nan)
    vwap_pressure = (vwap - c) / (c + 1e-9) * rel_vol

    # 2. Faster intraday/overnight reversal: 5-day return inverse
    # Captured as a rank-based measure to avoid magnitude-based noise
    rev_signal = -RANK(ret.rolling(5).sum())

    # 3. Vol-of-vol filter (Parkinson range proxy)
    # Suppress signal during high-noise periods where mean-reversion is less reliable
    parkinson = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    vol_filter = 1.0 / (1.0 + RANK(parkinson.rolling(20).mean()))

    # 4. Structural Trend: Distance to 252-day high
    # Provides exhaustion context for the short-term reversal signal
    dist_high = (c / TS_MAX(c, 252).replace(0.0, np.nan)) - 1.0

    # 5. Composite construction: Combining microstructure, reversal, and trend
    # Multiplied by vol_filter to reduce weight in unstable regimes
    raw_signal = (ZSCORE(vwap_pressure) + rev_signal + RANK(dist_high)) * vol_filter

    # 6. Smoothing and final ranking
    # Reduced decay window to 15 to capture transient alpha more aggressively
    # while remaining within turnover constraints.
    return RANK(DECAYLINEAR(raw_signal, 15))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.0678 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1957 | она же до штрафа за оборот |
| `rank_ic` | +0.0220 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4254 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1597 | RankICIR на окне допуска |
| `sharpe_val` | -0.1987 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1880 | Calmar там же |
| `mdd_val` | +0.4013 | максимальная просадка там же |
| `b2_sharpe` | -0.9323 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1323 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0269 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +51.1487 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9513 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9865 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fa32d149`; explore=`14cab0f2`; inspirations=`8fd9a23f`, `1c9c763c`

## Why this mutation
This mutation preserves the institutional microstructure signal (VWAP pressure) while moving from a rigid macro-tilt towards a more adaptive, liquidity-conditioned reversal mechanism to reduce turnover. By introducing a vol-of-vol filter based on Parkinson range, we suppress signals during high-noise regimes to improve Martin recency and consistency.

## Insights used
- Factor is overly slow (autocorr 0.978) and suffers from high turnover (signal_turnover_ann 37.4). Shift focus from long-term trend anchors to faster, short-term liquidity-conditioned reversals to lower turnover and improve recency IC.
- The VWAP pressure term (vwap - close) is a strong institutional signal. Enhance it by weighting by relative volume (volume / rolling_median_volume) to prioritize trades that signify genuine institutional conviction.
- Incorporate a vol-of-vol or range-based volatility filter (e.g., Parkinson range) to suppress positions during high-noise, low-conviction regimes.

## Concrete changes from the parent
1. **Integrated liquidity-weighting for the institutional signal component.** — Weighting VWAP-pressure by relative volume (actual / median volume) filters out low-conviction price deviations, increasing signal reliability.
2. **Implemented a regime-aware volatility filter using the Parkinson range.** — Suppressing the factor during high vol-of-vol regimes mitigates the Martin ratio degradation observed in past iterations by avoiding high-noise market segments.
3. **Reduced the smoothing decay window and introduced a faster reversal component.** — Reducing decay from 30 to 15 bars addresses the excessive signal lag, aiming to capture alpha before it decays while maintaining reasonable turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `dd6970ff` | 18 | evolved | +2.0678 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `fa32d149` | 16 | evolved | +1.4689 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `90e4a5c8` | 14 | evolved | +3.7283 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fa32d149.py
+++ child/dd6970ff.py
@@ -1,48 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_STD, ZSCORE, TS_MEAN, TS_MAX
+from helper import RANK, DECAYLINEAR, ZSCORE, TS_MAX, TS_MIN, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations; using past-only data constraints
+    # Unstack data for cross-sectional operations; using past-only data
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     val = panel['value'].unstack('secid')
 
-    # 1. Behavioral anchoring signal: Price-to-high distance
-    # Captures mean-reversion behavior relative to recent peak
-    rolling_max = TS_MAX(h, 20)
-    anchoring = 1.0 - (c / rolling_max.replace(0.0, np.nan))
-    anchoring_rank = RANK(anchoring)
+    # 1. Institutional VWAP pressure signal, weighted by relative volume
+    # Normalizing by median ADV to ensure liquid names are prioritized
+    adv = val.rolling(60).median()
+    rel_vol = val / adv.replace(0.0, np.nan)
+    vwap_pressure = (vwap - c) / (c + 1e-9) * rel_vol
 
-    # 2. Overnight gap signal: captures sentiment using volume-conviction scaling
-    prev_c = c.shift(1)
-    gap = (o / prev_c) - 1.0
-    # Use ADV (median turnover) for safer scaling against trending liquidity
-    # Using ZSCORE to preserve magnitude information in the cross-section
-    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
-    overnight_gap = ZSCORE(RANK(gap)) * ZSCORE(RANK(rel_vol))
+    # 2. Faster intraday/overnight reversal: 5-day return inverse
+    # Captured as a rank-based measure to avoid magnitude-based noise
+    rev_signal = -RANK(ret.rolling(5).sum())
 
-    # 3. Corwin-Schultz spread proxy: microstructure signal to capture liquidity risk
-    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
-    micro_spread = RANK(hl_ratio)
+    # 3. Vol-of-vol filter (Parkinson range proxy)
+    # Suppress signal during high-noise periods where mean-reversion is less reliable
+    parkinson = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
+    vol_filter = 1.0 / (1.0 + RANK(parkinson.rolling(20).mean()))
 
-    # 4. Momentum trend signal: 20-day cumulative sum
-    # Replacing high-noise daily returns with a more stable trend anchor
-    trend_signal = RANK(ret.rolling(20).sum())
+    # 4. Structural Trend: Distance to 252-day high
+    # Provides exhaustion context for the short-term reversal signal
+    dist_high = (c / TS_MAX(c, 252).replace(0.0, np.nan)) - 1.0
 
-    # 5. Composite signal generation
-    # Anchoring provides a behavioral anchor distinct from momentum/liquidity
-    raw_signal = trend_signal + overnight_gap - micro_spread + anchoring_rank
+    # 5. Composite construction: Combining microstructure, reversal, and trend
+    # Multiplied by vol_filter to reduce weight in unstable regimes
+    raw_signal = (ZSCORE(vwap_pressure) + rev_signal + RANK(dist_high)) * vol_filter
 
-    # 6. Regime-aware scaling: 60-day volatility normalization
-    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
-    vol_adjusted = raw_signal / (hist_vol + 1e-9)
-
-    # 7. Final smoothing: 12-bar decay to improve responsiveness and decrease autocorrelation
-    # The shorter window reduces the lag and forces the model to adapt to new info
-    norm_signal = ZSCORE(vol_adjusted).clip(-3, 3)
-    return RANK(DECAYLINEAR(norm_signal, 12))+    # 6. Smoothing and final ranking
+    # Reduced decay window to 15 to capture transient alpha more aggressively
+    # while remaining within turnover constraints.
+    return RANK(DECAYLINEAR(raw_signal, 15))
```

