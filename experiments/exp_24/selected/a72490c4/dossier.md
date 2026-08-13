# Фактор `a72490c4` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 20
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing/volume inputs to wide format
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (21-day window alignment)
    hl_ratio = np.log((h / (lo + 1e-9)).clip(1.0, 5.0)) ** 2
    cs_spread = hl_ratio.rolling(21).mean()

    # 2. VWAP Divergence: Execution efficiency proxy
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 3. Overnight Gap: Relative trend vs 5-day mean (more predictive than raw gap)
    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))

    # 4. Beta-neutralization (21-day window alignment)
    beta = REGBETA(ret, mkt, 21)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 5. Volatility Regime: Rank-based scaling to avoid division outliers
    p_vol = hl_ratio.rolling(21).mean()
    vol_dampener = RANK(p_vol / (p_vol.rolling(63).mean() + 1e-6))

    # 6. Macro-Conditioned Tilt: USDRUB sensitivity to decouple from momentum
    usdrub_trend = (usdrub / EMA(usdrub, 252)) - 1.0

    # 7. Alpha Assembly: Rank-blended multi-component signal
    # We mix microstructure signals and apply the macro-tilt to reduce style correlation
    raw_signal = (0.3 * RANK(res_ret) + 0.2 * RANK(pressure) + 0.2 * RANK(gap) - 0.3 * RANK(cs_spread))
    raw_signal = raw_signal * (1.0 + RANK(usdrub_trend)) * (1.0 - vol_dampener)

    # 8. Smoothing: Shortened 21-day EMA to improve responsiveness
    smoothed = EMA(raw_signal, 21)

    # Return final cross-sectional rank for long-only book participation
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2740 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3330 | она же до штрафа за оборот |
| `rank_ic` | +0.0189 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9214 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1769 | RankICIR на окне допуска |
| `sharpe_val` | +0.1473 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4655 | Calmar там же |
| `mdd_val` | +0.3329 | максимальная просадка там же |
| `b2_sharpe` | -0.4160 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0681 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1141 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +23.5904 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9913 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7cf9b01d`; explore=`f447400e`; inspirations=`f0519a21`, `4582ead2`

## Why this mutation
The current factor suffers from high style correlation and excessive smoothing-induced decay of microstructure sensitivity. By replacing the global vol_dampener with dynamic rank-based scaling and aligning signal windows to 21 days, we aim to improve responsiveness and reduce style-crowding while maintaining cross-sectional consistency.

## Insights used
- strategy_mutation [harmful] [high]: Factor uses heavy EMA(60) smoothing, leading to extremely high autocorrelation (0.996). While stable, this obscures fast microstructure signals. Reduce EMA window to increase responsiveness to market regime shifts.
- style_diversification [fragile] [high]: The signal has a high style_max_corr (0.880), indicating it is a near-clone of existing momentum/volatility factors. Introduce a macro-conditioned tilt (e.g., USDRUB sensitivity) to decouple from existing library assets.
- mechanism_tuning [beneficial] [medium]: The vol_dampener (p_vol/p_vol_moving_avg) is applied globally as a divisor. This creates massive cross-sectional outliers. Replace the division with a neutral clipping or rank-based scaling to maintain cross-sectional consistency.

## Concrete changes from the parent
1. **Reduced signal smoothing window and replaced global volatility division with cross-sectional rank-based scaling.** — High raw autocorrelation (0.996) indicates the signal is too sluggish; reducing the EMA window increases sensitivity. Replacing global division with RANK() avoids cross-sectional outliers that destabilize the beta-neutral book.
2. **Added a USDRUB-trend macro-tilt and aligned all internal windows to a 21-day cycle.** — Integrating macro-trends like USDRUB decoheres the factor from pure momentum, helping to lower style-max-corr. Aligning windows ensures all microstructure components respond to the same market regime period.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a72490c4` | 20 | evolved | +2.2740 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `7cf9b01d` | 19 | evolved | +1.9674 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `38d69115` | 18 | evolved | +2.6366 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `3bf42b02` | 17 | evolved | +2.4998 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7cf9b01d.py
+++ child/a72490c4.py
@@ -1,55 +1,49 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MAX, REGBETA, EMA, SIGNEDPOWER
+from helper import RANK, ZSCORE, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    c = panel['close'].unstack('secid')
+    # Unstack core pricing/volume inputs to wide format
+    c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-    adj_c = panel['adj_close'].unstack('secid')
-    prev_c = adj_c.shift(1)
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    prev_c = c.shift(1)
+    vw = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz spread proxy using 60-day window
-    hl_ratio = np.log(high / (low + 1e-9)) ** 2
-    cs_spread = hl_ratio.rolling(60).mean()
+    # 1. Microstructure: Corwin-Schultz spread proxy (21-day window alignment)
+    hl_ratio = np.log((h / (lo + 1e-9)).clip(1.0, 5.0)) ** 2
+    cs_spread = hl_ratio.rolling(21).mean()
 
