# Фактор `d18e4eb5` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SLOPE_T, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack wide data: Close, VWAP, Ret, High, Low
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Volatility Normalization: Use 60-day Parkinson range volatility
    # Parkinson vol better captures intraday noise and is more stable over long regimes
    parkinson_vol = (high / low).apply(np.log).pow(2).rolling(60).mean().pow(0.5).replace(0, 1e-12)

    # 2. Trend: Linear slope over 30 days, normalized by Parkinson Vol
    # Normalized slope captures persistent moves while ignoring noise-driven drifts
    trend = (SLOPE_T(c, 30) / c) / parkinson_vol

    # 3. Microstructure: VWAP Pressure (Close/VWAP - 1)
    # Captures liquidity-aware mean reversion, normalized to standard risk units
    vwap_pressure = ((c / vwap) - 1.0) / parkinson_vol

    # 4. Reversal: 1-day return
    # Using a 60-day EMA to smooth signal updates and drastically reduce turnover cost
    reversal = EMA(ret, span=60) / parkinson_vol

    # 5. Composite signal: Blend of trend, mean-reversion, and smoothed reversal
    # Weights selected to balance momentum persistence vs. microstructure correction
    factor = trend - (0.5 * vwap_pressure) - (0.3 * reversal)

    # Final smooth to ensure signal persistence and avoid churn-related turnover charges
    return EMA(factor, span=60)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3373 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4040 | она же до штрафа за оборот |
| `rank_ic` | +0.0207 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8469 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0096 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1409 | RankICIR на окне допуска |
| `sharpe_val` | +0.9104 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2168 | Calmar там же |
| `mdd_val` | +0.2960 | максимальная просадка там же |
| `b2_sharpe` | +1.9799 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3524 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0484 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +26.6649 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9925 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`1cd8c57a`; explore=`5cba73ae`; inspirations=`f2c5f967`, `96373d54`

## Why this mutation
The current model suffers from extreme signal churn and resulting turnover penalties due to the reliance on raw 1-day returns and short EMA spans. By integrating a 60-day Parkinson volatility normalization and a significantly longer 60-day EMA target, I am prioritizing structural stability and turnover reduction while preserving the core microstructure anomaly.

## Insights used
- [turnover_optimization][harmful][high]
- [parameter_tuning][rigid][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced short-window rolling volatility with 60-day Parkinson range volatility for normalization.** — Parkinson volatility (using High/Low) better captures intraday noise than Close-to-Close standard deviation. Using a 60-day window reduces sensitivity to short-term noise, stabilizing the signal and preventing regimes of high volatility from causing excessive rank churn.
2. **Increased signal smoothing EMA span to 60 days.** — The previous turnover regularizer penalty was excessively high (229.4). Extending the EMA span directly forces persistence, reducing annual gross turnover and improving the net fitness by minimizing trading costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d18e4eb5` | 8 | evolved | +1.3373 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1cd8c57a` | 7 | evolved | +2.5254 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f8083eb8` | 6 | evolved | +0.9790 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1cd8c57a.py
+++ child/d18e4eb5.py
@@ -1,37 +1,35 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, TS_STD, ZSCORE
+from helper import SLOPE_T, EMA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack wide data for cross-sectional operations
+    # Unpack wide data: Close, VWAP, Ret, High, Low
     c = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
 
-    # 1. Microstructure: Price divergence from VWAP (mean reversion)
-    # Divergence from value-weighted fair price is a robust short-term signal
-    price_pressure = -(c - vwap) / (c + 1e-9)
+    # 1. Volatility Normalization: Use 60-day Parkinson range volatility
+    # Parkinson vol better captures intraday noise and is more stable over long regimes
+    parkinson_vol = (high / low).apply(np.log).pow(2).rolling(60).mean().pow(0.5).replace(0, 1e-12)
 
-    # 2. Liquidity-weighted Momentum: Volume-weighted return trend
-    # Weighting returns by volume captures the conviction behind moves
-    vw_trend = EMA(ret * vol, 30) / (EMA(vol, 30) + 1e-9)
+    # 2. Trend: Linear slope over 30 days, normalized by Parkinson Vol
+    # Normalized slope captures persistent moves while ignoring noise-driven drifts
+    trend = (SLOPE_T(c, 30) / c) / parkinson_vol
 
-    # 3. Path Quality: Volatility scaling using Parkinson range volatility
-    # High-range volatility indicates noisy price action; we dampen such regimes
-    parkinson_vol = (high / low).apply(np.log).pow(2).rolling(20).mean().pow(0.5)
-    
-    # Combined signal construction
-    # Using addition to avoid the rigidity of a pure multiplicative model
-    raw = (price_pressure + vw_trend) / (parkinson_vol + 1e-9)
+    # 3. Microstructure: VWAP Pressure (Close/VWAP - 1)
+    # Captures liquidity-aware mean reversion, normalized to standard risk units
+    vwap_pressure = ((c / vwap) - 1.0) / parkinson_vol
 
-    # 4. Robust Normalization: Quantile-based transformation
-    # Quantile mapping is less sensitive to extreme outliers than ZSCORE
-    factor = raw.rank(axis=1, pct=True)
+    # 4. Reversal: 1-day return
+    # Using a 60-day EMA to smooth signal updates and drastically reduce turnover cost
+    reversal = EMA(ret, span=60) / parkinson_vol
 
-    # 5. Smoothing for Stability: Longer EMA to reduce signal churn
-    # This balances responsiveness with the turnover reduction required for alpha persistence
-    return EMA(factor, span=40)+    # 5. Composite signal: Blend of trend, mean-reversion, and smoothed reversal
+    # Weights selected to balance momentum persistence vs. microstructure correction
+    factor = trend - (0.5 * vwap_pressure) - (0.3 * reversal)
+
+    # Final smooth to ensure signal persistence and avoid churn-related turnover charges
+    return EMA(factor, span=60)
```

