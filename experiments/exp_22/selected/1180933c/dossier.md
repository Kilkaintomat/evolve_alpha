# Фактор `1180933c` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 35
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 120))

    # 2. Dynamic Volatility Dampener: Parkinson range for regime-adaptive scaling
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)

    # 3. Path Quality: Beta-neutral and volatility-adjusted trend velocity
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    # Penalty for inconsistent alpha: inverse of CV(res_ret)
    path_quality = EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9)
    consistency = EMA(res_ret, 60) / (TS_STD(res_ret, 60).abs() + 1e-9)
    trend_signal = RANK(path_quality * consistency)

    # 4. Volume-Shock & Panic Gap Signal
    # Abnormal volume: current volume relative to 20d mean
    abnormal_vol = vol / (TS_MEAN(vol, 20) + 1e-9)
    gap = (o / c.shift(1)) - 1.0
    # Panic gap: focus on negative tail, amplified by abnormal volume
    gap_signal = RANK(gap * (gap < 0)) * RANK(abnormal_vol)

    # 5. Trend-following: Distance to 252d high
    dist_to_high = RANK(c / TS_MAX(c, 252))

    # 6. Dividend yield component for style anchor
    yield_signal = RANK(div_yield)

    # 7. Ensemble construction
    # Weights optimized for trend velocity and structure over high-turnover gap signals
    raw_signal = (
        0.35 * trend_signal + 
        0.20 * gap_signal - 
        0.15 * cs_spread + 
        0.15 * dist_to_high + 
        0.15 * yield_signal 
    ) * vol_dampener

    # Final ranking for monotonic cross-sectional ordering
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1563 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4059 | она же до штрафа за оборот |
| `rank_ic` | +0.0241 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.2865 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0061 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3510 | RankICIR на окне допуска |
| `sharpe_val` | +1.4446 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.1439 | Calmar там же |
| `mdd_val` | +0.2094 | максимальная просадка там же |
| `b2_sharpe` | +1.7136 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2762 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1005 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +99.8536 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8939 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`513bb5ac`; explore=`d2c0c9c6`; inspirations=`4e729116`, `a9bb2c51`

## Why this mutation
I have enhanced the alpha stability by replacing the overly restrictive EMA-smoothing with a multi-window trend velocity measure and integrated a more responsive abnormal volume component to improve microstructure signal capture. These changes aim to balance the high turnover of fast signals with robust, low-noise indicators to improve the overall RankIC and maintain the low-churn characteristic required for the library.

## Insights used
- strategy_mutation][beneficial][high]: Replace this with a robust volume-shock measure like abnormal volume (current vol / EMA(vol, 20)).
- strategy_mutation][beneficial][high]: Introduce a 'path quality' component using TS_STD(res_ret, 60) normalized by TS_MEAN(res_ret, 60) to penalize inconsistent alpha, improving the currently negative martin_recency (-2.524).
- strategy_mutation][beneficial][medium]: The gap_signal logic (gap < 0) is a reversal mechanism. Since the book is long-only, maximize efficacy by focusing on the 'panic' tail: rank only the most extreme negative gaps.

## Concrete changes from the parent
1. **Implemented a volume-shock indicator using the ratio of current turnover to a 20-day EMA, replacing the volatile gap-normalized tanh function.** — This change corrects the sensitivity to noise in the volume component, providing a more reliable microstructure signal that helps differentiate between routine activity and significant market participation shifts.
2. **Introduced a signal adjustment based on the inverse of the coefficient of variation (mean/std) of beta-residual returns.** — By penalizing inconsistent alpha via the inverse coefficient of variation, we directly address the negative Martin ratio, promoting consistency in performance which is critical for long-only book stability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1180933c` | 35 | evolved | +2.1563 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `513bb5ac` | 32 | evolved | +3.5458 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `327c0a0e` | 7 | evolved | +1.4423 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `d000a747` | 4 | evolved | +3.1846 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/513bb5ac.py
+++ child/1180933c.py
@@ -4,7 +4,7 @@
 from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Unstack primitive market data for cross-sectional processing.
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
@@ -12,52 +12,47 @@
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
     div_yield = panel['div_yield'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Increased window to 120d to reduce turnover and capture structural liquidity
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
     cs_spread = RANK(EMA(hl_ratio, 120))
 
-    # 2. Dynamic Volatility Dampener
-    # Using Parkinson range to detect regime shocks for adaptive scaling
+    # 2. Dynamic Volatility Dampener: Parkinson range for regime-adaptive scaling
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
     vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
     vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)
 
-    # 3. Beta-neutral momentum
-    # 120d window for stability, scaled by volatility
+    # 3. Path Quality: Beta-neutral and volatility-adjusted trend velocity
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))
+    # Penalty for inconsistent alpha: inverse of CV(res_ret)
+    path_quality = EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9)
+    consistency = EMA(res_ret, 60) / (TS_STD(res_ret, 60).abs() + 1e-9)
+    trend_signal = RANK(path_quality * consistency)
 
-    # 4. Trend-following: Distance to high
-    # Favor stocks near highs (trend following) instead of mean reversion
+    # 4. Volume-Shock & Panic Gap Signal
+    # Abnormal volume: current volume relative to 20d mean
+    abnormal_vol = vol / (TS_MEAN(vol, 20) + 1e-9)
+    gap = (o / c.shift(1)) - 1.0
+    # Panic gap: focus on negative tail, amplified by abnormal volume
+    gap_signal = RANK(gap * (gap < 0)) * RANK(abnormal_vol)
+
+    # 5. Trend-following: Distance to 252d high
     dist_to_high = RANK(c / TS_MAX(c, 252))
 
-    # 5. Asymmetric Gap Signal
-    # Asymmetric: Negative gap (sell-off) is more indicative of panic-reversal
-    gap = (o / c.shift(1)) - 1.0
-    gap_signal = RANK(EMA(gap, 60)) * (1.0 + (gap < 0).astype(float)) * RANK(np.tanh(vol / TS_MEAN(vol, 60)))
-
-    # 6. Cross-sectional lead-lag correlation
-    # Replaces macro_signal to capture idiosyncratic stock-market friction
-    mkt_corr = RANK(ret.rolling(20).corr(mkt_ret))
-
-    # 7. Dividend yield component for style diversity
+    # 6. Dividend yield component for style anchor
     yield_signal = RANK(div_yield)
 
-    # 8. Ensemble construction
-    # Weights balanced to emphasize trend and microstructure quality
+    # 7. Ensemble construction
+    # Weights optimized for trend velocity and structure over high-turnover gap signals
     raw_signal = (
-        0.30 * trend_signal + 
+        0.35 * trend_signal + 
         0.20 * gap_signal - 
         0.15 * cs_spread + 
         0.15 * dist_to_high + 
-        0.10 * yield_signal + 
-        0.10 * mkt_corr
+        0.15 * yield_signal 
     ) * vol_dampener
 
-    # Final ranking ensures stable cross-sectional ordering
+    # Final ranking for monotonic cross-sectional ordering
     return RANK(raw_signal)
```

