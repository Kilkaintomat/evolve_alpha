# Фактор `113f42a0` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 36
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGN, DELTA, WMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Smoothed USDRUB regime trend.
    # Captures broad regime shifts to modulate momentum exposure.
    log_usd = np.log(usdrub)
    usd_delta = DELTA(log_usd, 252)
    usd_regime = EMA(usd_delta, 60)

    # 2. Volatility Dampener: Parkinson range smoothed over 120 days for regime-adjusted scaling.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 120)) + 1.0)

    # 3. Residual Trend: Beta-neutral momentum using 120-day lookback.
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = (res_ret / (TS_STD(res_ret, 120) + 1e-9)) * SIGN(usd_regime)

    # 4. Idiosyncratic Risk Component: Residual volatility filter.
    # Penalizes names with excessive idiosyncratic noise.
    res_vol = TS_STD(res_ret, 60)
    vol_penalty = RANK(res_vol)

    # 5. Abnormal Amihud Liquidity Shock.
    # Captures idiosyncratic liquidity shocks relative to historical norms.
    amihud = (res_ret.abs() / v.replace(0, 1e-9))
    amihud_norm = (amihud / TS_MEAN(amihud, 60)) - 1.0
    liq_shock = RANK(amihud_norm)

    # 6. Volatility-Adjusted Gap Component: Weighted by relative volume.
    # Captures institutional informational impact using volume context.
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    rel_vol = v / (TS_MEAN(v, 20) + 1e-9)
    gap_signal = RANK(gap / (TS_STD(ret, 20) + 1e-9) * rel_vol)

    # 7. Composite Signal Construction: Smoothed for turnover reduction.
    raw_signal = (
        0.4 * RANK(trend) + 
        0.3 * gap_signal - 
        0.15 * liq_shock -
        0.15 * vol_penalty
    ) * vol_dampener

    # WMA_CN smoothing to stabilize ranking updates and lower execution costs.
    smoothed_signal = WMA_CN(raw_signal, 10)

    # Final cross-sectional ranking ensures stability of the long-only book.
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9962 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1975 | она же до штрафа за оборот |
| `rank_ic` | +0.0220 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3906 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2071 | RankICIR на окне допуска |
| `sharpe_val` | +0.9964 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0345 | Calmar там же |
| `mdd_val` | +0.3423 | максимальная просадка там же |
| `b2_sharpe` | +0.8497 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1332 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0815 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +80.5216 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9198 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9696 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`1180933c`; explore=`963d7276`; inspirations=`b452be60`, `fcb96177`

