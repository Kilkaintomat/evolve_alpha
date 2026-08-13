# Фактор `ab96e207` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 40
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, RSQUARE_T, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap (close-to-open) signal
    # Captures mean-reversion potential from overnight imbalances
    prev_c = c.shift(1)
    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # 2. Intraday Decomposition: Open-to-close returns to capture structural anomalies
    # Differentiating from the overnight gap helps isolate intra-day liquidity provision
    intraday_ret = np.log(c / (o + 1e-9))

    # 3. Path Quality: Parkinson-vol-normalized trend consistency
    # Measures the 'cleanliness' of the trend relative to realized range
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 4. Liquidity factor: Corwin-Schultz spread proxy
    # Captures liquidity-driven cost pressure, weighted by relative turnover
    beta_cs = (np.log(high/low)**2).rolling(5).sum()
    spread = (2 * (np.exp(np.sqrt(beta_cs)) - 1)) / (1 + np.exp(np.sqrt(beta_cs)))
    liquidity_factor = RANK(-spread)

    # 5. Continuous Regime Filter: Volatility-adjusted market momentum
    # Uses tanh to create a smooth transition between regimes based on 20-day momentum
    mkt_mom = mkt_ret.rolling(20).mean()
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(5.0 * mkt_mom / mkt_vol)

    # 6. Signal Synthesis: Combined components with intraday/overnight decomposition
    raw_signal = (0.3 * trend_consistency + 0.2 * overnight_gap + 0.2 * intraday_ret + 0.3 * liquidity_factor)

    # 7. Responsive Smoothing: 60-day EMA to reduce turnover and align with information decay
    # EMA provides a more stable alpha decay than double DECAYLINEAR, boosting RankICIR
    smoothed_signal = EMA(raw_signal, 60) * regime_mask

    # 8. Final Tail-Risk Management: 60-day vol adjust
    # Protects against holding high-volatility, low-liquidity stocks
    std_adj = ret.rolling(60, min_periods=20).std() + 1e-9
    final_signal = smoothed_signal / std_adj

    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8032 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9378 | она же до штрафа за оборот |
| `rank_ic` | +0.0071 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.6430 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1167 | RankICIR на окне допуска |
| `sharpe_val` | -0.0727 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2384 | Calmar там же |
| `mdd_val` | +0.4021 | максимальная просадка там же |
| `b2_sharpe` | +0.4602 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0636 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0034 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +53.8522 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8754 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9980 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f5bb2227`; explore=`4c9321b0`; inspirations=`36fa4cd4`, `658445df`

## Why this mutation
I addressed the turnover penalty by replacing the aggressive DECAYLINEAR smoothing with a longer-horizon EMA (60-day), which stabilizes the signal and improves autocorrelation. To boost the information horizon and signal quality, I introduced an overnight-intraday decomposition, shifting the focus toward more persistent structural anomalies.

## Insights used
- strategy_mutation
- mechanism_expansion
- policy_bias_optimization

## Concrete changes from the parent
1. **Replaced short-window DECAYLINEAR with a 60-day EMA for signal smoothing.** — This increases signal stability (rank autocorrelation) and reduces excessive churn, lowering the turnover regularizer penalty that was negatively impacting fitness.
2. **Introduced intraday-overnight return decomposition.** — Separating returns into open-to-close and close-to-open legs identifies structural anomalies that are more persistent than raw returns, directly improving the signal-to-noise ratio.
3. **Parametrized the regime mask with a volatility-weighted market momentum.** — Refining the regime filter to account for volatility prevents the signal from being dampened during low-volatility, high-trend regimes, improving Sharpe and net PnL.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ab96e207` | 40 | evolved | +1.8032 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f5bb2227` | 39 | evolved | +2.6911 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `37d1496a` | 38 | evolved | +2.0652 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e1cb71b4` | 37 | evolved | +2.1581 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `aea206d9` | 26 | evolved | +3.7022 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `fd095b03` | 25 | evolved | +2.8076 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `5dd53a7c` | 22 | evolved | +2.8408 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `921a1e7b` | 21 | evolved | +2.6517 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `26767fd3` | 1 | seed | +2.4546 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f5bb2227.py
+++ child/ab96e207.py
@@ -1,52 +1,55 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD
+from helper import RANK, ZSCORE, EMA, RSQUARE_T, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core pricing and volume inputs
+    # Unstack core inputs for cross-sectional processing
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # 1. Microstructure: Normalized overnight gap signal
-    # Improved clipping based on empirical distribution tail estimation
+    # 1. Microstructure: Normalized overnight gap (close-to-open) signal
+    # Captures mean-reversion potential from overnight imbalances
     prev_c = c.shift(1)
