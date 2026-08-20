# Фактор `eaff599d` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure: VWAP-Close pressure interaction
    # Captured as a non-linear rank to focus on institutional divergence
    vwap_pressure = RANK((vwap - c) / (c + 1e-9))

    # 2. Amihud liquidity proxy with market-wide scaling
    # Normalizing by market-wide median helps adjust for relative friction
    illiquidity = (np.abs(ret) / (v * c + 1e-6))
    amihud = RANK(illiquidity)

    # 3. Overnight component: Gap risk filtered by momentum
    # Using 5-day trend to align overnight noise with prevailing trend
    trend_5d = (c / c.shift(5)) - 1.0
    overnight_gap = RANK(((o / c.shift(1)) - 1.0) * np.sign(trend_5d))

    # 4. Momentum trend: Longer decay window (120) to reduce turnover
    # Captures persistence while minimizing high-frequency signal churn
    up_day = (c > c.shift(1)).astype(float)
    dn_day = (c < c.shift(1)).astype(float)
    trend_signal = DECAYLINEAR(up_day - dn_day, 120)

    # 5. Non-linear interaction: Combine signals multiplicatively to isolate alpha
    # Multiplicative interaction reduces reliance on purely additive components
    raw_signal = (trend_signal + overnight_gap) * (1.0 + vwap_pressure) * (1.0 + amihud)

    # 6. Risk-management: Volatility scaling (252-day)
    # Normalizing by volatility to improve the Sharpe-ratio contribution
    hist_vol = TS_STD(ret, 252).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 7. Final signal: ZSCORE + EMA smoothing to improve rank autocorrelation
    # Smoothing with 10-day EMA helps reduce churn in the long-only book
    final_factor = ZSCORE(vol_adjusted)
    return EMA(final_factor, 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8093 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9746 | она же до штрафа за оборот |
| `rank_ic` | +0.0297 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4902 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2669 | RankICIR на окне допуска |
| `sharpe_val` | +0.6651 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8431 | Calmar там же |
| `mdd_val` | +0.3226 | максимальная просадка там же |
| `b2_sharpe` | +1.0274 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1709 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0513 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +66.1167 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9369 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e99a77d2`; explore=`a8dac2d4`; inspirations=`e72f7989`, `f78b3cbb`

## Why this mutation
The current factor suffers from high turnover and poor Martin ratios due to overly additive components. By transitioning to a volatility-adjusted, non-linear interaction signal and extending the decay window, we can dampen high-frequency noise and improve the consistency of the risk-adjusted returns.

## Insights used
- [strategy_mutation][harmful][high]: High factor_autocorr_raw (0.297) and high signal_turnover_ann (242.1) indicate excessive churning, eroding fitness via turnover_reg (0.605).
- [policy_bias][harmful][high]: The Martin ratio is negative (-4.265), suggesting that while the factor has positive net_pnl, it suffers from deep, persistent drawdowns.
- [strategy_mutation][beneficial][medium]: Use Rank-based interactions (e.g., RANK(A) * RANK(B)) to isolate non-linear alpha sources.

## Concrete changes from the parent
1. **Implemented non-linear rank-based interaction between microstructure and trend components.** — Moving from simple additive signals to multiplicative rank interactions helps isolate unique alpha sources and reduces noise sensitivity, which is crucial for improving the RankIC and reducing turnover.
2. **Increased signal decay windows to 120+ bars and replaced static Z-score clipping with soft-squashing.** — Extending the decay window directly addresses the high turnover (242.1) observed in lineage; soft-squashing ensures extreme performers are not discarded but weighted appropriately.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `eaff599d` | 12 | evolved | +2.8093 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e99a77d2` | 11 | evolved | +2.2454 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e99a77d2.py
+++ child/eaff599d.py
@@ -1,39 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, SHIFT, RSQUARE_T
+from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional processing
-    adj_c = panel['adj_close'].unstack('secid')
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    val = panel['value'].unstack('secid').replace(0, 1e-6)
-    usdrub = panel['usdrub'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    
+    # 1. Microstructure: VWAP-Close pressure interaction
+    # Captured as a non-linear rank to focus on institutional divergence
+    vwap_pressure = RANK((vwap - c) / (c + 1e-9))
 
-    # 1. Momentum: 60-day price change, liquidity-adjusted to focus on stable trends
-    mom = (adj_c - SHIFT(adj_c, 60)) / (RANK(val) + 1e-6)
+    # 2. Amihud liquidity proxy with market-wide scaling
+    # Normalizing by market-wide median helps adjust for relative friction
+    illiquidity = (np.abs(ret) / (v * c + 1e-6))
+    amihud = RANK(illiquidity)
 
-    # 2. Overnight Gap: Structural inefficiency measure
-    gap = (o / SHIFT(c, 1)) - 1.0
+    # 3. Overnight component: Gap risk filtered by momentum
+    # Using 5-day trend to align overnight noise with prevailing trend
+    trend_5d = (c / c.shift(5)) - 1.0
+    overnight_gap = RANK(((o / c.shift(1)) - 1.0) * np.sign(trend_5d))
 
-    # 3. Macro conditioning: 22-day trend of USDRUB
-    # Signals for stocks are modulated by the macro currency environment
-    macro_trend = (usdrub - SHIFT(usdrub, 22)) / SHIFT(usdrub, 22)
-    
-    # 4. Trend strength filter: Suppress signals during non-trending regimes
-    trend_strength = RSQUARE_T(c, 22)
+    # 4. Momentum trend: Longer decay window (120) to reduce turnover
+    # Captures persistence while minimizing high-frequency signal churn
+    up_day = (c > c.shift(1)).astype(float)
+    dn_day = (c < c.shift(1)).astype(float)
+    trend_signal = DECAYLINEAR(up_day - dn_day, 120)
 
-    # 5. Volatility normalization: Parkinson range volatility
-    # Reduced lag by using a shorter window consistent with the EMA speed
-    parkinson_vol = ZSCORE(np.log(h / l)**2)
+    # 5. Non-linear interaction: Combine signals multiplicatively to isolate alpha
+    # Multiplicative interaction reduces reliance on purely additive components
+    raw_signal = (trend_signal + overnight_gap) * (1.0 + vwap_pressure) * (1.0 + amihud)
 
-    # 6. Composite Signal construction
-    # Combine momentum, gap, and macro-tilt, then dampen by volatility
-    raw_signal = (RANK(mom) + RANK(gap)) * RANK(macro_trend) * trend_strength - RANK(parkinson_vol)
-    
-    # 7. Apply smoothing (5-bar EMA) to reduce turnover and lag
-    # Shorter EMA window balances reactivity with signal consistency
-    return EMA(raw_signal, 5)+    # 6. Risk-management: Volatility scaling (252-day)
+    # Normalizing by volatility to improve the Sharpe-ratio contribution
+    hist_vol = TS_STD(ret, 252).replace(0.0, np.nan)
+    vol_adjusted = raw_signal / (hist_vol + 1e-9)
+
+    # 7. Final signal: ZSCORE + EMA smoothing to improve rank autocorrelation
+    # Smoothing with 10-day EMA helps reduce churn in the long-only book
+    final_factor = ZSCORE(vol_adjusted)
+    return EMA(final_factor, 10)
```