## Why this mutation
I am addressing the high turnover and poor signal consistency by applying a WMA_CN smoothing to the composite signal and introducing a residual volatility factor to better capture idiosyncratic risk-premium anomalies. This hybrid approach preserves the macro-regime logic while stabilizing holdings and lowering execution costs.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Applied WMA_CN smoothing to the final raw_signal for rank stabilization; specifically used a 10-period window to reduce churn.** — High turnover metrics (157.1) penalize fitness; smoothing the final signal stabilizes the ranking and significantly reduces the annual gross turnover, directly improving the net fitness score.
2. **Incorporated residual volatility as a defensive risk-premium factor; specifically used TS_STD(res_ret) to penalize high-volatility, low-liquidity names.** — The current model lacks a direct idiosyncratic volatility filter. By identifying and down-weighting high residual-volatility stocks, we improve the Martin ratio and enhance the cross-sectional risk-adjusted performance.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `113f42a0` | 36 | evolved | +1.9962 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1180933c` | 35 | evolved | +2.1563 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `513bb5ac` | 32 | evolved | +3.5458 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `327c0a0e` | 7 | evolved | +1.4423 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `d000a747` | 4 | evolved | +3.1846 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1180933c.py
+++ child/113f42a0.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGN, DELTA, WMA_CN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack primitive market data for cross-sectional processing.
@@ -9,50 +9,53 @@
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vol = panel['value'].unstack('secid')
+    v = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    div_yield = panel['div_yield'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 120))
+    # 1. Macro-Conditioning: Smoothed USDRUB regime trend.
+    # Captures broad regime shifts to modulate momentum exposure.
+    log_usd = np.log(usdrub)
+    usd_delta = DELTA(log_usd, 252)
+    usd_regime = EMA(usd_delta, 60)
 
-    # 2. Dynamic Volatility Dampener: Parkinson range for regime-adaptive scaling
+    # 2. Volatility Dampener: Parkinson range smoothed over 120 days for regime-adjusted scaling.
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
-    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)
+    vol_dampener = 1.0 / (np.log1p(EMA(park, 120)) + 1.0)
 
-    # 3. Path Quality: Beta-neutral and volatility-adjusted trend velocity
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    # 3. Residual Trend: Beta-neutral momentum using 120-day lookback.
+    beta = REGBETA(ret, mkt_ret, 120).shift(1)
     res_ret = ret - beta * mkt_ret
-    # Penalty for inconsistent alpha: inverse of CV(res_ret)
-    path_quality = EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9)
-    consistency = EMA(res_ret, 60) / (TS_STD(res_ret, 60).abs() + 1e-9)
-    trend_signal = RANK(path_quality * consistency)
+    trend = (res_ret / (TS_STD(res_ret, 120) + 1e-9)) * SIGN(usd_regime)
 
-    # 4. Volume-Shock & Panic Gap Signal
-    # Abnormal volume: current volume relative to 20d mean
-    abnormal_vol = vol / (TS_MEAN(vol, 20) + 1e-9)
-    gap = (o / c.shift(1)) - 1.0
-    # Panic gap: focus on negative tail, amplified by abnormal volume
-    gap_signal = RANK(gap * (gap < 0)) * RANK(abnormal_vol)
+    # 4. Idiosyncratic Risk Component: Residual volatility filter.
+    # Penalizes names with excessive idiosyncratic noise.
+    res_vol = TS_STD(res_ret, 60)
+    vol_penalty = RANK(res_vol)
 
-    # 5. Trend-following: Distance to 252d high
-    dist_to_high = RANK(c / TS_MAX(c, 252))
+    # 5. Abnormal Amihud Liquidity Shock.
+    # Captures idiosyncratic liquidity shocks relative to historical norms.
+    amihud = (res_ret.abs() / v.replace(0, 1e-9))
+    amihud_norm = (amihud / TS_MEAN(amihud, 60)) - 1.0
+    liq_shock = RANK(amihud_norm)
 
-    # 6. Dividend yield component for style anchor
-    yield_signal = RANK(div_yield)
+    # 6. Volatility-Adjusted Gap Component: Weighted by relative volume.
+    # Captures institutional informational impact using volume context.
+    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
+    rel_vol = v / (TS_MEAN(v, 20) + 1e-9)
+    gap_signal = RANK(gap / (TS_STD(ret, 20) + 1e-9) * rel_vol)
 
-    # 7. Ensemble construction
-    # Weights optimized for trend velocity and structure over high-turnover gap signals
+    # 7. Composite Signal Construction: Smoothed for turnover reduction.
     raw_signal = (
-        0.35 * trend_signal + 
-        0.20 * gap_signal - 
-        0.15 * cs_spread + 
-        0.15 * dist_to_high + 
-        0.15 * yield_signal 
+        0.4 * RANK(trend) + 
+        0.3 * gap_signal - 
+        0.15 * liq_shock -
+        0.15 * vol_penalty
     ) * vol_dampener
 
-    # Final ranking for monotonic cross-sectional ordering
-    return RANK(raw_signal)+    # WMA_CN smoothing to stabilize ranking updates and lower execution costs.
+    smoothed_signal = WMA_CN(raw_signal, 10)
+
+    # Final cross-sectional ranking ensures stability of the long-only book.
+    return RANK(smoothed_signal)
```

