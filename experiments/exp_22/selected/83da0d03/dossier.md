# Фактор `83da0d03` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 28
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RSQUARE_T, RANK, TS_STD, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    # c = price, v = volume, r = daily return, usd = FX context
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    r = panel['ret'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # 1. Price-Volume Interplay: Trend linearity vs volume-based liquidity
    # RSQUARE_T captures trend quality; normalization via rolling 30d
    linearity = RSQUARE_T(c, 30)
    
    # Use relative turnover (volume vs 60d mean) as a proxy for liquidity
    turnover_ratio = v / (TS_MEAN(v, 60).replace(0, 1e-9))
    vol_weight = ZSCORE(turnover_ratio)
    
    # 2. Risk Adjustment: Normalize trend by realized volatility
    # Using 20d standard deviation to prevent high-volatility, low-conviction trends
    vol_norm = TS_STD(r, 20)
    
    # 3. Macro-Conditioning: Gate trend logic with USDRUB performance
    # Captures regime sensitivity in ruble-denominated assets
    macro_gate = (usd / usd.shift(20) - 1.0)
    
    # Composite trend signal incorporating macro and liquidity conditions
    raw_signal = (linearity * vol_weight * macro_gate) / (vol_norm + 1e-9)
    
    # 4. Mitigation: Extend reversal to 21d to reduce turnover
    # Longer reversal window smooths the signal and reduces churn
    rev = ZSCORE(r.rolling(21).sum())
    
    # Final signal combining trend quality and mean reversion
    # Using ZSCORE for better scaling than pure rank
    final_signal = ZSCORE(raw_signal) - 0.2 * rev
    
    # Final cross-sectional ranking
    # Returns the wide matrix of ranked signals ready for execution
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.4507 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.0052 | она же до штрафа за оборот |
| `rank_ic` | +0.0001 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.7347 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1537 | RankICIR на окне допуска |
| `sharpe_val` | -0.5041 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0081 | Calmar там же |
| `mdd_val` | +0.4714 | максимальная просадка там же |
| `b2_sharpe` | -3.0664 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3190 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0316 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +182.3713 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5322 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9924 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`be08b9aa`; explore=`d7afff91`; inspirations=`cf1fd631`, `53e4ac03`

## Why this mutation
This mutation stabilizes the high-turnover strategy by extending reversal lookbacks (from 5d to 21d) and introducing a nonlinear ZSCORE transformation to dampen outlier-driven noise. By incorporating a macro-conditioned signal (USDRUB trend), we aim to improve RankIC robustness across different market regimes, directly addressing the volatility in historical PnL metrics.

## Insights used
- strategy_mutation
- threshold_tuning
- policy_bias

## Concrete changes from the parent
1. **Increased the reversal component window from 5 to 21 days for improved signal stability.** — High turnover was identified as a primary performance drag; a longer reversal lookback reduces signal churn while maintaining sensitivity to medium-term mean reversion.
2. **Applied ZSCORE transformation instead of rank-based scaling for feature normalization.** — ZSCORE preserves information about outlier magnitude, which helps differentiate high-conviction signals from noise, reducing the sensitivity of the final ranking to idiosyncratic price spikes.
3. **Incorporated a 20-day USDRUB relative return as a macro-conditioning gate for trend signals.** — Adding exogenous macro-context helps the factor adapt to regime shifts common in specific markets, improving the consistency of trend-following signals versus pure idiosyncratic momentum.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `83da0d03` | 28 | evolved | -0.4507 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `be08b9aa` | 8 | evolved | +2.2789 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `412d13d1` | 7 | evolved | +2.3360 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/be08b9aa.py
+++ child/83da0d03.py
@@ -1,37 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, REGBETA, EMA, DECAYLINEAR
+from helper import RSQUARE_T, RANK, TS_STD, TS_MEAN, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack dataframes for cross-sectional operations
+    # Unstacking primitives for vector processing
+    # c = price, v = volume, r = daily return, usd = FX context
     c = panel['close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    v = panel['value'].unstack('secid')
+    r = panel['ret'].unstack('secid')
+    usd = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Intraday pressure (Close vs VWAP)
-    # Captures liquidity-driven deviations; inverse sign exploits mean reversion
-    pressure = -(c - vwap) / (c + 1e-6)
-
-    # 2. Risk-adjusted Momentum: 20-day mean trend scaled by Parkinson Volatility
-    # Parkinson Range provides a robust proxy for intraday volatility
-    parkinson_vol = np.log(h / l).rolling(20).std()
-    trend = ret.rolling(20).mean() / (parkinson_vol + 1e-6)
-
-    # 3. Market neutralization: isolate idiosyncratic alpha
-    # Subtract beta-residual to ensure market independence
-    beta = REGBETA(ret, mkt_ret, 250).shift(1)
-    residual_alpha = trend - (beta * mkt_ret)
-
-    # 4. Composite signal creation
-    # Combine pressure and residual trend to diversify strategy alpha
-    raw_signal = RANK(residual_alpha) + RANK(pressure)
-
-    # 5. Decay and Smoothing: 5-day window to reduce turnover and increase responsiveness
-    # Faster decay window (5 days) addresses the high autocorrelation observed (0.989)
-    final_factor = DECAYLINEAR(raw_signal, 5)
-
-    return final_factor+    # 1. Price-Volume Interplay: Trend linearity vs volume-based liquidity
+    # RSQUARE_T captures trend quality; normalization via rolling 30d
+    linearity = RSQUARE_T(c, 30)
+    
+    # Use relative turnover (volume vs 60d mean) as a proxy for liquidity
+    turnover_ratio = v / (TS_MEAN(v, 60).replace(0, 1e-9))
+    vol_weight = ZSCORE(turnover_ratio)
+    
+    # 2. Risk Adjustment: Normalize trend by realized volatility
+    # Using 20d standard deviation to prevent high-volatility, low-conviction trends
+    vol_norm = TS_STD(r, 20)
+    
+    # 3. Macro-Conditioning: Gate trend logic with USDRUB performance
+    # Captures regime sensitivity in ruble-denominated assets
+    macro_gate = (usd / usd.shift(20) - 1.0)
+    
+    # Composite trend signal incorporating macro and liquidity conditions
+    raw_signal = (linearity * vol_weight * macro_gate) / (vol_norm + 1e-9)
+    
+    # 4. Mitigation: Extend reversal to 21d to reduce turnover
+    # Longer reversal window smooths the signal and reduces churn
+    rev = ZSCORE(r.rolling(21).sum())
+    
+    # Final signal combining trend quality and mean reversion
+    # Using ZSCORE for better scaling than pure rank
+    final_signal = ZSCORE(raw_signal) - 0.2 * rev
+    
+    # Final cross-sectional ranking
+    # Returns the wide matrix of ranked signals ready for execution
+    return RANK(final_signal)
```

