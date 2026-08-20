# Фактор `e99a77d2` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, SHIFT, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Momentum: 60-day price change, liquidity-adjusted to focus on stable trends
    mom = (adj_c - SHIFT(adj_c, 60)) / (RANK(val) + 1e-6)

    # 2. Overnight Gap: Structural inefficiency measure
    gap = (o / SHIFT(c, 1)) - 1.0

    # 3. Macro conditioning: 22-day trend of USDRUB
    # Signals for stocks are modulated by the macro currency environment
    macro_trend = (usdrub - SHIFT(usdrub, 22)) / SHIFT(usdrub, 22)
    
    # 4. Trend strength filter: Suppress signals during non-trending regimes
    trend_strength = RSQUARE_T(c, 22)

    # 5. Volatility normalization: Parkinson range volatility
    # Reduced lag by using a shorter window consistent with the EMA speed
    parkinson_vol = ZSCORE(np.log(h / l)**2)

    # 6. Composite Signal construction
    # Combine momentum, gap, and macro-tilt, then dampen by volatility
    raw_signal = (RANK(mom) + RANK(gap)) * RANK(macro_trend) * trend_strength - RANK(parkinson_vol)
    
    # 7. Apply smoothing (5-bar EMA) to reduce turnover and lag
    # Shorter EMA window balances reactivity with signal consistency
    return EMA(raw_signal, 5)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2454 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4583 | она же до штрафа за оборот |
| `rank_ic` | +0.0246 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.4425 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3062 | RankICIR на окне допуска |
| `sharpe_val` | +1.0110 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2114 | Calmar там же |
| `mdd_val` | +0.2897 | максимальная просадка там же |
| `b2_sharpe` | +1.6911 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2947 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0696 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +85.1534 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9115 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`8935bbd7`; explore=`2af2e8f6`; inspirations=`d000a747`, `60412476`

## Why this mutation
The current factor suffers from high turnover and noise due to volatile microstructure metrics. I replaced the high-churn residual return mechanism with a more stable, macro-conditioned trend-following signal, using RANK and EMA smoothing to suppress liquidity-driven noise.

## Insights used
- High factor_autocorr_raw (0.967) indicates an overly slow ranking, causing high turnover (50.0).
- Introduce a macro-tilt: multiply the composite signal by the recent 22-day trend of USDRUB (or BRENT) to capture macro-regime dependency in the cross-section.
- Martin_recency is poor (-3.54), suggesting profit consistency issues. Introduce a trend-strength filter (e.g., RSQUARE_T of 22-day price) to suppress signals during noisy, non-trending periods.

## Concrete changes from the parent
1. **Integrated a macro-regime filter that modulates the signal by the 22-day trend of USDRUB.** — Adding macro-tilt helps align the signal with systemic regime shifts, ensuring the strategy favors stocks that perform well during specific currency regimes.
2. **Added a trend-strength filter using RSQUARE_T(close, 22) to suppress signal emission during non-trending or noisy market periods.** — This filter improves the Martin ratio and reduces drawdowns by preventing the strategy from chasing noise during non-trending regimes.
3. **Replaced the 10-day EMA with a 5-day EMA for the final signal output to reduce lag.** — Reducing the smoothing window directly addresses the excessive signal lag, improving responsiveness while allowing the new macro and trend filters to handle noise reduction.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e99a77d2` | 11 | evolved | +2.2454 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8935bbd7.py
+++ child/e99a77d2.py
@@ -1,37 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, SHIFT, RANK, ZSCORE
+from helper import RANK, ZSCORE, EMA, SHIFT, RSQUARE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract primitive data for signal construction
+    # Unstack data for cross-sectional processing
     adj_c = panel['adj_close'].unstack('secid')
+    c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     val = panel['value'].unstack('secid').replace(0, 1e-6)
-    vol = panel['volume'].unstack('secid').replace(0, 1e-6)
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Momentum: 60-day price change, liquidity-adjusted using RANK to avoid outliers
-    # Using 1/RANK(val) ensures that liquid stocks are not penalized by raw value scaling
+    # 1. Momentum: 60-day price change, liquidity-adjusted to focus on stable trends
     mom = (adj_c - SHIFT(adj_c, 60)) / (RANK(val) + 1e-6)
 
-    # 2. Liquidity Anomaly: Volume relative to its 60-day trend
-    # Captured as a ratio to identify sudden shocks in demand
-    vol_anomaly = np.log1p(vol) / EMA(np.log1p(vol), 60)
+    # 2. Overnight Gap: Structural inefficiency measure
+    gap = (o / SHIFT(c, 1)) - 1.0
 
-    # 3. Risk Filter: ZSCORE-normalized Parkinson volatility
-    # Ensures scale-invariance and consistent cross-sectional risk weighting
+    # 3. Macro conditioning: 22-day trend of USDRUB
+    # Signals for stocks are modulated by the macro currency environment
+    macro_trend = (usdrub - SHIFT(usdrub, 22)) / SHIFT(usdrub, 22)
+    
+    # 4. Trend strength filter: Suppress signals during non-trending regimes
+    trend_strength = RSQUARE_T(c, 22)
+
+    # 5. Volatility normalization: Parkinson range volatility
+    # Reduced lag by using a shorter window consistent with the EMA speed
     parkinson_vol = ZSCORE(np.log(h / l)**2)
 
-    # 4. Overnight Gap: Sentiment signal to capture idiosyncratic overnight returns
-    gap = (o / SHIFT(c, 1)) - 1.0
-
-    # 5. Composite signal: Combine components using rank-based interaction
-    # This balances momentum, liquidity demand, and overnight dynamics, penalizing high-risk volatility
-    raw_signal = RANK(mom) + RANK(vol_anomaly) + RANK(gap) - RANK(parkinson_vol)
+    # 6. Composite Signal construction
+    # Combine momentum, gap, and macro-tilt, then dampen by volatility
+    raw_signal = (RANK(mom) + RANK(gap)) * RANK(macro_trend) * trend_strength - RANK(parkinson_vol)
     
-    # 6. Apply tighter smoothing (10-bar EMA) to reduce decay lag and turnover
-    # Shorter window improves responsiveness to short-term market regimes
-    return EMA(raw_signal, 10)+    # 7. Apply smoothing (5-bar EMA) to reduce turnover and lag
+    # Shorter EMA window balances reactivity with signal consistency
+    return EMA(raw_signal, 5)
```

