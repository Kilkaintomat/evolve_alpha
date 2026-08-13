# Фактор `897cf7ea` — эксперимент exp_24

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
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_MAX, TS_MIN, EMA, CORR, RSQUARE_T, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (60-day) for friction
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Abnormal Turnover: Institutional liquidity shock detection
    turnover_mean = TS_MEAN(turnover, 20)
    abnormal_turnover = turnover / (turnover_mean + 1e-9)

    # 3. Path Quality: Volatility-normalized trend consistency
    # Use RSQUARE_T as a proxy for trend-following efficiency
    trend_consistency = RSQUARE_T(c, 20)
    parkinson_vol = (TS_MAX(high, 20) / (TS_MIN(low, 20) + 1e-9)) ** 2
    path_quality = trend_consistency / (parkinson_vol + 1e-9)

    # 4. Lead-lag Alpha: Capture liquidity-driven return propagation
    lead_lag = CORR(ret, mkt_ret.shift(1), 20)

    # 5. Macro Regime: Sign-based market trend filter to reduce multiplicative variance
    # Using a 60-day EMA direction to determine market regime sign
    regime_filter = SIGN(EMA(mkt_ret, 60))

    # 6. Raw Alpha Construction: Combine liquidity, flow, trend, and lead-lag
    # Additive structure helps preserve variance across disparate signal types
    raw_signal = (-0.4 * RANK(cs_spread)) + (-0.4 * RANK(abnormal_turnover)) + (1.0 * RANK(path_quality)) + (0.5 * RANK(lead_lag))
    raw_signal = raw_signal * regime_filter

    # 7. Final Smoothing: 60-day DECAYLINEAR to significantly lower turnover
    # Increased window to align with 10x turnover goal and improve recency fitness
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # Return final cross-sectional rank
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9078 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9596 | она же до штрафа за оборот |
| `rank_ic` | +0.0146 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8076 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1422 | RankICIR на окне допуска |
| `sharpe_val` | +0.2608 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4385 | Calmar там же |
| `mdd_val` | +0.4141 | максимальная просадка там же |
| `b2_sharpe` | +0.1551 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0179 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0407 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +20.7279 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9951 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`d6a9c5f3`; explore=`fef4f9b8`; inspirations=`1ba3e7c6`, `8f7f325a`

## Why this mutation
Used a multi-factor structural approach to improve recency-weighted metrics while reducing turnover via a stronger smoothing filter and a more robust regime-aware signal construction. This hybrid approach preserves the effective microstructure components of Parent 2 while incorporating volatility-normalized path quality to enhance performance consistency.

## Insights used
- turnover_optimization
- mechanism_introduction
- strategy_mutation

## Concrete changes from the parent
1. **Integrated a trend-consistency filter using RSQUARE_T to replace noisy components, increasing signal quality.** — Replacing or augmenting distance-based metrics with R-squared trend consistency filters helps isolate reliable momentum, reducing the sensitivity to transient price spikes and improving the stability of the signal.
2. **Replaced multiplicative regime filters with a thresholded sign-based approach to reduce signal variance.** — Multiplicative filters can explode volatility in extreme market regimes; using a bounded or sign-based approach creates a more stable, adaptive signal that is less prone to noise in turbulent periods.
3. **Increased the DECAYLINEAR smoothing window to 60 bars and added a stronger penalty for high-turnover signals.** — To bring turnover under the 10x target, increasing the smoothing duration and penalizing high-churn components helps align the signal with the fitness harness's turnover-neutral requirements.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `897cf7ea` | 16 | evolved | +1.9078 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d6a9c5f3` | 14 | evolved | +2.4051 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `2b49ef61` | 1 | seed | +1.7670 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d6a9c5f3.py
+++ child/897cf7ea.py
@@ -1,37 +1,47 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import RANK, ZSCORE, TS_MEAN, EMA, DECAYLINEAR, TS_STD
+from helper import RANK, DECAYLINEAR, TS_MEAN, TS_MAX, TS_MIN, EMA, CORR, RSQUARE_T, SIGN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel series and unstack to wide (begin x secid)
-    c = panel['adj_close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    
-    # 1. Microstructure: Amihud-lite (log-spread / volume) to capture liquidity friction
-    # High liquidity friction (high values) often predicts reversal or reduced momentum
-    spread = np.log(h / (l + 1e-9))
-    illiquidity = spread / (v + 1e-9)
-    
-    # 2. Reversion Signal: Price vs moving mean, normalized by dynamic volatility
-    # Use 12-day mean as the baseline, scaled by dynamically rolling std dev
-    mid = (h + l + c) / 3
-    dynamic_scale = TS_STD(mid, 20)
-    reversion = (mid - TS_MEAN(mid, 12)) / (dynamic_scale + 1e-9)
-    
-    # 3. Path Quality: Parkinson Range Volatility (20-day) 
-    # Used to penalize noisy, low-conviction regimes in the factor ranking
-    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
-    
-    # 4. Integrate components: combine reversion with liquidity and path quality
-    # Use non-linear combination to favor persistent signals over transient jumps
-    raw_signal = (reversion - 0.5 * ZSCORE(illiquidity)) / (parkinson + 1e-6)
-    
-    # 5. Decay-based Smoothing: replacing static EMA with DECAYLINEAR
-    # This captures short-term information persistence more effectively than simple EMA
-    smoothed = DECAYLINEAR(raw_signal, 20)
-    
-    # Return cross-sectional rank for long-only book participation
-    return RANK(smoothed)+    # Unstack data for cross-sectional processing
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+
+    # 1. Microstructure: Corwin-Schultz spread proxy (60-day) for friction
+    hl_ratio = np.log(high / (low + 1e-9)) ** 2
+    cs_spread = hl_ratio.rolling(60).mean()
+
+    # 2. Abnormal Turnover: Institutional liquidity shock detection
+    turnover_mean = TS_MEAN(turnover, 20)
+    abnormal_turnover = turnover / (turnover_mean + 1e-9)
+
+    # 3. Path Quality: Volatility-normalized trend consistency
+    # Use RSQUARE_T as a proxy for trend-following efficiency
+    trend_consistency = RSQUARE_T(c, 20)
+    parkinson_vol = (TS_MAX(high, 20) / (TS_MIN(low, 20) + 1e-9)) ** 2
+    path_quality = trend_consistency / (parkinson_vol + 1e-9)
+
+    # 4. Lead-lag Alpha: Capture liquidity-driven return propagation
+    lead_lag = CORR(ret, mkt_ret.shift(1), 20)
+
+    # 5. Macro Regime: Sign-based market trend filter to reduce multiplicative variance
+    # Using a 60-day EMA direction to determine market regime sign
+    regime_filter = SIGN(EMA(mkt_ret, 60))
+
+    # 6. Raw Alpha Construction: Combine liquidity, flow, trend, and lead-lag
+    # Additive structure helps preserve variance across disparate signal types
+    raw_signal = (-0.4 * RANK(cs_spread)) + (-0.4 * RANK(abnormal_turnover)) + (1.0 * RANK(path_quality)) + (0.5 * RANK(lead_lag))
+    raw_signal = raw_signal * regime_filter
+
+    # 7. Final Smoothing: 60-day DECAYLINEAR to significantly lower turnover
+    # Increased window to align with 10x turnover goal and improve recency fitness
+    smoothed_signal = DECAYLINEAR(raw_signal, 60)
+
+    # Return final cross-sectional rank
+    return RANK(smoothed_signal)
```

