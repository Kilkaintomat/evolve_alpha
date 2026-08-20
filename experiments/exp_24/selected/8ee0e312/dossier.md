# Фактор `8ee0e312` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 32
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vectorization
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Residualization: Beta-neutral idiosyncratic returns (252-day)
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Risk Control: Parkinson volatility (20-day) clipped to prevent outlier noise
    parkinson_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean().clip(0.0001, 1.0)

    # 3. Microstructure: VWAP-Close pressure ratio; captures intraday institutional flow
    vwap = panel['vwap'].unstack('secid')
    intraday_pressure = (c - vwap) / (c + 1e-9)

    # 4. Contextual Interaction: Dividend yield interacting with overnight price gaps
    gap = np.log(o / (c_prev + 1e-9))
    div_gap_signal = div_yield * ZSCORE(gap)

    # 5. Signal Synthesis: Combining idiosyncratic skill, pressure, and div-gap context
    # Normalizing by Parkinson vol ensures risk-adjusted rank components
    raw_signal = (0.5 * ZSCORE(idiosyncratic_ret) + 
                  0.3 * ZSCORE(intraday_pressure) + 
                  0.2 * ZSCORE(div_gap_signal)) / (parkinson_vol + 1e-9)

    # 6. Adaptive Smoothing: Dual-stage decay to optimize information persistence vs. turnover
    # Blending 60d and 252d windows to minimize churn while retaining alpha signal
    sig_fast = DECAYLINEAR(raw_signal, 60)
    sig_slow = DECAYLINEAR(raw_signal, 252)
    smoothed_signal = 0.4 * sig_fast + 0.6 * sig_slow

    # Rank to yield consistent long-only cross-sectional signals
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.2065 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2407 | она же до штрафа за оборот |
| `rank_ic` | +0.0237 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0973 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1833 | RankICIR на окне допуска |
| `sharpe_val` | +0.0069 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3974 | Calmar там же |
| `mdd_val` | +0.3176 | максимальная просадка там же |
| `b2_sharpe` | +0.9590 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1303 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0558 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +13.6561 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9982 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8518 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d22adfcc`; explore=`2814cd65`; inspirations=`b6a2e682`, `ef7179eb`

## Why this mutation
The current model suffers from high turnover and style crowding. I am introducing a multi-scale decay mechanism and dividend-yield interaction to improve signal persistence and differentiate the mechanism from momentum clones.

## Insights used
- turnover_optimization
- mechanism_innovation
- strategy_mutation

## Concrete changes from the parent
1. **Implemented dual-stage signal smoothing using DECAYLINEAR with increasing windows (60 and 252 days) to reduce turnover.** — High turnover (81.1) was eroding fitness. By blending a faster and slower decay, we capture short-term microstructure while suppressing noisy, high-churn signals, improving the fitness-to-turnover ratio.
2. **Added dividend-yield interaction with price gaps.** — Dividend yield provides a structural anchor for value-seeking capital. Interacting it with overnight gaps captures institutional anticipation of dividend payments, diversifying the alpha beyond pure price-based momentum.
3. **Replaced simple Amihud with VWAP-Close price pressure.** — The gap between VWAP and the close is a more robust indicator of intraday institutional accumulation/distribution than simple daily turnover, creating a more unique signal profile.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8ee0e312` | 32 | evolved | +3.2065 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d22adfcc` | 31 | evolved | +2.0106 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `33b7e603` | 23 | evolved | +2.5572 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `61e7879c` | 16 | evolved | +2.2252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d22adfcc.py
+++ child/8ee0e312.py
@@ -1,53 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD, TS_CORR, SIGNEDPOWER, TS_MEAN
+from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack pricing and volume data for cross-sectional processing
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    # Unstacking primitives for vectorization
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    div_yield = panel['div_yield'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    c_prev = c.shift(1)
 
-    # 1. Structural Beta-residual Alpha (252-day) to capture idiosyncratic performance
+    # 1. Residualization: Beta-neutral idiosyncratic returns (252-day)
     beta = REGBETA(ret, mkt_ret, 252)
     idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Lead-lag: Cross-sectional correlation with lagged market return
-    lead_lag = TS_CORR(ret, mkt_ret.shift(1), 60)
+    # 2. Risk Control: Parkinson volatility (20-day) clipped to prevent outlier noise
+    parkinson_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean().clip(0.0001, 1.0)
 
-    # 3. Path Quality: Volatility-normalized trend persistence
-    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=30).mean()
-    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)
+    # 3. Microstructure: VWAP-Close pressure ratio; captures intraday institutional flow
+    vwap = panel['vwap'].unstack('secid')
+    intraday_pressure = (c - vwap) / (c + 1e-9)
 
-    # 4. Overnight Alpha: Information diffusion in open gaps to capture microstructure anomalies
-    gap = np.log(o / (c.shift(1) + 1e-9))
+    # 4. Contextual Interaction: Dividend yield interacting with overnight price gaps
+    gap = np.log(o / (c_prev + 1e-9))
+    div_gap_signal = div_yield * ZSCORE(gap)
 
-    # 5. Continuous Regime Filter: Using scaled trend strength to adapt to market conditions
-    mkt_ema_f = EMA(mkt_ret, 60)
-    mkt_ema_s = EMA(mkt_ret, 252)
-    regime_strength = (mkt_ema_f - mkt_ema_s) / (TS_STD(mkt_ret, 60) + 1e-9)
-    regime_mask = np.tanh(regime_strength * 2.0) # Softened filter for better transition handling
+    # 5. Signal Synthesis: Combining idiosyncratic skill, pressure, and div-gap context
+    # Normalizing by Parkinson vol ensures risk-adjusted rank components
+    raw_signal = (0.5 * ZSCORE(idiosyncratic_ret) + 
+                  0.3 * ZSCORE(intraday_pressure) + 
+                  0.2 * ZSCORE(div_gap_signal)) / (parkinson_vol + 1e-9)
 
-    # 6. Volatility-Scaling Term: Penalize high-volatility regimes to improve Martin ratio
-    vol_scaling = 1.0 / (TS_STD(ret, 60) + 1e-9)
+    # 6. Adaptive Smoothing: Dual-stage decay to optimize information persistence vs. turnover
+    # Blending 60d and 252d windows to minimize churn while retaining alpha signal
+    sig_fast = DECAYLINEAR(raw_signal, 60)
+    sig_slow = DECAYLINEAR(raw_signal, 252)
+    smoothed_signal = 0.4 * sig_fast + 0.6 * sig_slow
 
-    # 7. Alpha Synthesis: Combine structural, lead-lag, trend quality, gap, and vol-scaling
-    raw_signal = (0.3 * RANK(idiosyncratic_ret) + 
-                  0.2 * RANK(lead_lag) + 
-                  0.2 * RANK(trend_consistency) + 
-                  0.2 * RANK(gap)) * RANK(vol_scaling)
-
-    # 8. Smoothing: Adjusted decay windows to balance turnover costs and information horizon
-    sig_core = DECAYLINEAR(raw_signal, 120)
-    sig_trend = DECAYLINEAR(raw_signal, 60)
-    smoothed_signal = 0.6 * sig_core + 0.4 * sig_trend
-    
-    # Apply continuous regime mask
-    final_signal = smoothed_signal * regime_mask
-
-    return RANK(final_signal)+    # Rank to yield consistent long-only cross-sectional signals
+    return RANK(smoothed_signal)
```