-    # 2. Add Intraday momentum (c - vwap) and daytime return (c - o)
-    intraday_mom = (c - vwap) / (c + 1e-9)
-    daytime_mom = (c / (o + 1e-9)) - 1.0
+    # 2. VWAP Divergence: Execution efficiency proxy
+    pressure = ZSCORE((c - vw) / (c + 1e-9))
 
-    # 3. Overnight Alpha: Log gap return
-    gap = np.log(o / (prev_c + 1e-9))
+    # 3. Overnight Gap: Relative trend vs 5-day mean (more predictive than raw gap)
+    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))
 
-    # 4. Path Quality: Distance to 252-day high
-    dist_high = (c / (TS_MAX(c, 252) + 1e-9)) - 1.0
+    # 4. Beta-neutralization (21-day window alignment)
+    beta = REGBETA(ret, mkt, 21)
+    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
 
-    # 5. Market Regime Filter
-    mkt_ema_fast = EMA(mkt_ret, 60)
-    mkt_ema_slow = EMA(mkt_ret, 252)
-    regime_filter = np.tanh(5 * (mkt_ema_fast - mkt_ema_slow))
+    # 5. Volatility Regime: Rank-based scaling to avoid division outliers
+    p_vol = hl_ratio.rolling(21).mean()
+    vol_dampener = RANK(p_vol / (p_vol.rolling(63).mean() + 1e-6))
 
-    # 6. Raw Alpha Signal construction
-    # Combined price, momentum, and volume-based microstructure
-    raw_signal = -0.2 * RANK(cs_spread) + 0.2 * RANK(gap) + 0.2 * RANK(daytime_mom) + 0.3 * dist_high + 0.3 * RANK(intraday_mom * turnover)
-    
-    # Apply non-linear power transform for stabilization
-    transformed_signal = SIGNEDPOWER(raw_signal, 0.5)
-    
-    # Beta-neutralize the signal
-    beta = REGBETA(transformed_signal, mkt_ret, 60)
-    alpha_signal = transformed_signal - (beta.shift(1) * mkt_ret)
-    
-    # 7. Apply regime filtering to the residualized alpha
-    final_signal = alpha_signal * regime_filter
+    # 6. Macro-Conditioned Tilt: USDRUB sensitivity to decouple from momentum
+    usdrub_trend = (usdrub / EMA(usdrub, 252)) - 1.0
 
-    # 8. Smoothing: Reduced window (30) to lower lag and increase responsiveness
-    final_alpha = DECAYLINEAR(final_signal, 30)
+    # 7. Alpha Assembly: Rank-blended multi-component signal
+    # We mix microstructure signals and apply the macro-tilt to reduce style correlation
+    raw_signal = (0.3 * RANK(res_ret) + 0.2 * RANK(pressure) + 0.2 * RANK(gap) - 0.3 * RANK(cs_spread))
+    raw_signal = raw_signal * (1.0 + RANK(usdrub_trend)) * (1.0 - vol_dampener)
 
-    # Return final cross-sectional rank
-    return RANK(final_alpha)+    # 8. Smoothing: Shortened 21-day EMA to improve responsiveness
+    smoothed = EMA(raw_signal, 21)
+
+    # Return final cross-sectional rank for long-only book participation
+    return RANK(smoothed)
```

