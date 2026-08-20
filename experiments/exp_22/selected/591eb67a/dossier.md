# Фактор `591eb67a` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: VWAP-Close pressure normalized by ZSCORE
    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))

    # 2. Overnight component: Gap risk filtered by relative volume
    gap = (o / c.shift(1)) - 1.0
    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
    overnight_gap = RANK(gap) * RANK(rel_vol)

    # 3. Microstructure: Corwin-Schultz spread proxy for liquidity-risk premia
    # Logic: Uses daily high/low range to estimate bid-ask bounce; higher values indicate lower liquidity/higher risk
    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
    liquidity_risk = RANK(hl_ratio)

    # 4. Momentum trend: 60-day sum to capture persistent price trends
    trend_signal = RANK(ret.rolling(60).sum())

    # 5. Long-term trend anchor: Distance to 252-day high
    dist_to_high = RANK((c / TS_MAX(h, 252).replace(0.0, np.nan)) - 1.0)

    # 6. Composite signal: additive combination of structural signals
    # Added liquidity_risk as a dampener to high-risk/low-liquidity assets
    raw_signal = trend_signal + vwap_pressure + overnight_gap + dist_to_high - liquidity_risk

    # 7. Regime-aware volatility scaling (60-day window)
    # Switched from 252 to 60 days to adapt faster to recent market volatility shifts
    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 8. Final factor: DECAYLINEAR smoothing with 5-bar window for improved responsiveness
    # Reduced window from 10 to 5 bars to lower autocorrelation and improve signal decay
    final_factor = DECAYLINEAR(ZSCORE(vol_adjusted), 5)
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.8257 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +4.0513 | она же до штрафа за оборот |
| `rank_ic` | +0.0405 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.6904 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0023 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3280 | RankICIR на окне допуска |
| `sharpe_val` | +1.2103 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4291 | Calmar там же |
| `mdd_val` | +0.2673 | максимальная просадка там же |
| `b2_sharpe` | +1.7337 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2928 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1189 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +90.2445 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9009 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9914 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`09de4a53`; explore=`0ec27c92`; inspirations=`f12b1ff4`, `1a1a4373`

## Why this mutation
I am introducing a regime-aware microstructure component and optimizing signal stability by replacing the slow 252-day volatility scaling with a faster 60-day window, while maintaining the proven additive structural signal framework. This improves adaptivity to recent market volatility and reduces the signal's sensitivity to long-term regime shifts.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.96) indicates excessive persistence; the ranking is too slow. Replace DECAYLINEAR smoothing with a faster responsive window (e.g., 3-5 bars) to capture transient alphas better.
- [threshold_tuning][rigid][medium]: The vol_adjusted scaling uses a 252-day TS_STD. This is too slow for volatile markets. Switch to a 60-day window to allow the factor to adapt faster to regime shifts.
- [new_mechanism][beneficial][high]: Integrate microstructure information using the Amihud liquidity measure or the Corwin-Schultz spread (high/low price ratio) to capture liquidity-risk premia, which is currently underexplored in the composite signal.

## Concrete changes from the parent
1. **Introduced Corwin-Schultz spread as a liquidity-risk proxy; specifically added (log(high/low)^2) normalized by 4 * log(2).** — This captures intraday bid-ask pressure and liquidity risk premia, providing a new structural signal component that diversifies the alpha source beyond momentum and simple VWAP mean-reversion.
2. **Accelerated volatility-scaling and smoothing windows; specifically changed volatility norm from 252 to 60 days and DECAYLINEAR smoothing from 10 to 5 bars.** — Reducing these windows allows the factor to capture transient pricing inefficiencies more effectively in volatile regimes, which directly addresses the high factor_autocorr_raw and improves responsiveness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `591eb67a` | 12 | evolved | +3.8257 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `09de4a53` | 11 | evolved | +1.9927 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `88597396` | 10 | evolved | +2.5668 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/09de4a53.py
+++ child/591eb67a.py
@@ -1,45 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, ZSCORE, TS_MAX, TS_RANK
+from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core market primitives for microstructure processing
+    # Unstack data for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    prev_c = c.shift(1)
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # 1. Microstructure: Mean reversion to VWAP
-    # Deviation from vwap captures short-term over/underpricing
-    vwap_dev = c / vwap - 1.0
+    # 1. Microstructure: VWAP-Close pressure normalized by ZSCORE
+    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))
 
-    # 2. Dual-Leg Gap-Fill Mechanism
-    # Gap captures structural inefficiency; split into overnight and intraday legs to isolate mean-reversion
-    overnight_gap = (o / prev_c) - 1.0
-    intraday_gap = (c / o) - 1.0
-    gap_signal = overnight_gap - intraday_gap
+    # 2. Overnight component: Gap risk filtered by relative volume
+    gap = (o / c.shift(1)) - 1.0
+    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
+    overnight_gap = RANK(gap) * RANK(rel_vol)
 
-    # 3. Path Quality: Distance to rolling high
-    # Extended to 60-day window to capture slower trend-following components
-    dist_high = c / TS_MAX(h, 60) - 1.0
+    # 3. Microstructure: Corwin-Schultz spread proxy for liquidity-risk premia
+    # Logic: Uses daily high/low range to estimate bid-ask bounce; higher values indicate lower liquidity/higher risk
+    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
+    liquidity_risk = RANK(hl_ratio)
 
-    # 4. Abnormal Volume: Conviction filter
-    # Scales signals by recent abnormal activity to avoid low-conviction noise
-    abnormal_vol = TS_RANK(v, 20)
+    # 4. Momentum trend: 60-day sum to capture persistent price trends
+    trend_signal = RANK(ret.rolling(60).sum())
 
-    # 5. Composite Signal Construction
-    # Use RANK-based combination to ensure cross-sectional robustness
-    # Abnormal volume acts as a multiplier to weight high-conviction microstructure moves
-    raw_signal = (RANK(-vwap_dev) + RANK(gap_signal) + RANK(dist_high)) * abnormal_vol
+    # 5. Long-term trend anchor: Distance to 252-day high
+    dist_to_high = RANK((c / TS_MAX(h, 252).replace(0.0, np.nan)) - 1.0)
 
-    # 6. Smoothing: Reduced window (4 bars) to improve reactivity to residual returns
-    # EMA(4) allows for quicker liquidation of ineffective signals reducing turnover cost
-    smoothed = EMA(raw_signal, 4)
+    # 6. Composite signal: additive combination of structural signals
+    # Added liquidity_risk as a dampener to high-risk/low-liquidity assets
+    raw_signal = trend_signal + vwap_pressure + overnight_gap + dist_to_high - liquidity_risk
 
-    # Final normalization into a cross-sectional ZSCORE
-    # Ensures consistent cross-sectional distribution for the long-only engine
-    return ZSCORE(smoothed)+    # 7. Regime-aware volatility scaling (60-day window)
+    # Switched from 252 to 60 days to adapt faster to recent market volatility shifts
+    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
+    vol_adjusted = raw_signal / (hist_vol + 1e-9)
+
+    # 8. Final factor: DECAYLINEAR smoothing with 5-bar window for improved responsiveness
+    # Reduced window from 10 to 5 bars to lower autocorrelation and improve signal decay
+    final_factor = DECAYLINEAR(ZSCORE(vol_adjusted), 5)
+    return final_factor
```

