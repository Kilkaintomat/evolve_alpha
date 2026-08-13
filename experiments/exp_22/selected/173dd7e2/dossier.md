# Фактор `173dd7e2` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import IMAX, TS_STD, SMA_CN, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Persistent 120-day trend-efficiency core
    # Measures the presence of consistent upward pressure over longer horizons
    price_eff = IMAX(h, 120) / 120.0

    # 2. Microstructure-aware signal: range-to-volume reversal
    # Captures liquidity shocks where price range relative to volume suggests exhaustion
    # This adds a faster horizon to the 120-day persistent trend component
    micro_reversal = (h - l) / (v + 1e-6)
    
    # 3. Combined Signal: Trend Efficiency modulated by microstructure exhaustion
    # We subtract the reversal component to play mean-reversion on liquidity shocks
    raw_signal = price_eff - RANK(micro_reversal)

    # 4. Regime Normalization
    # Divide by 120-day return volatility to ensure the signal is scaled by risk
    # This helps stabilize performance across different market regimes
    vol = TS_STD(c.pct_change(1), 120)
    
    # Return final scaled factor cross-sectionally
    return raw_signal / (vol + 1e-9)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9912 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0546 | она же до штрафа за оборот |
| `rank_ic` | +0.0105 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7038 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1208 | RankICIR на окне допуска |
| `sharpe_val` | +0.1635 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4540 | Calmar там же |
| `mdd_val` | +0.3477 | максимальная просадка там же |
| `b2_sharpe` | -0.3042 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0356 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0375 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +25.3710 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9847 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`188b2ee3`; explore=`0d8f5832`; inspirations=`646e488d`, `378dc8dc`

## Why this mutation
I am introducing a short-term microstructure-based reversal mechanism to augment the persistent 120-day trend signal. By incorporating a Corwin-Schultz-inspired daily range-to-volume ratio, I expect to improve signal recency and RankICIR without disrupting the stable 120-day trend-following core.

## Insights used
- strategy_mutation
- threshold_tuning
- strategy_mutation

## Concrete changes from the parent
1. **Integration of a high-frequency reversal component using a ratio of daily range (high-low) to volume.** — High factor autocorrelation in the parent indicates an overly slow signal. Adding a faster, microstructure-aware component (range/volume) diversifies the signal's information horizon and improves RankICIR.
2. **Dynamic volatility-based scaling to normalize the multi-frequency alpha.** — Poor Martin recency suggests the signal struggles in regime-shifts. Dividing the alpha by a 120-day return volatility denominator stabilizes the weight of the signal across high and low volatility market phases.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `173dd7e2` | 6 | evolved | +0.9912 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/188b2ee3.py
+++ child/173dd7e2.py
@@ -1,25 +1,32 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA, SHIFT, ZSCORE
+import numpy as np
+from helper import IMAX, TS_STD, SMA_CN, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking data for cross-sectional operations
+    # Unstack core data
     c = panel['adj_close'].unstack('secid')
-    val = panel['value'].unstack('secid').replace(0, 1e-6) # Ensure no division by zero
-    ret = panel['ret'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+
+    # 1. Persistent 120-day trend-efficiency core
+    # Measures the presence of consistent upward pressure over longer horizons
+    price_eff = IMAX(h, 120) / 120.0
+
+    # 2. Microstructure-aware signal: range-to-volume reversal
+    # Captures liquidity shocks where price range relative to volume suggests exhaustion
+    # This adds a faster horizon to the 120-day persistent trend component
+    micro_reversal = (h - l) / (v + 1e-6)
     
-    # Calculate raw momentum over a 10-day window
-    # Momentum is scaled by trading value to adjust for liquidity (price impact proxy)
-    mom = (c - SHIFT(c, 10)) / val
+    # 3. Combined Signal: Trend Efficiency modulated by microstructure exhaustion
+    # We subtract the reversal component to play mean-reversion on liquidity shocks
+    raw_signal = price_eff - RANK(micro_reversal)
+
+    # 4. Regime Normalization
+    # Divide by 120-day return volatility to ensure the signal is scaled by risk
+    # This helps stabilize performance across different market regimes
+    vol = TS_STD(c.pct_change(1), 120)
     
-    # Normalize the factor cross-sectionally to handle outliers and regime changes
-    # ZSCORE improves the robustness of the rank-based fitness metric
-    norm_mom = ZSCORE(mom)
-    
-    # Apply exponential moving average to smooth the signal and reduce turnover
-    # Decay of 0.9 preserves a memory of the previous signal while updating for new information
-    smoothed_factor = EMA(norm_mom, 5)
-    
-    # Final cross-sectional ranking ensures we focus on relative performance
-    # Returning the final wide factor (begin x secid)
-    return smoothed_factor+    # Return final scaled factor cross-sectionally
+    return raw_signal / (vol + 1e-9)
```

