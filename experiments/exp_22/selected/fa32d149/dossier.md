# Фактор `fa32d149` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 16
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD, ZSCORE, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations; using past-only data constraints
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Behavioral anchoring signal: Price-to-high distance
    # Captures mean-reversion behavior relative to recent peak
    rolling_max = TS_MAX(h, 20)
    anchoring = 1.0 - (c / rolling_max.replace(0.0, np.nan))
    anchoring_rank = RANK(anchoring)

    # 2. Overnight gap signal: captures sentiment using volume-conviction scaling
    prev_c = c.shift(1)
    gap = (o / prev_c) - 1.0
    # Use ADV (median turnover) for safer scaling against trending liquidity
    # Using ZSCORE to preserve magnitude information in the cross-section
    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
    overnight_gap = ZSCORE(RANK(gap)) * ZSCORE(RANK(rel_vol))

    # 3. Corwin-Schultz spread proxy: microstructure signal to capture liquidity risk
    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
    micro_spread = RANK(hl_ratio)

    # 4. Momentum trend signal: 20-day cumulative sum
    # Replacing high-noise daily returns with a more stable trend anchor
    trend_signal = RANK(ret.rolling(20).sum())

    # 5. Composite signal generation
    # Anchoring provides a behavioral anchor distinct from momentum/liquidity
    raw_signal = trend_signal + overnight_gap - micro_spread + anchoring_rank

    # 6. Regime-aware scaling: 60-day volatility normalization
    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 7. Final smoothing: 12-bar decay to improve responsiveness and decrease autocorrelation
    # The shorter window reduces the lag and forces the model to adapt to new info
    norm_signal = ZSCORE(vol_adjusted).clip(-3, 3)
    return RANK(DECAYLINEAR(norm_signal, 12))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4689 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6678 | она же до штрафа за оборот |
| `rank_ic` | +0.0167 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4562 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1748 | RankICIR на окне допуска |
| `sharpe_val` | +0.1587 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4537 | Calmar там же |
| `mdd_val` | +0.3469 | максимальная просадка там же |
| `b2_sharpe` | +0.2649 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0329 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0634 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +79.5779 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9192 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9957 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`90e4a5c8`; explore=`487ad80f`; inspirations=`54f60948`, `f0623c6c`

## Why this mutation
I am replacing the regime-dependent USDRUB macro-multiplier with a behavioral price-to-high distance anomaly to improve style independence. Simultaneously, I am reducing the DECAYLINEAR period to increase sensitivity to new information, addressing the high autocorrelation and improving recency-weighted metrics.

## Insights used
- Factor autocorrelation is 0.99, indicating extreme inertia. While it reduces turnover costs, it masks signal decay. Mutation should reduce the DECAYLINEAR period to increase sensitivity to new information.
- Introduce a new mechanism: relative price-to-high distance (1 - close/rolling_max). This captures behavioral 'anchoring' effects distinct from pure momentum or liquidity spreads, lowering style correlation.

## Concrete changes from the parent
1. **Replaced the macro-regime USDRUB multiplier with an anchoring-based price-to-high distance feature.** — The USDRUB filter introduced regime-dependency and instability; the price-to-high distance (1 - close/rolling_max, 20d) captures a behavioral market anomaly that is structurally more persistent and independent of external macro shocks.
2. **Reduced the DECAYLINEAR smoothing window from 30/20 to 12 bars.** — Higher autocorrelation (0.99) suggests the signal is too sluggish; a shorter decay window improves responsiveness to rapid alpha shifts and helps decouple the factor from stale momentum.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fa32d149` | 16 | evolved | +1.4689 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `90e4a5c8` | 14 | evolved | +3.7283 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/90e4a5c8.py
+++ child/fa32d149.py
@@ -1,46 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, REGBETA, TS_STD
+from helper import RANK, DECAYLINEAR, TS_STD, ZSCORE, TS_MEAN, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Unstack data for cross-sectional operations; using past-only data constraints
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    c_prev = c.shift(1)
+    val = panel['value'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # 1. Behavioral anchoring signal: Price-to-high distance
+    # Captures mean-reversion behavior relative to recent peak
+    rolling_max = TS_MAX(h, 20)
+    anchoring = 1.0 - (c / rolling_max.replace(0.0, np.nan))
+    anchoring_rank = RANK(anchoring)
+
+    # 2. Overnight gap signal: captures sentiment using volume-conviction scaling
+    prev_c = c.shift(1)
+    gap = (o / prev_c) - 1.0
+    # Use ADV (median turnover) for safer scaling against trending liquidity
+    # Using ZSCORE to preserve magnitude information in the cross-section
+    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
+    overnight_gap = ZSCORE(RANK(gap)) * ZSCORE(RANK(rel_vol))
+
+    # 3. Corwin-Schultz spread proxy: microstructure signal to capture liquidity risk
     hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 10))
+    micro_spread = RANK(hl_ratio)
 
-    # 2. Liquidity interaction: volume-turnover conditioned friction
-    rel_vol = vol / TS_MEAN(vol, 60)
-    liquidity_pressure = RANK(cs_spread * rel_vol)
+    # 4. Momentum trend signal: 20-day cumulative sum
+    # Replacing high-noise daily returns with a more stable trend anchor
+    trend_signal = RANK(ret.rolling(20).sum())
 
-    # 3. Dynamic Volatility Scaling: Parkinson Range
-    parkinson = (np.log(h / l + 1e-9) ** 2) / (4.0 * np.log(2.0))
-    vol_scaler = 1.0 / (EMA(parkinson, 20).pow(0.5) + 1e-9)
+    # 5. Composite signal generation
+    # Anchoring provides a behavioral anchor distinct from momentum/liquidity
+    raw_signal = trend_signal + overnight_gap - micro_spread + anchoring_rank
 
-    # 4. Residual Trend Component with Path Quality constraint
-    # Use residual returns adjusted by trend stability (mean/std) to prioritize path consistency
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
-    res_ret = ret - beta * mkt_ret
-    res_ret_mean = EMA(res_ret, 60)
-    res_ret_std = TS_STD(res_ret, 60)
-    trend_signal = RANK(res_ret_mean / (res_ret_std + 1e-9))
+    # 6. Regime-aware scaling: 60-day volatility normalization
+    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
+    vol_adjusted = raw_signal / (hist_vol + 1e-9)
 
-    # 5. Overnight component: Sentiment divergence
-    gap = (o - c_prev) / c_prev.replace(0.0, np.nan)
-    gap_signal = RANK(gap) * RANK(rel_vol)
-
-    # 6. Composite construction: combine signals with dynamic scaling
-    raw_signal = (0.4 * trend_signal + 0.4 * gap_signal - 0.2 * liquidity_pressure) * vol_scaler
-
-    # 7. Smoothing: DECAYLINEAR with reduced window for higher signal responsiveness
-    # Optimized window (20 bars) to balance turnover and information decay
-    return RANK(DECAYLINEAR(raw_signal, 20))+    # 7. Final smoothing: 12-bar decay to improve responsiveness and decrease autocorrelation
+    # The shorter window reduces the lag and forces the model to adapt to new info
+    norm_signal = ZSCORE(vol_adjusted).clip(-3, 3)
+    return RANK(DECAYLINEAR(norm_signal, 12))
```

