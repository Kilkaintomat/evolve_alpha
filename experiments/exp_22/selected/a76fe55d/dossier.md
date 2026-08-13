# Фактор `a76fe55d` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 37
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RSQUARE_T, RANK, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    # c = price, v = volume, h = high, l = low, r = daily return
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    r = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Price-Volume Trend Quality: Linearity of price over 30 days
    # RSQUARE_T measures consistency of the trend, acting as a filter for 'genuine' momentum
    linearity = RSQUARE_T(c, 30)
    
    # 2. Refined Liquidity: Relative turnover vs 60d average
    # Captures volume-confirmed moves rather than retail drift
    turnover_ratio = v / (TS_MEAN(v, 60).replace(0, 1e-9))
    vol_weight = RANK(turnover_ratio)
    
    # 3. Volatility Normalization: Parkinson Range (Intraday volatility)
    # Provides a more stable denominator than return-standard deviation, reducing signal noise
    parkinson = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_norm = EMA(parkinson, 20)
    
    # 4. Composite Trend Signal: Combining linearity with volume-weighting, normalized by volatility
    # Using a 1e-9 replace to avoid division by zero errors
    raw_trend = (linearity * vol_weight) / (vol_norm + 1e-9)
    
    # 5. Mean Reversion Mitigation: 21d reversal window
    # Lengthened from 5 to 21 days to reduce turnover and align with longer-term trend decay
    # Using tanh to force values into a bounded space to prevent outlier influence
    rev = np.tanh(r.rolling(21).sum())
    
    # 6. Final Signal Construction: Combining trend and dampened reversal
    # Subtraction of reversal ensures the model does not chase overextended price moves
    # Final output is ranked to ensure cross-sectional stationarity
    final_signal = RANK(raw_trend) - 0.3 * RANK(rev)
    
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9748 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2544 | она же до штрафа за оборот |
| `rank_ic` | +0.0125 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3610 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1426 | RankICIR на окне допуска |
| `sharpe_val` | +0.0035 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3116 | Calmar там же |
| `mdd_val` | +0.3905 | максимальная просадка там же |
| `b2_sharpe` | -0.4924 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0699 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0182 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +111.8275 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8519 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9978 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`53e4ac03`; explore=`d7afff91`; inspirations=`cf1fd631`, `be08b9aa`

## Why this mutation
I am combining the robust trend-linearity and volatility-normalization from the second parent with a dampened reversal mechanism to address the high turnover identified in lineage insights. By normalizing the signal components and using a 21-day reversal window, I expect to improve RankICIR and reduce turnover-related volatility penalties.

## Insights used
- The signal currently uses an additive combination of 30d trend linearity and a 5d reversal. The low IC and poor Sharpe suggest these components conflict; introduce a nonlinearity using SIGNEDPOWER or EXP.
- Factor turnover (122.0) is too high given the fitness regularizer (0.305). Increase the lookback window for the reversal component from 5 bars to 10 or 21 to reduce churn.
- The model lacks long-term microstructure information. Incorporate intraday range (high-low)/close as a volatility proxy to refine the denominator in 'raw_signal' instead of relying solely on standard deviation of returns.

## Concrete changes from the parent
1. **Extended the reversal window from 5 to 21 days and applied a scaling nonlinearity.** — Increasing the reversal window reduces the frequency of signal flips, which directly addresses the high signal turnover found in lineage metrics. Scaling with tanh/signedpower prevents outliers from dominating the cross-section.
2. **Replaced return-based volatility normalization (TS_STD) with a Parkinson-based intraday range proxy.** — Parkinson range is a more robust estimator of intraday volatility and is less susceptible to the mean-reversion noise found in pure return standard deviations, improving the signal-to-noise ratio of the trend component.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a76fe55d` | 37 | evolved | +0.9748 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `53e4ac03` | 36 | evolved | +1.8784 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `4cb576fd` | 34 | evolved | +1.7885 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `934a92bb` | 30 | evolved | +2.3749 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `b452be60` | 20 | evolved | +3.0771 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `b37f8fc3` | 19 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/53e4ac03.py
+++ child/a76fe55d.py
@@ -1,43 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, REGBETA, TS_STD, TS_MEAN
+from helper import RSQUARE_T, RANK, TS_MEAN, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for vector processing across the security universe
+    # Unstacking primitives for vector processing
+    # c = price, v = volume, h = high, l = low, r = daily return
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
+    v = panel['value'].unstack('secid')
+    r = panel['ret'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['value'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
 
-    # 1. Residual Momentum: 30-day window for faster trend capture, beta-neutralized
-    # Uses 30d rolling mean to capture short-term trend strength.
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
-    res_ret = ret - beta * mkt_ret
-    trend = res_ret.rolling(30).mean() / (res_ret.rolling(30).std() + 1e-9)
-
-    # 2. Volatility Dampener: 10d Parkinson range for quicker regime-adaptive scaling
-    # Shortened window from 20d to 10d to reduce lag in volatility assessment.
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_dampener = 1.0 / (EMA(park, 10) + 1e-9)
-
-    # 3. Microstructure: Amihud liquidity shock
-    # Measures idiosyncratic liquidity risk to isolate structural microstructure anomalies.
-    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
-    amihud_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 60)) - 1.0
-
-    # 4. Overnight Gap: Capture panic-selling reversals
-    # Diversifies alpha away from trend-following by looking at overnight price gaps.
-    gap = (o / c.shift(1)) - 1.0
-    gap_signal = RANK(EMA(gap, 20))
-
-    # 5. Composite signal construction: blend momentum, liquidity-shock, and gap
-    # Volatility-dampened trend combined with liquidity risk and overnight signals.
-    raw_signal = (0.5 * trend - 0.25 * amihud_shock + 0.25 * gap_signal) * vol_dampener
-
-    # 6. Final cross-sectional ranking
-    # Direct ranking without secondary smoothing to maximize signal information horizon.
-    return RANK(raw_signal)+    # 1. Price-Volume Trend Quality: Linearity of price over 30 days
+    # RSQUARE_T measures consistency of the trend, acting as a filter for 'genuine' momentum
+    linearity = RSQUARE_T(c, 30)
+    
+    # 2. Refined Liquidity: Relative turnover vs 60d average
+    # Captures volume-confirmed moves rather than retail drift
+    turnover_ratio = v / (TS_MEAN(v, 60).replace(0, 1e-9))
+    vol_weight = RANK(turnover_ratio)
+    
+    # 3. Volatility Normalization: Parkinson Range (Intraday volatility)
+    # Provides a more stable denominator than return-standard deviation, reducing signal noise
+    parkinson = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_norm = EMA(parkinson, 20)
+    
+    # 4. Composite Trend Signal: Combining linearity with volume-weighting, normalized by volatility
+    # Using a 1e-9 replace to avoid division by zero errors
+    raw_trend = (linearity * vol_weight) / (vol_norm + 1e-9)
+    
+    # 5. Mean Reversion Mitigation: 21d reversal window
+    # Lengthened from 5 to 21 days to reduce turnover and align with longer-term trend decay
+    # Using tanh to force values into a bounded space to prevent outlier influence
+    rev = np.tanh(r.rolling(21).sum())
+    
+    # 6. Final Signal Construction: Combining trend and dampened reversal
+    # Subtraction of reversal ensures the model does not chase overextended price moves
+    # Final output is ranked to ensure cross-sectional stationarity
+    final_signal = RANK(raw_trend) - 0.3 * RANK(rev)
+    
+    return RANK(final_signal)
```