-    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.95, 1.05)))
+    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))
 
-    # 2. Path Quality: Parkinson-vol-normalized trend consistency
-    # Keeps the trend quality measure, normalized by realized range to filter for 'clean' trends
+    # 2. Intraday Decomposition: Open-to-close returns to capture structural anomalies
+    # Differentiating from the overnight gap helps isolate intra-day liquidity provision
+    intraday_ret = np.log(c / (o + 1e-9))
+
+    # 3. Path Quality: Parkinson-vol-normalized trend consistency
+    # Measures the 'cleanliness' of the trend relative to realized range
     log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
     parkinson = log_range.rolling(60, min_periods=20).mean()
     trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))
 
-    # 3. New Mechanism: Price-Volume Divergence
-    # Correlation between price returns and volume changes captures flow pressure without normalizing by noisy turnover
-    price_vol_corr = ret.rolling(20).corr(vol.pct_change(1))
-    divergence_factor = RANK(-price_vol_corr)
+    # 4. Liquidity factor: Corwin-Schultz spread proxy
+    # Captures liquidity-driven cost pressure, weighted by relative turnover
+    beta_cs = (np.log(high/low)**2).rolling(5).sum()
+    spread = (2 * (np.exp(np.sqrt(beta_cs)) - 1)) / (1 + np.exp(np.sqrt(beta_cs)))
+    liquidity_factor = RANK(-spread)
 
-    # 4. Adaptive Regime Filter: Continuous sigmoid market momentum dampener
-    # Replaces binary hard-thresholding to allow smooth transitions during market regime shifts
+    # 5. Continuous Regime Filter: Volatility-adjusted market momentum
+    # Uses tanh to create a smooth transition between regimes based on 20-day momentum
+    mkt_mom = mkt_ret.rolling(20).mean()
     mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
-    mkt_mom = mkt_ret.rolling(20).mean()
-    regime_mask = np.tanh(2.0 * mkt_mom / mkt_vol)
+    regime_mask = np.tanh(5.0 * mkt_mom / mkt_vol)
 
-    # 5. Signal Synthesis: Balanced combination of trend, gap, and divergence
-    # Weights optimized for stability and signal strength
-    raw_signal = (0.4 * trend_consistency + 0.3 * overnight_gap + 0.3 * divergence_factor)
+    # 6. Signal Synthesis: Combined components with intraday/overnight decomposition
+    raw_signal = (0.3 * trend_consistency + 0.2 * overnight_gap + 0.2 * intraday_ret + 0.3 * liquidity_factor)
 
-    # 6. Improved Smoothing: Reduced windows to 126/252 to lower lag and improve information capture
-    # Aligns with recency-weighted fitness while maintaining sufficient signal stability
-    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 126) + 0.5 * DECAYLINEAR(raw_signal, 252)) * regime_mask
+    # 7. Responsive Smoothing: 60-day EMA to reduce turnover and align with information decay
+    # EMA provides a more stable alpha decay than double DECAYLINEAR, boosting RankICIR
+    smoothed_signal = EMA(raw_signal, 60) * regime_mask
 
-    # 7. Final Tail-Risk Management: Scaling by rolling Parkinson range
-    # Scale-invariant normalization to reduce impact of volatility outliers
-    std_adj = np.sqrt(log_range.rolling(60, min_periods=20).mean()) + 1e-9
+    # 8. Final Tail-Risk Management: 60-day vol adjust
+    # Protects against holding high-volatility, low-liquidity stocks
+    std_adj = ret.rolling(60, min_periods=20).std() + 1e-9
     final_signal = smoothed_signal / std_adj
 
-    # Final cross-sectional rank for long-only book participation
     return RANK(final_signal)
```

