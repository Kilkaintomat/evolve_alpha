# Фактор `397f9531` — эксперимент exp_22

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
from helper import RSQUARE_T, RANK, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    # c = price, v = volume, r = daily return
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    r = panel['ret'].unstack('secid')

    # 1. Price-Volume Interplay: Trend linearity vs volume-based liquidity
    # RSQUARE_T measures the quality of the price trend over 30 days
    linearity = RSQUARE_T(c, 30)
    
    # 2. Amihud liquidity measure (return/value) to capture price impact
    # Replaces simple volume rank with a volume-weighted liquidity risk measure
    amihud = (r.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
    liquidity_weight = 1.0 / (TS_MEAN(amihud.fillna(method='ffill'), 60) + 1e-9)
    
    # 3. Volatility-Normalization: Penalize high-volatility price trends
    # Use a 20d standard deviation to calculate risk-adjusted trend intensity
    vol_norm = TS_STD(r, 20)
    
    # Combine linearity with liquidity confirmation, normalized by realized volatility
    raw_signal = (linearity * RANK(liquidity_weight)) / (vol_norm + 1e-9)
    
    # 4. Dynamic Refresh: Incorporate 21-day mean-reversion with non-linear scaling
    # SIGNEDPOWER(..., 0.5) dampens extreme outliers while maintaining signal sign
    rev = RANK(r.rolling(21).sum())
    nonlinear_rev = np.sign(rev) * np.abs(rev)**0.5
    
    # 5. Composite signal: trend-following with liquidity/volatility constraints and reversal refresh
    # The subtraction of the reversal term helps to prevent trend stagnation
    final_signal = RANK(raw_signal) - 0.2 * nonlinear_rev
    
    # Final cross-sectional ranking
    # Returns the wide matrix of ranked signals ready for execution
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.8082 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.9457 | она же до штрафа за оборот |
| `rank_ic` | +0.0095 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2250 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1441 | RankICIR на окне допуска |
| `sharpe_val` | +0.2465 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4677 | Calmar там же |
| `mdd_val` | +0.3786 | максимальная просадка там же |
| `b2_sharpe` | -0.5769 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0834 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0318 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +54.9992 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9593 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`53e4ac03`; explore=`d7afff91`; inspirations=`cf1fd631`, `a0d9fd2c`

## Why this mutation
I am combining the robust trend-linearity mechanism with a volume-weighted liquidity measure and a longer-term mean-reversion component to balance alpha generation and turnover. This approach addresses the high signal churn observed in recent generations while incorporating structural microstructure insights to refine the ranking signal.

## Insights used
- [strategy_mutation][beneficial][high]: The signal currently uses an additive combination of 30d trend linearity and a 5d reversal. The low IC and poor Sharpe suggest these components conflict; introduce a nonlinearity using SIGNEDPOWER or EXP.
- [threshold_tuning][fragile][medium]: Factor turnover (122.0) is too high given the fitness regularizer (0.305). Increase the lookback window for the reversal component from 5 bars to 10 or 21 to reduce churn.
- [strategy_mutation][beneficial][medium]: The current liquidity-weighting ('vol_weight') is a simple ranking of volume. Replace this with a relative liquidity measure like Amihud (return/value) to better capture the noise-to-signal ratio per security.

## Concrete changes from the parent
1. **Integrated Amihud liquidity measure to replace raw volume rank, providing a more robust risk-adjusted liquidity assessment.** — Simple volume ranks ignore the return volatility per unit of turnover. Using Amihud (abs_ret/value) captures the actual price impact of trading, improving the quality of the signal's liquidity filter.
2. **Increased reversal window from 5 to 21 bars and applied a non-linear scaling via SIGNEDPOWER.** — Short-window reversals often capture noise and drive excess turnover. Lengthening the window to 21 bars smooths the signal, while SIGNEDPOWER allows for a more flexible mapping of the reversal intensity.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `397f9531` | 37 | evolved | +0.8082 | LLM Mutation: rewrite \| MultiModelRouter |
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
+++ child/397f9531.py
@@ -1,43 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, REGBETA, TS_STD, TS_MEAN
+from helper import RSQUARE_T, RANK, TS_STD, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for vector processing across the security universe
+    # Unstacking primitives for vector processing
+    # c = price, v = volume, r = daily return
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
     v = panel['value'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    r = panel['ret'].unstack('secid')
 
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
-    return RANK(raw_signal)+    # 1. Price-Volume Interplay: Trend linearity vs volume-based liquidity
+    # RSQUARE_T measures the quality of the price trend over 30 days
+    linearity = RSQUARE_T(c, 30)
+    
+    # 2. Amihud liquidity measure (return/value) to capture price impact
+    # Replaces simple volume rank with a volume-weighted liquidity risk measure
+    amihud = (r.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
+    liquidity_weight = 1.0 / (TS_MEAN(amihud.fillna(method='ffill'), 60) + 1e-9)
+    
+    # 3. Volatility-Normalization: Penalize high-volatility price trends
+    # Use a 20d standard deviation to calculate risk-adjusted trend intensity
+    vol_norm = TS_STD(r, 20)
+    
+    # Combine linearity with liquidity confirmation, normalized by realized volatility
+    raw_signal = (linearity * RANK(liquidity_weight)) / (vol_norm + 1e-9)
+    
+    # 4. Dynamic Refresh: Incorporate 21-day mean-reversion with non-linear scaling
+    # SIGNEDPOWER(..., 0.5) dampens extreme outliers while maintaining signal sign
+    rev = RANK(r.rolling(21).sum())
+    nonlinear_rev = np.sign(rev) * np.abs(rev)**0.5
+    
+    # 5. Composite signal: trend-following with liquidity/volatility constraints and reversal refresh
+    # The subtraction of the reversal term helps to prevent trend stagnation
+    final_signal = RANK(raw_signal) - 0.2 * nonlinear_rev
+    
+    # Final cross-sectional ranking
+    # Returns the wide matrix of ranked signals ready for execution
+    return RANK(final_signal)
```

